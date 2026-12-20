"""Partie 4 - Structured Streaming depuis Kafka (console + Bronze + agrégats watermarkés)."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pyspark.sql import SparkSession, functions as F

from part3_sql import EVENT_SCHEMA, s3a_conf

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "kafka:9092")
TOPIC = os.getenv("TRIPS_TOPIC", "trips")
BRONZE = os.getenv("BRONZE_OUT", "s3a://lake/bronze/trips_raw")
CKPT = os.getenv("CKPT_BRONZE", "s3a://lake/checkpoints/bronze_trips_raw")
CKPT_AGG = os.getenv("CKPT_AGG", "s3a://lake/checkpoints/agg_city_status")
CKPT_RAW = os.getenv("CKPT_RAW", "s3a://lake/checkpoints/console_raw")
DURATION = int(os.getenv("PEDALI_DURATION", "90"))
PAUSE = int(os.getenv("PEDALI_PAUSE", "0"))
MASTER = os.getenv("SPARK_MASTER", "spark://spark-master:7077")


def main():
    builder = SparkSession.builder.appName("Pedali Part4 Streaming").master(MASTER)
    if BRONZE.startswith("s3a://"):
        builder = s3a_conf(builder)
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("WARN")

    raw = (spark.readStream.format("kafka")
           .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP)
           .option("subscribe", TOPIC)
           .option("startingOffsets", "earliest")
           .load())

    # flux brut typé (schéma Partie 3), SANS watermark : on voit les événements en retard
    typed = (raw.select(F.col("value").cast("string").alias("json"))
             .select(F.from_json("json", EVENT_SCHEMA).alias("e")).select("e.*")
             .withColumn("event_time", F.to_timestamp("event_time")))

    # 3. flux brut en console (append, micro-batches de 5 s)
    q1 = (typed.writeStream.format("console").queryName("p4_raw")
          .outputMode("append").option("truncate", "false")
          .option("numRows", "10").option("checkpointLocation", CKPT_RAW)
          .trigger(processingTime="5 seconds").start())

    # 4. JSON bruts (value Kafka) dans lake/bronze/trips_raw/ + checkpoint dédié
    q2 = (raw.selectExpr("CAST(value AS STRING) AS value")
          .writeStream.format("text").queryName("p4_bronze")
          .option("path", BRONZE).option("checkpointLocation", CKPT)
          .trigger(processingTime="5 seconds").start())

    # 5. trajets par ville et par statut, watermark 10 min, outputMode complete
    agg = (typed.withWatermark("event_time", "10 minutes")
           .groupBy(F.col("city"), F.col("status")).count())
    q3 = (agg.writeStream.format("console").queryName("p4_city_status")
          .outputMode("complete").option("truncate", "false")
          .option("checkpointLocation", CKPT_AGG)
          .trigger(processingTime="5 seconds").start())

    print(f"=== Partie 4 : {DURATION}s de streaming (UI : http://localhost:4040, onglet Streaming) ===",
          flush=True)
    deadline = time.time() + DURATION
    for q in (q1, q2, q3):
        remaining = max(deadline - time.time(), 1)
        q.awaitTermination(int(remaining))
    if PAUSE:
        print(f"Pause {PAUSE}s — UI Spark sur http://localhost:4040 (onglets Jobs/Streaming) "
              f"— le producteur peut continuer à tourner", flush=True)
        time.sleep(PAUSE)
    for q in (q1, q2, q3):
        if q.exception() is not None:
            raise RuntimeError(f"query en échec : {q.exception()}")
        q.stop()

    # vérif : Bronze contient bien des événements
    n = spark.read.json(BRONZE).count()
    assert n > 0, "bronze/trips_raw vide"
    print(f"=== ASSERT OK : {n} événements JSON dans {BRONZE} ===")
    spark.read.json(BRONZE).printSchema()

    spark.stop()


if __name__ == "__main__":
    main()
