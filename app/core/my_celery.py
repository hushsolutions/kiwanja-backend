from celery import Celery
from app.core.config import settings
from celery.schedules import crontab

beat_schedule = {
    'daily-analytics-snapshot': {
        'task': 'app.tasks.celery_tasks.generate_analytics_report',
        'schedule': crontab(hour=0, minute=0),
        'args': ({'period': 'daily'},),
    },
    'weekly-data-cleanup': {
        'task': 'app.tasks.celery_tasks.cleanup_old_data',
        'schedule': crontab(day_of_week=0, hour=1, minute=0),
    },
    'hourly-staff-location-check': {
        'task': 'app.tasks.celery_tasks.check_staff_locations',
        'schedule': crontab(minute=0),  # Every hour
    },
    'daily-project-progress-update': {
        'task': 'app.tasks.celery_tasks.update_project_progress',
        'schedule': crontab(hour=6, minute=0),  # 6 AM
    },
    'overdue-task-notifications': {
        'task': 'app.tasks.celery_tasks.send_overdue_task_notifications',
        'schedule': crontab(hour=9, minute=0),  # 9 AM
    },
}

task_routes = {
    'app.tasks.celery_tasks.generate_analytics_report': {'queue': 'reports'},
    'app.tasks.celery_tasks.export_data': {'queue': 'exports'},
    'app.tasks.celery_tasks.send_bulk_notifications': {'queue': 'notifications'},
    'app.tasks.celery_tasks.cleanup_old_data': {'queue': 'maintenance'},
    'app.tasks.celery_tasks.update_project_progress': {'queue': 'default'},
    'app.tasks.celery_tasks.check_staff_locations': {'queue': 'locations'},
}

celery_app = Celery(
    "kiwanja",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.reports",
        "app.tasks.notifications",
        "app.tasks.analytics"
    ]
)

celery_app.conf.update(
    beat_schedule=beat_schedule,
    task_routes=task_routes,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    worker_max_tasks_per_child=1000,
    broker_connection_retry_on_startup=True
)
