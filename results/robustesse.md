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
