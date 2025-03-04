from typing import List, Optional, Tuple
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import text

from app.models.project import Project
from app.models.profile import User
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectFilters
from app.models.task import Task

class ProjectService:
    @staticmethod
    def create_project(db: AsyncSession, project_data: ProjectCreate, user_id: str) -> Project:
        """Create a new project"""
        db_project = Project(
            name=project_data.name,
            description=project_data.description,
            status=project_data.status,
            priority=project_data.priority,
            location=project_data.location,
            start_date=project_data.start_date,
            end_date=project_data.end_date,
            manager_id=user_id,
        )
        db.add(db_project)
        db.commit()
        db.refresh(db_project)
        return db_project

    @staticmethod
    def get_project(db: AsyncSession, project_id: str) -> Optional[Project]:
        """Get a project by ID"""
        stmt = select(Project).where(Project.id == project_id).options(
            selectinload(Project.members)
        )
        result = db.execute(stmt)
        return result.scalars().first()

    @staticmethod
    def update_project(
        db: AsyncSession, project_id: str, project_data: ProjectUpdate
    ) -> Optional[Project]:
        """Update a project"""
        stmt = select(Project).where(Project.id == project_id)
        result = db.execute(stmt)
        db_project = result.scalars().first()
        
        if not db_project:
            return None
            
        # Update project attributes
        update_data = project_data.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_project, key, value)
            
        db.commit()
        db.refresh(db_project)
        return db_project

    @staticmethod
    async def delete_project(db: AsyncSession, project_id: str) -> bool:
        """Delete a project"""
        stmt = select(Project).where(Project.id == project_id)
        result = await db.execute(stmt)
        db_project = result.scalars().first()
        
        if not db_project:
            return False
            
        await db.delete(db_project)
        await db.commit()
        return True

    @staticmethod
    async def add_member(
        db: AsyncSession, project_id: str, user_id: str
    ) -> Optional[Project]:
        """Add a member to a project"""
        # Get project
        project_stmt = select(Project).where(Project.id == project_id).options(
            selectinload(Project.members)
        )
        project_result = await db.execute(project_stmt)
        project = project_result.scalars().first()
        
        if not project:
            return None
            
        # Get user
        user_stmt = select(User).where(User.id == user_id)
        user_result = await db.execute(user_stmt)
        user = user_result.scalars().first()
        
        if not user:
            return None
            
        # Add member if not already in project
        if user not in project.members:
            project.members.append(user)
            await db.commit()
            await db.refresh(project)
            
        return project

    @staticmethod
    async def remove_member(
        db: AsyncSession, project_id: str, user_id: str
    ) -> Optional[Project]:
        """Remove a member from a project"""
        # Get project
        project_stmt = select(Project).where(Project.id == project_id).options(
            selectinload(Project.members)
        )
        project_result = await db.execute(project_stmt)
        project = project_result.scalars().first()
        
        if not project:
            return None
            
        # Find the user in members
        for member in project.members:
            if member.id == user_id:
                project.members.remove(member)
                await db.commit()
                await db.refresh(project)
                break
                
        return project

    @staticmethod
    def get_projects(
        db: AsyncSession, 
        filters: ProjectFilters, 
        skip: int = 0, 
        limit: int = 100
    ) -> Tuple[List[Project], int]:
        """Get projects with optional filtering"""
        # Build filter conditions
        conditions = []
        
        if filters.status:
            conditions.append(Project.status == filters.status)
            
        if filters.priority:
            conditions.append(Project.priority == filters.priority)
            
        if filters.search:
            search = f"%{filters.search}%"
            conditions.append(
                or_(
                    Project.name.ilike(search),
                    Project.description.ilike(search)
                )
            )
        
        # Determine sort order
        sort_by = filters.sort_by or "created_at"
        if sort_by == "name":
            order_by = Project.name
        elif sort_by == "end_date":
            order_by = Project.end_date
        else:  # default to created_at
            order_by = Project.created_at.desc()
        
        # Combine conditions
        filter_condition = and_(*conditions) if conditions else True
        
        # Execute total count first - without using await in a method that returns non-awaitable
        count_stmt = select(func.count(Project.id)).where(filter_condition)
        count_result = db.execute(count_stmt)
        total = count_result.scalar()
        
        # Build main query with pagination
        query = (
            select(Project)
            .options(selectinload(Project.members))
            .where(filter_condition)
            .order_by(order_by)
            .offset(skip)
            .limit(limit)
        )
        
        # Execute main query
        result = db.execute(query)
        projects = result.scalars().all()
        
        return projects, total
    
    @staticmethod
    def update_project_progress(db: AsyncSession, project_id: str) -> None:
        """Update the progress of a project"""
        stmt = select(Project).where(Project.id == project_id)
        result = db.execute(stmt)
        project = result.scalars().first()

        if not project:
            return

        # get all tasks for the project
        tasks = db.query(Task).filter(Task.project_id == project_id).all()

        # calculate the progress of the project
        total_tasks = len(tasks)
        completed_tasks = sum(1 for task in tasks if task.status == "completed")
        progress = 0 if total_tasks == 0 else (completed_tasks / total_tasks) * 100

        # update the project progress   
        project.progress = progress
        db.commit()
        db.refresh(project)
