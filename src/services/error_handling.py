"""Error handling and observability infrastructure.

Implements T023: Add error handling and observability infrastructure.
Implements Principio 15: errors must be easy to diagnose.
"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional
import traceback

from src.lib.logging_config import get_logger, DIAGNOSTIC_CATEGORIES

logger = get_logger(__name__)


class ErrorCategory(Enum):
    """Categories for error classification."""
    CAMERA = "camera"
    STORAGE = "storage"
    OCR = "ocr"
    RECOGNITION = "recognition"
    SESSION = "session"
    INTERFACE = "interface"
    CONFIG = "config"
    UNKNOWN = "unknown"


class ErrorSeverity(Enum):
    """Error severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class ApplicationError:
    """Structured application error."""
    category: ErrorCategory
    severity: ErrorSeverity
    message: str
    details: Optional[str] = None
    original_exception: Optional[Exception] = None
    timestamp: datetime = None
    recoverable: bool = True

    def __post_init__(self) -> None:
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()

    def to_dict(self) -> dict:
        """Convert to dictionary for logging."""
        return {
            "category": self.category.value,
            "severity": self.severity.value,
            "message": self.message,
            "details": self.details,
            "timestamp": self.timestamp.isoformat(),
            "recoverable": self.recoverable,
        }


class ErrorHandler:
    """Central error handler with diagnostic categorization."""

    def __init__(self) -> None:
        self._error_count: dict[ErrorCategory, int] = {}
        self._last_errors: list[ApplicationError] = []
        self._max_history = 100

    def handle(
        self,
        error: Exception,
        category: ErrorCategory,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        message: Optional[str] = None,
        recoverable: bool = True,
    ) -> ApplicationError:
        """Handle an error with categorization.

        Args:
            error: Original exception
            category: Error category for diagnostics
            severity: Error severity
            message: Optional custom message
            recoverable: Whether operation can be retried

        Returns:
            Structured ApplicationError
        """
        app_error = ApplicationError(
            category=category,
            severity=severity,
            message=message or str(error),
            details=traceback.format_exc(),
            original_exception=error,
            recoverable=recoverable,
        )

        # Track error counts
        self._error_count[category] = self._error_count.get(category, 0) + 1

        # Keep history
        self._last_errors.append(app_error)
        if len(self._last_errors) > self._max_history:
            self._last_errors = self._last_errors[-self._max_history :]

        # Log with category
        log_message = f"[{category.value.upper()}] {app_error.message}"
        if severity == ErrorSeverity.CRITICAL:
            logger.critical(log_message, exc_info=True)
        elif severity == ErrorSeverity.ERROR:
            logger.error(log_message, exc_info=True)
        elif severity == ErrorSeverity.WARNING:
            logger.warning(log_message)
        else:
            logger.info(log_message)

        return app_error

    def get_stats(self) -> dict:
        """Get error statistics."""
        return {
            "total_errors": sum(self._error_count.values()),
            "by_category": {k.value: v for k, v in self._error_count.items()},
            "recent_count": len(self._last_errors),
        }

    def get_recent_errors(self, limit: int = 10) -> list[ApplicationError]:
        """Get recent errors."""
        return self._last_errors[-limit:]

    def clear_history(self) -> None:
        """Clear error history."""
        self._last_errors.clear()
        self._error_count.clear()


# Global error handler
_error_handler: Optional[ErrorHandler] = None


def get_error_handler() -> ErrorHandler:
    """Get the global error handler."""
    global _error_handler
    if _error_handler is None:
        _error_handler = ErrorHandler()
    return _error_handler


def handle_error(
    error: Exception,
    category: ErrorCategory,
    **kwargs,
) -> ApplicationError:
    """Convenience function to handle an error."""
    return get_error_handler().handle(error, category, **kwargs)


# Convenience decorators
from functools import wraps
from typing import Callable, TypeVar

F = TypeVar("F", bound=Callable)


def with_error_handling(category: ErrorCategory) -> Callable[[F], F]:
    """Decorator to wrap functions with error handling."""

    def decorator(func: F) -> F:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                handle_error(e, category)
                raise

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                handle_error(e, category)
                raise

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore

    return decorator
