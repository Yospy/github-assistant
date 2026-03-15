from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    database_url: str
    github_webhook_configured: bool
    openai_configured: bool
    installation_id_configured: bool


class BackfillRequest(BaseModel):
    lookback_days: int | None = None


class BackfillResponse(BaseModel):
    sync_run_id: int
    status: str
    repositories_synced: int
    pull_requests_synced: int
    issues_synced: int
    started_at: datetime
    finished_at: datetime | None


class SummaryResponse(BaseModel):
    window_days: int
    authored_pull_requests_opened: int
    authored_pull_requests_merged: int
    reviews_submitted: int
    issue_comments_made: int
    active_repositories: int
    average_pull_request_turnaround_hours: float | None
    review_to_authorship_ratio: float


class RepositorySummary(BaseModel):
    repo_id: int
    full_name: str
    pull_requests_opened: int
    pull_requests_merged: int
    reviews_submitted: int
    issue_comments_made: int
    average_turnaround_hours: float | None


class PullRequestSummary(BaseModel):
    pull_request_id: int
    repo_full_name: str
    number: int
    title: str
    state: str
    merged: bool
    created_at: datetime | None
    merged_at: datetime | None
    turnaround_hours: float | None
    review_count: int
    review_comment_count: int


class WeeklyReportResponse(BaseModel):
    id: int
    window_start: datetime
    window_end: datetime
    status: str
    metrics: dict[str, Any]
    narrative: str | None
    model_name: str | None
    created_at: datetime


class ChatQuestionRequest(BaseModel):
    question: str
    window_days: int = 7


class ChatEvidenceItem(BaseModel):
    category: str
    label: str
    value: str


class ChatAnswerResponse(BaseModel):
    answer: str
    evidence: list[ChatEvidenceItem]
    model_name: str | None
