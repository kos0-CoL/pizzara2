"""Gesture CLI commands.

Implements T064: Gesture configuration CLI commands for US5.
"""
import asyncio
import click
from rich.console import Console
from rich.table import Table

from src.services.gesto_service import get_gesto_service
from src.services.gesture_recognition_service import get_gesture_recognition_service
from src.services.command_dispatcher import CommandType
from src.lib.logging_config import get_logger

console = Console()
logger = get_logger(__name__)


@click.group(name="gesture")
def gesture_group() -> None:
    """Gesture management commands."""
    pass


@gesture_group.command("create")
@click.argument("docente_id", type=int)
@click.argument("nombre_gesto")
@click.argument("comando")
@click.option("--description", help="Gesture description")
@click.option("--threshold", type=float, default=0.7, help="Detection threshold (0.1-0.99)")
def create_gesture(
    docente_id: int,
    nombre_gesto: str,
    comando: str,
    description: str,
    threshold: float,
) -> None:
    """Create a new gesture mapping."""
    async def _create():
        service = get_gesto_service()
        try:
            gesto = await service.create_gesture(
                docente_id=docente_id,
                nombre_gesto=nombre_gesto,
                comando_asociado=comando,
                descripcion_movimiento=description,
                umbral_deteccion=threshold,
            )
            console.print(f"[green]Gesture created:[/green] ID {gesto.id}")
            console.print(f"  Gesture: {gesto.nombre_gesto}")
            console.print(f"  Command: {gesto.comando_asociado}")
            console.print(f"  Threshold: {gesto.umbral_deteccion:.2f}")
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")
        except Exception as e:
            console.print(f"[red]Error:[/red] {e}")

    asyncio.run(_create())


@gesture_group.command("list")
@click.option("--docente-id", type=int, help="Filter by teacher ID")
@click.option("--active-only", is_flag=True, help="Show only active gestures")
def list_gestures(docente_id: int, active_only: bool) -> None:
    """List configured gestures."""
    async def _list():
        service = get_gesto_service()
        if docente_id:
            gestures = await service.get_teacher_gestures(docente_id, active_only)
        else:
            console.print("[yellow]--docente-id required[/yellow]")
            return

        if not gestures:
            console.print("[dim]No gestures configured[/dim]")
            return

        table = Table(title="Configured Gestures")
        table.add_column("ID", style="cyan")
        table.add_column("Gesture", style="green")
        table.add_column("Command", style="magenta")
        table.add_column("Threshold", style="yellow")
        table.add_column("Active", style="white")

        for g in gestures:
            active = "[green]Yes[/green]" if g.activo else "[dim]No[/dim]"
            table.add_row(
                str(g.id),
                g.nombre_gesto,
                g.comando_asociado,
                f"{g.umbral_deteccion:.2f}",
                active,
            )

        console.print(table)

    asyncio.run(_list())


@gesture_group.command("view")
@click.argument("gesto_id", type=int)
def view_gesture(gesto_id: int) -> None:
    """View gesture details."""
    async def _view():
        service = get_gesto_service()
        gesto = await service.get_gesture(gesto_id)

        if not gesto:
            console.print(f"[red]Gesture {gesto_id} not found[/red]")
            return

        from rich.table import Table
        table = Table(title=f"Gesture {gesto_id}")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("ID", str(gesto.id))
        table.add_row("Teacher ID", str(gesto.docente_id))
        table.add_row("Name", gesto.nombre_gesto)
        table.add_row("Command", gesto.comando_asociado)
        table.add_row("Description", gesto.descripcion_movimiento or "[dim]N/A[/dim]")
        table.add_row("Threshold", f"{gesto.umbral_deteccion:.2f}")
        table.add_row("Active", "[green]Yes[/green]" if gesto.activo else "[dim]No[/dim]")
        table.add_row("Training Data", gesto.datos_entrenamiento or "[dim]Not trained[/dim]")

        console.print(table)

    asyncio.run(_view())


@gesture_group.command("update")
@click.argument("gesto_id", type=int)
@click.option("--name", help="New gesture name")
@click.option("--command", help="New command")
@click.option("--description", help="New description")
@click.option("--threshold", type=float, help="New threshold")
@click.option("--active/--inactive", "active", default=None, help="Enable/disable gesture")
def update_gesture(
    gesto_id: int,
    name: str,
    command: str,
    description: str,
    threshold: float,
    active: bool,
) -> None:
    """Update gesture configuration."""
    async def _update():
        service = get_gesto_service()
        try:
            gesto = await service.update_gesture(
                gesto_id,
                nombre_gesto=name,
                comando_asociado=command,
                descripcion_movimiento=description,
                umbral_deteccion=threshold,
                activo=active,
            )
            console.print(f"[green]Gesture {gesto_id} updated[/green]")
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")

    asyncio.run(_update())


@gesture_group.command("delete")
@click.argument("gesto_id", type=int)
@click.option("--force", is_flag=True, help="Skip confirmation")
def delete_gesture(gesto_id: int, force: bool) -> None:
    """Delete a gesture."""
    async def _delete():
        from rich.prompt import Confirm
        service = get_gesto_service()
        gesto = await service.get_gesture(gesto_id)

        if not gesto:
            console.print(f"[red]Gesture {gesto_id} not found[/red]")
            return

        if not force:
            if not Confirm.ask(f"Delete gesture '{gesto.nombre_gesto}'?"):
                console.print("[yellow]Cancelled[/yellow]")
                return

        success = await service.delete_gesture(gesto_id)
        if success:
            console.print(f"[green]Gesture {gesto_id} deleted[/green]")
        else:
            console.print(f"[red]Failed to delete gesture {gesto_id}[/red]")

    asyncio.run(_delete())


@gesture_group.command("commands")
def list_commands() -> None:
    """List available system commands."""
    service = get_gesto_service()
    commands = service.get_available_commands()

    table = Table(title="Available System Commands")
    table.add_column("Command", style="cyan")
    table.add_column("Description", style="green")

    descriptions = {
        "INICIAR_SESION": "Start a new class session",
        "PAUSAR_SESION": "Pause current session",
        "REANUDAR_SESION": "Resume paused session",
        "CAPTURAR_MANUAL": "Trigger manual capture",
        "FINALIZAR_SESION": "End current session",
        "ACTIVAR_MODO_X": "Activate special mode",
    }

    for cmd in commands:
        desc = descriptions.get(cmd, "")
        table.add_row(cmd, desc)

    console.print(table)


@gesture_group.command("status")
def gesture_status() -> None:
    """Show gesture service status."""
    service = get_gesto_service()
    rec = get_gesture_recognition_service()

    table = Table(title="Gesture Service Status")
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="green")

    table.add_row("Gesture Recognition", "[green]Available[/green]" if rec.is_available() else "[yellow]Unavailable[/yellow]")
    table.add_row("Fallback (CLI)", "[green]Available[/green]")

    console.print(table)
