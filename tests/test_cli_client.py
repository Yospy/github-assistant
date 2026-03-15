from __future__ import annotations

import pytest
import respx
from httpx import Response

from prism_cli.config import CLISettings
from prism_cli.client import BackendClient


def test_cli_settings_defaults():
    settings = CLISettings(
        PRISM_BACKEND_URL="http://localhost:9999",
        PRISM_HTTP_TIMEOUT_SECONDS=10,
    )
    assert settings.backend_base_url == "http://localhost:9999"
    assert settings.http_timeout_seconds == 10


def test_cli_settings_env_defaults():
    settings = CLISettings()
    assert settings.backend_base_url == "http://127.0.0.1:8000"
    assert settings.http_timeout_seconds == 30


@respx.mock
def test_get_health():
    health_data = {
        "status": "ok",
        "database_url": "sqlite:///test.db",
        "github_webhook_configured": True,
        "openai_configured": False,
        "installation_id_configured": False,
    }
    respx.get("http://127.0.0.1:8000/health").mock(
        return_value=Response(200, json=health_data)
    )
    with BackendClient() as client:
        result = client.get_health()
    assert result["status"] == "ok"


@respx.mock
def test_run_backfill():
    backfill_data = {
        "sync_run_id": 1,
        "status": "completed",
        "repositories_synced": 3,
        "pull_requests_synced": 10,
        "issues_synced": 5,
        "started_at": "2026-03-15T00:00:00Z",
        "finished_at": "2026-03-15T00:01:00Z",
    }
    respx.post("http://127.0.0.1:8000/sync/backfill").mock(
        return_value=Response(200, json=backfill_data)
    )
    with BackendClient() as client:
        result = client.run_backfill(30)
    assert result["status"] == "completed"
    assert result["repositories_synced"] == 3


@respx.mock
def test_get_summary():
    summary_data = {
        "window_days": 7,
        "authored_pull_requests_opened": 5,
        "authored_pull_requests_merged": 3,
        "reviews_submitted": 2,
        "issue_comments_made": 1,
        "active_repositories": 2,
        "average_pull_request_turnaround_hours": 12.5,
        "review_to_authorship_ratio": 0.4,
    }
    respx.get("http://127.0.0.1:8000/activity/summary").mock(
        return_value=Response(200, json=summary_data)
    )
    with BackendClient() as client:
        result = client.get_summary(7)
    assert result["authored_pull_requests_opened"] == 5


@respx.mock
def test_list_repos():
    repos_data = [
        {
            "repo_id": 1,
            "full_name": "owner/repo1",
            "pull_requests_opened": 3,
            "pull_requests_merged": 2,
            "reviews_submitted": 1,
            "issue_comments_made": 0,
            "average_turnaround_hours": 8.0,
        }
    ]
    respx.get("http://127.0.0.1:8000/repos").mock(
        return_value=Response(200, json=repos_data)
    )
    with BackendClient() as client:
        result = client.list_repos(30)
    assert len(result) == 1
    assert result[0]["full_name"] == "owner/repo1"


@respx.mock
def test_list_prs():
    prs_data = [
        {
            "pull_request_id": 1,
            "repo_full_name": "owner/repo1",
            "number": 42,
            "title": "Fix bug",
            "state": "closed",
            "merged": True,
            "created_at": "2026-03-10T00:00:00Z",
            "merged_at": "2026-03-11T00:00:00Z",
            "turnaround_hours": 24.0,
            "review_count": 2,
            "review_comment_count": 1,
        }
    ]
    respx.get("http://127.0.0.1:8000/prs").mock(
        return_value=Response(200, json=prs_data)
    )
    with BackendClient() as client:
        result = client.list_prs(30, "owner/repo1")
    assert len(result) == 1
    assert result[0]["number"] == 42


@respx.mock
def test_get_latest_report():
    report_data = {
        "id": 1,
        "window_start": "2026-03-08T00:00:00Z",
        "window_end": "2026-03-15T00:00:00Z",
        "status": "generated",
        "metrics": {"authored_pull_requests_opened": 5},
        "narrative": "Good week.",
        "model_name": "gpt-4.1-mini",
        "created_at": "2026-03-15T00:00:00Z",
    }
    respx.get("http://127.0.0.1:8000/reports/weekly/latest").mock(
        return_value=Response(200, json=report_data)
    )
    with BackendClient() as client:
        result = client.get_latest_report()
    assert result is not None
    assert result["id"] == 1


@respx.mock
def test_get_latest_report_none():
    respx.get("http://127.0.0.1:8000/reports/weekly/latest").mock(
        return_value=Response(200, text="null")
    )
    with BackendClient() as client:
        result = client.get_latest_report()
    assert result is None


@respx.mock
def test_generate_report():
    report_data = {
        "id": 2,
        "window_start": "2026-03-08T00:00:00Z",
        "window_end": "2026-03-15T00:00:00Z",
        "status": "generated",
        "metrics": {},
        "narrative": None,
        "model_name": None,
        "created_at": "2026-03-15T00:00:00Z",
    }
    respx.post("http://127.0.0.1:8000/reports/weekly/generate").mock(
        return_value=Response(200, json=report_data)
    )
    with BackendClient() as client:
        result = client.generate_report()
    assert result["id"] == 2


@respx.mock
def test_list_reports():
    reports_data = [
        {
            "id": 1,
            "window_start": "2026-03-08T00:00:00Z",
            "window_end": "2026-03-15T00:00:00Z",
            "status": "generated",
            "metrics": {},
            "narrative": None,
            "model_name": None,
            "created_at": "2026-03-15T00:00:00Z",
        }
    ]
    respx.get("http://127.0.0.1:8000/reports/weekly").mock(
        return_value=Response(200, json=reports_data)
    )
    with BackendClient() as client:
        result = client.list_reports(5)
    assert len(result) == 1


@respx.mock
def test_ask_question():
    answer_data = {
        "answer": "You opened 5 PRs this week.",
        "evidence": [
            {"category": "Summary", "label": "PRs Opened", "value": "5"}
        ],
        "model_name": "gpt-4.1-mini",
    }
    respx.post("http://127.0.0.1:8000/chat/ask").mock(
        return_value=Response(200, json=answer_data)
    )
    with BackendClient() as client:
        result = client.ask_question("What did I do?", 7)
    assert result["answer"] == "You opened 5 PRs this week."
