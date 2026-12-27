"""Télécharge face_landmarker.task (modèle MediaPipe pré-entraîné)."""
import sys, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import FACE_MODEL, FACE_MODEL_URL

FACE_MODEL.parent.mkdir(parents=True, exist_ok=True)
urllib.request.urlretrieve(FACE_MODEL_URL, FACE_MODEL)
print("Modèle enregistré :", FACE_MODEL)
