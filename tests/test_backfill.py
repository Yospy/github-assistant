from __future__ import annotations

import pytest

from prism_backend.db import get_session_factory
from prism_backend.github_app import GitHubAppClient
from prism_backend.models import SyncRun


def test_backfill_populates_data(client, monkeypatch):
    monkeypatch.setattr(
        GitHubAppClient,
        "get_installation_id",
        lambda self: 999,
    )
    monkeypatch.setattr(
        GitHubAppClient,
        "list_installation_repositories",
        lambda self: [
            {
                "id": 42,
                "name": "prism",
                "full_name": "yashwadgave/prism",
                "private": True,
                "html_url": "https://github.com/yashwadgave/prism",
                "default_branch": "main",
                "updated_at": "2026-03-14T10:00:00Z",
                "owner": {"login": "yashwadgave"},
            }
        ],
    )
    monkeypatch.setattr(
        GitHubAppClient,
        "list_pull_requests",
        lambda self, repo_full_name: [
            {
                "id": 1001,
                "number": 7,
                "title": "Backfill PR",
                "state": "closed",
                "html_url": "https://github.com/yashwadgave/prism/pull/7",
                "created_at": "2026-03-13T10:00:00Z",
                "updated_at": "2026-03-14T10:00:00Z",
                "merged_at": "2026-03-14T12:00:00Z",
                "merged": True,
                "user": {"login": "yashwadgave"},
            }
        ],
    )
    monkeypatch.setattr(
        GitHubAppClient,
        "list_pull_request_reviews",
        lambda self, repo_full_name, pull_number: [
            {
                "id": 2001,
                "state": "APPROVED",
                "submitted_at": "2026-03-14T12:30:00Z",
                "user": {"login": "yashwadgave"},
            }
        ],
    )
    monkeypatch.setattr(
        GitHubAppClient,
        "list_pull_request_review_comments",
        lambda self, repo_full_name, pull_number: [],
    )
    monkeypatch.setattr(
        GitHubAppClient,
        "list_issues",
        lambda self, repo_full_name, since=None: [
            {
                "id": 3001,
                "number": 4,
                "title": "Track webhook retries",
                "state": "open",
                "html_url": "https://github.com/yashwadgave/prism/issues/4",
                "created_at": "2026-03-14T09:00:00Z",
                "updated_at": "2026-03-14T09:15:00Z",
                "user": {"login": "yashwadgave"},
            }
        ],
    )
    monkeypatch.setattr(
        GitHubAppClient,
        "list_issue_comments",
        lambda self, repo_full_name, issue_number: [
            {
                "id": 4001,
                "body": "Looks good",
                "html_url": "https://github.com/yashwadgave/prism/issues/4#issuecomment-1",
                "created_at": "2026-03-14T09:30:00Z",
                "updated_at": "2026-03-14T09:30:00Z",
                "user": {"login": "yashwadgave"},
            }
        ],
    )

    response = client.post("/sync/backfill", json={"lookback_days": 30})

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["repositories_synced"] == 1
    assert payload["pull_requests_synced"] == 1
    assert payload["issues_synced"] == 1

    repo_response = client.get("/repos")
    assert repo_response.status_code == 200
    assert repo_response.json()[0]["full_name"] == "yashwadgave/prism"


def test_backfill_marks_sync_run_failed_on_error(client, monkeypatch):
    monkeypatch.setattr(GitHubAppClient, "list_installation_repositories", lambda self: [])
    monkeypatch.setattr(GitHubAppClient, "get_installation_id", lambda self: 999)

    def raise_on_pulls(self, repo_full_name):
        raise RuntimeError("github api unavailable")

    monkeypatch.setattr(GitHubAppClient, "list_pull_requests", raise_on_pulls)
    monkeypatch.setattr(
        GitHubAppClient,
        "list_installation_repositories",
        lambda self: [
            {
                "id": 42,
                "name": "prism",
                "full_name": "yashwadgave/prism",
                "private": True,
                "html_url": "https://github.com/yashwadgave/prism",
                "default_branch": "main",
                "updated_at": "2026-03-14T10:00:00Z",
                "owner": {"login": "yashwadgave"},
            }
        ],
    )

    with pytest.raises(RuntimeError, match="github api unavailable"):
        client.post("/sync/backfill", json={"lookback_days": 30})

    with get_session_factory()() as session:
        sync_run = session.query(SyncRun).order_by(SyncRun.id.desc()).first()
        assert sync_run is not None
        assert sync_run.status == "failed"
        assert sync_run.finished_at is not None
        assert sync_run.details_json["error"] == "github api unavailable"
