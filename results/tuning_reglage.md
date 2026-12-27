# Réglage des seuils — vidéos de réglage uniquement

Source unique : `data/annotations_eval.csv` (8 vidéos, 73 épisodes).
Recherche reproductible : 1000 configurations, graine 42. Les vidéos exclues de ce CSV n'ont pas été lues.
Critère de sélection : rappel maximal parmi les configurations avec ≤1 fausse alerte/minute; départage par précision puis délai moyen.
Aucun résultat de test n'est calculé ici.

## Configuration retenue

- Rappel réglage : 54.8% (40/73)
- Précision réglage : 80.0%
- Fausses alertes/min : 0.963
- Délai moyen : 1.1780000000000004 s

Ces résultats décrivent la recherche de 1000 configurations et ne sont pas une validation indépendante. Une expérience ultérieure a comparé plusieurs durées de fermeture des yeux sur le même jeu d'annotations; la configuration courante utilise 0,70 s (résultats dans `results/controlled_parameter_experiments_v3.csv`), et non les 0,75 s de cette recherche initiale. Les métriques correspondantes restent des résultats de réglage, pas un test indépendant. L'identité des personnes reste à vérifier avant toute interprétation par sujet.
Configuration courante dans `config/dms_thresholds.json`; grille initiale dans `results/tuning_reglage.csv`.

| Paramètre | Valeur retenue |
|---|---:|
| warning_threshold | 25 |
| high_threshold | 55 |
| eye_closed_hold_seconds | 0.75 |
| yawn_hold_seconds | 0.75 |
| pose_hold_seconds | 2.0 |
| pose_deviation_degrees | 30 |
| eye_score_max | 60 |
| yawn_score_max | 20 |
| pose_score_max | 10 |
| perclos_window_seconds | 20.0 |
