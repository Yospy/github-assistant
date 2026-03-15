from __future__ import annotations

import hashlib
import hmac
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session

from prism_backend.models import (
    Installation,
    Issue,
    IssueComment,
    PullRequest,
    PullRequestReview,
    PullRequestReviewComment,
    Repository,
    WebhookDelivery,
)


def parse_datetime(value: str | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def verify_webhook_signature(secret: str, body: bytes, signature: str | None) -> bool:
    if not signature:
        return False
    expected = "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def upsert_installation_from_payload(
    session: Session, installation_payload: dict[str, Any] | None, app_id: int
) -> Installation | None:
    if not installation_payload:
        return None
    installation = session.get(Installation, int(installation_payload["id"]))
    if installation is None:
        installation = Installation(id=int(installation_payload["id"]), app_id=app_id, account_login="", target_type="")
        session.add(installation)
    account = installation_payload.get("account") or {}
    installation.account_login = account.get("login", "")
    installation.target_type = installation_payload.get("target_type", "User")
    return installation


def upsert_repository_from_payload(
    session: Session, repository_payload: dict[str, Any] | None, installation_id: int | None
) -> Repository:
    if not repository_payload:
        raise ValueError("Repository payload is required")
    repository = session.get(Repository, int(repository_payload["id"]))
    if repository is None:
        repository = Repository(id=int(repository_payload["id"]), owner_login="", name="", full_name="")
        session.add(repository)
    owner = repository_payload.get("owner") or {}
    repository.installation_id = installation_id
    repository.owner_login = owner.get("login", "")
    repository.name = repository_payload.get("name", "")
    repository.full_name = repository_payload.get("full_name", "")
    repository.private = bool(repository_payload.get("private", True))
    repository.html_url = repository_payload.get("html_url")
    repository.default_branch = repository_payload.get("default_branch")
    repository.updated_at = parse_datetime(repository_payload.get("updated_at")) or datetime.now(UTC)
    return repository


def upsert_pull_request(session: Session, repository: Repository, payload: dict[str, Any]) -> PullRequest:
    pull_request = session.get(PullRequest, int(payload["id"]))
    if pull_request is None:
        pull_request = PullRequest(id=int(payload["id"]), repo_id=repository.id, number=int(payload["number"]), title="", state="")
        session.add(pull_request)
    user = payload.get("user") or {}
    pull_request.repo_id = repository.id
    pull_request.number = int(payload["number"])
    pull_request.title = payload.get("title", "")
    pull_request.state = payload.get("state", "open")
    pull_request.author_login = user.get("login")
    pull_request.html_url = payload.get("html_url")
    pull_request.created_at = parse_datetime(payload.get("created_at"))
    pull_request.updated_at = parse_datetime(payload.get("updated_at"))
    pull_request.closed_at = parse_datetime(payload.get("closed_at"))
    pull_request.merged_at = parse_datetime(payload.get("merged_at"))
    pull_request.merged = bool(payload.get("merged", False) or payload.get("merged_at"))
    pull_request.draft = bool(payload.get("draft", False))
    pull_request.additions = payload.get("additions")
    pull_request.deletions = payload.get("deletions")
    pull_request.changed_files = payload.get("changed_files")
    return pull_request


def upsert_pull_request_review(
    session: Session, repository: Repository, pull_request: PullRequest, payload: dict[str, Any]
) -> PullRequestReview:
    review = session.get(PullRequestReview, int(payload["id"]))
    if review is None:
        review = PullRequestReview(
            id=int(payload["id"]),
            repo_id=repository.id,
            pull_request_id=pull_request.id,
        )
        session.add(review)
    user = payload.get("user") or {}
    review.repo_id = repository.id
    review.pull_request_id = pull_request.id
    review.author_login = user.get("login")
    review.state = payload.get("state")
    review.body = payload.get("body")
    review.submitted_at = parse_datetime(payload.get("submitted_at"))
    return review


def upsert_pull_request_review_comment(
    session: Session, repository: Repository, pull_request: PullRequest, payload: dict[str, Any]
) -> PullRequestReviewComment:
    comment = session.get(PullRequestReviewComment, int(payload["id"]))
    if comment is None:
        comment = PullRequestReviewComment(
            id=int(payload["id"]),
            repo_id=repository.id,
            pull_request_id=pull_request.id,
        )
        session.add(comment)
    user = payload.get("user") or {}
    comment.repo_id = repository.id
    comment.pull_request_id = pull_request.id
    comment.review_id = payload.get("pull_request_review_id")
    comment.author_login = user.get("login")
    comment.body = payload.get("body")
    comment.path = payload.get("path")
    comment.created_at = parse_datetime(payload.get("created_at"))
    comment.updated_at = parse_datetime(payload.get("updated_at"))
    return comment


def upsert_issue(session: Session, repository: Repository, payload: dict[str, Any]) -> Issue:
    issue = session.get(Issue, int(payload["id"]))
    if issue is None:
        issue = Issue(id=int(payload["id"]), repo_id=repository.id, number=int(payload["number"]), title="", state="")
        session.add(issue)
    user = payload.get("user") or {}
    issue.repo_id = repository.id
    issue.number = int(payload["number"])
    issue.title = payload.get("title", "")
    issue.state = payload.get("state", "open")
    issue.author_login = user.get("login")
    issue.html_url = payload.get("html_url")
    issue.created_at = parse_datetime(payload.get("created_at"))
    issue.updated_at = parse_datetime(payload.get("updated_at"))
    issue.closed_at = parse_datetime(payload.get("closed_at"))
    issue.is_pull_request = "pull_request" in payload
    return issue


def upsert_issue_comment(
    session: Session, repository: Repository, issue: Issue, payload: dict[str, Any]
) -> IssueComment:
    comment = session.get(IssueComment, int(payload["id"]))
    if comment is None:
        comment = IssueComment(id=int(payload["id"]), repo_id=repository.id, issue_id=issue.id)
        session.add(comment)
    user = payload.get("user") or {}
    comment.repo_id = repository.id
    comment.issue_id = issue.id
    comment.author_login = user.get("login")
    comment.body = payload.get("body")
    comment.html_url = payload.get("html_url")
    comment.created_at = parse_datetime(payload.get("created_at"))
    comment.updated_at = parse_datetime(payload.get("updated_at"))
    return comment


def process_webhook(
    session: Session,
    request: Request,
    body: bytes,
    payload: dict[str, Any],
    app_id: int,
    secret: str,
) -> WebhookDelivery:
    event_type = request.headers.get("X-GitHub-Event", "unknown")
    delivery_id = request.headers.get("X-GitHub-Delivery")
    signature = request.headers.get("X-Hub-Signature-256")
    if delivery_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing delivery id")
    valid = verify_webhook_signature(secret, body, signature)
    if not valid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")

    existing = session.query(WebhookDelivery).filter_by(delivery_id=delivery_id).one_or_none()
    if existing is not None:
        return existing

    installation_payload = payload.get("installation")
    installation = upsert_installation_from_payload(session, installation_payload, app_id)
    repository = None
    if payload.get("repository"):
        repository = upsert_repository_from_payload(
            session, payload.get("repository"), installation.id if installation else None
        )

    delivery = WebhookDelivery(
        delivery_id=delivery_id,
        event_type=event_type,
        action=payload.get("action"),
        installation_id=installation.id if installation else None,
        repository_id=repository.id if repository else None,
        signature_valid=True,
        headers_json=dict(request.headers),
        payload_json=payload,
    )
    session.add(delivery)
    normalized = False

    try:
        if event_type == "pull_request" and repository is not None and payload.get("pull_request"):
            upsert_pull_request(session, repository, payload["pull_request"])
            normalized = True
        elif event_type == "pull_request_review" and repository is not None and payload.get("review"):
            pr = upsert_pull_request(session, repository, payload["pull_request"])
            upsert_pull_request_review(session, repository, pr, payload["review"])
            normalized = True
        elif event_type == "pull_request_review_comment" and repository is not None and payload.get("comment"):
            pr = upsert_pull_request(session, repository, payload["pull_request"])
            upsert_pull_request_review_comment(session, repository, pr, payload["comment"])
            normalized = True
        elif event_type == "issues" and repository is not None and payload.get("issue"):
            upsert_issue(session, repository, payload["issue"])
            normalized = True
        elif event_type == "issue_comment" and repository is not None and payload.get("issue"):
            issue = upsert_issue(session, repository, payload["issue"])
            upsert_issue_comment(session, repository, issue, payload["comment"])
            normalized = True
        delivery.normalized = normalized
    except Exception as exc:  # pragma: no cover - safeguarded by tests
        delivery.error_text = str(exc)
        delivery.normalized = False
        raise
    finally:
        session.commit()
        session.refresh(delivery)

    return delivery
