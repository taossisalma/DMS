"""Évalue les événements détectés sur les vidéos classées DSM_Dataset-HDTV720.

Les labels Yawning/Microsleep sont des labels de dossier, pas des annotations
temporelles. Les métriques sont donc des taux de présence d'au moins un événement.
"""
import argparse
import csv
import math
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.calibration import calibrate_driver
from src.config import DMS_CONFIG, FACE_MODEL, RESULTS_DIR, ROOT
from src.fatigue import FatigueScorer
from src.features_mediapipe import MPExtractor
from src.temporal import PerclosTracker

CALIBRATION_SECONDS = DMS_CONFIG["calibration_seconds"]
MIN_CALIBRATION_SAMPLES = DMS_CONFIG["min_calibration_samples"]
PERCLOS_WINDOW_SECONDS = 60.0


def _angle_delta(value, reference):
    return (float(value) - float(reference) + 180.0) % 360.0 - 180.0


def evaluate_video(path, category, sex, extractor, eval_stride=1):
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise RuntimeError(f"Impossible d'ouvrir {path}")
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        if not math.isfinite(fps) or fps <= 0:
            raise RuntimeError(f"FPS invalide pour {path}")
        samples = []
        calibration_fully_visible = True
        total_frames = 0
        calibration_frames = 0
        valid_calibration = 0
        calibration = None
        tracker = scorer = None
        yawn_start = eye_start = pose_start = None
        yawn_events = eye_events = pose_events = 0
        evaluation_frames = face_detected_frames = 0
        ears, mars = [], []
        max_level = "normal"
        max_score = 0.0

        while True:
            ok, frame = cap.read()
            if not ok:
                break
            timestamp = total_frames / fps
            total_frames += 1
            # Calibration always uses every frame. During evaluation, regular
            # temporal subsampling keeps the event timers in seconds.
            if timestamp >= CALIBRATION_SECONDS and (total_frames - 1) % eval_stride:
                continue
            points, values = extractor.extract_with_landmarks(frame)
            if timestamp < CALIBRATION_SECONDS:
                calibration_frames += 1
                if points is None or values is None:
                    calibration_fully_visible = False
                elif all(math.isfinite(float(v)) for v in values):
                    samples.append(values)
                    valid_calibration += 1
                continue

            if calibration is None:
                calibration = calibrate_driver(samples, MIN_CALIBRATION_SAMPLES)
                tracker = PerclosTracker(PERCLOS_WINDOW_SECONDS, calibration.ear_closed_threshold)
                scorer = FatigueScorer(
                    mar_yawn_threshold=calibration.mar_yawn_threshold,
                    ear_closed_threshold=calibration.ear_closed_threshold,
                    pose_deviation_degrees=calibration.pose_deviation_degrees,
                )

            evaluation_frames += 1
            if values is not None and all(math.isfinite(float(v)) for v in values):
                face_detected_frames += 1
                ears.append(float(values[0]))
                mars.append(float(values[1]))

            ear = float(values[0]) if values is not None else None
            mar = float(values[1]) if values is not None else None
            pose = None
            if values is not None:
                pose = tuple(_angle_delta(values[i], ref) for i, ref in zip(
                    (2, 3, 4), (calibration.neutral_pitch, calibration.neutral_yaw, calibration.neutral_roll)
                ))
                if not all(math.isfinite(v) for v in pose):
                    pose = None

            perclos, coverage = tracker.update(ear, timestamp)
            score, level = scorer.update(perclos, coverage, mar, pose, timestamp, ear)
            if score > max_score:
                max_score, max_level = score, level
            elif level == "high":
                max_level = "high"
            elif level == "warning" and max_level == "normal":
                max_level = "warning"

            is_yawning = mar is not None and math.isfinite(mar) and mar >= calibration.mar_yawn_threshold
            if is_yawning:
                if yawn_start is None:
                    yawn_start = timestamp
                # Count once per continuous MAR event.
                if timestamp - yawn_start >= scorer.yawn_hold_seconds and yawn_start >= 0:
                    yawn_events += 1
                    yawn_start = -1.0
            else:
                yawn_start = None

            is_closed = ear is not None and math.isfinite(ear) and ear < calibration.ear_closed_threshold
            if is_closed:
                if eye_start is None:
                    eye_start = timestamp
                if eye_start >= 0 and timestamp - eye_start >= scorer.eye_closed_hold_seconds:
                    eye_events += 1
                    eye_start = -1.0
            else:
                eye_start = None

            is_tilted = pose is not None and max(abs(v) for v in pose) > calibration.pose_deviation_degrees
            if is_tilted:
                if pose_start is None:
                    pose_start = timestamp
                if pose_start >= 0 and timestamp - pose_start >= scorer.pose_hold_seconds:
                    pose_events += 1
                    pose_start = -1.0
            else:
                pose_start = None

        if calibration is None:
            calibration = calibrate_driver(samples, MIN_CALIBRATION_SAMPLES)
        return {
            "video": path.relative_to(ROOT).as_posix(), "category": category, "sex": sex,
            "duration_s": round(total_frames / fps, 3), "fps_source": round(fps, 3),
            "evaluation_stride": eval_stride,
            "calibration_s": CALIBRATION_SECONDS, "calibration_valid_frames": valid_calibration,
            "calibration_face_detection_rate": round(valid_calibration / calibration_frames, 4) if calibration_frames else 0.0,
            "face_missing_during_calibration": not calibration_fully_visible,
            "evaluation_frames": evaluation_frames,
            "face_detected_frames": face_detected_frames,
            "face_detection_rate_pct": round(100.0 * face_detected_frames / evaluation_frames, 2) if evaluation_frames else 0.0,
            "ear_min": min(ears) if ears else "", "ear_max": max(ears) if ears else "",
            "mar_min": min(mars) if mars else "", "mar_max": max(mars) if mars else "",
            "yawn_events": yawn_events, "eye_closure_events": eye_events,
            "sustained_head_pose_events": pose_events, "max_score": max_score,
            "max_level": max_level,
            "category_detected": int(yawn_events > 0 if category == "Yawning" else eye_events > 0),
        }
    finally:
        cap.release()


def _wilson(successes, total, z=1.959963984540054):
    if total == 0:
        return 0.0, 0.0
    p = successes / total
    denominator = 1.0 + z*z/total
    center = (p + z*z/(2*total)) / denominator
    half = z * math.sqrt(p*(1-p)/total + z*z/(4*total*total)) / denominator
    return max(0.0, center-half), min(1.0, center+half)


def _write_markdown(rows, output, eval_stride=1):
    lines = ["# Évaluation vidéo DSM_Dataset-HDTV720", "",
             f"Calibration : les {CALIBRATION_SECONDS:g} premières secondes de chaque vidéo, au moins {MIN_CALIBRATION_SAMPLES} mesures valides.",
             f"Cadence d'échantillonnage : une image sur {eval_stride} après calibration; ce n'est pas le débit d'inférence mesuré. Les événements sont chronométrés en secondes vidéo.",
             "Seuils inchangés : bâillement confirmé après 1,5 s, fermeture des yeux après 1 s, pose maintenue après 2 s.",
             "Les autres types d'événements sont rapportés sans les compter comme faux positifs.", ""]
    lines += ["| Catégorie | Sexe | Vidéos | Détectées | Taux | IC Wilson 95 % | Événement cible |",
              "|---|---|---:|---:|---:|---:|---|"]
    for cat in ("Yawning", "Microsleep"):
        for sex in ("Tous", "Female", "Male"):
            group = [r for r in rows if r.get("category") == cat and not r.get("error")
                     and (sex == "Tous" or r.get("sex") == sex)]
            if group:
                detected = sum(int(r["category_detected"]) for r in group)
                low, high = _wilson(detected, len(group))
                target = "bâillement" if cat == "Yawning" else "fermeture des yeux"
                lines.append(f"| {cat} | {sex} | {len(group)} | {detected} | {detected/len(group):.1%} | [{low:.1%}, {high:.1%}] | {target} |")

    missed = [r for r in rows if not r.get("error") and not int(r.get("category_detected", 0))]
    lines += ["", "## Vidéos manquées", ""]
    lines += [f"- `{r['video']}` ({r['category']}, {r['sex']})" for r in missed] or ["Aucune."]

    lines += ["", "## Événements des autres types par vidéo", "",
              "| Vidéo | Catégorie | Bâillements | Fermetures des yeux | Poses maintenues |", "|---|---|---:|---:|---:|"]
    for r in rows:
        if not r.get("error"):
            other_yawns = int(r.get("yawn_events", 0)) if r["category"] == "Microsleep" else 0
            other_closures = int(r.get("eye_closure_events", 0)) if r["category"] == "Yawning" else 0
            other_poses = int(r.get("sustained_head_pose_events", 0))
            lines.append(f"| `{r['video']}` | {r['category']} | {other_yawns} | {other_closures} | {other_poses} |")

    incomplete = [r for r in rows if not r.get("error") and r.get("face_missing_during_calibration")]
    lines += ["", "## Taux dans les vidéos avec calibration incomplète", "",
              f"Incomplète signifie qu'au moins une image des {CALIBRATION_SECONDS:g} premières secondes n'a pas fourni de landmarks valides.",
              "| Catégorie | Vidéos | Détectées | Taux | IC Wilson 95 % |", "|---|---:|---:|---:|---:|"]
    for cat in ("Yawning", "Microsleep"):
        group = [r for r in incomplete if r["category"] == cat]
        if group:
            detected = sum(int(r["category_detected"]) for r in group)
            low, high = _wilson(detected, len(group))
            lines.append(f"| {cat} | {len(group)} | {detected} | {detected/len(group):.1%} | [{low:.1%}, {high:.1%}] |")

    lines += ["", "## Diagnostics des vidéos manquées", "",
              "EAR/MAR min–max sont calculés sur les images échantillonnées après calibration où le visage a été détecté.",
              "| Vidéo | Visage détecté après calibration | EAR min–max | MAR min–max | Visage visible pendant toute la calibration |",
              "|---|---:|---:|---:|---|"]
    for r in missed:
        ear_range = f"{float(r['ear_min']):.4f}–{float(r['ear_max']):.4f}" if r.get("ear_min") != "" else "n/d"
        mar_range = f"{float(r['mar_min']):.4f}–{float(r['mar_max']):.4f}" if r.get("mar_min") != "" else "n/d"
        visible = "oui" if not r.get("face_missing_during_calibration") else "non (≥1 image manquante)"
        lines.append(f"| `{r['video']}` | {r.get('face_detection_rate_pct', 'n/d')}% | {ear_range} | {mar_range} | {visible} |")

    lines += ["", f"## Images sans visage détecté durant la calibration ({CALIBRATION_SECONDS:g} premières secondes)", "",
              "Le drapeau signifie qu'au moins une image de calibration n'a pas fourni de landmarks valides.", ""]
    absent = [r for r in rows if not r.get("error") and r.get("face_missing_during_calibration")]
    lines += [f"- `{r['video']}` — {r['calibration_valid_frames']}/{round(r['calibration_s'] * r['fps_source'])} images valides ({r['calibration_face_detection_rate']:.1%})" for r in absent] or ["Aucune vidéo signalée."]

    lines += ["", "## Limites", "",
              "Cette évaluation ne mesure ni le délai ni les fausses alertes par minute et ne remplace pas l'évaluation par épisodes annotés.",
              "Les étiquettes viennent du nom du dossier, pas d'une annotation humaine : elles ne constituent pas une vérité terrain temporelle.",
              f"La durée de calibration de {CALIBRATION_SECONDS:g} s est exclue de l'analyse. Aucun seuil n'a été réglé.",
              "Les dossiers Male/Female sont des catégories de corpus, pas des identifiants de personne. Les identifiants P… sont des noms de fichiers, pas des sujets; ils ne permettent pas un split réglage/test par personne.",
              "Quand un registre fiable des personnes sera disponible, une répartition reproductible recommandée est 80 % réglage / 20 % test par personne, graine fixe 42; toutes les vidéos d'une personne restent dans un seul groupe.", ""]
    output.write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default=str(ROOT / "DSM_Dataset-HDTV720"))
    parser.add_argument("--csv", default=str(RESULTS_DIR / "video_level.csv"))
    parser.add_argument("--report", default=str(RESULTS_DIR / "video_level.md"))
    parser.add_argument("--start-index", type=int, default=0)
    parser.add_argument("--end-index", type=int, default=0, help="exclusive; 0 means all remaining videos")
    parser.add_argument("--eval-stride", type=int, default=1,
                        help="process one of every N frames after calibration (default: 1)")
    parser.add_argument("--diagnose-missed", action="store_true",
                        help="reprocess only misses in the existing --csv and merge diagnostics")
    args = parser.parse_args()
    if not FACE_MODEL.is_file():
        raise SystemExit(f"Modèle MediaPipe absent : {FACE_MODEL}")
    dataset = Path(args.dataset).expanduser().resolve()
    videos = sorted((p, p.parents[2].name, p.parents[1].name)
                    for p in dataset.rglob("*.mp4")
                    if len(p.relative_to(dataset).parts) >= 4
                    and p.relative_to(dataset).parts[0] in {"Yawning", "Microsleep"})
    old_rows = None
    if args.diagnose_missed:
        csv_in = Path(args.csv)
        if not csv_in.is_absolute():
            csv_in = ROOT / csv_in
        with csv_in.open(newline="", encoding="utf-8-sig") as f:
            old_rows = list(csv.DictReader(f))
        missed_paths = {r["video"] for r in old_rows if not int(r.get("category_detected", 0))}
        videos = [v for v in videos if v[0].relative_to(ROOT).as_posix() in missed_paths]
    end_index = args.end_index or len(videos)
    if args.start_index < 0 or end_index < args.start_index or end_index > len(videos):
        parser.error("indices de plage invalides")
    if args.eval_stride < 1:
        parser.error("--eval-stride doit être >= 1")
    videos = videos[args.start_index:end_index]
    extractor = MPExtractor(FACE_MODEL)
    rows = []
    try:
        for index, (path, category, sex) in enumerate(videos, start=1):
            print(f"[{index}/{len(videos)}] {path.relative_to(ROOT)}", flush=True)
            try:
                rows.append(evaluate_video(path, category, sex, extractor, args.eval_stride))
            except (ValueError, RuntimeError) as exc:
                rows.append({"video": path.relative_to(ROOT).as_posix(), "category": category,
                             "sex": sex, "error": str(exc)})
    finally:
        extractor.close()
    csv_path, md_path = Path(args.csv), Path(args.report)
    for p in (csv_path, md_path):
        if not p.is_absolute():
            p = ROOT / p
    csv_path = csv_path if csv_path.is_absolute() else ROOT / csv_path
    md_path = md_path if md_path.is_absolute() else ROOT / md_path
    if args.diagnose_missed:
        diagnostics = {r["video"]: r for r in rows}
        merged = []
        for row in old_rows:
            path_key = row["video"]
            if path_key in diagnostics:
                row.update(diagnostics[path_key])
            for key in ("category_detected", "yawn_events", "eye_closure_events", "sustained_head_pose_events", "calibration_valid_frames"):
                if row.get(key, "") != "":
                    row[key] = int(float(row[key]))
            for key in ("calibration_s", "fps_source", "duration_s", "max_score", "calibration_face_detection_rate"):
                if row.get(key, "") != "":
                    row[key] = float(row[key])
            if row.get("face_missing_during_calibration", "") != "":
                row["face_missing_during_calibration"] = str(row["face_missing_during_calibration"]).lower() == "true"
            for key in ("evaluation_frames", "face_detected_frames"):
                if row.get(key, "") != "":
                    row[key] = int(float(row[key]))
            for key in ("face_detection_rate_pct", "ear_min", "ear_max", "mar_min", "mar_max"):
                if row.get(key, "") != "":
                    row[key] = float(row[key])
            merged.append(row)
        rows = merged
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    fields = sorted({key for row in rows for key in row})
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader(); writer.writerows(rows)
    _write_markdown(rows, md_path, args.eval_stride)
    print(f"CSV: {csv_path}\nRapport: {md_path}")


if __name__ == "__main__":
    main()
