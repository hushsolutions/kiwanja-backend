from typing import List, Optional, Any
from sqlalchemy import insert, select
from sqlalchemy.orm import Session
from app.models.project import Project, ProjectStatus
from app.models.project_members import project_members
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse, ProjectMemberBase
from app.services.user import crud_user
from .base import CRUDBase


class CRUDProject(CRUDBase[Project, ProjectCreate, ProjectUpdate]):
    def create(self, db: Session, *, obj_in: ProjectCreate) -> Project:
        # Create project data excluding members
        create_data = obj_in.model_dump(exclude={"members"})
        db_obj = Project(**create_data)

        # First add and commit the project to get its ID
        db.add(db_obj)
        db.flush()

        # Add members if provided
        if obj_in.members:
            for member in obj_in.members:
                # Verify user exists
                user = crud_user.get(db, id=member.user_id)
                if user:
                    # Insert into project_members with role
                    stmt = project_members.insert().values(
                        user_id=member.user_id,
                        project_id=db_obj.id,
                        role=member.role
                    )
                    db.execute(stmt)

        db.commit()
        db.refresh(db_obj)

        # Convert to response model
        return self._to_response_model(db, db_obj)

    def _to_response_model(self, db: Session, project: Project) -> ProjectResponse:
        # Get member roles from the association table
        member_roles = db.execute(
            select(project_members.c.user_id, project_members.c.role)
            .where(project_members.c.project_id == project.id)
        ).fetchall()

        # Create member list with proper format
        members = [
            ProjectMemberBase(user_id=user_id, role=role)
            for user_id, role in member_roles
        ]

        # Create response model
        return ProjectResponse(
            id=project.id,
            name=project.name,
            description=project.description,
            status=project.status,
            progress=project.progress,
            start_date=project.start_date,
            end_date=project.end_date,
            priority=project.priority,
            location=project.location,
            manager_id=project.manager_id,
            members=members,
            created_at=project.created_at,
            updated_at=project.updated_at
        )

    def get(self, db: Session, id: Any) -> Optional[ProjectResponse]:
        project = db.query(self.model).filter(self.model.id == id).first()
        if not project:
            return None
        return self._to_response_model(db, project)

    def get_multi(
        self, db: Session, *, skip: int = 0, limit: int = 100
    ) -> List[ProjectResponse]:
        projects = db.query(self.model).offset(skip).limit(limit).all()
        return [self._to_response_model(db, p) for p in projects]

    def get_by_manager(
        self, db: Session, *, manager_id: Any, skip: int = 0, limit: int = 100
    ) -> List[ProjectResponse]:
        projects = db.query(self.model).filter(
            Project.manager_id == manager_id
        ).offset(skip).limit(limit).all()
        return [self._to_response_model(db, p) for p in projects]

    def get_by_status(
        self, db: Session, *, status: ProjectStatus, skip: int = 0, limit: int = 100
    ) -> List[ProjectResponse]:
        projects = db.query(self.model).filter(
            Project.status == status
        ).offset(skip).limit(limit).all()
        return [self._to_response_model(db, p) for p in projects]


crud_project = CRUDProject(Project)
