from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import Depends, FastAPI, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from prism_backend.backfill import run_backfill
from prism_backend.db import get_session, init_db
from prism_backend.metrics import calculate_summary_metrics, list_pull_request_summaries, list_repository_summaries
from prism_backend.models import WeeklyReport
from prism_backend.reports import generate_weekly_report
from prism_backend.chat import answer_question
from prism_backend.schemas import (
    BackfillRequest,
    BackfillResponse,
    ChatAnswerResponse,
    ChatQuestionRequest,
    HealthResponse,
    PullRequestSummary,
    RepositorySummary,
    SummaryResponse,
    WeeklyReportResponse,
)
from prism_backend.scheduler import build_scheduler
from prism_backend.settings import Settings, get_settings
from prism_backend.webhooks import process_webhook


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    init_db()
    scheduler = build_scheduler(settings)
    scheduler.start()
    app.state.scheduler = scheduler
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="PRism Backend", version="0.1.0", lifespan=lifespan)


@app.get("/health", response_model=HealthResponse)
def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        database_url=settings.database_url,
        github_webhook_configured=bool(settings.github_webhook_url),
        openai_configured=bool(settings.openai_api_key),
        installation_id_configured=bool(settings.github_app_installation_id),
    )


@app.post("/webhooks/github")
async def github_webhook(
    request: Request,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
):
    body = await request.body()
    payload = await request.json()
    delivery = process_webhook(session, request, body, payload, settings.github_app_id, settings.github_webhook_secret)
    return {"status": "accepted", "delivery_id": delivery.delivery_id, "normalized": delivery.normalized}


@app.post("/sync/backfill", response_model=BackfillResponse)
def backfill(
    request: BackfillRequest,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> BackfillResponse:
    result = run_backfill(session, settings, request.lookback_days)
    return BackfillResponse(**result)


@app.get("/activity/summary", response_model=SummaryResponse)
def activity_summary(
    window_days: int = Query(default=7, ge=1, le=365),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> SummaryResponse:
    summary = calculate_summary_metrics(session, settings.github_username, window_days)
    return SummaryResponse(window_days=window_days, **summary.__dict__)


@app.get("/repos", response_model=list[RepositorySummary])
def repositories(
    window_days: int = Query(default=30, ge=1, le=365),
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> list[RepositorySummary]:
    return [RepositorySummary(**repo) for repo in list_repository_summaries(session, settings.github_username, window_days)]


@app.get("/prs", response_model=list[PullRequestSummary])
def pull_requests(
    window_days: int = Query(default=30, ge=1, le=365),
    repo_full_name: str | None = None,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> list[PullRequestSummary]:
    return [
        PullRequestSummary(**pr)
        for pr in list_pull_request_summaries(session, settings.github_username, window_days, repo_full_name)
    ]


@app.post("/reports/weekly/generate", response_model=WeeklyReportResponse)
def weekly_generate(
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> WeeklyReportResponse:
    report = generate_weekly_report(session, settings)
    return WeeklyReportResponse(
        id=report.id,
        window_start=report.window_start,
        window_end=report.window_end,
        status=report.status,
        metrics=report.metrics_json,
        narrative=report.narrative,
        model_name=report.model_name,
        created_at=report.created_at,
    )


def _to_weekly_report_response(report: WeeklyReport) -> WeeklyReportResponse:
    return WeeklyReportResponse(
        id=report.id,
        window_start=report.window_start,
        window_end=report.window_end,
        status=report.status,
        metrics=report.metrics_json,
        narrative=report.narrative,
        model_name=report.model_name,
        created_at=report.created_at,
    )


@app.get("/reports/weekly/latest", response_model=WeeklyReportResponse | None)
def latest_weekly_report(session: Session = Depends(get_session)) -> WeeklyReportResponse | None:
    report = session.scalar(select(WeeklyReport).order_by(WeeklyReport.created_at.desc()).limit(1))
    if report is None:
        return None
    return _to_weekly_report_response(report)


@app.get("/reports/weekly", response_model=list[WeeklyReportResponse])
def weekly_reports(
    limit: int = Query(default=10, ge=1, le=50),
    session: Session = Depends(get_session),
) -> list[WeeklyReportResponse]:
    reports = session.scalars(
        select(WeeklyReport).order_by(WeeklyReport.created_at.desc()).limit(limit)
    ).all()
    return [_to_weekly_report_response(report) for report in reports]


@app.post("/chat/ask", response_model=ChatAnswerResponse)
def chat_ask(
    request: ChatQuestionRequest,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> ChatAnswerResponse:
    return answer_question(session, settings, request.question, request.window_days)
