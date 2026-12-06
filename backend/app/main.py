import asyncio
import logging
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from .db import Session
from .config import settings
from .schemas import Command, ChatInput
from .catalog import ingredient_list, RECIPES, STORES
from . import store, research, agent

log=logging.getLogger('meal_assistant')
tasks=set()

@asynccontextmanager
async def lifespan(app):
    store.initialize()
    research.seed_sources()
    yield
    for task in tasks: task.cancel()
    if tasks: await asyncio.gather(*tasks,return_exceptions=True)

app=FastAPI(title='Everyday — local meal assistant',version='0.1.0',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_methods=['GET','POST'],allow_headers=['Content-Type'])

@app.middleware('http')
async def protect_origin(request: Request, call_next):
    origin=request.headers.get('origin')
    if request.method not in ['GET','HEAD','OPTIONS'] and origin and origin not in ['http://localhost:5173','http://127.0.0.1:5173','http://localhost:8000','http://127.0.0.1:8000']:
        from starlette.responses import JSONResponse
        return JSONResponse({'detail':'Origin not allowed'},status_code=403)
    return await call_next(request)

@app.get('/api/v1/health')
async def health():
    with Session() as db: db.execute(text('SELECT 1'))
    try:
        async with httpx.AsyncClient(timeout=3) as c:
            response=await c.get(settings.ollama_url+'/api/tags'); response.raise_for_status()
            names=[m['name'] for m in response.json()['models']]
            ready=all(m in names for m in [settings.chat_model,settings.embed_model])
    except Exception:
        ready=False
    return dict(database=True,ollama=ready,chat_model=settings.chat_model,embedding_model=settings.embed_model)

@app.get('/api/v1/state')
def state(): return store.read_state()

@app.get('/api/v1/catalog')
def catalog(): return dict(ingredients=ingredient_list(),recipes=RECIPES,stores=STORES)

@app.post('/api/v1/actions')
def action(command:Command):
    try: return store.perform(command)
    except store.Conflict as e: raise HTTPException(409,str(e))
    except ValueError as e: raise HTTPException(422,str(e))

@app.get('/api/v1/actions')
def history(): return store.action_history()

@app.get('/api/v1/chat')
def chat_history(): return store.messages()

@app.post('/api/v1/chat')
async def chat(request:ChatInput):
    if agent.MODEL_LOCK.locked(): raise HTTPException(409,'A local model request is already running. Please wait.')
    try: return await agent.respond(request)
    except store.Conflict as e: raise HTTPException(409,str(e))
    except (httpx.HTTPError,KeyError,ValueError) as e:
        log.warning('Model request failed: %s',type(e).__name__)
        raise HTTPException(503,'The local model could not complete this request. Check Ollama and try again. Manual editing remains available.')

@app.get('/api/v1/research')
def sources(): return dict(sources=research.source_list(),refresh=research.refresh_status)

@app.post('/api/v1/research/refresh',status_code=202)
async def refresh():
    if not research.refresh_status['running']:
        research.refresh_status.update(running=True,completed=0)
        task=asyncio.create_task(research.refresh_all()); tasks.add(task); task.add_done_callback(tasks.discard)
    return {'status':'Refresh started. Follow progress in the research library.'}
