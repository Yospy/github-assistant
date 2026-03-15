from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx

from prism_backend.github_app import GitHubAppClient
from prism_backend.settings import get_settings


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self):
        return self._payload


class FakeHttpxClient:
    token_requests = 0

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def get(self, url, headers=None, params=None):
        if url.endswith("/installation/repositories"):
            return FakeResponse({"repositories": []})
        if url.endswith("/pulls"):
            return FakeResponse([])
        raise AssertionError(f"Unexpected GET {url}")

    def post(self, url, headers=None):
        if url.endswith("/access_tokens"):
            FakeHttpxClient.token_requests += 1
            return FakeResponse(
                {
                    "token": "cached-token",
                    "expires_at": (datetime.now(UTC) + timedelta(minutes=30)).isoformat(),
                }
            )
        raise AssertionError(f"Unexpected POST {url}")


def test_installation_token_is_reused_within_client(monkeypatch):
    FakeHttpxClient.token_requests = 0
    monkeypatch.setattr(httpx, "Client", FakeHttpxClient)

    client = GitHubAppClient(get_settings())
    client._cached_installation_id = 999

    client.list_installation_repositories()
    client.list_pull_requests("yashwadgave/prism")

    assert FakeHttpxClient.token_requests == 1
