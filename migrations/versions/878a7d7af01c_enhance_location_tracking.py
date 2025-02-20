"""enhance_location_tracking

Revision ID: 878a7d7af01c
Revises: f0725eb3d2c1
Create Date: 2024-02-20 11:22:33.967357

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '878a7d7af01c'
down_revision = 'f0725eb3d2c1'
branch_labels = None
depends_on = None


def upgrade():
    # Create ENUM types first
    location_accuracy = postgresql.ENUM(
        'HIGH', 'MEDIUM', 'LOW', name='locationaccuracy')
    location_accuracy.create(op.get_bind())

    connection_status = postgresql.ENUM(
        'ONLINE', 'OFFLINE', 'UNSTABLE', name='connectionstatus')
    connection_status.create(op.get_bind())

    # Add new columns
    op.add_column('geofences', sa.Column(
        'description', sa.String(), nullable=True))
    op.add_column('geofences', sa.Column(
        'is_active', sa.Boolean(), nullable=True))

    # Add columns to location_points
    op.add_column('location_points', sa.Column(
        'accuracy_level', location_accuracy, nullable=False))
    op.add_column('location_points', sa.Column(
        'speed', sa.Float(), nullable=True))
    op.add_column('location_points', sa.Column(
        'heading', sa.Float(), nullable=True))
    op.add_column('location_points', sa.Column(
        'altitude', sa.Float(), nullable=True))
    op.add_column('location_points', sa.Column(
        'is_moving', sa.Boolean(), nullable=True))
    op.add_column('location_points', sa.Column(
        'is_inside_geofence', sa.Boolean(), nullable=True))
    op.add_column('location_points', sa.Column(
        'nearest_geofence_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column('location_points', sa.Column(
        'device_info', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('location_points', sa.Column('network_info',
                  postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('location_points', sa.Column(
        'distance_from_last', sa.Float(), nullable=True))
    op.add_column('location_points', sa.Column(
        'time_since_last', sa.Float(), nullable=True))

    # Add foreign key constraint
    op.create_foreign_key(None, 'location_points', 'geofences', [
                          'nearest_geofence_id'], ['id'])

    # Remove old columns
    op.drop_column('location_points', 'notes')
    op.drop_column('location_points', 'check_in_type')
    op.drop_column('location_points', 'synced')
    op.drop_column('location_points', 'is_check_in')


def downgrade():
    # Drop new columns and constraints
    op.drop_constraint(None, 'location_points', type_='foreignkey')
    op.drop_column('location_points', 'time_since_last')
    op.drop_column('location_points', 'distance_from_last')
    op.drop_column('location_points', 'network_info')
    op.drop_column('location_points', 'device_info')
    op.drop_column('location_points', 'nearest_geofence_id')
    op.drop_column('location_points', 'is_inside_geofence')
    op.drop_column('location_points', 'is_moving')
    op.drop_column('location_points', 'altitude')
    op.drop_column('location_points', 'heading')
    op.drop_column('location_points', 'speed')
    op.drop_column('location_points', 'accuracy_level')

    # Drop geofence new columns
    op.drop_column('geofences', 'is_active')
    op.drop_column('geofences', 'description')

    # Add back removed columns
    op.add_column('location_points', sa.Column(
        'is_check_in', sa.BOOLEAN(), autoincrement=False, nullable=True))
    op.add_column('location_points', sa.Column(
        'synced', sa.BOOLEAN(), autoincrement=False, nullable=True))
    op.add_column('location_points', sa.Column('check_in_type',
                  sa.VARCHAR(), autoincrement=False, nullable=True))
    op.add_column('location_points', sa.Column(
        'notes', sa.VARCHAR(), autoincrement=False, nullable=True))

    # Drop ENUM types
    postgresql.ENUM(name='locationaccuracy').drop(op.get_bind())
    postgresql.ENUM(name='connectionstatus').drop(op.get_bind())
