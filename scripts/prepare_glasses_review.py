"""Create a blinded contact sheet for manual glasses review."""
import argparse
import csv
import re
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FRAME_TIME_PATTERN = re.compile(r"(\d+(?:\.\d+)?)\s*s")
THUMBNAIL_SIZE = (320, 180)
CELL_HEIGHT = 218


def _key(path_text):
    return str(path_text).replace("\\", "/").strip("./").casefold()


def _read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def _resolve_video(path_text):
    path = Path(str(path_text).replace("\\", "/"))
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()


def _load_frame_times(candidates_path, frames_per_video):
    rows = _read_csv(candidates_path)
    if not rows or not {"video", "frames_used"}.issubset(rows[0]):
        raise ValueError("Le CSV candidats doit contenir video et frames_used.")

    times_by_video = {}
    for row in rows:
        times = [
            float(match.group(1))
            for match in FRAME_TIME_PATTERN.finditer(row["frames_used"] or "")
        ]
        if len(times) >= frames_per_video:
            times_by_video[_key(row["video"])] = times[:frames_per_video]
    return times_by_video


def _extract_thumbnail(video_path, requested_seconds):
    capture = cv2.VideoCapture(str(video_path))
    try:
        if not capture.isOpened():
            raise RuntimeError(f"Impossible d'ouvrir la vidéo : {video_path}")
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        if not np.isfinite(fps) or fps <= 0:
            raise RuntimeError(f"Fréquence vidéo invalide : {video_path}")
        capture.set(cv2.CAP_PROP_POS_MSEC, requested_seconds * 1000.0)
        ok, frame = capture.read()
        if not ok:
            raise RuntimeError(
                f"Image introuvable à {requested_seconds:.2f} s : {video_path}"
            )
        return cv2.resize(frame, THUMBNAIL_SIZE, interpolation=cv2.INTER_AREA)
    finally:
        capture.release()


def _build_review_sheet(annotations_path, metadata_path, candidates_path, frames_per_video):
    annotation_rows = _read_csv(annotations_path)
    metadata_rows = _read_csv(metadata_path)
    if not annotation_rows or "video" not in annotation_rows[0]:
        raise ValueError("Le CSV annotations doit contenir la colonne video.")
    if not metadata_rows or "video" not in metadata_rows[0]:
        raise ValueError("Le CSV métadonnées doit contenir la colonne video.")

    metadata_keys = {_key(row["video"]) for row in metadata_rows}
    times_by_video = _load_frame_times(candidates_path, frames_per_video)
    videos = sorted({row["video"].strip() for row in annotation_rows if row["video"].strip()})
    if not videos:
        raise ValueError("Aucune vidéo annotée trouvée.")

    review_rows = []
    for video in videos:
        key = _key(video)
        if key not in metadata_keys:
            raise ValueError(f"Métadonnées absentes pour {video}.")
        if key not in times_by_video:
            raise ValueError(f"Instants de revue absents pour {video}.")
        video_path = _resolve_video(video)
        if not video_path.is_file():
            raise FileNotFoundError(f"Vidéo introuvable : {video_path}")
        thumbnails = [
            _extract_thumbnail(video_path, seconds)
            for seconds in times_by_video[key]
        ]
        review_rows.append((video, times_by_video[key], thumbnails))
    return review_rows


def _render_review_sheet(review_rows):
    width = THUMBNAIL_SIZE[0] * 3
    height = CELL_HEIGHT * len(review_rows)
    sheet = np.full((height, width, 3), 255, dtype=np.uint8)

    for row_index, (video, times, thumbnails) in enumerate(review_rows):
        y = row_index * CELL_HEIGHT
        title = Path(video.replace("\\", "/")).name
        cv2.putText(
            sheet, title, (8, y + 20), cv2.FONT_HERSHEY_SIMPLEX,
            0.55, (0, 0, 0), 1, cv2.LINE_AA
        )
        for frame_index, (seconds, thumbnail) in enumerate(zip(times, thumbnails)):
            x = frame_index * THUMBNAIL_SIZE[0]
            image_y = y + 28
            sheet[image_y:image_y + THUMBNAIL_SIZE[1], x:x + THUMBNAIL_SIZE[0]] = thumbnail
            cv2.putText(
                sheet, f"Frame {frame_index + 1} - {seconds:.2f} s",
                (x + 6, y + CELL_HEIGHT - 4), cv2.FONT_HERSHEY_SIMPLEX,
                0.45, (0, 0, 0), 1, cv2.LINE_AA
            )
        cv2.line(sheet, (0, y + CELL_HEIGHT - 1), (width, y + CELL_HEIGHT - 1), (180, 180, 180), 1)
    return sheet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", required=True, type=Path)
    parser.add_argument("--metadata", required=True, type=Path)
    parser.add_argument("--candidates", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--frames-per-video", type=int, default=3)
    args = parser.parse_args()

    if args.frames_per_video != 3:
        parser.error("--frames-per-video doit être 3 pour cette revue.")
    if args.output_dir.exists():
        raise FileExistsError(f"Refus d'écraser le dossier existant : {args.output_dir}")

    review_rows = _build_review_sheet(
        args.annotations, args.metadata, args.candidates, args.frames_per_video
    )
    sheet = _render_review_sheet(review_rows)
    args.output_dir.mkdir(parents=True, exist_ok=False)
    output_path = args.output_dir / "glasses_review_sheet.jpg"
    if not cv2.imwrite(
        str(output_path), sheet, [cv2.IMWRITE_JPEG_QUALITY, 92]
    ):
        raise RuntimeError(f"Impossible d'écrire la planche : {output_path}")
    print(
        f"Planche créée : {output_path} "
        f"({len(review_rows)} vidéos, {len(review_rows) * args.frames_per_video} images)"
    )


if __name__ == "__main__":
    main()
