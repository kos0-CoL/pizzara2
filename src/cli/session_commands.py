"""Session management CLI commands.

Implements T027: Session CLI commands for US1.
"""
import asyncio
import click
from datetime import datetime, timedelta
from rich.console import Console
from rich.table import Table
from rich.tree import Tree

from src.services.sesion_service import get_sesion_service
from src.models.sesion_clase import SessionState
from src.lib.logging_config import get_logger

console = Console()
logger = get_logger(__name__)


def format_duration(seconds: int) -> str:
    """Format duration in human-readable format."""
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes}m {secs}s"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f"{hours}h {minutes}m"


def format_datetime(dt: datetime) -> str:
    """Format datetime for display."""
    return dt.strftime("%Y-%m-%d %H:%M:%S")


@click.group(name="session")
def session_group() -> None:
    """Session management commands."""
    pass


@session_group.command("create")
@click.option("--teacher-id", type=int, help="Teacher ID")
@click.option("--teacher-name", help="Teacher name for display")
def create_session(teacher_id: int, teacher_name: str) -> None:
    """Create a new session."""
    async def _create():
        service = get_sesion_service()
        session = await service.create_session(
            docente_id=teacher_id,
            nombre_docente=teacher_name,
        )
        console.print(f"[green]Session created:[/green] ID {session.id}")
        console.print(f"  State: {session.estado.value}")
        console.print(f"  Teacher: {teacher_name or teacher_id or 'N/A'}")

    asyncio.run(_create())


@session_group.command("start")
@click.argument("session_id", type=int)
def start_session(session_id: int) -> None:
    """Start an inactive session."""
    async def _start():
        service = get_sesion_service()
        try:
            session = await service.start_session(session_id)
            console.print(f"[green]Session {session_id} started[/green]")
            console.print(f"  Started at: {format_datetime(session.fecha_inicio)}")
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")

    asyncio.run(_start())


@session_group.command("pause")
@click.argument("session_id", type=int)
def pause_session(session_id: int) -> None:
    """Pause an active session."""
    async def _pause():
        service = get_sesion_service()
        try:
            session = await service.pause_session(session_id)
            console.print(f"[yellow]Session {session_id} paused[/yellow]")
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")

    asyncio.run(_pause())


@session_group.command("resume")
@click.argument("session_id", type=int)
def resume_session(session_id: int) -> None:
    """Resume a paused session."""
    async def _resume():
        service = get_sesion_service()
        try:
            session = await service.resume_session(session_id)
            console.print(f"[green]Session {session_id} resumed[/green]")
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")

    asyncio.run(_resume())


@session_group.command("end")
@click.argument("session_id", type=int)
def end_session(session_id: int) -> None:
    """End a session."""
    async def _end():
        service = get_sesion_service()
        try:
            session = await service.end_session(session_id)
            console.print(f"[blue]Session {session_id} ended[/blue]")
            console.print(f"  Duration: {format_duration(session.duracion_segundos or 0)}")
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")

    asyncio.run(_end())


@session_group.command("status")
@click.argument("session_id", type=int, required=False)
def session_status(session_id: int) -> None:
    """Show session status."""
    async def _status():
        service = get_sesion_service()

        if session_id:
            session = await service.get_session(session_id)
            if not session:
                console.print(f"[red]Session {session_id} not found[/red]")
                return
        else:
            session = await service.get_active_session()
            if not session:
                console.print("[yellow]No active session[/yellow]")
                return
            session_id = session.id

        table = Table(title=f"Session {session_id} Status")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")

        state_colors = {
            "inactiva": "[dim]",
            "activa": "[green]",
            "pausada": "[yellow]",
            "finalizada": "[blue]",
        }
        estado = session.estado.value
        estado_color = state_colors.get(estado, "")
        estado_str = f"{estado_color}{estado}[/]"

        table.add_row("ID", str(session.id))
        table.add_row("State", estado_str)
        table.add_row("Started", format_datetime(session.fecha_inicio) if session.fecha_inicio else "N/A")
        table.add_row("Teacher ID", str(session.docente_id or "N/A"))

        if session.fecha_fin:
            table.add_row("Ended", format_datetime(session.fecha_fin))

        if session.duracion_segundos:
            table.add_row("Duration", format_duration(session.duracion_segundos))

        console.print(table)

    asyncio.run(_status())


@session_group.command("list")
@click.option("--teacher-id", type=int, help="Filter by teacher")
@click.option("--days", type=int, default=7, help="Show sessions from last N days")
@click.option("--state", type=str, help="Filter by state (inactiva/activa/pausada/finalizada)")
def list_sessions(teacher_id: int, days: int, state: str) -> None:
    """List all sessions."""
    async def _list():
        service = get_sesion_service()

        # Get sessions
        if teacher_id:
            sessions = await service._repo.get_by_docente(teacher_id, limit=100)
        else:
            # Get recent sessions
            end = datetime.utcnow()
            start = end - timedelta(days=days)
            sessions = await service._repo.get_by_date_range(start, end)

        # Filter by state if specified
        if state:
            try:
                state_enum = SessionState(state)
                sessions = [s for s in sessions if s.estado == state_enum]
            except ValueError:
                console.print(f"[red]Invalid state:[/red] {state}")
                return

        if not sessions:
            console.print("[dim]No sessions found[/dim]")
            return

        table = Table(title="Sessions")
        table.add_column("ID", style="cyan")
        table.add_column("State", style="magenta")
        table.add_column("Started", style="green")
        table.add_column("Duration", style="yellow")
        table.add_column("Teacher", style="blue")

        for s in sessions:
            duration = format_duration(s.duracion_segundos) if s.duracion_segundos else "—"
            started = format_datetime(s.fecha_inicio) if s.fecha_inicio else "—"
            table.add_row(
                str(s.id),
                s.estado.value,
                started,
                duration,
                str(s.docente_id or "—"),
            )

        console.print(table)
        console.print(f"\n[dim]{len(sessions)} session(s)[/dim]")

    asyncio.run(_list())


@session_group.command("timeline")
@click.argument("session_id", type=int)
def session_timeline(session_id: int) -> None:
    """Show session event timeline."""
    async def _timeline():
        service = get_sesion_service()

        events = await service.get_session_timeline(session_id)
        if not events:
            console.print("[dim]No events for this session[/dim]")
            return

        tree = Tree(f"[cyan]Session {session_id} Timeline[/cyan]")

        for event in events:
            import json
            datos = event.get("datos")
            if datos:
                try:
                    datos = json.loads(datos)
                except json.JSONDecodeError:
                    pass

            event_str = f"[yellow]{format_datetime(event['timestamp'])}[/yellow] — {event['tipo']}"
            if datos:
                event_str += f" [dim]({datos})[/dim]"

            tree.add(event_str)

        console.print(tree)

    asyncio.run(_timeline())


@session_group.command("active")
def show_active() -> None:
    """Show the currently active session."""
    async def _active():
        service = get_sesion_service()
        session = await service.get_active_session()

        if not session:
            console.print("[yellow]No active session[/yellow]")
            return

        console.print(f"[green]Active session:[/green] {session.id}")
        console.print(f"  State: {session.estado.value}")

        if session.estado == SessionState.PAUSADA:
            console.print("  [yellow](PAUSED — captures disabled)[/yellow]")

    asyncio.run(_active())
