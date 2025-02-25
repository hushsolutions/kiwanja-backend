import pandas as pd
import json
from typing import List, Dict, Any, Optional
from io import BytesIO
from uuid import UUID
from fastapi import UploadFile
from sqlalchemy.orm import Session
from app.models.project import Project
from app.models.staff import Staff
from app.models.task import Task
from app.schemas.project import ProjectCreate
from app.schemas.staff import StaffCreate
from app.schemas.task import TaskCreate
from app.services.project import ProjectService
from app.services.staff import StaffService
from app.services.task import TaskService
from app.core.cache import RedisCache


class BulkImportExportService:
    @staticmethod
    async def import_staff(
        db: Session,
        file: UploadFile,
        creator_id: UUID
    ) -> Dict[str, Any]:
        """Import staff from CSV or Excel file"""
        # Process the file based on its content type
        if file.content_type == "text/csv":
            df = pd.read_csv(file.file)
        elif file.content_type in [
            "application/vnd.ms-excel",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ]:
            df = pd.read_excel(file.file)
        else:
            raise ValueError("Unsupported file type")

        # Validate columns
        required_columns = ["email", "full_name", "department"]
        if not all(col in df.columns for col in required_columns):
            raise ValueError(f"Missing required columns: {required_columns}")

        # Process staff records
        results = {
            "total": len(df),
            "success": 0,
            "errors": []
        }

        for _, row in df.iterrows():
            try:
                staff_data = StaffCreate(
                    user_id=row.get("user_id"),
                    department=row.get("department"),
                    contact_info=row.get("contact_info"),
                    project_id=row.get("project_id")
                )
                await StaffService.create_staff(db, staff_data)
                results["success"] += 1
            except Exception as e:
                results["errors"].append({
                    "row": row.to_dict(),
                    "error": str(e)
                })

        return results

    @staticmethod
    async def import_tasks(
        db: Session,
        file: UploadFile,
        project_id: UUID,
        creator_id: UUID
    ) -> Dict[str, Any]:
        """Import tasks from CSV or Excel file"""
        # Process the file based on its content type
        if file.content_type == "text/csv":
            df = pd.read_csv(file.file)
        elif file.content_type in [
            "application/vnd.ms-excel",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ]:
            df = pd.read_excel(file.file)
        else:
            raise ValueError("Unsupported file type")

        # Validate columns
        required_columns = ["title", "due_date"]
        if not all(col in df.columns for col in required_columns):
            raise ValueError(f"Missing required columns: {required_columns}")

        # Process task records
        results = {
            "total": len(df),
            "success": 0,
            "errors": []
        }

        for _, row in df.iterrows():
            try:
                task_data = TaskCreate(
                    title=row["title"],
                    description=row.get("description"),
                    status=row.get("status", "pending"),
                    priority=row.get("priority", "medium"),
                    due_date=row["due_date"],
                    project_id=project_id,
                    assigned_to=[]  # Assign later
                )
                await TaskService.create_task(db, task_data)
                results["success"] += 1
            except Exception as e:
                results["errors"].append({
                    "row": row.to_dict(),
                    "error": str(e)
                })

        return results

    @staticmethod
    async def export_staff(
        db: Session,
        file_format: str = "csv"
    ) -> BytesIO:
        """Export staff to CSV or Excel file"""
        staff = await db.query(Staff).all()

        data = []
        for s in staff:
            user = s.user
            data.append({
                "id": str(s.id),
                "user_id": str(s.user_id),
                "email": user.email if user else None,
                "full_name": user.full_name if user else None,
                "department": s.department,
                "contact_info": s.contact_info,
                "status": s.status,
                "project_id": str(s.project_id) if s.project_id else None,
                "created_at": s.created_at.isoformat() if s.created_at else None,
                "updated_at": s.updated_at.isoformat() if s.updated_at else None
            })

        df = pd.DataFrame(data)
        output = BytesIO()

        if file_format == "csv":
            df.to_csv(output, index=False)
        elif file_format == "excel":
            df.to_excel(output, index=False)
        else:
            raise ValueError("Unsupported export format")

        output.seek(0)
        return output

    @staticmethod
    async def export_tasks(
        db: Session,
        project_id: Optional[UUID] = None,
        file_format: str = "csv"
    ) -> BytesIO:
        """Export tasks to CSV or Excel file"""
        query = db.query(Task)
        if project_id:
            query = query.filter(Task.project_id == project_id)

        tasks = await query.all()

        data = []
        for t in tasks:
            assignees = [str(a.user_id) for a in t.assignees]
            data.append({
                "id": str(t.id),
                "project_id": str(t.project_id),
                "title": t.title,
                "description": t.description,
                "status": t.status,
                "priority": t.priority,
                "due_date": t.due_date.isoformat() if t.due_date else None,
                "assigned_to": ",".join(assignees),
                "created_at": t.created_at.isoformat() if t.created_at else None,
                "updated_at": t.updated_at.isoformat() if t.updated_at else None
            })

        df = pd.DataFrame(data)
        output = BytesIO()

        if file_format == "csv":
            df.to_csv(output, index=False)
        elif file_format == "excel":
            df.to_excel(output, index=False)
        else:
            raise ValueError("Unsupported export format")

        output.seek(0)
        return output

    @staticmethod
    def get_import_template(entity_type: str, file_format: str = "csv") -> BytesIO:
        """Get import template for various entity types"""
        templates = {
            "staff": {
                "email": "",
                "full_name": "",
                "department": "",
                "contact_info": "",
                "project_id": ""
            },
            "tasks": {
                "title": "",
                "description": "",
                "status": "pending",
                "priority": "medium",
                "due_date": ""
            }
        }

        template = templates.get(entity_type)
        if not template:
            raise ValueError(f"No template available for {entity_type}")

        df = pd.DataFrame([template])
        output = BytesIO()

        if file_format == "csv":
            df.to_csv(output, index=False)
        elif file_format == "excel":
            df.to_excel(output, index=False)
        else:
            raise ValueError("Unsupported template format")

        output.seek(0)
        return output
