"""Command dispatcher — Principio 6.

Separates command logic from input mechanism. All commands can be triggered
by gestures, buttons, keyboard, or future interfaces.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Awaitable, Optional
import asyncio

from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class CommandType(Enum):
    """Available system commands."""
    INICIAR_SESION = "INICIAR_SESION"
    PAUSAR_SESION = "PAUSAR_SESION"
    REANUDAR_SESION = "REANUDAR_SESION"
    CAPTURAR_MANUAL = "CAPTURAR_MANUAL"
    FINALIZAR_SESION = "FINALIZAR_SESION"
    ACTIVAR_MODO_X = "ACTIVAR_MODO_X"


@dataclass
class CommandResult:
    """Result of command execution."""
    success: bool
    message: str = ""
    data: Optional[dict] = None
    error: Optional[str] = None


CommandHandler = Callable[[], Awaitable[CommandResult]]


@dataclass
class CommandRegistration:
    """Registration info for a command handler."""
    handler: CommandHandler
    description: str
    allowed_sources: set[str] = field(default_factory=lambda: {"gesture", "button", "keyboard"})
    cooldown_seconds: float = 0.0
    last_executed: float = 0.0


class CommandDispatcher:
    """Central command dispatcher.

    Implements Principio 6: commands are independent of input mechanism.
    """

    _instance: Optional["CommandDispatcher"] = None

    def __new__(cls) -> "CommandDispatcher":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._commands: dict[CommandType, CommandRegistration] = {}
        self._lock = asyncio.Lock()
        self._initialized = True
        logger.info("CommandDispatcher initialized")

    def register(
        self,
        command: CommandType,
        handler: CommandHandler,
        description: str = "",
        allowed_sources: Optional[set[str]] = None,
        cooldown_seconds: float = 0.0,
    ) -> None:
        """Register a command handler.

        Args:
            command: Command type
            handler: Async function that returns CommandResult
            description: Human-readable description
            allowed_sources: Allowed input sources (gesture, button, keyboard)
            cooldown_seconds: Minimum time between executions
        """
        self._commands[command] = CommandRegistration(
            handler=handler,
            description=description,
            allowed_sources=allowed_sources or {"gesture", "button", "keyboard"},
            cooldown_seconds=cooldown_seconds,
        )
        logger.debug(f"Registered command: {command.value} - {description}")

    async def execute(
        self,
        command: CommandType,
        source: str = "unknown",
    ) -> CommandResult:
        """Execute a command.

        Args:
            command: Command to execute
            source: Source of the command (gesture, button, keyboard)

        Returns:
            CommandResult with success status and optional data
        """
        if command not in self._commands:
            return CommandResult(
                success=False,
                error=f"Command {command.value} not registered",
            )

        registration = self._commands[command]

        if source not in registration.allowed_sources:
            return CommandResult(
                success=False,
                error=f"Source '{source}' not allowed for {command.value}",
            )

        # Check cooldown
        import time
        now = time.time()
        if registration.cooldown_seconds > 0:
            if now - registration.last_executed < registration.cooldown_seconds:
                return CommandResult(
                    success=False,
                    message=f"Command on cooldown, try in {registration.cooldown_seconds}s",
                )

        try:
            logger.info(f"Executing command {command.value} from {source}")
            registration.last_executed = now
            result = await registration.handler()
            return result
        except Exception as e:
            logger.exception(f"Error executing command {command.value}")
            return CommandResult(
                success=False,
                error=str(e),
            )

    def is_registered(self, command: CommandType) -> bool:
        """Check if command is registered."""
        return command in self._commands

    def get_available_commands(self) -> list[dict]:
        """Get list of registered commands."""
        return [
            {
                "command": cmd.value,
                "description": reg.description,
                "allowed_sources": list(reg.allowed_sources),
            }
            for cmd, reg in self._commands.items()
        ]


# Global dispatcher instance
dispatcher = CommandDispatcher()


def get_dispatcher() -> CommandDispatcher:
    """Get the global command dispatcher."""
    return dispatcher
