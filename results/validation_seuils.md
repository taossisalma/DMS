# Validation des seuils DMS

## Décision

**Seuils non validés indépendamment.** Le critère provisoire retenu est un rappel d'au moins 0,80. Le résultat le plus récent disponible (`results/confirmed_eye_hold_070_metrics.csv`) donne un rappel de 0,589 pour les alertes fortes et de 0,288 pour le premier avertissement visuel `warning/high`. Les deux résultats échouent au critère. La configuration courante a été choisie après des essais sur ces mêmes vidéos; ces chiffres sont donc des résultats de réglage, pas un test indépendant.

## Résultats

| Niveau évalué | Épisodes | Alertes | TP | FP | Manqués | Précision | Rappel | Délai moyen | Délai médian | FP/min |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Alerte forte (`high`) | 73 | 53 | 43 | 10 | 30 | 81,1 % | 58,9 % | 1,10 s | 0,48 s | 0,963 |
| Premier avertissement (`warning` ou `high`) | 73 | 29 | 21 | 8 | 52 | 72,4 % | 28,8 % | 1,06 s | 0,52 s | 0,771 |

Les colonnes génériques `alerts`, `precision`, `recall`, etc. désignent le niveau `high`. Les colonnes `warning_*` mesurent le premier passage de `normal` à `warning` ou `high`. Un avertissement qui commence avant le début annoté n'est pas associé à l'épisode, car le délai défini est compris entre 0 et 5 s.

## Protocole et correction de l'appariement

- Évaluation sur `data/annotations_eval.csv`, avec `--max-alert-delay 5`.
- 8 vidéos retenues après exclusion des vidéos contenant au moins un épisode qui commence pendant les 5 s de calibration; 73 épisodes et une vidéo explicitement annotée sans épisode.
- Configuration évaluée : calibration 3 s, PERCLOS 20 s, seuils warning/high 25/55, fermeture des yeux maintenue 0,70 s.
- Le candidat 0,70 s provient des essais de paramètres consignés dans `results/controlled_parameter_experiments_v3.csv`; le même jeu d'annotations sert au réglage et à l'évaluation. Il n'existe pas de test tenu à l'écart.
- L'évaluateur rapporte séparément les alertes fortes et les avertissements visuels. Le débit mesuré sur ces vidéos hors ligne est d'environ 40 FPS; ce n'est pas une mesure de la webcam en direct.
- L'appariement alerte-épisode associe désormais les alertes chronologiquement à l'épisode éligible le plus ancien, afin de maximiser le nombre de paires. Le délai reste calculé depuis le temps vidéo.

## Limites

- Les 8 vidéos écartées ne sont pas évaluées : leurs épisodes commencent avant la fin de la calibration. Il faudrait un extrait neutre distinct du même conducteur pour les réintégrer proprement.
- Les identifiants de personne ne sont pas établis. Les `P02`… saisis dans les métadonnées ne permettent pas un split par sujet tant qu'ils ne correspondent pas à des identités réellement vérifiées. Il n'y a donc pas de test indépendant par personne et ces résultats ne constituent pas une validation scientifique des seuils.
- Les épisodes sont annotés manuellement dans des vidéos mises en scène; ils ne démontrent pas la détection de fatigue réelle au volant.
- Les fausses alertes/minute et les délais sont calculés sur ce petit sous-ensemble annoté. Les conditions lunettes/éclairage ne sont ni équilibrées ni documentées pour l'ensemble du corpus.
- Le score actuel donne au bâillement seul au plus 20 points alors que `warning` commence à 25; un bâillement seul ne déclenche donc pas d'avertissement. Modifier ces poids exige un jeu de réglage séparé et un test par personne non vu.

CSV évalué : `results/confirmed_eye_hold_070_metrics.csv`. Les résultats précédents de `results/annotated_video_metrics.csv` correspondent à une configuration antérieure.
