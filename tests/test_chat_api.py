from __future__ import annotations


def test_chat_ask_endpoint(client):
    response = client.post("/chat/ask", json={"question": "What did I do?", "window_days": 7})
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "evidence" in data
    assert isinstance(data["evidence"], list)


def test_chat_ask_default_window(client):
    response = client.post("/chat/ask", json={"question": "Summary?"})
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data


def test_chat_ask_missing_question(client):
    response = client.post("/chat/ask", json={})
    assert response.status_code == 422
