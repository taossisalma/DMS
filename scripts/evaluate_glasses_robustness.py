"""Evaluate the approved glasses comparison group with fixed DMS thresholds."""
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
from src.config import DMS_CONFIG, FACE_MODEL, ROOT
from src.evaluation import match_alerts_detailed
from src.fatigue import FatigueScorer
from src.features_mediapipe import MPExtractor
from src.temporal import PerclosTracker
from src.video_enhancement import prepare_frame

STUDY_DIR = ROOT / "results" / "robustesse_lunettes"
ANNOTATIONS_PATH = ROOT / "data" / "annotations.csv"
REVIEW_PATH = STUDY_DIR / "conditions_verifiees.csv"
LUMINANCE_PATH = STUDY_DIR / "luminosite_videos.csv"
CALIBRATION_SECONDS = float(DMS_CONFIG["calibration_seconds"])
MIN_CALIBRATION_SAMPLES = int(DMS_CONFIG["min_calibration_samples"])
MAX_ALERT_DELAY = float(DMS_CONFIG["max_alert_delay_seconds"])
PERCLOS_WINDOW_SECONDS = float(DMS_CONFIG["perclos_window_seconds"])
MODES = (False, True)

OUTPUTS = {
    "metrics": STUDY_DIR / "glasses_metrics.csv",
    "excluded": STUDY_DIR / "episodes_exclus_lunettes.csv",
    "proposal": STUDY_DIR / "proposition_robustesse_lunettes.csv",
    "report": STUDY_DIR / "rapport_robustesse_lunettes.md",
}


def _key(value):
    return str(value).replace("\\", "/").strip("./").casefold()


def _read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def _load_study_data():
    review_rows = _read_csv(REVIEW_PATH)
    luminance_rows = _read_csv(LUMINANCE_PATH)
    annotation_rows = _read_csv(ANNOTATIONS_PATH)
    required = {"video", "glasses_verified", "confidence", "lighting_metadata"}
    if not review_rows or not required.issubset(review_rows[0]):
        raise ValueError(f"CSV de revue incomplet : {REVIEW_PATH}")
    if not luminance_rows or not {
        "video", "mean_gray_0_255", "sample_frames"
    }.issubset(luminance_rows[0]):
        raise ValueError(f"CSV de luminosité incomplet : {LUMINANCE_PATH}")
    if not annotation_rows or not {
        "video", "episode_start_s", "episode_end_s"
    }.issubset(annotation_rows[0]):
        raise ValueError(f"CSV d'annotations incomplet : {ANNOTATIONS_PATH}")

    review_by_key = {_key(row["video"]): row for row in review_rows}
    luminance_by_key = {_key(row["video"]): row for row in luminance_rows}
    if len(review_by_key) != len(review_rows) or len(luminance_by_key) != len(luminance_rows):
        raise ValueError("Vidéos dupliquées dans les CSV de revue ou de luminosité.")
    if set(review_by_key) != set(luminance_by_key):
        raise ValueError("Les CSV de revue et de luminosité ne couvrent pas les mêmes vidéos.")

    night_values = [
        float(luminance_by_key[key]["mean_gray_0_255"])
        for key, row in review_by_key.items()
        if row["lighting_metadata"].strip().casefold() == "night"
    ]
    nuit_keys = [
        key for key, row in review_by_key.items()
        if row["lighting_metadata"].strip().casefold() == "nuit"
    ]
    if not night_values or not nuit_keys:
        raise ValueError("Le groupe validé attend des vidéos night et au moins une vidéo nuit.")
    nuit_values = [
        float(luminance_by_key[key]["mean_gray_0_255"])
        for key in nuit_keys
    ]
    outside_range = [
        value for value in nuit_values
        if not min(night_values) <= value <= max(night_values)
    ]
    if outside_range:
        raise ValueError(
            "Une valeur de vidéo nuit ne se trouve plus dans l'étendue mesurée de night."
        )

    selected = {
        key: row for key, row in review_by_key.items()
        if row["lighting_metadata"].strip().casefold() in {"night", "nuit"}
    }
    excluded_lighting = {
        key: row for key, row in review_by_key.items()
        if row["lighting_metadata"].strip().casefold() not in {"night", "nuit"}
    }
    episodes = defaultdict(list)
    videos_seen = set()
    for line, row in enumerate(annotation_rows, start=2):
        video_text = (row["video"] or "").strip()
        if not video_text:
            raise ValueError(f"Chemin vidéo manquant à la ligne {line}.")
        key = _key(video_text)
        if key not in review_by_key:
            raise ValueError(f"Vidéo annotée absente de la revue visuelle : {video_text}")
        videos_seen.add(key)
        start_text = (row["episode_start_s"] or "").strip()
        end_text = (row["episode_end_s"] or "").strip()
        if not start_text and not end_text:
            continue
        if not start_text or not end_text:
            raise ValueError(f"Début ou fin d'épisode manquant à la ligne {line}.")
        start, end = float(start_text), float(end_text)
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
            raise ValueError(f"Intervalle d'épisode invalide à la ligne {line}.")
        episodes[key].append((start, end))

    if videos_seen != set(review_by_key):
        missing = sorted(set(review_by_key).difference(videos_seen))
        raise ValueError(f"Vidéos de revue absentes des annotations : {missing}")

    eligible = {}
    early_excluded = []
    lighting_excluded = []
    for key, review in selected.items():
        video_text = review["video"]
        eligible[key] = []
        for start, end in episodes[key]:
            if start < CALIBRATION_SECONDS:
                early_excluded.append((video_text, start, end))
            else:
                eligible[key].append((start, end))
    for key, review in excluded_lighting.items():
        for start, end in episodes[key]:
            lighting_excluded.append((review["video"], start, end))

    return (
        selected,
        excluded_lighting,
        luminance_by_key,
        eligible,
        early_excluded,
        lighting_excluded,
    )


def _inside_intervals(timestamp, intervals):
    return any(start <= timestamp <= end for start, end in intervals)


def _visible_seconds(intervals, duration):
    return sum(
        max(0.0, min(end, duration) - max(start, CALIBRATION_SECONDS))
        for start, end in intervals
    )


def _score_video(video_text, episodes, ignored_episodes, extractor, night_mode):
    path = (ROOT / video_text).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Vidéo introuvable : {path}")
    capture = cv2.VideoCapture(str(path))
    try:
        if not capture.isOpened():
            raise RuntimeError(f"Impossible d'ouvrir la vidéo : {path}")
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        if not math.isfinite(fps) or fps <= 0:
            raise RuntimeError(f"FPS invalide pour {path}")

        calibration_samples = []
        calibration = None
        tracker = scorer = None
        high_alert_times = []
        warning_alert_times = []
        previous_high = previous_warning = False
        ear_open_samples = []
        frame_index = face_frames = evaluation_frames = valid_calibration = 0
        started_at = time.perf_counter()

        while True:
            ok, frame = capture.read()
            if not ok:
                break
            timestamp = frame_index / fps
            frame_index += 1
            frame = prepare_frame(frame, night_mode)
            points, indicators = extractor.extract_with_landmarks(frame)

            if timestamp < CALIBRATION_SECONDS:
                if indicators is not None and all(
                    math.isfinite(float(value)) for value in indicators
                ):
                    calibration_samples.append(indicators)
                    valid_calibration += 1
                continue

            if calibration is None:
                calibration = calibrate_driver(
                    calibration_samples, MIN_CALIBRATION_SAMPLES
                )
                tracker = PerclosTracker(
                    PERCLOS_WINDOW_SECONDS, calibration.ear_closed_threshold
                )
                scorer = FatigueScorer(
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

            evaluation_frames += 1
            if points is not None:
                face_frames += 1
            ear_value = indicators[0] if points is not None else None
            mar_value = indicators[1] if points is not None else None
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

            if (
                ear_value is not None
                and math.isfinite(float(ear_value))
                and float(ear_value) >= calibration.ear_closed_threshold
                and not _inside_intervals(timestamp, episodes + ignored_episodes)
            ):
                ear_open_samples.append(float(ear_value))

            perclos, coverage = tracker.update(ear_value, timestamp)
            _, level = scorer.update(
                perclos, coverage, mar_value, pose_delta, timestamp, ear_value
            )
            is_high = level == "high"
            is_warning = level in {"warning", "high"}
            if is_high and not previous_high:
                high_alert_times.append(timestamp)
            previous_high = is_high
            if is_warning and not previous_warning:
                warning_alert_times.append(timestamp)
            previous_warning = is_warning

        duration = frame_index / fps
        if duration <= CALIBRATION_SECONDS:
            raise ValueError(f"Vidéo trop courte pour l'évaluation : {path}")
        if calibration is None:
            calibration = calibrate_driver(
                calibration_samples, MIN_CALIBRATION_SAMPLES
            )
        for start, end in episodes + ignored_episodes:
            if end > duration:
                raise ValueError(
                    f"Épisode annoté ({start:.2f}-{end:.2f}s) dépasse la durée "
                    f"({duration:.2f}s) : {path}"
                )

        valid_high_times = [
            timestamp for timestamp in high_alert_times
            if not _inside_intervals(timestamp, ignored_episodes)
        ]
        valid_warning_times = [
            timestamp for timestamp in warning_alert_times
            if not _inside_intervals(timestamp, ignored_episodes)
        ]
        high_pairs = match_alerts_detailed(
            valid_high_times, episodes, MAX_ALERT_DELAY
        )
        warning_pairs = match_alerts_detailed(
            valid_warning_times, episodes, MAX_ALERT_DELAY
        )
        high_delays = [delay for _, _, delay in high_pairs]
        warning_delays = [delay for _, _, delay in warning_pairs]
        exposure_seconds = (
            duration - CALIBRATION_SECONDS
            - _visible_seconds(ignored_episodes, duration)
        )
        elapsed = time.perf_counter() - started_at
        return {
            "row_type": "video",
            "video": video_text,
            "glasses": "",
            "lighting_group": "night+nuit",
            "night_mode": str(night_mode).lower(),
            "episodes_evaluated": len(episodes),
            "high_alerts": len(valid_high_times),
            "true_positives": len(high_pairs),
            "false_alerts": len(valid_high_times) - len(high_pairs),
            "missed_episodes": len(episodes) - len(high_pairs),
            "warning_alerts": len(valid_warning_times),
            "warning_true_positives": len(warning_pairs),
            "warning_false_alerts": len(valid_warning_times) - len(warning_pairs),
            "warning_missed_episodes": len(episodes) - len(warning_pairs),
            "precision": _ratio(len(high_pairs), len(valid_high_times)),
            "recall": _ratio(len(high_pairs), len(episodes)),
            "f1_score": _f1(len(high_pairs), len(valid_high_times), len(episodes)),
            "mean_delay_s": _mean_or_empty(high_delays),
            "median_delay_s": median(high_delays) if high_delays else "",
            "false_alerts_per_min": (
                (len(valid_high_times) - len(high_pairs)) * 60.0 / exposure_seconds
                if exposure_seconds > 0 else ""
            ),
            "face_detection_rate": (
                face_frames / evaluation_frames if evaluation_frames else ""
            ),
            "ear_median_open_calibrated": (
                median(ear_open_samples) if ear_open_samples else ""
            ),
            "fps_processing": frame_index / elapsed if elapsed > 0 else "",
            "processed_frames": frame_index,
            "evaluation_frames": evaluation_frames,
            "face_frames": face_frames,
            "calibration_valid_samples": valid_calibration,
            "ear_open_proxy_frames": len(ear_open_samples),
            "exposure_minutes": exposure_seconds / 60.0,
            "processing_seconds": elapsed,
            "warning_precision": _ratio(len(warning_pairs), len(valid_warning_times)),
            "warning_recall": _ratio(len(warning_pairs), len(episodes)),
            "warning_f1_score": _f1(
                len(warning_pairs), len(valid_warning_times), len(episodes)
            ),
            "_high_delays": high_delays,
            "_warning_delays": warning_delays,
            "_ear_open_samples": ear_open_samples,
        }
    finally:
        capture.release()


def _ratio(numerator, denominator):
    return numerator / denominator if denominator else ""


def _f1(true_positives, alert_count, episode_count):
    denominator = alert_count + episode_count
    return 2 * true_positives / denominator if denominator else ""


def _mean_or_empty(values):
    return sum(values) / len(values) if values else ""


def _aggregate(rows, glasses, night_mode):
    group = [
        row for row in rows
        if row["glasses"] == glasses and row["night_mode"] == str(night_mode).lower()
    ]
    tp = sum(row["true_positives"] for row in group)
    alerts = sum(row["high_alerts"] for row in group)
    episodes = sum(row["episodes_evaluated"] for row in group)
    fp = sum(row["false_alerts"] for row in group)
    delays = [value for row in group for value in row["_high_delays"]]
    warning_tp = sum(row["warning_true_positives"] for row in group)
    warning_alerts = sum(row["warning_alerts"] for row in group)
    warning_delays = [
        value for row in group for value in row["_warning_delays"]
    ]
    face_frames = sum(row["face_frames"] for row in group)
    evaluation_frames = sum(row["evaluation_frames"] for row in group)
    exposure_minutes = sum(row["exposure_minutes"] for row in group)
    processed_frames = sum(row["processed_frames"] for row in group)
    processing_seconds = sum(row["processing_seconds"] for row in group)
    ear_samples = [
        value for row in group for value in row["_ear_open_samples"]
    ]
    return {
        "row_type": "aggregate",
        "video": "ALL",
        "glasses": glasses,
        "lighting_group": "night+nuit",
        "night_mode": str(night_mode).lower(),
        "videos": len(group),
        "episodes_evaluated": episodes,
        "high_alerts": alerts,
        "true_positives": tp,
        "false_alerts": fp,
        "missed_episodes": episodes - tp,
        "warning_alerts": warning_alerts,
        "warning_true_positives": warning_tp,
        "warning_false_alerts": sum(row["warning_false_alerts"] for row in group),
        "warning_missed_episodes": episodes - warning_tp,
        "precision": _ratio(tp, alerts),
        "recall": _ratio(tp, episodes),
        "f1_score": _f1(tp, alerts, episodes),
        "mean_delay_s": _mean_or_empty(delays),
        "median_delay_s": median(delays) if delays else "",
        "false_alerts_per_min": fp / exposure_minutes if exposure_minutes else "",
        "face_detection_rate": (
            face_frames / evaluation_frames if evaluation_frames else ""
        ),
        "ear_median_open_calibrated": median(ear_samples) if ear_samples else "",
        "fps_processing": (
            processed_frames / processing_seconds if processing_seconds else ""
        ),
        "processed_frames": processed_frames,
        "evaluation_frames": evaluation_frames,
        "face_frames": face_frames,
        "calibration_valid_samples": sum(
            row["calibration_valid_samples"] for row in group
        ),
        "ear_open_proxy_frames": len(ear_samples),
        "exposure_minutes": exposure_minutes,
        "processing_seconds": processing_seconds,
        "warning_precision": _ratio(warning_tp, warning_alerts),
        "warning_recall": _ratio(warning_tp, episodes),
        "warning_f1_score": _f1(warning_tp, warning_alerts, episodes),
    }


def _write_csv(path, rows):
    if not rows:
        raise ValueError(f"Aucune ligne à écrire dans {path}")
    fields = list(dict.fromkeys(key for row in rows for key in row if not key.startswith("_")))
    with path.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(
            {key: value for key, value in row.items() if not key.startswith("_")}
            for row in rows
        )


def _write_excluded(path, early, lighting):
    with path.open("x", newline="", encoding="utf-8") as file:
        fields = ["video", "episode_start_s", "episode_end_s", "reason"]
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for video, start, end in early:
            writer.writerow({
                "video": video,
                "episode_start_s": f"{start:.2f}",
                "episode_end_s": f"{end:.2f}",
                "reason": "episode_commence_avant_calibration_3s",
            })
        for video, start, end in lighting:
            writer.writerow({
                "video": video,
                "episode_start_s": f"{start:.2f}",
                "episode_end_s": f"{end:.2f}",
                "reason": "video_hors_groupe_eclairage_faible_non_compare",
            })


def _proposal_rows(
    aggregates, early_excluded, selected, low_video_count, low_episode_count
):
    early_by_glasses = defaultdict(int)
    for video, _, _ in early_excluded:
        early_by_glasses[selected[_key(video)]["glasses_verified"]] += 1
    fields = (
        "glasses", "lighting", "night_mode", "face_detection_rate",
        "ear_median_open_calibrated", "precision", "recall", "f1_score",
        "mean_delay_s", "median_delay_s", "false_alerts_per_min",
        "real_fps", "fps_processing", "videos", "episodes_evaluated",
        "episodes_excluded_calibration", "episodes_excluded_condition", "status",
    )
    rows = []
    for glasses in ("no", "yes"):
        for mode in MODES:
            aggregate = next(
                row for row in aggregates
                if row["glasses"] == glasses
                and row["night_mode"] == str(mode).lower()
            )
            rows.append({
                "glasses": glasses,
                "lighting": "night+nuit",
                "night_mode": str(mode).lower(),
                "face_detection_rate": aggregate["face_detection_rate"],
                "ear_median_open_calibrated": aggregate["ear_median_open_calibrated"],
                "precision": aggregate["precision"],
                "recall": aggregate["recall"],
                "f1_score": aggregate["f1_score"],
                "mean_delay_s": aggregate["mean_delay_s"],
                "median_delay_s": aggregate["median_delay_s"],
                "false_alerts_per_min": aggregate["false_alerts_per_min"],
                "real_fps": "NON_MESURE",
                "fps_processing": aggregate["fps_processing"],
                "videos": aggregate["videos"],
                "episodes_evaluated": aggregate["episodes_evaluated"],
                "episodes_excluded_calibration": early_by_glasses[glasses],
                "episodes_excluded_condition": 0,
                "status": (
                    "Proposition; non indépendante; P1043122 confiance moyenne"
                    if glasses == "no" else "Proposition; non indépendante"
                ),
            })
    for mode in MODES:
        rows.append({
            "glasses": "yes",
            "lighting": "faible",
            "night_mode": str(mode).lower(),
            "face_detection_rate": "NON_COMPARABLE",
            "ear_median_open_calibrated": "NON_COMPARABLE",
            "precision": "NON_COMPARABLE",
            "recall": "NON_COMPARABLE",
            "f1_score": "NON_COMPARABLE",
            "mean_delay_s": "NON_COMPARABLE",
            "median_delay_s": "NON_COMPARABLE",
            "false_alerts_per_min": "NON_COMPARABLE",
            "real_fps": "NON_MESURE",
            "fps_processing": "NON_COMPARABLE",
            "videos": low_video_count,
            "episodes_evaluated": 0,
            "episodes_excluded_calibration": 0,
            "episodes_excluded_condition": low_episode_count,
            "status": "Exclue : aucune vidéo sans lunettes appariée",
        })
    return fields, rows


def _write_report(
    path, selected, excluded_lighting, early, eligible, aggregates,
    luminance_by_key, lighting_excluded,
):
    eligible_total = sum(len(items) for items in eligible.values())
    early_by_glasses = defaultdict(int)
    for video, _, _ in early:
        key = _key(video)
        early_by_glasses[selected[key]["glasses_verified"]] += 1
    night_values = [
        float(luminance_by_key[key]["mean_gray_0_255"])
        for key, review in selected.items()
        if review["lighting_metadata"].strip().casefold() == "night"
    ]
    nuit_values = [
        float(luminance_by_key[key]["mean_gray_0_255"])
        for key, review in selected.items()
        if review["lighting_metadata"].strip().casefold() == "nuit"
    ]
    low_values = [
        float(luminance_by_key[key]["mean_gray_0_255"])
        for key, review in excluded_lighting.items()
    ]
    lines = [
        "# Étude de robustesse aux lunettes",
        "",
        "## Périmètre et protocole",
        "",
        f"Contrôle de luminosité préalable (moyenne gris plein cadre, 0–255) : night n={len(night_values)}, étendue {min(night_values):.3f}–{max(night_values):.3f}, médiane {median(night_values):.3f}; nuit={nuit_values[0]:.3f}; faible={low_values[0]:.3f}. La valeur `nuit` tombe dans l'étendue `night`, conformément au regroupement validé.",
        "Le groupe comparatif validé est `night` + `nuit`; `faible` est exclu de la comparaison principale faute de clip sans lunettes apparié. La moyenne plein cadre est sensible au contenu de l'image et ne constitue pas une mesure photométrique de la seule scène.",
        "L'évaluation traite chaque image vidéo; calibration individuelle sur les 3 premières secondes, puis alertes fortes appariées à un épisode si elles surviennent dans les 5 s après son début. Même protocole et mêmes vidéos/épisodes en mode nuit désactivé et activé.",
        "Mode nuit = CLAHE de `prepare_frame`; il ne change pas les seuils de fatigue. La configuration active `dms_thresholds.json` est identique à `dms_thresholds_FINAL.json`.",
        "",
        f"Vidéos du groupe : {len(selected)} ({sum(r['glasses_verified'] == 'no' for r in selected.values())} sans lunettes, {sum(r['glasses_verified'] == 'yes' for r in selected.values())} avec lunettes).",
        f"Épisodes évalués après exclusions de calibration : {eligible_total}.",
        f"Épisodes exclus car leur début précède {CALIBRATION_SECONDS:g} s : {len(early)} (sans lunettes : {early_by_glasses['no']}, avec lunettes : {early_by_glasses['yes']}).",
        f"Vidéos hors groupe comparatif : {len(excluded_lighting)}; épisodes annotés hors comparaison : {len(lighting_excluded)}.",
        "",
        "La vidéo P1043122 reste classée sans lunettes avec une confiance visuelle moyenne.",
        "L'épisode P1043077 (2,04–6,36 s) commence pendant la calibration et est exclu entièrement; sa portion après 3 s est masquée du compte des fausses alertes et de la durée d'exposition. La présence de fatigue dans la fenêtre de calibration peut néanmoins influencer la calibration de cette vidéo.",
        "",
        "## Résultats agrégés",
        "",
        "| Lunettes | Mode nuit | Vidéos | Épisodes | Visage détecté | EAR médian ouvert* | Précision high | Rappel high | F1 high | Délai moyen (s) | FA/min | FPS traitement |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in aggregates:
        lines.append(
            f"| {row['glasses']} | {row['night_mode']} | {row['videos']} | "
            f"{row['episodes_evaluated']} | {_fmt_pct(row['face_detection_rate'])} | "
            f"{_fmt_num(row['ear_median_open_calibrated'])} | "
            f"{_fmt_pct(row['precision'])} | {_fmt_pct(row['recall'])} | "
            f"{_fmt_pct(row['f1_score'])} | {_fmt_num(row['mean_delay_s'])} | "
            f"{_fmt_num(row['false_alerts_per_min'])} | "
            f"{_fmt_num(row['fps_processing'])} |"
        )
    lines += [
        "",
        "*EAR médian calculé sur les images hors épisodes annotés où EAR est au-dessus du seuil individuel de fermeture calibré. C'est un proxy algorithmique d'yeux ouverts, pas une annotation humaine frame par frame.",
        "Le FPS indiqué est le débit de traitement mesuré pendant l'inférence hors webcam (images traitées / temps écoulé), pas le FPS réel d'une session caméra.",
        "Les résultats sont descriptifs, non une évaluation indépendante. Les mêmes données ont servi à ajuster le système; les identités n'ont pas été vérifiées et le risque de fuite entre ensembles demeure.",
        "",
        "## Vidéos exclues pour éclairage non comparable",
        "",
    ]
    for key, review in excluded_lighting.items():
        lines.append(
            f"- `{Path(review['video']).name}` ({review['lighting_metadata']}) : "
            f"{sum(1 for video, _, _ in lighting_excluded if _key(video) == key)} épisodes non évalués; aucun contrôle sans lunettes dans cette condition."
        )
    lines += [
        "",
        "Aucune vidéo synthétique ou réelle à faible éclairage n'a été mélangée à ce groupe. `robustesse.csv` et les annotations originales n'ont pas été modifiés.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _fmt_num(value):
    return "n/d" if value == "" else f"{float(value):.3f}"


def _fmt_pct(value):
    return "n/d" if value == "" else f"{100 * float(value):.1f}%"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plan-only", action="store_true",
        help="valide les groupes et compte les épisodes sans lancer d'inférence",
    )
    args = parser.parse_args()
    if not args.plan_only:
        existing = [str(path) for path in OUTPUTS.values() if path.exists()]
        if existing:
            raise FileExistsError("Refus d'écraser les sorties existantes : " + ", ".join(existing))
        if not FACE_MODEL.is_file():
            raise FileNotFoundError(f"Modèle MediaPipe absent : {FACE_MODEL}")

    selected, excluded_lighting, luminance, eligible, early, lighting_excluded = (
        _load_study_data()
    )
    if args.plan_only:
        print(
            f"Groupe night+nuit : {len(selected)} vidéos "
            f"({sum(r['glasses_verified'] == 'no' for r in selected.values())} no, "
            f"{sum(r['glasses_verified'] == 'yes' for r in selected.values())} yes)"
        )
        print(
            f"Épisodes admissibles : {sum(len(v) for v in eligible.values())}; "
            f"exclus calibration : {len(early)}; "
            f"vidéos/épisodes hors groupe : {len(excluded_lighting)}/"
            f"{len(lighting_excluded)}"
        )
        for video, start, end in early:
            print(f"EXCLU calibration: {video} {start:.2f}-{end:.2f}s")
        return

    ignored_by_key = defaultdict(list)
    for video, start, end in early:
        ignored_by_key[_key(video)].append((start, end))
    extractor = MPExtractor(FACE_MODEL)
    video_rows = []
    try:
        for mode in MODES:
            for index, (key, review) in enumerate(selected.items(), start=1):
                print(
                    f"[mode_nuit={str(mode).lower()} {index}/{len(selected)}] "
                    f"{review['video']}",
                    flush=True,
                )
                row = _score_video(
                    review["video"],
                    eligible[key],
                    ignored_by_key[key],
                    extractor,
                    mode,
                )
                row["glasses"] = review["glasses_verified"]
                row["review_confidence"] = review["confidence"]
                row["mean_gray_0_255"] = luminance[key]["mean_gray_0_255"]
                video_rows.append(row)
    finally:
        extractor.close()

    aggregate_rows = [
        _aggregate(video_rows, glasses, mode)
        for mode in MODES
        for glasses in ("no", "yes")
    ]
    metrics_rows = video_rows + aggregate_rows
    for path in OUTPUTS.values():
        path.parent.mkdir(parents=True, exist_ok=True)
    _write_csv(OUTPUTS["metrics"], metrics_rows)
    _write_excluded(OUTPUTS["excluded"], early, lighting_excluded)
    proposal_fields, proposal_rows = _proposal_rows(
        aggregate_rows,
        early,
        selected,
        len(excluded_lighting),
        len(lighting_excluded),
    )
    with OUTPUTS["proposal"].open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=proposal_fields)
        writer.writeheader()
        writer.writerows(proposal_rows)
    _write_report(
        OUTPUTS["report"],
        selected,
        excluded_lighting,
        early,
        eligible,
        aggregate_rows,
        luminance,
        lighting_excluded,
    )
    print(
        f"Évaluation terminée : {len(video_rows)} passages vidéo; "
        f"{sum(len(v) for v in eligible.values())} épisodes admissibles; "
        f"sorties dans {STUDY_DIR}"
    )


if __name__ == "__main__":
    main()
