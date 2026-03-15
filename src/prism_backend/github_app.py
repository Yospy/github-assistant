from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import jwt

from prism_backend.settings import Settings


class GitHubAppClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._cached_installation_id: int | None = settings.github_app_installation_id
        self._cached_installation_token: str | None = None
        self._cached_installation_token_expires_at: datetime | None = None
        self._token_refresh_buffer = timedelta(minutes=1)

    def _app_jwt(self) -> str:
        now = datetime.now(UTC)
        payload = {
            "iat": int((now - timedelta(seconds=60)).timestamp()),
            "exp": int((now + timedelta(minutes=9)).timestamp()),
            "iss": str(self.settings.github_app_id),
        }
        private_key = self.settings.github_app_private_key_path.read_text(encoding="utf-8")
        return jwt.encode(payload, private_key, algorithm="RS256")

    def _app_headers(self) -> dict[str, str]:
        return {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self._app_jwt()}",
            "User-Agent": "prism-backend",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def _installation_headers(self, installation_token: str) -> dict[str, str]:
        return {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {installation_token}",
            "User-Agent": "prism-backend",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def get_installation_id(self) -> int:
        if self._cached_installation_id is not None:
            return self._cached_installation_id
        url = f"{self.settings.github_api_url}/users/{self.settings.github_username}/installation"
        with httpx.Client(timeout=30.0) as client:
            response = client.get(url, headers=self._app_headers())
            response.raise_for_status()
            self._cached_installation_id = int(response.json()["id"])
            return self._cached_installation_id

    def get_installation_access_token(self, installation_id: int | None = None) -> tuple[int, str]:
        resolved_installation_id = installation_id or self.get_installation_id()
        now = datetime.now(UTC)
        if (
            self._cached_installation_token
            and self._cached_installation_id == resolved_installation_id
            and self._cached_installation_token_expires_at is not None
            and self._cached_installation_token_expires_at > now + self._token_refresh_buffer
        ):
            return resolved_installation_id, self._cached_installation_token
        url = (
            f"{self.settings.github_api_url}/app/installations/"
            f"{resolved_installation_id}/access_tokens"
        )
        with httpx.Client(timeout=30.0) as client:
            response = client.post(url, headers=self._app_headers())
            response.raise_for_status()
            payload = response.json()
            self._cached_installation_id = resolved_installation_id
            self._cached_installation_token = payload["token"]
            expires_at = payload.get("expires_at")
            self._cached_installation_token_expires_at = (
                datetime.fromisoformat(expires_at.replace("Z", "+00:00")).astimezone(UTC)
                if expires_at
                else now + timedelta(minutes=59)
            )
            return resolved_installation_id, self._cached_installation_token

    def list_installation_repositories(self) -> list[dict[str, Any]]:
        installation_id, token = self.get_installation_access_token()
        url = f"{self.settings.github_api_url}/installation/repositories"
        repositories: list[dict[str, Any]] = []
        page = 1
        with httpx.Client(timeout=30.0) as client:
            while True:
                response = client.get(
                    url,
                    headers=self._installation_headers(token),
                    params={"per_page": 100, "page": page},
                )
                response.raise_for_status()
                payload = response.json()
                repositories.extend(payload.get("repositories", []))
                if len(payload.get("repositories", [])) < 100:
                    break
                page += 1
        return repositories

    def list_pull_requests(self, repo_full_name: str) -> list[dict[str, Any]]:
        installation_id, token = self.get_installation_access_token()
        url = f"{self.settings.github_api_url}/repos/{repo_full_name}/pulls"
        items: list[dict[str, Any]] = []
        page = 1
        with httpx.Client(timeout=30.0) as client:
            while True:
                response = client.get(
                    url,
                    headers=self._installation_headers(token),
                    params={"state": "all", "sort": "updated", "direction": "desc", "per_page": 100, "page": page},
                )
                response.raise_for_status()
                payload = response.json()
                if not payload:
                    break
                items.extend(payload)
                if len(payload) < 100:
                    break
                page += 1
        return items

    def list_pull_request_reviews(self, repo_full_name: str, pull_number: int) -> list[dict[str, Any]]:
        _, token = self.get_installation_access_token()
        url = f"{self.settings.github_api_url}/repos/{repo_full_name}/pulls/{pull_number}/reviews"
        with httpx.Client(timeout=30.0) as client:
            response = client.get(url, headers=self._installation_headers(token), params={"per_page": 100})
            response.raise_for_status()
            return response.json()

    def list_pull_request_review_comments(
        self, repo_full_name: str, pull_number: int
    ) -> list[dict[str, Any]]:
        _, token = self.get_installation_access_token()
        url = f"{self.settings.github_api_url}/repos/{repo_full_name}/pulls/{pull_number}/comments"
        with httpx.Client(timeout=30.0) as client:
            response = client.get(url, headers=self._installation_headers(token), params={"per_page": 100})
            response.raise_for_status()
            return response.json()

    def list_issues(self, repo_full_name: str, since: datetime | None = None) -> list[dict[str, Any]]:
        _, token = self.get_installation_access_token()
        url = f"{self.settings.github_api_url}/repos/{repo_full_name}/issues"
        items: list[dict[str, Any]] = []
        page = 1
        params: dict[str, Any] = {"state": "all", "per_page": 100, "page": page}
        if since is not None:
            params["since"] = since.astimezone(UTC).isoformat()
        with httpx.Client(timeout=30.0) as client:
            while True:
                params["page"] = page
                response = client.get(url, headers=self._installation_headers(token), params=params)
                response.raise_for_status()
                payload = response.json()
                if not payload:
                    break
                items.extend(payload)
                if len(payload) < 100:
                    break
                page += 1
        return items

    def list_issue_comments(self, repo_full_name: str, issue_number: int) -> list[dict[str, Any]]:
        _, token = self.get_installation_access_token()
        url = f"{self.settings.github_api_url}/repos/{repo_full_name}/issues/{issue_number}/comments"
        with httpx.Client(timeout=30.0) as client:
            response = client.get(url, headers=self._installation_headers(token), params={"per_page": 100})
            response.raise_for_status()
            return response.json()
