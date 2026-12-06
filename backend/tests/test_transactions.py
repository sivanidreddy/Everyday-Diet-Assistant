from uuid import uuid4
import pytest
from sqlalchemy.orm import sessionmaker
from app import store
from app.db import engine
from app.schemas import Command

@pytest.fixture
def isolated(monkeypatch):
    connection=engine.connect();transaction=connection.begin()
    monkeypatch.setattr(store,'Session',sessionmaker(bind=connection,expire_on_commit=False,join_transaction_mode='create_savepoint'))
    monkeypatch.setattr(store,'USER','pytest-'+str(uuid4()))
    store.initialize()
    yield
    transaction.rollback();connection.close()

def cmd(op,args,rev=0,id=None):
    return Command(request_id=id or str(uuid4()),expected_revision=rev,operation=op,arguments=args)

def test_retries_are_idempotent_and_undo_restores(isolated):
    command=cmd('purchase',{'ingredient_id':'egg','quantity':12})
    result=store.perform(command)
    again=store.perform(command)
    assert again['replayed']
    assert store.read_state()['pantry']['egg']==12
    store.perform(cmd('undo',{},result['revision']))
    assert store.read_state()['pantry']=={}

def test_stale_revision_prevents_lost_updates(isolated):
    store.perform(cmd('pantry',{'ingredient_id':'egg','quantity':8}))
    with pytest.raises(store.Conflict):store.perform(cmd('pantry',{'ingredient_id':'rice','quantity':400}))
    assert store.read_state()['pantry']=={'egg':8}

def test_request_id_cannot_be_reused_for_different_action(isolated):
    id=str(uuid4())
    store.perform(cmd('purchase',{'ingredient_id':'egg','quantity':12},id=id))
    with pytest.raises(store.Conflict):store.perform(cmd('purchase',{'ingredient_id':'egg','quantity':24},id=id))
