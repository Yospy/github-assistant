from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from prism_backend.db import reset_db_caches
from prism_backend.settings import get_settings


TEST_PRIVATE_KEY = """-----BEGIN RSA PRIVATE KEY-----
MIIEowIBAAKCAQEAyypKekJy5o+1OtSWT8gJtIhXCTITVEWilR92pT9XyM54q9Wl
6VwBEm90LkAMPx/+qvOB0fOkH1ZZ1xdjQbaO5jM90oCbGyF/F7fs/3Mhqdh0dX8G
vRazS4HOXEusGIE2jkTBxyqTRqAlZFWDqAoLTW1E58uB9SNPfvKTfXAwvN16Au6J
XTur2qxGn8pY/+bexdFv+DE5jBqFaUG2RgxN6E466+vWXTjhBMWrMUR3pvN8MPmX
xMvmXrKE+g6u40qCMgfHdCqkfNNpJBWlAbIYW/W2PASi6DPd7OJbRRqtD9h5pz50
uvvZk90un0nLBKBPXn1HULICwhf66A1VpzwuWwIDAQABAoIBAA3pvN8MPmXxMvmX
rKE+g6u40qCMgfHdCqkfNNpJBWlAbIYW/W2PASi6DPd7OJbRRqtD9h5pz50uvvZk9
0un0nLBKBPXn1HULICwhf66A1VpzwuWxRazS4HOXEusGIE2jkTBxyqTRqAlZFWDq
AoLTW1E58uB9SNPfvKTfXAwvN16Au6JXTur2qxGn8pY/+bexdFv+DE5jBqFaUG2R
gxN6E466+vWXTjhBMWrMUR3yypKekJy5o+1OtSWT8gJtIhXCTITVEWilR92pT9Xy
M54q9Wl6VwBEm90LkAMPx/+qvOB0fOkH1ZZ1xdjQbaO5jM90oCbGyF/F7fs/3Mhq
dh0dX8GECgYEA9mK4USsfx8bVsgcuyo6edSxnl2xe50Tzw9uQWGWpZJYG1ChcxrFA
0xO+ogzAm8h1Hn0pVITNrW2N7DbStO2Qe6hw2yYB9H9n1tFoZT3zh0+BTtPlqvGj
H6G+jD/adJzi10BGSAdoo6gWQBaIj++ImQxGc1dQc5sKXc5teLoI0lUCgYEA0kdB
uR9f7DmqDveoxu48UUfZo0fo0RKZ77N8BINU3CFAaj6MqFmoVoeAQMtkP8dwF0EY
jYOEoTP0TO+cdMKx+3CX6XcncxZV8oPZxC25fRT5tne342XQI3/OQvPsvBLmvBxG
rsoAhH4m6q+UpBAkLTlaX2UjsFvdcGaVbL50DJECgYEAmobHxPPHn+OFjvFsRQAt
bQVWwtIg9Y9ycYzaO+F6DRKCVh0b07XHtcwPa5RWPLXnwI75PwQBGzb62LF8A3+y
wSWOSJyYwcmBHQYaWV7k/akdUSHh3DquynjUTduVdJN9WewtG/XAIN5e8w1sM+dA
984wgKLF6ig84yYI6FqdtYYCgYB6SeDsICoZ6irMUiP+6JGZveHFkNjEcNWef39Q
h2tQeM+c/fi91tIbp/BKUKf5pFwchAuC8W9j9l56k97X3CJidFG8sRP/6IDdnh3o
mM8JrIoVNewc19hXtOD87o5iV/mQJB1WDVYj1WFJsbgx5caX5/C/PObbIVdQydb9
h9NP7QKBgA0b07XHtcwPa5RWPLXnwI75PwQBGzb62LF8A3+ywSWOSJyYwcmBHQYa
WV7k/akdUSHh3DquynjUTduVdJN9WewtG/XAIN5e8w1sM+dA984wgKLF6ig84yYI
6FqdtYY6SeDsICoZ6irMUiP+6JGZveHFkNjEcNWef39Qh2tQeM+c
-----END RSA PRIVATE KEY-----"""


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    private_key_path = tmp_path / "test-app.pem"
    private_key_path.write_text(TEST_PRIVATE_KEY, encoding="utf-8")
    db_path = tmp_path / "test.db"

    monkeypatch.setenv("GITHUB_USERNAME", "yashwadgave")
    monkeypatch.setenv("GITHUB_APP_ID", "123456")
    monkeypatch.setenv("GITHUB_APP_PRIVATE_KEY_PATH", str(private_key_path))
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", "test-secret")
    monkeypatch.setenv("GITHUB_WEBHOOK_URL", "https://example.ngrok-free.app/webhooks/github")
    monkeypatch.setenv("GITHUB_API_URL", "https://api.github.com")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GITHUB_APP_INSTALLATION_ID", raising=False)

    get_settings.cache_clear()
    reset_db_caches()

    from prism_backend.main import app

    with TestClient(app) as test_client:
        yield test_client

    get_settings.cache_clear()
    reset_db_caches()

