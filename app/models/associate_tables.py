from sqlalchemy import Table, Column, ForeignKey, String, UUID
from app.models.base import BaseModel

# Association Table: Staff <-> Tasks
staff_tasks = Table(
    "staff_tasks",
    BaseModel.metadata,
    Column("staff_id", UUID(as_uuid=True), ForeignKey("staffs.id"), primary_key=True),
    Column("task_id", UUID(as_uuid=True), ForeignKey("tasks.id"), primary_key=True),
)

# Association Table: Staff <-> Projects
staff_projects = Table(
    "staff_projects",
    BaseModel.metadata,
    Column("staff_id", UUID(as_uuid=True), ForeignKey("staffs.id"), primary_key=True),
    Column("project_id", UUID(as_uuid=True), ForeignKey("projects.id"), primary_key=True),
)