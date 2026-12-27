# Validation des seuils DMS

## Décision

**Seuils non validés.** Le critère provisoire retenu est un rappel d'au moins 0,80. Sur les vidéos évaluables, le rappel est de 0,425 pour les alertes fortes et de 0,356 pour le premier avertissement visuel `warning/high`. Les deux résultats échouent au critère. Aucun seuil n'a été réglé sur ces données.

## Résultats

| Niveau évalué | Épisodes | Alertes | TP | FP | Manqués | Précision | Rappel | Délai moyen | Délai médian | FP/min |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Alerte forte (`high`) | 73 | 35 | 31 | 4 | 42 | 88,6 % | 42,5 % | 1,21 s | 0,60 s | 0,385 |
| Premier avertissement (`warning` ou `high`) | 73 | 31 | 26 | 5 | 47 | 83,9 % | 35,6 % | 1,33 s | 0,64 s | 0,482 |

Les colonnes génériques historiques `alerts`, `precision`, `recall`, etc. dans `annotated_video_metrics.csv` désignent le niveau `high`. Les colonnes `warning_*` mesurent le premier passage de `normal` à `warning` ou `high`. Un avertissement qui commence avant le début annoté n'est pas associé à l'épisode, car le délai défini est compris entre 0 et 5 s.

## Protocole et correction de l'appariement

- Évaluation sur `data/annotations_eval.csv`, avec `--max-alert-delay 5`.
- 8 vidéos retenues après exclusion des vidéos contenant au moins un épisode qui commence pendant les 5 s de calibration; 73 épisodes et une vidéo explicitement annotée sans épisode.
- L'évaluateur conserve la calibration, le score et les seuils actuels. Il rapporte séparément les alertes fortes et les avertissements visuels.
- L'appariement alerte-épisode associe désormais les alertes chronologiquement à l'épisode éligible le plus ancien, afin de maximiser le nombre de paires. Le délai reste calculé depuis le temps vidéo.

## Limites

- Les 8 vidéos écartées ne sont pas évaluées : leurs épisodes commencent avant la fin de la calibration. Il faudrait un extrait neutre distinct du même conducteur pour les réintégrer proprement.
- Les identifiants de personne ne sont pas établis. Les `P02`… saisis dans les métadonnées ne permettent pas un split par sujet tant qu'ils ne correspondent pas à des identités réellement vérifiées. Il n'y a donc pas de test indépendant par personne et ces résultats ne constituent pas une validation scientifique des seuils.
- Les épisodes sont annotés manuellement dans des vidéos mises en scène; ils ne démontrent pas la détection de fatigue réelle au volant.
- Les fausses alertes/minute et les délais sont calculés sur ce petit sous-ensemble annoté. Les conditions lunettes/éclairage ne sont ni équilibrées ni documentées pour l'ensemble du corpus.
- Le score actuel donne au bâillement seul au plus 25 points alors que `warning` commence à 35; un ou deux bâillements sans autre indicateur ne peuvent donc pas déclencher d'avertissement. Modifier ces poids exige un jeu de réglage séparé et un test par personne non vu.

CSV détaillé par vidéo : `results/annotated_video_metrics.csv`.
