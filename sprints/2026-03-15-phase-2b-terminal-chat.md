# Phase 2B Terminal Chat Sprint

## Scope

- Add a grounded chat/query surface to PRism so terminal users can ask free-form questions about their GitHub activity.
- Reuse the Phase 1 SQLite data and report logic rather than introducing a second analytics path.
- Keep the chat system read-only and evidence-backed; no autonomous GitHub writes or task execution.

## Assumptions

- Phase 2A deterministic CLI commands are the primary terminal surface and exist before this sprint starts.
- OpenAI remains the only model provider in scope.
- The backend will own question grounding and model orchestration so the CLI stays thin.

## Architectural Decisions

- Add backend chat endpoints rather than calling OpenAI directly from the CLI.
- Build a small question-analysis layer that gathers structured context from SQLite before prompting the model.
- Start with stateless `ask` plus a simple terminal REPL; do not build persisted multi-session chat history yet.
- Responses must separate answer text from supporting evidence to reduce generic model output.

## Tasks

1. Add backend schemas and a chat endpoint for grounded question answering.
2. Build a context assembler that maps questions to summary, repo, PR, and weekly-report data.
3. Add a prompt/response layer that produces evidence-backed answers from structured context.
4. Implement CLI commands for one-shot `ask` and an interactive `chat` loop.
5. Add tests for grounding, chat endpoint behavior, and CLI rendering.
6. Update the README with terminal chat usage and known limitations.

## Risks

- Ungrounded prompts can produce generic answers even with real data available.
- Chat scope can sprawl into a pseudo-agent if command boundaries are not kept strict.
- Long structured context can increase latency and token cost if not trimmed carefully.

## Verification Strategy

- Automated tests for context selection, chat response shape, and CLI chat flows.
- Manual verification with real SQLite data and both one-shot and REPL-style questions.
