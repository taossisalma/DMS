<div align="center">

# 🚗 DMS : surveillance de la fatigue du conducteur

**Détection en temps réel des signes de somnolence avec une simple webcam**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Face%20Landmarker-00A98F)
![scikit-learn](https://img.shields.io/badge/scikit--learn-Random%20Forest-F7931E?logo=scikitlearn&logoColor=white)
![Statut](https://img.shields.io/badge/statut-prototype%20acad%C3%A9mique-lightgrey)

[Fonctionnalités](#-fonctionnalités) •
[Installation](#-installation) •
[Utilisation](#-utilisation) •
[Résultats](#-résultats) •
[Limites](#-limites)

</div>

---

## ✨ Fonctionnalités

| | Fonction | Description |
|---|---|---|
| 👁️ | **Yeux** | EAR, fermeture prolongée et PERCLOS sur 20 s |
| 🥱 | **Bâillements** | MAR avec durée minimale |
| 🙂 | **Pose de la tête** | Écart de tangage, lacet et roulis par rapport à la posture neutre |
| 🎯 | **Calibration** | Seuils personnalisés en 3 secondes |
| 🔔 | **Alertes graduées** | Visuelle, puis sonore |
| 🌙 | **Mode nuit** | Amélioration du contraste par CLAHE |
| 📊 | **Comparaison** | Règles MediaPipe et Random Forest sur le dataset DDD |

## 🧠 Fonctionnement

```mermaid
flowchart LR
    A[📷 Webcam] --> B[🌙 CLAHE<br/>optionnel]
    B --> C[Face Landmarker<br/>478 points]
    C --> D[EAR · MAR · Pose]
    D --> E[Calibration +<br/>logique temporelle]
    E --> F[Score 0–100]
    F --> G[🔔 Alerte]
```

### Score de fatigue

| Signal | Points |
|---|---|
| Yeux / PERCLOS | jusqu'à **60** |
| Bâillements récents | jusqu'à **20** |
| Inclinaison maintenue | jusqu'à **10** |

| Niveau | Condition | Réaction |
|---|---|---|
| 🟢 Normal | score < 25 | Aucune alerte |
| 🟠 Attention | score ≥ 25 | Message « ATTENTION » |
| 🔴 Alerte forte | score ≥ 55 | Alerte et bip (au plus un toutes les 5 s) |

> Une fermeture continue des yeux pendant **0,7 s** déclenche directement le niveau fort.
> Les seuils sont dans `config/dms_thresholds.json`.

---

## ⚙️ Installation

```bash
git clone <url-du-depot>
cd <nom-du-depot>

python -m venv venv
source venv/bin/activate        # Windows : venv\Scripts\activate

pip install -r requirements.txt
python scripts/download_model.py
```

## 🚀 Utilisation

### Démo webcam

```bash
python scripts/run_webcam.py
```

> 💡 Au démarrage, regardez la caméra pendant **3 secondes**, yeux ouverts et bouche fermée. Appuyez sur **Q** pour quitter.

| Option | Effet |
|---|---|
| `--camera 1` | Choisir une autre caméra |
| `--night-mode` | Activer l'amélioration en faible éclairage |
| `--record-output results/demo.mp4` | Enregistrer la séance |

### Analyse d'une vidéo

```bash
python scripts/run_video.py --video "chemin/vers/video.mp4"
```

La copie annotée est enregistrée dans `results/annotated_<nom>.mp4`.

<details>
<summary><b>Options de calibration et de son</b></summary>

<br>

Par défaut, les 3 premières secondes servent à calibrer et ne sont pas évaluées.

| Option | Effet |
|---|---|
| `--calibration-video "neutre.mp4"` | Calibrer avec une vidéo neutre du même conducteur |
| `--calibration-start 21` | Calibrer à partir de la seconde 21 |
| `--sound` | Entendre les bips pendant la lecture |

</details>

---

## 🔬 Comparaison sur le dataset DDD

| Modèle | Entrée | Apprentissage |
|---|---|---|
| **A.** MediaPipe + règles | EAR, MAR, pose | 3 seuils calibrés sur le train |
| **B.** Random Forest sur HOG | Image 64×64 en niveaux de gris | Sans poids pré-entraînés |
| **C.** Random Forest sur indicateurs | EAR, MAR, pitch, yaw, roll | Entraîné sur les mesures de A |

```bash
# Compte Kaggle et ~/.kaggle/kaggle.json requis
python scripts/download_data.py

python -m src.compare --max-per-class 3000 --robustness
```

Sans compte Kaggle, copiez les dossiers `Drowsy` et `Non Drowsy` dans `data/dataset/`.
Option : `--no-mediapipe` lance uniquement le Random Forest sur HOG.

## 📈 Résultats

### Classification image par image

3 000 images par classe, découpage 70 / 15 / 15.

| Modèle | Exactitude | Précision | Rappel | F1 | AUC |
|---|---|---|---|---|---|
| A. MediaPipe + règles | 0,597 | 0,567 | 0,816 | 0,669 | 0,664 |
| B. RF sur HOG | 0,998 | 0,998 | 0,998 | 0,998 | 1,000 |
| C. RF sur indicateurs | 0,939 | 0,932 | 0,947 | 0,939 | 0,983 |

> ⚠️ **Le score de B est à interpréter avec prudence.** Le découpage est aléatoire : des images presque identiques d'une même personne peuvent se trouver dans l'entraînement et dans le test (fuite de données).

### Robustesse (F1, classe somnolent)

| Modèle | Normal | Faible lumière | Flou | Reflet |
|---|---|---|---|---|
| A | 0,669 | 0,606 | 0,669 | 0,662 |
| B | 0,998 | 0,994 | 0,998 | 0,998 |
| C | 0,939 | 0,834 | 0,893 | 0,776 |

### Détection d'épisodes sur vidéos annotées

| Mode | Précision | Rappel | Délai moyen | Fausses alertes/min | FPS |
|---|---|---|---|---|---|
| Normal | 81,1 % | 58,9 % | 1,10 s | 0,963 | 40,4 |
| Nuit (CLAHE) | 83,3 % | 54,8 % | 1,09 s | 0,751 | 26,7 |

L'objectif de 15 images/s est atteint, mais plus de quatre épisodes sur dix sont manqués.

<details>
<summary><b>Voir les graphiques</b></summary>

<br>

![Matrices de confusion](results/confusion_matrices.png)
![Courbes ROC](results/roc.png)
![Robustesse](results/robustness_f1.png)
![Importance des indicateurs](results/feature_importance.png)

</details>

---

## 🎬 Évaluation sur vos vidéos

**1. Annoter les épisodes**

```bash
python scripts/annotate_videos.py --video "video.mp4" --person P01 --glasses no --lighting normal
```

`S` début · `E` fin · `A` aucun épisode · `Q` quitter

**2. Vérifier `data/annotations.csv`**

```csv
video,episode_start_s,episode_end_s
data/videos/personne1.mp4,12.5,20.0
data/videos/personne2.mp4,,
```

**3. Lancer l'évaluation**

```bash
python scripts/evaluate_annotated_videos.py --annotations data/annotations.csv --max-alert-delay 5
```

### Étude obligatoire : lunettes et faible éclairage
Utiliser cette séquence après avoir complété les annotations et les métadonnées de revue :

```powershell
# 1. Valider les groupes et compter les épisodes sans lancer l'inférence.
python scripts/evaluate_glasses_robustness.py --plan-only

# 2. Mesurer la luminosité des vidéos retenues.
python scripts/measure_video_luminance.py

# 3. Évaluer le mode normal et le mode nuit (CLAHE).
python scripts/evaluate_glasses_robustness.py
```

Le script exclut les épisodes commençant pendant les 3 secondes de calibration,
évalue séparément les personnes avec et sans lunettes, puis compare les performances
avec le prétraitement nuit désactivé et activé. Les sorties sont écrites dans
`results/robustesse_lunettes/`.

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

Une alerte compte pour un épisode si elle commence au plus 5 s après son début. Pour comparer avec le mode nuit, relancez avec `--night-mode` et un autre fichier de sortie.

---

## 📁 Structure du projet

```text
.
├── src/
│   ├── calibration.py          # Calibration par conducteur
│   ├── compare.py              # Comparaison des modèles
│   ├── config.py               # Configuration
│   ├── data.py                 # Chargement des données
│   ├── evaluation.py           # Évaluation
│   ├── fatigue.py              # Score et niveaux d'alerte
│   ├── features_hog.py         # Descripteurs HOG
│   ├── features_mediapipe.py   # EAR, MAR, pose
│   ├── models.py               # Modèles
│   ├── performance.py          # Mesure des performances
│   ├── pipeline.py             # Chaîne de traitement
│   ├── temporal.py             # Logique temporelle
│   └── video_enhancement.py    # Mode nuit (CLAHE)
├── scripts/                    # Téléchargement, démo, annotation, évaluation
├── tests/                      # Tests unitaires
├── config/                     # Seuils du DMS
├── requirements.txt
└── README.md
```

## ✅ Tests

```bash
python -m pytest tests -q
```

Test rapide sans Kaggle (données factices, résultats sans valeur) :

```bash
python scripts/make_mock_dataset.py
python -m src.compare --no-mediapipe
```

Supprimez ensuite le dossier factice `data/dataset/`.

---

## 🚧 Limites

- Les épisodes de fatigue sont simulés, avec très peu de participants.
- Les reflets sur les lunettes et le faible éclairage peuvent dégrader la détection.
- Les seuils n'ont pas été validés sur de vraies situations de somnolence.
- La calibration suppose un conducteur éveillé au démarrage.

> ⚠️ **Ce prototype n'est pas un dispositif de sécurité certifié.**

## 🔭 Perspectives

Caméra infrarouge · CNN sur la région des yeux avec découpage par sujet · essais avec plus de conducteurs · portage sur Raspberry Pi

---

<div align="center">

## 👥 Équipe

**TAOSSI Salma** · **AIT OUBARKA Brahim**

Encadrante : **Pr. EL MOURABIT Ilham**

Filière ISERT · FST Mohammedia · Université Hassan II de Casablanca · 2026–2027

</div>