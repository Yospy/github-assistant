from __future__ import annotations

import respx
from httpx import Response
from typer.testing import CliRunner

from prism_cli.main import app

runner = CliRunner()


SAMPLE_ANSWER = {
    "answer": "You opened 5 pull requests this week.",
    "evidence": [
        {"category": "Summary", "label": "PRs Opened", "value": "5"},
        {"category": "Summary", "label": "PRs Merged", "value": "3"},
        {"category": "Repositories", "label": "owner/repo1", "value": "3 PRs, 1 reviews"},
    ],
    "model_name": "gpt-4.1-mini",
}


@respx.mock
def test_ask_command():
    respx.post("http://127.0.0.1:8000/chat/ask").mock(
        return_value=Response(200, json=SAMPLE_ANSWER)
    )
    result = runner.invoke(app, ["ask", "What did I do this week?"])
    assert result.exit_code == 0
    assert "5 pull requests" in result.output
    assert "Evidence:" in result.output
    assert "[Summary]" in result.output
    assert "PRs Opened: 5" in result.output


@respx.mock
def test_ask_with_window():
    respx.post("http://127.0.0.1:8000/chat/ask").mock(
        return_value=Response(200, json=SAMPLE_ANSWER)
    )
    result = runner.invoke(app, ["ask", "What did I do?", "--window-days", "14"])
    assert result.exit_code == 0
    assert "5 pull requests" in result.output


@respx.mock
def test_ask_no_model():
    answer = {**SAMPLE_ANSWER, "model_name": None}
    respx.post("http://127.0.0.1:8000/chat/ask").mock(
        return_value=Response(200, json=answer)
    )
    result = runner.invoke(app, ["ask", "Summary?"])
    assert result.exit_code == 0
    assert "(Model:" not in result.output
