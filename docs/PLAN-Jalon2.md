---
tags: [pedali, plan, jalon2]
date: 2026-11-23
---
# PLAN — Jalon 2 (créé le 23/11/2026)

> Suivi : [[01 - Journal]] · Git : [[Git]] · Retour : [[Pedali - Accueil]]
> Énoncé source : `C:\Users\LENOVO\Downloads\Projet Pedali.pdf` (extrait texte : partie §3.4–3.6, §4)

**Jalon 2 = Parties 4, 5 et 6 + soutenance. Échéance : 20/12/2026.**
(Partie 4 = Structured Streaming Kafka, Partie 5 = pipeline production Spark–Kafka,
Partie 6 = GraphX + GraphFrames.)

États : **fait** / **à faire** / **bloqué** / **à confirmer (utilisateur)**.
Commandes en PowerShell 5.1 (pas de `&&`).

## Étape 1 — Découverte de l'énoncé — fait (23/11)

- Trouvé : `Downloads\Projet Pedali.pdf` (8 pages). Extrait via PyMuPDF → texte.
- Jalons : **Jalon 1 = Parties 1-3 (batch)**, **Jalon 2 = Parties 4-6 (streaming + graphes) + soutenance**.
- Livrables Jalon 2 (§4.1) : dépôt Git avec scripts parties 1–5 + GraphFrames PySpark +
  GraphX Scala + README ; rapport PDF ≤ 10 pages ; captures obligatoires (voir Étape 7).

## Étape 2 — État du cluster — fait (23/11 11h05)

```powershell
docker compose ps                    # KO au début : Docker Desktop arrêté
Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
Start-Sleep -Seconds 45
docker compose up -d
docker compose logs kafka-init --tail 6    # topic trips : 3 partitions OK
docker compose run --rm -T minio-init "mc alias set local http://minio:9000 minioadmin minioadmin && mc ls --recursive local/lake"
```

Résultat : daemon 29.9.3 UP, 9 conteneurs UP, topic `trips` (3 partitions) OK,
bucket `lake` avec bronze/history + silver/trips_history du Jalon 1 **intacts**.
`kafka-python 3.0.13` installé sur l'hôte (pour `producer.py --mode kafka`).

## Étape 3 — Implémentation Jalon 2 — fait (scripts créés 23/11)

Re-design (rung 2) : réutilise `EVENT_SCHEMA` / `STATION_SCHEMA` / `s3a_conf` /
`PEDALI_PAUSE` / `trip_band` de `src/part3_sql.py` et le `producer.py` existant.

| Fichier | Rôle | Vérif (assert) |
|---|---|---|
| `src/part4_streaming.py` | P4 : Kafka → console (append), Bronze JSON, agrégats ville/statut (complete) + watermark 10 min | bronze > 0 lignes après arrêt des queries |
| `src/part5_pipeline.py` | P5 : dedup + jointure stream-static + Silver Parquet ; fenêtres tumbling→Delta Gold, sliding, session→console ; DESCRIBE HISTORY | gold Delta > 0 lignes |
| `src/part6_graphframes.py` | P6 : graphe stations (sommets/arêtes), motifs `find()`, degrés, soldes nets, export Parquet gold/graph_analysis | station drain en tête des soldes + au moins 1 aller-retour |
| `src/part6_graphx.scala` | P6 : GraphX (degrees, pageRank, connectedComponents, shortestPaths) via `spark-shell -i` | 2 stations de référence atteintes / nb sommets > 0 |

Env vars : `PEDALI_DURATION` (durée du streaming s), `PEDALI_PAUSE` (pause UI),
`SILVER_IN` (entrée P6, défaut `s3a://lake/silver/trips_clean`),
`KAFKA_BOOTSTRAP` (`kafka:9092` dans le conteneur).

## Étape 4 — Lancements (commandes exactes) — fait (résultats dans le Journal)

```powershell
# producteur (hôte, pendant les étapes P4/P5)
python producer.py --mode kafka --rate 20 --bootstrap localhost:29092

# Partie 4 (bronze + console) — ~90 s + pause UI
docker compose exec -T -e PEDALI_DURATION=90 -e PEDALI_PAUSE=60 `
  -e KAFKA_BOOTSTRAP=kafka:9092 spark-master `
  spark-submit --master spark://spark-master:7077 --driver-memory 512m --executor-memory 512m `
  --packages org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262 `
  /opt/pedali/src/part4_streaming.py

# Partie 5 (silver + gold Delta) — ~120 s
docker compose exec -T -e PEDALI_DURATION=120 -e PEDALI_PAUSE=60 `
  -e KAFKA_BOOTSTRAP=kafka:9092 spark-master `
  spark-submit --master spark://spark-master:7077 --driver-memory 512m --executor-memory 512m `
  --packages org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262,io.delta:delta-spark_2.12:3.2.0 `
  /opt/pedali/src/part5_pipeline.py

# Partie 6 GraphFrames (batch, lit silver)
docker compose exec -T spark-master pip install graphframes
docker compose exec -T -e SILVER_IN=s3a://lake/silver/trips_clean spark-master `
  spark-submit --master spark://spark-master:7077 --driver-memory 512m --executor-memory 512m `
  --packages org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262,graphframes:graphframes:0.8.3-spark3.5-s_2.12 `
  /opt/pedali/src/part6_graphframes.py

# Partie 6 GraphX (Scala, spark-shell -i)
docker compose exec -T -e SILVER_IN=s3a://lake/silver/trips_clean spark-master `
  spark-shell --master spark://spark-master:7077 `
  --packages org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262 `
  -i /opt/pedali/src/part6_graphx.scala
```

## Étape 5 — Captures obligatoires Jalon 2 (§4.1) — fait (24/11, sauf onglet UI = utilisateur)

- [x] **sink console avec plusieurs micro-batches** (P4) — log : `docs/captures/part4_console.log`
      + Spark UI onglet **Streaming** : http://localhost:4040 (**capture écran = utilisateur**)
- [x] **`mc ls --recursive local/lake/`** : `docs/captures/mc_ls_lake.txt` (bronze/trips_raw,
      silver/trips_clean, gold/kpi_city_10min, graph_analysis présents)
- [x] **DESCRIBE HISTORY** sur `lake/gold/kpi_city_10min` (log P5, versions 0 et 1)
- [x] **`kafka-consumer-groups.sh`** : `--list` → vide (Spark en accès direct, offsets dans
      le checkpoint) — documenté dans `docs/captures/reprise_demo_RESUME.txt`
- [x] **P6** : motifs GraphFrames, PageRank, soldes, comparaison degrés (rapport), exports
      Parquet `gold/graph_analysis` (metrics + corridors + graphx_metrics)
- [x] Master UI 2 workers : figure du rapport (capture existante `Master UI.jpg`)
- [x] Visualisation réseau : `docs/captures/graph_casablanca.png` (matplotlib OK)
- [x] Démo reprise offsets : `reprise_offsets_AVANT/APRES_*.txt` + `reprise_demo_RESUME.txt`

## Étape 6 — Git — à faire (utilisateur demande → je fournis les commandes)

Non exécuté (règle : pas de commit/push sans demande explicite). Voir le retour final.

## Étape 7 — Rapport Jalon 2 — fait (24/11)

`docs/rapport/build_rapport2.py` → `Rapport_Jalon2_Pedali.docx` → export COM Word →
**`Rapport_Jalon2_Pedali.pdf` = 6 pages** (≤ 10 ✓), sommaire auto, figures Master UI +
réseau Casablanca.
`docs/rapport/Rapport_Jalon1_Pedali.*` : régénérer seulement si le contenu du
Jalon 1 change (aucun changement prévu).

## Critères de fin Jalon 2

- [x] P4 : console + Bronze JSON dans MinIO (micro-batches visibles).
- [x] P5 : Silver enrichi, Gold Delta, reprise après arrêt (offsets checkpoint), windows.
- [x] P6 : GraphFrames (motifs, soldes) + GraphX (pageRank, CC, shortestPaths) + export Parquet.
- [x] README mis à jour (versions, lancement P4-P6).
- [x] Captures §4.1 (Étape 5) — reste : onglet Streaming UI (capture écran utilisateur).
- [x] Rapport PDF ≤ 10 pages (6 pages) + soutenance 10 min (à préparer).
