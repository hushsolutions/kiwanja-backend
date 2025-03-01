from sqlalchemy import Column, String, ForeignKey, Enum as SQLAEnum, Date
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Task(BaseModel):
    __tablename__ = "tasks"

    project_id = Column(ForeignKey("projects.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(String)
    status = Column(SQLAEnum("pending", "in_progress", "completed", "blocked",
                             name="task_status"), default="pending")
    priority = Column(SQLAEnum("high", "medium", "low",
                               name="priority_level"), default="medium")
    due_date = Column(Date, nullable=False)

    # Relationships
    project = relationship("Project", back_populates="tasks")
    assignees = relationship("TaskAssignment", back_populates="task")
    comments = relationship("TaskComment", back_populates="task")


class TaskAssignment(BaseModel):
    __tablename__ = "task_assignments"

    task_id = Column(ForeignKey("tasks.id"), nullable=False)
    user_id = Column(ForeignKey("users.id"), nullable=False)
    assigned_by = Column(ForeignKey("users.id"), nullable=False)
    status = Column(SQLAEnum("active", "removed", name="assignment_status"),
                    default="active")

    # Relationships
    task = relationship("Task", back_populates="assignees")
    user = relationship("User", foreign_keys=[user_id], back_populates="assigned_tasks")
    assigner = relationship("User", foreign_keys=[assigned_by], back_populates="assigned_tasks_as_assigner")


class TaskComment(BaseModel):
    __tablename__ = "task_comments"

    task_id = Column(ForeignKey("tasks.id"), nullable=False)
    user_id = Column(ForeignKey("users.id"), nullable=False)
    content = Column(String, nullable=False)

    # Relationships
    task = relationship("Task", back_populates="comments")
    user = relationship("User")
