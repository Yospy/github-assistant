from __future__ import annotations

import respx
from httpx import Response
from typer.testing import CliRunner

from prism_cli.main import app

runner = CliRunner()


@respx.mock
def test_prs_command():
    prs_data = [
        {
            "pull_request_id": 1,
            "repo_full_name": "owner/repo1",
            "number": 42,
            "title": "Fix critical bug in authentication flow",
            "state": "closed",
            "merged": True,
            "created_at": "2026-03-10T00:00:00Z",
            "merged_at": "2026-03-11T00:00:00Z",
            "turnaround_hours": 24.0,
            "review_count": 2,
            "review_comment_count": 1,
        },
        {
            "pull_request_id": 2,
            "repo_full_name": "owner/repo1",
            "number": 43,
            "title": "A very long title that should be truncated because it exceeds forty characters limit",
            "state": "open",
            "merged": False,
            "created_at": "2026-03-14T00:00:00Z",
            "merged_at": None,
            "turnaround_hours": None,
            "review_count": 0,
            "review_comment_count": 0,
        },
    ]
    respx.get("http://127.0.0.1:8000/prs").mock(
        return_value=Response(200, json=prs_data)
    )
    result = runner.invoke(app, ["prs"])
    assert result.exit_code == 0
    assert "owner/repo1" in result.output
    assert "42" in result.output
    assert "24.0h" in result.output
    assert "..." in result.output  # truncated title


@respx.mock
def test_prs_with_repo_filter():
    respx.get("http://127.0.0.1:8000/prs").mock(
        return_value=Response(200, json=[])
    )
    result = runner.invoke(app, ["prs", "--repo", "owner/repo1"])
    assert result.exit_code == 0
    assert "No data available" in result.output


@respx.mock
def test_prs_empty():
    respx.get("http://127.0.0.1:8000/prs").mock(
        return_value=Response(200, json=[])
    )
    result = runner.invoke(app, ["prs"])
    assert result.exit_code == 0
    assert "No data available" in result.output
