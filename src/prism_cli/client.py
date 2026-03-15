from __future__ import annotations

from typing import Any

import httpx

from prism_cli.config import CLISettings


class BackendClient:
    def __init__(self, settings: CLISettings | None = None) -> None:
        self._settings = settings or CLISettings()
        self._client = httpx.Client(
            base_url=self._settings.backend_base_url,
            timeout=self._settings.http_timeout_seconds,
        )

    def __enter__(self) -> BackendClient:
        return self

    def __exit__(self, *args: object) -> None:
        self._client.close()

    def get_health(self) -> dict[str, Any]:
        resp = self._client.get("/health")
        resp.raise_for_status()
        return resp.json()

    def run_backfill(self, lookback_days: int | None = None) -> dict[str, Any]:
        resp = self._client.post("/sync/backfill", json={"lookback_days": lookback_days})
        resp.raise_for_status()
        return resp.json()

    def get_summary(self, window_days: int = 7) -> dict[str, Any]:
        resp = self._client.get("/activity/summary", params={"window_days": window_days})
        resp.raise_for_status()
        return resp.json()

    def list_repos(self, window_days: int = 30) -> list[dict[str, Any]]:
        resp = self._client.get("/repos", params={"window_days": window_days})
        resp.raise_for_status()
        return resp.json()

    def list_prs(self, window_days: int = 30, repo: str | None = None) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"window_days": window_days}
        if repo:
            params["repo_full_name"] = repo
        resp = self._client.get("/prs", params=params)
        resp.raise_for_status()
        return resp.json()

    def get_latest_report(self) -> dict[str, Any] | None:
        resp = self._client.get("/reports/weekly/latest")
        resp.raise_for_status()
        if not resp.content or resp.content.strip() == b"null":
            return None
        data = resp.json()
        return data if data else None

    def generate_report(self) -> dict[str, Any]:
        resp = self._client.post("/reports/weekly/generate")
        resp.raise_for_status()
        return resp.json()

    def list_reports(self, limit: int = 10) -> list[dict[str, Any]]:
        resp = self._client.get("/reports/weekly", params={"limit": limit})
        resp.raise_for_status()
        return resp.json()

    def ask_question(self, question: str, window_days: int = 7) -> dict[str, Any]:
        resp = self._client.post(
            "/chat/ask",
            json={"question": question, "window_days": window_days},
        )
        resp.raise_for_status()
        return resp.json()
