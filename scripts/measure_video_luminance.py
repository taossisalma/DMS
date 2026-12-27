"""Measure sampled grayscale brightness for the manually reviewed videos."""
import argparse
import csv
import math
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
ANNOTATIONS_PATH = ROOT / "data" / "annotations.csv"
REVIEW_PATH = ROOT / "results" / "robustesse_lunettes" / "conditions_verifiees.csv"
DEFAULT_OUTPUT = ROOT / "results" / "robustesse_lunettes" / "luminosite_videos.csv"


def _key(value):
    return str(value).replace("\\", "/").strip("./").casefold()


def _read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def _load_episodes(path):
    rows = _read_csv(path)
    if not rows or not {"video", "episode_start_s", "episode_end_s"}.issubset(rows[0]):
        raise ValueError(f"Annotations invalides : {path}")

    episodes = {}
    for row in rows:
        start_text = (row.get("episode_start_s") or "").strip()
        end_text = (row.get("episode_end_s") or "").strip()
        if not start_text or not end_text:
            continue
        start, end = float(start_text), float(end_text)
        if not math.isfinite(start) or not math.isfinite(end) or start > end:
            raise ValueError(f"Intervalle d'annotation invalide : {row}")
        episodes.setdefault(_key(row["video"]), []).append((start, end))
    return episodes


def _sample_times(duration_s, intervals, bins):
    fractions = [(index + 0.5) / 9 for index in range(9)]
    times = []
    bins_without_clear_sample = 0
    for bin_index in range(bins):
        start = duration_s * bin_index / bins
        end = duration_s * (bin_index + 1) / bins
        candidates = sorted(
            (start + (end - start) * fraction for fraction in fractions),
            key=lambda value: abs(value - (start + end) / 2),
        )
        sample = next(
            (
                value for value in candidates
                if not any(ep_start <= value <= ep_end for ep_start, ep_end in intervals)
            ),
            None,
        )
        if sample is None:
            bins_without_clear_sample += 1
        else:
            times.append(sample)
    return times, bins_without_clear_sample


def _measure_video(video_text, review, intervals, sample_bins):
    video_path = (ROOT / video_text).resolve()
    if not video_path.is_file():
        raise FileNotFoundError(f"Vidéo introuvable : {video_path}")

    capture = cv2.VideoCapture(str(video_path))
    try:
        if not capture.isOpened():
            raise RuntimeError(f"Impossible d'ouvrir la vidéo : {video_path}")
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if not math.isfinite(fps) or fps <= 0 or frame_count <= 0:
            raise RuntimeError(f"Métadonnées vidéo invalides : {video_path}")

        duration_s = frame_count / fps
        sample_times, empty_bins = _sample_times(
            duration_s, intervals, sample_bins
        )
        frame_luminances = []
        successful_times = []
        for requested_time in sample_times:
            capture.set(cv2.CAP_PROP_POS_MSEC, requested_time * 1000)
            ok, frame = capture.read()
            if not ok:
                raise RuntimeError(
                    f"Image illisible à {requested_time:.3f} s : {video_path}"
                )
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            frame_luminances.append(float(np.mean(gray)))
            successful_times.append(requested_time)
        if not frame_luminances:
            raise RuntimeError(
                f"Aucun échantillon hors épisodes annotés : {video_path}"
            )

        values = np.asarray(frame_luminances, dtype=np.float64)
        return {
            "video": video_text,
            "glasses_verified": review["glasses_verified"],
            "review_confidence": review["confidence"],
            "lighting_metadata": review["lighting_metadata"],
            "duration_s": round(duration_s, 3),
            "fps": round(fps, 3),
            "width": width,
            "height": height,
            "sample_bins_requested": sample_bins,
            "sample_frames": len(values),
            "bins_without_unannotated_sample": empty_bins,
            "sample_times_s": ";".join(f"{time:.3f}" for time in successful_times),
            "mean_gray_0_255": round(float(np.mean(values)), 3),
            "median_frame_mean_gray_0_255": round(float(np.median(values)), 3),
            "std_frame_mean_gray_0_255": round(float(np.std(values)), 3),
            "min_frame_mean_gray_0_255": round(float(np.min(values)), 3),
            "max_frame_mean_gray_0_255": round(float(np.max(values)), 3),
        }
    finally:
        capture.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--sample-bins", type=int, default=30)
    args = parser.parse_args()
    if args.sample_bins < 1:
        parser.error("--sample-bins doit être >= 1")
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"Refus d'écraser le fichier existant : {output}")

    review_rows = _read_csv(REVIEW_PATH)
    if not review_rows or not {
        "video", "glasses_verified", "confidence", "lighting_metadata"
    }.issubset(review_rows[0]):
        raise ValueError(f"Revue visuelle invalide : {REVIEW_PATH}")
    episodes_by_video = _load_episodes(ANNOTATIONS_PATH)

    rows = []
    for review in review_rows:
        key = _key(review["video"])
        rows.append(
            _measure_video(
                review["video"],
                review,
                episodes_by_video.get(key, []),
                args.sample_bins,
            )
        )

    if len({row["video"] for row in rows}) != len(rows):
        raise ValueError("La revue visuelle contient des vidéos en double.")
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with output.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"CSV créé : {output} ({len(rows)} vidéos)")


if __name__ == "__main__":
    main()
