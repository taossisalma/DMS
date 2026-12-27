"""Compare des variantes à un seul paramètre sur annotations_eval.csv uniquement."""
import argparse
import csv
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import DMS_CONFIG, FACE_MODEL, RESULTS_DIR, ROOT
from src.evaluation import match_alerts_detailed
from src.fatigue import FatigueScorer
from src.features_mediapipe import MPExtractor
from scripts.evaluate_annotated_videos import _read_annotations
from scripts.tune_thresholds import extract_video, WINDOWS


VARIANTS = [
    ("baseline", None, None),
    ("eye_hold_0.70", "eye_closed_hold_seconds", 0.70),
    ("eye_hold_0.65", "eye_closed_hold_seconds", 0.65),
    ("eye_hold_0.50", "eye_closed_hold_seconds", 0.50),
    ("perclos_window_10", "perclos_window_seconds", 10.0),
    ("yawn_hold_0.50", "yawn_hold_seconds", 0.50),
    ("yawn_score_max_50", "yawn_score_max", 50.0),
]


def _metric(alerts, episodes, delay):
    pairs = match_alerts_detailed(alerts, episodes, delay)
    tp = len(pairs)
    fp = len(alerts) - tp
    fn = len(episodes) - tp
    precision = tp / len(alerts) if alerts else 0.0
    recall = tp / len(episodes) if episodes else 0.0
    return {
        "alerts": len(alerts), "tp": tp, "fp": fp, "fn": fn,
        "precision": precision, "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
        "delays": [p[2] for p in pairs],
    }


def score_video(video, config, max_delay):
    window = float(config["perclos_window_seconds"])
    if window not in video["perclos"]:
        raise ValueError(f"Fenêtre PERCLOS non extraite : {window}")
    calibration = video["calibration"]
    scorer = FatigueScorer(
        mar_yawn_threshold=calibration.mar_yawn_threshold,
        ear_closed_threshold=calibration.ear_closed_threshold,
        pose_deviation_degrees=config["pose_deviation_degrees"],
        yawn_hold_seconds=config["yawn_hold_seconds"],
        eye_closed_hold_seconds=config["eye_closed_hold_seconds"],
        pose_hold_seconds=config["pose_hold_seconds"],
        event_window_seconds=config["event_window_seconds"],
        warning_threshold=config["warning_threshold"],
        high_threshold=config["high_threshold"],
        eye_score_max=config["eye_score_max"],
        yawn_score_max=config["yawn_score_max"],
        pose_score_max=config["pose_score_max"],
    )
    high_times, warning_times, yawn_times = [], [], []
    prev_high = prev_warning = prev_yawn = False
    for raw, (perclos, coverage) in zip(video["raw"], video["perclos"][window]):
        _, level = scorer.update(
            perclos, coverage, raw["mar"], raw["pose"], raw["t"], raw["ear"]
        )
        high = level == "high"
        warning = level in {"warning", "high"}
        if high and not prev_high:
            high_times.append(raw["t"])
        if warning and not prev_warning:
            warning_times.append(raw["t"])
        if scorer.yawn_recorded and not prev_yawn:
            yawn_times.append(raw["t"])
        prev_high, prev_warning, prev_yawn = high, warning, scorer.yawn_recorded

    high_metric = _metric(high_times, video["episodes"], max_delay)
    warning_metric = _metric(warning_times, video["episodes"], max_delay)
    yawn_episodes = video["episodes"] if "Yawning" in video["path"].parts else []
    yawn_metric = (
        _metric(yawn_times, yawn_episodes, max_delay)
        if yawn_episodes
        else {"alerts": 0, "tp": 0, "fp": 0, "fn": 0, "precision": 0.0,
              "recall": 0.0, "f1": 0.0, "delays": []}
    )
    minutes = (video["duration_s"] - DMS_CONFIG["calibration_seconds"]) / 60.0
    return {
        "high": high_metric, "warning": warning_metric, "yawn": yawn_metric,
        "minutes": minutes, "high_times": high_times,
        "warning_times": warning_times, "yawn_times": yawn_times,
    }


def aggregate(candidate, results, videos):
    records = []
    for name, metric_key in (("high", "high"), ("warning", "warning"), ("yawn_event", "yawn")):
        alerts = sum(r[metric_key]["alerts"] for r in results)
        tp = sum(r[metric_key]["tp"] for r in results)
        fp = sum(r[metric_key]["fp"] for r in results)
        fn = sum(r[metric_key]["fn"] for r in results)
        delays = [d for r in results for d in r[metric_key]["delays"]]
        episodes = sum(len(v["episodes"]) for v in videos) if metric_key != "yawn" else sum(
            len(v["episodes"]) for v in videos if "Yawning" in v["path"].parts
        )
        minutes = sum(r["minutes"] for r in results)
        precision = tp / alerts if alerts else 0.0
        recall = tp / episodes if episodes else 0.0
        records.append({
            "candidate": candidate["name"], "changed_parameter": candidate["parameter"] or "none",
            "candidate_value": candidate["value"] if candidate["value"] is not None else "",
            "metric": name, "episodes": episodes, "alerts_or_events": alerts,
            "tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall,
            "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
            "false_alerts_per_min": fp / minutes if minutes and metric_key != "yawn" else "",
            "mean_delay_s": sum(delays) / len(delays) if delays else "",
        })
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", default=str(ROOT / "data" / "annotations_eval.csv"))
    parser.add_argument("--max-alert-delay", type=float, default=DMS_CONFIG["max_alert_delay_seconds"])
    parser.add_argument("--summary-output", default=str(RESULTS_DIR / "controlled_parameter_experiments.csv"))
    parser.add_argument("--video-output", default=str(RESULTS_DIR / "controlled_parameter_experiments_by_video.csv"))
    args = parser.parse_args()
    ann = Path(args.annotations)
    if not ann.is_absolute():
        ann = ROOT / ann
    grouped = _read_annotations(ann.resolve())
    if not FACE_MODEL.is_file():
        raise SystemExit(f"Modèle MediaPipe absent : {FACE_MODEL}")
    perclos_windows = {float(DMS_CONFIG["perclos_window_seconds"]), 10.0}
    if not perclos_windows.issubset(set(WINDOWS)):
        raise ValueError("Une fenêtre candidate n'est pas présente dans l'extraction partagée.")

    extractor = MPExtractor(FACE_MODEL)
    videos = []
    try:
        for i, (path, episodes) in enumerate(sorted(grouped.items()), 1):
            print(f"Extraction unique [{i}/{len(grouped)}] {path.relative_to(ROOT)}", flush=True)
            videos.append(extract_video(path, episodes, extractor))
    finally:
        extractor.close()

    summary_rows, video_rows = [], []
    for name, parameter, value in VARIANTS:
        config = dict(DMS_CONFIG)
        if parameter:
            config[parameter] = value
        candidate = {"name": name, "parameter": parameter, "value": value}
        print(f"Calcul des événements : {name}", flush=True)
        results = [score_video(video, config, args.max_alert_delay) for video in videos]
        summary_rows.extend(aggregate(candidate, results, videos))
        for video, result in zip(videos, results):
            for metric_key, metric_name in (("high", "high"), ("warning", "warning"), ("yawn", "yawn_event")):
                m = result[metric_key]
                video_rows.append({
                    "candidate": name, "changed_parameter": parameter or "none",
                    "candidate_value": value if value is not None else "",
                    "video": video["path"].relative_to(ROOT).as_posix(),
                    "metric": metric_name, "episodes": len(video["episodes"]) if metric_key != "yawn" else (
                        len(video["episodes"]) if "Yawning" in video["path"].parts else 0
                    ),
                    "alerts_or_events": m["alerts"], "tp": m["tp"], "fp": m["fp"], "fn": m["fn"],
                    "precision": m["precision"], "recall": m["recall"], "f1": m["f1"],
                    "mean_delay_s": sum(m["delays"]) / len(m["delays"]) if m["delays"] else "",
                })

    for out, rows in ((Path(args.summary_output).resolve(), summary_rows), (Path(args.video_output).resolve(), video_rows)):
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"Résultats : {out}")


if __name__ == "__main__":
    main()
