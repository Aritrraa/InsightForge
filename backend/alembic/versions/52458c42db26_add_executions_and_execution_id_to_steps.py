"""Add executions and execution_id to steps

Revision ID: 52458c42db26
Revises: aa21d82f50ce
Create Date: 2026-09-01 00:13:16.534159

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '52458c42db26'
down_revision: Union[str, None] = 'aa21d82f50ce'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if 'executions' not in existing_tables:
        op.create_table(
            'executions',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('investigation_id', sa.UUID(), nullable=False),
            sa.Column('user_id', sa.UUID(), nullable=False),
            sa.Column('query', sa.Text(), nullable=False),
            sa.Column('status', sa.String(length=50), nullable=True),
            sa.Column('started_at', sa.DateTime(), nullable=True),
            sa.Column('completed_at', sa.DateTime(), nullable=True),
            sa.Column('warnings', sa.JSON(), nullable=True),
            sa.Column('error_metadata', sa.JSON(), nullable=True),
            sa.Column('finding_id', sa.UUID(), nullable=True),
            sa.ForeignKeyConstraint(['finding_id'], ['findings.id']),
            sa.ForeignKeyConstraint(['investigation_id'], ['investigations.id']),
            sa.ForeignKeyConstraint(['user_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_executions_investigation_id'), 'executions', ['investigation_id'], unique=False)
        op.create_index(op.f('ix_executions_user_id'), 'executions', ['user_id'], unique=False)

    step_cols = {c['name'] for c in inspector.get_columns('steps')}
    step_indexes = {idx['name'] for idx in inspector.get_indexes('steps')}

    with op.batch_alter_table('steps') as batch_op:
        if 'execution_id' not in step_cols:
            batch_op.add_column(sa.Column('execution_id', sa.UUID(), nullable=True))
        if 'ix_steps_execution_id' not in step_indexes:
            batch_op.create_index(op.f('ix_steps_execution_id'), ['execution_id'], unique=False)
        batch_op.create_foreign_key('fk_steps_execution_id', 'executions', ['execution_id'], ['id'])


def downgrade() -> None:
    with op.batch_alter_table('steps') as batch_op:
        batch_op.drop_constraint('fk_steps_execution_id', type_='foreignkey')
        batch_op.drop_index(op.f('ix_steps_execution_id'))
