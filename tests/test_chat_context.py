from __future__ import annotations


def test_chat_context_structure(client):
    """Verify the chat endpoint returns properly structured evidence."""
    response = client.post("/chat/ask", json={"question": "What repos am I active in?"})
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data["evidence"], list)
    for item in data["evidence"]:
        assert "category" in item
        assert "label" in item
        assert "value" in item


def test_chat_context_with_empty_db(client):
    """With no activity data the chat should still return a valid response."""
    response = client.post(
        "/chat/ask",
        json={"question": "What did I do this week?", "window_days": 7},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["answer"]
    assert data["model_name"] is None  # no OpenAI key configured in tests
