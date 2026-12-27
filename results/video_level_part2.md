# Évaluation vidéo DSM_Dataset-HDTV720

Calibration : les 5 premières secondes de chaque vidéo, au moins 30 mesures valides.
Un événement est compté une fois par séquence continue : bâillement MAR confirmé (1,5 s), fermeture des yeux (1 s), pose (2 s).
Les événements des autres types sont rapportés séparément et ne sont pas qualifiés de faux positifs.

| Catégorie | Sexe | Vidéos | Détectées | Taux | Événements requis |
|---|---:|---:|---:|---:|---|
| Yawning | Female | 14 | 8 | 57.1% | bâillement |
| Yawning | Male | 18 | 15 | 83.3% | bâillement |

## Vidéos manquées

- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043112_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043117_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043119_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043120_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043121_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043130_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042749_720.mp4` (Yawning, Male)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042750_720.mp4` (Yawning, Male)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042764_720.mp4` (Yawning, Male)

## Calibration sans visage visible durant les 5 premières secondes

- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043130_720.mp4` — 124 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043132_720.mp4` — 123 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042749_720.mp4` — 101 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042754_720.mp4` — 110 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042758_720.mp4` — 122 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042760_720.mp4` — 119 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042761_720.mp4` — 103 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042766_720.mp4` — 124 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042768_720.mp4` — 111 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042769_720.mp4` — 123 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042770_720.mp4` — 122 mesures valides

## Limites

Cette évaluation ne mesure ni le délai ni les fausses alertes par minute et ne remplace pas l'évaluation par épisodes annotés.
Les étiquettes viennent du nom du dossier, pas d'une annotation humaine : elles ne constituent pas une vérité terrain temporelle.
La durée de calibration de 5 s est exclue de l'analyse. Les seuils existants sont utilisés tels quels; aucun réglage n'a été effectué.
Les dossiers Male/Female sont des catégories de corpus, pas des identifiants de personne. Les identifiants P… sont des noms de fichiers, pas des sujets; ils ne permettent pas un split réglage/test par personne.
