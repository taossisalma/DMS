"""Extraction MediaPipe FaceLandmarker -> EAR, MAR, pose de tête."""
import numpy as np
import cv2

R_EYE = [33, 160, 158, 133, 153, 144]
L_EYE = [362, 385, 387, 263, 373, 380]
MOUTH_TOP, MOUTH_BOTTOM = [81, 13, 311], [178, 14, 402]
MOUTH_L, MOUTH_R = 78, 308
FEATURE_NAMES = ["ear", "mar", "pitch", "yaw", "roll"]


def _d(a, b):
    return float(np.linalg.norm(a - b))


def ear(pts, idx):
    p = [pts[i] for i in idx]
    return (_d(p[1], p[5]) + _d(p[2], p[4])) / (2.0 * _d(p[0], p[3]) + 1e-9)


def mar(pts):
    v = np.mean([_d(pts[t], pts[b]) for t, b in zip(MOUTH_TOP, MOUTH_BOTTOM)])
    return v / (_d(pts[MOUTH_L], pts[MOUTH_R]) + 1e-9)


def _wrap(a):
    """Ramène un angle dans [-90, 90] (évite les sauts de convention ±180)."""
    a = (a + 180) % 360 - 180
    if a > 90:
        a -= 180
    elif a < -90:
        a += 180
    return a


def head_pose_from_matrix(M):
    R = np.array(M, dtype=float)[:3, :3]
    R = R / (np.linalg.norm(R, axis=0, keepdims=True) + 1e-9)   # retire l'échelle
    sy = np.sqrt(R[0, 0] ** 2 + R[1, 0] ** 2)
    pitch = np.degrees(np.arctan2(R[2, 1], R[2, 2]))
    yaw = np.degrees(np.arctan2(-R[2, 0], sy))
    roll = np.degrees(np.arctan2(R[1, 0], R[0, 0]))
    return _wrap(pitch), _wrap(yaw), _wrap(roll)


def indicators_from_points(pts, matrix=None):
    e = (ear(pts, R_EYE) + ear(pts, L_EYE)) / 2
    m = mar(pts)
    p, y, r = head_pose_from_matrix(matrix) if matrix is not None else (np.nan,) * 3
    return np.array([e, m, p, y, r], dtype=float)


class MPExtractor:
    def __init__(self, model_path):
        import mediapipe as mp
        from mediapipe.tasks import python as mpt
        from mediapipe.tasks.python import vision
        self.mp = mp
        opts = vision.FaceLandmarkerOptions(
            base_options=mpt.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.IMAGE, num_faces=1,
            min_face_detection_confidence=0.3, min_face_presence_confidence=0.3,
            output_facial_transformation_matrixes=True)
        self.lm = vision.FaceLandmarker.create_from_options(opts)

    def _detect(self, bgr):
        h, w = bgr.shape[:2]
        rgb = np.ascontiguousarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
        res = self.lm.detect(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb))
        if not res.face_landmarks:
            return None, None
        pts = np.array([[p.x * w, p.y * h] for p in res.face_landmarks[0]])
        M = res.facial_transformation_matrixes[0] if res.facial_transformation_matrixes else None
        return pts, M

    def extract_landmarks(self, bgr):
        """Retourne les points faciaux en pixels, ou None si aucun visage."""
        pts, _ = self._detect(bgr)
        return pts

    def extract_with_landmarks(self, bgr):
        """Retourne les points faciaux et [ear, mar, pitch, yaw, roll]."""
        pts, matrix = self._detect(bgr)
        if pts is None:
            return None, None
        return pts, indicators_from_points(pts, matrix)

    def extract(self, bgr):
        """Retourne un vecteur [ear, mar, pitch, yaw, roll] ou None si aucun visage."""
        _, indicators = self.extract_with_landmarks(bgr)
        return indicators

    def close(self):
        self.lm.close()
