# PRism Backend

Phase 1 backend for GitHub App webhook ingestion, SQLite storage, historical backfill, and report APIs.

## Run

```bash
uv sync
uv run uvicorn prism_backend.main:app --reload
```

## Verify

1. Start the backend.
2. Expose it with `ngrok`.
3. Set the GitHub App webhook URL to `https://<ngrok-domain>/webhooks/github`.
4. Trigger a GitHub event or run a manual backfill.

