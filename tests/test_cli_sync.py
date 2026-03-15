from __future__ import annotations

import respx
from httpx import Response
from typer.testing import CliRunner

from prism_cli.main import app

runner = CliRunner()


@respx.mock
def test_sync_backfill():
    backfill_data = {
        "sync_run_id": 1,
        "status": "completed",
        "repositories_synced": 3,
        "pull_requests_synced": 10,
        "issues_synced": 5,
        "started_at": "2026-03-15T00:00:00Z",
        "finished_at": "2026-03-15T00:01:00Z",
    }
    respx.post("http://127.0.0.1:8000/sync/backfill").mock(
        return_value=Response(200, json=backfill_data)
    )
    result = runner.invoke(app, ["sync", "backfill"])
    assert result.exit_code == 0
    assert "Backfill Complete" in result.output
    assert "3" in result.output


@respx.mock
def test_sync_backfill_with_lookback():
    backfill_data = {
        "sync_run_id": 2,
        "status": "completed",
        "repositories_synced": 1,
        "pull_requests_synced": 5,
        "issues_synced": 2,
        "started_at": "2026-03-15T00:00:00Z",
        "finished_at": "2026-03-15T00:01:00Z",
    }
    respx.post("http://127.0.0.1:8000/sync/backfill").mock(
        return_value=Response(200, json=backfill_data)
    )
    result = runner.invoke(app, ["sync", "backfill", "--lookback-days", "30"])
    assert result.exit_code == 0
    assert "Backfill Complete" in result.output
