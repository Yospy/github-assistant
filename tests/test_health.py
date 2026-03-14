from __future__ import annotations

from prism_backend.settings import get_settings


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["github_webhook_configured"] is True
    assert payload["openai_configured"] is False
    assert payload["installation_id_configured"] is bool(get_settings().github_app_installation_id)
