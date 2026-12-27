"""Génère un faux dataset (dessins synthétiques) pour tester que le code tourne SANS Kaggle.
Les résultats n'ont aucune valeur scientifique et MediaPipe n'y détectera pas de visage."""
import cv2, numpy as np
from pathlib import Path
out = Path(__file__).resolve().parent.parent / "data" / "dataset"
rng = np.random.default_rng(0)
for cls, closed in (("Non Drowsy", False), ("Drowsy", True)):
    d = out / cls; d.mkdir(parents=True, exist_ok=True)
    for i in range(300):
        img = np.full((128, 128, 3), rng.integers(80, 200), np.uint8)
        cv2.ellipse(img, (64, 64), (45, 58), 0, 0, 360, (150, 170, 200), -1)
        for cx in (45, 83):
            if closed: cv2.line(img, (cx - 9, 52), (cx + 9, 52), (30, 30, 30), 2)
            else: cv2.ellipse(img, (cx, 52), (9, 6), 0, 0, 360, (255, 255, 255), -1); cv2.circle(img, (cx, 52), 3, (20, 20, 20), -1)
        cv2.ellipse(img, (64, 92), (14, 14 if closed and rng.random() < .5 else 5), 0, 0, 360, (60, 60, 160), -1)
        img = np.clip(img + rng.normal(0, 12, img.shape), 0, 255).astype(np.uint8)
        cv2.imwrite(str(d / f"{i:04d}.png"), img)
print("Faux dataset créé :", out)
