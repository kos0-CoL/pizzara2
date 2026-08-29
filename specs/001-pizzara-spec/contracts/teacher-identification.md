# Contract: Teacher Identification Service

## Overview

This contract defines the interface for teacher identification and tracking during class sessions.

## Service Interface

### TeacherIdentificationService

```python
class TeacherIdentificationService(ABC):
    """Abstract service for teacher identification."""

    @abstractmethod
    async def register_teacher(
        self,
        nombre: str,
        imagenes_ejemplo: list[bytes],
    ) -> TeacherRegistrationResult:
        """Register a new teacher with facial samples.

        Args:
            nombre: Teacher's display name
            imagenes_ejemplo: List of facial sample images

        Returns:
            TeacherRegistrationResult with status and created profile
        """
        pass

    @abstractmethod
    async def identify_teacher(
        self,
        frame: CameraFrame,
    ) -> Optional[TeacherIdentity]:
        """Attempt to identify a teacher from a camera frame.

        Args:
            frame: Camera frame to analyze

        Returns:
            TeacherIdentity if recognized, None otherwise
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if facial recognition is available."""
        pass
```

### TeacherTrackingService

```python
class TeacherTrackingService(ABC):
    """Abstract service for teacher position tracking."""

    @abstractmethod
    async def start_tracking(
        self,
        session_id: int,
        initial_frame: CameraFrame,
    ) -> TrackingState:
        """Start tracking a teacher in a session.

        Args:
            session_id: Session to track within
            initial_frame: First frame to analyze

        Returns:
            Initial tracking state
        """
        pass

    @abstractmethod
    async def update_tracking(
        self,
        frame: CameraFrame,
    ) -> TrackingUpdate:
        """Update tracking with new frame.

        Args:
            frame: New camera frame

        Returns:
            TrackingUpdate with position and confidence
        """
        pass

    @abstractmethod
    async def stop_tracking(self) -> None:
        """Stop tracking and release resources."""
        pass

    @abstractmethod
    async def recover_tracking(
        self,
        frame: CameraFrame,
    ) -> TrackingState:
        """Recover tracking after temporary loss.

        Args:
            frame: Frame to re-acquire tracking

        Returns:
            Recovered tracking state
        """
        pass
```

## Data Types

### TeacherRegistrationResult

| Field | Type | Description |
|-------|------|-------------|
| success | boolean | Whether registration succeeded |
| docente_id | int | Created teacher ID (if success) |
| error | string | Error message (if failed) |
| muestras_utilizadas | int | Number of valid samples used |

### TeacherIdentity

| Field | Type | Description |
|-------|------|-------------|
| docente_id | int | Recognized teacher ID |
| nombre | string | Teacher's display name |
| confianza | float | Recognition confidence (0.0-1.0) |
| metodo | string | 'facial' or 'manual' |

### TrackingState

| Field | Type | Description |
|-------|------|-------------|
| activo | boolean | Whether tracking is active |
| posicion | BoundingBox | Teacher's current position |
| confianza | float | Tracking confidence (0.0-1.0) |
| es_docente | boolean | True if tracked person is teacher |

### TrackingUpdate

| Field | Type | Description |
|-------|------|-------------|
| posicion | BoundingBox | Updated position |
| confianza | float | Updated confidence |
| perdido | boolean | Whether tracking was lost |
| recuperado | boolean | Whether tracking was recovered |

## Error Handling

| Error Code | Description | Fallback Behavior |
|------------|-------------|-------------------|
| E_RECON_FALLIDO | Facial recognition failed | Prompt manual identification |
| E_NO_REGISTRADO | Teacher not in database | Allow anonymous session |
| E_TRACKING_PERDIDO | Tracking lost | Attempt auto-recovery |
| E_TRACKING_IRRECUPERABLE | Tracking cannot be recovered | Log event, continue session |

## Implementation Notes

1. Facial recognition runs on-demand, not continuously
2. Tracking may use different technology than recognition
3. All operations degrade gracefully if AI components unavailable
4. Manual identification always available as fallback
