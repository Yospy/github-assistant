from __future__ import annotations

import respx
from httpx import Response
from typer.testing import CliRunner

from prism_cli.main import app

runner = CliRunner()


@respx.mock
def test_repos_command():
    repos_data = [
        {
            "repo_id": 1,
            "full_name": "owner/repo1",
            "pull_requests_opened": 3,
            "pull_requests_merged": 2,
            "reviews_submitted": 1,
            "issue_comments_made": 0,
            "average_turnaround_hours": 8.5,
        },
        {
            "repo_id": 2,
            "full_name": "owner/repo2",
            "pull_requests_opened": 1,
            "pull_requests_merged": 0,
            "reviews_submitted": 5,
            "issue_comments_made": 3,
            "average_turnaround_hours": None,
        },
    ]
    respx.get("http://127.0.0.1:8000/repos").mock(
        return_value=Response(200, json=repos_data)
    )
    result = runner.invoke(app, ["repos"])
    assert result.exit_code == 0
    assert "owner/repo1" in result.output
    assert "owner/repo2" in result.output
    assert "8.5h" in result.output
    assert "N/A" in result.output


@respx.mock
def test_repos_empty():
    respx.get("http://127.0.0.1:8000/repos").mock(
        return_value=Response(200, json=[])
    )
    result = runner.invoke(app, ["repos"])
    assert result.exit_code == 0
    assert "No data available" in result.output


@respx.mock
def test_repos_with_window():
    respx.get("http://127.0.0.1:8000/repos").mock(
        return_value=Response(200, json=[])
    )
    result = runner.invoke(app, ["repos", "--window-days", "7"])
    assert result.exit_code == 0
