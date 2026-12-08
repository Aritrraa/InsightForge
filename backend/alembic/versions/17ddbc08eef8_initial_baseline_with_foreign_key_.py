"""Initial baseline with foreign key indexes

Revision ID: 17ddbc08eef8
Revises: 
Create Date: 2026-07-02 22:08:53.714725

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '17ddbc08eef8'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_index(inspector, table_name: str, index_name: str) -> bool:
    return any(idx.get("name") == index_name for idx in inspector.get_indexes(table_name))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if 'users' not in existing_tables:
        op.create_table(
            'users',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('email', sa.String(length=255), nullable=False),
            sa.Column('name', sa.String(length=255), nullable=False),
            sa.Column('hashed_password', sa.String(length=255), nullable=False),
            sa.Column('role', sa.Enum('ADMIN', 'USER', 'VIEWER', name='userrole'), nullable=True),
            sa.Column('is_active', sa.Boolean(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)

    if 'api_keys' not in existing_tables:
        op.create_table(
            'api_keys',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('user_id', sa.UUID(), nullable=False),
            sa.Column('provider', sa.String(length=50), nullable=False),
            sa.Column('encrypted_key', sa.Text(), nullable=False),
            sa.Column('is_active', sa.Boolean(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )

    if 'uploaded_files' not in existing_tables:
        op.create_table(
            'uploaded_files',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('user_id', sa.UUID(), nullable=False),
            sa.Column('original_name', sa.String(length=500), nullable=False),
            sa.Column('stored_name', sa.String(length=500), nullable=False),
            sa.Column('file_type', sa.Enum('CSV', 'EXCEL', 'PDF', 'DOCX', name='filetype'), nullable=False),
            sa.Column('file_size', sa.Integer(), nullable=True),
            sa.Column('file_path', sa.String(length=1000), nullable=False),
            sa.Column('row_count', sa.Integer(), nullable=True),
            sa.Column('column_count', sa.Integer(), nullable=True),
            sa.Column('columns', sa.JSON(), nullable=True),
            sa.Column('data_quality_score', sa.Float(), nullable=True),
            sa.Column('preprocessing_metadata', sa.JSON(), nullable=True),
            sa.Column('is_processed', sa.Boolean(), nullable=True),
            sa.Column('cache_status', sa.String(length=50), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )

    if 'forecast_results' not in existing_tables:
        op.create_table(
            'forecast_results',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('user_id', sa.UUID(), nullable=False),
            sa.Column('file_id', sa.UUID(), nullable=True),
            sa.Column('model_used', sa.String(length=50), nullable=True),
            sa.Column('date_column', sa.String(length=100), nullable=True),
            sa.Column('target_column', sa.String(length=100), nullable=True),
            sa.Column('forecast_periods', sa.Integer(), nullable=True),
            sa.Column('forecast_data', sa.JSON(), nullable=True),
            sa.Column('metrics', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['file_id'], ['uploaded_files.id']),
            sa.ForeignKeyConstraint(['user_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )

    if 'sentiment_results' not in existing_tables:
        op.create_table(
            'sentiment_results',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('user_id', sa.UUID(), nullable=False),
            sa.Column('file_id', sa.UUID(), nullable=True),
            sa.Column('model_used', sa.String(length=100), nullable=True),
            sa.Column('text_column', sa.String(length=100), nullable=True),
            sa.Column('total_reviews', sa.Integer(), nullable=True),
            sa.Column('positive_count', sa.Integer(), nullable=True),
            sa.Column('neutral_count', sa.Integer(), nullable=True),
            sa.Column('negative_count', sa.Integer(), nullable=True),
            sa.Column('positive_pct', sa.Float(), nullable=True),
            sa.Column('neutral_pct', sa.Float(), nullable=True),
            sa.Column('negative_pct', sa.Float(), nullable=True),
            sa.Column('sample_results', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['file_id'], ['uploaded_files.id']),
            sa.ForeignKeyConstraint(['user_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )

    if 'anomaly_results' not in existing_tables:
        op.create_table(
            'anomaly_results',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('user_id', sa.UUID(), nullable=False),
            sa.Column('file_id', sa.UUID(), nullable=True),
            sa.Column('total_records', sa.Integer(), nullable=True),
            sa.Column('anomaly_count', sa.Integer(), nullable=True),
            sa.Column('anomaly_pct', sa.Float(), nullable=True),
            sa.Column('anomalies', sa.JSON(), nullable=True),
            sa.Column('feature_columns', sa.JSON(), nullable=True),
            sa.Column('contamination', sa.Float(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['file_id'], ['uploaded_files.id']),
            sa.ForeignKeyConstraint(['user_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )

    if 'reports' not in existing_tables:
        op.create_table(
            'reports',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('user_id', sa.UUID(), nullable=False),
            sa.Column('title', sa.String(length=500), nullable=False),
            sa.Column('report_type', sa.String(length=50), nullable=True),
            sa.Column('file_path', sa.String(length=1000), nullable=True),
            sa.Column('extra_data', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )

    if 'chat_sessions' not in existing_tables:
        op.create_table(
            'chat_sessions',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('user_id', sa.UUID(), nullable=False),
            sa.Column('title', sa.String(length=500), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )

    if 'chat_messages' not in existing_tables:
        op.create_table(
            'chat_messages',
            sa.Column('id', sa.UUID(), nullable=False),
            sa.Column('session_id', sa.UUID(), nullable=False),
            sa.Column('role', sa.String(length=20), nullable=False),
            sa.Column('content', sa.Text(), nullable=False),
            sa.Column('extra_data', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['session_id'], ['chat_sessions.id']),
            sa.PrimaryKeyConstraint('id'),
        )

    # Refresh inspector after creating base tables on fresh installs
    inspector = sa.inspect(bind)
    index_specs = [
        (op.f('ix_anomaly_results_file_id'), 'anomaly_results', ['file_id']),
        (op.f('ix_anomaly_results_user_id'), 'anomaly_results', ['user_id']),
        (op.f('ix_api_keys_user_id'), 'api_keys', ['user_id']),
        (op.f('ix_chat_messages_session_id'), 'chat_messages', ['session_id']),
        (op.f('ix_chat_sessions_user_id'), 'chat_sessions', ['user_id']),
        (op.f('ix_forecast_results_file_id'), 'forecast_results', ['file_id']),
        (op.f('ix_forecast_results_user_id'), 'forecast_results', ['user_id']),
        (op.f('ix_reports_user_id'), 'reports', ['user_id']),
        (op.f('ix_sentiment_results_file_id'), 'sentiment_results', ['file_id']),
        (op.f('ix_sentiment_results_user_id'), 'sentiment_results', ['user_id']),
        (op.f('ix_uploaded_files_user_id'), 'uploaded_files', ['user_id']),
    ]
    for idx_name, tbl_name, cols in index_specs:
        if not _has_index(inspector, tbl_name, idx_name):
            op.create_index(idx_name, tbl_name, cols, unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_uploaded_files_user_id'), table_name='uploaded_files')
    op.drop_index(op.f('ix_sentiment_results_user_id'), table_name='sentiment_results')
    op.drop_index(op.f('ix_sentiment_results_file_id'), table_name='sentiment_results')
    op.drop_index(op.f('ix_reports_user_id'), table_name='reports')
    op.drop_index(op.f('ix_forecast_results_user_id'), table_name='forecast_results')
    op.drop_index(op.f('ix_forecast_results_file_id'), table_name='forecast_results')
    op.drop_index(op.f('ix_chat_sessions_user_id'), table_name='chat_sessions')
    op.drop_index(op.f('ix_chat_messages_session_id'), table_name='chat_messages')
    op.drop_index(op.f('ix_api_keys_user_id'), table_name='api_keys')
    op.drop_index(op.f('ix_anomaly_results_user_id'), table_name='anomaly_results')
    op.drop_index(op.f('ix_anomaly_results_file_id'), table_name='anomaly_results')
