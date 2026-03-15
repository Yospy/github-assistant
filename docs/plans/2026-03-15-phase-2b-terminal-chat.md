# Phase 2B Terminal Chat Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a grounded terminal chat layer so users can ask free-form questions about their GitHub activity without bypassing the backend’s structured data model.

**Architecture:** Extend the backend with a read-only chat endpoint that assembles evidence from SQLite and existing report/metric services, then calls OpenAI with a constrained prompt. Extend the CLI with a one-shot `ask` command and a simple `chat` REPL that renders answers plus supporting evidence.

**Tech Stack:** Python 3.13, FastAPI, OpenAI SDK, Typer, httpx, pytest

---

This implementation assumes Phase 2A exists first. Chat should stay thin at the CLI layer and grounded at the backend layer; do not duplicate analytics logic or add GitHub write actions in this sprint.

### Task 1: Add chat schemas and backend endpoint

**Files:**
- Modify: `src/prism_backend/schemas.py`
- Modify: `src/prism_backend/main.py`
- Create: `src/prism_backend/chat.py`
- Test: `tests/test_chat_api.py`

**Step 1: Write the failing test**

```python
def test_chat_endpoint_returns_grounded_response():
    response = client.post("/chat/ask", json={"question": "What did I do this week?"})
    assert response.status_code == 200
    assert "answer" in response.json()
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_chat_api.py -v`
Expected: FAIL because the endpoint and schemas do not exist.

**Step 3: Write minimal implementation**

- Add request/response schemas for:
  - `ChatQuestionRequest`
  - `ChatEvidenceItem`
  - `ChatAnswerResponse`
- Add `POST /chat/ask` in `src/prism_backend/main.py`.
- Add a placeholder chat service in `src/prism_backend/chat.py`.

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_chat_api.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/prism_backend/schemas.py src/prism_backend/main.py src/prism_backend/chat.py tests/test_chat_api.py
git commit -m "feat: add grounded chat api surface"
```

### Task 2: Build structured context assembly

**Files:**
- Modify: `src/prism_backend/chat.py`
- Modify: `src/prism_backend/metrics.py`
- Modify: `src/prism_backend/reports.py`
- Test: `tests/test_chat_context.py`

**Step 1: Write the failing test**

```python
def test_context_builder_collects_summary_repo_and_pr_evidence():
    context = build_chat_context(...)
    assert context.summary_metrics["authored_pull_requests_opened"] >= 0
    assert isinstance(context.repositories, list)
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_chat_context.py -v`
Expected: FAIL because no context builder exists.

**Step 3: Write minimal implementation**

- Add a context builder that:
  - derives a reasonable default window from the question
  - pulls summary metrics
  - pulls top repository summaries
  - pulls recent PR summaries
  - optionally includes the latest weekly report if relevant
- Keep the evidence payload compact and deterministic.

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_chat_context.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/prism_backend/chat.py src/prism_backend/metrics.py src/prism_backend/reports.py tests/test_chat_context.py
git commit -m "feat: assemble grounded chat context"
```

### Task 3: Add OpenAI-backed grounded answer generation

**Files:**
- Modify: `src/prism_backend/chat.py`
- Test: `tests/test_chat_api.py`
- Test: `tests/test_chat_prompting.py`

**Step 1: Write the failing tests**

```python
def test_chat_uses_structured_context_in_prompt():
    ...


def test_chat_falls_back_when_openai_is_not_configured():
    ...
```

**Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_chat_api.py tests/test_chat_prompting.py -v`
Expected: FAIL because prompting and fallback behavior are not implemented.

**Step 3: Write minimal implementation**

- Add a prompt builder that instructs the model to:
  - answer only from provided evidence
  - avoid generic advice
  - separate direct answer from evidence bullets
- Add a no-OpenAI fallback that returns a deterministic summary from the assembled context.
- Return both `answer` and `evidence` in the API response.

**Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_chat_api.py tests/test_chat_prompting.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/prism_backend/chat.py tests/test_chat_api.py tests/test_chat_prompting.py
git commit -m "feat: add grounded chat answer generation"
```

### Task 4: Add CLI `ask` command

**Files:**
- Modify: `src/prism_cli/client.py`
- Modify: `src/prism_cli/main.py`
- Modify: `src/prism_cli/render.py`
- Test: `tests/test_cli_ask.py`

**Step 1: Write the failing test**

```python
def test_ask_command_renders_answer_and_evidence():
    ...
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_cli_ask.py -v`
Expected: FAIL because the command does not exist.

**Step 3: Write minimal implementation**

- Add `BackendClient.ask_question(question)`.
- Implement:
  - `prism ask "What did I do this week?"`
- Render answer first and evidence below it in a clearly separated format.

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_cli_ask.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/prism_cli/client.py src/prism_cli/main.py src/prism_cli/render.py tests/test_cli_ask.py
git commit -m "feat: add terminal ask command"
```

### Task 5: Add CLI interactive chat loop

**Files:**
- Modify: `src/prism_cli/main.py`
- Modify: `src/prism_cli/render.py`
- Test: `tests/test_cli_chat.py`

**Step 1: Write the failing test**

```python
def test_chat_command_runs_repl_until_exit():
    ...
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_cli_chat.py -v`
Expected: FAIL because interactive chat is not implemented.

**Step 3: Write minimal implementation**

- Implement `prism chat`.
- Use a simple REPL loop:
  - read question
  - call backend `/chat/ask`
  - render answer/evidence
  - exit on `exit` or `quit`
- Keep session history local to the running process only.

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_cli_chat.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/prism_cli/main.py src/prism_cli/render.py tests/test_cli_chat.py
git commit -m "feat: add interactive prism chat"
```

### Task 6: Finalize docs and verification

**Files:**
- Modify: `README.md`
- Modify: `docs/plans/2026-03-15-phase-2b-terminal-chat.md`
- Test: `tests/test_chat_api.py`
- Test: `tests/test_chat_context.py`
- Test: `tests/test_chat_prompting.py`
- Test: `tests/test_cli_ask.py`
- Test: `tests/test_cli_chat.py`

**Step 1: Run the full chat test suite**

Run: `uv run pytest tests/test_chat_api.py tests/test_chat_context.py tests/test_chat_prompting.py tests/test_cli_ask.py tests/test_cli_chat.py -v`
Expected: PASS

**Step 2: Run a manual local verification**

Run:

```bash
uv run uvicorn prism_backend.main:app --reload --host 127.0.0.1 --port 8000
uv run prism ask "What did I do this week?"
uv run prism chat
```

Expected: The one-shot and REPL flows both return grounded answers backed by real SQLite data.

**Step 3: Update docs**

- Document chat usage, limitations, and OpenAI dependency in `README.md`.
- Add a short note to this plan if implementation diverged from the original prompt/REPL approach.

**Step 4: Commit**

```bash
git add README.md docs/plans/2026-03-15-phase-2b-terminal-chat.md tests src/prism_backend src/prism_cli
git commit -m "docs: document prism terminal chat usage"
```
