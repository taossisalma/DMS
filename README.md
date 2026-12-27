# DMS – Comparaison MediaPipe FaceLandmarker vs Random Forest (from scratch)

Classification **vigilant / somnolent** sur le dataset Kaggle *Driver Drowsiness Dataset (DDD)*,
avec trois modèles comparés sur le même split et les mêmes métriques :

| Modèle | Entrée | Apprentissage |
|---|---|---|
| **A. MediaPipe + règles** | 478 landmarks -> EAR, MAR, pose de tête | Modèle MediaPipe pré-entraîné ; seuls 3 seuils sont calibrés sur le train |
| **B. Random Forest from scratch** | Pixels (HOG 64x64 niveaux de gris) | Aucun poids pré-entraîné, aucun landmark |
| **C. RF sur indicateurs MediaPipe** (bonus) | EAR, MAR, pitch, yaw, roll | RF entraîné sur les features de A |

Mesures : accuracy, précision, rappel, F1, AUC, taux de détection de visage, temps d'inférence, temps d'entraînement,
et robustesse (faible éclairage, flou, reflet de lunettes).

## Installation
```bash
python -m venv venv && source venv/bin/activate      # Windows : venv\Scripts\activate
pip install -r requirements.txt
```

## Exécution
```bash
# 1. Modèle MediaPipe (pré-entraîné)
python scripts/download_model.py

# 2. Dataset Kaggle (compte Kaggle + ~/.kaggle/kaggle.json requis)
python scripts/download_data.py
#    Alternative manuelle : copier les dossiers "Drowsy" et "Non Drowsy" dans data/dataset/

# 3. Entraînement + comparaison
python -m src.compare --max-per-class 3000 --robustness

# Démo webcam : calibration 3 s, puis EAR, MAR, pose, PERCLOS ; Q pour quitter
python scripts/run_webcam.py

# Démo webcam enregistrée en MP4
python scripts/run_webcam.py --record-output videos/webcam_test.mp4

# Démo webcam enregistrée avec amélioration logicielle en faible éclairage
python scripts/run_webcam.py --night-mode --record-output results/webcam_night.mp4
```
Si plusieurs caméras sont disponibles, sélectionne-en une avec `python scripts/run_webcam.py --camera 1`.
Au démarrage, regarde devant la caméra, yeux ouverts et bouche fermée pendant 3 secondes. La calibration personnalise les seuils EAR/MAR et la pose neutre. Le PERCLOS utilise ensuite ce seuil EAR personnalisé; son observation se remplit progressivement pendant sa fenêtre temporelle.

Pour appliquer les mêmes mesures à une vidéo enregistrée et sauvegarder une copie annotée :
```powershell
python scripts/run_video.py --video "C:\chemin\vers\video.mp4"
```
La vidéo de sortie est enregistrée dans `results/annotated_<nom>.mp4`. Par défaut, les trois premières secondes de la source servent à calibrer et ne sont pas évaluées; elles doivent montrer un visage visible, yeux ouverts et bouche fermée. Pour analyser dès le début un épisode qui survient avant 3 s, fournis une vidéo neutre séparée du même conducteur avec `--calibration-video "C:\chemin\vers\video_neutre.mp4"`. Si l'intervalle neutre commence plus tard dans cette vidéo, indique son début avec `--calibration-start 21` (les 3 secondes suivantes servent à calibrer). Appuie sur Q pour arrêter l'aperçu; ajoute `--sound` pour entendre les bips pendant la lecture.

Le score webcam est heuristique : yeux/PERCLOS jusqu'à 60 points, bâillements récents jusqu'à 20 et inclinaison maintenue jusqu'à 10. Le PERCLOS utilise une fenêtre de 20 s. Une fermeture continue des yeux pendant 0,7 s déclenche directement le niveau fort. Avec la configuration actuelle, à partir de 25 l'interface affiche « ATTENTION »; à partir de 55, elle affiche une alerte forte et joue un bip immédiatement, puis au plus une fois toutes les 5 secondes. Le compteur « FPS reel » mesure la boucle webcam complète; vert signifie que l'objectif de 15 images/s est atteint. Ces valeurs sont expérimentales, pas des seuils scientifiques; elles ne sont pas validées indépendamment et peuvent augmenter les fausses alertes. Ce prototype ne doit pas servir de dispositif de sécurité certifié.

Les seuils expérimentaux actuels sont centralisés dans `config/dms_thresholds.json`. Ils restent non validés tant qu'ils ne sont pas évalués sur des annotations sujet-indépendantes.

Pour annoter les épisodes avant validation:
```powershell
python scripts/annotate_videos.py --video "C:\chemin\vers\video.mp4" --person P1042775 --glasses no --lighting normal
```
Touches: `S` pour début, `E` pour fin, `A` pour vidéo sans épisode, `Q` pour quitter.

### Évaluation sur vidéos annotées
Remplis `data/annotations.csv` avec une ligne par épisode de fatigue. Les chemins relatifs sont depuis la racine du projet; les temps sont en secondes depuis le début de la vidéo. Pour une vidéo sans épisode, laisse les deux colonnes de temps vides. Les 3 premières secondes doivent montrer une conduite normale pour la calibration.
```csv
video,episode_start_s,episode_end_s
data/videos/personne1.mp4,12.5,20.0
data/videos/personne1.mp4,35.0,42.0
data/videos/personne2.mp4,,
```
Lance `python scripts/evaluate_annotated_videos.py --annotations data/annotations.csv --max-alert-delay 5`. Une alerte est associée à un épisode si elle commence au plus 5 s après son début; les alertes non associées comptent comme fausses alertes. Le CSV de résultats inclut précision, rappel, délai moyen et fausses alertes par minute. Si un épisode commence pendant les 3 premières secondes, utilise `--calibration-video "C:\chemin\vers\video_neutre.mp4"` pour calibrer séparément et évaluer l'épisode dès 0 s. Pour calibrer à partir d'un instant précis, ajoute `--calibration-start SECONDES`.

Pour comparer le mode normal et le mode nuit sur les mêmes annotations, lance deux fois l'évaluateur, avec et sans `--night-mode`, en donnant un chemin de sortie différent à chaque exécution. Documente les conditions d'éclairage réelles des vidéos; cette comparaison ne mesure pas à elle seule la robustesse aux lunettes.
Options : `--no-mediapipe` (RF HOG seul), `--max-per-class N` (accélérer), `--data CHEMIN`.

Sorties dans `results/` : `metrics.csv`, `summary.md`, `confusion_matrices.png`, `roc.png`,
`robustness_f1.png`, `feature_importance.png`. Modèles entraînés dans `models/trained_models.joblib`.

Tests unitaires : `python -m pytest tests -q`.
Test de fumée sans Kaggle : `python scripts/make_mock_dataset.py` puis `python -m src.compare --no-mediapipe`
(faux dataset, résultats sans valeur ; supprime `data/dataset/` ensuite).

## Points d'attention pour le rapport
- **Fuite de données** : DDD n'a pas d'identifiant de sujet, le split est aléatoire. Les frames d'une même personne
  peuvent être dans train et test, ce qui avantage surtout le RF sur pixels (B). Dis-le explicitement, ou fais un split par sujet si tu peux les regrouper.
- **Images recadrées** : DDD contient des visages déjà recadrés ; MediaPipe peut en rater certains. Ces cas sont prédits
  « vigilant » (voir `face_detection_rate`). Analyse aussi les performances sur le sous-ensemble détecté.
- **Images fixes** : EAR/MAR/pose sont ici calculés image par image. Sur webcam, PERCLOS et la durée des événements
  (voir l'analyse précédente) apportent une information temporelle que ce benchmark ne mesure pas.
- **Pose de tête** : vérifie signe et axes des angles sur quelques images (convention de la matrice MediaPipe).
- **Slug Kaggle** : `KAGGLE_DATASET` dans `src/config.py` ; ajuste-le si le dataset a changé de nom.
- Ce que « from scratch » signifie ici : modèle entraîné sans poids pré-entraînés (implémentation scikit-learn).

## Structure
```
src/config.py  data.py  features_mediapipe.py  features_hog.py  models.py  pipeline.py  compare.py
scripts/download_model.py  download_data.py  make_mock_dataset.py
tests/test_features.py
```
