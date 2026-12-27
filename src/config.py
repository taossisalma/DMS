from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "dataset"          # dataset local (ou copie manuelle)
DATASET_PATH_FILE = ROOT / "data" / "dataset_path.txt"   # écrit par download_data.py
FEAT_DIR = ROOT / "data" / "features"
MODEL_DIR = ROOT / "models"
RESULTS_DIR = ROOT / "results"

FACE_MODEL = MODEL_DIR / "face_landmarker.task"
FACE_MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
                  "face_landmarker/float16/1/face_landmarker.task")

# Dataset Kaggle : Driver Drowsiness Dataset (DDD), visages Drowsy / Non Drowsy.
# Vérifie le slug sur Kaggle si le téléchargement échoue.
KAGGLE_DATASET = "ismailnasri20/driver-drowsiness-dataset-ddd"

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp"}
SEED = 42
HOG_SIZE = (64, 64)

DMS_CONFIG_PATH = ROOT / "config" / "dms_thresholds.json"


def load_dms_config(path=DMS_CONFIG_PATH):
    with Path(path).open("r", encoding="utf-8") as file:
        config = json.load(file)
    required = {
        "calibration_seconds",
        "perclos_window_seconds",
        "warning_threshold",
        "high_threshold",
        "eye_closed_hold_seconds",
        "yawn_hold_seconds",
        "pose_hold_seconds",
        "pose_deviation_degrees",
        "event_window_seconds",
        "eye_score_max",
        "yawn_score_max",
        "pose_score_max",
    }
    missing = required.difference(config)
    if missing:
        raise ValueError(
            "Configuration DMS incomplete: " + ", ".join(sorted(missing))
        )
    return config


DMS_CONFIG = load_dms_config()
