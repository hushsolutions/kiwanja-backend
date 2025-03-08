from typing import List, Optional, Callable
from fastapi import Depends, HTTPException, Security, status, WebSocket
from fastapi.security import OAuth2PasswordBearer, SecurityScopes
from jose import JWTError
from sqlalchemy.orm import Session
from pydantic import ValidationError

from app.core.config import settings
from app.core.deps import get_db
from app.models.project import Project
from app.models.task import Task
from app.models.staff import Staff
from app.schemas.auth import TokenData
from app.services.auth import AuthService

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login",
    scopes={
        "admin": "Full access",
        "project_manager": "Project management access",
        "field_staff": "Field staff access"
    }
)


def get_current_staff(
    security_scopes: SecurityScopes,
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
) -> Staff:
    """
    Get the current authenticated user based on the provided JWT token.
    Validates token and user permissions against required security scopes.
    """
    if security_scopes.scopes:
        authenticate_value = f'Bearer scope="{security_scopes.scope_str}"'
    else:
        authenticate_value = "Bearer"

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": authenticate_value},
    )

    permissions_exception = HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Not enough permissions",
        headers={"WWW-Authenticate": authenticate_value},
    )

    try:
        # Decode and validate token
        token_data: TokenData = AuthService.decode_token(token)

        if token_data is None:
            raise credentials_exception

        # Check if the token contains required scopes
        if security_scopes.scopes:
            if token_data.role not in security_scopes.scopes:
                raise permissions_exception

        # Get staff from database
        staff = db.query(Staff).filter(Staff.id == token_data.user_id).first()
        if staff is None:
            raise credentials_exception

        return staff

    except (JWTError, ValidationError):
        raise credentials_exception


async def get_current_active_staff(
    current_staff: Staff = Depends(get_current_staff)
) -> Staff:
    """
    Get the current authenticated user and verify they are active.
    """
    if not current_staff.profile.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive staff"
        )
    return current_staff


def has_required_role(required_roles: List[str]) -> Callable:
    """
    Create a dependency that checks if the current staff has one of the required roles.
    """
    async def role_checker(
        current_staff: Staff = Security(
            get_current_staff,
            scopes=required_roles
        )
    ) -> Staff:
        if current_staff.role not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operation not permitted for your role"
            )
        return current_staff

    return role_checker


# Specific role checks
require_admin = has_required_role(["admin"])
require_project_manager = has_required_role(["admin", "project_manager"])
require_field_staff = has_required_role(
    ["admin", "project_manager", "field_staff"])

# Example usage:
# @router.post("/projects/")
# async def create_project(
#     project: ProjectCreate,
#     current_user: User = Depends(check_manager)
# ):
#     # Only admins and project managers can reach this point
#     return "Project created"

# @router.get("/tasks/")
# async def list_tasks(
#     current_user: User = Depends(check_field_staff)
# ):
#     # All roles can reach this point
#     return "Tasks listed"


# Project-specific permissions

async def can_manage_project(
    project_id: str,
    current_staff: Staff = Depends(get_current_active_staff),
    db: Session = Depends(get_db)
) -> bool:
    """
    Check if the current staff can manage the specified project.
    """
    # Admins can manage all projects
    if current_staff.role == "admin":
        return True

    # Project managers can only manage their own projects
    if current_staff.role == "project_manager":
        project = await db.query(Project).filter(
            Project.id == project_id,
            Project.manager_id == current_staff.id
        ).first()
        return project is not None

    return False


# Task-specific permissions

async def can_manage_task(
    task_id: str,
    current_staff: Staff = Depends(get_current_active_staff),
    db: Session = Depends(get_db)
) -> bool:
    """
    Check if the current user can manage the specified task.
    """
    # Admins can manage all tasks
    if current_staff.role == "admin":
        return True

    task: Task = await db.query(Task).filter(Task.id == task_id).first()
    if not task:
        return False

    # Project managers can manage tasks in their projects
    if current_staff.role == "project_manager":
        project: Project = await db.query(Project).filter(
            Project.id == task.project_id,
            Project.manager_id == current_staff.id
        ).first()
        return project is not None

    # Field staff can manage tasks assigned to them
    if current_staff.role == "field_staff":
        task: Task = await db.query(Task).filter(Task.id == task_id, Staff.id == current_staff.id).first()

        return task is not None

    return False

# Example usage in routes:
# @router.put("/projects/{project_id}")
# async def update_project(
#     project_id: str,
#     project_data: ProjectUpdate,
#     user: User = Depends(require_project_manager),
#     can_manage: bool = Depends(can_manage_project)
# ):
#     if not can_manage:
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN,
#             detail="You don't have permission to manage this project"
#         )
#     # Update project logic here



# Authentication helper for WebSockets
async def get_current_active_staff_ws(websocket: WebSocket, db: Session):
    """Extract staff info from WebSocket connection"""
    # Get token from query params or headers
    token = None
    if "token" in websocket.query_params:
        token = websocket.query_params["token"]
    elif "authorization" in websocket.headers:
        auth_header = websocket.headers["authorization"]
        if auth_header.startswith("Bearer "):
            token = auth_header.replace("Bearer ", "")
            
    if not token:
        return None
        
    try:
        token_data = AuthService.decode_token(token)
        if not token_data:
            return None
            
        # Get staff from database
        staff = db.query(Staff).filter(Staff.id == token_data.user_id).first()
        if not staff or not staff.profile.is_active:
            return None
            
        return staff
    except Exception as e:
        print(f"Authentication error: {str(e)}")
        return None