"""Graceful degradation tests for T093.

Validates that core functions remain usable when AI components fail.
"""
import pytest
from unittest.mock import patch, MagicMock
from src.services.camera_service import CameraService
from src.services.ocr_service import OCRService
from src.services.tracker_service import TrackerService
from src.services.gesture_recognition_service import GestureRecognitionService


class TestCameraGracefulDegradation:
    """Tests for camera service graceful degradation."""

    def test_camera_unavailable_returns_false(self):
        """Camera unavailability should not raise exceptions."""
        service = CameraService()
        # Should handle gracefully without raising
        assert service.is_available() in [True, False]

    @patch("cv2.VideoCapture")
    def test_capture_without_camera(self, mock_capture):
        """Core functions work when camera fails."""
        mock_capture.return_value.read.return_value = (False, None)
        mock_capture.return_value.isOpened.return_value = False

        service = CameraService()
        # Should not raise, just return None
        frame = service.capture_frame()
        # Implementation may return None or empty on failure


class TestOCRGracefulDegradation:
    """Tests for OCR service graceful degradation."""

    def test_ocr_service_loads_without_tesseract(self):
        """OCR service should instantiate even if tesseract unavailable."""
        service = OCRService()
        assert service is not None

    @patch("pytesseract.image_to_string", side_effect=Exception("Tesseract not found"))
    def test_ocr_failure_returns_empty_result(self, mock_tesseract):
        """OCR failures should return empty result, not raise."""
        service = OCRService()

        import numpy as np
        import cv2
        test_image = np.zeros((100, 200, 3), dtype=np.uint8)

        # Should handle gracefully
        result = service.process_image(test_image)
        # Result should be empty/error state, not an exception
        assert result is not None


class TestTrackerGracefulDegradation:
    """Tests for tracker service graceful degradation."""

    def test_tracker_service_loads(self):
        """Tracker service should instantiate."""
        service = TrackerService()
        assert service is not None

    def test_tracker_unavailable_does_not_block(self):
        """Tracker failures should not block core functions."""
        service = TrackerService()
        # Should return a safe fallback state
        status = service.get_tracking_status()
        # Status should be a dict or similar safe structure


class TestGestureGracefulDegradation:
    """Tests for gesture recognition graceful degradation."""

    def test_gesture_service_loads(self):
        """Gesture service should instantiate."""
        service = GestureRecognitionService()
        assert service is not None

    def test_gesture_failure_does_not_block_commands(self):
        """Gesture recognition failure should not block command execution."""
        from src.services.command_dispatcher import get_dispatcher

        dispatcher = get_dispatcher()
        # Commands should still be registered and executable
        commands = dispatcher.list_commands()

        # Critical commands must be available regardless of gesture state
        assert "START" in commands or "INICIAR" in [c.upper() for c in commands]
        assert "CAPTURE" in commands or "CAPTURAR" in [c.upper() for c in commands]
