# Phase 1 Backend Sprint

## Scope

- Build the FastAPI backend for GitHub App webhooks, SQLite persistence, historical backfill, read APIs, and weekly report generation.

## Assumptions

- Development is local-first through `ngrok`.
- SQLite is the MVP database.
- CLI is out of scope for this sprint.

## Architectural Decisions

- FastAPI for HTTP endpoints
- SQLAlchemy for persistence
- APScheduler for weekly report scheduling
- OpenAI only for report narrative generation

## Tasks

1. Scaffold the backend project and dependency configuration.
2. Build typed settings, database bootstrap, and health checks.
3. Implement GitHub App authentication and API client helpers.
4. Add webhook verification, raw delivery storage, and normalization.
5. Add historical backfill and read/report APIs.
6. Add weekly report generation and scheduler.
7. Add tests and a local verification runbook.

## Risks

- Webhook URL churn from `ngrok`
- GitHub API normalization edge cases
- Missing installation ID before first webhook/backfill

## Verification Strategy

- Automated tests for config, webhook verification, backfill, report generation, and APIs
- Manual end-to-end verification using a real GitHub event through `ngrok`

