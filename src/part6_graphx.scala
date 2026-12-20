// part6_graphx.scala - Partie 6 : analyse GraphX (Scala) sur le graphe stations-trajets
// Lancement : spark-shell -i /opt/pedali/src/part6_graphx.scala
//   (voir docs/PLAN-Jalon2.md pour les --packages / --conf s3a)
import org.apache.spark.graphx._
import org.apache.spark.graphx.lib.ShortestPaths
import org.apache.spark.sql.functions._
import org.apache.spark.rdd.RDD
import scala.collection.mutable.ArrayBuffer

try {
  val silverPath = sys.env.getOrElse("SILVER_IN", "s3a://lake/silver/trips_clean")
  val stationsPath = sys.env.getOrElse("STATIONS", "/opt/pedali/stations.json")
  val goldPath = sys.env.getOrElse("GOLD_OUT", "s3a://lake/gold/graph_analysis")

  val silver = spark.read.parquet(silverPath).filter(col("status") === "ENDED")
  val stations = spark.read.json(stationsPath)
  assert(silver.count() > 0, "silver sans trajet ENDED")

  // --- sommets : stations utilisées présentes au référentiel -----------------
  val used = silver.select(col("start_station").as("sid"))
    .union(silver.select(col("end_station").as("sid"))).distinct()
  val verts = used.join(stations, used("sid") === stations("station_id"), "inner")
    .select(col("station_id"), col("city"), col("zone_type"), col("capacity"))
  assert(verts.count() > 0, "aucun sommet")

  val idMap: Map[String, Long] =
    verts.select("station_id").rdd.map(_.getString(0)).zipWithUniqueId().collectAsMap().toMap
  val rev: Map[Long, String] = idMap.map(_.swap)
  val cityOf: Map[String, String] =
    verts.select("station_id", "city").collect().map(r => r.getString(0) -> r.getString(1)).toMap
  val bc = spark.sparkContext.broadcast(idMap)

  // --- arêtes agrégées (sans boucles, extrémités dans le référentiel) --------
  val v1 = verts.select(col("station_id").as("src_id"))
  val v2 = verts.select(col("station_id").as("dst_id"))
  val eDf = silver
    .join(v1, col("start_station") === col("src_id"))
    .join(v2, col("end_station") === col("dst_id"))
    .filter(col("start_station") =!= col("end_station"))
    .groupBy(col("start_station").as("src"), col("end_station").as("dst"))
    .agg(count(lit(1)).as("trips"))
  assert(eDf.count() > 0, "aucune arête")

  val verticesRDD: RDD[(VertexId, String)] =
    spark.sparkContext.parallelize(idMap.map { case (sid, id) => (id, sid) }.toSeq)
  val edgesRDD: RDD[Edge[Double]] = eDf.rdd.map { r =>
    Edge(bc.value(r.getAs[String]("src")), bc.value(r.getAs[String]("dst")),
         r.getAs[Long]("trips").toDouble)
  }
  val g = Graph(verticesRDD, edgesRDD, "")

  // graphe non pondéré pour pageRank / plus courts chemins (comparable à GraphFrames)
  val gU = g.mapEdges(_ => 1.0)

  val rows = ArrayBuffer[(String, String, String, String, Double)]()

  // 1. degrés (nb de liens) et degrés pondérés (nb de trajets)
  g.degrees.collect().foreach { case (id, d) =>
    val sid = rev(id); rows += ((cityOf(sid), "degree", sid, "degree", d.toDouble))
  }
  edgesRDD.map(e => (e.srcId, e.attr)).reduceByKey(_ + _).collect().foreach {
    case (id, w) => val sid = rev(id); rows += ((cityOf(sid), "degree", sid, "out_trips", w))
  }
  edgesRDD.map(e => (e.dstId, e.attr)).reduceByKey(_ + _).collect().foreach {
    case (id, w) => val sid = rev(id); rows += ((cityOf(sid), "degree", sid, "in_trips", w))
  }

  // 2. PageRank : stations les plus centrales
  val pr = gU.pageRank(0.0001).vertices.collect()
  assert(pr.length == idMap.size, s"pageRank ${pr.length} != ${idMap.size} sommets")
  pr.foreach { case (id, rank) =>
    val sid = rev(id); rows += ((cityOf(sid), "pagerank", sid, "pagerank", rank))
  }
  println("=== top 10 PageRank (GraphX) ===")
  pr.sortBy(-_._2).take(10).foreach { case (id, rank) =>
    println(f"${rev(id)}%-12s ${rank}%10.4f  ${cityOf(rev(id))}")
  }

  // 3. composantes connexes (sous-réseaux, ex. une par ville)
  val cc = gU.connectedComponents().vertices.collect()
  val nComp = cc.map(_._2).distinct.length
  println(s"=== composantes connexes : $nComp ===")
  assert(nComp >= 1)
  cc.foreach { case (id, comp) =>
    val sid = rev(id); rows += ((cityOf(sid), "component", sid, "component", comp.toDouble))
  }

  // 4. plus courts chemins (en nombre d'hors-arrêt) vers 2 gares de référence
  val gares = silver.join(stations.filter(col("zone_type") === "gare"),
                          col("start_station") === col("station_id"))
    .groupBy(silver("city"), col("station_id")).agg(count(lit(1)).as("n"))
    .orderBy(desc("n")).collect()
  val refs = ArrayBuffer[String]()
  val seen = scala.collection.mutable.Set[String]()
  for (r <- gares if refs.size < 2) {
    val city = r.getString(0)
    if ((city == "Casablanca" || city == "Rabat") && !seen(city)) {
      seen += city; refs += r.getString(1)
    }
  }
  assert(refs.size == 2, s"références introuvables : $refs")
  val landmarks: Seq[VertexId] = refs.map(sid => idMap(sid))
  println(s"=== shortestPaths vers : ${refs.mkString(", ")} ===")
  val sp = ShortestPaths.run(gU, landmarks).vertices.collect()
  var spSeen = 0
  sp.foreach { case (id, hops) =>
    val sid = rev(id)
    for ((landmark, dist) <- hops) {
      rows += ((cityOf(sid), "shortest_path", sid, s"to_${rev(landmark)}", dist.toDouble))
      spSeen += 1
    }
  }
  assert(spSeen > 0, "aucun plus court chemin calculé")

  // 5. export Parquet partitionné city / type
  import spark.implicits._
  rows.toDF("city", "type", "station_id", "metric", "value")
    .write.mode("overwrite").partitionBy("city", "type")
    .parquet(s"$goldPath/graphx_metrics")
  println(s"=== ASSERT OK : ${rows.size} métriques écrites dans $goldPath/graphx_metrics ===")
  println(s"sommets=${idMap.size} arêtes=${eDf.count()} composantes=$nComp refs=$refs")
} catch {
  case t: Throwable =>
    t.printStackTrace()
    System.exit(1)
}
System.exit(0)
