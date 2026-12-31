from time import sleep

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger

from app.core.config.settings import get_settings
from app.core.database.maintenance import guarded_job
from app.core.database.session import SessionLocal
from app.plugins.lottery.application.notification import SCHEDULED_TRIGGER, DltNotificationService
from app.plugins.lottery.application.services import LotteryService
from app.plugins.lottery.domain.sync import DrawSyncCommand
from app.shared.exceptions.base import AppError
from app.shared.exceptions.codes import ErrorCode

_scheduler: BackgroundScheduler | None = None


def start_lottery_scheduler() -> None:
    settings = get_settings()
    if not settings.lottery_dlt_auto_sync_enabled:
        logger.info("DLT auto sync is disabled.")
        return

    global _scheduler
    if _scheduler is not None and _scheduler.running:
        logger.info("DLT auto sync scheduler is already running.")
        return

    scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    scheduler.add_job(
        _run_scheduled_dlt_sync,
        CronTrigger.from_crontab(settings.lottery_dlt_sync_cron, timezone="Asia/Shanghai"),
        id="lottery_dlt_auto_sync",
        name="DLT draw auto sync",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    _scheduler = scheduler
    logger.info("DLT auto sync scheduler started: {}", settings.lottery_dlt_sync_cron)


def stop_lottery_scheduler() -> None:
    global _scheduler
    if _scheduler is None:
        return

    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("DLT auto sync scheduler stopped.")
    _scheduler = None


def get_lottery_scheduler_status() -> dict[str, object]:
    settings = get_settings()
    job = _scheduler.get_job("lottery_dlt_auto_sync") if _scheduler is not None else None
    return {
        "enabled": settings.lottery_dlt_auto_sync_enabled,
        "running": bool(_scheduler is not None and _scheduler.running),
        "cron": settings.lottery_dlt_sync_cron,
        "timezone": "Asia/Shanghai",
        "page_size": settings.lottery_dlt_sync_page_size,
        "next_run_at": job.next_run_time.isoformat() if job and job.next_run_time else None,
    }


def _sync_when_available(service: LotteryService, command: DrawSyncCommand) -> dict[str, object]:
    # Only a guard conflict before the page starts is retryable. Release the
    # read transaction while a concurrent backfill finishes its current page.
    for delay in (2, 4, 8, 15, 30, 60):
        try:
            return service.sync_draws(command)
        except AppError as exc:
            if exc.code != ErrorCode.lottery_sync_already_running:
                raise
            service.repository.db.rollback()
            logger.info("DLT sync slot busy, retrying scheduled draw in {}s", delay)
            sleep(delay)
    return service.sync_draws(command)


@guarded_job
def _run_scheduled_dlt_sync() -> None:
    settings = get_settings()
    db = SessionLocal()
    try:
        logger.info("Starting scheduled DLT draw sync.")
        service = LotteryService(db)
        result = _sync_when_available(
            service,
            DrawSyncCommand(
                sync_type="scheduled",
                page=1,
                page_size=settings.lottery_dlt_sync_page_size,
                force=False,
            )
        )
        logger.info("Scheduled DLT draw sync finished: {}", result)
        DltNotificationService(settings).notify_sync_result(
            service=service,
            result=result,
            trigger_type=SCHEDULED_TRIGGER,
        )
    except Exception as exc:
        logger.exception("Scheduled DLT draw sync failed: {}", exc)
        DltNotificationService(settings).notify_sync_exception(
            trigger_type=SCHEDULED_TRIGGER,
            exc=exc,
        )
    finally:
        db.close()
