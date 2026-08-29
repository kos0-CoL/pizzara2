# Contract: Tracking Contract

## Overview

Defines tracking-specific types and interfaces.

## Tracking Types

### TrackingState Enum

```
TRACKING_ESTADO:
  - BUSCANDO: Actively looking for teacher
  - SEGUINDO: Teacher found and being tracked
  - PERDIDO: Tracking lost, attempting recovery
  - RECUPERADO: Tracking recovered after loss
  - FINALIZADO: Tracking ended
```

### BoundingBox

```python
@dataclass
class BoundingBox:
    """Bounding box for tracked object."""
    x: int           # Top-left X coordinate
    y: int           # Top-left Y coordinate
    width: int       # Box width in pixels
    height: int      # Box height in pixels
    confidence: float  # Detection confidence (0.0-1.0)
```

### TrackingEvent

```python
@dataclass
class TrackingEvent:
    """Event logged during tracking."""
    tipo: str                    # 'inicio', 'perdido', 'recuperado', 'finalizado'
    timestamp: datetime
    frame_id: int
    posicion: Optional[BoundingBox]
    notas: Optional[str]
```

## Service Interface

### TrackerService

```python
class TrackerService(ABC):
    """Abstract tracking service (Principio 10 - investigate before implementing)."""

    @abstractmethod
    async def initialize(self, config: TrackerConfig) -> bool:
        """Initialize tracker with configuration."""
        pass

    @abstractmethod
    async def detect(
        self,
        frame: np.ndarray,
    ) -> list[BoundingBox]:
        """Detect all people in frame."""
        pass

    @abstractmethod
    async def track(
        self,
        frame: np.ndarray,
        detections: list[BoundingBox],
    ) -> TrackingResult:
        """Track people across frames."""
        pass

    @abstractmethod
    async def classify_teacher(
        self,
        frame: np.ndarray,
        box: BoundingBox,
    ) -> bool:
        """Classify if tracked person is the teacher."""
        pass
```

## Configuration

### TrackerConfig

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| tracker_type | string | 'investigating' | Technology to use |
| detection_interval_ms | int | 100 | Ms between detections |
| max_missing_frames | int | 30 | Frames before tracking lost |
| recovery_attempts | int | 5 | Recovery attempts before giving up |
| teacher_detection | boolean | true | Whether to classify teacher |

## Research Required (Principio 10)

This contract defers technology selection to the research phase:

- ByteTrack
- BoT-SORT
- DeepSORT
- OC-SORT
- Custom lightweight solution

Selection criteria per Principio 3:
- Simplicity
- Speed
- Accuracy
- Resource consumption
- Local execution
- Open source license
