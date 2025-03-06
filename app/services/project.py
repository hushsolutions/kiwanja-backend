from typing import List, Optional, Tuple
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import text

from app.models.project import Project
from app.models.staff import Staff
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectFilters
from app.models.task import Task

class ProjectService:
    @staticmethod
    def create_project(db: AsyncSession, project_data: ProjectCreate, staff: Staff) -> Project:
        """Create a new project"""
        db_project = Project(
            name=project_data.name,
            description=project_data.description,
            status=project_data.status,
            priority=project_data.priority,
            location=project_data.location,
            start_date=project_data.start_date,
            end_date=project_data.end_date,
            manager_id=staff.id
        )

        try:
            db.add(db_project)
            db.flush()
        except Exception as e:
            db.rollback()
            raise e

        db.commit()
        db.refresh(db_project)
        return db_project

    @staticmethod
    def get_project(db: AsyncSession, project_id: str) -> Optional[Project]:
        """Get a project by ID"""
        stmt = select(Project).where(Project.id == project_id).options(
            selectinload(Project.staffs)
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
        update_data = project_data.model_dump(exclude_unset=True)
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
        db: AsyncSession, project: Project, staff_id: str
    ) -> Optional[Project]:
        """Add a member to a project"""
        # Get staff
        staff_stmt = select(Staff).where(Staff.id == staff_id)
        staff_result = await db.execute(staff_stmt)
        staff = staff_result.scalars().first()
        
        if not staff:
            return None
            
        # Add staff if not already in project
        if staff not in project.staffs:
            project.staffs.append(staff)
            await db.commit()
            await db.refresh(project)
            
        return project

    @staticmethod
    async def remove_member(
        db: AsyncSession, project: Project, staff_id: str
    ) -> Optional[Project]:
        """Remove a member from a project"""
        # check if the staff is in the project
        if staff_id not in [staff.id for staff in project.staffs]:
            return None
        
        # Find the staff in staffs
        for staff in project.staffs:
            if staff.id == staff_id:
                project.staffs.remove(staff)
                await db.commit()
                await db.refresh(project)
                break
                
        return project

    @staticmethod
    def get_projects(
        db: AsyncSession, 
        current_staff: Staff,
        filters: ProjectFilters, 
        skip: int = 0, 
        limit: int = 100
    ) -> Tuple[List[Project], int]:
        """Get projects with optional filtering"""
        
        if not current_staff.managed_projects:
            return [], 0
        
        project_ids = [project.id for project in current_staff.managed_projects]


        # Build filter conditions
        conditions = []

        if project_ids:
            conditions.append(Project.id.in_(project_ids))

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
        
        # Execute total count first
        count_stmt = select(func.count(Project.id)).where(filter_condition)
        count_result = db.execute(count_stmt)
        total = count_result.scalar()
        
        # Build main query with pagination
        query = (
            select(Project)
            .options(selectinload(Project.staffs))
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
        project: Project = result.scalars().first()

        if not project:
            return

        # get all tasks for the project
        tasks = project.tasks

        # calculate the progress of the project
        total_tasks = len(tasks)
        completed_tasks = sum(1 for task in tasks if task.status == "completed")
        progress = 0 if total_tasks == 0 else (completed_tasks / total_tasks) * 100

        # update the project progress   
        project.progress = progress
        db.commit()
        db.refresh(project)
