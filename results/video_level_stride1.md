# Évaluation vidéo DSM_Dataset-HDTV720

Calibration : les 5 premières secondes de chaque vidéo, au moins 30 mesures valides.
Cadence d'échantillonnage d'évaluation : une image sur 1 (environ 25.0 échantillons/s pour les vidéos du corpus à 25 FPS; calibration à pleine cadence). Ce chiffre n'est pas le débit d'inférence mesuré. Les durées des événements restent exprimées en secondes.
Un événement est compté une fois par séquence continue : bâillement MAR confirmé (1,5 s), fermeture des yeux (1 s), pose (2 s).
Les événements des autres types sont rapportés séparément et ne sont pas qualifiés de faux positifs.

| Catégorie | Sexe | Vidéos | Détectées | Taux | Événements requis |
|---|---:|---:|---:|---:|---|
| Yawning | Tous | 107 | 92 | 86.0% | bâillement |
| Yawning | Female | 59 | 49 | 83.1% | bâillement |
| Yawning | Male | 48 | 43 | 89.6% | bâillement |
| Microsleep | Tous | 19 | 17 | 89.5% | fermeture yeux |
| Microsleep | Female | 8 | 6 | 75.0% | fermeture yeux |
| Microsleep | Male | 11 | 11 | 100.0% | fermeture yeux |

## Vidéos manquées

- `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043114_720.mp4` (Microsleep, Female)
- `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043129_720.mp4` (Microsleep, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042777_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043083_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043088_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043107_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043112_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043117_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043119_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043120_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043121_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043130_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042749_720.mp4` (Yawning, Male)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042750_720.mp4` (Yawning, Male)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042764_720.mp4` (Yawning, Male)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043077_720.mp4` (Yawning, Male)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043081_720.mp4` (Yawning, Male)

## Images sans visage détecté durant la calibration (5 premières secondes)

Le drapeau est activé si au moins une image de calibration n'a pas fourni de landmarks valides; le taux ci-dessous distingue une absence ponctuelle d'une visibilité faible.

- `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043089_720.mp4` — 124/125 images valides (99.2%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042777_720.mp4` — 119/125 images valides (95.2%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042778_720.mp4` — 115/125 images valides (92.0%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042779_720.mp4` — 106/125 images valides (84.8%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042780_720.mp4` — 104/125 images valides (83.2%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042788_720.mp4` — 121/125 images valides (96.8%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042789_720.mp4` — 123/125 images valides (98.4%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042790_720.mp4` — 124/125 images valides (99.2%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042791_720.mp4` — 117/125 images valides (93.6%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043065_720.mp4` — 122/125 images valides (97.6%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043066_720.mp4` — 76/125 images valides (60.8%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043086_720.mp4` — 124/125 images valides (99.2%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043088_720.mp4` — 121/125 images valides (96.8%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043094_720.mp4` — 122/125 images valides (97.6%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043095_720.mp4` — 87/125 images valides (69.6%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043107_720.mp4` — 36/125 images valides (28.8%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043130_720.mp4` — 124/125 images valides (99.2%)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043132_720.mp4` — 123/125 images valides (98.4%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042749_720.mp4` — 101/120 images valides (84.2%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042754_720.mp4` — 110/125 images valides (88.0%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042758_720.mp4` — 122/125 images valides (97.6%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042760_720.mp4` — 119/125 images valides (95.2%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042761_720.mp4` — 103/125 images valides (82.4%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042766_720.mp4` — 124/125 images valides (99.2%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042768_720.mp4` — 111/125 images valides (88.8%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042769_720.mp4` — 123/125 images valides (98.4%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042770_720.mp4` — 122/125 images valides (97.6%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042771_720.mp4` — 123/125 images valides (98.4%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042773_720.mp4` — 59/125 images valides (47.2%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042775_720.mp4` — 89/125 images valides (71.2%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042776_720.mp4` — 90/125 images valides (72.0%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042781_720.mp4` — 124/125 images valides (99.2%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042782_720.mp4` — 120/125 images valides (96.0%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042784_720.mp4` — 35/125 images valides (28.0%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042785_720.mp4` — 120/125 images valides (96.0%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042794_720.mp4` — 122/125 images valides (97.6%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042800_720.mp4` — 123/125 images valides (98.4%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043077_720.mp4` — 121/125 images valides (96.8%)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043080_720.mp4` — 122/125 images valides (97.6%)

## Limites

Cette évaluation ne mesure ni le délai ni les fausses alertes par minute et ne remplace pas l'évaluation par épisodes annotés.
Les étiquettes viennent du nom du dossier, pas d'une annotation humaine : elles ne constituent pas une vérité terrain temporelle.
La durée de calibration de 5 s est exclue de l'analyse. Les seuils existants sont utilisés tels quels; aucun réglage n'a été effectué.
Les dossiers Male/Female sont des catégories de corpus, pas des identifiants de personne. Les identifiants P… sont des noms de fichiers, pas des sujets; ils ne permettent pas un split réglage/test par personne.
Quand un registre fiable des personnes sera disponible, une répartition reproductible recommandée est 80 % réglage / 20 % test par personne, avec graine fixe 42; toutes les vidéos d'une même personne doivent rester dans un seul groupe. Sans ce registre, aucun split valide par sujet n'est possible.
