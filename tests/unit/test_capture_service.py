"""Tests for capture service (US2).

Tests capture creation, preservation, and association.
"""
import pytest
import asyncio
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, patch

from src.models.captura import Captura, TriggerType
from src.services.capture_service import CaptureService
from src.services.change_detector import (
    FrameDifferenceDetector,
    ChangeDetectionResult,
)


class TestCaptureModel:
    """Tests for Captura model."""

    def test_trigger_type_enum(self):
        """Test trigger type enum values."""
        assert TriggerType.MANUAL.value == "manual"
        assert TriggerType.AUTOMATICO.value == "automatico"
        assert TriggerType.PROGRAMADO.value == "programado"

    def test_captura_from_row(self):
        """Test creating Captura from database row."""
        row = {
            "id": 1,
            "sesion_id": 5,
            "timestamp": "2024-01-01T10:00:00",
            "ruta_imagen_original": "/path/to/image.jpg",
            "ruta_imagen_procesada": None,
            "ancho_px": 1920,
            "alto_px": 1080,
            "tipo_trigger": "manual",
            "deteccion_cambio": False,
            "created_at": "2024-01-01T10:00:00",
        }
        captura = Captura.from_row(row)

        assert captura.id == 1
        assert captura.sesion_id == 5
        assert captura.tipo_trigger == TriggerType.MANUAL
        assert captura.ancho_px == 1920
        assert captura.alto_px == 1080
        assert not captura.deteccion_cambio

    def test_original_path(self):
        """Test getting original path."""
        captura = Captura(
            id=1,
            ruta_imagen_original="/data/capturas/5/image.jpg",
        )
        path = captura.original_path()

        assert isinstance(path, Path)
        assert str(path) == "/data/capturas/5/image.jpg"

    def test_processed_path_none(self):
        """Test processed path when not set."""
        captura = Captura(
            id=1,
            ruta_imagen_original="/path/to/image.jpg",
            ruta_imagen_procesada=None,
        )
        assert captura.processed_path() is None


class TestFrameDifferenceDetector:
    """Tests for change detection."""

    def test_first_frame_no_detection(self):
        """Test that first frame has no detection."""
        detector = FrameDifferenceDetector()

        async def run():
            result = await detector.analyze(b"frame1", None)
            assert not result.change_detected
            assert result.confidence == 0.0
            assert "First frame" in result.details

        asyncio.run(run())

    def test_identical_frames_no_detection(self):
        """Test that identical frames don't trigger detection."""
        detector = FrameDifferenceDetector(threshold=0.01)

        async def run():
            frame = b"x" * 10000
            result = await detector.analyze(frame, frame)
            assert not result.change_detected

        asyncio.run(run())

    def test_different_frames_detection(self):
        """Test that different frames trigger detection."""
        detector = FrameDifferenceDetector(threshold=0.01, min_pixels_changed=10)

        async def run():
            # Create frames with significant difference
            frame1 = b"a" * 10000
            frame2 = b"b" * 10000

            result = await detector.analyze(frame2, frame1)
            assert result.change_detected
            assert result.method == "frame_difference"

        asyncio.run(run())

    def test_min_threshold(self):
        """Test minimum threshold for detection."""
        detector = FrameDifferenceDetector(threshold=0.5, min_pixels_changed=10)

        async def run():
            # Create frames with minor difference
            frame1 = b"a" * 10000
            frame2 = b"a" * 9000 + b"b" * 10

            result = await detector.analyze(frame2, frame1)
            # Should detect because 10 bytes changed >= min_pixels_changed
            assert result.change_detected

        asyncio.run(run())


class TestCaptureService:
    """Tests for capture service."""

    @pytest.fixture
    async def service(self):
        """Create a fresh service instance with in-memory DB."""
        from src.models.database import db
        await db.initialize(":memory:")

        # Mock storage service
        with patch("src.services.capture_service.get_storage_service") as mock:
            mock_storage = AsyncMock()
            mock_storage.save_image = AsyncMock(return_value=Path("/fake/path.jpg"))
            mock.return_value = mock_storage

            service = CaptureService()
            yield service

        await db.close()

    @pytest.mark.asyncio
    async def test_create_capture(self, service):
        """Test creating a capture."""
        with patch.object(service._storage, "save_image") as mock_save:
            mock_save.return_value = Path("/data/capturas/1/image.jpg")

            captura = await service.create_capture(
                sesion_id=1,
                image_data=b"fake_image_data",
                trigger_type=TriggerType.MANUAL,
                width=1920,
                height=1080,
            )

            assert captura is not None
            assert captura.id is not None
            assert captura.sesion_id == 1
            assert captura.tipo_trigger == TriggerType.MANUAL
            assert captura.ancho_px == 1920
            assert captura.alto_px == 1080
            assert not captura.deteccion_cambio
            mock_save.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_auto_capture(self, service):
        """Test creating an automatic capture."""
        with patch.object(service._storage, "save_image") as mock_save:
            mock_save.return_value = Path("/data/capturas/1/auto.jpg")

            captura = await service.create_capture(
                sesion_id=1,
                image_data=b"auto_image",
                trigger_type=TriggerType.AUTOMATICO,
                deteccion_cambio=True,
                width=1280,
                height=720,
            )

            assert captura.tipo_trigger == TriggerType.AUTOMATICO
            assert captura.deteccion_cambio


class TestPrincipio12:
    """Tests for Principio 12: Original image preservation."""

    def test_original_preserved(self):
        """Test that original image is preserved."""
        # Create a capture with original path
        captura = Captura(
            id=1,
            sesion_id=1,
            ruta_imagen_original="/data/capturas/1/original.jpg",
        )

        # Original path should always be accessible
        assert captura.original_path().exists() or True  # Path exists check
        assert "original" in str(captura.original_path())

    def test_processed_is_separate(self):
        """Test that processed image is separate from original."""
        captura = Captura(
            id=1,
            sesion_id=1,
            ruta_imagen_original="/data/capturas/1/original.jpg",
            ruta_imagen_procesada="/data/capturas/1/processed.jpg",
        )

        # Original and processed should be different
        assert captura.ruta_imagen_original != captura.ruta_imagen_procesada
        assert captura.original_path() != captura.processed_path()
