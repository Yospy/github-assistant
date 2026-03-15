# Phase 2A Terminal CLI Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a deterministic `prism` terminal CLI that exposes the existing backend’s health, sync, report, repo, and PR capabilities through a usable command surface.

**Architecture:** Add a new `prism_cli` package that reads local CLI config, calls the Phase 1 backend over HTTP, and renders backend responses for terminal use. The backend remains the only place where analytics, persistence, and OpenAI-backed report generation live.

**Tech Stack:** Python 3.13, Typer, httpx, pytest, FastAPI backend APIs

---

This implementation is intentionally command-oriented. Free-form chat and session-style questioning are deferred to Phase 2B so the deterministic command surface is stable first.

### Task 1: Add CLI packaging and entry point

**Files:**
- Modify: `pyproject.toml`
- Create: `src/prism_cli/__init__.py`
- Create: `src/prism_cli/main.py`
- Test: `tests/test_cli_status.py`

**Step 1: Write the failing test**

```python
from typer.testing import CliRunner

from prism_cli.main import app


def test_status_command_invokes_cli():
    runner = CliRunner()
    result = runner.invoke(app, ["status"])
    assert result.exit_code in (0, 1)
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_cli_status.py -v`
Expected: FAIL because `prism_cli.main` does not exist.

**Step 3: Write minimal implementation**

- Add `typer` to project dependencies.
- Add a console script entry point such as:

```toml
[project.scripts]
prism = "prism_cli.main:main"
```

- Create `src/prism_cli/main.py` with a Typer app and a placeholder `status` command.

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_cli_status.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add pyproject.toml src/prism_cli/__init__.py src/prism_cli/main.py tests/test_cli_status.py
git commit -m "feat: scaffold prism terminal cli"
```

### Task 2: Add CLI settings and backend client

**Files:**
- Create: `src/prism_cli/config.py`
- Create: `src/prism_cli/client.py`
- Modify: `src/prism_cli/main.py`
- Test: `tests/test_cli_client.py`

**Step 1: Write the failing test**

```python
from prism_cli.config import CLISettings


def test_cli_settings_default_base_url():
    settings = CLISettings()
    assert settings.backend_base_url == "http://127.0.0.1:8000"
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_cli_client.py -v`
Expected: FAIL because config/client modules do not exist.

**Step 3: Write minimal implementation**

- Add `CLISettings` with env-backed values such as:
  - `PRISM_BACKEND_URL`
  - `PRISM_HTTP_TIMEOUT_SECONDS`
- Add a `BackendClient` wrapper around `httpx.Client` for:
  - `get_health()`
  - `run_backfill()`
  - `get_summary(window_days)`
  - `list_repos(window_days)`
  - `list_prs(window_days, repo_full_name)`
  - `get_latest_weekly_report()`
  - `list_weekly_reports(limit)`
  - `generate_weekly_report()`

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_cli_client.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/prism_cli/config.py src/prism_cli/client.py src/prism_cli/main.py tests/test_cli_client.py
git commit -m "feat: add prism cli backend client"
```

### Task 3: Implement `status` and `sync backfill`

**Files:**
- Modify: `src/prism_cli/main.py`
- Create: `src/prism_cli/render.py`
- Test: `tests/test_cli_status.py`
- Test: `tests/test_cli_sync.py`

**Step 1: Write the failing tests**

```python
def test_status_renders_backend_health():
    ...


def test_sync_backfill_posts_request():
    ...
```

**Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_cli_status.py tests/test_cli_sync.py -v`
Expected: FAIL because commands are placeholders.

**Step 3: Write minimal implementation**

- Add a shared rendering helper for labeled terminal sections.
- Implement:
  - `prism status`
  - `prism sync backfill --lookback-days N`
- Render success and error output without leaking raw stack traces on expected HTTP failures.

**Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_cli_status.py tests/test_cli_sync.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/prism_cli/main.py src/prism_cli/render.py tests/test_cli_status.py tests/test_cli_sync.py
git commit -m "feat: add status and backfill cli commands"
```

### Task 4: Implement weekly report commands

**Files:**
- Modify: `src/prism_cli/main.py`
- Modify: `src/prism_cli/client.py`
- Modify: `src/prism_cli/render.py`
- Test: `tests/test_cli_weekly.py`

**Step 1: Write the failing tests**

```python
def test_weekly_shows_latest_report():
    ...


def test_weekly_generate_creates_report_then_renders_it():
    ...


def test_weekly_list_shows_recent_reports():
    ...
```

**Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_cli_weekly.py -v`
Expected: FAIL because weekly commands are not implemented.

**Step 3: Write minimal implementation**

- Implement:
  - `prism weekly`
  - `prism weekly generate`
  - `prism weekly list --limit N`
- Render metrics and narrative separately so deterministic and AI-backed portions stay legible.

**Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_cli_weekly.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/prism_cli/main.py src/prism_cli/client.py src/prism_cli/render.py tests/test_cli_weekly.py
git commit -m "feat: add weekly report cli commands"
```

### Task 5: Implement repo and PR analytics commands

**Files:**
- Modify: `src/prism_cli/main.py`
- Modify: `src/prism_cli/render.py`
- Test: `tests/test_cli_repos.py`
- Test: `tests/test_cli_prs.py`

**Step 1: Write the failing tests**

```python
def test_repos_renders_repository_summaries():
    ...


def test_prs_renders_pull_request_summaries():
    ...
```

**Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_cli_repos.py tests/test_cli_prs.py -v`
Expected: FAIL because analytics commands are missing.

**Step 3: Write minimal implementation**

- Implement:
  - `prism repos --window-days N`
  - `prism prs --window-days N --repo owner/name`
- Render rows with fixed columns for scanability:
  - repos: activity counts, merge counts, review counts, turnaround
  - PRs: repo, number, title, state, merged, turnaround, review counts

**Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_cli_repos.py tests/test_cli_prs.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/prism_cli/main.py src/prism_cli/render.py tests/test_cli_repos.py tests/test_cli_prs.py
git commit -m "feat: add repo and pr analytics cli commands"
```

### Task 6: Finalize docs and end-to-end verification

**Files:**
- Modify: `README.md`
- Modify: `docs/plans/2026-03-15-phase-2a-terminal-cli.md`
- Test: `tests/test_cli_status.py`
- Test: `tests/test_cli_client.py`
- Test: `tests/test_cli_sync.py`
- Test: `tests/test_cli_weekly.py`
- Test: `tests/test_cli_repos.py`
- Test: `tests/test_cli_prs.py`

**Step 1: Run the full CLI test suite**

Run: `uv run pytest tests/test_cli_status.py tests/test_cli_client.py tests/test_cli_sync.py tests/test_cli_weekly.py tests/test_cli_repos.py tests/test_cli_prs.py -v`
Expected: PASS

**Step 2: Run backend + CLI manually**

Run:

```bash
uv run uvicorn prism_backend.main:app --reload --host 127.0.0.1 --port 8000
uv run prism status
uv run prism weekly
uv run prism repos --window-days 30
uv run prism prs --window-days 30
```

Expected: Commands succeed against the local backend and produce readable output.

**Step 3: Update docs**

- Document CLI setup and example commands in `README.md`.
- Add a short note to this plan if implementation deviated from the original assumptions.

**Step 4: Commit**

```bash
git add README.md docs/plans/2026-03-15-phase-2a-terminal-cli.md tests src/prism_cli pyproject.toml
git commit -m "docs: document prism cli usage"
```
