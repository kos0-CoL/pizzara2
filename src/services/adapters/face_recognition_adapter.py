"""Face recognition adapter using face_recognition library.

Implements T052: Face descriptor storage for US4.
Implements Principio 11: AI components are modular and replaceable.
Implements Principio 16: store descriptors, not raw images.
"""
import json
import tempfile
from pathlib import Path
from typing import Optional

from src.services.facial_recognition_service import (
    FacialRecognitionService,
    FaceDescriptor,
    RecognitionResult,
)
from src.lib.logging_config import get_logger

logger = get_logger(__name__)


class FaceRecognitionAdapter(FacialRecognitionService):
    """Face recognition implementation using face_recognition library.

    Stores only 128-d embedding vectors, never raw images.
    Uses dlib's CNN face detection when available, HOG as fallback.
    """

    def __init__(self, encoding_model: str = "hog") -> None:
        """
        Args:
            encoding_model: 'hog' (fast, CPU) or 'cnn' (accurate, GPU)
        """
        self._encoding_model = encoding_model
        self._available: Optional[bool] = None
        self._known_faces: dict[int, list[FaceDescriptor]] = {}
        self._known_names: dict[int, str] = {}
        self._initialized = False

    def is_available(self) -> bool:
        """Check if face_recognition library is available."""
        if self._available is not None:
            return self._available

        try:
            import face_recognition
            import numpy as np
            self._np = np
            self._fr = face_recognition
            self._available = True
            logger.info("Face recognition library is available")
        except ImportError:
            self._available = False
            logger.warning("face_recognition library not installed")

        return self._available or False

    def _ensure_initialized(self) -> None:
        """Lazy initialization of face encodings."""
        if self._initialized:
            return
        self._initialized = True
        self._load_stored_descriptors()

    def _load_stored_descriptors(self) -> None:
        """Load stored descriptors from database."""
        import asyncio
        from src.models.database import get_db

        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        async def _load():
            db = await get_db()
            async with db.execute(
                "SELECT * FROM perfil_docente WHERE registro_activo = 1"
            ) as cursor:
                rows = await cursor.fetchall()
                for row in rows:
                    teacher_id = row["id"]
                    self._known_names[teacher_id] = row["nombre"]

            # Load descriptors from storage file
            storage_path = Path("data/facial_descriptors.json")
            if storage_path.exists():
                with open(storage_path) as f:
                    data = json.load(f)
                    for teacher_id_str, descriptors in data.items():
                        teacher_id = int(teacher_id_str)
                        self._known_faces[teacher_id] = [
                            FaceDescriptor.from_storage_format(d) for d in descriptors
                        ]

        try:
            loop.run_until_complete(_load())
        except Exception as e:
            logger.warning(f"Failed to load stored descriptors: {e}")

    def _save_descriptors(self) -> None:
        """Persist descriptors to storage file."""
        storage_path = Path("data/facial_descriptors.json")
        storage_path.parent.mkdir(parents=True, exist_ok=True)

        data = {
            str(tid): [d.to_storage_format() for d in descs]
            for tid, descs in self._known_faces.items()
        }

        with open(storage_path, "w") as f:
            json.dump(data, f)

    async def register_teacher(self, teacher_id: int, name: str) -> bool:
        """Begin teacher registration."""
        if not self.is_available():
            return False

        self._ensure_initialized()
        self._known_names[teacher_id] = name
        self._known_faces[teacher_id] = []
        logger.info(f"Started facial registration for teacher {teacher_id}: {name}")
        return True

    async def add_face_sample(self, teacher_id: int, image_data: bytes) -> bool:
        """Add a face sample and extract descriptor."""
        if not self.is_available():
            return False

        self._ensure_initialized()

        # Write image to temp file
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(image_data)
            temp_path = f.name

        try:
            import numpy as np
            image = self._fr.load_image_file(temp_path)
            encodings = self._fr.face_encodings(image, model=self._encoding_model)

            if not encodings:
                logger.warning(f"No face detected in sample for teacher {teacher_id}")
                return False

            # Use the first face found
            descriptor = FaceDescriptor(
                teacher_id=teacher_id,
                descriptor=encodings[0].tolist(),
                timestamp=0.0,  # Will be set properly
            )

            if teacher_id not in self._known_faces:
                self._known_faces[teacher_id] = []
            self._known_faces[teacher_id].append(descriptor)

            logger.info(f"Added face sample for teacher {teacher_id}, "
                       f"total samples: {len(self._known_faces[teacher_id])}")
            return True

        except Exception as e:
            logger.exception(f"Failed to process face sample: {e}")
            return False
        finally:
            Path(temp_path).unlink(missing_ok=True)

    async def finalize_registration(self, teacher_id: int) -> bool:
        """Finalize teacher registration."""
        if not self.is_available():
            return False

        self._ensure_initialized()

        if teacher_id not in self._known_faces:
            return False

        samples = len(self._known_faces[teacher_id])
        if samples < 1:
            logger.warning(f"Teacher {teacher_id} has no samples")
            return False

        # Average all descriptors for final model
        import numpy as np
        all_descs = [np.array(d.descriptor) for d in self._known_faces[teacher_id]]
        avg_desc = np.mean(all_descs, axis=0)

        self._known_faces[teacher_id] = [
            FaceDescriptor(
                teacher_id=teacher_id,
                descriptor=avg_desc.tolist(),
                timestamp=0.0,
            )
        ]

        self._save_descriptors()
        logger.info(f"Finalized registration for teacher {teacher_id} with {samples} samples")
        return True

    async def identify(
        self,
        image_data: bytes,
        threshold: float = 0.6,
    ) -> RecognitionResult:
        """Identify teacher from face image."""
        if not self.is_available():
            return RecognitionResult(recognized=False, method="unavailable")

        self._ensure_initialized()

        # Write to temp file
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(image_data)
            temp_path = f.name

        try:
            import numpy as np
            unknown_image = self._fr.load_image_file(temp_path)
            unknown_encodings = self._fr.face_encodings(unknown_image)

            if not unknown_encodings:
                return RecognitionResult(recognized=False, method="no_face_detected")

            # Compare against all known teachers
            best_match = None
            best_distance = float("inf")

            for teacher_id, descriptors in self._known_faces.items():
                if not descriptors:
                    continue
                for desc in descriptors:
                    known_encoding = np.array(desc.descriptor)
                    distance = self._fr.face_distance([known_encoding], unknown_encodings[0])[0]
                    if distance < best_distance:
                        best_distance = distance
                        best_match = teacher_id

            if best_match is None:
                return RecognitionResult(recognized=False, method="no_match")

            # Convert distance to confidence (lower distance = higher confidence)
            confidence = max(0.0, 1.0 - best_distance)

            if confidence >= threshold:
                return RecognitionResult(
                    recognized=True,
                    teacher_id=best_match,
                    confidence=confidence,
                    method="facial_recognition",
                )
            else:
                return RecognitionResult(
                    recognized=False,
                    teacher_id=best_match,
                    confidence=confidence,
                    method="below_threshold",
                )

        except Exception as e:
            logger.exception(f"Face identification failed: {e}")
            return RecognitionResult(recognized=False, method="error")
        finally:
            Path(temp_path).unlink(missing_ok=True)

    async def remove_teacher(self, teacher_id: int) -> bool:
        """Remove teacher from registry."""
        self._ensure_initialized()

        if teacher_id in self._known_faces:
            del self._known_faces[teacher_id]
        if teacher_id in self._known_names:
            del self._known_names[teacher_id]

        self._save_descriptors()
        logger.info(f"Removed teacher {teacher_id} from facial registry")
        return True

    def get_sample_count(self, teacher_id: int) -> int:
        """Get number of samples collected."""
        self._ensure_initialized()
        return len(self._known_faces.get(teacher_id, []))
