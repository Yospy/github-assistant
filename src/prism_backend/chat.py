from __future__ import annotations

import json

from openai import OpenAI
from sqlalchemy.orm import Session

from prism_backend.metrics import (
    calculate_summary_metrics,
    list_pull_request_summaries,
    list_repository_summaries,
)
from prism_backend.models import WeeklyReport
from prism_backend.schemas import ChatAnswerResponse, ChatEvidenceItem
from prism_backend.settings import Settings


def build_chat_context(session: Session, settings: Settings, window_days: int) -> dict:
    summary = calculate_summary_metrics(session, settings.github_username, window_days)
    repos = list_repository_summaries(session, settings.github_username, window_days)[:20]
    prs = list_pull_request_summaries(session, settings.github_username, window_days)[:20]

    from sqlalchemy import select

    latest_report = session.scalar(
        select(WeeklyReport).order_by(WeeklyReport.created_at.desc()).limit(1)
    )
    report_data = None
    if latest_report and latest_report.metrics_json:
        report_data = {
            "narrative": latest_report.narrative,
            "metrics": latest_report.metrics_json,
            "window_start": str(latest_report.window_start),
            "window_end": str(latest_report.window_end),
        }

    return {
        "summary": summary.__dict__,
        "repositories": repos,
        "pull_requests": [
            {k: str(v) if k in ("created_at", "merged_at") else v for k, v in pr.items()}
            for pr in prs
        ],
        "latest_report": report_data,
    }


def _extract_evidence(context: dict) -> list[ChatEvidenceItem]:
    evidence: list[ChatEvidenceItem] = []
    summary = context.get("summary", {})
    if summary:
        evidence.append(ChatEvidenceItem(
            category="Summary",
            label="PRs Opened",
            value=str(summary.get("authored_pull_requests_opened", 0)),
        ))
        evidence.append(ChatEvidenceItem(
            category="Summary",
            label="PRs Merged",
            value=str(summary.get("authored_pull_requests_merged", 0)),
        ))
        evidence.append(ChatEvidenceItem(
            category="Summary",
            label="Reviews",
            value=str(summary.get("reviews_submitted", 0)),
        ))
        evidence.append(ChatEvidenceItem(
            category="Summary",
            label="Active Repos",
            value=str(summary.get("active_repositories", 0)),
        ))
        avg = summary.get("average_pull_request_turnaround_hours")
        if avg is not None:
            evidence.append(ChatEvidenceItem(
                category="Summary",
                label="Avg PR Turnaround",
                value=f"{avg:.1f}h",
            ))

    for repo in context.get("repositories", [])[:5]:
        evidence.append(ChatEvidenceItem(
            category="Repositories",
            label=repo["full_name"],
            value=f"{repo['pull_requests_opened']} PRs, {repo['reviews_submitted']} reviews",
        ))

    for pr in context.get("pull_requests", [])[:5]:
        title = pr["title"]
        if len(title) > 50:
            title = title[:47] + "..."
        evidence.append(ChatEvidenceItem(
            category="Pull Requests",
            label=f"{pr['repo_full_name']}#{pr['number']}",
            value=f"{title} ({pr['state']})",
        ))

    return evidence


def _build_chat_prompt(question: str, context: dict) -> str:
    context_json = json.dumps(context, indent=2, default=str)
    return (
        "You are PRism, a GitHub work intelligence assistant. "
        "Answer the user's question using ONLY the structured data below. "
        "Do not invent or assume any activity not present in the data. "
        "Be concise and specific.\n\n"
        f"Context data:\n{context_json}\n\n"
        f"Question: {question}"
    )


def _deterministic_fallback(question: str, context: dict) -> str:
    summary = context.get("summary", {})
    opened = summary.get("authored_pull_requests_opened", 0)
    merged = summary.get("authored_pull_requests_merged", 0)
    reviews = summary.get("reviews_submitted", 0)
    comments = summary.get("issue_comments_made", 0)
    repos = summary.get("active_repositories", 0)

    lines = [
        f"Based on your recent activity:",
        f"- {opened} pull requests opened, {merged} merged",
        f"- {reviews} reviews submitted, {comments} comments made",
        f"- Active across {repos} repositories",
    ]

    avg = summary.get("average_pull_request_turnaround_hours")
    if avg is not None:
        lines.append(f"- Average PR turnaround: {avg:.1f} hours")

    top_repos = context.get("repositories", [])[:3]
    if top_repos:
        lines.append("\nTop repositories:")
        for repo in top_repos:
            lines.append(f"  - {repo['full_name']}: {repo['pull_requests_opened']} PRs")

    return "\n".join(lines)


def answer_question(
    session: Session,
    settings: Settings,
    question: str,
    window_days: int = 7,
) -> ChatAnswerResponse:
    context = build_chat_context(session, settings, window_days)
    evidence = _extract_evidence(context)

    model_name = None
    if settings.openai_api_key:
        try:
            client = OpenAI(api_key=settings.openai_api_key)
            prompt = _build_chat_prompt(question, context)
            response = client.responses.create(
                model=settings.openai_model,
                input=prompt,
            )
            answer = response.output_text
            model_name = settings.openai_model
        except Exception:
            answer = _deterministic_fallback(question, context)
    else:
        answer = _deterministic_fallback(question, context)

    return ChatAnswerResponse(
        answer=answer,
        evidence=evidence,
        model_name=model_name,
    )
