from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from prism_backend.github_app import GitHubAppClient
from prism_backend.models import (
    Issue,
    IssueComment,
    Installation,
    PullRequest,
    PullRequestReview,
    PullRequestReviewComment,
    Repository,
    SyncCheckpoint,
    SyncRun,
)
from prism_backend.settings import Settings
from prism_backend.webhooks import (
    upsert_installation_from_payload,
    upsert_issue,
    upsert_issue_comment,
    upsert_pull_request,
    upsert_pull_request_review,
    upsert_pull_request_review_comment,
    upsert_repository_from_payload,
)


def _parse_datetime(value: str | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def run_backfill(
    session: Session, settings: Settings, lookback_days: int | None = None
) -> dict[str, int | str | datetime | None]:
    client = GitHubAppClient(settings)
    resolved_days = lookback_days or settings.default_backfill_days
    started_at = datetime.now(UTC)
    sync_run = SyncRun(status="running", lookback_days=resolved_days, details_json={})
    session.add(sync_run)
    session.commit()
    session.refresh(sync_run)

    repositories_synced = 0
    pull_requests_synced = 0
    issues_synced = 0
    since = datetime.now(UTC) - timedelta(days=resolved_days)

    try:
        repositories = client.list_installation_repositories()

        installation_id = client.get_installation_id()
        installation_payload = {
            "id": installation_id,
            "account": {"login": settings.github_username},
            "target_type": "User",
        }
        upsert_installation_from_payload(session, installation_payload, settings.github_app_id)

        for repo_payload in repositories:
            repo = upsert_repository_from_payload(session, repo_payload, installation_id)
            repositories_synced += 1

            pull_requests = client.list_pull_requests(repo.full_name)
            for pull_payload in pull_requests:
                updated_at = _parse_datetime(pull_payload.get("updated_at"))
                if updated_at and updated_at < since:
                    continue
                pr = upsert_pull_request(session, repo, pull_payload)
                pull_requests_synced += 1
                for review_payload in client.list_pull_request_reviews(repo.full_name, pr.number):
                    upsert_pull_request_review(session, repo, pr, review_payload)
                for comment_payload in client.list_pull_request_review_comments(repo.full_name, pr.number):
                    upsert_pull_request_review_comment(session, repo, pr, comment_payload)

            issues = client.list_issues(repo.full_name, since=since)
            for issue_payload in issues:
                issue = upsert_issue(session, repo, issue_payload)
                issues_synced += 1
                for comment_payload in client.list_issue_comments(repo.full_name, issue.number):
                    upsert_issue_comment(session, repo, issue, comment_payload)

            checkpoint = session.get(SyncCheckpoint, repo.id)
            if checkpoint is None:
                checkpoint = SyncCheckpoint(repo_id=repo.id)
                session.add(checkpoint)
            checkpoint.last_backfill_at = datetime.now(UTC)

        sync_run.status = "completed"
        sync_run.finished_at = datetime.now(UTC)
        sync_run.details_json = {
            "repositories_synced": repositories_synced,
            "pull_requests_synced": pull_requests_synced,
            "issues_synced": issues_synced,
        }
        session.commit()
    except Exception as exc:
        sync_run.status = "failed"
        sync_run.finished_at = datetime.now(UTC)
        sync_run.details_json = {
            "repositories_synced": repositories_synced,
            "pull_requests_synced": pull_requests_synced,
            "issues_synced": issues_synced,
            "error": str(exc),
        }
        session.commit()
        raise

    return {
        "sync_run_id": sync_run.id,
        "status": sync_run.status,
        "repositories_synced": repositories_synced,
        "pull_requests_synced": pull_requests_synced,
        "issues_synced": issues_synced,
        "started_at": started_at,
        "finished_at": sync_run.finished_at,
    }
