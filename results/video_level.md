# Évaluation vidéo DSM_Dataset-HDTV720

Calibration : les 5 premières secondes de chaque vidéo, au moins 30 mesures valides.
Cadence d'échantillonnage : une image sur 5 après calibration; ce n'est pas le débit d'inférence mesuré. Les événements sont chronométrés en secondes vidéo.
Seuils inchangés : bâillement confirmé après 1,5 s, fermeture des yeux après 1 s, pose maintenue après 2 s.
Les autres types d'événements sont rapportés sans les compter comme faux positifs.

| Catégorie | Sexe | Vidéos | Détectées | Taux | IC Wilson 95 % | Événement cible |
|---|---|---:|---:|---:|---:|---|
| Yawning | Tous | 107 | 89 | 83.2% | [75.0%, 89.1%] | bâillement |
| Yawning | Female | 59 | 46 | 78.0% | [65.9%, 86.6%] | bâillement |
| Yawning | Male | 48 | 43 | 89.6% | [77.8%, 95.5%] | bâillement |
| Microsleep | Tous | 19 | 17 | 89.5% | [68.6%, 97.1%] | fermeture des yeux |
| Microsleep | Female | 8 | 6 | 75.0% | [40.9%, 92.9%] | fermeture des yeux |
| Microsleep | Male | 11 | 11 | 100.0% | [74.1%, 100.0%] | fermeture des yeux |

## Vidéos manquées

- `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043114_720.mp4` (Microsleep, Female)
- `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043129_720.mp4` (Microsleep, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042777_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043072_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043083_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043088_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043094_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043107_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043112_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043117_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043118_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043119_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043120_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043121_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043130_720.mp4` (Yawning, Female)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042749_720.mp4` (Yawning, Male)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042750_720.mp4` (Yawning, Male)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042764_720.mp4` (Yawning, Male)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043077_720.mp4` (Yawning, Male)
- `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043081_720.mp4` (Yawning, Male)

## Événements des autres types par vidéo

| Vidéo | Catégorie | Bâillements | Fermetures des yeux | Poses maintenues |
|---|---|---:|---:|---:|
| `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1042787_720.mp4` | Microsleep | 1 | 0 | 0 |
| `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043067_720.mp4` | Microsleep | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043068_720.mp4` | Microsleep | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043089_720.mp4` | Microsleep | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043106_720.mp4` | Microsleep | 0 | 0 | 3 |
| `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043114_720.mp4` | Microsleep | 1 | 0 | 0 |
| `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043115_720.mp4` | Microsleep | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043129_720.mp4` | Microsleep | 1 | 0 | 0 |
| `DSM_Dataset-HDTV720/Microsleep/Male/HDTV720/P1042751_720.mp4` | Microsleep | 0 | 0 | 10 |
| `DSM_Dataset-HDTV720/Microsleep/Male/HDTV720/P1042756_720.mp4` | Microsleep | 1 | 0 | 2 |
| `DSM_Dataset-HDTV720/Microsleep/Male/HDTV720/P1042757_720.mp4` | Microsleep | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Microsleep/Male/HDTV720/P1042762_720.mp4` | Microsleep | 0 | 0 | 2 |
| `DSM_Dataset-HDTV720/Microsleep/Male/HDTV720/P1042767_720.mp4` | Microsleep | 3 | 0 | 0 |
| `DSM_Dataset-HDTV720/Microsleep/Male/HDTV720/P1042772_720.mp4` | Microsleep | 0 | 0 | 2 |
| `DSM_Dataset-HDTV720/Microsleep/Male/HDTV720/P1042786_720.mp4` | Microsleep | 0 | 0 | 3 |
| `DSM_Dataset-HDTV720/Microsleep/Male/HDTV720/P1042793_720.mp4` | Microsleep | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Microsleep/Male/HDTV720/P1042797_720.mp4` | Microsleep | 0 | 0 | 6 |
| `DSM_Dataset-HDTV720/Microsleep/Male/HDTV720/P1043075_720.mp4` | Microsleep | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Microsleep/Male/HDTV720/P1043122_720.mp4` | Microsleep | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042777_720.mp4` | Yawning | 0 | 11 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042778_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042779_720.mp4` | Yawning | 0 | 0 | 2 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042780_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042788_720.mp4` | Yawning | 0 | 0 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042789_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042790_720.mp4` | Yawning | 0 | 1 | 3 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042791_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043060_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043061_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043062_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043063_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043064_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043065_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043066_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043069_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043070_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043071_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043072_720.mp4` | Yawning | 0 | 0 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043073_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043074_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043082_720.mp4` | Yawning | 0 | 4 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043083_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043084_720.mp4` | Yawning | 0 | 3 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043085_720.mp4` | Yawning | 0 | 3 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043086_720.mp4` | Yawning | 0 | 3 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043087_720.mp4` | Yawning | 0 | 3 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043088_720.mp4` | Yawning | 0 | 15 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043090_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043091_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043092_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043093_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043094_720.mp4` | Yawning | 0 | 0 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043095_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043100_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043101_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043102_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043103_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043104_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043105_720.mp4` | Yawning | 0 | 0 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043107_720.mp4` | Yawning | 0 | 5 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043108_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043109_720.mp4` | Yawning | 0 | 1 | 3 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043110_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043111_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043112_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043113_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043116_720.mp4` | Yawning | 0 | 2 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043117_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043118_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043119_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043120_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043121_720.mp4` | Yawning | 0 | 0 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043130_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043131_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043132_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043133_720.mp4` | Yawning | 0 | 2 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043134_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043135_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042748_720.mp4` | Yawning | 0 | 0 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042749_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042750_720.mp4` | Yawning | 0 | 0 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042752_720.mp4` | Yawning | 0 | 0 | 2 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042753_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042754_720.mp4` | Yawning | 0 | 5 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042755_720.mp4` | Yawning | 0 | 4 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042758_720.mp4` | Yawning | 0 | 2 | 2 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042759_720.mp4` | Yawning | 0 | 3 | 3 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042760_720.mp4` | Yawning | 0 | 3 | 3 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042761_720.mp4` | Yawning | 0 | 2 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042763_720.mp4` | Yawning | 0 | 1 | 2 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042764_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042765_720.mp4` | Yawning | 0 | 0 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042766_720.mp4` | Yawning | 0 | 1 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042768_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042769_720.mp4` | Yawning | 0 | 1 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042770_720.mp4` | Yawning | 0 | 0 | 6 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042771_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042773_720.mp4` | Yawning | 0 | 2 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042774_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042775_720.mp4` | Yawning | 0 | 0 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042776_720.mp4` | Yawning | 0 | 3 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042781_720.mp4` | Yawning | 0 | 0 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042782_720.mp4` | Yawning | 0 | 1 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042783_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042784_720.mp4` | Yawning | 0 | 3 | 5 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042785_720.mp4` | Yawning | 0 | 0 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042792_720.mp4` | Yawning | 0 | 0 | 3 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042794_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042795_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042796_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042798_720.mp4` | Yawning | 0 | 2 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042799_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042800_720.mp4` | Yawning | 0 | 2 | 2 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042801_720.mp4` | Yawning | 0 | 2 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043076_720.mp4` | Yawning | 0 | 4 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043077_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043078_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043079_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043080_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043081_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043123_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043124_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043125_720.mp4` | Yawning | 0 | 0 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043126_720.mp4` | Yawning | 0 | 1 | 1 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043127_720.mp4` | Yawning | 0 | 1 | 0 |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043128_720.mp4` | Yawning | 0 | 0 | 0 |

## Taux dans les vidéos avec calibration incomplète

Incomplète signifie qu'au moins une image des 5 premières secondes n'a pas fourni de landmarks valides.
| Catégorie | Vidéos | Détectées | Taux | IC Wilson 95 % |
|---|---:|---:|---:|---:|
| Yawning | 38 | 31 | 81.6% | [66.6%, 90.8%] |
| Microsleep | 1 | 1 | 100.0% | [20.7%, 100.0%] |

## Diagnostics des vidéos manquées

EAR/MAR min–max sont calculés sur les images échantillonnées après calibration où le visage a été détecté.
| Vidéo | Visage détecté après calibration | EAR min–max | MAR min–max | Visage visible pendant toute la calibration |
|---|---:|---:|---:|---|
| `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043114_720.mp4` | 100.0% | 0.1126–0.5462 | 0.0072–0.4384 | oui |
| `DSM_Dataset-HDTV720/Microsleep/Female/HDTV720/P1043129_720.mp4` | 99.33% | 0.0463–0.4441 | 0.0024–0.6973 | oui |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1042777_720.mp4` | 93.49% | 0.0285–0.8618 | 0.0031–0.2892 | non (≥1 image manquante) |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043072_720.mp4` | 100.0% | 0.1111–0.4492 | 0.0067–0.7699 | oui |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043083_720.mp4` | 100.0% | 0.0508–0.3168 | 0.0020–0.9615 | oui |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043088_720.mp4` | 98.9% | 0.0248–0.3750 | 0.0019–0.3190 | non (≥1 image manquante) |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043094_720.mp4` | 100.0% | 0.0562–0.3506 | 0.0023–0.6845 | non (≥1 image manquante) |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043107_720.mp4` | 98.52% | 0.0123–0.5217 | 0.0023–0.2665 | non (≥1 image manquante) |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043112_720.mp4` | 100.0% | 0.0637–0.5185 | 0.0019–0.8402 | oui |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043117_720.mp4` | 100.0% | 0.1290–0.3256 | 0.0071–0.8264 | oui |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043118_720.mp4` | 100.0% | 0.0944–0.6716 | 0.0075–0.6310 | oui |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043119_720.mp4` | 100.0% | 0.0757–0.4779 | 0.0074–0.6257 | oui |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043120_720.mp4` | 100.0% | 0.0954–0.3721 | 0.0081–0.7209 | oui |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043121_720.mp4` | 100.0% | 0.1538–0.6821 | 0.0052–0.7900 | oui |
| `DSM_Dataset-HDTV720/Yawning/Female/HDTV720/P1043130_720.mp4` | 100.0% | 0.0212–0.3470 | 0.0029–0.9768 | non (≥1 image manquante) |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042749_720.mp4` | 98.51% | 0.1747–0.4129 | 0.0024–0.8146 | non (≥1 image manquante) |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042750_720.mp4` | 100.0% | 0.1330–0.4615 | 0.0015–0.8267 | oui |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1042764_720.mp4` | 100.0% | 0.0609–0.3866 | 0.0035–0.7095 | oui |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043077_720.mp4` | 100.0% | 0.0782–0.4781 | 0.0026–1.2302 | non (≥1 image manquante) |
| `DSM_Dataset-HDTV720/Yawning/Male/HDTV720/P1043081_720.mp4` | 100.0% | 0.0845–0.3874 | 0.0017–1.2243 | oui |

## Images sans visage détecté durant la calibration (5 premières secondes)

Le drapeau signifie qu'au moins une image de calibration n'a pas fourni de landmarks valides.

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
La durée de calibration de 5 s est exclue de l'analyse. Aucun seuil n'a été réglé.
Les dossiers Male/Female sont des catégories de corpus, pas des identifiants de personne. Les identifiants P… sont des noms de fichiers, pas des sujets; ils ne permettent pas un split réglage/test par personne.
Quand un registre fiable des personnes sera disponible, une répartition reproductible recommandée est 80 % réglage / 20 % test par personne, graine fixe 42; toutes les vidéos d'une personne restent dans un seul groupe.
