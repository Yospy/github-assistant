from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from prism_backend.db import get_session_factory
from prism_backend.reports import generate_weekly_report
from prism_backend.settings import Settings


def build_scheduler(settings: Settings) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="UTC")

    def run_weekly_job() -> None:
        with get_session_factory()() as session:
            generate_weekly_report(session, settings)

    scheduler.add_job(
        run_weekly_job,
        trigger="cron",
        day_of_week=settings.weekly_report_day_of_week,
        hour=settings.weekly_report_hour,
        minute=settings.weekly_report_minute,
        id="weekly-report",
        replace_existing=True,
    )
    return scheduler
