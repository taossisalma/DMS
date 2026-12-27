# Évaluation vidéo DSM_Dataset-HDTV720

Calibration : les 5 premières secondes de chaque vidéo, au moins 30 mesures valides.
Un événement est compté une fois par séquence continue : bâillement MAR confirmé (1,5 s), fermeture des yeux (1 s), pose (2 s).
Les événements des autres types sont rapportés séparément et ne sont pas qualifiés de faux positifs.

| Catégorie | Sexe | Vidéos | Détectées | Taux | Événements requis |
|---|---:|---:|---:|---:|---|
| Yawning | Female | 32 | 29 | 90.6% | bâillement |

## Vidéos manquées

- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043083_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043088_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043107_720.mp4` (Yawning, Female)

## Calibration sans visage visible durant les 5 premières secondes

- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043065_720.mp4` — 122 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043066_720.mp4` — 76 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043086_720.mp4` — 124 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043088_720.mp4` — 121 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043094_720.mp4` — 122 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043095_720.mp4` — 87 mesures valides
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043107_720.mp4` — 36 mesures valides

## Limites

Cette évaluation ne mesure ni le délai ni les fausses alertes par minute et ne remplace pas l'évaluation par épisodes annotés.
Les étiquettes viennent du nom du dossier, pas d'une annotation humaine : elles ne constituent pas une vérité terrain temporelle.
La durée de calibration de 5 s est exclue de l'analyse. Les seuils existants sont utilisés tels quels; aucun réglage n'a été effectué.
Les dossiers Male/Female sont des catégories de corpus, pas des identifiants de personne. Les identifiants P… sont des noms de fichiers, pas des sujets; ils ne permettent pas un split réglage/test par personne.
