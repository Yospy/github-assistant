from __future__ import annotations

import httpx
import respx
from httpx import Response
from typer.testing import CliRunner

from prism_cli.main import app

runner = CliRunner()


@respx.mock
def test_status_command():
    health_data = {
        "status": "ok",
        "database_url": "sqlite:///test.db",
        "github_webhook_configured": True,
        "openai_configured": False,
        "installation_id_configured": False,
    }
    respx.get("http://127.0.0.1:8000/health").mock(
        return_value=Response(200, json=health_data)
    )
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 0
    assert "PRism Backend Status" in result.output
    assert "ok" in result.output
    assert "sqlite:///test.db" in result.output


@respx.mock
def test_status_backend_unreachable():
    respx.get("http://127.0.0.1:8000/health").mock(side_effect=httpx.ConnectError("connection failed"))
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 1
    assert "Error" in result.output
