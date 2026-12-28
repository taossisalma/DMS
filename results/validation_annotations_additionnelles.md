# Evaluation des annotations complementaires

## Protocole

`data/annotations_additional.csv` contient 138 episodes manuellement marques sur 13 videos : 90 episodes dans 7 videos sources du dataset et 48 episodes dans 6 demos webcam deja incrustees avec l'overlay DMS. Les demos webcam ne sont pas incluses dans les metriques ci-dessous, car elles ne sont pas des entrees brutes du detecteur.

L'evaluateur a ete lance une fois sur les 7 sources brutes, avec les seuils courants inchanges et `--max-alert-delay 5`. Deux episodes de `P1043089_720.mp4` commencent avant la calibration de 3 s (0,80 s et 2,64 s); ils sont exclus. Le total evalue est donc 88 episodes. Le mode nuit n'etait pas active.

## Resultats

F1 est calcule a partir des comptes TP, FP et FN : `2*TP / (2*TP + FP + FN)`. Les taux et delais viennent de `results/annotated_additional_dataset_metrics.csv`.

| Video | Episodes | TP | FP | FN | Precision | Rappel | F1 | Delai moyen | FA/min | Visage detecte | FPS traitement |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| P1043089 | 24 | 1 | 0 | 23 | 100,0 % | 4,2 % | 8,0 % | 4,36 s | 0,000 | 99,0 % | 44,1 |
| P1043106 | 21 | 7 | 1 | 14 | 87,5 % | 33,3 % | 48,3 % | 2,65 s | 0,496 | 98,9 % | 45,2 |
| P1043115 | 22 | 7 | 7 | 15 | 50,0 % | 31,8 % | 38,9 % | 1,20 s | 3,523 | 99,8 % | 46,5 |
| P1043129 | 11 | 1 | 0 | 10 | 100,0 % | 9,1 % | 16,7 % | 3,28 s | 0,000 | 99,5 % | 46,6 |
| P1042748 | 3 | 1 | 0 | 2 | 100,0 % | 33,3 % | 50,0 % | 0,24 s | 0,000 | 99,9 % | 44,2 |
| P1042774 | 4 | 2 | 0 | 2 | 100,0 % | 50,0 % | 66,7 % | 2,12 s | 0,000 | 100,0 % | 43,7 |
| P1042775 | 3 | 1 | 0 | 2 | 100,0 % | 33,3 % | 50,0 % | 1,80 s | 0,000 | 93,3 % | 45,8 |
| **Total** | **88** | **20** | **8** | **68** | **71,4 %** | **22,7 %** | **34,5 %** | **2,04 s** | **0,816** | **99,1 %** | **45,4** |

## Limites

- Le rappel sur cet ajout est de 22,7 %, sous le critere provisoire de 80 %; les seuils restent non valides.
- Les identifiants de sujet ne sont pas verifies. Ces sept videos ne constituent donc pas un test independant par personne.
- Les conditions lunettes et eclairage des sept sources dataset ne sont pas renseignees de maniere suffisante pour remplir la matrice de robustesse.
- Le FPS rapporte est celui du traitement video hors ligne, pas un nouveau test webcam en direct.
- Les episodes sont simules et annotent des comportements visibles; ils ne representent pas une fatigue reelle au volant.
- Les 48 episodes des demos webcam de Salma et Brahim sont consignes dans `data/annotations_additional.csv`, mais ne sont pas evalues ici car ces MP4 contiennent deja l'overlay DMS et certains affichent une fenetre PERCLOS differente.
- `P1043077_720.mp4` reste dans `annotations_test.csv`; il n'a pas ete utilise dans cette evaluation ni pour regler les seuils.
