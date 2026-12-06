import asyncio
import json
import pytest
from app import agent
from app.schemas import ChatInput
from app.domain import fresh_state

@pytest.fixture
def stub(monkeypatch):
    state=fresh_state()|{'revision':0}
    state['profile']['confirmed']=True
    saved=[]
    monkeypatch.setattr(agent,'read_state',lambda:state)
    monkeypatch.setattr(agent,'messages',lambda:[])
    monkeypatch.setattr(agent,'save_message',lambda *args:saved.append(args))
    return saved

def ask(text):
    return asyncio.run(agent.respond(ChatInput(message=text,request_id='test-request-123',expected_revision=0)))

def choice(tool,arguments=None):
    return {'role':'assistant','content':json.dumps({'tool':tool,'arguments':arguments or {},'question':''})}

def test_invalid_tool_never_reaches_storage(stub,monkeypatch):
    async def model(*args,**kwargs):
        return choice('record_purchase',{'ingredient_id':'egg','quantity':-5})
    monkeypatch.setattr(agent.llm,'chat',model)
    monkeypatch.setattr(agent,'perform',lambda *args,**kwargs:pytest.fail('Invalid tool reached storage'))
    result=ask('Record a purchase')
    assert result['action'] is None and result['content'].startswith('No changes saved')

def test_empty_library_does_not_fabricate_research(stub,monkeypatch):
    async def model(*args,**kwargs):
        return choice('search_research',{'query':'fasting'})
    async def retrieve(query):return []
    monkeypatch.setattr(agent.llm,'chat',model);monkeypatch.setattr(agent,'retrieve',retrieve)
    result=ask('Is fasting effective?')
    assert result['sources']==[] and 'enough indexed research' in result['content']

def test_non_action_reads_do_not_write_state(stub,monkeypatch):
    async def model(*args,**kwargs):return choice('read_pantry')
    monkeypatch.setattr(agent.llm,'chat',model)
    monkeypatch.setattr(agent,'perform',lambda *args,**kwargs:pytest.fail('Read caused mutation'))
    assert 'recorded pantry is empty' in ask('What is in my pantry?')['content']

def test_unknown_citations_do_not_pass_as_grounded_answer(stub,monkeypatch):
    calls=0
    async def model(*args,**kwargs):
        nonlocal calls
        calls+=1
        if calls==1:return choice('search_research',{'query':'diet'})
        return {'role':'assistant','content':'A claim [999].'}
    async def retrieve(query):return [dict(id='1',title='Test',published='2025',evidence_type='Guidance',content='Evidence',url='https://example.com')]
    monkeypatch.setattr(agent.llm,'chat',model);monkeypatch.setattr(agent,'retrieve',retrieve)
    result=ask('What does evidence say?')
    assert result['sources']==[] and 'properly cited' in result['content']

def test_inventory_answer_uses_saved_quantity_without_model_arithmetic(stub,monkeypatch):
    state=fresh_state()|{'revision':0};state['pantry']['egg']=20
    monkeypatch.setattr(agent,'read_state',lambda:state)
    async def model(*args,**kwargs):return choice('read_pantry',{'ingredient_id':'egg'})
    monkeypatch.setattr(agent.llm,'chat',model)
    result=ask('How many eggs do I have?')
    assert result['content']=='Your recorded pantry:\nEggs: 20 count'
    assert result['action'] is None

def test_plain_success_claim_is_not_a_valid_action(stub,monkeypatch):
    async def model(*args,**kwargs):return {'role':'assistant','content':'Purchase recorded: Eggs.'}
    monkeypatch.setattr(agent.llm,'chat',model)
    monkeypatch.setattr(agent,'perform',lambda *args,**kwargs:pytest.fail('Unvalidated output reached storage'))
    with pytest.raises(ValueError):ask('I bought 12 eggs.')
