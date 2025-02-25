from typing import Dict, Any, List, Optional
from uuid import UUID
from datetime import datetime


def location_update_event(staff_id: UUID, location: Dict, alerts: Optional[List] = None) -> Dict:
    """Standard location update event format"""
    return {
        "type": "location_update",
        "staff_id": str(staff_id),
        "location": location,
        "alerts": alerts or [],
        "timestamp": datetime.now().isoformat()
    }


def task_update_event(task_id: UUID, status: str, updated_by: UUID) -> Dict:
    """Standard task update event format"""
    return {
        "type": "task_update",
        "task_id": str(task_id),
        "status": status,
        "updated_by": str(updated_by),
        "timestamp": datetime.now().isoformat()
    }


def notification_event(notification_id: UUID, title: str, message: str, severity: str) -> Dict:
    """Standard notification event format"""
    return {
        "type": "notification",
        "id": str(notification_id),
        "title": title,
        "message": message,
        "severity": severity,
        "timestamp": datetime.now().isoformat()
    }
