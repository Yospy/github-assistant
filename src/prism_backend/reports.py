from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

from openai import OpenAI
from sqlalchemy.orm import Session

from prism_backend.metrics import calculate_summary_metrics_for_range
from prism_backend.models import WeeklyReport
from prism_backend.settings import Settings


def _weekly_window(end_date: datetime | None = None) -> tuple[datetime, datetime]:
    window_end = end_date or datetime.now(UTC)
    window_start = window_end - timedelta(days=7)
    return window_start, window_end


def _build_prompt(username: str, metrics: dict) -> str:
    metrics_json = json.dumps(metrics, indent=2, default=str)
    return (
        f"You are generating a concise weekly engineering summary for {username}.\n"
        "Use only the provided structured metrics. Do not invent activity.\n"
        "Highlight what shipped, which repos mattered most, and whether review or maintenance work dominated.\n"
        f"Metrics:\n{metrics_json}"
    )


def generate_weekly_report(
    session: Session,
    settings: Settings,
    end_date: datetime | None = None,
    use_ai: bool = True,
) -> WeeklyReport:
    window_start, window_end = _weekly_window(end_date=end_date)
    metrics = calculate_summary_metrics_for_range(session, settings.github_username, window_start, window_end)
    metrics_payload = {
        "authored_pull_requests_opened": metrics.authored_pull_requests_opened,
        "authored_pull_requests_merged": metrics.authored_pull_requests_merged,
        "reviews_submitted": metrics.reviews_submitted,
        "issue_comments_made": metrics.issue_comments_made,
        "active_repositories": metrics.active_repositories,
        "average_pull_request_turnaround_hours": metrics.average_pull_request_turnaround_hours,
        "review_to_authorship_ratio": metrics.review_to_authorship_ratio,
        "window_start": window_start.isoformat(),
        "window_end": window_end.isoformat(),
    }

    narrative = None
    status = "generated"
    model_name = None
    if use_ai and settings.openai_api_key:
        try:
            client = OpenAI(api_key=settings.openai_api_key)
            response = client.responses.create(
                model=settings.openai_model,
                input=_build_prompt(settings.github_username, metrics_payload),
            )
            narrative = response.output_text
            model_name = settings.openai_model
        except Exception:
            status = "generated_without_ai"

    report = WeeklyReport(
        window_start=window_start,
        window_end=window_end,
        status=status,
        metrics_json=metrics_payload,
        narrative=narrative,
        model_name=model_name,
    )
    session.add(report)
    session.commit()
    session.refresh(report)
    return report
