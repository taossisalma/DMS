"""Réglage reproductible des seuils sur data/annotations_eval.csv uniquement."""
import argparse
import csv
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.calibration import calibrate_driver
from src.config import DMS_CONFIG, DMS_CONFIG_PATH, FACE_MODEL, RESULTS_DIR, ROOT
from src.evaluation import match_alerts_detailed
from src.fatigue import FatigueScorer
from src.features_mediapipe import MPExtractor
from src.temporal import PerclosTracker
from src.video_enhancement import prepare_frame

WINDOWS = [10.0, 20.0, 30.0, 45.0, 60.0]
SPACE = {
    "warning_threshold": [20, 25, 30, 35, 40],
    "high_threshold": [40, 45, 50, 55, 60, 65, 70],
    "eye_closed_hold_seconds": [0.5, 0.75, 1.0, 1.25, 1.5],
    "yawn_hold_seconds": [0.75, 1.0, 1.25, 1.5, 1.75, 2.0],
    "pose_hold_seconds": [1.0, 1.5, 2.0, 2.5, 3.0],
    "pose_deviation_degrees": [10, 15, 20, 25, 30],
    "eye_score_max": [40, 50, 60, 70, 80],
    "yawn_score_max": [20, 25, 35, 45, 55],
    "pose_score_max": [10, 15, 20, 25, 30],
    "perclos_window_seconds": WINDOWS,
}


def read_annotations(path):
    grouped = defaultdict(list)
    with path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            video = Path(row["video"])
            if not video.is_absolute():
                video = ROOT / video
            start = (row.get("episode_start_s") or "").strip()
            end = (row.get("episode_end_s") or "").strip()
            if start and end:
                grouped[video.resolve()].append((float(start), float(end)))
            else:
                grouped[video.resolve()]
    return grouped


def angle_delta(value, reference):
    return (float(value) - float(reference) + 180.0) % 360.0 - 180.0


def extract_video(path, episodes, extractor):
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise RuntimeError(f"Impossible d'ouvrir {path}")
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        if not math.isfinite(fps) or fps <= 0:
            raise RuntimeError(f"FPS invalide : {path}")
        calibration_samples = []
        calibration = None
        total_frames = 0
        raw = []
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            timestamp = total_frames / fps
            total_frames += 1
            points, indicators = extractor.extract_with_landmarks(prepare_frame(frame, False))
            if calibration is None and timestamp < DMS_CONFIG["calibration_seconds"]:
                if indicators is not None and all(math.isfinite(float(v)) for v in indicators):
                    calibration_samples.append(indicators)
                continue
            if calibration is None:
                calibration = calibrate_driver(
                    calibration_samples, DMS_CONFIG["min_calibration_samples"]
                )
            ear = float(indicators[0]) if points is not None and indicators is not None else None
            mar = float(indicators[1]) if points is not None and indicators is not None else None
            pose = None
            if points is not None and indicators is not None:
                pose = tuple(angle_delta(v, ref) for v, ref in zip(
                    indicators[2:5],
                    (calibration.neutral_pitch, calibration.neutral_yaw, calibration.neutral_roll),
                ))
                if not all(math.isfinite(v) for v in pose):
                    pose = None
            raw.append({"t": timestamp, "ear": ear, "mar": mar, "pose": pose})
        if calibration is None:
            calibration = calibrate_driver(
                calibration_samples, DMS_CONFIG["min_calibration_samples"]
            )
        perclos = {}
        for window in WINDOWS:
            tracker = PerclosTracker(window, calibration.ear_closed_threshold)
            perclos[window] = [tracker.update(r["ear"], r["t"]) for r in raw]
        return {"path": path, "episodes": episodes, "fps": fps,
                "calibration": calibration, "raw": raw, "perclos": perclos,
                "duration_s": total_frames / fps}
    finally:
        cap.release()


def score_candidate(video, config):
    tracker_values = video["perclos"][float(config["perclos_window_seconds"])]
    c = video["calibration"]
    scorer = FatigueScorer(
        mar_yawn_threshold=c.mar_yawn_threshold,
        ear_closed_threshold=c.ear_closed_threshold,
        pose_deviation_degrees=config["pose_deviation_degrees"],
        yawn_hold_seconds=config["yawn_hold_seconds"],
        eye_closed_hold_seconds=config["eye_closed_hold_seconds"],
        pose_hold_seconds=config["pose_hold_seconds"],
        event_window_seconds=DMS_CONFIG["event_window_seconds"],
        warning_threshold=config["warning_threshold"],
        high_threshold=config["high_threshold"],
        eye_score_max=config["eye_score_max"],
        yawn_score_max=config["yawn_score_max"],
        pose_score_max=config["pose_score_max"],
    )
    alert_times = []
    previous_high = False
    for raw, (perclos, coverage) in zip(video["raw"], tracker_values):
        _, level = scorer.update(perclos, coverage, raw["mar"], raw["pose"], raw["t"], raw["ear"])
        high = level == "high"
        if high and not previous_high:
            alert_times.append(raw["t"])
        previous_high = high
    pairs = match_alerts_detailed(alert_times, video["episodes"], DMS_CONFIG["max_alert_delay_seconds"])
    fp = len(alert_times) - len(pairs)
    return len(alert_times), len(pairs), fp, [p[2] for p in pairs]


def candidate_configs(count, seed):
    rng = random.Random(seed)
    candidates = [dict(DMS_CONFIG)]
    keys = list(SPACE)
    seen = {tuple(candidates[0][k] for k in keys)}
    while len(candidates) < count:
        candidate = {key: rng.choice(SPACE[key]) for key in keys}
        if candidate["high_threshold"] <= candidate["warning_threshold"]:
            continue
        signature = tuple(candidate[k] for k in keys)
        if signature in seen:
            continue
        seen.add(signature)
        candidates.append(candidate)
    return candidates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", default=str(ROOT / "data" / "annotations_eval.csv"))
    parser.add_argument("--candidates", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    ann = Path(args.annotations)
    if not ann.is_absolute():
        ann = ROOT / ann
    grouped = read_annotations(ann.resolve())
    if not FACE_MODEL.is_file():
        raise SystemExit(f"Modèle MediaPipe absent : {FACE_MODEL}")

    extractor = MPExtractor(FACE_MODEL)
    videos = []
    try:
        for i, (path, episodes) in enumerate(sorted(grouped.items()), 1):
            print(f"Extraction réglage [{i}/{len(grouped)}] {path.relative_to(ROOT)}", flush=True)
            videos.append(extract_video(path, episodes, extractor))
    finally:
        extractor.close()

    configs = candidate_configs(args.candidates, args.seed)
    total_episodes = sum(len(v["episodes"]) for v in videos)
    total_minutes = sum((v["duration_s"] - DMS_CONFIG["calibration_seconds"]) / 60.0 for v in videos)
    results = []
    for index, config in enumerate(configs, 1):
        alerts = tp = fp = 0
        delays = []
        for video in videos:
            a, t, f, d = score_candidate(video, config)
            alerts += a; tp += t; fp += f; delays.extend(d)
        far = fp / total_minutes if total_minutes else 0.0
        results.append({
            "candidate_id": index,
            **{key: config[key] for key in SPACE},
            "episodes": total_episodes, "alerts": alerts, "true_positives": tp,
            "false_alerts": fp, "missed_episodes": total_episodes - tp,
            "precision": tp / alerts if alerts else 0.0,
            "recall": tp / total_episodes if total_episodes else 0.0,
            "mean_delay_s": sum(delays) / len(delays) if delays else "",
            "false_alerts_per_min": far,
            "recall_ge_0_8": tp / total_episodes >= 0.8 if total_episodes else False,
            "false_alerts_le_1_per_min": far <= 1.0,
        })
    feasible = [r for r in results if r["false_alerts_le_1_per_min"]]
    if feasible:
        best = max(feasible, key=lambda r: (r["recall"], r["precision"], -r["mean_delay_s"] if r["mean_delay_s"] != "" else -999))
    else:
        best = max(results, key=lambda r: (-r["false_alerts_per_min"], r["recall"], r["precision"]))

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    grid_path = RESULTS_DIR / "tuning_reglage.csv"
    with grid_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader(); writer.writerows(results)
    config_data = json.loads(DMS_CONFIG_PATH.read_text(encoding="utf-8"))
    for key in SPACE:
        config_data[key] = best[key]
    DMS_CONFIG_PATH.write_text(json.dumps(config_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    report = [
        "# Réglage des seuils — vidéos de réglage uniquement", "",
        f"Source unique : `{ann.relative_to(ROOT).as_posix()}` ({len(videos)} vidéos, {total_episodes} épisodes).",
        f"Recherche reproductible : {len(results)} configurations, graine {args.seed}. Les vidéos exclues de ce CSV n'ont pas été lues.",
        "Critère de sélection : rappel maximal parmi les configurations avec ≤1 fausse alerte/minute; départage par précision puis délai moyen.",
        "Aucun résultat de test n'est calculé ici.", "",
        "## Configuration retenue", "",
        f"- Rappel réglage : {best['recall']:.1%} ({best['true_positives']}/{best['episodes']})",
        f"- Précision réglage : {best['precision']:.1%}",
        f"- Fausses alertes/min : {best['false_alerts_per_min']:.3f}",
        f"- Délai moyen : {best['mean_delay_s'] if best['mean_delay_s'] != '' else 'n/a'} s", "",
        "Les résultats sont en échantillon de réglage, pas une validation indépendante. L'identité des personnes reste à vérifier avant d'interpréter un test comme un split par sujet.",
        "Configuration écrite dans `config/dms_thresholds.json`; grille complète dans `results/tuning_reglage.csv`.", "",
        "| Paramètre | Valeur retenue |", "|---|---:|",
    ]
    for key in SPACE:
        report.append(f"| {key} | {best[key]} |")
    report_path = RESULTS_DIR / "tuning_reglage.md"
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"Choix: rappel={best['recall']:.3f}, précision={best['precision']:.3f}, FP/min={best['false_alerts_per_min']:.3f}")
    print(f"Configuration: {DMS_CONFIG_PATH}\nGrille: {grid_path}\nRapport: {report_path}")


if __name__ == "__main__":
    main()
