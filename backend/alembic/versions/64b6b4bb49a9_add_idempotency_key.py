"""Add idempotency_key

Revision ID: 64b6b4bb49a9
Revises: 52458c42db26
Create Date: 2026-09-01 01:28:57.819295

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '64b6b4bb49a9'
down_revision: Union[str, None] = '52458c42db26'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    cols = {c['name'] for c in inspector.get_columns('executions')}
    indexes = {idx['name'] for idx in inspector.get_indexes('executions')}

    if 'idempotency_key' not in cols:
        op.add_column('executions', sa.Column('idempotency_key', sa.String(), nullable=True))
    if 'ix_executions_idempotency_key' not in indexes:
        op.create_index(op.f('ix_executions_idempotency_key'), 'executions', ['idempotency_key'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_executions_idempotency_key'), table_name='executions')
    op.drop_column('executions', 'idempotency_key')
