# PRism

GitHub work intelligence — backend, CLI, and chat.

## Run

```bash
uv sync
uv run uvicorn prism_backend.main:app --reload
```

## CLI

The `prism` CLI wraps the backend over HTTP. Start the backend first, then:

```bash
# Health check
prism status

# Backfill historical data from GitHub
prism sync backfill
prism sync backfill --lookback-days 30

# Repository analytics
prism repos
prism repos --window-days 7

# Pull request analytics
prism prs
prism prs --window-days 14 --repo owner/name

# Weekly reports
prism weekly                  # show latest report
prism weekly generate         # generate a new report
prism weekly list --limit 5   # list recent reports
```

### Chat

Ask questions about your GitHub activity. Requires the backend running. Uses OpenAI when `OPENAI_API_KEY` is set; falls back to a deterministic summary otherwise.

```bash
# One-shot question
prism ask "What did I do this week?"
prism ask "Which repos was I most active in?" --window-days 14

# Interactive chat session
prism chat
```

### CLI Configuration

| Variable | Default | Description |
|---|---|---|
| `PRISM_BACKEND_URL` | `http://127.0.0.1:8000` | Backend base URL |
| `PRISM_HTTP_TIMEOUT_SECONDS` | `30` | HTTP request timeout |

## Backend Verification

1. Start the backend.
2. Expose it with `ngrok`.
3. Set the GitHub App webhook URL to `https://<ngrok-domain>/webhooks/github`.
4. Make sure `GITHUB_USERNAME` matches the GitHub account whose work you want summarized.
5. Trigger a GitHub event or run a manual backfill.
6. Check `GET /activity/summary`, `GET /repos`, `GET /prs`, and `POST /reports/weekly/generate`.

## Tests

```bash
uv run pytest tests/ -v
```
