from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import List, Optional
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectUpdate
from uuid import UUID


class ProjectCRUD:
    @staticmethod
    def create(db: Session, *, data: ProjectCreate) -> Project:
        db_project = Project(**data.model_dump())
        db.add(db_project)
        db.commit()
        db.refresh(db_project)
        return db_project

    @staticmethod
    def get(db: Session, project_id: UUID) -> Optional[Project]:
        return db.get(Project, project_id)

    @staticmethod
    def get_multi(
        db: Session,
        *,
        skip: int = 0,
        limit: int = 100,
        manager_id: Optional[UUID] = None,
        status: Optional[str] = None
    ) -> List[Project]:
        query = select(Project)

        if manager_id:
            query = query.where(Project.manager_id == manager_id)
        if status:
            query = query.where(Project.status == status)

        return db.scalars(query.offset(skip).limit(limit)).all()

    @staticmethod
    def update(
        db: Session,
        *,
        db_obj: Project,
        data: ProjectUpdate
    ) -> Project:
        update_data = data.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(db_obj, field, value)

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    @staticmethod
    def delete(db: Session, *, project_id: UUID) -> bool:
        project = db.get(Project, project_id)
        if not project:
            return False
        db.delete(project)
        db.commit()
        return True
