"""Tests for session service (US1).

Tests session lifecycle: create, start, pause, resume, end.
"""
import pytest
import asyncio
from datetime import datetime, timedelta

from src.models.sesion_clase import SesionClase, SessionState
from src.services.sesion_service import SesionService
from src.services.session_state_machine import SessionStateMachine


@pytest.fixture
async def service():
    """Create a fresh service instance."""
    # Use in-memory database for tests
    from src.models.database import Database, db
    await db.initialize(":memory:")
    yield SesionService()
    await db.close()


@pytest.fixture
def state_machine():
    """Get state machine for validation tests."""
    return SessionStateMachine


class TestSessionStateMachine:
    """Tests for session state machine."""

    def test_valid_transition_inactiva_to_activa(self, state_machine):
        """Test valid transition from inactiva to activa."""
        assert state_machine.can_transition(
            SessionState.INACTIVA, SessionState.ACTIVA
        )

    def test_valid_transition_activa_to_pausada(self, state_machine):
        """Test valid transition from activa to pausada."""
        assert state_machine.can_transition(
            SessionState.ACTIVA, SessionState.PAUSADA
        )

    def test_valid_transition_activa_to_finalizada(self, state_machine):
        """Test valid transition from activa to finalizada."""
        assert state_machine.can_transition(
            SessionState.ACTIVA, SessionState.FINALIZADA
        )

    def test_valid_transition_pausada_to_activa(self, state_machine):
        """Test valid transition from pausada to activa."""
        assert state_machine.can_transition(
            SessionState.PAUSADA, SessionState.ACTIVA
        )

    def test_valid_transition_pausada_to_finalizada(self, state_machine):
        """Test valid transition from pausada to finalizada."""
        assert state_machine.can_transition(
            SessionState.PAUSADA, SessionState.FINALIZADA
        )

    def test_invalid_transition_finalizada_to_any(self, state_machine):
        """Test that finalizada is a terminal state."""
        for target in SessionState:
            assert not state_machine.can_transition(
                SessionState.FINALIZADA, target
            )

    def test_invalid_transition_inactiva_to_pausada(self, state_machine):
        """Test invalid transition from inactiva to pausada."""
        assert not state_machine.can_transition(
            SessionState.INACTIVA, SessionState.PAUSADA
        )

    def test_is_terminal(self, state_machine):
        """Test terminal state detection."""
        assert state_machine.is_terminal(SessionState.FINALIZADA)
        assert not state_machine.is_terminal(SessionState.ACTIVA)
        assert not state_machine.is_terminal(SessionState.PAUSADA)

    def test_get_valid_transitions(self, state_machine):
        """Test getting valid transitions."""
        transitions = state_machine.get_valid_transitions(SessionState.ACTIVA)
        assert SessionState.PAUSADA in transitions
        assert SessionState.FINALIZADA in transitions
        assert len(transitions) == 2


class TestSesionService:
    """Tests for session service."""

    @pytest.mark.asyncio
    async def test_create_session(self, service):
        """Test creating a new session."""
        session = await service.create_session(
            docente_id=1,
            nombre_docente="Test Teacher",
        )

        assert session is not None
        assert session.id is not None
        assert session.estado == SessionState.INACTIVA
        assert session.docente_id == 1
        assert session.fecha_inicio is not None

    @pytest.mark.asyncio
    async def test_start_session(self, service):
        """Test starting an inactive session."""
        session = await service.create_session()
        session_id = session.id

        started = await service.start_session(session_id)

        assert started.estado == SessionState.ACTIVA
        assert started.fecha_inicio is not None

    @pytest.mark.asyncio
    async def test_start_already_active_fails(self, service):
        """Test that starting an already active session fails."""
        session = await service.create_session()
        await service.start_session(session.id)

        with pytest.raises(ValueError, match="Cannot start session"):
            await service.start_session(session.id)

    @pytest.mark.asyncio
    async def test_pause_session(self, service):
        """Test pausing an active session."""
        session = await service.create_session()
        await service.start_session(session.id)

        paused = await service.pause_session(session.id)

        assert paused.estado == SessionState.PAUSADA

    @pytest.mark.asyncio
    async def test_resume_session(self, service):
        """Test resuming a paused session."""
        session = await service.create_session()
        await service.start_session(session.id)
        await service.pause_session(session.id)

        resumed = await service.resume_session(session.id)

        assert resumed.estado == SessionState.ACTIVA

    @pytest.mark.asyncio
    async def test_end_session(self, service):
        """Test ending a session."""
        session = await service.create_session()
        await service.start_session(session.id)

        ended = await service.end_session(session.id)

        assert ended.estado == SessionState.FINALIZADA
        assert ended.fecha_fin is not None
        assert ended.duracion_segundos is not None
        assert ended.duracion_segundos >= 0

    @pytest.mark.asyncio
    async def test_full_lifecycle(self, service):
        """Test complete session lifecycle: create → start → pause → resume → end."""
        # Create
        session = await service.create_session()
        assert session.estado == SessionState.INACTIVA

        # Start
        session = await service.start_session(session.id)
        assert session.estado == SessionState.ACTIVA

        # Pause
        session = await service.pause_session(session.id)
        assert session.estado == SessionState.PAUSADA

        # Resume
        session = await service.resume_session(session.id)
        assert session.estado == SessionState.ACTIVA

        # End
        session = await service.end_session(session.id)
        assert session.estado == SessionState.FINALIZADA
        assert session.duracion_segundos is not None

    @pytest.mark.asyncio
    async def test_end_from_paused(self, service):
        """Test ending a session from paused state."""
        session = await service.create_session()
        await service.start_session(session.id)
        await service.pause_session(session.id)

        ended = await service.end_session(session.id)
        assert ended.estado == SessionState.FINALIZADA

    @pytest.mark.asyncio
    async def test_get_session(self, service):
        """Test getting session by ID."""
        created = await service.create_session()
        retrieved = await service.get_session(created.id)

        assert retrieved is not None
        assert retrieved.id == created.id

    @pytest.mark.asyncio
    async def test_get_active_session(self, service):
        """Test getting active session."""
        # No active session initially
        active = await service.get_active_session()
        assert active is None

        # Create and start session
        session = await service.create_session()
        await service.start_session(session.id)

        active = await service.get_active_session()
        assert active is not None
        assert active.id == session.id

    @pytest.mark.asyncio
    async def test_session_timeline(self, service):
        """Test getting session event timeline."""
        session = await service.create_session()
        await service.start_session(session.id)
        await service.pause_session(session.id)
        await service.resume_session(session.id)
        await service.end_session(session.id)

        timeline = await service.get_session_timeline(session.id)

        assert len(timeline) == 5  # created, started, paused, resumed, ended
        assert timeline[0]["tipo"] == "creada"
        assert timeline[1]["tipo"] == "iniciada"
        assert timeline[2]["tipo"] == "pausada"
        assert timeline[3]["tipo"] == "reanudada"
        assert timeline[4]["tipo"] == "finalizada"


class TestSesionClaseModel:
    """Tests for SesionClase model."""

    def test_session_state_enum(self):
        """Test session state enum values."""
        assert SessionState.INACTIVA.value == "inactiva"
        assert SessionState.ACTIVA.value == "activa"
        assert SessionState.PAUSADA.value == "pausada"
        assert SessionState.FINALIZADA.value == "finalizada"

    def test_calculate_duration(self):
        """Test duration calculation."""
        session = SesionClase(
            fecha_inicio=datetime(2024, 1, 1, 10, 0, 0),
            fecha_fin=datetime(2024, 1, 1, 11, 30, 0),
        )
        session.calculate_duration()

        assert session.duracion_segundos == 5400  # 1.5 hours

    def test_transition_to_valid(self):
        """Test valid state transition."""
        session = SesionClase(estado=SessionState.INACTIVA)
        assert session.transition_to(SessionState.ACTIVA)
        assert session.estado == SessionState.ACTIVA

    def test_transition_to_invalid(self):
        """Test invalid state transition."""
        session = SesionClase(estado=SessionState.INACTIVA)
        assert not session.transition_to(SessionState.FINALIZADA)
        assert session.estado == SessionState.INACTIVA
