"""Teacher CLI commands.

Implements T050: Teacher profile CLI commands for US4.
"""
import asyncio
import click
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, Confirm

from src.services.teacher_service import get_teacher_service
from src.services.facial_recognition_service import get_facial_recognition_service
from src.lib.logging_config import get_logger

console = Console()
logger = get_logger(__name__)


def format_datetime(dt) -> str:
    """Format datetime for display."""
    if dt is None:
        return "N/A"
    from datetime import datetime
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt.replace("Z", "+00:00"))
    return dt.strftime("%Y-%m-%d %H:%M:%S")


@click.group(name="teacher")
def teacher_group() -> None:
    """Teacher management commands."""
    pass


@teacher_group.command("create")
@click.argument("name")
@click.option("--threshold", type=float, default=0.6, help="Recognition threshold (0.1-0.99)")
def create_teacher(name: str, threshold: float) -> None:
    """Create a new teacher profile."""
    async def _create():
        service = get_teacher_service()
        try:
            teacher = await service.create_teacher(name)
            console.print(f"[green]Teacher created:[/green] ID {teacher.id}")
            console.print(f"  Name: {teacher.nombre}")
            console.print(f"  Threshold: {teacher.umbral_reconocimiento}")
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")

    asyncio.run(_create())


@teacher_group.command("list")
def list_teachers() -> None:
    """List all registered teachers."""
    async def _list():
        service = get_teacher_service()
        teachers = await service.get_all_teachers()

        if not teachers:
            console.print("[dim]No teachers registered[/dim]")
            return

        table = Table(title="Registered Teachers")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="green")
        table.add_column("Facial Active", style="magenta")
        table.add_column("Threshold", style="yellow")
        table.add_column("Last Registration", style="dim")

        for t in teachers:
            facial_status = "[green]Yes[/green]" if t.registro_activo else "[dim]No[/dim]"
            table.add_row(
                str(t.id),
                t.nombre,
                facial_status,
                f"{t.umbral_reconocimiento:.2f}",
                format_datetime(t.ultimo_registro) if t.ultimo_registro else "[dim]Never[/dim]",
            )

        console.print(table)

    asyncio.run(_list())


@teacher_group.command("view")
@click.argument("teacher_id", type=int)
def view_teacher(teacher_id: int) -> None:
    """View teacher details."""
    async def _view():
        service = get_teacher_service()
        teacher = await service.get_teacher(teacher_id)

        if not teacher:
            console.print(f"[red]Teacher {teacher_id} not found[/red]")
            return

        table = Table(title=f"Teacher {teacher_id}")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("ID", str(teacher.id))
        table.add_row("Name", teacher.nombre)
        table.add_row("Facial Recognition", "[green]Active[/green]" if teacher.registro_activo else "[dim]Inactive[/dim]")
        table.add_row("Recognition Threshold", f"{teacher.umbral_reconocimiento:.2f}")
        table.add_row("Last Registered", format_datetime(teacher.ultimo_registro))
        table.add_row("Created", format_datetime(teacher.created_at))
        table.add_row("Updated", format_datetime(teacher.updated_at))

        console.print(table)

        # Check facial recognition status
        facial = get_facial_recognition_service()
        if facial.is_available():
            console.print(f"\n[green]Facial recognition:[/green] Available")
            samples = facial.get_sample_count(teacher_id)
            console.print(f"  Samples: {samples}")
        else:
            console.print("\n[yellow]Facial recognition:[/yellow] Not available")

    asyncio.run(_view())


@teacher_group.command("update")
@click.argument("teacher_id", type=int)
@click.option("--name", help="New teacher name")
@click.option("--threshold", type=float, help="Recognition threshold")
@click.option("--facial/--no-facial", "facial_active", default=None, help="Enable/disable facial recognition")
def update_teacher(
    teacher_id: int,
    name: str,
    threshold: float,
    facial_active: bool,
) -> None:
    """Update teacher profile."""
    async def _update():
        service = get_teacher_service()
        try:
            teacher = await service.update_teacher(
                teacher_id,
                nombre=name,
                registro_activo=facial_active,
                umbral_reconocimiento=threshold,
            )
            console.print(f"[green]Teacher {teacher_id} updated[/green]")
        except ValueError as e:
            console.print(f"[red]Error:[/red] {e}")

    asyncio.run(_update())


@teacher_group.command("delete")
@click.argument("teacher_id", type=int)
@click.option("--force", is_flag=True, help="Skip confirmation")
def delete_teacher(teacher_id: int, force: bool) -> None:
    """Delete a teacher profile."""
    async def _delete():
        service = get_teacher_service()
        teacher = await service.get_teacher(teacher_id)

        if not teacher:
            console.print(f"[red]Teacher {teacher_id} not found[/red]")
            return

        if not force:
            if not Confirm.ask(f"Delete teacher '{teacher.nombre}' and all associated data?"):
                console.print("[yellow]Cancelled[/yellow]")
                return

        success = await service.delete_teacher(teacher_id)
        if success:
            console.print(f"[green]Teacher {teacher_id} deleted[/green]")
        else:
            console.print(f"[red]Failed to delete teacher {teacher_id}[/red]")

    asyncio.run(_delete())


@teacher_group.command("register")
@click.argument("teacher_id", type=int)
@click.option("--samples", type=int, default=5, help="Number of samples to collect")
def register_facial(teacher_id: int, samples: int) -> None:
    """Start guided facial registration for a teacher.

    This runs an interactive registration flow collecting face samples.
    """
    async def _register():
        service = get_teacher_service()
        teacher = await service.get_teacher(teacher_id)

        if not teacher:
            console.print(f"[red]Teacher {teacher_id} not found[/red]")
            return

        facial = get_facial_recognition_service()
        if not facial.is_available():
            console.print("[yellow]Facial recognition is not available[/yellow]")
            console.print("[dim]Manual identification will be used as fallback[/dim]")
            return

        console.print(f"[cyan]Facial Registration for {teacher.nombre}[/cyan]")
        console.print(f"Collecting {samples} face samples...\n")

        # Start registration
        status = await service.start_facial_registration(teacher_id)
        if not status["started"]:
            console.print(f"[yellow]Could not start registration:[/yellow] {status.get('error')}")
            return

        console.print(f"[green]Registration started[/green]")
        console.print(f"Status: {status['samples_collected']}/{status['samples_required']} samples\n")

        console.print("[dim]Note: In production, this would open a camera preview[/dim]")
        console.print("[dim]and guide the teacher to position their face.[/dim]")
        console.print("[dim]For testing, use: teacher add-sample [id] --test-image [path][/dim]")

    asyncio.run(_register())


@teacher_group.command("add-sample")
@click.argument("teacher_id", type=int)
@click.option("--test-image", type=click.Path(exists=True), help="Use test image file")
def add_facial_sample(teacher_id: int, test_image: str) -> None:
    """Add a face sample for teacher registration."""
    async def _add():
        service = get_teacher_service()

        if test_image:
            image_data = open(test_image, "rb").read()
        else:
            console.print("[yellow]Camera capture not implemented yet[/yellow]")
            console.print("[dim]Use --test-image option for testing[/dim]")
            return

        result = await service.add_facial_sample(teacher_id, image_data)

        if result["added"]:
            console.print(f"[green]Sample added[/green]")
            console.print(f"  Samples: {result['samples_collected']}/{result['samples_required']}")
            if result.get("ready_for_finalization"):
                console.print("[green]  Ready for finalization![/green]")
                console.print(f"  Run: teacher finalize {teacher_id}")
        else:
            console.print(f"[red]Failed:[/red] {result.get('error')}")

    asyncio.run(_add())


@teacher_group.command("finalize")
@click.argument("teacher_id", type=int)
def finalize_facial(teacher_id: int) -> None:
    """Finalize facial registration for a teacher."""
    async def _finalize():
        service = get_teacher_service()
        result = await service.finalize_facial_registration(teacher_id)

        if result["success"]:
            console.print(f"[green]Facial registration finalized for teacher {teacher_id}[/green]")
            console.print(f"  Samples: {result['samples']}")
        else:
            console.print(f"[red]Failed:[/red] {result.get('error')}")

    asyncio.run(_finalize())


@teacher_group.command("identify")
@click.option("--test-image", type=click.Path(exists=True), required=True, help="Test face image")
def identify_teacher(test_image: str) -> None:
    """Identify teacher from face image."""
    async def _identify():
        image_data = open(test_image, "rb").read()
        service = get_teacher_service()

        result = await service.identify_teacher(image_data)

        if result.recognized:
            teacher = await service.get_teacher(result.teacher_id)
            console.print(f"[green]Recognized:[/green] {teacher.nombre if teacher else result.teacher_id}")
            console.print(f"  Confidence: {result.confidence:.2%}")
            console.print(f"  Method: {result.method}")
        else:
            console.print("[yellow]Teacher not recognized[/yellow]")
            console.print(f"  Method: {result.method}")

    asyncio.run(_identify())


@teacher_group.command("status")
def teacher_status() -> None:
    """Show teacher service status."""
    service = get_teacher_service()
    facial = get_facial_recognition_service()

    table = Table(title="Teacher Service Status")
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="green")

    table.add_row("Facial Recognition", "[green]Available[/green]" if facial.is_available() else "[yellow]Unavailable[/yellow]")
    table.add_row("Manual Fallback", "[green]Available[/green]")

    console.print(table)
