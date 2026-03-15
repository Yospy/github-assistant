# Phase 2A Terminal CLI Sprint

## Scope

- Build the first terminal product surface for PRism as a deterministic CLI that talks to the Phase 1 backend.
- Cover backend health, manual backfill, weekly report retrieval/generation, repository analytics, and pull request analytics.
- Keep all analytics and business logic in the backend; the CLI is a thin client plus renderer.

## Assumptions

- Phase 1 backend APIs remain the source of truth.
- The backend runs locally or on a reachable base URL before CLI commands are used.
- Chat-style prompting is out of scope for this sprint and belongs to Phase 2B.

## Architectural Decisions

- Use Typer for CLI command structure and argument parsing.
- Use `httpx` to call the existing backend HTTP API.
- Add a dedicated `prism_cli` package instead of mixing CLI code into `prism_backend`.
- Keep command output readable and deterministic with simple terminal tables/sections rather than interactive TUI work.

## Tasks

1. Add CLI dependencies, package metadata, and an executable `prism` entry point.
2. Create CLI configuration loading for backend base URL and request timeouts.
3. Implement a shared backend client for health, sync, report, repo, and PR endpoints.
4. Add deterministic commands: `status`, `sync backfill`, `weekly`, `weekly generate`, `weekly list`, `repos`, and `prs`.
5. Add terminal rendering helpers and user-facing error handling.
6. Add CLI tests with mocked backend responses and update the README with CLI usage.

## Risks

- CLI behavior can drift from backend contracts if response schemas change.
- Poor terminal formatting can make useful analytics hard to scan.
- Transient backend/network failures need clean error messages to avoid a brittle user experience.

## Verification Strategy

- Automated tests for config loading, backend client behavior, command output, and error handling.
- Manual verification against the live Phase 1 backend for each CLI command.
