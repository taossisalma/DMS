# Étude de robustesse aux lunettes

## Périmètre et protocole

Contrôle de luminosité préalable (moyenne gris plein cadre, 0–255) : night n=16, étendue 47.977–60.890, médiane 52.718; nuit=57.205; faible=54.564. La valeur `nuit` tombe dans l'étendue `night`, conformément au regroupement validé.
Le groupe comparatif validé est `night` + `nuit`; `faible` est exclu de la comparaison principale faute de clip sans lunettes apparié. La moyenne plein cadre est sensible au contenu de l'image et ne constitue pas une mesure photométrique de la seule scène.
L'évaluation traite chaque image vidéo; calibration individuelle sur les 3 premières secondes, puis alertes fortes appariées à un épisode si elles surviennent dans les 5 s après son début. Même protocole et mêmes vidéos/épisodes en mode nuit désactivé et activé.
Mode nuit = CLAHE de `prepare_frame`; il ne change pas les seuils de fatigue. La configuration active `dms_thresholds.json` est identique à `dms_thresholds_FINAL.json`.

Vidéos du groupe : 17 (15 sans lunettes, 2 avec lunettes).
Épisodes évalués après exclusions de calibration : 138.
Épisodes exclus car leur début précède 3 s : 5 (sans lunettes : 4, avec lunettes : 1).
Vidéos hors groupe comparatif : 1; épisodes annotés hors comparaison : 15.

La vidéo P1043122 reste classée sans lunettes avec une confiance visuelle moyenne.
L'épisode P1043077 (2,04–6,36 s) commence pendant la calibration et est exclu entièrement; sa portion après 3 s est masquée du compte des fausses alertes et de la durée d'exposition. La présence de fatigue dans la fenêtre de calibration peut néanmoins influencer la calibration de cette vidéo.

## Résultats agrégés

| Lunettes | Mode nuit | Vidéos | Épisodes | Visage détecté | EAR médian ouvert* | Précision high | Rappel high | F1 high | Délai moyen (s) | FA/min | FPS traitement |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no | false | 15 | 119 | 98.8% | 0.311 | 76.7% | 55.5% | 64.4% | 1.068 | 1.084 | 33.144 |
| yes | false | 2 | 19 | 98.6% | 0.281 | 50.0% | 26.3% | 34.5% | 0.264 | 2.043 | 33.769 |
| no | true | 15 | 119 | 98.5% | 0.313 | 71.4% | 54.6% | 61.9% | 0.939 | 1.409 | 20.039 |
| yes | true | 2 | 19 | 96.7% | 0.277 | 60.0% | 31.6% | 41.4% | 0.220 | 1.634 | 22.011 |

*EAR médian calculé sur les images hors épisodes annotés où EAR est au-dessus du seuil individuel de fermeture calibré. C'est un proxy algorithmique d'yeux ouverts, pas une annotation humaine frame par frame.
Le FPS indiqué est le débit de traitement mesuré pendant l'inférence hors webcam (images traitées / temps écoulé), pas le FPS réel d'une session caméra.
Les résultats sont descriptifs, non une évaluation indépendante. Les mêmes données ont servi à ajuster le système; les identités n'ont pas été vérifiées et le risque de fuite entre ensembles demeure.

## Vidéos exclues pour éclairage non comparable

- `P1042772_720.mp4` (faible) : 15 épisodes non évalués; aucun contrôle sans lunettes dans cette condition.

Aucune vidéo synthétique ou réelle à faible éclairage n'a été mélangée à ce groupe. `robustesse.csv` et les annotations originales n'ont pas été modifiés.
