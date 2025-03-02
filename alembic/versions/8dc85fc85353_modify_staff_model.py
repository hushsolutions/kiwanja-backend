"""modify staff model

Revision ID: 8dc85fc85353
Revises: 416acbc829e2
Create Date: 2025-03-02 11:12:01.568014

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import UUID

# revision identifiers, used by Alembic.
revision: str = '8dc85fc85353'
down_revision: Union[str, None] = '416acbc829e2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add project_id column
    op.add_column('staffs', sa.Column('project_id', UUID(as_uuid=True), nullable=True))
    op.create_foreign_key(
        'fk_staffs_project_id',
        'staffs', 'projects',
        ['project_id'], ['id']
    )
    
    # Add current_task column
    op.add_column('staffs', sa.Column('current_task', UUID(as_uuid=True), nullable=True))
    op.create_foreign_key(
        'fk_staffs_current_task',
        'staffs', 'tasks',
        ['current_task'], ['id']
    )

def downgrade() -> None:
    # Remove foreign keys first
    op.drop_constraint('fk_staffs_current_task', 'staffs', type_='foreignkey')
    op.drop_constraint('fk_staffs_project_id', 'staffs', type_='foreignkey')
    
    # Remove columns
    op.drop_column('staffs', 'current_task')
    op.drop_column('staffs', 'project_id')
