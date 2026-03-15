# Repository Guidelines

## Project Structure & Module Organization

- `src/prism_backend/`: FastAPI backend code for webhooks, GitHub App auth, SQLite persistence, metrics, reports, and scheduling.
- `tests/`: pytest suite for health, webhook ingestion, backfill, reports, and GitHub client behavior.
- `alembic/`: migration scaffolding for schema evolution.
- `data/`: local runtime data such as the SQLite database.
- `sprints/` and `docs/plans/`: sprint summaries and implementation plans. Add or update these before non-trivial work.

Keep new backend modules under `src/prism_backend/`. If Phase 2 CLI work starts, place it in a separate package such as `src/prism_cli/` rather than mixing it into the backend.

## Build, Test, and Development Commands

- `uv sync`: install runtime and dev dependencies from `pyproject.toml`.
- `uv run uvicorn prism_backend.main:app --reload --host 127.0.0.1 --port 8000`: run the backend locally.
- `uv run pytest`: run the full test suite.
- `uv run pytest tests/test_webhook.py -v`: run a focused test file during iteration.
- `ngrok http 8000`: expose the local backend so the GitHub App can reach `/webhooks/github`.

## Coding Style & Naming Conventions

- Target Python `3.13` and keep lines within the Ruff limit of `100`.
- Follow the existing layout: `snake_case` for modules/functions, `PascalCase` for classes, and explicit, descriptive names for endpoints and models.
- Use minimal comments; add them only where the code is not obvious.
- Prefer small, boundary-respecting changes over broad refactors.

## Testing Guidelines

- Use `pytest` for all tests and keep tests under `tests/test_*.py`.
- Add tests for every code change, especially webhook normalization, backfill behavior, and reporting windows.
- Before marking work complete, run `uv run pytest` and review the diff for side effects.

## Commit & Pull Request Guidelines

- Use concise conventional-style subjects already present in history, for example: `feat: add grounded chat api` or `chore: ignore generated artifacts`.
- Keep commits focused and logically scoped.
- PRs should include: purpose, key files changed, verification performed, and any config or webhook setup needed for reviewers.

## Security & Configuration Tips

- Never commit `.env`, GitHub App private keys, SQLite data, or generated runtime artifacts.
- Keep `GITHUB_USERNAME`, app credentials, webhook secret, and `OPENAI_API_KEY` in local environment configuration only.
- If `ngrok` URL changes, update the GitHub App webhook URL to `https://<ngrok-domain>/webhooks/github`.
