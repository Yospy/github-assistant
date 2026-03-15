from __future__ import annotations

from unittest.mock import MagicMock, patch


def test_chat_with_mocked_openai(client, monkeypatch):
    """When OpenAI key is set, the chat endpoint should call OpenAI."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    mock_response = MagicMock()
    mock_response.output_text = "You had a productive week."

    mock_client_instance = MagicMock()
    mock_client_instance.responses.create.return_value = mock_response

    from prism_backend.settings import get_settings

    get_settings.cache_clear()

    with patch("prism_backend.chat.OpenAI", return_value=mock_client_instance):
        response = client.post(
            "/chat/ask",
            json={"question": "What did I do?"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "You had a productive week."
    assert data["model_name"] is not None


def test_chat_deterministic_fallback(client):
    """Without OpenAI key, the chat should return a deterministic fallback."""
    response = client.post(
        "/chat/ask",
        json={"question": "What did I do this week?"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert data["model_name"] is None
    assert "pull requests opened" in data["answer"].lower() or "based on" in data["answer"].lower()
