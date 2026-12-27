"""Instrumente le pipeline courant sans changer ses décisions ni sa configuration.

Le script reprend le passage d'évaluation image par image et ajoute des mesures
des indicateurs et des durées. Il n'écrit que les fichiers de résultats dédiés.
"""
import argparse
import csv
import math
import sys
import time
from collections import defaultdict
from pathlib import Path
from statistics import median

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.calibration import calibrate_driver
from src.config import DMS_CONFIG, FACE_MODEL, RESULTS_DIR, ROOT
from src.evaluation import match_alerts_detailed
from src.fatigue import FatigueScorer
from src.features_mediapipe import MPExtractor
from src.temporal import PerclosTracker
from src.video_enhancement import prepare_frame
from scripts.evaluate_annotated_videos import _read_annotations


def _angle_delta(value, reference):
    return (float(value) - float(reference) + 180.0) % 360.0 - 180.0


def _max_run(samples, key, start, end):
    longest = 0.0
    run_start = None
    last_time = None
    for sample in samples:
        active = start <= sample["t"] <= end and sample[key]
        if active:
            if run_start is None:
                run_start = sample["t"]
            last_time = sample["t"]
            longest = max(longest, last_time - run_start)
        else:
            run_start = None
            last_time = None
    return longest


def _finite_values(samples, key, start, end):
    return [
        sample[key]
        for sample in samples
        if start <= sample["t"] <= end and sample[key] is not None
        and math.isfinite(float(sample[key]))
    ]


def instrument_video(path, episodes, extractor, max_delay):
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise RuntimeError(f"Impossible d'ouvrir {path}")
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        if not math.isfinite(fps) or fps <= 0:
            raise RuntimeError(f"FPS invalide : {path}")

        calibration_samples = []
        calibration_frames = 0
        calibration_faces = 0
        calibration = None
        tracker = scorer = None
        samples = []
        alert_high, alert_warning = [], []
        previous_high = previous_warning = previous_yawn_recorded = False
        event_rows = []
        total_frames = 0
        started_at = time.perf_counter()

        while True:
            ok, frame = cap.read()
            if not ok:
                break
            timestamp = total_frames / fps
            total_frames += 1
            frame = prepare_frame(frame, False)
            points, indicators = extractor.extract_with_landmarks(frame)

            if calibration is None and timestamp < DMS_CONFIG["calibration_seconds"]:
                calibration_frames += 1
                if points is not None:
                    calibration_faces += 1
                if indicators is not None and all(math.isfinite(float(v)) for v in indicators):
                    calibration_samples.append(indicators)
                continue

            if calibration is None:
                calibration = calibrate_driver(
                    calibration_samples, DMS_CONFIG["min_calibration_samples"]
                )
                tracker = PerclosTracker(
                    DMS_CONFIG["perclos_window_seconds"], calibration.ear_closed_threshold
                )
                scorer = FatigueScorer(
                    mar_yawn_threshold=calibration.mar_yawn_threshold,
                    ear_closed_threshold=calibration.ear_closed_threshold,
                    pose_deviation_degrees=DMS_CONFIG["pose_deviation_degrees"],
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

            face = points is not None and indicators is not None
            ear = None if points is None else float(indicators[0])
            mar = None if points is None else float(indicators[1])
            if ear is not None and not math.isfinite(ear):
                ear = None
            if mar is not None and not math.isfinite(mar):
                mar = None
            pose = None
            pose_axes = (None, None, None)
            if points is not None:
                _, _, pitch, yaw, roll = indicators
                pose_axes = (
                    _angle_delta(pitch, calibration.neutral_pitch),
                    _angle_delta(yaw, calibration.neutral_yaw),
                    _angle_delta(roll, calibration.neutral_roll),
                )
                if all(math.isfinite(value) for value in pose_axes):
                    pose = pose_axes
                else:
                    pose_axes = (None, None, None)

            perclos, coverage = tracker.update(ear, timestamp)
            score, level = scorer.update(perclos, coverage, mar, pose, timestamp, ear)
            high = level == "high"
            warning = level in {"warning", "high"}
            if high and not previous_high:
                alert_high.append(timestamp)
                event_rows.append({"video": path.relative_to(ROOT).as_posix(), "event": "high_start", "time_s": timestamp})
            if warning and not previous_warning:
                alert_warning.append(timestamp)
                event_rows.append({"video": path.relative_to(ROOT).as_posix(), "event": "warning_start", "time_s": timestamp})
            if scorer.yawn_recorded and not previous_yawn_recorded:
                event_rows.append({"video": path.relative_to(ROOT).as_posix(), "event": "yawn_confirmed", "time_s": timestamp})
            previous_high, previous_warning = high, warning
            previous_yawn_recorded = scorer.yawn_recorded

            samples.append({
                "t": timestamp, "face": bool(face), "ear": ear, "mar": mar,
                "pitch_delta": pose_axes[0], "yaw_delta": pose_axes[1], "roll_delta": pose_axes[2],
                "perclos": perclos, "coverage": coverage, "score": score, "level": level,
                "eye_closed": ear is not None and ear < calibration.ear_closed_threshold,
                "mar_over": mar is not None and mar >= calibration.mar_yawn_threshold,
                "pose_over": pose is not None and max(abs(v) for v in pose) > DMS_CONFIG["pose_deviation_degrees"],
            })

        duration = total_frames / fps
        if duration <= DMS_CONFIG["calibration_seconds"]:
            raise ValueError(f"Vidéo trop courte : {path}")
        if calibration is None:
            calibration = calibrate_driver(calibration_samples, DMS_CONFIG["min_calibration_samples"])

        pairs = match_alerts_detailed(alert_high, episodes, max_delay)
        matched_by_episode = {episode_idx: alert_idx for alert_idx, episode_idx, _ in pairs}
        delay_by_episode = {episode_idx: delay for _, episode_idx, delay in pairs}
        warning_pairs = match_alerts_detailed(alert_warning, episodes, max_delay)
        warning_by_episode = {episode_idx: alert_idx for alert_idx, episode_idx, _ in warning_pairs}
        episode_rows = []
        for episode_idx, (start, end) in enumerate(episodes):
            window_end = end + max_delay
            inside = [sample for sample in samples if start <= sample["t"] <= end]
            window = [sample for sample in samples if start <= sample["t"] <= window_end]
            face_count = sum(sample["face"] for sample in inside)
            face_pct = 100.0 * face_count / len(inside) if inside else ""
            ear_values = _finite_values(samples, "ear", start, end)
            mar_values = _finite_values(samples, "mar", start, end)
            pclos_values = _finite_values(samples, "perclos", start, end)
            coverage_values = _finite_values(samples, "coverage", start, end)
            scores = [sample["score"] for sample in inside]
            pose_maxima = {}
            for axis in ("pitch_delta", "yaw_delta", "roll_delta"):
                values = _finite_values(samples, axis, start, end)
                pose_maxima[axis.replace("_delta", "_abs_max_deg")] = max(map(abs, values)) if values else ""
            high_in_window = [t for t in alert_high if start <= t <= window_end]
            warning_in_window = [t for t in alert_warning if start <= t <= window_end]
            confirmed_yawns = [
                float(row["time_s"]) for row in event_rows
                if row["video"] == path.relative_to(ROOT).as_posix()
                and row["event"] == "yawn_confirmed"
                and start <= float(row["time_s"]) <= window_end
            ]
            episode_type = "micro-sommeil" if "Microsleep" in path.parts else "bâillement"
            matched = episode_idx in matched_by_episode
            episode_rows.append({
                "video": path.relative_to(ROOT).as_posix(),
                "episode_index_in_video": episode_idx + 1,
                "episode_start_s": round(start, 3), "episode_end_s": round(end, 3),
                "duration_s": round(end - start, 3), "type": episode_type,
                "high_alert_matched": "oui" if matched else "non",
                "matched_high_alert_time_s": round(alert_high[matched_by_episode[episode_idx]], 3) if matched else "",
                "matched_high_delay_s": round(delay_by_episode[episode_idx], 3) if matched else "",
                "warning_alert_matched": "oui" if episode_idx in warning_by_episode else "non",
                "high_alerts_in_start_to_end_plus_delay": ";".join(f"{t:.3f}" for t in high_in_window),
                "warning_alerts_in_start_to_end_plus_delay": ";".join(f"{t:.3f}" for t in warning_in_window),
                "face_detection_pct_episode": round(face_pct, 2) if face_pct != "" else "",
                "ear_min_episode": min(ear_values) if ear_values else "",
                "ear_max_episode": max(ear_values) if ear_values else "",
                "ear_closed_threshold_calibrated": calibration.ear_closed_threshold,
                "ear_closed_frame_pct_episode": 100.0 * sum(s["eye_closed"] for s in inside) / len(inside) if inside else "",
                "max_continuous_eye_closed_s_episode": _max_run(samples, "eye_closed", start, end),
                "perclos_max_episode": max(pclos_values) if pclos_values else "",
                "perclos_coverage_max_episode": max(coverage_values) if coverage_values else "",
                "mar_min_episode": min(mar_values) if mar_values else "",
                "mar_max_episode": max(mar_values) if mar_values else "",
                "mar_yawn_threshold_calibrated": calibration.mar_yawn_threshold,
                "mar_over_threshold_frame_pct_episode": 100.0 * sum(s["mar_over"] for s in inside) / len(inside) if inside else "",
                "max_continuous_mar_over_threshold_s_episode": _max_run(samples, "mar_over", start, end),
                "confirmed_yawns_in_start_to_end_plus_delay": len(confirmed_yawns),
                "confirmed_yawn_times_s": ";".join(f"{t:.3f}" for t in confirmed_yawns),
                **pose_maxima,
                "pose_deviation_threshold_deg": DMS_CONFIG["pose_deviation_degrees"],
                "max_continuous_pose_over_threshold_s_episode": _max_run(samples, "pose_over", start, end),
                "score_max_episode": max(scores) if scores else "",
                "max_level_episode": max((s["level"] for s in inside), key={"normal": 0, "warning": 1, "high": 2}.get) if inside else "",
                "window_end_s": round(window_end, 3),
                "face_calibration_pct": 100.0 * calibration_faces / calibration_frames if calibration_frames else "",
                "valid_calibration_samples": len(calibration_samples),
            })

        eval_start = DMS_CONFIG["calibration_seconds"]
        elapsed = time.perf_counter() - started_at
        minutes = (duration - eval_start) / 60.0
        delays = [delay for _, _, delay in pairs]
        warning_delays = [delay for _, _, delay in warning_pairs]
        metric_row = {
            "video": str(path), "episodes": len(episodes), "alerts": len(alert_high),
            "true_positives": len(pairs), "false_alerts": len(alert_high) - len(pairs),
            "missed_episodes": len(episodes) - len(pairs),
            "precision": len(pairs) / len(alert_high) if alert_high else 0.0,
            "recall": len(pairs) / len(episodes) if episodes else 0.0,
            "mean_delay_s": sum(delays) / len(delays) if delays else "",
            "median_delay_s": median(delays) if delays else "",
            "analyzed_minutes": minutes,
            "false_alerts_per_min": (len(alert_high) - len(pairs)) / minutes if minutes else 0.0,
            "face_detection_rate": (calibration_faces + sum(s["face"] for s in samples)) / total_frames if total_frames else 0.0,
            "real_fps": total_frames / elapsed if elapsed else 0.0,
            "night_mode": False, "processed_frames": total_frames,
            "warning_alerts": len(alert_warning), "warning_true_positives": len(warning_pairs),
            "warning_false_alerts": len(alert_warning) - len(warning_pairs),
            "warning_missed_episodes": len(episodes) - len(warning_pairs),
            "warning_precision": len(warning_pairs) / len(alert_warning) if alert_warning else 0.0,
            "warning_recall": len(warning_pairs) / len(episodes) if episodes else 0.0,
            "warning_mean_delay_s": sum(warning_delays) / len(warning_delays) if warning_delays else "",
            "warning_median_delay_s": median(warning_delays) if warning_delays else "",
            "warning_false_alerts_per_min": (len(alert_warning) - len(warning_pairs)) / minutes if minutes else 0.0,
        }
        return episode_rows, event_rows, metric_row
    finally:
        cap.release()


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", default=str(ROOT / "data" / "annotations_eval.csv"))
    parser.add_argument("--max-alert-delay", type=float, default=DMS_CONFIG["max_alert_delay_seconds"])
    parser.add_argument("--episodes-output", default=str(RESULTS_DIR / "instrumentation_episodes.csv"))
    parser.add_argument("--events-output", default=str(RESULTS_DIR / "instrumentation_events.csv"))
    parser.add_argument("--metrics-output", default=str(RESULTS_DIR / "instrumentation_metrics.csv"))
    args = parser.parse_args()
    if not FACE_MODEL.is_file():
        raise SystemExit(f"Modèle MediaPipe absent : {FACE_MODEL}")
    ann = Path(args.annotations)
    if not ann.is_absolute():
        ann = ROOT / ann
    grouped = _read_annotations(ann.resolve())
    extractor = MPExtractor(FACE_MODEL)
    episode_rows, event_rows, metric_rows = [], [], []
    try:
        for index, (video, episodes) in enumerate(sorted(grouped.items()), 1):
            print(f"Instrumentation [{index}/{len(grouped)}] {video.relative_to(ROOT)}", flush=True)
            e_rows, ev_rows, metric = instrument_video(video, episodes, extractor, args.max_alert_delay)
            episode_rows.extend(e_rows)
            event_rows.extend(ev_rows)
            metric_rows.append(metric)
    finally:
        extractor.close()
    write_csv(Path(args.episodes_output).resolve(), episode_rows)
    write_csv(Path(args.events_output).resolve(), event_rows)
    write_csv(Path(args.metrics_output).resolve(), metric_rows)
    total_eps = sum(r["episodes"] for r in metric_rows)
    total_tp = sum(r["true_positives"] for r in metric_rows)
    total_alerts = sum(r["alerts"] for r in metric_rows)
    total_fp = sum(r["false_alerts"] for r in metric_rows)
    total_minutes = sum(r["analyzed_minutes"] for r in metric_rows)
    print(
        f"Instrumentation: épisodes={total_eps}, alertes={total_alerts}, TP={total_tp}, "
        f"FP={total_fp}, FN={total_eps-total_tp}, précision={total_tp/total_alerts if total_alerts else 0:.3f}, "
        f"rappel={total_tp/total_eps if total_eps else 0:.3f}, FP/min={total_fp/total_minutes if total_minutes else 0:.3f}"
    )
    print(f"Épisodes: {Path(args.episodes_output).resolve()}")
    print(f"Événements: {Path(args.events_output).resolve()}")
    print(f"Métriques: {Path(args.metrics_output).resolve()}")


if __name__ == "__main__":
    main()
