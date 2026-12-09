"""FaceMatcher: is a named person in a camera frame? OpenCV YuNet + SFace on the CPU."""

from pathlib import Path

import cv2
import numpy as np

DETECTOR_MODEL = 'face_detection_yunet_2023mar.onnx'
RECOGNIZER_MODEL = 'face_recognition_sface_2021dec.onnx'
PHOTO_SUFFIXES = {'.jpg', '.jpeg', '.png', '.webp'}
DETECT_SIDE = 320  # YuNet only finds faces up to about 300 px, so close-ups must be shrunk

cv2.setNumThreads(1)  # YuNet and SFace are already parallelized, so avoid oversubscription

def frame_to_bgr(msg):
    """Convert an rgb8 or bgr8 sensor_msgs/Image to a BGR array, else None."""
    if msg.encoding not in ('rgb8', 'bgr8'):
        return None
    rows = np.frombuffer(msg.data, np.uint8).reshape(msg.height, msg.step)
    image = rows[:, :msg.width * 3].reshape(msg.height, msg.width, 3)
    if msg.encoding == 'rgb8':
        image = image[:, :, ::-1]
    return image.copy()


class FaceMatcher:

    def __init__(self, people_dir: Path, models_dir: Path, log=print):
        detector = Path(models_dir) / DETECTOR_MODEL
        recognizer = Path(models_dir) / RECOGNIZER_MODEL
        for model in (detector, recognizer):
            if not model.is_file():
                raise FileNotFoundError(f'Face model missing: {model}')
        self._detector = cv2.FaceDetectorYN.create(str(detector), '', (DETECT_SIDE, DETECT_SIDE))
        self._recognizer = cv2.FaceRecognizerSF.create(str(recognizer), '')

        self._references = {}
        for folder in sorted(p for p in Path(people_dir).iterdir() if p.is_dir()):
            features = []
            for photo in sorted(folder.iterdir()):
                if photo.suffix.lower() not in PHOTO_SUFFIXES:
                    continue
                image = cv2.imread(str(photo))
                faces = [] if image is None else self._face_features(image)
                if faces:
                    features.append(faces[0])
                else:
                    log(f'No face found in reference photo {photo.name}')
            if not features:
                log(f'ERROR: No usable photo for {folder.name}')
            self._references[folder.name] = features
        self.names = list(self._references)

    def _face_features(self, image):
        """Return one feature per face in the image, largest face first."""
        scale = min(DETECT_SIDE / max(image.shape[:2]), 1.0)
        small = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        self._detector.setInputSize((small.shape[1], small.shape[0]))
        faces = self._detector.detect(small)[1]
        if faces is None:
            return []
        faces[:, :14] /= scale  # box and landmarks, so recognition uses the full resolution
        faces = sorted(faces, key=lambda face: face[2] * face[3], reverse=True)
        # feature() reuses its output buffer, so each result must be copied
        return [self._recognizer.feature(self._recognizer.alignCrop(image, face)).copy()
                for face in faces]

    def score(self, name: str, frame: np.ndarray):
        """Best cosine similarity between a face in frame and name's photos, or None."""
        references = self._references.get(name)
        if not references:
            return None
        scores = [
            self._recognizer.match(face, reference, cv2.FaceRecognizerSF_FR_COSINE)
            for face in self._face_features(frame)
            for reference in references
        ]
        return max(scores, default=None)
