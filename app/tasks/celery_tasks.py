
from celery import Task
from celery.schedules import crontab
from sqlalchemy.orm import Session
from my_celery import celery_app
from app.core.deps import SessionLocal
from app.services.analytics import AnalyticsService
from app.services.export import ExportService
from app.services.notification import NotificationService


class DatabaseTask(Task):
    _db: Session = None

    @property
    def db(self) -> Session:
        if self._db is None:
            self._db = SessionLocal()
        return self._db

    def after_return(self, *args, **kwargs):
        if self._db is not None:
            self._db.close()
            self._db = None


@celery_app.task(base=DatabaseTask)
def generate_analytics_report(report_config: dict):
    db = generate_analytics_report.db
    try:
        report = AnalyticsService.generate_report(db, report_config)
        if report_config.get("email"):
            NotificationService.send_report_email(report)
        return report
    except Exception as e:
        generate_analytics_report.retry(exc=e, countdown=60)


@celery_app.task(base=DatabaseTask)
def export_data(export_config: dict):
    db = export_data.db
    try:
        return ExportService.export_data(db, export_config)
    except Exception as e:
        export_data.retry(exc=e, countdown=30)


@celery_app.task(base=DatabaseTask)
def send_bulk_notifications(notifications: list):
    db = send_bulk_notifications.db
    try:
        return NotificationService.bulk_create_notifications(db, notifications)
    except Exception as e:
        send_bulk_notifications.retry(exc=e, countdown=30)


@celery_app.task
def cleanup_old_data():
    db = SessionLocal()
    try:
        # Cleanup old notifications
        NotificationService.cleanup_old_notifications(db)
        # Cleanup old location history
        AnalyticsService.cleanup_old_location_data(db)
        # Cleanup old analytics snapshots
        AnalyticsService.cleanup_old_analytics(db)
    finally:
        db.close()

# Schedule periodic tasks


@celery_app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    # Generate daily analytics snapshot
    sender.add_periodic_task(
        crontab(hour=0, minute=0),  # Midnight
        generate_analytics_report.s({"period": "daily"})
    )

    # Cleanup old data weekly
    sender.add_periodic_task(
        crontab(day_of_week=0, hour=1, minute=0),  # Sunday 1 AM
        cleanup_old_data.s()
    )
