from typing import List, Optional, Any
from sqlalchemy.orm import Session
from app.models.project import Project, ProjectStatus
from app.schemas.project import ProjectCreate, ProjectUpdate
from .base import CRUDBase


class CRUDProject(CRUDBase[Project, ProjectCreate, ProjectUpdate]):
    def create(self, db: Session, *, obj_in: ProjectCreate) -> Project:
        create_data = obj_in.model_dump(exclude={"members"})
        db_obj = Project(**create_data)

        if obj_in.members:
            from app.services.user import CRUDUser
            for member in obj_in.members:
                user = CRUDUser.get(db, id=member.user_id)
                if user:
                    db_obj.members.append(user)

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def get_by_manager(
        self, db: Session, *, manager_id: Any, skip: int = 0, limit: int = 100
    ) -> List[Project]:
        return db.query(self.model).filter(
            Project.manager_id == manager_id
        ).offset(skip).limit(limit).all()

    def get_by_status(
        self, db: Session, *, status: ProjectStatus, skip: int = 0, limit: int = 100
    ) -> List[Project]:
        return db.query(self.model).filter(
            Project.status == status
        ).offset(skip).limit(limit).all()


crud_project = CRUDProject(Project)
