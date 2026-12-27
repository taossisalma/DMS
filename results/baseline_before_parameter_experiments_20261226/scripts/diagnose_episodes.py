"""Mesure des indicateurs par épisode sur les seules vidéos d'annotations_eval.csv."""
import argparse
import csv
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.calibration import calibrate_driver
from src.config import DMS_CONFIG, FACE_MODEL, RESULTS_DIR, ROOT
from src.evaluation import match_alerts_detailed
from src.fatigue import FatigueScorer
from src.features_mediapipe import MPExtractor
from src.temporal import PerclosTracker
from src.video_enhancement import prepare_frame


def read_annotations(path):
    grouped = defaultdict(list)
    with path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            video = (row.get("video") or "").strip()
            if not video:
                raise ValueError("Chemin vidéo vide dans le CSV.")
            p = Path(video)
            if not p.is_absolute():
                p = ROOT / p
            start = (row.get("episode_start_s") or "").strip()
            end = (row.get("episode_end_s") or "").strip()
            if not start and not end:
                grouped[p.resolve()]
                continue
            if not start or not end:
                raise ValueError(f"Début/fin incomplet : {video}")
            grouped[p.resolve()].append((float(start), float(end)))
    if not grouped:
        raise ValueError("Aucune vidéo dans le CSV.")
    return grouped


def angle_delta(value, reference):
    return (float(value) - float(reference) + 180.0) % 360.0 - 180.0


def analyze_video(path, episodes, extractor, max_delay):
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise RuntimeError(f"Impossible d'ouvrir {path}")
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        if not math.isfinite(fps) or fps <= 0:
            raise RuntimeError(f"FPS invalide : {path}")

        calibration_samples = []
        calibration = None
        tracker = scorer = None
        total_frames = 0
        alert_high = []
        prior_high = False
        samples = []

        while True:
            ok, frame = cap.read()
            if not ok:
                break
            timestamp = total_frames / fps
            total_frames += 1
            frame = prepare_frame(frame, False)
            points, indicators = extractor.extract_with_landmarks(frame)

            if calibration is None and timestamp < DMS_CONFIG["calibration_seconds"]:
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
            ear = float(indicators[0]) if face and math.isfinite(float(indicators[0])) else None
            mar = float(indicators[1]) if face and math.isfinite(float(indicators[1])) else None
            pose = None
            if face:
                pose = tuple(angle_delta(indicators[i], ref) for i, ref in zip(
                    (2, 3, 4),
                    (calibration.neutral_pitch, calibration.neutral_yaw, calibration.neutral_roll),
                ))
                if not all(math.isfinite(v) for v in pose):
                    pose = None

            perclos, coverage = tracker.update(ear, timestamp)
            score, level = scorer.update(perclos, coverage, mar, pose, timestamp, ear)
            high = level == "high"
            if high and not prior_high:
                alert_high.append(timestamp)
            prior_high = high
            samples.append({
                "t": timestamp, "face": bool(face), "ear": ear, "mar": mar,
                "score": score, "high": high,
            })

        if calibration is None:
            calibration = calibrate_driver(
                calibration_samples, DMS_CONFIG["min_calibration_samples"]
            )
        pairs = match_alerts_detailed(alert_high, episodes, max_delay)
        matched_episode_indices = {episode_idx for _, episode_idx, _ in pairs}

        episode_rows = []
        for episode_idx, (start, end) in enumerate(episodes):
            inside = [s for s in samples if start <= s["t"] <= end]
            face_pct = (
                100.0 * sum(s["face"] for s in inside) / len(inside) if inside else ""
            )
            ear_vals = [s["ear"] for s in inside if s["ear"] is not None]
            mar_vals = [s["mar"] for s in inside if s["mar"] is not None]
            score_vals = [s["score"] for s in inside]

            longest_closed_frames = run = 0
            for sample in inside:
                closed = (
                    sample["ear"] is not None
                    and sample["ear"] < calibration.ear_closed_threshold
                )
                run = run + 1 if closed else 0
                longest_closed_frames = max(longest_closed_frames, run)
            longest_closed_s = longest_closed_frames / fps

            active_window = any(
                start <= s["t"] <= end + max_delay and s["high"] for s in samples
            )
            detected_current = episode_idx in matched_episode_indices
            episode_type = "micro-sommeil" if "Microsleep" in path.parts else "bâillement"
            duration = end - start

            cause = ""
            if not detected_current:
                if duration < 1.0:
                    cause = "durée < 1 s"
                elif face_pct != "" and face_pct < 70.0:
                    cause = "visage absent > 30 %"
                elif episode_type == "micro-sommeil" and (
                    not ear_vals or min(ear_vals) >= calibration.ear_closed_threshold
                ):
                    cause = "EAR min toujours au-dessus du seuil"
                elif episode_type == "micro-sommeil" and longest_closed_s < 1.0:
                    cause = "fermeture continue < 1 s"
                else:
                    cause = "autre"

            episode_rows.append({
                "video": path.relative_to(ROOT).as_posix(),
                "episode_start_s": round(start, 3),
                "episode_end_s": round(end, 3),
                "duration_s": round(duration, 3),
                "type": episode_type,
                "detected_current_matching": "oui" if detected_current else "non",
                "detected_high_active_in_start_end_plus_5s": "oui" if active_window else "non",
                "face_detection_during_episode_pct": round(face_pct, 2) if face_pct != "" else "",
                "ear_min_episode": round(min(ear_vals), 5) if ear_vals else "",
                "ear_threshold_calibrated": round(calibration.ear_closed_threshold, 5),
                "mar_max_episode": round(max(mar_vals), 5) if mar_vals else "",
                "score_max_episode": max(score_vals) if score_vals else "",
                "max_continuous_eye_closure_s": round(longest_closed_s, 3),
                "probable_miss_cause": cause,
            })
        return episode_rows
    finally:
        cap.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", default=str(ROOT / "data" / "annotations_eval.csv"))
    parser.add_argument("--output", default=str(RESULTS_DIR / "diagnostic_episodes.csv"))
    parser.add_argument("--summary", default=str(RESULTS_DIR / "diagnostic_episodes_summary.csv"))
    parser.add_argument("--max-alert-delay", type=float, default=DMS_CONFIG["max_alert_delay_seconds"])
    args = parser.parse_args()
    if not FACE_MODEL.is_file():
        raise SystemExit(f"Modèle MediaPipe absent : {FACE_MODEL}")
    ann_path = Path(args.annotations)
    if not ann_path.is_absolute():
        ann_path = ROOT / ann_path
    grouped = read_annotations(ann_path.resolve())

    extractor = MPExtractor(FACE_MODEL)
    rows = []
    try:
        for i, (video, episodes) in enumerate(sorted(grouped.items()), 1):
            print(f"[{i}/{len(grouped)}] {video.relative_to(ROOT)}", flush=True)
            rows.extend(analyze_video(video, episodes, extractor, args.max_alert_delay))
    finally:
        extractor.close()

    output_path = Path(args.output)
    summary_path = Path(args.summary)
    if not output_path.is_absolute():
        output_path = ROOT / output_path
    if not summary_path.is_absolute():
        summary_path = ROOT / summary_path
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "video", "episode_start_s", "episode_end_s", "duration_s", "type",
        "detected_current_matching", "detected_high_active_in_start_end_plus_5s",
        "face_detection_during_episode_pct", "ear_min_episode", "ear_threshold_calibrated",
        "mar_max_episode", "score_max_episode", "max_continuous_eye_closure_s",
        "probable_miss_cause",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    cause_order = [
        "durée < 1 s", "visage absent > 30 %", "EAR min toujours au-dessus du seuil",
        "fermeture continue < 1 s", "autre",
    ]
    counts = Counter(r["probable_miss_cause"] for r in rows if r["probable_miss_cause"])
    with summary_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["probable_miss_cause", "missed_episode_count"])
        writer.writeheader()
        for cause in cause_order:
            writer.writerow({"probable_miss_cause": cause, "missed_episode_count": counts[cause]})
    print(f"Épisodes diagnostiqués={len(rows)}; manqués selon matching actuel={sum(bool(r['probable_miss_cause']) for r in rows)}")
    print(f"Détails: {output_path}\nRésumé causes: {summary_path}")


if __name__ == "__main__":
    main()
