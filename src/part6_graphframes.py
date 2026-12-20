"""Partie 6 - Analyse du graphe stations-trajets avec GraphFrames (PySpark)."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pyspark.sql import SparkSession, functions as F

from part3_sql import STATION_SCHEMA, s3a_conf

SILVER_IN = os.getenv("SILVER_IN", "s3a://lake/silver/trips_clean")
GOLD_OUT = os.getenv("GOLD_OUT", "s3a://lake/gold/graph_analysis")
STATIONS = os.getenv("STATIONS", "/opt/pedali/stations.json")
DRAIN = "S-CAS-074"                 # station qui se vide (scénario producer.py)
TOUR_LOOP = ["S-MAR-002", "S-MAR-004", "S-MAR-005"]   # boucle touristique
MASTER = os.getenv("SPARK_MASTER", "spark://spark-master:7077")
PAUSE = int(os.getenv("PEDALI_PAUSE", "0"))


def main():
    builder = SparkSession.builder.appName("Pedali Part6 GraphFrames").master(MASTER)
    if SILVER_IN.startswith("s3a://") or GOLD_OUT.startswith("s3a://"):
        builder = s3a_conf(builder)
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("WARN")

    period = (F.when(F.dayofweek("event_time").isin([1, 7]), "weekend")
              .when((F.hour("event_time") >= 6) & (F.hour("event_time") < 10), "matin")
              .when((F.hour("event_time") >= 10) & (F.hour("event_time") < 16), "journee")
              .when((F.hour("event_time") >= 16) & (F.hour("event_time") < 20), "soir")
              .otherwise("nuit"))

    from graphframes import GraphFrame

    silver = spark.read.parquet(SILVER_IN).filter(F.col("status") == "ENDED")
    stations = spark.read.schema(STATION_SCHEMA).json(STATIONS)
    assert silver.count() > 0, "silver sans trajet ENDED"

    # 1. sommets = stations utilisées dans silver présentes au référentiel
    used = (silver.select(F.col("start_station").alias("sid"))
            .union(silver.select(F.col("end_station").alias("sid")))
            .distinct())
    vertices = (used.join(stations, used.sid == stations.station_id, "inner")
                .select(F.col("station_id").alias("id"), "city", "zone_type", "capacity",
                        "latitude", "longitude"))

    # arêtes orphelines = station d'arrivée absente du référentiel (scénario P_UNKNOWN_END)
    orphans = (silver.join(vertices.select(F.col("id").alias("vs")),
                           silver.end_station == F.col("vs"), "left_anti").count())
    edges_raw = (silver.join(vertices.select(F.col("id").alias("vs")),
                             silver.start_station == F.col("vs"), "inner")
                 .join(vertices.select(F.col("id").alias("vd")),
                       silver.end_station == F.col("vd"), "inner")
                 .filter(F.col("start_station") != F.col("end_station"))  # boucles à part
                 .withColumn("period", period))
    edges = edges_raw.groupBy(F.col("start_station").alias("src"),
                              F.col("end_station").alias("dst"),
                              F.col("period")).agg(
        F.count("*").alias("trips"),
        F.round(F.avg("duration_s"), 1).alias("avg_duration_s"),
        F.round(F.avg("distance_km"), 2).alias("avg_distance_km"))
    edges_nd = edges_raw.groupBy(F.col("start_station").alias("src"),
                                 F.col("end_station").alias("dst")).agg(
        F.count("*").alias("trips"))
    loops = silver.filter(F.col("start_station") == F.col("end_station")).count()

    g = GraphFrame(vertices, edges_nd)
    n_orphan_in_graph = (g.edges.join(vertices.select(F.col("id").alias("v")),
                                      F.col("dst") == F.col("v"), "left_anti").count())
    assert n_orphan_in_graph == 0, "arête orpheline dans le graphe"
    print(f"sommets={vertices.count()} arêtes={edges_nd.count()} "
          f"(orphelines exclues={orphans}, boucles={loops})")

    # 3. motifs : allers-retours et boucles de 3 stations
    roundtrips = (g.find("(a)-[e1]->(b); (b)-[e2]->(a)")
                  .filter(F.col("a.id") != F.col("b.id")))
    n_rt = roundtrips.count()
    assert n_rt > 0, "aucun aller-retour trouvé"
    print(f"=== allers-retours (a->b->a) : {n_rt} paires, top 10 par trajets a->b ===")
    (roundtrips.select(F.col("a.id").alias("station_a"), F.col("b.id").alias("station_b"),
                       F.col("e1.trips").alias("trips_ab"), F.col("e2.trips").alias("trips_ba"))
     .orderBy(F.desc("trips_ab")).show(10, truncate=False))

    loops3 = g.find("(a)-[]->(b); (b)-[]->(c); (c)-[]->(a)")
    n_l3 = loops3.filter(F.col("a.id") < F.col("b.id")).count()
    print(f"=== boucles de 3 stations (a<b) : {n_l3} ===")
    loops3.show(5, truncate=False)

    print("=== corridors très fréquentés (top 10) ===")
    edges_nd.orderBy(F.desc("trips")).show(10, truncate=False)

    # degrés pondérés + solde net par station et période
    in_w = edges.groupBy(F.col("dst").alias("id"), "period").agg(
        F.sum("trips").alias("in_trips"))
    out_w = edges.groupBy(F.col("src").alias("id"), "period").agg(
        F.sum("trips").alias("out_trips"))
    solde = (in_w.join(out_w, ["id", "period"], "full_outer")
             .na.fill(0)
             .withColumn("solde", F.col("in_trips") - F.col("out_trips")))
    print("=== soldes nets (stations qui se vident : solde négatif) ===")
    (solde.groupBy("id").agg(F.sum("solde").alias("solde_total"))
     .orderBy(F.col("solde_total")).show(10, truncate=False))

    drain_solde = (solde.groupBy("id").agg(F.sum("solde").alias("s"))
                   .orderBy(F.col("s")).collect())
    rank_drain = [r.id for r in drain_solde].index(DRAIN)
    assert rank_drain < 5, f"{DRAIN} hors top 5 des stations qui se vident (rang {rank_drain})"
    print(f"=== ASSERT OK : {DRAIN} rang {rank_drain + 1} des stations qui se vident ===")

    tour_edges = edges_nd.filter(
        ((F.col("src") == TOUR_LOOP[0]) & (F.col("dst") == TOUR_LOOP[1])) |
        ((F.col("src") == TOUR_LOOP[1]) & (F.col("dst") == TOUR_LOOP[2])) |
        ((F.col("src") == TOUR_LOOP[2]) & (F.col("dst") == TOUR_LOOP[0])))
    n_tour = tour_edges.filter(F.col("trips") > 0).count()
    assert n_tour == 3, f"boucle touristique incomplète ({n_tour}/3 arêtes)"
    print("=== ASSERT OK : boucle touristique Marrakech A->B->C->A retrouvée ===")
    tour_edges.show(truncate=False)

    # PageRank (pas de colonne de poids -> non pondéré, comparable au GraphX)
    pr = g.pageRank(resetProbability=0.15, tol=0.01).vertices
    print("=== top 10 PageRank (GraphFrames) ===")
    pr.join(vertices.select("id", "city"), "id").orderBy(F.desc("pagerank")).show(10, False)

    # 7. exports Parquet : métriques par station + corridors, partitionnés city/type
    deg = (edges.groupBy(F.col("src").alias("id")).agg(F.sum("trips").alias("out_trips"))
           .join(edges.groupBy(F.col("dst").alias("id")).agg(F.sum("trips").alias("in_trips")),
                 "id", "full_outer").na.fill(0))
    deg_m = (deg.select(F.col("id").alias("station_id"), F.lit("degree").alias("type"),
                        F.lit("out_trips").alias("metric"),
                        F.col("out_trips").cast("double").alias("value"))
             .union(deg.select(F.col("id").alias("station_id"), F.lit("degree").alias("type"),
                               F.lit("in_trips").alias("metric"),
                               F.col("in_trips").cast("double").alias("value"))))
    solde_m = solde.select(F.col("id").alias("station_id"),
                           F.lit("solde").alias("type"),
                           F.concat(F.lit("solde_"), F.col("period")).alias("metric"),
                           F.col("solde").cast("double").alias("value"))
    pr_m = pr.select(F.col("id").alias("station_id"),
                     F.lit("pagerank").alias("type"),
                     F.lit("pagerank").alias("metric"),
                     F.col("pagerank").cast("double").alias("value"))
    metrics_out = (deg_m.union(solde_m).union(pr_m)
                   .join(vertices.select(F.col("id").alias("station_id"), "city"), "station_id"))
    (metrics_out.write.mode("overwrite").partitionBy("city", "type")
     .parquet(f"{GOLD_OUT}/metrics"))

    corridors_out = edges.join(
        vertices.select(F.col("id").alias("src"), F.col("city").alias("c")), "src") \
        .select("src", "dst", "period", "trips", "avg_duration_s", "avg_distance_km",
                F.col("c").alias("city"))
    (corridors_out.write.mode("overwrite").partitionBy("city")
     .parquet(f"{GOLD_OUT}/corridors"))
    print(f"exports écrits : {GOLD_OUT}/metrics et {GOLD_OUT}/corridors")

    # visualisation du réseau de Casablanca (taille sommet ∝ PageRank, épaisseur ∝ trajets)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        # pr hérite déjà des colonnes de vertices (g = GraphFrame(vertices, ...))
        cas_v = (pr.filter(F.col("city") == "Casablanca")
                 .select("id", "latitude", "longitude", "pagerank").collect())
        cas_e = (corridors_out.filter(F.col("city") == "Casablanca")
                 .select("src", "dst", "trips").collect())
        pos = {r.id: (r.longitude, r.latitude) for r in cas_v}
        pr_max = max(r.pagerank for r in cas_v) or 1.0
        trips_max = max(r.trips for r in cas_e) or 1
        fig, ax = plt.subplots(figsize=(12, 9))
        for e in cas_e:
            if e.src in pos and e.dst in pos:
                ax.plot([pos[e.src][0], pos[e.dst][0]], [pos[e.src][1], pos[e.dst][1]],
                        color="steelblue", alpha=0.15 + 0.6 * e.trips / trips_max,
                        linewidth=0.3 + 2.5 * e.trips / trips_max, zorder=1)
        ax.scatter([p[0] for p in pos.values()], [p[1] for p in pos.values()],
                   s=[20 + 260 * r.pagerank / pr_max for r in cas_v],
                   c="firebrick", alpha=0.75, zorder=2)
        ax.set_title(f"Réseau Pedali Casablanca ({len(cas_v)} stations, {len(cas_e)} corridors)")
        ax.set_xlabel("longitude")
        ax.set_ylabel("latitude")
        out_png = os.getenv("GRAPH_PNG", "/opt/pedali/docs/captures/graph_casablanca.png")
        os.makedirs(os.path.dirname(out_png), exist_ok=True)
        fig.savefig(out_png, dpi=110, bbox_inches="tight")
        print(f"visualisation : {out_png}")
    except ImportError:
        print("matplotlib absent : pip install matplotlib dans le conteneur pour la visualisation")

    if PAUSE:
        print(f"Pause {PAUSE}s — UI Spark sur http://localhost:4040 (onglet Jobs)", flush=True)
        time.sleep(PAUSE)
    spark.stop()


if __name__ == "__main__":
    main()
