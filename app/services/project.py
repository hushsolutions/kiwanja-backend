from typing import List, Optional, Tuple
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.models.project import Project, ProjectMember
from app.models.user import User
from app.models.task import Task
from app.schemas.project import (
    ProjectCreate, ProjectUpdate, ProjectFilters,
    ProjectMemberCreate, ProjectMemberUpdate
)


class ProjectService:
    @staticmethod
    async def create_project(db: Session, project_data: ProjectCreate) -> Project:
        # Create project
        db_project = Project(
            name=project_data.name,
            description=project_data.description,
            status=project_data.status,
            priority=project_data.priority,
            start_date=project_data.start_date,
            end_date=project_data.end_date,
            location=project_data.location,
            manager_id=project_data.manager_id
        )
        db.add(db_project)
        await db.flush()  # Get the project ID without committing

        # Add manager as project member
        manager_member = ProjectMember(
            project_id=db_project.id,
            user_id=project_data.manager_id,
            role="manager"
        )
        db.add(manager_member)

        # Add other members if provided
        if project_data.members:
            for user_id in project_data.members:
                if user_id != project_data.manager_id:  # Skip if already added as manager
                    member = ProjectMember(
                        project_id=db_project.id,
                        user_id=user_id,
                        role="member"
                    )
                    db.add(member)

        await db.commit()
        await db.refresh(db_project)
        return db_project

    @staticmethod
    async def update_project(
        db: Session,
        project_id: UUID,
        project_data: ProjectUpdate
    ) -> Optional[Project]:
        db_project = await db.query(Project).filter(Project.id == project_id).first()
        if not db_project:
            return None

        # Update project attributes
        for field, value in project_data.model_dump(exclude_unset=True).items():
            setattr(db_project, field, value)

        await db.commit()
        await db.refresh(db_project)
        return db_project

    @staticmethod
    async def delete_project(db: Session, project_id: UUID) -> bool:
        db_project = await db.query(Project).filter(Project.id == project_id).first()
        if not db_project:
            return False

        await db.delete(db_project)
        await db.commit()
        return True

    @staticmethod
    async def get_project(db: Session, project_id: UUID) -> Optional[Project]:
        return await db.query(Project).filter(Project.id == project_id).first()

    @staticmethod
    async def get_projects(
        db: Session,
        filters: ProjectFilters,
        skip: int = 0,
        limit: int = 100
    ) -> Tuple[List[Project], int]:
        query = db.query(Project)

        # Apply filters
        if filters.search:
            search = f"%{filters.search}%"
            query = query.filter(
                or_(
                    Project.name.ilike(search),
                    Project.description.ilike(search)
                )
            )
        if filters.status:
            query = query.filter(Project.status == filters.status)
        if filters.priority:
            query = query.filter(Project.priority == filters.priority)
        if filters.start_date:
            query = query.filter(Project.start_date >= filters.start_date)
        if filters.end_date:
            query = query.filter(Project.end_date <= filters.end_date)
        if filters.manager_id:
            query = query.filter(Project.manager_id == filters.manager_id)

        # Get total count for pagination
        total = await query.count()

        # Apply pagination
        query = query.offset(skip).limit(limit)

        return await query.all(), total

    @staticmethod
    async def add_project_member(
        db: Session,
        project_id: UUID,
        member_data: ProjectMemberCreate
    ) -> Optional[ProjectMember]:
        # Check if project exists
        project = await db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return None

        # Check if member already exists
        existing_member = await db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == member_data.user_id
        ).first()
        if existing_member:
            return None

        # Create new member
        db_member = ProjectMember(
            project_id=project_id,
            user_id=member_data.user_id,
            role=member_data.role
        )
        db.add(db_member)
        await db.commit()
        await db.refresh(db_member)
        return db_member

    @staticmethod
    async def update_project_member(
        db: Session,
        project_id: UUID,
        user_id: UUID,
        member_data: ProjectMemberUpdate
    ) -> Optional[ProjectMember]:
        db_member: ProjectMember = await db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id
        ).first()

        if not db_member:
            return None

        db_member.role = member_data.role
        await db.commit()
        await db.refresh(db_member)
        return db_member

    @staticmethod
    async def remove_project_member(
        db: Session,
        project_id: UUID,
        user_id: UUID
    ) -> bool:
        db_member = await db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id
        ).first()

        if not db_member:
            return False

        await db.delete(db_member)
        await db.commit()
        return True

    @staticmethod
    async def get_project_members(
        db: Session,
        project_id: UUID
    ) -> List[ProjectMember]:
        return await db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id
        ).all()

    @staticmethod
    async def update_project_progress(db: Session, project_id: UUID) -> None:
        """Update project progress based on task completion"""
        project: Project = await db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return

        # Get task statistics
        tasks = await db.query(Task).filter(Task.project_id == project_id).all()
        total_tasks = len(tasks)
        if total_tasks == 0:
            project.progress = 0
            await db.commit()
            return

        completed_tasks = len(
            [t for t in tasks if t.status == Task.status.completed])
        progress = (completed_tasks / total_tasks) * 100
        project.progress = progress
        await db.commit()
