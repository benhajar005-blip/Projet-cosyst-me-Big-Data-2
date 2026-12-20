---
tags: [pedali, captures, jalon1]
date: 2026-11-22
---
# Captures à faire (Jalon 1)

Retour : [[Pedali - Accueil]] · [[00 - Plan Jalon 1]] · [[PLAN-Jalon]]

État au **23/11/2026** : 5 captures obtenues le 22/11 (`captures/` + copies
`docs/rapport/images/`), **4 preuves encore manquantes** (listées en fin de page).

| # | Preuve | Où / commande | État |
|---|---|---|---|
| 1 | Master UI, 2 workers ALIVE | http://localhost:8080 | ✅ `captures/Master UI.jpg` |
| 2 | Console MinIO, bucket `lake` | http://localhost:9001 (`minioadmin`/`minioadmin`) | ✅ `captures/MinIO.jpg` |
| 3 | DAG + stages Partie 2 | Spark UI (4040) pendant `part2_rdd.py` | ✅ `captures/job dag visualisation.jpg` + `stages.jpg` + `Spark UI (DAG + stages).jpg` |
| 4 | DAG + stages Partie 3 | Spark UI (4040) pendant `part3_sql.py` | ❓ à confirmer — les captures `docs/captures/part2_*` portent « part2 » |
| 5 | `explain(True)` | sortie console de `part3_sql.py` | ⚠️ texte seulement : `docs/rapport/explain_extrait.txt` (pas de capture écran) |
| 6 | `mc ls --recursive local/lake` | voir [[05 - Partie 3 - SQL]] | ❌ pas de capture (résultat cité dans le journal) |
| 7 | Parquet partitionné `city` | MinIO : `lake/silver/trips_history/` | ✅ visible dans `captures/MinIO.jpg` |
| 8 | Kafka topic 3 partitions | `docker compose logs kafka-init` | ❌ pas de capture |

## Reste à faire (cluster requis : Docker Desktop arrêté le 23/11)

```powershell
Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
Start-Sleep -Seconds 45
docker compose ps
```

1. Capture écran `explain(True)` (relance Partie 3, ou copier la sortie console).
2. `docker compose run --rm --entrypoint sh minio-init -c "mc alias set local http://minio:9000 minioadmin minioadmin && mc ls --recursive local/lake"` → capture.
3. `docker compose logs kafka-init` → capture (topic `trips`, 3 partitions).
4. Confirmer/capter le DAG + stages de la **Partie 3** (`PEDALI_PAUSE=120`, http://localhost:4040).

## Rappels

- Jupyter : http://localhost:8888 (`token=pedali`).
- Si la machine manque de RAM : `docker compose stop jupyter kafka` avant la Partie 3.
- Ne pas oublier le commit Git et le README dans le rendu → commandes dans [[PLAN-Jalon]].
