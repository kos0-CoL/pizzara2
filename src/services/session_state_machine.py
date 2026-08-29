"""Session state machine validation.

Implements T025: Create session state machine validation.
Validates state transitions per data model specification.
"""
from typing import Optional

from src.models.sesion_clase import SessionState


class SessionStateMachine:
    """State machine for session lifecycle.

    Implements valid state transitions per data model:
    - inactiva → activa
    - activa → pausada
    - activa → finalizada
    - pausada → activa
    - pausada → finalizada
    """

    # Valid transitions per state
    VALID_TRANSITIONS: dict[SessionState, set[SessionState]] = {
        SessionState.INACTIVA: {SessionState.ACTIVA},
        SessionState.ACTIVA: {SessionState.PAUSADA, SessionState.FINALIZADA},
        SessionState.PAUSADA: {SessionState.ACTIVA, SessionState.FINALIZADA},
        SessionState.FINALIZADA: set(),  # Terminal state
    }

    # Terminal states
    TERMINAL_STATES: set[SessionState] = {SessionState.FINALIZADA}

    @classmethod
    def can_transition(cls, from_state: SessionState, to_state: SessionState) -> bool:
        """Check if transition is valid.

        Args:
            from_state: Current state
            to_state: Target state

        Returns:
            True if transition is allowed
        """
        valid_targets = cls.VALID_TRANSITIONS.get(from_state, set())
        return to_state in valid_targets

    @classmethod
    def get_valid_transitions(cls, from_state: SessionState) -> list[SessionState]:
        """Get list of valid transitions from a state.

        Args:
            from_state: Current state

        Returns:
            List of valid target states
        """
        return list(cls.VALID_TRANSITIONS.get(from_state, set()))

    @classmethod
    def is_terminal(cls, state: SessionState) -> bool:
        """Check if state is terminal (no further transitions).

        Args:
            state: State to check

        Returns:
            True if state is terminal
        """
        return state in cls.TERMINAL_STATES

    @classmethod
    def validate_transition(
        cls,
        from_state: SessionState,
        to_state: SessionState,
    ) -> tuple[bool, Optional[str]]:
        """Validate a state transition with detailed error message.

        Args:
            from_state: Current state
            to_state: Target state

        Returns:
            Tuple of (is_valid, error_message)
        """
        if cls.can_transition(from_state, to_state):
            return True, None

        valid = cls.get_valid_transitions(from_state)
        valid_str = ", ".join([s.value for s in valid]) if valid else "none"

        error = (
            f"Invalid transition: {from_state.value} → {to_state.value}. "
            f"Valid transitions from {from_state.value}: {valid_str}"
        )
        return False, error


# Convenience functions
def validate_session_state_change(
    current: SessionState,
    new: SessionState,
) -> bool:
    """Validate a session state change.

    Args:
        current: Current session state
        new: New session state

    Returns:
        True if transition is valid
    """
    return SessionStateMachine.can_transition(current, new)


def get_session_commands(state: SessionState) -> list[str]:
    """Get available commands for a session state.

    Args:
        state: Current session state

    Returns:
        List of available command names
    """
    commands: dict[SessionState, list[str]] = {
        SessionState.INACTIVA: ["iniciar"],
        SessionState.ACTIVA: ["pausar", "capturar", "finalizar"],
        SessionState.PAUSADA: ["reanudar", "finalizar"],
        SessionState.FINALIZADA: [],
    }
    return commands.get(state, [])
