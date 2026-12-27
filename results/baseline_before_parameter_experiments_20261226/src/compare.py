"""Entraîne et compare les modèles. Usage : python -m src.compare --help"""
import argparse
import time
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, roc_curve, confusion_matrix, ConfusionMatrixDisplay)
from . import config as C
from .data import load_split
from .features_mediapipe import MPExtractor, FEATURE_NAMES
from .models import MediaPipeRules, HogRandomForest, MPFeatureRF
from .pipeline import compute_features


def metrics(y, pred, proba):
    return dict(accuracy=accuracy_score(y, pred), precision=precision_score(y, pred, zero_division=0),
                recall=recall_score(y, pred, zero_division=0), f1=f1_score(y, pred, zero_division=0),
                auc=roc_auc_score(y, proba) if len(set(y)) > 1 else np.nan)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-per-class", type=int, default=2000)
    ap.add_argument("--no-mediapipe", action="store_true", help="n'entraîne que le RF HOG (pas de MediaPipe)")
    ap.add_argument("--robustness", action="store_true", help="teste aussi lowlight / blur / glare")
    ap.add_argument("--data", default=None, help="racine du dataset (sinon auto)")
    ap.add_argument("--seed", type=int, default=C.SEED)
    a = ap.parse_args()

    for d in (C.RESULTS_DIR, C.MODEL_DIR, C.FEAT_DIR):
        d.mkdir(parents=True, exist_ok=True)

    ext = None
    if not a.no_mediapipe:
        if not C.FACE_MODEL.exists():
            raise SystemExit("Modèle MediaPipe absent : lance python scripts/download_model.py")
        ext = MPExtractor(C.FACE_MODEL)

    split = load_split(a.max_per_class, a.seed, a.data)
    print({k: (len(v[0]), int(v[1].sum())) for k, v in split.items()}, "(n images, n somnolents)")

    feats = {}
    for part in ("train", "val", "test"):
        print(f"Extraction {part}...")
        feats[part] = compute_features(split[part][0], "clean", ext)

    # entraînement ---------------------------------------------------------------------------
    ytr, yva, yte = split["train"][1], split["val"][1], split["test"][1]
    models, train_time = {}, {}
    t0 = time.time()
    models["B"] = HogRandomForest().fit(feats["train"][1], ytr, feats["val"][1], yva, a.seed)
    train_time["B"] = time.time() - t0
    if ext is not None:
        t0 = time.time()
        models["A"] = MediaPipeRules().fit(feats["train"][0], ytr)
        train_time["A"] = time.time() - t0
        t0 = time.time()
        models["C"] = MPFeatureRF().fit(feats["train"][0], ytr, feats["val"][0], yva, a.seed)
        train_time["C"] = time.time() - t0
        print("Seuils appris (EAR<, MAR>, |pitch|>):", models["A"].th)
    joblib.dump({k: v for k, v in models.items()}, C.MODEL_DIR / "trained_models.joblib")

    # évaluation -----------------------------------------------------------------------------
    conds = ["clean"] + (["lowlight", "blur", "glare"] if a.robustness else [])
    rows, curves, cms = [], {}, {}
    for cond in conds:
        if cond == "clean":
            X_mp, X_hog, t_mp, t_hog = feats["test"]
        else:
            print(f"Extraction test [{cond}]...")
            X_mp, X_hog, t_mp, t_hog = compute_features(split["test"][0], cond, ext)
        det = float(np.mean(~np.isnan(X_mp).any(1))) if X_mp is not None else np.nan
        for key, m in models.items():
            X = X_hog if key == "B" else X_mp
            pred, proba = m.predict(X), m.predict_proba1(X)
            r = dict(condition=cond, model=m.name, **metrics(yte, pred, proba))
            r["face_detection_rate"] = np.nan if key == "B" else det
            r["infer_ms_per_img"] = (t_hog + 0.5) if key == "B" else (t_mp + 0.1)
            r["train_s"] = train_time[key]
            rows.append(r)
            if cond == "clean":
                curves[m.name] = roc_curve(yte, proba)[:2]
                cms[m.name] = confusion_matrix(yte, pred)

    df = pd.DataFrame(rows).round(4)
    df.to_csv(C.RESULTS_DIR / "metrics.csv", index=False)
    (C.RESULTS_DIR / "summary.md").write_text(df.to_markdown(index=False) if _has_tab() else df.to_string(index=False))
    print(df.to_string(index=False))

    # figures --------------------------------------------------------------------------------
    n = len(cms)
    fig, ax = plt.subplots(1, n, figsize=(4.2 * n, 4))
    for a_, (name, cm) in zip(np.atleast_1d(ax), cms.items()):
        ConfusionMatrixDisplay(cm, display_labels=["Vigilant", "Somnolent"]).plot(ax=a_, colorbar=False)
        a_.set_title(name, fontsize=9)
    plt.tight_layout(); plt.savefig(C.RESULTS_DIR / "confusion_matrices.png", dpi=150); plt.close()

    plt.figure(figsize=(5.5, 5))
    for name, (fpr, tpr) in curves.items():
        plt.plot(fpr, tpr, label=name)
    plt.plot([0, 1], [0, 1], "k--", lw=0.8)
    plt.xlabel("Taux de faux positifs"); plt.ylabel("Rappel"); plt.title("Courbes ROC (test, conditions normales)")
    plt.legend(fontsize=8); plt.tight_layout(); plt.savefig(C.RESULTS_DIR / "roc.png", dpi=150); plt.close()

    if a.robustness:
        piv = df.pivot(index="condition", columns="model", values="f1").loc[conds]
        piv.plot(kind="bar", figsize=(8, 4.5)); plt.ylabel("F1 (somnolent)"); plt.xticks(rotation=0)
        plt.title("Robustesse : F1 par condition"); plt.legend(fontsize=7)
        plt.tight_layout(); plt.savefig(C.RESULTS_DIR / "robustness_f1.png", dpi=150); plt.close()

    if "C" in models:
        imp = pd.Series(models["C"].rf.feature_importances_, index=FEATURE_NAMES + ["face_detected"]).sort_values()
        imp.plot(kind="barh", figsize=(5, 3.5), title="Importance des indicateurs (RF C)")
        plt.tight_layout(); plt.savefig(C.RESULTS_DIR / "feature_importance.png", dpi=150); plt.close()
    print(f"\nRésultats dans {C.RESULTS_DIR}")


def _has_tab():
    try:
        import tabulate  # noqa
        return True
    except ImportError:
        return False


if __name__ == "__main__":
    main()
