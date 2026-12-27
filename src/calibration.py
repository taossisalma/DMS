"""Seuils personnalisés calculés pendant la calibration du conducteur."""
from dataclasses import dataclass
import math
from pathlib import Path

import cv2
import numpy as np
from src.config import DMS_CONFIG
from src.video_enhancement import prepare_frame


@dataclass(frozen=True)
class DriverCalibration:
    baseline_ear: float
    ear_closed_threshold: float
    baseline_mar: float
    mar_yawn_threshold: float
    neutral_pitch: float
    neutral_yaw: float
    neutral_roll: float
    pose_deviation_degrees: float


def calibrate_driver(samples, min_samples=30):
    samples = np.asarray(samples, dtype=float)
    if samples.size == 0:
        raise ValueError(
            f"Calibration insuffisante : 0 mesure valide sur {min_samples}. "
            "Verifie la detection du visage et les indicateurs, puis relance."
        )
    if samples.ndim != 2 or samples.shape[1] != 5:
        raise ValueError("La calibration attend des mesures [EAR, MAR, pitch, yaw, roll].")

    samples = samples[np.isfinite(samples).all(axis=1)]
    if len(samples) < min_samples:
        raise ValueError(
            f"Calibration insuffisante : {len(samples)} mesures valides, "
            f"{min_samples} nécessaires. Regarde la caméra, yeux ouverts et bouche fermée, puis relance."
        )

    baseline = np.median(samples, axis=0)
    baseline_ear, baseline_mar, pitch, yaw, roll = map(float, baseline)
    if baseline_ear <= 0 or baseline_mar < 0:
        raise ValueError("Mesures EAR/MAR invalides pendant la calibration.")

    return DriverCalibration(
        baseline_ear=baseline_ear,
        ear_closed_threshold=baseline_ear * 0.70,
        baseline_mar=baseline_mar,
        mar_yawn_threshold=max(baseline_mar + 0.15, baseline_mar * 1.8),
        neutral_pitch=pitch,
        neutral_yaw=yaw,
        neutral_roll=roll,
        pose_deviation_degrees=DMS_CONFIG["pose_deviation_degrees"],
    )


def calibrate_from_video(
    video_path,
    extractor,
    duration_seconds=DMS_CONFIG["calibration_seconds"],
    min_samples=30,
    start_seconds=0.0,
    night_mode=False,
):
    if not math.isfinite(float(start_seconds)) or start_seconds < 0:
        raise ValueError("start_seconds doit être positif ou nul.")
    if not math.isfinite(float(duration_seconds)) or duration_seconds <= 0:
        raise ValueError("duration_seconds doit être positif.")

    capture = cv2.VideoCapture(str(Path(video_path)))
    samples = []
    try:
        if not capture.isOpened():
            raise RuntimeError(f"Impossible d'ouvrir la vidéo de calibration : {video_path}")
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        if not math.isfinite(fps) or fps <= 0:
            raise RuntimeError(f"Fréquence vidéo invalide : {video_path}")

        frame_index = 0
        end_seconds = start_seconds + duration_seconds
        while frame_index / fps < end_seconds:
            ok, frame = capture.read()
            if not ok:
                break
            timestamp = frame_index / fps
            if timestamp >= start_seconds:
                frame = prepare_frame(frame, night_mode)
                _, indicators = extractor.extract_with_landmarks(frame)
                if indicators is not None and np.isfinite(indicators).all():
                    samples.append(indicators)
            frame_index += 1
    finally:
        capture.release()

    return calibrate_driver(samples, min_samples)
