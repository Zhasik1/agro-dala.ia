"""Initial schema: users, farms, soil_samples, weather_logs, predictions, fertilizer_recs, model_versions

Revision ID: 001_initial_schema
Revises: 
Create Date: 2025-11-05 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # users
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('email', sa.String(255), nullable=False, unique=True, index=True),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('role', sa.String(50), nullable=False, server_default='farmer'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()'), onupdate=sa.text('now()')),
    )

    # farms
    op.create_table(
        'farms',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('location_geo', postgresql.JSONB, nullable=True),  # {"lat": 54.88, "lon": 69.14}
        sa.Column('area_ha', sa.Numeric(10, 2), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()'), onupdate=sa.text('now()')),
    )

    # soil_samples
    op.create_table(
        'soil_samples',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('farm_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('farms.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('sample_date', sa.Date, nullable=False, index=True),
        sa.Column('n', sa.Numeric(10, 2), nullable=True),  # Nitrogen
        sa.Column('p', sa.Numeric(10, 2), nullable=True),  # Phosphorus
        sa.Column('k', sa.Numeric(10, 2), nullable=True),  # Potassium
        sa.Column('ph', sa.Numeric(4, 2), nullable=True),
        sa.Column('moisture_pct', sa.Numeric(5, 2), nullable=True),
        sa.Column('notes', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
    )

    # weather_logs
    op.create_table(
        'weather_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('farm_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('farms.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('temp_c', sa.Numeric(5, 2), nullable=True),
        sa.Column('humidity_pct', sa.Numeric(5, 2), nullable=True),
        sa.Column('rainfall_mm', sa.Numeric(6, 2), nullable=True),
        sa.Column('wind_speed_kmh', sa.Numeric(5, 2), nullable=True),
        sa.Column('conditions', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
    )

    # model_versions
    op.create_table(
        'model_versions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(255), nullable=False, unique=True, index=True),
        sa.Column('version', sa.String(50), nullable=False),
        sa.Column('model_type', sa.String(50), nullable=False),  # crop_classifier, fertilizer_recommender
        sa.Column('metrics_json', postgresql.JSONB, nullable=True),  # {"accuracy": 0.87, "f1": 0.85}
        sa.Column('artifact_path', sa.String(512), nullable=False),  # S3 path or local
        sa.Column('is_active', sa.Boolean, nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
    )

    # predictions
    op.create_table(
        'predictions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('farm_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('farms.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('sample_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('soil_samples.id', ondelete='SET NULL'), nullable=True, index=True),
        sa.Column('model_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('model_versions.id', ondelete='SET NULL'), nullable=True),
        sa.Column('predicted_crop', sa.String(100), nullable=False),
        sa.Column('confidence_pct', sa.Numeric(5, 2), nullable=True),
        sa.Column('alternatives_json', postgresql.JSONB, nullable=True),  # [{"crop":"barley","confidence":9.1}]
        sa.Column('feature_importances_json', postgresql.JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()'), index=True),
    )

    # fertilizer_recs
    op.create_table(
        'fertilizer_recs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('prediction_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('predictions.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('element', sa.String(10), nullable=False),  # N, P, K
        sa.Column('current_value', sa.Numeric(10, 2), nullable=True),
        sa.Column('target_value', sa.Numeric(10, 2), nullable=True),
        sa.Column('fertilizer_type', sa.String(100), nullable=True),
        sa.Column('kg_per_ha', sa.Numeric(10, 2), nullable=True),
        sa.Column('notes', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
    )


def downgrade() -> None:
    op.drop_table('fertilizer_recs')
    op.drop_table('predictions')
    op.drop_table('model_versions')
    op.drop_table('weather_logs')
    op.drop_table('soil_samples')
    op.drop_table('farms')
    op.drop_table('users')
