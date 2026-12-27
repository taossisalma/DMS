"""Les trois classifieurs comparés.

A. MediaPipeRules : MediaPipe FaceLandmarker + règles (EAR / MAR / pose) dont les 3 seuils
   sont calibrés sur le jeu d'entraînement (équivalent de la calibration du DMS).
B. HogRandomForest : Random Forest entraîné FROM SCRATCH (aucun poids pré-entraîné)
   directement sur les pixels (descripteur HOG). Aucun landmark.
C. MPFeatureRF (bonus) : Random Forest sur les indicateurs MediaPipe (fusion apprise).
"""
import itertools
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score


class MediaPipeRules:
    name = "A. MediaPipe + règles"

    def fit(self, X, y):
        ok = ~np.isnan(X[:, :3]).any(1)
        X, y = X[ok], y[ok]
        ear, mar, pit = X[:, 0], X[:, 1], np.abs(X[:, 2])
        self.scale = np.array([ear.std(), mar.std(), pit.std()]) + 1e-9
        qs = np.linspace(5, 95, 15)
        c_e = np.r_[-np.inf, np.percentile(ear, qs)]
        c_m = np.r_[np.inf, np.percentile(mar, qs)]
        c_p = np.r_[np.inf, np.percentile(pit, qs)]
        best = (-1, None)
        for te, tm, tp in itertools.product(c_e, c_m, c_p):
            pred = (ear < te) | (mar > tm) | (pit > tp)
            f = f1_score(y, pred, zero_division=0)
            if f > best[0]:
                best = (f, (te, tm, tp))
        self.th = best[1]
        self.train_f1 = best[0]
        return self

    def _margins(self, X):
        te, tm, tp = self.th
        return np.c_[(te - X[:, 0]) / self.scale[0],
                     (X[:, 1] - tm) / self.scale[1],
                     (np.abs(X[:, 2]) - tp) / self.scale[2]]

    def predict(self, X):
        te, tm, tp = self.th
        with np.errstate(invalid="ignore"):
            p = (X[:, 0] < te) | (X[:, 1] > tm) | (np.abs(X[:, 2]) > tp)
        return np.where(np.isnan(X[:, :3]).any(1), False, p).astype(int)   # sans visage -> vigilant

    def predict_proba1(self, X):
        with np.errstate(invalid="ignore"):
            m = self._margins(X)
        s = np.nanmax(np.where(np.isfinite(m), m, -10), axis=1)
        s = 1 / (1 + np.exp(-np.clip(s, -20, 20)))
        return np.where(np.isnan(X[:, :3]).any(1), 0.0, s)


def _fit_rf(X, y, Xv, yv, seed):
    best, best_f = None, -1
    for depth in (None, 12, 24):
        rf = RandomForestClassifier(n_estimators=300, max_depth=depth, n_jobs=-1,
                                    class_weight="balanced_subsample", random_state=seed)
        rf.fit(X, y)
        f = f1_score(yv, rf.predict(Xv), zero_division=0)
        if f > best_f:
            best, best_f = rf, f
    return best


class HogRandomForest:
    name = "B. Random Forest (HOG, from scratch)"

    def fit(self, X, y, Xv, yv, seed=42):
        self.rf = _fit_rf(X, y, Xv, yv, seed)
        return self

    def predict(self, X):
        return self.rf.predict(X)

    def predict_proba1(self, X):
        return self.rf.predict_proba(X)[:, 1]


class MPFeatureRF:
    name = "C. Random Forest (indicateurs MediaPipe)"

    def _prep(self, X):
        det = ~np.isnan(X).any(1)
        Xf = np.where(np.isnan(X), self.med, X)
        return np.c_[Xf, det.astype(float)]

    def fit(self, X, y, Xv, yv, seed=42):
        self.med = np.nanmedian(X, axis=0)
        self.rf = _fit_rf(self._prep(X), y, self._prep(Xv), yv, seed)
        return self

    def predict(self, X):
        return self.rf.predict(self._prep(X))

    def predict_proba1(self, X):
        return self.rf.predict_proba(self._prep(X))[:, 1]
