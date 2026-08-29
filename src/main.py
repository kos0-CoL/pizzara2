#!/usr/bin/env python3
"""Pizzara - Sistema Inteligente de Captura y Análisis de Clases.

Entry point for CLI interface.
"""
import asyncio
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

import click
from rich.console import Console

from src.lib.config import get_config
from src.lib.logging_config import setup_logging
from src.models.database import db

console = Console()


async def init_database() -> None:
    """Initialize database on startup."""
    await db.initialize()


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
@click.option("--debug", is_flag=True, help="Enable debug mode")
@click.pass_context
def cli(ctx: click.Context, verbose: bool, debug: bool) -> None:
    """Pizzara — Sistema Inteligente de Captura y Análisis de Clases."""
    ctx.ensure_object(dict)

    # Setup logging
    log_level = "DEBUG" if debug else ("INFO" if verbose else "WARNING")
    logger = setup_logging(level=log_level, verbose=verbose)
    ctx.obj["logger"] = logger
    ctx.obj["verbose"] = verbose or debug

    # Load config
    config = get_config()
    ctx.obj["config"] = config

    # Initialize database
    try:
        await init_database()
    except Exception as e:
        console.print(f"[red]Database initialization failed:[/red] {e}")
        if debug:
            raise

    if verbose or debug:
        console.print(f"[dim]Pizzara v{__import__('src').__version__}[/dim]")


@cli.command()
def version() -> None:
    """Show version information."""
    from src import __version__
    console.print(f"Pizzara v{__version__}")


@cli.command()
@click.pass_context
def status(ctx: click.Context) -> None:
    """Show current session status."""
    from src.services.sesion_service import get_sesion_service

    async def _status():
        service = get_sesion_service()
        session = await service.get_active_session()

        if not session:
            console.print("[yellow]No active session[/yellow]")
            return

        from src.cli.session_commands import format_datetime
        console.print(f"[green]Active session:[/green] {session.id}")
        console.print(f"  State: {session.estado.value}")
        if session.fecha_inicio:
            console.print(f"  Started: {format_datetime(session.fecha_inicio)}")

    asyncio.run(_status())


@cli.command()
@click.option("--teacher-name", help="Teacher name for the session")
@click.option("--teacher-id", type=int, help="Teacher ID")
def start(teacher_name: str, teacher_id: int) -> None:
    """Create and start a new session."""
    from src.services.sesion_service import get_sesion_service
    from src.cli.session_commands import format_datetime

    async def _start():
        service = get_sesion_service()

        # Create session
        session = await service.create_session(
            docente_id=teacher_id,
            nombre_docente=teacher_name,
        )
        console.print(f"[green]Session created:[/green] ID {session.id}")

        # Start session
        session = await service.start_session(session.id)
        console.print(f"[green]Session started:[/green]")
        console.print(f"  ID: {session.id}")
        console.print(f"  Started: {format_datetime(session.fecha_inicio)}")
        console.print(f"  Teacher: {teacher_name or teacher_id or 'N/A'}")

    asyncio.run(_start())


@cli.command()
@click.option("--session-id", type=int, help="Session ID (uses active session)")
def capture(session_id: int) -> None:
    """Capture current whiteboard content."""
    from src.cli.capture_commands import manual_capture
    # Pass to capture group
    from src.services.sesion_service import get_sesion_service
    import asyncio

    async def _capture():
        if not session_id:
            service = get_sesion_service()
            session = await service.get_active_session()
            if session:
                session_id = session.id
            else:
                console.print("[red]No active session. Use --session-id[/red]")
                return

        await _do_capture(session_id)

    async def _do_capture(sid):
        from src.services.manual_capture import get_manual_capture
        manual = get_manual_capture()
        result = await manual.trigger(sid)
        if result:
            console.print(f"[green]Captured:[/green] {result['id']}")
            console.print(f"  Path: {result['path']}")
        else:
            console.print("[yellow]Capture failed: camera unavailable[/yellow]")

    asyncio.run(_capture())


@cli.command()
def list_sessions() -> None:
    """List all sessions."""
    from src.cli.session_commands import list_sessions as _list_cmd
    _list_cmd.callback(days=7)


# Import and register session commands
from src.cli.session_commands import session_group
from src.cli.capture_commands import capture_group
from src.cli.teacher_commands import teacher_group
from src.cli.gesture_commands import gesture_group
from src.cli.report_commands import report_group
from src.cli.review_commands import review_group
from src.cli.shared_knowledge_commands import shared_group

cli.add_command(session_group, name="session")
cli.add_command(capture_group, name="capture")
cli.add_command(teacher_group, name="teacher")
cli.add_command(gesture_group, name="gesture")
cli.add_command(report_group, name="report")
cli.add_command(review_group, name="review")
cli.add_command(shared_group, name="shared")


def main() -> None:
    """Main entry point."""
    try:
        cli(obj={}, standalone_mode=False)
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation cancelled by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        sys.exit(1)
    finally:
        # Cleanup database connection
        asyncio.run(db.close())


if __name__ == "__main__":
    main()
