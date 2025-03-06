from sqlalchemy import Column, String, ForeignKey, Enum as SQLAEnum, Date, Integer, UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.models.associate_tables import staff_tasks

class Task(BaseModel):
    __tablename__ = "tasks"

    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(String)
    status = Column(SQLAEnum("pending", "in_progress", "completed", "blocked",
                             name="task_status"), default="pending")
    priority = Column(SQLAEnum("high", "medium", "low",
                               name="priority_level"), default="medium")
    due_date = Column(Date, nullable=False)

    # Relationships
    project = relationship("Project", back_populates="tasks")
    comment = relationship("Comment", back_populates="task", uselist=False)
    photos = relationship("Photo", back_populates="task")
    contacts = relationship("Contact", back_populates="task")
    staffs = relationship("Staff", secondary=staff_tasks, back_populates="tasks")


class Comment(BaseModel):
    __tablename__ = "comments"

    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=False, unique=True)
    staff_id = Column(UUID(as_uuid=True), ForeignKey("staffs.id"), nullable=False)
    content = Column(String, nullable=False)

    # Relationships
    task = relationship("Task", back_populates="comment")
    staff = relationship("Staff", back_populates="comments")


class Contact(BaseModel):
    __tablename__ = "contacts"

    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id"))
    name = Column(String, nullable=False)
    phone_number = Column(String, nullable=False)

    task = relationship("Task", back_populates="contacts")


class Photo(BaseModel):
    __tablename__ = "photos"

    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id"))
    image_url = Column(String, nullable=False)  # store the image URL/path

    task = relationship("Task", back_populates="photos")
