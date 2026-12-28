# Robustesse au faible éclairage — comparaison du mode nuit

## Protocole

Les mêmes 8 vidéos et 73 épisodes de `data/annotations_eval.csv` ont été évalués avec la configuration courante, une fois sans amélioration d'image et une fois avec `--night-mode` (CLAHE). Les annotations, le seuil d'association de 5 s et les autres paramètres restent identiques.

Les 8 vidéos sont étiquetées `nuit` ou `nuit et faible` dans `data/video_metadata.csv`. Aucune n'est étiquetée avec lunettes; ce résultat ne mesure donc pas la robustesse aux lunettes.

## Résultats agrégés

| Mode | Précision alerte forte | Rappel alerte forte | Délai moyen | Fausses alertes/min | FPS vidéo mesuré |
|---|---:|---:|---:|---:|---:|
| Normal | 81,1 % | 58,9 % | 1,10 s | 0,963 | 40,4 |
| Nuit (CLAHE) | 83,3 % | 54,8 % | 1,09 s | 0,751 | 26,7 |

Sur cet échantillon nocturne, CLAHE réduit les fausses alertes/minute et augmente légèrement la précision, mais le rappel baisse de 4,1 points. Le FPS mesuré reste supérieur à 15 pour le traitement vidéo hors ligne; il ne prouve pas le débit de la webcam en direct.

## Limites

- Petit échantillon de 8 vidéos, provenant du même jeu d'annotations utilisé pour régler les seuils; pas de test indépendant par personne.
- Comparaison du prétraitement sur des vidéos déjà étiquetées nuit, pas une comparaison contrôlée jour/nuit.
- Robustesse aux lunettes non mesurée sur cet échantillon. Il faut encore annoter et évaluer des vidéos comparables avec et sans lunettes avant de conclure sur cette exigence.

CSV détaillés : `results/confirmed_eye_hold_070_metrics.csv` (normal) et `results/annotated_video_metrics_night.csv` (CLAHE).
## Additional user webcam demos (Salma and Brahim)

Six additional MP4 files were inspected. Each already has the DMS interface burned into the video. The table records the midpoint image only; the displayed FPS value is a single reading, not a clip average.

| Video | Conditions stated | Duration | Source FPS | Displayed FPS at midpoint | Midpoint level | Face/478 landmarks at midpoint | Night mode shown |
|---|---|---:|---:|---:|---|---|---|
| `demo_nuit_avec_lunettes_v2.mp4` | Salma; night; glasses | 158.77 s | 30 | 29.5 | ATTENTION | yes | yes |
| `demo_nuit_sans_lunettes_salma.mp4` | Salma; night; no glasses | 169.63 s | 30 | 29.5 | NORMAL | yes | no |
| `brahim_sans_lunette.mp4` | Brahim; no glasses in filename; lighting unspecified | 67.63 s | 30 | 29.9 | HIGH ALERT | yes | no |
| `eclairage_avec_lunette_brahim.mp4` | Brahim; glasses; lighting type unspecified | 66.20 s | 30 | 31.3 | ATTENTION | yes | no |
| `2b_video_avec eclairage_sans lune_brahim.mp4` | Brahim; glasses label ambiguous; lighting type unspecified | 70.20 s | 30 | 29.9 | HIGH ALERT | yes | no |
| `2b_video_nuit_brahim.mp4` | Brahim; night; glasses unspecified | 16.63 s | 30 | 19.3 | ATTENTION | yes | yes |

Manual temporal annotations now exist for these six files: 48 episodes total, with two starts before 3 s. Their DMS overlay is already burned into the videos, so they are not included in the detector evaluation. Counts are in `data/annotations_additional.csv`; no precision, recall, F1, delay, or false-alarm rate is claimed for these demos.

Detailed file inventory: `results/robustesse_videos_nouvelles_inventaire.csv`. Lighting words in filenames are not photometric measurements and do not fully classify the normal/low-light conditions.
## Dataset annotated exports provided

Thirteen annotated exports were also checked against the original dataset paths and annotation CSVs. Their source videos exist in `DSM_Dataset-HDTV720`; the exports themselves have the DMS overlay and are not used to recompute detector metrics.

- Four exports map to `annotations_eval.csv`, with 47 annotated episodes total: `P1042787` (10), `P1042756` (17), `P1042785` (3), and `P1043067` (17).
- `P1043114` maps to `annotations_eval.csv` as an explicitly episode-free video.
- `P1043077` maps to `annotations_test.csv` with 3 episodes. It remains test data and was not used for tuning. Its first episode starts at 2.04 s, inside the 3 s calibration interval, so a complete test needs a separate neutral calibration source for that driver.
- Seven other dataset exports now have 90 manually annotated episodes in `annotations_additional.csv`: `P1042748` (3), `P1042775` (3), `P1042774` (4), `P1043129` (11), `P1043115` (22), `P1043106` (21), and `P1043089` (26). Two episodes in `P1043089` start before calibration and were excluded from the added evaluation.

The seven raw dataset sources were evaluated once with the current thresholds and no tuning. Results are in `results/annotated_additional_dataset_metrics.csv` and summarized in `results/validation_annotations_additionnelles.md`. The detailed file inventory is in `results/robustesse_videos_nouvelles_inventaire.csv`.
## Mesure faible eclairage avec lunettes

La video source `P1042772_720.mp4` est notee lunettes oui / eclairage faible dans `data/video_metadata.csv`. Ses 15 episodes annotes ont ete evalues avec les seuils actuels, une fois sans mode nuit et une fois avec CLAHE. Il s'agit d'une seule video sans controle sans lunettes dans la meme condition.

| Mode nuit | Visage detecte | Precision high | Rappel high | Delai moyen | FA/min | FPS traitement hors ligne |
|---|---:|---:|---:|---:|---:|---:|
| desactive | 95,9 % | 92,9 % | 86,7 % | 0,61 s | 0,495 | 44,1 |
| active | 94,1 % | 76,5 % | 86,7 % | 0,55 s | 1,980 | 29,4 |

Ces chiffres sont descriptifs pour ce seul clip; ils ne suffisent pas a conclure sur la robustesse generale. Les deux lignes correspondantes sont renseignees dans `results/robustesse.csv`; les six autres cases normal/faible x lunettes restent non mesurees.