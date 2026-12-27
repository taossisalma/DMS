"""Descripteur HOG sur image en niveaux de gris (entrée du Random Forest from scratch)."""
import cv2
import numpy as np
from .config import HOG_SIZE

_hog = cv2.HOGDescriptor(HOG_SIZE, (16, 16), (8, 8), (8, 8), 9)


def hog_features(bgr):
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    g = cv2.resize(g, HOG_SIZE, interpolation=cv2.INTER_AREA)
    return _hog.compute(g).ravel().astype(np.float32)
