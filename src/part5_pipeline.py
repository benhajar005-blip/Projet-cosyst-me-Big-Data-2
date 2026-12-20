"""Partie 5 - Pipeline de production Spark-Kafka : dedup, enrichissement, fenêtres, Gold Delta."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pyspark.sql import SparkSession, functions as F

from part3_sql import EVENT_SCHEMA, STATION_SCHEMA, s3a_conf

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "kafka:9092")
TOPIC = os.getenv("TRIPS_TOPIC", "trips")
STATIONS = os.getenv("STATIONS", "/opt/pedali/stations.json")
SILVER_OUT = os.getenv("SILVER_OUT", "s3a://lake/silver/trips_clean")
GOLD_OUT = os.getenv("GOLD_OUT", "s3a://lake/gold/kpi_city_10min")
CKPT_BASE = os.getenv("CKPT_BASE", "s3a://lake/checkpoints")
DURATION = int(os.getenv("PEDALI_DURATION", "120"))
PAUSE = int(os.getenv("PEDALI_PAUSE", "0"))
MASTER = os.getenv("SPARK_MASTER", "spark://spark-master:7077")


def main():
    builder = (SparkSession.builder.appName("Pedali Part5 Pipeline").master(MASTER)
               .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
               .config("spark.sql.catalog.spark_catalog",
                        "org.apache.spark.sql.delta.catalog.DeltaCatalog")
               .config("spark.sql.shuffle.partitions", "8"))
    if SILVER_OUT.startswith("s3a://") or GOLD_OUT.startswith("s3a://"):
        builder = s3a_conf(builder)
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("WARN")

    band = (F.when(F.col("duration_s") < 600, "court")
            .when(F.col("duration_s") <= 1800, "moyen")
            .otherwise("long"))

    stations = (spark.read.schema(STATION_SCHEMA).json(STATIONS)
                .select("station_id", F.col("zone_type").alias("start_zone"),
                        F.col("district").alias("start_district")))

    raw = (spark.readStream.format("kafka")
           .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP)
           .option("subscribe", TOPIC)
           .option("startingOffsets", "earliest")
           .option("maxOffsetsPerTrigger", "20000")
           .option("groupIdPrefix", "pedali-p5")
           .load())
    base = (raw.select(F.col("value").cast("string").alias("json"))
            .select(F.from_json("json", EVENT_SCHEMA).alias("e")).select("e.*")
            .withColumn("event_time", F.to_timestamp("event_time"))
            .withWatermark("event_time", "10 minutes")
            .dropDuplicates(["trip_id", "status"]))

    # 2. enrichissement : jointure stream-static sur la station de départ + trip_band
    enriched = (base.join(F.broadcast(stations),
                          base.start_station == stations.station_id, "left")
                .drop("station_id")
                .withColumn("trip_band", band)
                .withColumn("event_date", F.col("event_time").cast("date")))

    # 3. Silver : Parquet partitionné city / date
    q_silver = (enriched.writeStream.format("parquet").queryName("p5_silver")
                .option("path", SILVER_OUT)
                .option("checkpointLocation", f"{CKPT_BASE}/silver_trips_clean")
                .outputMode("append").partitionBy("city", "event_date")
                .trigger(processingTime="5 seconds").start())

    # 4a. fenêtre tumbling 10 min -> KPI -> Gold Delta
    kpi = (enriched.filter(F.col("status") == "ENDED")
           .groupBy(F.window("event_time", "10 minutes"), F.col("city"))
           .agg(F.count("*").alias("trips"),
                F.round(F.sum("price_mad"), 2).alias("ca_mad"),
                F.round(F.avg("duration_s"), 1).alias("avg_duration_s"))
           .select(F.col("window.start").alias("window_start"),
                   F.col("window.end").alias("window_end"),
                   F.col("city"), F.col("trips"), F.col("ca_mad"), F.col("avg_duration_s")))
    q_gold = (kpi.writeStream.format("delta").queryName("p5_gold_kpi")
              .option("path", GOLD_OUT)
              .option("checkpointLocation", f"{CKPT_BASE}/gold_kpi_10min")
              .outputMode("append").trigger(processingTime="5 seconds").start())

    # 4b. fenêtre sliding 10 min toutes les 5 min -> taux de pannes / annulations
    sliding = (enriched
               .groupBy(F.window("event_time", "10 minutes", "5 minutes"), F.col("city"))
               .agg(F.count("*").alias("total"),
                    F.sum(F.when(F.col("status") == "FAULT_REPORTED", 1).otherwise(0)).alias("faults"),
                    F.sum(F.when(F.col("status") == "CANCELLED", 1).otherwise(0)).alias("cancels"))
               .select(F.col("window.start").alias("window_start"),
                       F.col("window.end").alias("window_end"),
                       F.col("city"), F.col("total"), F.col("faults"), F.col("cancels"),
                       F.round(F.col("faults") / F.col("total"), 3).alias("fault_rate"),
                       F.round(F.col("cancels") / F.col("total"), 3).alias("cancel_rate")))
    q_slide = (sliding.writeStream.format("console").queryName("p5_sliding")
               .outputMode("update").option("truncate", "false")
               .option("checkpointLocation", f"{CKPT_BASE}/sliding_10min_5min")
               .trigger(processingTime="5 seconds").start())

    # 4c. fenêtre session (5 min d'inactivité) par user_id
    sess = (enriched.groupBy(F.session_window("event_time", "5 minutes"), F.col("user_id"))
            .agg(F.count("trip_id").alias("trips"),
                 F.min("event_time").alias("t0"), F.max("event_time").alias("t1"))
            .select(F.col("user_id"),
                    F.col("session_window.start").alias("session_start"),
                    F.col("session_window.end").alias("session_end"),
                    F.col("trips"),
                    (F.col("t1").cast("long") - F.col("t0").cast("long")).alias("session_s")))
    q_sess = (sess.writeStream.format("console").queryName("p5_session")
              .outputMode("append").option("truncate", "false")
              .option("checkpointLocation", f"{CKPT_BASE}/session_5min")
              .trigger(processingTime="5 seconds").start())

    queries = [q_silver, q_gold, q_slide, q_sess]
    print(f"=== Partie 5 : {DURATION}s de streaming (4 queries, UI : http://localhost:4040) ===",
          flush=True)
    deadline = time.time() + DURATION
    for q in queries:
        remaining = max(deadline - time.time(), 1)
        q.awaitTermination(int(remaining))
    if PAUSE:
        print(f"Pause {PAUSE}s — UI Spark sur http://localhost:4040 (onglet Streaming)", flush=True)
        time.sleep(PAUSE)
    time.sleep(30)  # laisser commiter le batch en cours avant stop()
    for q in queries:
        if q.exception() is not None:
            raise RuntimeError(f"query en échec : {q.exception()}")
        q.stop()

    # 6. preuve de reprise : offsets du checkpoint
    print("=== offsets du checkpoint (reprise) ===")
    try:
        spark.read.text(f"{CKPT_BASE}/gold_kpi_10min/offsets").show(truncate=False)
    except Exception as exc:
        print(f"(offsets illisibles : {exc})")

    # 5. relecture batch du Gold Delta + DESCRIBE HISTORY
    gold = spark.read.format("delta").load(GOLD_OUT)
    n_gold = gold.count()
    assert n_gold > 0, "gold/kpi_city_10min vide"
    print("=== KPI Gold (fenêtre tumbling 10 min) ===")
    gold.orderBy("window_start", "city").show(30, truncate=False)
    print("=== DESCRIBE HISTORY delta ===")
    spark.sql(f"DESCRIBE HISTORY delta.`{GOLD_OUT}`").show(truncate=False)

    n_silver = spark.read.parquet(SILVER_OUT).count()
    assert n_silver > 0, "silver/trips_clean vide"
    print(f"=== ASSERT OK : silver={n_silver} lignes, gold={n_gold} lignes ===")

    spark.stop()


if __name__ == "__main__":
    main()
