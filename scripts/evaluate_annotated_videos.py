"""Évalue les alertes sur des vidéos avec épisodes de fatigue annotés."""
import argparse
import csv
import math
import sys
import time
from statistics import median
from collections import defaultdict
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.calibration import calibrate_driver, calibrate_from_video
from src.config import DMS_CONFIG, FACE_MODEL, RESULTS_DIR, ROOT
from src.evaluation import match_alerts
from src.fatigue import FatigueScorer
from src.features_mediapipe import MPExtractor
from src.temporal import PerclosTracker
from src.video_enhancement import prepare_frame

CALIBRATION_SECONDS = DMS_CONFIG["calibration_seconds"]
MIN_CALIBRATION_SAMPLES = DMS_CONFIG["min_calibration_samples"]
PERCLOS_WINDOW_SECONDS = DMS_CONFIG["perclos_window_seconds"]


def _read_annotations(path, allow_early_episodes=False):
    grouped = defaultdict(list)
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        required = {"video", "episode_start_s", "episode_end_s"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(
                "Le CSV doit contenir les colonnes video, episode_start_s, episode_end_s."
            )
        for line, row in enumerate(reader, start=2):
            video_text = (row["video"] or "").strip()
            if not video_text:
                raise ValueError(f"Chemin vidéo manquant à la ligne {line}.")
            video_path = Path(video_text)
            if not video_path.is_absolute():
                video_path = ROOT / video_path
            video_path = video_path.resolve()

            start_text = (row["episode_start_s"] or "").strip()
            end_text = (row["episode_end_s"] or "").strip()
            if not start_text and not end_text:
                grouped[video_path]
                continue
            if not start_text or not end_text:
                raise ValueError(f"Début ou fin manquant à la ligne {line}.")
            start, end = float(start_text), float(end_text)
            if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
                raise ValueError(f"Intervalle d'épisode invalide à la ligne {line}.")
            if start < CALIBRATION_SECONDS and not allow_early_episodes:
                raise ValueError(
                    f"L'épisode de la ligne {line} commence pendant la calibration "
                    f"des {CALIBRATION_SECONDS:.0f} premières secondes."
                )
            grouped[video_path].append((start, end))

    if not grouped:
        raise ValueError("Aucune vidéo trouvée dans le CSV.")
    return grouped


def _evaluate_video(
    video_path,
    episodes,
    extractor,
    max_alert_delay,
    shared_calibration=None,
    night_mode=False,
):
    if not video_path.is_file():
        raise FileNotFoundError(f"Vidéo introuvable : {video_path}")

    capture = cv2.VideoCapture(str(video_path))
    try:
        if not capture.isOpened():
            raise RuntimeError(f"Impossible d'ouvrir la vidéo : {video_path}")
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        if not math.isfinite(fps) or fps <= 0:
            raise RuntimeError(f"Fréquence vidéo invalide : {video_path}")

        calibration_samples = []
        calibration = shared_calibration
        evaluation_start_seconds = 0.0 if shared_calibration is not None else CALIBRATION_SECONDS
        perclos_tracker = None
        fatigue_scorer = None
        alert_times = []
        warning_alert_times = []
        previous_high = False
        previous_warning = False
        frame_index = 0
        detected_faces = 0
        started_at = time.perf_counter()
        if calibration is not None:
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

        while True:
            ok, frame = capture.read()
            if not ok:
                break
            frame = prepare_frame(frame, night_mode)
            video_time = frame_index / fps
            frame_index += 1
            points, indicators = extractor.extract_with_landmarks(frame)
            if points is not None:
                detected_faces += 1

            if calibration is None and video_time < CALIBRATION_SECONDS:
                if indicators is not None and all(
                    math.isfinite(float(value)) for value in indicators
                ):
                    calibration_samples.append(indicators)
                continue

            if calibration is None:
                calibration = calibrate_driver(
                    calibration_samples, MIN_CALIBRATION_SAMPLES
                )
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

            ear_value = None if points is None else indicators[0]
            mar_value = None if points is None else indicators[1]
            pose_delta = None
            if points is not None:
                _, _, pitch, yaw, roll = indicators
                pose_delta = (
                    (float(pitch) - calibration.neutral_pitch + 180.0) % 360.0 - 180.0,
                    (float(yaw) - calibration.neutral_yaw + 180.0) % 360.0 - 180.0,
                    (float(roll) - calibration.neutral_roll + 180.0) % 360.0 - 180.0,
                )
                if not all(math.isfinite(value) for value in pose_delta):
                    pose_delta = None

            perclos, coverage = perclos_tracker.update(ear_value, video_time)
            _, level = fatigue_scorer.update(
                perclos, coverage, mar_value, pose_delta, video_time, ear_value
            )
            is_high = level == "high"
            is_warning = level in {"warning", "high"}
            if is_high and not previous_high:
                alert_times.append(video_time)
            previous_high = is_high
            if is_warning and not previous_warning:
                warning_alert_times.append(video_time)
            previous_warning = is_warning

        duration_seconds = frame_index / fps
        if duration_seconds <= evaluation_start_seconds:
            raise ValueError(
                f"Vidéo trop courte pour la calibration et l'évaluation : {video_path}"
            )
        if calibration is None:
            calibration = calibrate_driver(calibration_samples, MIN_CALIBRATION_SAMPLES)
        for start, end in episodes:
            if end > duration_seconds:
                raise ValueError(
                    f"Épisode annoté ({start:.2f}-{end:.2f}s) dépasse la durée "
                    f"de la vidéo ({duration_seconds:.2f}s) : {video_path}"
                )

        delays, false_alerts, missed_episodes = match_alerts(
            alert_times, episodes, max_alert_delay
        )
        warning_delays, warning_false_alerts, warning_missed_episodes = match_alerts(
            warning_alert_times, episodes, max_alert_delay
        )
        true_positives = len(delays)
        precision = (
            true_positives / (true_positives + false_alerts)
            if true_positives + false_alerts
            else 0.0
        )
        recall = true_positives / len(episodes) if episodes else 0.0
        analyzed_minutes = (duration_seconds - evaluation_start_seconds) / 60.0
        elapsed_seconds = time.perf_counter() - started_at
        real_fps = frame_index / elapsed_seconds if elapsed_seconds > 0 else 0.0
        return {
            "video": str(video_path),
            "episodes": len(episodes),
            "alerts": len(alert_times),
            "true_positives": true_positives,
            "false_alerts": false_alerts,
            "missed_episodes": missed_episodes,
            "precision": precision,
            "recall": recall,
            "mean_delay_s": sum(delays) / len(delays) if delays else "",
            "median_delay_s": median(delays) if delays else "",
            "analyzed_minutes": analyzed_minutes,
            "false_alerts_per_min": false_alerts / analyzed_minutes if analyzed_minutes else 0.0,
            "face_detection_rate": detected_faces / frame_index if frame_index else 0.0,
            "real_fps": real_fps,
            "night_mode": night_mode,
            "delay_values": delays,
            "processed_frames": frame_index,
            "warning_alerts": len(warning_alert_times),
            "warning_true_positives": len(warning_delays),
            "warning_false_alerts": warning_false_alerts,
            "warning_missed_episodes": warning_missed_episodes,
            "warning_precision": len(warning_delays) / len(warning_alert_times) if warning_alert_times else 0.0,
            "warning_recall": len(warning_delays) / len(episodes) if episodes else 0.0,
            "warning_mean_delay_s": sum(warning_delays) / len(warning_delays) if warning_delays else "",
            "warning_median_delay_s": median(warning_delays) if warning_delays else "",
            "warning_false_alerts_per_min": warning_false_alerts / analyzed_minutes if analyzed_minutes else 0.0,
            "warning_delay_values": warning_delays,
        }
    finally:
        capture.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", required=True, help="CSV des intervalles annotés")
    parser.add_argument(
        "--calibration-video",
        help="vidéo neutre du même conducteur; permet d'évaluer dès 0 s",
    )
    parser.add_argument(
        "--calibration-start",
        type=float,
        default=0.0,
        help=f"seconde de début de l'intervalle de calibration (durée fixe : {CALIBRATION_SECONDS:g} s)",
    )
    parser.add_argument("--max-alert-delay", type=float, default=5.0)
    parser.add_argument(
        "--night-mode",
        action="store_true",
        help="applique l'amélioration CLAHE faible éclairage avant l'évaluation",
    )
    parser.add_argument(
        "--output", default=str(RESULTS_DIR / "annotated_video_metrics.csv")
    )
    args = parser.parse_args()

    if args.max_alert_delay < 0:
        parser.error("--max-alert-delay doit être positif ou nul")
    if args.calibration_start < 0:
        parser.error("--calibration-start doit être positif ou nul")
    if args.calibration_start and not args.calibration_video:
        parser.error("--calibration-start nécessite --calibration-video")
    if not FACE_MODEL.is_file():
        raise SystemExit(f"Modèle MediaPipe absent : lance python scripts/download_model.py ({FACE_MODEL})")

    annotations_path = Path(args.annotations)
    if not annotations_path.is_absolute():
        annotations_path = ROOT / annotations_path
    calibration_video = (
        Path(args.calibration_video).expanduser().resolve()
        if args.calibration_video else None
    )
    if calibration_video is not None and not calibration_video.is_file():
        raise SystemExit(f"Vidéo de calibration introuvable : {calibration_video}")
    grouped = _read_annotations(
        annotations_path, allow_early_episodes=calibration_video is not None
    )
    if calibration_video in grouped:
        raise ValueError("La vidéo de calibration doit être séparée des vidéos évaluées.")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    extractor = MPExtractor(FACE_MODEL)
    try:
        shared_calibration = None
        if calibration_video is not None:
            try:
                shared_calibration = calibrate_from_video(
                    calibration_video,
                    extractor,
                    CALIBRATION_SECONDS,
                    MIN_CALIBRATION_SAMPLES,
                    args.calibration_start,
                    args.night_mode,
                )
            except ValueError as exc:
                raise SystemExit(
                    f"Calibration impossible. Choisis un intervalle de {CALIBRATION_SECONDS:g} secondes dans une vidéo "
                    "du même conducteur, visage visible, yeux ouverts et bouche fermée. "
                    f"Détail : {exc}"
                ) from exc
        rows = [
            _evaluate_video(
                video,
                episodes,
                extractor,
                args.max_alert_delay,
                shared_calibration,
                args.night_mode,
            )
            for video, episodes in grouped.items()
        ]
    finally:
        extractor.close()

    total_episodes = sum(row["episodes"] for row in rows)
    total_alerts = sum(row["alerts"] for row in rows)
    total_true_positives = sum(row["true_positives"] for row in rows)
    total_false_alerts = sum(row["false_alerts"] for row in rows)
    total_missed = sum(row["missed_episodes"] for row in rows)
    total_warning_alerts = sum(row["warning_alerts"] for row in rows)
    total_warning_true_positives = sum(row["warning_true_positives"] for row in rows)
    total_warning_false_alerts = sum(row["warning_false_alerts"] for row in rows)
    total_warning_missed = sum(row["warning_missed_episodes"] for row in rows)
    all_delays = [
        delay
        for row in rows
        for delay in row.pop("delay_values", [])
    ]
    all_warning_delays = [
        delay
        for row in rows
        for delay in row.pop("warning_delay_values", [])
    ]
    mean_delays = [
        row["mean_delay_s"] * row["true_positives"]
        for row in rows if row["mean_delay_s"] != ""
    ]
    matched_count = sum(row["true_positives"] for row in rows)
    warning_mean_delays = [
        row["warning_mean_delay_s"] * row["warning_true_positives"]
        for row in rows if row["warning_mean_delay_s"] != ""
    ]
    warning_matched_count = sum(row["warning_true_positives"] for row in rows)
    analyzed_minutes = sum(row["analyzed_minutes"] for row in rows)
    processed_frames = sum(row["processed_frames"] for row in rows)
    face_detected_frames = sum(
        row["face_detection_rate"] * row["processed_frames"] for row in rows
    )
    elapsed_weighted_fps = sum(
        row["real_fps"] * row["processed_frames"] for row in rows
    )
    summary = {
        "video": "ALL",
        "episodes": total_episodes,
        "alerts": total_alerts,
        "true_positives": total_true_positives,
        "false_alerts": total_false_alerts,
        "missed_episodes": total_missed,
        "precision": (
            total_true_positives / total_alerts if total_alerts else 0.0
        ),
        "recall": (
            total_true_positives / total_episodes if total_episodes else 0.0
        ),
        "mean_delay_s": sum(mean_delays) / matched_count if matched_count else "",
        "median_delay_s": median(all_delays) if all_delays else "",
        "analyzed_minutes": analyzed_minutes,
        "false_alerts_per_min": (
            total_false_alerts / analyzed_minutes if analyzed_minutes else 0.0
        ),
        "face_detection_rate": (
            face_detected_frames / processed_frames if processed_frames else 0.0
        ),
        "real_fps": (
            elapsed_weighted_fps / processed_frames if processed_frames else 0.0
        ),
        "night_mode": args.night_mode,
        "processed_frames": processed_frames,
        "warning_alerts": total_warning_alerts,
        "warning_true_positives": total_warning_true_positives,
        "warning_false_alerts": total_warning_false_alerts,
        "warning_missed_episodes": total_warning_missed,
        "warning_precision": total_warning_true_positives / total_warning_alerts if total_warning_alerts else 0.0,
        "warning_recall": total_warning_true_positives / total_episodes if total_episodes else 0.0,
        "warning_mean_delay_s": sum(warning_mean_delays) / warning_matched_count if warning_matched_count else "",
        "warning_median_delay_s": median(all_warning_delays) if all_warning_delays else "",
        "warning_false_alerts_per_min": total_warning_false_alerts / analyzed_minutes if analyzed_minutes else 0.0,
    }

    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = ROOT / output_path
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(summary)
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        writer.writerow(summary)

    print(
        f"Épisodes={total_episodes}, alertes={total_alerts}, "
        f"précision={summary['precision']:.3f}, rappel={summary['recall']:.3f}, "
        f"fausses alertes/min={summary['false_alerts_per_min']:.3f}, "
        f"délai moyen={summary['mean_delay_s'] if summary['mean_delay_s'] != '' else 'n/a'} s"
    )
    print(
        f"Avertissements visuels warning/high={total_warning_alerts}, "
        f"précision={summary['warning_precision']:.3f}, "
        f"rappel={summary['warning_recall']:.3f}, "
        f"fausses alertes/min={summary['warning_false_alerts_per_min']:.3f}"
    )
    print(f"Résultats enregistrés dans : {output_path}")


if __name__ == "__main__":
    main()
