# Pedali — Plateforme Big Data (Jalons 1 et 2)

Projet EMSI 5A — Écosystème Big Data 2. Traitements batch puis temps réel de trajets
Pedali.ma avec Spark 3.5, Kafka, MinIO, Delta Lake, GraphFrames et GraphX.
**Jalon 1 = Parties 1, 2, 3 — Jalon 2 = Parties 4, 5, 6.**

## Contenu

```
docker-compose.yml     Kafka KRaft (topic trips, 3 partitions), Spark master + 2 workers,
                       MinIO + init du bucket lake, Jupyter PySpark (profile "notebook")
producer.py            générateur d'événements (fourni) — modes file | kafka | console
stations.json          référentiel 400 stations (JSONL, fourni)
src/part1_cluster.py   SparkSession sur le cluster + métriques
src/part2_rdd.py       SparkCore / RDD
src/part3_sql.py       Spark SQL / DataFrames + Parquet Silver (schémas réutilisés par P4-P6)
src/part4_streaming.py P4 : Kafka → console + Bronze JSON + agrégats (watermark)
src/part5_pipeline.py  P5 : dedup + enrichissement, Silver, 3 fenêtres, Gold Delta
src/part6_graphframes.py  P6 : motifs find(), soldes, PageRank, exports Gold (PySpark)
src/part6_graphx.scala    P6 : degrees, pageRank, CC, shortestPaths (Scala)
docs/                  vault Obsidian (plan, journal, notes, captures)
REPORT.md              réponses théoriques et résultats (Jalon 1)
```

## Prérequis

- Docker Desktop (WSL2) avec `docker compose`
- 8 Go de RAM libres conseillés (images Spark + Jupyter)

## 1. Démarrer l'environnement

```powershell
docker compose up -d
docker compose ps
```

| Service | URL |
|---|---|
| Spark Master UI | http://localhost:8080 |
| Worker 1 / 2 | http://localhost:8081 / http://localhost:8082 |
| MinIO console | http://localhost:9001 (`minioadmin` / `minioadmin`) |
| Jupyter | http://localhost:8888 (`token=pedali`) |
| Kafka (depuis l'hôte) | `localhost:29092` |

`kafka-init` crée le topic `trips` (3 partitions), `minio-init` crée le bucket `lake`
et les préfixes `bronze/ silver/ gold/ checkpoints/`.

## 2. Générer l'historique (Partie 2)

```powershell
python producer.py --mode file --n 50000 --output data/trips_history.jsonl
```

Copie dans la couche Bronze :

```powershell
docker compose run --rm -v "${PWD}/data:/data" --entrypoint sh minio-init -c `
  "mc alias set local http://minio:9000 minioadmin minioadmin && mc cp /data/trips_history.jsonl local/lake/bronze/history/"
```

## 3. Lancer les parties sur le cluster

Partie 1 (capture Master UI : 2 workers ALIVE) :

```powershell
docker compose exec spark-master spark-submit --master spark://spark-master:7077 `
  /opt/pedali/src/part1_cluster.py
```

Partie 2 (capture DAG / stages dans la Spark UI) :

```powershell
docker compose exec -e PEDALI_PAUSE=120 spark-master `
  spark-submit --master spark://spark-master:7077 /opt/pedali/src/part2_rdd.py
```

Partie 3 (écriture Parquet dans MinIO + `explain(True)`) :

```powershell
docker compose exec -e PEDALI_PAUSE=120 `
  -e SILVER_OUT=s3a://lake/silver/trips_history `
  spark-master spark-submit --master spark://spark-master:7077 `
  --packages org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262 `
  /opt/pedali/src/part3_sql.py
```

Pendant la pause (`PEDALI_PAUSE`), ouvrir **http://localhost:4040** (UI du driver) :
onglet *Jobs* → clic sur un job → **DAG Visualization** ; onglet *Stages* pour le nombre
de stages (Partie 2 : 18 stages — 14 exécutés, 4 sautés ; Partie 3 : 13 jobs / 23 stages).

## 4. Validation locale (sans Docker)

```powershell
$env:TRIPS_INPUT="$PWD\data\trips_history.jsonl"
$env:STATIONS="$PWD\stations.json"
$env:SPARK_MASTER="local[*]"
python src/part1_cluster.py
python src/part2_rdd.py
python src/part3_sql.py
```

Les scripts contiennent des `assert` : CA DataFrame == CA SQL, UDF == `when/otherwise`,
jointure sans perte, top 5 non vide.

## Jalon 2 — Parties 4, 5 et 6

Producteur Kafka (**dans le conteneur** — le port hôte 29092 peut être absent en
cas de wslrelay ; `kafka-python` est déjà installé dans spark-master) :

```powershell
docker compose exec -d spark-master bash -c `
  "python /opt/pedali/producer.py --mode kafka --rate 20 --bootstrap kafka:9092 > /tmp/producer.log 2>&1"
```

Partie 4 — streaming Kafka → console + Bronze (~90 s, `PEDALI_DURATION`) :

```powershell
docker compose exec -d spark-master bash -c `
  "PEDALI_DURATION=90 KAFKA_BOOTSTRAP=kafka:9092 /opt/bitnami/spark/bin/spark-submit `
  --master spark://spark-master:7077 --driver-memory 512m --executor-memory 768m `
  --packages org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262 `
  /opt/pedali/src/part4_streaming.py > /tmp/part4.log 2>&1"
```

Partie 5 — pipeline complet (Silver + Gold Delta + 3 fenêtres, ~150 s) :

```powershell
docker compose exec -d spark-master bash -c `
  "PEDALI_DURATION=150 KAFKA_BOOTSTRAP=kafka:9092 /opt/bitnami/spark/bin/spark-submit `
  --master spark://spark-master:7077 --conf spark.executor.instances=1 `
  --driver-memory 512m --executor-memory 768m `
  --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.6,`
  org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262,`
  io.delta:delta-spark_2.12:3.2.0 /opt/pedali/src/part5_pipeline.py > /tmp/part5.log 2>&1"
```

Partie 6 — GraphFrames (batch, lit le Silver ; **`SPARK_MASTER` force le mode local**,
le script écrase sinon `--master`) :

```powershell
docker compose exec -d spark-master bash -c `
  "SPARK_MASTER='local[2]' /opt/bitnami/spark/bin/spark-submit --driver-memory 512m `
  --conf spark.sql.shuffle.partitions=8 `
  --packages graphframes:graphframes:0.8.3-spark3.5-s_2.12,`
  org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262 `
  /opt/pedali/src/part6_graphframes.py > /tmp/part6_gf.log 2>&1"
```

Partie 6 — GraphX (`spark-shell -i` ; `LANG` + `-Dfile.encoding=UTF-8` obligatoires
sinon le REPL échoue en lisant les accents du `.scala`) :

```powershell
docker compose exec -d spark-master bash -c `
  "LANG=C.UTF-8 LC_ALL=C.UTF-8 /opt/bitnami/spark/bin/spark-shell --master 'local[2]' `
  --driver-memory 512m --conf spark.driver.extraJavaOptions=-Dfile.encoding=UTF-8 `
  --packages org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262 `
  --conf spark.hadoop.fs.s3a.endpoint=http://minio:9000 `
  --conf spark.hadoop.fs.s3a.access.key=minioadmin `
  --conf spark.hadoop.fs.s3a.secret.key=minioadmin `
  --conf spark.hadoop.fs.s3a.path.style.access=true `
  -i /opt/pedali/src/part6_graphx.scala > /tmp/part6_gx.log 2>&1"
```

Résultats : `ASSERT OK` P5 (silver 255 092 lignes, gold 19), reprise offsets prouvée
(`docs/captures/reprise_*`), P6 GraphFrames (400 sommets, 22 656 arêtes, 2 asserts),
P6 GraphX (4 composantes, 2 229 métriques), rapport
`docs/rapport/Rapport_Jalon2_Pedali.pdf` (6 pages).

## 5. Captures obligatoires (Jalon 1)

- [ ] Spark Master UI avec **2 workers ALIVE** — ✅ `captures/Master UI.jpg`
- [ ] Console MinIO : bucket `lake` + couches — ✅ `captures/MinIO.jpg`
- [ ] DAG + stages Spark UI (Parties 2 et 3) — ✅ Partie 2 (`captures/stages.jpg`, `job dag visualisation.jpg`) ; ❓ Partie 3 à confirmer
- [ ] Sortie `explain(True)` (Partie 3) — ⚠️ texte : `docs/rapport/explain_extrait.txt`
- [ ] `docker compose run --rm --entrypoint sh minio-init -c "mc alias set local http://minio:9000 minioadmin minioadmin && mc ls --recursive local/lake"` — ❌ pas de capture
- [ ] Topic Kafka 3 partitions (`docker compose logs kafka-init`) — ❌ pas de capture

## Résultats mesurés (cluster, 22/11/2026)

| Partie | Résultat | Temps |
|---|---|---|
| 1 | Spark 3.5.6, master `spark://spark-master:7077`, 2 workers ALIVE, 4 cœurs | — |
| 2 | 15 918 ENDED, CA total 276 653,94 MAD, top 5 dominé par la boucle de Marrakech | 13,2 s |
| 3 | DataFrame == SQL, UDF == `when`, BroadcastHashJoin, Parquet 4 partitions `city=` dans MinIO | 59,3 s |
| 4 | Micro-batches console + Bronze `lake/bronze/trips_raw/` (JSON partitionné) | ~90 s |
| 5 | Silver 255 092 lignes, Gold Delta 19 lignes (DESCRIBE HISTORY v0/v1), 3 fenêtres, reprise offsets sans perte | ~150 s |
| 6 | GraphFrames : 400 sommets / 22 656 arêtes, 2 asserts (drain + boucle touristique) ; GraphX : 4 composantes, 2 293 métriques | ~10 min/job (local[2]) |

Détail : `docs/03` à `docs/06`.

## Notes d'exploitation

- Les images Bitnami ne sont plus publiées sur `docker.io/bitnami` : le compose utilise
  `bitnamilegacy/*` (archive officielle).
- Les conteneurs Spark tournent en `user: root` : l'image Bitnami n'a pas d'entrée passwd pour
  l'uid 1001, ce qui casse Ivy (`?/.ivy2`) et l'UGI Hadoop (`LoginException`).
- MinIO tourne aussi en root pour écrire dans le volume nommé.
- Sur une machine à 8 Go, `jupyter` et `kafka` peuvent être arrêtés pendant la Partie 3
  (`docker compose stop jupyter kafka`) ; sinon `--driver-memory 512m --executor-memory 512m`.

## Versions

| Composant | Version |
|---|---|
| Spark | 3.5.6 (image `bitnamilegacy/spark:3.5`) |
| Kafka | 3.7 KRaft (`bitnamilegacy/kafka:3.7`) |
| MinIO | `bitnamilegacy/minio:2025.4.22` + `bitnamilegacy/minio-client` |
| Hadoop AWS | 3.3.4 |
| aws-java-sdk-bundle | 1.12.262 |
| Delta Lake | 3.2.0 (`io.delta:delta-spark_2.12:3.2.0`) |
| GraphFrames | 0.8.3-spark3.5-s_2.12 (+ pip `graphframes`, `matplotlib`) |
| kafka-python (spark-master) | 3.0.13 |
| Java (hôte, validation locale) | 17 |
| PySpark (hôte) | 3.5.9 |

## Notes

- `stations.json` est du **JSONL** (un objet par ligne), lu avec schéma explicite.
- Les écritures MinIO passent par `s3a://` (`path.style.access=true`, endpoint `http://minio:9000`).
- Streaming/Fenêtres/Delta/Graphes : voir **Jalon 2** ci-dessus ; réglages mémoire
  (Kafka 1 Go, MinIO 600 Mo, Jupyter en profile) indispensables sur machine à 7,4 Go.
