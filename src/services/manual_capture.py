"""Manual capture trigger.

Implements T033: Manual capture trigger for US2.
"""
from typing import Optional

from src.models.captura import TriggerType
from src.services.capture_service import get_capture_service
from src.services.camera_service import get_camera_service
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class ManualCapture:
    """Handles manual capture trigger.

    Captures current frame from camera and saves to storage.
    """

    def __init__(self) -> None:
        self._capture_service = get_capture_service()
        self._camera = get_camera_service()

    async def trigger(
        self,
        sesion_id: int,
    ) -> Optional[dict]:
        """Trigger a manual capture.

        Args:
            sesion_id: Session ID to associate with capture

        Returns:
            Capture info dict with id, path, timestamp, or None if failed
        """
        from src.services.camera_service import CameraNotAvailableError

        try:
            # Capture frame from camera
            camera = self._camera
            frame = await camera.capture_frame()

            if frame is None:
                logger.warning("Manual capture: camera unavailable")
                return None

            # Create capture record
            captura = await self._capture_service.create_capture(
                sesion_id=sesion_id,
                image_data=frame.data,
                trigger_type=TriggerType.MANUAL,
                deteccion_cambio=False,
                width=frame.width,
                height=frame.height,
            )

            logger.info(f"Manual capture triggered: {captura.id}")

            return {
                "id": captura.id,
                "path": captura.ruta_imagen_original,
                "timestamp": captura.timestamp.isoformat(),
                "width": captura.ancho_px,
                "height": captura.alto_px,
            }

        except CameraNotAvailableError:
            logger.error("Manual capture failed: camera not available")
            return None

        except Exception as e:
            logger.exception(f"Manual capture failed: {e}")
            return None

    async def trigger_from_data(
        self,
        sesion_id: int,
        image_data: bytes,
        width: int,
        height: int,
    ) -> Optional[dict]:
        """Trigger capture with provided image data.

        Useful for testing or when camera is managed externally.

        Args:
            sesion_id: Session ID
            image_data: Image bytes
            width: Image width
            height: Image height

        Returns:
            Capture info dict
        """
        captura = await self._capture_service.create_capture(
            sesion_id=sesion_id,
            image_data=image_data,
            trigger_type=TriggerType.MANUAL,
            deteccion_cambio=False,
            width=width,
            height=height,
        )

        return {
            "id": captura.id,
            "path": captura.ruta_imagen_original,
            "timestamp": captura.timestamp.isoformat(),
            "width": captura.ancho_px,
            "height": captura.alto_px,
        }


# Global instance
_manual_capture: Optional[ManualCapture] = None


def get_manual_capture() -> ManualCapture:
    """Get the manual capture handler."""
    global _manual_capture
    if _manual_capture is None:
        _manual_capture = ManualCapture()
    return _manual_capture
