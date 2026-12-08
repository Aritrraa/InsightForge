"""Sync report metadata columns

Revision ID: 9f4a2e1c7b03
Revises: 64b6b4bb49a9
Create Date: 2026-12-03 23:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9f4a2e1c7b03'
down_revision: Union[str, None] = '64b6b4bb49a9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    cols = {c['name'] for c in inspector.get_columns('reports')}
    indexes = {idx['name'] for idx in inspector.get_indexes('reports')}

    with op.batch_alter_table('reports') as batch_op:
        if 'investigation_id' not in cols:
            batch_op.add_column(sa.Column('investigation_id', sa.UUID(), nullable=True))
            batch_op.create_foreign_key('fk_reports_investigation_id', 'investigations', ['investigation_id'], ['id'])
        if 'status' not in cols:
            batch_op.add_column(sa.Column('status', sa.String(length=50), server_default='COMPLETED', nullable=True))
        if 'file_size' not in cols:
            batch_op.add_column(sa.Column('file_size', sa.Integer(), nullable=True))
        if 'report_version' not in cols:
            batch_op.add_column(sa.Column('report_version', sa.String(length=50), server_default='1.0', nullable=True))
        if 'generation_error' not in cols:
            batch_op.add_column(sa.Column('generation_error', sa.Text(), nullable=True))
        if 'configuration' not in cols:
            batch_op.add_column(sa.Column('configuration', sa.JSON(), nullable=True))
        if 'completed_at' not in cols:
            batch_op.add_column(sa.Column('completed_at', sa.DateTime(), nullable=True))

    if 'ix_reports_investigation_id' not in indexes:
        op.create_index(op.f('ix_reports_investigation_id'), 'reports', ['investigation_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_reports_investigation_id'), table_name='reports')
    with op.batch_alter_table('reports') as batch_op:
        batch_op.drop_constraint('fk_reports_investigation_id', type_='foreignkey')
        for col in ['completed_at', 'configuration', 'generation_error', 'report_version', 'file_size', 'status', 'investigation_id']:
            batch_op.drop_column(col)
