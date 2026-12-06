import re
import httpx
from .config import settings

def clean_answer(content):
    # Older Ollama Qwen templates can omit the opening tag.
    if '</think>' in content:
        content=content.rsplit('</think>',1)[1]
    elif '<think>' in content:
        content=content.split('<think>',1)[0]
    return content.strip()

async def chat(messages, tools=None, schema=None):
    messages=[dict(m) for m in messages]
    for m in reversed(messages):
        if m['role']=='user':
            m['content']+='\n/no_think'
            break
    payload={'model':settings.chat_model,'messages':messages,'stream':False,'think':False,
             'options':{'num_ctx':8192,'temperature':0,'num_predict':1200},'keep_alive':'10m'}
    if tools:
        payload['tools']=tools
    if schema:
        payload['format']=schema
    async with httpx.AsyncClient(timeout=180) as client:
        response=await client.post(settings.ollama_url+'/api/chat',json=payload)
        response.raise_for_status()
        data=response.json()
        if data.get('done_reason')=='length':
            raise ValueError('Local model exhausted its output limit; incomplete output was withheld.')
        return data['message']

async def embed(texts):
    async with httpx.AsyncClient(timeout=180) as client:
        response=await client.post(settings.ollama_url+'/api/embed',json={'model':settings.embed_model,'input':texts,'truncate':False})
        response.raise_for_status()
        vectors=response.json()['embeddings']
        if any(len(v)!=768 for v in vectors):
            raise ValueError('Embedding dimensions changed. Reindex with the configured 768-dimensional model.')
        return vectors
