from __future__ import annotations

from typing import Any


def render_error(message: str) -> str:
    return f"Error: {message}"


def render_health(data: dict[str, Any]) -> str:
    lines = [
        "PRism Backend Status",
        "=" * 40,
        f"  Status:              {data['status']}",
        f"  Database:            {data['database_url']}",
        f"  Webhook configured:  {data['github_webhook_configured']}",
        f"  OpenAI configured:   {data['openai_configured']}",
        f"  Installation ID:     {data['installation_id_configured']}",
    ]
    return "\n".join(lines)


def render_backfill(data: dict[str, Any]) -> str:
    lines = [
        "Backfill Complete",
        "=" * 40,
        f"  Sync run ID:         {data['sync_run_id']}",
        f"  Status:              {data['status']}",
        f"  Repositories synced: {data['repositories_synced']}",
        f"  Pull requests:       {data['pull_requests_synced']}",
        f"  Issues:              {data['issues_synced']}",
        f"  Started at:          {data['started_at']}",
        f"  Finished at:         {data.get('finished_at', 'N/A')}",
    ]
    return "\n".join(lines)


def render_table(headers: list[str], rows: list[list[str]]) -> str:
    if not rows:
        return "No data available."

    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header_line = "| " + " | ".join(h.ljust(w) for h, w in zip(headers, widths)) + " |"

    lines = [sep, header_line, sep]
    for row in rows:
        line = "| " + " | ".join(cell.ljust(w) for cell, w in zip(row, widths)) + " |"
        lines.append(line)
    lines.append(sep)
    return "\n".join(lines)


def render_repos_table(repos: list[dict[str, Any]]) -> str:
    headers = ["Name", "PRs Opened", "PRs Merged", "Reviews", "Comments", "Avg Turnaround"]
    rows = []
    for r in repos:
        avg = r.get("average_turnaround_hours")
        avg_str = f"{avg:.1f}h" if avg is not None else "N/A"
        rows.append([
            r["full_name"],
            str(r["pull_requests_opened"]),
            str(r["pull_requests_merged"]),
            str(r["reviews_submitted"]),
            str(r["issue_comments_made"]),
            avg_str,
        ])
    return render_table(headers, rows)


def render_prs_table(prs: list[dict[str, Any]]) -> str:
    headers = ["Repo", "#", "Title", "State", "Merged", "Turnaround", "Reviews"]
    rows = []
    for pr in prs:
        title = pr["title"]
        if len(title) > 40:
            title = title[:37] + "..."
        turnaround = pr.get("turnaround_hours")
        turnaround_str = f"{turnaround:.1f}h" if turnaround is not None else "N/A"
        rows.append([
            pr["repo_full_name"],
            str(pr["number"]),
            title,
            pr["state"],
            "Yes" if pr["merged"] else "No",
            turnaround_str,
            str(pr["review_count"]),
        ])
    return render_table(headers, rows)


def render_weekly_report(report: dict[str, Any] | None) -> str:
    if report is None:
        return "No weekly report available. Run 'prism weekly generate' to create one."

    lines = [
        "Weekly Report",
        "=" * 60,
        f"  ID:           {report['id']}",
        f"  Window:       {report['window_start']} → {report['window_end']}",
        f"  Status:       {report['status']}",
        f"  Model:        {report.get('model_name') or 'N/A'}",
        f"  Created at:   {report['created_at']}",
    ]

    metrics = report.get("metrics", {})
    if metrics:
        lines.append("")
        lines.append("Metrics:")
        for key, value in metrics.items():
            label = key.replace("_", " ").title()
            lines.append(f"  {label}: {value}")

    narrative = report.get("narrative")
    if narrative:
        lines.append("")
        lines.append("Narrative:")
        lines.append(narrative)

    return "\n".join(lines)


def render_weekly_list(reports: list[dict[str, Any]]) -> str:
    if not reports:
        return "No weekly reports found."

    headers = ["ID", "Window Start", "Window End", "Status", "Created At"]
    rows = []
    for r in reports:
        rows.append([
            str(r["id"]),
            str(r["window_start"]),
            str(r["window_end"]),
            r["status"],
            str(r["created_at"]),
        ])
    return render_table(headers, rows)


def render_chat_answer(data: dict[str, Any]) -> str:
    lines = [data["answer"]]

    evidence = data.get("evidence", [])
    if evidence:
        lines.append("")
        lines.append("Evidence:")
        current_category = None
        for item in evidence:
            cat = item.get("category", "")
            if cat != current_category:
                current_category = cat
                lines.append(f"  [{cat}]")
            lines.append(f"    {item['label']}: {item['value']}")

    model = data.get("model_name")
    if model:
        lines.append(f"\n(Model: {model})")

    return "\n".join(lines)
