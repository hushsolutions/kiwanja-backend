from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional

from app.core.deps import get_db
from app.middleware.auth import get_current_active_staff, require_project_manager
from app.models.staff import Staff
from app.services.bulk_import_export import BulkImportExportService
from app.core.my_celery import celery_app

router = APIRouter()


@router.post("/import/staff")
async def import_staff(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_user: Staff = Depends(get_current_active_staff)
):
    """Import staff from CSV or Excel file"""
    if file.content_type not in ["text/csv", "application/vnd.ms-excel",
                                 "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"]:
        raise HTTPException(status_code=400, detail="Invalid file format")

    # For large files, process in background
    file_size = file.file.seek(0, 2)
    file.file.seek(0)

    if file_size > 1024 * 1024:  # Larger than 1MB
        # Queue task
        task = celery_app.send_task(
            "app.tasks.my_celery_tasks.import_staff",
            args=[file, current_user.id]
        )
        return {"message": "Import started", "task_id": task.id}

    # Process immediately for smaller files
    results = await BulkImportExportService.import_staff(db, file, current_user.id)
    return results


@router.post("/import/tasks/{project_id}")
async def import_tasks(
    project_id: UUID,
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_user: Staff = Depends(get_current_active_staff)
):
    """Import tasks from CSV or Excel file"""
    if file.content_type not in ["text/csv", "application/vnd.ms-excel",
                                 "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"]:
        raise HTTPException(status_code=400, detail="Invalid file format")

    # For large files, process in background
    file_size = file.file.seek(0, 2)
    file.file.seek(0)

    if file_size > 1024 * 1024:  # Larger than 1MB
        # Queue task
        task = celery_app.send_task(
            "app.tasks.celery_tasks.import_tasks",
            args=[file, project_id, current_user.id]
        )
        return {"message": "Import started", "task_id": task.id}

    # Process immediately for smaller files
    results = await BulkImportExportService.import_tasks(db, file, project_id, current_user.id)
    return results


@router.get("/export/staff")
async def export_staff(
    format: str = "csv",
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_user: Staff = Depends(get_current_active_staff)
):
    """Export staff to CSV or Excel file"""
    if format not in ["csv", "excel"]:
        raise HTTPException(status_code=400, detail="Invalid export format")

    output = await BulkImportExportService.export_staff(db, format)

    filename = f"staff_export.{format}"
    media_type = "text/csv" if format == "csv" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    return StreamingResponse(
        output,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/export/tasks")
async def export_tasks(
    project_id: Optional[UUID] = None,
    format: str = "csv",
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_user: Staff = Depends(get_current_active_staff)
):
    """Export tasks to CSV or Excel file"""
    if format not in ["csv", "excel"]:
        raise HTTPException(status_code=400, detail="Invalid export format")

    output = await BulkImportExportService.export_tasks(db, project_id, format)

    filename = f"tasks_export.{format}"
    media_type = "text/csv" if format == "csv" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    return StreamingResponse(
        output,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/templates/{entity_type}")
async def get_import_template(
    entity_type: str,
    format: str = "csv",
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_user: Staff = Depends(get_current_active_staff)
):
    """Get import template for various entity types"""
    if entity_type not in ["staff", "tasks"]:
        raise HTTPException(status_code=400, detail="Invalid entity type")

    if format not in ["csv", "excel"]:
        raise HTTPException(status_code=400, detail="Invalid template format")

    output = BulkImportExportService.get_import_template(entity_type, format)

    filename = f"{entity_type}_template.{format}"
    media_type = "text/csv" if format == "csv" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    return StreamingResponse(
        output,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
