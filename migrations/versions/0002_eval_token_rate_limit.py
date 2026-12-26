"""durable eval token rate limit

Revision ID: 0002_eval_token_rate_limit
Revises: 0001_commerce
"""
from alembic import op
import sqlalchemy as sa

revision = '0002_eval_token_rate_limit'
down_revision = '0001_commerce'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('eval_token_requests', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('client_id', sa.String(64), nullable=False), sa.Column('created_at', sa.DateTime(), nullable=False))
    op.create_index('ix_eval_token_requests_client_id', 'eval_token_requests', ['client_id'])
    op.create_index('ix_eval_token_requests_created_at', 'eval_token_requests', ['created_at'])

def downgrade():
    op.drop_table('eval_token_requests')
