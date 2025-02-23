from typing import List, Optional, Callable
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import OAuth2PasswordBearer, SecurityScopes
from jose import JWTError
from sqlalchemy.orm import Session
from pydantic import ValidationError

from app.core.config import settings
from app.core.deps import get_db
from app.models.project import Project
from app.models.task import Task, TaskAssignment
from app.models.user import User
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


async def get_current_user(
    security_scopes: SecurityScopes,
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
) -> User:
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
        token_data = AuthService.decode_token(token)

        if token_data is None:
            raise credentials_exception

        # Check if the token contains required scopes
        if security_scopes.scopes:
            if token_data.role not in security_scopes.scopes:
                raise permissions_exception

        # Get user from database
        user = await db.query(User).filter(User.id == token_data.user_id).first()
        if user is None:
            raise credentials_exception

        return user

    except (JWTError, ValidationError):
        raise credentials_exception


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Get the current authenticated user and verify they are active.
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user


def has_required_role(required_roles: List[str]) -> Callable:
    """
    Create a dependency that checks if the current user has one of the required roles.
    """
    async def role_checker(
        current_user: User = Security(
            get_current_user,
            scopes=required_roles
        )
    ) -> User:
        if current_user.role not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operation not permitted for your role"
            )
        return current_user

    return role_checker


# Specific role checks
require_admin = has_required_role(["admin"])
require_project_manager = has_required_role(["admin", "project_manager"])
require_field_staff = has_required_role(
    ["admin", "project_manager", "field_staff"])

# Project-specific permissions


async def can_manage_project(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> bool:
    """
    Check if the current user can manage the specified project.
    """
    # Admins can manage all projects
    if current_user.role == "admin":
        return True

    # Project managers can only manage their own projects
    if current_user.role == "project_manager":
        project = await db.query(Project).filter(
            Project.id == project_id,
            Project.manager_id == current_user.id
        ).first()
        return project is not None

    return False

# Task-specific permissions


async def can_manage_task(
    task_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> bool:
    """
    Check if the current user can manage the specified task.
    """
    # Admins can manage all tasks
    if current_user.role == "admin":
        return True

    task = await db.query(Task).filter(Task.id == task_id).first()
    if not task:
        return False

    # Project managers can manage tasks in their projects
    if current_user.role == "project_manager":
        project = await db.query(Project).filter(
            Project.id == task.project_id,
            Project.manager_id == current_user.id
        ).first()
        return project is not None

    # Field staff can manage tasks assigned to them
    if current_user.role == "field_staff":
        assignment = await db.query(TaskAssignment).filter(
            TaskAssignment.task_id == task_id,
            TaskAssignment.user_id == current_user.id
        ).first()
        return assignment is not None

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


def check_roles(allowed_roles: List[str]):
    """
    Create a dependency that checks if the current user has one of the allowed roles.

    Args:
        allowed_roles: List of role names that are allowed to access the endpoint

    Returns:
        Dependency function that validates user roles

    Raises:
        HTTPException: If user's role is not in allowed_roles
    """
    async def role_checker(current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation not permitted. Required roles: {', '.join(allowed_roles)}"
            )
        return current_user
    return role_checker


# Pre-defined role checks for common scenarios
check_admin = check_roles(["admin"])
check_manager = check_roles(["admin", "project_manager"])
check_field_staff = check_roles(["admin", "project_manager", "field_staff"])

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
