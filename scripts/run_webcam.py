"""Affiche le visage détecté et ses points clés avec la webcam."""
import argparse
import math
import sys
from threading import Thread
import time
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import FACE_MODEL
from src.calibration import calibrate_driver
from src.fatigue import FatigueScorer
from src.features_mediapipe import (
    L_EYE,
    MOUTH_BOTTOM,
    MOUTH_L,
    MOUTH_R,
    MOUTH_TOP,
    R_EYE,
    MPExtractor,
)
from src.performance import FPSMeter
from src.temporal import PerclosTracker
from src.config import DMS_CONFIG
from src.video_enhancement import prepare_frame

KEY_LANDMARKS = sorted(set(R_EYE + L_EYE + MOUTH_TOP + MOUTH_BOTTOM + [MOUTH_L, MOUTH_R]))
CALIBRATION_FEATURE_NAMES = ("EAR", "MAR", "pitch", "yaw", "roll")
PERCLOS_WINDOW_SECONDS = DMS_CONFIG["perclos_window_seconds"]
CALIBRATION_SECONDS = DMS_CONFIG["calibration_seconds"]
MIN_CALIBRATION_SAMPLES = DMS_CONFIG["min_calibration_samples"]
SOUND_COOLDOWN_SECONDS = DMS_CONFIG["sound_cooldown_seconds"]


def _format_value(value, precision=3):
    return f"{value:.{precision}f}" if math.isfinite(float(value)) else "n/a"


def _angle_delta(value, reference):
    return (float(value) - float(reference) + 180.0) % 360.0 - 180.0


def _play_alert_sound():
    try:
        import winsound
    except ImportError:
        print("Alerte sonore indisponible : winsound n'est pas disponible sur ce système.")
        return
    try:
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
    except RuntimeError as exc:
        print(f"Impossible de jouer l'alerte sonore : {exc}")


def _draw_keypoints(frame, points):
    if points is None:
        return
    for index in KEY_LANDMARKS:
        x, y = points[index]
        cv2.circle(frame, (round(float(x)), round(float(y))), 3, (0, 255, 0), -1)


def _prepare_frame(frame, night_mode):
    return prepare_frame(frame, night_mode)


def _classify_calibration_measurement(points, indicators):
    if points is None:
        return None, "Visage absent", False
    if indicators is None:
        return None, "Landmarks presents, mesures absentes", False

    try:
        values = tuple(float(value) for value in indicators)
    except (TypeError, ValueError):
        return None, "Landmarks presents, mesures illisibles", False

    if len(values) != len(CALIBRATION_FEATURE_NAMES):
        return None, f"Landmarks presents, mesures incompletes ({len(values)}/5)", False

    invalid_features = [
        name
        for name, value in zip(CALIBRATION_FEATURE_NAMES, values)
        if not math.isfinite(value)
    ]
    if invalid_features:
        invalid = ", ".join(invalid_features)
        return values, f"Landmarks presents, mesures non finies : {invalid}", False

    return values, "Mesure valide", True


def _format_calibration_values(values):
    if values is None:
        values = (math.nan,) * len(CALIBRATION_FEATURE_NAMES)
    return " | ".join(
        f"{name}: {_format_value(value)}"
        for name, value in zip(CALIBRATION_FEATURE_NAMES, values)
    )


def _collect_calibration(capture, extractor, night_mode=False):
    samples = []
    rejected_samples = 0
    started = time.perf_counter()
    while time.perf_counter() - started < CALIBRATION_SECONDS:
        ok, frame = capture.read()
        if not ok:
            raise RuntimeError("La webcam n'a pas fourni d'image pendant la calibration.")

        frame = _prepare_frame(frame, night_mode)
        points, indicators = extractor.extract_with_landmarks(frame)
        values, status, is_valid = _classify_calibration_measurement(points, indicators)
        if is_valid:
            samples.append(values)
        else:
            rejected_samples += 1

        _draw_keypoints(frame, points)
        remaining = max(0.0, CALIBRATION_SECONDS - (time.perf_counter() - started))
        cv2.putText(
            frame, "Regarde devant, yeux ouverts, bouche fermee",
            (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 0), 2
        )
        cv2.putText(frame, status, (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        cv2.putText(
            frame, _format_calibration_values(values),
            (20, 105), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2
        )
        cv2.putText(
            frame, f"Valides : {len(samples)}/{MIN_CALIBRATION_SAMPLES} | Rejetees : {rejected_samples}",
            (20, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2
        )
        cv2.putText(
            frame, f"Fin de calibration dans {remaining:.1f} s - Q pour annuler",
            (20, 175), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2
        )
        cv2.imshow("Calibration conducteur - MediaPipe", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            raise SystemExit("Calibration annulee.")

    valid_label = "mesure valide" if len(samples) == 1 else "mesures valides"
    rejected_label = "mesure rejetee" if rejected_samples == 1 else "mesures rejetees"
    print(
        f"Calibration : {len(samples)} {valid_label}, "
        f"{rejected_samples} {rejected_label}."
    )
    try:
        return calibrate_driver(samples, MIN_CALIBRATION_SAMPLES)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0, help="index de la webcam (défaut : 0)")
    parser.add_argument(
        "--night-mode",
        action="store_true",
        help="améliore localement le contraste des images sombres (CLAHE)",
    )
    parser.add_argument(
        "--record-output",
        help="enregistre la webcam annotée dans le fichier vidéo indiqué",
    )
    args = parser.parse_args()

    if not FACE_MODEL.is_file():
        raise SystemExit(f"Modèle MediaPipe absent : lance python scripts/download_model.py ({FACE_MODEL})")

    extractor = MPExtractor(FACE_MODEL)
    capture = cv2.VideoCapture(args.camera)
    writer = None
    output_path = Path(args.record_output).expanduser().resolve() if args.record_output else None
    try:
        if not capture.isOpened():
            raise SystemExit(f"Impossible d'ouvrir la caméra {args.camera}. Vérifie la webcam ou essaie --camera 1.")

        calibration = _collect_calibration(capture, extractor, args.night_mode)
        perclos_tracker = PerclosTracker(
            PERCLOS_WINDOW_SECONDS, calibration.ear_closed_threshold
        )
        fatigue_scorer = FatigueScorer(
            mar_yawn_threshold=calibration.mar_yawn_threshold,
            ear_closed_threshold=calibration.ear_closed_threshold,
            pose_deviation_degrees=calibration.pose_deviation_degrees,
            yawn_hold_seconds=DMS_CONFIG["yawn_hold_seconds"],
            eye_closed_hold_seconds=DMS_CONFIG["eye_closed_hold_seconds"],
            pose_hold_seconds=DMS_CONFIG["pose_hold_seconds"],
            event_window_seconds=DMS_CONFIG["event_window_seconds"],
            warning_threshold=DMS_CONFIG["warning_threshold"],
            high_threshold=DMS_CONFIG["high_threshold"],
            eye_score_max=DMS_CONFIG["eye_score_max"],
            yawn_score_max=DMS_CONFIG["yawn_score_max"],
            pose_score_max=DMS_CONFIG["pose_score_max"],
        )
        last_sound_at = -math.inf
        fps_meter = FPSMeter()
        fps = 0.0
        print(
            "Calibration terminee : "
            f"EAR ferme < {calibration.ear_closed_threshold:.3f}, "
            f"MAR baillement > {calibration.mar_yawn_threshold:.3f}, "
            f"pose neutre pitch/yaw/roll = "
            f"{calibration.neutral_pitch:.1f}/{calibration.neutral_yaw:.1f}/"
            f"{calibration.neutral_roll:.1f} deg."
        )
        cv2.destroyWindow("Calibration conducteur - MediaPipe")

        while True:
            ok, frame = capture.read()
            if not ok:
                raise RuntimeError("La webcam n'a pas fourni d'image.")

            frame = _prepare_frame(frame, args.night_mode)
            if output_path is not None and writer is None:
                camera_fps = float(capture.get(cv2.CAP_PROP_FPS))
                if not math.isfinite(camera_fps) or camera_fps <= 0:
                    camera_fps = 20.0
                    print("FPS webcam indisponible; la vidéo sera enregistrée à 20 FPS.")
                output_path.parent.mkdir(parents=True, exist_ok=True)
                writer = cv2.VideoWriter(
                    str(output_path),
                    cv2.VideoWriter_fourcc(*"mp4v"),
                    camera_fps,
                    (frame.shape[1], frame.shape[0]),
                )
                if not writer.isOpened():
                    raise RuntimeError(f"Impossible de créer la vidéo : {output_path}")

            points, indicators = extractor.extract_with_landmarks(frame)
            ear_value = None if indicators is None else indicators[0]
            now = time.perf_counter()
            perclos, coverage = perclos_tracker.update(ear_value, now)
            if points is None:
                label, color = "Visage non detecte", (0, 0, 255)
                mar_value, pose_delta = None, None
            else:
                _draw_keypoints(frame, points)
                ear, mar, pitch, yaw, roll = indicators
                pose_delta = (
                    _angle_delta(pitch, calibration.neutral_pitch),
                    _angle_delta(yaw, calibration.neutral_yaw),
                    _angle_delta(roll, calibration.neutral_roll),
                )
                pose_deviation = any(
                    math.isfinite(delta) and abs(delta) > calibration.pose_deviation_degrees
                    for delta in pose_delta
                )
                pose_status = "hors neutre" if pose_deviation else "neutre"
                mar_value = mar
                pose_delta = (pose_delta if all(math.isfinite(d) for d in pose_delta) else None)
                label, color = f"Visage detecte : {len(points)} landmarks; points utiles en vert", (0, 255, 0)
                values = [
                    f"EAR: {_format_value(ear)} (ferme < {calibration.ear_closed_threshold:.3f})",
                    f"MAR: {_format_value(mar)} (baillement > {calibration.mar_yawn_threshold:.3f})",
                    f"Pose diff P/Y/R: {_format_value(pose_delta[0], 1)} / "
                    f"{_format_value(pose_delta[1], 1)} / {_format_value(pose_delta[2], 1)} deg "
                    f"({pose_status}; limite {calibration.pose_deviation_degrees:.0f})",
                ]
                for row, text in enumerate(values):
                    cv2.putText(
                        frame, text, (20, 105 + row * 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 0), 2
                    )

            score, alert_level = fatigue_scorer.update(
                perclos, coverage, mar_value, pose_delta, now, ear_value
            )
            perclos_label = (
                f"PERCLOS {PERCLOS_WINDOW_SECONDS:.0f}s: {perclos * 100:.1f}% "
                f"(observation {coverage * 100:.0f}%)"
            )
            cv2.putText(
                frame, perclos_label, (20, 190),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2
            )
            if alert_level == "high":
                alert_text, alert_color = "ALERTE FORTE - son", (0, 0, 255)
                if now - last_sound_at >= SOUND_COOLDOWN_SECONDS:
                    Thread(target=_play_alert_sound, daemon=True).start()
                    last_sound_at = now
            elif alert_level == "warning":
                alert_text, alert_color = "ATTENTION - surveille ta fatigue", (0, 200, 255)
            else:
                alert_text, alert_color = "NORMAL", (0, 255, 0)
            cv2.putText(
                frame, f"Score fatigue: {score:.0f}/100 - {alert_text}", (20, 230),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, alert_color, 2
            )
            fps_color = (0, 255, 0) if fps >= 15.0 else (0, 0, 255)
            cv2.putText(
                frame, f"FPS reel: {fps:.1f} (objectif >= 15)", (20, 265),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, fps_color, 2
            )
            cv2.putText(frame, label, (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            cv2.putText(frame, "Q : quitter", (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            if args.night_mode:
                cv2.putText(
                    frame, "MODE NUIT - CLAHE", (20, 300),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2
                )
            if writer is not None:
                writer.write(frame)
            cv2.imshow("Detection du visage - MediaPipe", frame)
            key = cv2.waitKey(1) & 0xFF
            fps = fps_meter.update(time.perf_counter())
            if key == ord("q"):
                break
    finally:
        capture.release()
        if writer is not None:
            writer.release()
            print(f"Vidéo webcam enregistrée : {output_path}")
        extractor.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
