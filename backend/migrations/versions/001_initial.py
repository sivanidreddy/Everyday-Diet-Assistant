"""Initial local workspace and research schema."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from pgvector.sqlalchemy import Vector

revision = '001'
down_revision = None

def upgrade():
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')
    op.create_table('workspaces', sa.Column('user_id', sa.String(), primary_key=True), sa.Column('revision', sa.Integer(), nullable=False), sa.Column('data', postgresql.JSONB(), nullable=False))
    op.create_table('actions', sa.Column('id', sa.String(), primary_key=True), sa.Column('user_id', sa.String(), sa.ForeignKey('workspaces.user_id'), nullable=False), sa.Column('revision', sa.Integer(), nullable=False), sa.Column('title', sa.String(), nullable=False), sa.Column('before', postgresql.JSONB(), nullable=False), sa.Column('result', postgresql.JSONB(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_actions_user_id', 'actions', ['user_id'])
    op.create_table('messages', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('user_id', sa.String(), sa.ForeignKey('workspaces.user_id'), nullable=False), sa.Column('role', sa.String(), nullable=False), sa.Column('content', sa.Text(), nullable=False), sa.Column('sources', postgresql.JSONB(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_messages_user_id', 'messages', ['user_id'])
    op.create_table('sources', sa.Column('id', sa.String(), primary_key=True), sa.Column('title', sa.String(), nullable=False), sa.Column('url', sa.String(), nullable=False), sa.Column('evidence_type', sa.String(), nullable=False), sa.Column('published', sa.String()), sa.Column('retrieved_at', sa.DateTime(timezone=True)), sa.Column('content_hash', sa.String()), sa.Column('status', sa.String(), nullable=False), sa.Column('model', sa.String()))
    op.create_table('chunks', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('source_id', sa.String(), sa.ForeignKey('sources.id'), nullable=False), sa.Column('content', sa.Text(), nullable=False), sa.Column('embedding', Vector(768), nullable=False))
    op.create_index('ix_chunks_source_id', 'chunks', ['source_id'])

def downgrade():
    for table in ['chunks', 'sources', 'messages', 'actions', 'workspaces']:
        op.drop_table(table)
