from __future__ import annotations


def test_weekly_report_generation_without_openai(client):
    webhook_payload = {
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
            "title": "Add weekly report endpoint",
            "state": "open",
            "html_url": "https://github.com/yashwadgave/prism/pull/7",
            "created_at": "2026-03-14T10:00:00Z",
            "updated_at": "2026-03-14T10:05:00Z",
            "merged": False,
            "draft": False,
            "user": {"login": "yashwadgave"},
        },
    }

    import hashlib
    import hmac
    import json

    body = json.dumps(webhook_payload).encode("utf-8")
    signature = "sha256=" + hmac.new(b"test-secret", body, hashlib.sha256).hexdigest()
    client.post(
        "/webhooks/github",
        content=body,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-GitHub-Delivery": "delivery-report",
            "X-Hub-Signature-256": signature,
            "Content-Type": "application/json",
        },
    )

    response = client.post("/reports/weekly/generate")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"generated", "generated_without_ai"}
    assert payload["metrics"]["authored_pull_requests_opened"] == 1

    latest = client.get("/reports/weekly/latest")
    assert latest.status_code == 200
    assert latest.json()["id"] == payload["id"]
