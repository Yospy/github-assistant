from __future__ import annotations

import hashlib
import hmac
import json


def _signature(secret: str, payload: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def test_pull_request_webhook_is_stored_and_normalized(client):
    payload = {
        "action": "opened",
        "installation": {"id": 999, "account": {"login": "yashwadgave"}, "target_type": "User"},
        "repository": {
            "id": 42,
            "name": "prism",
            "full_name": "yashwadgave/prism",
            "private": True,
            "html_url": "https://github.com/yashwadgave/prism",
            "default_branch": "main",
            "updated_at": "2026-03-14T10:00:00Z",
            "owner": {"login": "yashwadgave"},
        },
        "pull_request": {
            "id": 1001,
            "number": 7,
            "title": "Add webhook handler",
            "state": "open",
            "html_url": "https://github.com/yashwadgave/prism/pull/7",
            "created_at": "2026-03-14T10:00:00Z",
            "updated_at": "2026-03-14T10:05:00Z",
            "merged": False,
            "draft": False,
            "user": {"login": "yashwadgave"},
        },
    }
    body = json.dumps(payload).encode("utf-8")

    response = client.post(
        "/webhooks/github",
        content=body,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-GitHub-Delivery": "delivery-1",
            "X-Hub-Signature-256": _signature("test-secret", body),
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 200
    assert response.json()["normalized"] is True

    summary = client.get("/activity/summary")
    assert summary.status_code == 200
    assert summary.json()["authored_pull_requests_opened"] == 1


def test_invalid_signature_is_rejected(client):
    payload = {"action": "opened", "repository": {"id": 1, "owner": {"login": "x"}, "name": "x", "full_name": "x/x"}}

    response = client.post(
        "/webhooks/github",
        json=payload,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-GitHub-Delivery": "delivery-bad",
            "X-Hub-Signature-256": "sha256=bad",
        },
    )

    assert response.status_code == 401
