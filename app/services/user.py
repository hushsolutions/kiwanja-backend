from typing import List, Optional, Any
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.utils.auth import get_password_hash
from .base import CRUDBase


class CRUDUser(CRUDBase[User, UserCreate, UserUpdate]):
    def get_by_email(self, db: Session, *, email: str) -> Optional[User]:
        return db.query(User).filter(User.email == email).first()

    def create(self, db: Session, *, obj_in: UserCreate) -> User:
        create_data = obj_in.model_dump(exclude={"password"})
        db_obj = User(
            **create_data,
            password_hash=get_password_hash(obj_in.password)
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(
        self, db: Session, *, db_obj: User, obj_in: UserUpdate
    ) -> User:
        update_data = obj_in.model_dump(exclude_unset=True)
        if "password" in update_data:
            update_data["password_hash"] = get_password_hash(
                update_data.pop("password"))
        return super().update(db, db_obj=db_obj, obj_in=update_data)

    def get_project_members(self, db: Session, *, project_id: Any) -> List[User]:
        return db.query(User).join(User.projects).filter(
            User.projects.any(id=project_id)
        ).all()


crud_user = CRUDUser(User)
