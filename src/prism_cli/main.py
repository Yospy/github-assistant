from __future__ import annotations

import typer

import httpx

from prism_cli.client import BackendClient
from prism_cli.render import (
    render_backfill,
    render_chat_answer,
    render_error,
    render_health,
    render_prs_table,
    render_repos_table,
    render_weekly_list,
    render_weekly_report,
)

app = typer.Typer(help="PRism — GitHub work intelligence CLI")
sync_app = typer.Typer(help="Sync operations")
weekly_app = typer.Typer(help="Weekly report operations", invoke_without_command=True)

app.add_typer(sync_app, name="sync")
app.add_typer(weekly_app, name="weekly")


def _handle_error(e: Exception) -> None:
    if isinstance(e, httpx.ConnectError):
        typer.echo(render_error("Backend not reachable. Is the server running?"))
    elif isinstance(e, httpx.HTTPStatusError):
        detail = e.response.text
        typer.echo(render_error(f"HTTP {e.response.status_code}: {detail}"))
    else:
        typer.echo(render_error(str(e)))
    raise typer.Exit(code=1)


@app.command()
def status() -> None:
    """Show backend health status."""
    try:
        with BackendClient() as client:
            data = client.get_health()
        typer.echo(render_health(data))
    except Exception as e:
        _handle_error(e)


@sync_app.command("backfill")
def sync_backfill(
    lookback_days: int | None = typer.Option(None, "--lookback-days", "-d", help="Days to look back"),
) -> None:
    """Run a historical backfill from GitHub."""
    try:
        with BackendClient() as client:
            data = client.run_backfill(lookback_days)
        typer.echo(render_backfill(data))
    except Exception as e:
        _handle_error(e)


@weekly_app.callback()
def weekly_default(ctx: typer.Context) -> None:
    """Show the latest weekly report (default) or use subcommands."""
    if ctx.invoked_subcommand is not None:
        return
    try:
        with BackendClient() as client:
            data = client.get_latest_report()
        typer.echo(render_weekly_report(data))
    except Exception as e:
        _handle_error(e)


@weekly_app.command("generate")
def weekly_generate() -> None:
    """Generate a new weekly report."""
    try:
        with BackendClient() as client:
            data = client.generate_report()
        typer.echo(render_weekly_report(data))
    except Exception as e:
        _handle_error(e)


@weekly_app.command("list")
def weekly_list(
    limit: int = typer.Option(10, "--limit", "-n", help="Number of reports to show"),
) -> None:
    """List recent weekly reports."""
    try:
        with BackendClient() as client:
            data = client.list_reports(limit)
        typer.echo(render_weekly_list(data))
    except Exception as e:
        _handle_error(e)


@app.command()
def repos(
    window_days: int = typer.Option(30, "--window-days", "-w", help="Activity window in days"),
) -> None:
    """Show repository activity summary."""
    try:
        with BackendClient() as client:
            data = client.list_repos(window_days)
        typer.echo(render_repos_table(data))
    except Exception as e:
        _handle_error(e)


@app.command()
def prs(
    window_days: int = typer.Option(30, "--window-days", "-w", help="Activity window in days"),
    repo: str | None = typer.Option(None, "--repo", "-r", help="Filter by repo (owner/name)"),
) -> None:
    """Show pull request activity summary."""
    try:
        with BackendClient() as client:
            data = client.list_prs(window_days, repo)
        typer.echo(render_prs_table(data))
    except Exception as e:
        _handle_error(e)


@app.command()
def ask(
    question: str = typer.Argument(help="Question about your GitHub activity"),
    window_days: int = typer.Option(7, "--window-days", "-w", help="Activity window in days"),
) -> None:
    """Ask a one-shot question about your GitHub activity."""
    try:
        with BackendClient() as client:
            data = client.ask_question(question, window_days)
        typer.echo(render_chat_answer(data))
    except Exception as e:
        _handle_error(e)


@app.command()
def chat() -> None:
    """Start an interactive chat session about your GitHub activity."""
    typer.echo("PRism Chat (type 'exit', 'quit', or 'q' to stop)")
    typer.echo("=" * 50)

    try:
        backend = BackendClient()
        client = backend.__enter__()
    except httpx.ConnectError:
        typer.echo(render_error("Backend not reachable. Is the server running?"))
        raise typer.Exit(code=1)
    except Exception as e:
        typer.echo(render_error(str(e)))
        raise typer.Exit(code=1)

    try:
        while True:
            try:
                question = input("\nYou: ").strip()
            except (EOFError, KeyboardInterrupt):
                typer.echo("\nGoodbye!")
                break

            if not question:
                continue
            if question.lower() in ("exit", "quit", "q"):
                typer.echo("Goodbye!")
                break

            try:
                data = client.ask_question(question)
                typer.echo("")
                typer.echo(render_chat_answer(data))
            except httpx.ConnectError:
                typer.echo(render_error("Backend not reachable. Is the server running?"))
            except httpx.HTTPStatusError as e:
                typer.echo(render_error(f"HTTP {e.response.status_code}: {e.response.text}"))
            except Exception as e:
                typer.echo(render_error(str(e)))
    finally:
        backend.__exit__(None, None, None)


def main() -> None:
    app()
