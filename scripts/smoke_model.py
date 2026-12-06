"""Live local-model smoke tests against the isolated test-user API."""
import json
import time
from uuid import uuid4
import httpx

BASE='http://127.0.0.1:8001/api/v1'
with httpx.Client(timeout=240) as client:
    for message in ['I bought 12 eggs.','How many eggs are in my pantry?','Plan my next three days.','Change the first dinner in my plan to a 10-minute meal.','What does research say about intermittent fasting for weight loss?']:
        state=client.get(BASE+'/state').json()
        start=time.monotonic()
        response=client.post(BASE+'/chat',json=dict(message=message,request_id=str(uuid4()),expected_revision=state['revision']))
        print(json.dumps({'request':message,'seconds':round(time.monotonic()-start,1),'status':response.status_code,'response':response.json()},ensure_ascii=False))
        response.raise_for_status()
        result=response.json()
        assert '<think>' not in result['content'] and '</think>' not in result['content']
        if message.startswith('I bought'):
            assert result['action'] is not None
            current=client.get(BASE+'/state').json()
            assert current['pantry']['egg']==state['pantry'].get('egg',0)+12
        elif message.startswith('How many'):
            assert f"Eggs: {state['pantry']['egg']:g} count" in result['content']
        elif message.startswith('Plan'):
            assert result['action'] is not None
            assert len(client.get(BASE+'/state').json()['plan'])>=9
        elif message.startswith('Change'):
            assert result['action'] is not None
            current=client.get(BASE+'/state').json()
            dinner=next(m for m in current['plan'] if m['slot']=='dinner')
            recipes=client.get(BASE+'/catalog').json()['recipes']
            assert next(r for r in recipes if r['id']==dinner['recipe_id'])['minutes']<=10
        else:
            assert result['sources'], 'Populate the research library before running this smoke test.'
