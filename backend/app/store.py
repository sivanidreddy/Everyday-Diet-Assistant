import hashlib
import json
from copy import deepcopy
from sqlalchemy import select
from .db import Session, Workspace, Action, Message
from .domain import fresh_state, apply
from .config import settings

USER = settings.local_user_id

class Conflict(ValueError):
    pass

def fingerprint(operation,args):
    return hashlib.sha256(json.dumps([operation,args],sort_keys=True).encode()).hexdigest()

def initialize():
    with Session.begin() as db:
        if not db.get(Workspace,USER):
            db.add(Workspace(user_id=USER,revision=0,data=fresh_state()))

def read_state():
    with Session() as db:
        row=db.get(Workspace,USER)
        return dict(revision=row.revision, **row.data)

def perform(command, signature=None):
    sig=signature or fingerprint(command.operation,command.arguments)
    with Session.begin() as db:
        workspace=db.scalar(select(Workspace).where(Workspace.user_id==USER).with_for_update())
        existing=db.get(Action,command.request_id)
        if existing:
            if existing.user_id != USER or existing.result['signature']!=sig:
                raise Conflict('Request identifier already used for another action.')
            return existing.result | {'replayed':True}
        if workspace.revision!=command.expected_revision:
            raise Conflict('Your data changed. Refresh and try again.')
        before=deepcopy(workspace.data)
        if command.operation=='undo':
            last=db.scalar(select(Action).where(Action.user_id==USER).order_by(Action.revision.desc()).limit(1))
            if not last or last.revision!=workspace.revision or last.title.startswith('Undid:'):
                raise Conflict('No latest compatible action to undo.')
            new=deepcopy(last.before)
            title='Undid: '+last.title
        else:
            new,title=apply(before,command.operation,command.arguments)
        revision=workspace.revision+1
        result=dict(id=command.request_id,title=title,revision=revision,signature=sig)
        workspace.data=new
        workspace.revision=revision
        db.add(Action(id=command.request_id,user_id=USER,revision=revision,title=title,before=before,result=result))
        return result

def action_history():
    with Session() as db:
        return [dict(id=a.id,title=a.title,created_at=a.created_at.isoformat(),revision=a.revision) for a in db.scalars(select(Action).where(Action.user_id==USER).order_by(Action.revision.desc()).limit(20))]

def messages():
    with Session() as db:
        rows=list(db.scalars(select(Message).where(Message.user_id==USER).order_by(Message.id.desc()).limit(60)))
        return [dict(role=m.role,content=m.content,sources=m.sources) for m in reversed(rows)]

def save_message(role,content,sources=None):
    with Session.begin() as db:
        db.add(Message(user_id=USER,role=role,content=content,sources=sources or []))
