from __future__ import annotations

import respx
from httpx import Response
from typer.testing import CliRunner

from prism_cli.main import app

runner = CliRunner()

SAMPLE_ANSWER = {
    "answer": "You had a productive week.",
    "evidence": [
        {"category": "Summary", "label": "PRs Opened", "value": "5"},
    ],
    "model_name": "gpt-4.1-mini",
}


@respx.mock
def test_chat_exit():
    respx.post("http://127.0.0.1:8000/chat/ask").mock(
        return_value=Response(200, json=SAMPLE_ANSWER)
    )
    result = runner.invoke(app, ["chat"], input="exit\n")
    assert result.exit_code == 0
    assert "Goodbye!" in result.output


@respx.mock
def test_chat_quit():
    result = runner.invoke(app, ["chat"], input="quit\n")
    assert result.exit_code == 0
    assert "Goodbye!" in result.output


@respx.mock
def test_chat_q():
    result = runner.invoke(app, ["chat"], input="q\n")
    assert result.exit_code == 0
    assert "Goodbye!" in result.output


@respx.mock
def test_chat_ask_then_exit():
    respx.post("http://127.0.0.1:8000/chat/ask").mock(
        return_value=Response(200, json=SAMPLE_ANSWER)
    )
    result = runner.invoke(app, ["chat"], input="What did I do?\nexit\n")
    assert result.exit_code == 0
    assert "productive week" in result.output
    assert "Goodbye!" in result.output


@respx.mock
def test_chat_empty_input_skipped():
    respx.post("http://127.0.0.1:8000/chat/ask").mock(
        return_value=Response(200, json=SAMPLE_ANSWER)
    )
    result = runner.invoke(app, ["chat"], input="\nexit\n")
    assert result.exit_code == 0
