"""Télécharge le dataset Kaggle (nécessite un compte Kaggle : ~/.kaggle/kaggle.json ou variables KAGGLE_USERNAME/KAGGLE_KEY)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import kagglehub
from src.config import KAGGLE_DATASET, DATASET_PATH_FILE

path = kagglehub.dataset_download(KAGGLE_DATASET)
DATASET_PATH_FILE.parent.mkdir(parents=True, exist_ok=True)
DATASET_PATH_FILE.write_text(str(path))
print("Dataset téléchargé dans :", path)
