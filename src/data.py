"""Chargement du dataset d'images et split stratifié train/val/test."""
from pathlib import Path
import numpy as np
from sklearn.model_selection import train_test_split
from .config import DATA_DIR, DATASET_PATH_FILE, IMG_EXT

NEG = ("non", "open", "alert", "awake", "notdrowsy")
POS = ("drowsy", "closed", "sleepy", "fatigue")


def find_root() -> Path:
    if DATA_DIR.exists() and any(DATA_DIR.rglob("*")):
        return DATA_DIR
    if DATASET_PATH_FILE.exists():
        return Path(DATASET_PATH_FILE.read_text().strip())
    raise FileNotFoundError("Dataset introuvable. Lance: python scripts/download_data.py "
                            "ou copie les dossiers dans data/dataset/")


def label_from_path(p: Path):
    """0 = vigilant, 1 = somnolent, déduit du nom du dossier parent."""
    for part in reversed([x.lower() for x in p.parts[:-1]]):
        if part.startswith(NEG):
            return 0
        if part.startswith(POS):
            return 1
    return None


def load_split(max_per_class=2000, seed=42, root=None):
    root = Path(root) if root else find_root()
    rng = np.random.default_rng(seed)
    per = {0: [], 1: []}
    for p in root.rglob("*"):
        if p.suffix.lower() in IMG_EXT:
            y = label_from_path(p)
            if y is not None:
                per[y].append(p)
    if not per[0] or not per[1]:
        raise RuntimeError(f"Classes introuvables sous {root} (0:{len(per[0])}, 1:{len(per[1])})")
    paths, labels = [], []
    for y, lst in per.items():
        lst = sorted(lst)
        idx = rng.permutation(len(lst))[:max_per_class]
        paths += [lst[i] for i in idx]
        labels += [y] * len(idx)
    paths, labels = np.array(paths, dtype=object), np.array(labels)
    # NB : le dataset DDD n'a pas d'identifiant de sujet -> split aléatoire.
    # Des frames d'une même personne peuvent se retrouver dans train ET test (fuite possible).
    ptr, pte, ytr, yte = train_test_split(paths, labels, test_size=0.30, stratify=labels, random_state=seed)
    pva, pte, yva, yte = train_test_split(pte, yte, test_size=0.50, stratify=yte, random_state=seed)
    return dict(train=(list(ptr), ytr), val=(list(pva), yva), test=(list(pte), yte))
