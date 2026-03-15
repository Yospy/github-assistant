from __future__ import annotations

import respx
from httpx import Response
from typer.testing import CliRunner

from prism_cli.main import app

runner = CliRunner()

SAMPLE_REPORT = {
    "id": 1,
    "window_start": "2026-03-08T00:00:00Z",
    "window_end": "2026-03-15T00:00:00Z",
    "status": "generated",
    "metrics": {"authored_pull_requests_opened": 5},
    "narrative": "A productive week with 5 PRs opened.",
    "model_name": "gpt-4.1-mini",
    "created_at": "2026-03-15T09:00:00Z",
}


@respx.mock
def test_weekly_default_shows_latest():
    respx.get("http://127.0.0.1:8000/reports/weekly/latest").mock(
        return_value=Response(200, json=SAMPLE_REPORT)
    )
    result = runner.invoke(app, ["weekly"])
    assert result.exit_code == 0
    assert "Weekly Report" in result.output
    assert "productive week" in result.output


@respx.mock
def test_weekly_no_report():
    respx.get("http://127.0.0.1:8000/reports/weekly/latest").mock(
        return_value=Response(200, text="null")
    )
    result = runner.invoke(app, ["weekly"])
    assert result.exit_code == 0
    assert "No weekly report available" in result.output


@respx.mock
def test_weekly_generate():
    respx.post("http://127.0.0.1:8000/reports/weekly/generate").mock(
        return_value=Response(200, json=SAMPLE_REPORT)
    )
    result = runner.invoke(app, ["weekly", "generate"])
    assert result.exit_code == 0
    assert "Weekly Report" in result.output


@respx.mock
def test_weekly_list():
    reports = [SAMPLE_REPORT, {**SAMPLE_REPORT, "id": 2}]
    respx.get("http://127.0.0.1:8000/reports/weekly").mock(
        return_value=Response(200, json=reports)
    )
    result = runner.invoke(app, ["weekly", "list"])
    assert result.exit_code == 0
    assert "generated" in result.output


@respx.mock
def test_weekly_list_with_limit():
    respx.get("http://127.0.0.1:8000/reports/weekly").mock(
        return_value=Response(200, json=[SAMPLE_REPORT])
    )
    result = runner.invoke(app, ["weekly", "list", "--limit", "5"])
    assert result.exit_code == 0
