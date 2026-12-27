"""Applique la détection et les alertes à une vidéo et enregistre le résultat."""
import argparse
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from threading import Thread

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.calibration import calibrate_from_video
from src.config import FACE_MODEL, RESULTS_DIR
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
from src.temporal import PerclosTracker
from src.config import DMS_CONFIG
from src.video_enhancement import prepare_frame

KEY_LANDMARKS = sorted(set(R_EYE + L_EYE + MOUTH_TOP + MOUTH_BOTTOM + [MOUTH_L, MOUTH_R]))
CALIBRATION_SECONDS = DMS_CONFIG["calibration_seconds"]
MIN_CALIBRATION_SAMPLES = DMS_CONFIG["min_calibration_samples"]
PERCLOS_WINDOW_SECONDS = DMS_CONFIG["perclos_window_seconds"]
SOUND_COOLDOWN_SECONDS = DMS_CONFIG["sound_cooldown_seconds"]


def _angle_delta(value, reference):
    return (float(value) - float(reference) + 180.0) % 360.0 - 180.0


def _draw_keypoints(frame, points):
    if points is not None:
        for index in KEY_LANDMARKS:
            x, y = points[index]
            cv2.circle(frame, (round(float(x)), round(float(y))), 3, (0, 255, 0), -1)


def _draw_text(frame, text, y, color=(0, 255, 0), scale=0.65):
    cv2.putText(frame, text, (20, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, 2)


def _play_alert_sound():
    try:
        import winsound
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
    except (ImportError, RuntimeError) as exc:
        print(f"Alerte sonore indisponible : {exc}")


def _write_alert_wav(path, duration_seconds, alert_times, sample_rate=44100):
    """Crée une piste mono avec un bip court à chaque déclenchement sonore."""
    total_samples = max(1, int(math.ceil(duration_seconds * sample_rate)))
    audio = np.zeros(total_samples, dtype=np.float32)
    beep_samples = max(1, int(round(0.25 * sample_rate)))
    positions = np.arange(beep_samples, dtype=np.float32)
    envelope = np.ones(beep_samples, dtype=np.float32)
    ramp_samples = max(1, int(round(0.01 * sample_rate)))
    envelope[:ramp_samples] = np.linspace(0.0, 1.0, ramp_samples, endpoint=False)
    envelope[-ramp_samples:] = np.minimum(
        envelope[-ramp_samples:],
        np.linspace(1.0, 0.0, ramp_samples, endpoint=False),
    )
    tone = (0.25 * np.sin(2.0 * np.pi * 880.0 * positions / sample_rate) * envelope).astype(np.float32)

    for timestamp in alert_times:
        start = max(0, int(round(float(timestamp) * sample_rate)))
        if start >= total_samples:
            continue
        end = min(total_samples, start + beep_samples)
        audio[start:end] += tone[:end - start]

    pcm = np.asarray(np.clip(audio, -1.0, 1.0) * 32767.0, dtype="<i2")
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(pcm.tobytes())


def _find_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return shutil.which("ffmpeg")


def _mux_alert_audio(silent_video, wav_path, output_video, duration_seconds):
    ffmpeg = _find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError(
            "FFmpeg est introuvable. Installe les dépendances avec "
            "python -m pip install -r requirements.txt."
        )
    subprocess.run(
        [
            ffmpeg, "-y", "-i", str(silent_video), "-i", str(wav_path),
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "128k", "-t", f"{duration_seconds:.9f}",
            "-movflags", "+faststart", str(output_video),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True, help="chemin du fichier vidéo")
    parser.add_argument(
        "--calibration-video",
        help=f"vidéo neutre du même conducteur; sinon les {CALIBRATION_SECONDS:g} premières secondes de --video servent à calibrer",
    )
    parser.add_argument(
        "--calibration-start",
        type=float,
        default=0.0,
        help=f"seconde de début de l'intervalle de calibration (durée fixe : {CALIBRATION_SECONDS:g} s)",
    )
    parser.add_argument(
        "--output",
        help="chemin de la vidéo annotée (défaut : results/annotated_<nom>.mp4)",
    )
    parser.add_argument("--no-preview", action="store_true", help="traite sans afficher la fenêtre vidéo")
    parser.add_argument("--sound", action="store_true", help="joue le bip pendant l'aperçu")
    parser.add_argument(
        "--night-mode",
        action="store_true",
        help="améliore localement le contraste des images sombres (CLAHE)",
    )
    args = parser.parse_args()
    if args.sound and args.no_preview:
        parser.error("--sound nécessite l'aperçu; retire --no-preview")
    if args.calibration_start < 0:
        parser.error("--calibration-start doit être positif ou nul")
    if args.calibration_start and not args.calibration_video:
        parser.error("--calibration-start nécessite --calibration-video")

    video_path = Path(args.video).expanduser().resolve()
    if not video_path.is_file():
        raise SystemExit(f"Vidéo introuvable : {video_path}")
    calibration_video = (
        Path(args.calibration_video).expanduser().resolve()
        if args.calibration_video else video_path
    )
    if not calibration_video.is_file():
        raise SystemExit(f"Vidéo de calibration introuvable : {calibration_video}")
    if not FACE_MODEL.is_file():
        raise SystemExit(f"Modèle MediaPipe absent : lance python scripts/download_model.py ({FACE_MODEL})")

    output_path = (
        Path(args.output).expanduser().resolve()
        if args.output
        else RESULTS_DIR / f"annotated_{video_path.stem}.mp4"
    )
    if output_path == video_path:
        raise SystemExit("Le fichier de sortie ne peut pas remplacer la vidéo source.")

    probe = cv2.VideoCapture(str(video_path))
    try:
        if not probe.isOpened():
            raise SystemExit(f"Impossible d'ouvrir la vidéo : {video_path}")
        fps = float(probe.get(cv2.CAP_PROP_FPS))
        width = int(probe.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(probe.get(cv2.CAP_PROP_FRAME_HEIGHT))
        frame_count = int(probe.get(cv2.CAP_PROP_FRAME_COUNT))
    finally:
        probe.release()
    if not math.isfinite(fps) or fps <= 0 or width <= 0 or height <= 0:
        raise SystemExit("La vidéo a une fréquence ou des dimensions invalides.")
    if not args.calibration_video and frame_count / fps <= CALIBRATION_SECONDS:
        raise SystemExit(
            f"La vidéo doit durer plus de {CALIBRATION_SECONDS:g} secondes pour la calibration."
        )

    extractor = MPExtractor(FACE_MODEL)
    capture = None
    writer = None
    window_name = "Analyse video - MediaPipe"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    silent_fd, silent_name = tempfile.mkstemp(
        prefix=f".{output_path.stem}_silent_", suffix=output_path.suffix,
        dir=str(output_path.parent),
    )
    os.close(silent_fd)
    silent_path = Path(silent_name)
    wav_path = None
    muxed_path = None
    try:
        try:
            calibration = calibrate_from_video(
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
        capture = cv2.VideoCapture(str(video_path))
        writer = cv2.VideoWriter(
            str(silent_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height)
        )
        if not writer.isOpened():
            raise RuntimeError(f"Impossible de créer la vidéo de sortie : {silent_path}")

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
        frame_index = 0
        last_sound_at = -math.inf
        embedded_sound_times = []

        while True:
            ok, frame = capture.read()
            if not ok:
                break
            frame = prepare_frame(frame, args.night_mode)
            timestamp = frame_index / fps
            frame_index += 1
            points, indicators = extractor.extract_with_landmarks(frame)
            _draw_keypoints(frame, points)

            if timestamp < CALIBRATION_SECONDS and not args.calibration_video:
                _draw_text(frame, "CALIBRATION - yeux ouverts, bouche fermee", 35)
                _draw_text(frame, "Indicateurs non evalues pendant cette periode", 70, (255, 255, 255))
            else:
                ear_value = None if indicators is None else float(indicators[0])
                mar_value = None if indicators is None else float(indicators[1])
                pose_delta = None
                if indicators is not None:
                    _, _, pitch, yaw, roll = indicators
                    pose_delta = (
                        _angle_delta(pitch, calibration.neutral_pitch),
                        _angle_delta(yaw, calibration.neutral_yaw),
                        _angle_delta(roll, calibration.neutral_roll),
                    )
                    if not all(math.isfinite(value) for value in pose_delta):
                        pose_delta = None

                perclos, coverage = perclos_tracker.update(ear_value, timestamp)
                score, level = fatigue_scorer.update(
                    perclos, coverage, mar_value, pose_delta, timestamp, ear_value
                )

                if points is None:
                    _draw_text(frame, "Visage non detecte", 35, (0, 0, 255))
                else:
                    _draw_text(frame, "Visage detecte : 478 landmarks", 35)
                    _draw_text(
                        frame,
                        f"EAR: {ear_value:.3f} (ferme < {calibration.ear_closed_threshold:.3f})",
                        70,
                    )
                    _draw_text(
                        frame,
                        f"MAR: {mar_value:.3f} (baillement > {calibration.mar_yawn_threshold:.3f})",
                        105,
                    )
                    _draw_text(
                        frame,
                        "Pose diff P/Y/R: "
                        + " / ".join(f"{value:.1f}" for value in pose_delta or (math.nan,) * 3)
                        + " deg",
                        140,
                    )
                _draw_text(
                    frame,
                    f"PERCLOS {PERCLOS_WINDOW_SECONDS:.0f}s: "
                    f"{perclos * 100:.1f}% (observation {coverage * 100:.0f}%)",
                    175,
                    (0, 255, 255),
                )

                if level == "high":
                    alert_text, alert_color = "ALERTE FORTE", (0, 0, 255)
                    if timestamp - last_sound_at >= SOUND_COOLDOWN_SECONDS:
                        embedded_sound_times.append(timestamp)
                        if args.sound:
                            Thread(target=_play_alert_sound, daemon=True).start()
                        last_sound_at = timestamp
                elif level == "warning":
                    alert_text, alert_color = "ATTENTION", (0, 200, 255)
                else:
                    alert_text, alert_color = "NORMAL", (0, 255, 0)
                _draw_text(
                    frame, f"Score fatigue: {score:.0f}/100 - {alert_text}", 210, alert_color
                )

            writer.write(frame)
            if not args.no_preview:
                cv2.imshow(window_name, frame)
                delay_ms = max(1, round(1000.0 / fps))
                if cv2.waitKey(delay_ms) & 0xFF == ord("q"):
                    break

        if writer is not None:
            writer.release()
            writer = None
        processed_duration = frame_index / fps
        if embedded_sound_times:
            wav_fd, wav_name = tempfile.mkstemp(
                prefix=f".{output_path.stem}_alerts_", suffix=".wav",
                dir=str(output_path.parent),
            )
            os.close(wav_fd)
            wav_path = Path(wav_name)
            mux_fd, mux_name = tempfile.mkstemp(
                prefix=f".{output_path.stem}_muxed_", suffix=output_path.suffix,
                dir=str(output_path.parent),
            )
            os.close(mux_fd)
            muxed_path = Path(mux_name)
            try:
                _write_alert_wav(wav_path, processed_duration, embedded_sound_times)
                _mux_alert_audio(silent_path, wav_path, muxed_path, processed_duration)
                os.replace(muxed_path, output_path)
                muxed_path = None
                print(f"Audio intégré : {len(embedded_sound_times)} bip(s)")
            except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
                os.replace(silent_path, output_path)
                print(f"Impossible d'intégrer les bips; vidéo enregistrée sans audio : {exc}")
        else:
            os.replace(silent_path, output_path)
            print("Aucune alerte forte : aucun bip à intégrer.")
        print(f"Vidéo annotée enregistrée : {output_path}")
    finally:
        if capture is not None:
            capture.release()
        if writer is not None:
            writer.release()
        for temporary_path in (silent_path, wav_path, muxed_path):
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass
        extractor.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
