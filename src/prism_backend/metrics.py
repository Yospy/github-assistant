from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from prism_backend.models import IssueComment, PullRequest, PullRequestReview, PullRequestReviewComment, Repository


@dataclass
class SummaryMetrics:
    authored_pull_requests_opened: int
    authored_pull_requests_merged: int
    reviews_submitted: int
    issue_comments_made: int
    active_repositories: int
    average_pull_request_turnaround_hours: float | None
    review_to_authorship_ratio: float


def _window_start(window_days: int) -> datetime:
    return datetime.now(UTC) - timedelta(days=window_days)


def _within_range(column, start: datetime, end: datetime):
    return column >= start, column <= end


def calculate_summary_metrics_for_range(
    session: Session,
    username: str,
    window_start: datetime,
    window_end: datetime,
) -> SummaryMetrics:
    pr_bounds = _within_range(PullRequest.created_at, window_start, window_end)
    review_bounds = _within_range(PullRequestReview.submitted_at, window_start, window_end)
    issue_comment_bounds = _within_range(IssueComment.created_at, window_start, window_end)

    prs = session.scalars(
        select(PullRequest).where(PullRequest.author_login == username, *pr_bounds)
    ).all()
    merged_prs = [pr for pr in prs if pr.merged and pr.merged_at is not None]
    reviews = session.scalars(
        select(PullRequestReview).where(PullRequestReview.author_login == username, *review_bounds)
    ).all()
    issue_comments = session.scalars(
        select(IssueComment).where(IssueComment.author_login == username, *issue_comment_bounds)
    ).all()

    repo_names = {
        session.get(Repository, pr.repo_id).full_name for pr in prs if session.get(Repository, pr.repo_id)
    }
    repo_names |= {
        session.get(Repository, review.repo_id).full_name
        for review in reviews
        if session.get(Repository, review.repo_id)
    }
    repo_names |= {
        session.get(Repository, comment.repo_id).full_name
        for comment in issue_comments
        if session.get(Repository, comment.repo_id)
    }

    turnaround_hours = [
        (pr.merged_at - pr.created_at).total_seconds() / 3600.0
        for pr in merged_prs
        if pr.created_at and pr.merged_at
    ]
    average_turnaround = (
        round(sum(turnaround_hours) / len(turnaround_hours), 2) if turnaround_hours else None
    )
    opened_count = len(prs)
    review_ratio = round(len(reviews) / opened_count, 2) if opened_count else 0.0

    return SummaryMetrics(
        authored_pull_requests_opened=opened_count,
        authored_pull_requests_merged=len(merged_prs),
        reviews_submitted=len(reviews),
        issue_comments_made=len(issue_comments),
        active_repositories=len(repo_names),
        average_pull_request_turnaround_hours=average_turnaround,
        review_to_authorship_ratio=review_ratio,
    )


def calculate_summary_metrics(session: Session, username: str, window_days: int) -> SummaryMetrics:
    window_end = datetime.now(UTC)
    return calculate_summary_metrics_for_range(session, username, _window_start(window_days), window_end)


def list_repository_summaries(session: Session, username: str, window_days: int) -> list[dict]:
    start = _window_start(window_days)
    repositories = session.scalars(select(Repository).order_by(Repository.full_name)).all()
    output: list[dict] = []
    for repo in repositories:
        prs = session.scalars(
            select(PullRequest).where(
                PullRequest.repo_id == repo.id,
                PullRequest.author_login == username,
                PullRequest.created_at >= start,
            )
        ).all()
        reviews = session.scalars(
            select(PullRequestReview).where(
                PullRequestReview.repo_id == repo.id,
                PullRequestReview.author_login == username,
                PullRequestReview.submitted_at >= start,
            )
        ).all()
        comments = session.scalars(
            select(IssueComment).where(
                IssueComment.repo_id == repo.id,
                IssueComment.author_login == username,
                IssueComment.created_at >= start,
            )
        ).all()
        if not prs and not reviews and not comments:
            continue
        merged_prs = [pr for pr in prs if pr.merged and pr.merged_at and pr.created_at]
        turnaround_hours = [
            (pr.merged_at - pr.created_at).total_seconds() / 3600.0 for pr in merged_prs
        ]
        output.append(
            {
                "repo_id": repo.id,
                "full_name": repo.full_name,
                "pull_requests_opened": len(prs),
                "pull_requests_merged": len(merged_prs),
                "reviews_submitted": len(reviews),
                "issue_comments_made": len(comments),
                "average_turnaround_hours": (
                    round(sum(turnaround_hours) / len(turnaround_hours), 2)
                    if turnaround_hours
                    else None
                ),
            }
        )
    return output


def list_pull_request_summaries(
    session: Session, username: str, window_days: int, repo_full_name: str | None = None
) -> list[dict]:
    start = _window_start(window_days)
    query = select(PullRequest).where(
        PullRequest.author_login == username, PullRequest.created_at >= start
    )
    pull_requests = session.scalars(query).all()
    summaries: list[dict] = []
    for pull_request in pull_requests:
        repo = session.get(Repository, pull_request.repo_id)
        if repo is None:
            continue
        if repo_full_name and repo.full_name != repo_full_name:
            continue
        review_count = session.scalar(
            select(func.count()).select_from(PullRequestReview).where(
                PullRequestReview.pull_request_id == pull_request.id
            )
        )
        review_comment_count = session.scalar(
            select(func.count()).select_from(PullRequestReviewComment).where(
                PullRequestReviewComment.pull_request_id == pull_request.id
            )
        )
        turnaround = None
        if pull_request.created_at and pull_request.merged_at:
            turnaround = round(
                (pull_request.merged_at - pull_request.created_at).total_seconds() / 3600.0, 2
            )
        summaries.append(
            {
                "pull_request_id": pull_request.id,
                "repo_full_name": repo.full_name,
                "number": pull_request.number,
                "title": pull_request.title,
                "state": pull_request.state,
                "merged": pull_request.merged,
                "created_at": pull_request.created_at,
                "merged_at": pull_request.merged_at,
                "turnaround_hours": turnaround,
                "review_count": review_count or 0,
                "review_comment_count": review_comment_count or 0,
            }
        )
    return summaries
