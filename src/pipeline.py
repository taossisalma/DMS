"""Extraction de features (avec cache) + perturbations pour l'étude de robustesse."""
import time
import cv2
import numpy as np
from .features_hog import hog_features


def perturb(img, kind):
    if kind == "clean":
        return img
    if kind == "lowlight":     # faible éclairage : assombrissement + bruit capteur
        out = (255 * (img / 255.0) ** 2.2) * 0.6
        out = out + np.random.default_rng(0).normal(0, 6, img.shape)
        return np.clip(out, 0, 255).astype(np.uint8)
    if kind == "blur":         # flou de mouvement / mise au point
        return cv2.GaussianBlur(img, (9, 9), 0)
    if kind == "glare":        # reflet type lunettes : tache blanche sur la zone des yeux
        out = img.copy()
        h, w = out.shape[:2]
        for cx in (int(0.32 * w), int(0.68 * w)):
            ov = out.copy()
            cv2.ellipse(ov, (cx, int(0.38 * h)), (int(0.12 * w), int(0.07 * h)), 0, 0, 360, (255, 255, 255), -1)
            out = cv2.addWeighted(ov, 0.7, out, 0.3, 0)
        return out
    raise ValueError(kind)


def compute_features(paths, kind, extractor=None):
    """Retourne (X_mp [N,5] avec NaN si pas de visage, X_hog, t_mp_ms, t_hog_ms)."""
    mp_f, hog_f, t_mp, t_hog = [], [], [], []
    for i, p in enumerate(paths):
        img = cv2.imread(str(p))
        if img is None:
            continue
        img = perturb(img, kind)
        t0 = time.perf_counter()
        h = hog_features(img)
        t_hog.append((time.perf_counter() - t0) * 1000)
        hog_f.append(h)
        if extractor is not None:
            t0 = time.perf_counter()
            f = extractor.extract(img)
            t_mp.append((time.perf_counter() - t0) * 1000)
            mp_f.append(np.full(5, np.nan) if f is None else f)
        if (i + 1) % 500 == 0:
            print(f"   [{kind}] {i + 1}/{len(paths)}")
    X_mp = np.array(mp_f) if extractor is not None else None
    return X_mp, np.array(hog_f), np.mean(t_mp) if t_mp else np.nan, np.mean(t_hog)
