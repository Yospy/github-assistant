from __future__ import annotations

from datetime import UTC, datetime, timedelta

from prism_backend.db import get_session_factory
from prism_backend.reports import generate_weekly_report
from prism_backend.settings import get_settings


def _iso_days_ago(days: int, hours: int = 0) -> str:
    return (datetime.now(UTC) - timedelta(days=days, hours=hours)).isoformat()


def test_weekly_report_generation_without_openai(client):
    webhook_payload = {
        "action": "opened",
        "installation": {"id": 999, "account": {"login": "yashwadgave"}, "target_type": "User"},
        "repository": {
            "id": 42,
            "name": "prism",
            "full_name": "yashwadgave/prism",
            "private": True,
            "html_url": "https://github.com/yashwadgave/prism",
            "default_branch": "main",
            "updated_at": "2026-03-14T10:00:00Z",
            "owner": {"login": "yashwadgave"},
        },
        "pull_request": {
            "id": 1001,
            "number": 7,
            "title": "Add weekly report endpoint",
            "state": "open",
            "html_url": "https://github.com/yashwadgave/prism/pull/7",
            "created_at": _iso_days_ago(1, 1),
            "updated_at": _iso_days_ago(1),
            "merged": False,
            "draft": False,
            "user": {"login": "yashwadgave"},
        },
    }

    import hashlib
    import hmac
    import json

    body = json.dumps(webhook_payload).encode("utf-8")
    signature = "sha256=" + hmac.new(b"test-secret", body, hashlib.sha256).hexdigest()
    client.post(
        "/webhooks/github",
        content=body,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-GitHub-Delivery": "delivery-report",
            "X-Hub-Signature-256": signature,
            "Content-Type": "application/json",
        },
    )

    response = client.post("/reports/weekly/generate")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"generated", "generated_without_ai"}
    assert payload["metrics"]["authored_pull_requests_opened"] == 1

    latest = client.get("/reports/weekly/latest")
    assert latest.status_code == 200
    assert latest.json()["id"] == payload["id"]


def test_weekly_report_respects_explicit_end_date(client):
    webhook_payload = {
        "action": "opened",
        "installation": {"id": 999, "account": {"login": "yashwadgave"}, "target_type": "User"},
        "repository": {
            "id": 42,
            "name": "prism",
            "full_name": "yashwadgave/prism",
            "private": True,
            "html_url": "https://github.com/yashwadgave/prism",
            "default_branch": "main",
            "updated_at": "2026-03-14T10:00:00Z",
            "owner": {"login": "yashwadgave"},
        },
        "pull_request": {
            "id": 1002,
            "number": 8,
            "title": "Historical PR",
            "state": "closed",
            "html_url": "https://github.com/yashwadgave/prism/pull/8",
            "created_at": "2026-02-10T10:00:00Z",
            "updated_at": "2026-02-11T10:05:00Z",
            "merged_at": "2026-02-11T11:00:00Z",
            "merged": True,
            "draft": False,
            "user": {"login": "yashwadgave"},
        },
    }

    import hashlib
    import hmac
    import json

    body = json.dumps(webhook_payload).encode("utf-8")
    signature = "sha256=" + hmac.new(b"test-secret", body, hashlib.sha256).hexdigest()
    client.post(
        "/webhooks/github",
        content=body,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-GitHub-Delivery": "delivery-historical-report",
            "X-Hub-Signature-256": signature,
            "Content-Type": "application/json",
        },
    )

    with get_session_factory()() as session:
        report = generate_weekly_report(
            session,
            get_settings(),
            end_date=datetime(2026, 2, 12, 0, 0, tzinfo=UTC),
            use_ai=False,
        )

    assert report.metrics_json["authored_pull_requests_opened"] == 1
    assert report.metrics_json["authored_pull_requests_merged"] == 1
    assert report.metrics_json["window_end"] == "2026-02-12T00:00:00+00:00"
