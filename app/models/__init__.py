from .base import Base
from .user import User
from .project import Project
from .task import Task, TaskAssignment, TaskComment
from .attendance import Attendance
from .location import LocationPoint, Geofence
from .project_members import project_members

# This ensures all models are imported and available for migrations
__all__ = [
    'Base',
    'User',
    'Project',
    'Task',
    'TaskAssignment',
    'TaskComment',
    'Attendance',
    'LocationPoint',
    'Geofence',
    'project_members'
]
