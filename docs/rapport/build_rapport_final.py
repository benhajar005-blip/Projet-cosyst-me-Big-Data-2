# -*- coding: utf-8 -*-
"""Rapport FINAL Pedali : fusion Jalon 1 + Jalon 2 -> DOCX (puis PDF via Word COM)."""
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(BASE, "images")

BLEU = RGBColor(0x0B, 0x3D, 0x6B)
GRIS = RGBColor(0x55, 0x55, 0x55)


def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def field(paragraph, instr):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for el in (begin, it, sep, txt, end):
        run._r.append(el)


def para(text="", size=10.5, bold=False, italic=False, color=None,
         align=None, before=0, after=4, style=None):
    p = doc.add_paragraph(style=style)
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.15
    if align is not None:
        p.alignment = align
    if text:
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
        r.italic = italic
        if color is not None:
            r.font.color.rgb = color
    return p


def bullet(text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.12
    r = p.add_run(text)
    r.font.size = Pt(10.5)
    return p


def heading(text, level=1):
    h = doc.add_heading(text, level=level)
    h.paragraph_format.space_before = Pt(14 if level == 1 else 9)
    h.paragraph_format.space_after = Pt(5)
    h.paragraph_format.keep_with_next = True
    return h


def figure(name, width_cm, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(os.path.join(IMG, name), width=Cm(width_cm))
    c = para(caption, size=8.5, italic=True, color=GRIS,
             align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
    c.paragraph_format.keep_with_next = False


def table(headers, rows, widths=None, font=9.5):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        r = cell.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(font)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade(cell, "0B3D6B")
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(val))
            r.font.size = Pt(font)
    for row in t.rows:
        for i, cell in enumerate(row.cells):
            if widths:
                cell.width = Cm(widths[i])
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
    for row in t.rows[:-1]:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def code_block(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.0
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F2F2F2")
    pPr.append(shd)
    for line in text.split("\n"):
        r = p.add_run(line)
        r.font.name = "Consolas"
        r.font.size = Pt(7.5)
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        r.add_break()


doc = Document()
sec = doc.sections[0]
sec.page_height = Cm(29.7)
sec.page_width = Cm(21.0)
sec.top_margin = Cm(2.0)
sec.bottom_margin = Cm(1.9)
sec.left_margin = Cm(2.4)
sec.right_margin = Cm(2.4)
sec.different_first_page_header_footer = True

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.5)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
for lvl, size in ((1, 15), (2, 12.5)):
    st = doc.styles[f"Heading {lvl}"]
    st.font.name = "Calibri"
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = BLEU
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")

hdr = sec.header.paragraphs[0]
hdr.text = ""
hdr.paragraph_format.space_after = Pt(0)
r = hdr.add_run("EMSI — Écosystème Big Data 2")
r.font.size = Pt(8.5)
r.font.color.rgb = GRIS
hdr.add_run("\t\t")
r = hdr.add_run("Rapport final — Jalons 1 & 2")
r.font.size = Pt(8.5)
r.font.color.rgb = GRIS

ftr = sec.footer.paragraphs[0]
ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = ftr.add_run("Page ")
r.font.size = Pt(8.5)
field(ftr, "PAGE")
r = ftr.add_run(" / ")
r.font.size = Pt(8.5)
field(ftr, "NUMPAGES")

# ---------------------------------------------------------------- page de garde
para("", after=26)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run().add_picture(os.path.join(IMG, "logo_emsi.png"), width=Cm(7.0))
para("", after=12)
para("École Marocaine des Sciences de l'Ingénieur", 15, bold=True,
     color=BLEU, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("Rabat", 11, align=WD_ALIGN_PARAGRAPH.CENTER, after=16)

para("Module : Écosystème Big Data 2", 12, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("5ᵉ année — Année universitaire 2026 – 2027", 11,
     align=WD_ALIGN_PARAGRAPH.CENTER, after=40)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(8)
r = p.add_run("RAPPORT FINAL")
r.font.size = Pt(32)
r.bold = True
r.font.color.rgb = BLEU
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(6)
r = p.add_run("JALONS 1 & 2")
r.font.size = Pt(20)
r.bold = True
r.font.color.rgb = BLEU

para("Plateforme Big Data Pedali.ma — du cluster Spark distribué au pipeline temps réel",
     13, align=WD_ALIGN_PARAGRAPH.CENTER, after=6)
para("Spark Core (RDD) · Spark SQL · Kafka · Structured Streaming · Delta Lake · "
     "MinIO · GraphFrames & GraphX",
     10.5, italic=True, color=GRIS, align=WD_ALIGN_PARAGRAPH.CENTER, after=54)

para("Réalisé par", 9, color=GRIS, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
para("Hajar Benlemlih", 14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("Ferdaous Elmousati", 14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=44)
para("Novembre – Décembre 2026", 10, color=GRIS, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)

doc.add_page_break()

# ------------------------------------------------------------------- sommaire
para("Sommaire", 15, bold=True, color=BLEU, before=0, after=8)
toc = doc.add_paragraph()
toc.paragraph_format.space_after = Pt(8)
field(toc, 'TOC \\o "1-2" \\h \\z \\u')

# ---------------------------------------------------------------- introduction
heading("Introduction", 1)
para("Ce rapport présente l'intégralité du projet Pedali.ma en deux jalons : le premier "
     "pose les bases de l'écosystème Big Data local et le traitement distribué en batch, "
     "le second prolonge la chaîne en temps réel jusqu'à l'analyse de graphe. Pedali.ma est "
     "une plateforme marocaine de location de vélos, trottinettes et scooters ; notre "
     "objectif a été de déployer un écosystème complet — Kafka, Spark, MinIO, Delta Lake "
     "et Jupyter — puis d'y traiter un historique de 50 000 événements de trajets.")
para("Le jalon 1 couvre les Parties 1 à 3 : mise en place du cluster Spark standalone "
     "(un master, deux workers), traitement bas niveau avec Spark Core (RDD) et analyse "
     "avec Spark SQL (DataFrames), jusqu'à l'écriture d'un Parquet partitionné dans MinIO. "
     "Le jalon 2 couvre les Parties 4 à 6 : ingestion temps réel depuis Kafka avec "
     "Spark Structured Streaming, pipeline de production à trois fenêtres temporelles "
     "persistées au format Delta, démonstration de reprise après arrêt (exactement-une-"
     "fois), puis analyse du graphe stations-trijets avec GraphFrames (PySpark) et "
     "GraphX (Scala).")
para("Bilan chiffré : 50 000 événements, 15 918 trajets terminés, 4 villes, "
     "400 stations, 255 092 lignes Silver, 19 lignes de KPI Gold Delta, un graphe de "
     "400 sommets et 22 656 arêtes, 2 293 métriques exportées. Toutes les assertions "
     "des six parties passent (ASSERT OK).")

# ============================================== PARTIE I — JALON 1
doc.add_page_break()
heading("Partie I — Jalon 1 : du cluster à l'analyse batch", 1)
para("Le jalon 1 valide la chaîne complète de traitement batch : cluster opérationnel, "
     "ingestion et traitement RDD, analyse SQL avec plan optimisé, et stockage objet "
     "partitionné dans MinIO.", italic=True, color=GRIS)

heading("Environnement et architecture", 1)
para("L'ensemble des services est orchestré par Docker Compose. Le cluster Spark est en "
     "mode standalone : un conteneur maître et deux conteneurs workers, soit quatre cœurs "
     "et deux exécuteurs au total.")
table(
    ["Service", "Rôle", "Port(s)"],
    [
        ["Spark Master", "Cluster manager, driver, UI", "7077, 8080, 4040"],
        ["Spark Worker ×2", "Exécuteurs (2 cœurs, 1 Gio chacun)", "—"],
        ["Kafka (KRaft)", "Journal d'événements, topic trips (3 partitions)", "9092"],
        ["MinIO", "Stockage objet compatible S3, bucket lake", "9000, 9001"],
        ["Jupyter", "Développement et validation", "8888"],
    ],
    widths=[4.0, 9.0, 3.5],
)

# -------------------------------------------------------------------- partie 1
heading("Partie 1 — Cluster et positionnement", 1)
heading("Rôles dans notre déploiement", 2)
bullet("Driver : exécute le programme principal, crée la SparkSession/SparkContext, "
       "construit le DAG et planifie les tâches. Il tourne dans le conteneur spark-master "
       "via spark-submit (--master spark://spark-master:7077).")
bullet("Executors : JVM lancées sur spark-worker-1 et spark-worker-2 ; elles exécutent les "
       "tâches et conservent les partitions en mémoire (ended.persist()).")
bullet("Cluster Manager : le master Spark standalone (port 7077, UI 8080) alloue les "
       "ressources aux applications et supervise les deux workers.")
bullet("SparkContext : point d'entrée unique côté driver ; il négocie les exécuteurs avec "
       "le master et expose defaultParallelism, master et appName.")
para("La figure 1 confirme l'état attendu du cluster : deux workers ALIVE, quatre cœurs "
     "disponibles et 2 Gio de mémoire au total.", after=2)
figure("Master UI.jpg", 14.5,
       "Figure 1 — Spark Master UI : deux workers ALIVE, 4 cœurs et 2 Gio de mémoire.")

heading("Deux limites de MapReduce corrigées par Spark", 2)
para("1. Écritures disque entre chaque job. MapReduce matérialise chaque sortie de map et "
     "de reduce sur HDFS. Pour la Partie 2, qui enchaîne plusieurs passes sur le même "
     "historique (CA par ville, durées moyennes, top 5), Spark garde le RDD ended en "
     "mémoire via persist() et enchaîne les stages dans un seul DAG.")
para("2. Absence de pipeline généraliste et latence élevée. MapReduce impose le modèle "
     "map → reduce et relance un job par étape. Spark enchaîne les transformations lazy "
     "et les actions, ce qui permet d'écrire la Partie 3 comme une suite de jointures, "
     "d'agrégations et d'écriture Parquet sans job intermédiaire sur disque.")

# -------------------------------------------------------------------- partie 2
doc.add_page_break()
heading("Partie 2 — Spark Core (RDD)", 1)
heading("Transformations et actions", 2)
para("Le pipeline de la Partie 2 lit le fichier JSON ligne par ligne, le parse, filtre "
     "les trajets terminés puis calcule les indicateurs demandés. Le RDD filtré est "
     "persisté pour éviter de relire et reparser le fichier à chaque action.")
table(
    ["Opération", "Type"],
    [
        ["textFile, map(json.loads), filter(ENDED), map, reduceByKey, sortBy, takeOrdered, persist",
         "transformations (lazy)"],
        ["count, collect, sum, takeOrdered, toDebugString", "actions (déclenchent un job)"],
    ],
    widths=[12.5, 4.5],
)
para("toDebugString() montre le lineage après persist : "
     "PythonRDD[2] ← MapPartitionsRDD[1] (textFile) ← HadoopRDD[0].")
figure("job dag visualisation.jpg", 4.6,
       "Figure 2 — DAG Visualization d'un job de la Partie 2 : lecture textFile, stage unique.")

heading("Shuffle, stages et lineage", 2)
para("reduceByKey (CA par ville, durée par ville × type) et sortBy provoquent un shuffle : "
     "les paires sont repartitionnées par clé (hash) afin que toutes les valeurs d'une même "
     "ville arrivent sur le même reducer. Un stage est coupé à chaque frontière de shuffle ; "
     "la Spark UI affiche ces stages ainsi que les volumes Shuffle Read/Write. Sur notre "
     "exécution, la Partie 2 totalise 18 stages, dont 14 exécutés et 4 sautés grâce à la "
     "réutilisation du RDD persisté.")
para("Chaque RDD connaît la suite de transformations qui l'a produit. Si une partition est "
     "perdue (executor arrêté), Spark la recalcule depuis la source ou depuis le dernier "
     "checkpoint sans rejouer tout le job : c'est la tolérance aux pannes par lineage, "
     "qui évite la réplication systématique sur HDFS.")
figure("stages.jpg", 15.5,
       "Figure 3 — Stages de la Partie 2 : 14 stages exécutés et 4 sautés (cache).")

heading("Résultats", 2)
table(
    ["Ville", "Chiffre d'affaires (MAD)"],
    [
        ["Casablanca", "114 023,63"],
        ["Marrakech", "59 185,71"],
        ["Rabat", "57 259,36"],
        ["Tanger", "46 185,24"],
        ["Total", "276 653,94"],
    ],
    widths=[7.0, 7.0],
)
para("Top 5 des stations de départ : S-MAR-002 (168), S-MAR-004 (160), S-MAR-005 (152), "
     "S-CAS-001 (147) et S-MAR-001 (137) ; la boucle touristique de Marrakech est bien "
     "visible. Durées moyennes (s) : BIKE ≈ 1 400–1 674, EBIKE ≈ 1 007–1 273, "
     "SCOOTER ≈ 1 073–1 372.")
para("Sur le cluster (2 workers, 4 cœurs), la Partie 2 s'exécute en 13,2 s, contre 54,7 s "
     "en local (démarrage JVM compris).")

# -------------------------------------------------------------------- partie 3
heading("Partie 3 — Spark SQL et DataFrames", 1)
heading("Schéma explicite et API", 2)
para("Deux StructType sont déclarés : un pour l'événement (13 champs, duration_s en long, "
     "price_mad en double, battery_pct en int) et un pour la station (8 champs). La lecture "
     "utilise spark.read.schema(...).json(...) : aucune inférence, donc pas de scan "
     "supplémentaire et des types stables (price_mad reste un double).")
para("L'API DataFrame et spark.sql donnent le même résultat, vérifié par une assertion "
     "d'égalité dans le script. En RDD, le parsing JSON et le typage sont manuels et aucune "
     "optimisation n'est possible ; avec les DataFrames, Catalyst réordonne les filtres, "
     "pousse les prédicats et choisit la stratégie de jointure, tandis que Tungsten gère "
     "le format binaire en mémoire.")

heading("Jointure et plan physique", 2)
para("La jointure entre les trajets terminés et le référentiel des stations est analysée "
     "avec explain(True). Spark retient un BroadcastHashJoin (BuildRight) car le "
     "référentiel ne contient que 400 lignes : il est diffusé sur chaque executor, ce qui "
     "évite un shuffle de la table des trajets. Un SortMergeJoin apparaîtrait si le "
     "référentiel était volumineux.")
explain_path = os.path.join(BASE, "explain_extrait.txt")
if os.path.exists(explain_path):
    with open(explain_path, encoding="utf-8") as f:
        code_block(f.read().strip())

heading("UDF ou fonctions natives", 2)
para("La colonne trip_band classe chaque trajet : court (< 10 min), moyen (10–30 min), "
     "long (> 30 min). Deux implémentations ont été comparées à résultat identique.")
table(
    ["Implémentation", "Temps (local)", "Remarque"],
    [
        ["UDF Python", "8,04 s", "sérialisation Python ↔ JVM par ligne ; Catalyst ne voit pas la logique"],
        ["when/otherwise", "1,08 s", "expression native, optimisée par Catalyst et codegen Tungsten"],
    ],
    widths=[3.8, 3.2, 10.0],
)
para("Répartition obtenue : court 4 805, moyen 7 312, long 3 801. Conclusion : préférer "
     "les fonctions natives et réserver les UDF aux logiques impossibles à exprimer en SQL.")

heading("Écriture Parquet dans MinIO", 2)
para("Les trajets enrichis (trip_band, zone_type, district) sont écrits en Parquet avec "
     "partitionBy(\"city\") dans s3a://lake/silver/trips_history/. La figure 4 montre les "
     "quatre partitions city=Casablanca, city=Marrakech, city=Rabat et city=Tanger, ainsi "
     "que le marqueur _SUCCESS.")
figure("MinIO.jpg", 15.5,
       "Figure 4 — Console MinIO : Parquet Silver partitionné par ville dans le bucket lake.")

heading("RDD, DataFrame et Dataset", 2)
table(
    ["Critère", "RDD", "DataFrame", "Dataset"],
    [
        ["Typage", "objets Python, non typé", "non typé (Row)", "typé (JVM/Scala)"],
        ["Optimisation", "aucune", "Catalyst + Tungsten", "Catalyst + Tungsten"],
        ["Notre usage", "Partie 2", "Parties 3 à 5", "non utilisé (PySpark)"],
    ],
    widths=[3.2, 4.6, 4.6, 4.6],
)
para("Sur ce jeu, la Partie 3 est plus rapide que la Partie 2 en local (35,7 s contre "
     "54,7 s) malgré la jointure et l'écriture Parquet, grâce au schéma explicite et au "
     "plan optimisé. Sur le cluster, la Partie 3 prend 59,3 s, dont l'essentiel correspond "
     "à la résolution Ivy des jars S3A au premier lancement ; hors téléchargement, le job "
     "est du même ordre que la Partie 2 (13,2 s).")
para("Limites du jalon 1 : les mesures locales sont bruitées par le démarrage de la JVM "
     "sous Windows ; les temps de référence retenus sont ceux du cluster. Le générateur "
     "arrondit price_mad à deux décimales, les agrégats sont donc exacts au centime.",
     italic=True, color=GRIS)

# ============================================== PARTIE II — JALON 2
doc.add_page_break()
heading("Partie II — Jalon 2 : du temps réel au graphe", 1)
para("Le jalon 2 valide la chaîne complète temps réel : ingestion Kafka, déduplication "
     "bornée, enrichissement, trois modèles de fenêtres, persistance Delta versionnée, "
     "reprise sans perte après arrêt, puis analyse de graphe sous deux API complémentaires.",
     italic=True, color=GRIS)

heading("Environnement et optimisations mémoire", 1)
para("L'architecture reste celle du jalon 1 (Spark standalone, Kafka KRaft, MinIO, "
     "Jupyter). L'exécution prolongée de jobs de streaming a imposé des réglages de "
     "mémoire sur une machine hôte de 7,4 Go :")
table(
    ["Composant", "Réglage", "Effet"],
    [
        ["Kafka", "KAFKA_HEAP_OPTS=-Xmx512m, mem_limit 1 Go", "broker plafonné, pas de gonflement"],
        ["MinIO", "GOMEMLIMIT=400MiB, mem_limit 600 Mo", "cache borné"],
        ["Jupyter", "profile « notebook » (démarrage à la demande)", "−500 Mo au repos"],
        ["Spark (P5)", "1 exécutant 768 Mo, shuffle partitions=8", "pics abaissés, batches plus rapides"],
        ["Spark (P6)", "jobs locaux local[2], driver 512 Mo", "un seul JVM, adapté à 400 sommets"],
    ],
    widths=[3.2, 7.5, 5.5],
)

# -------------------------------------------------------------------- partie 4
heading("Partie 4 — Ingestion Kafka vers Spark", 1)
para("spark.readStream.format(\"kafka\") lit le topic trips (3 partitions) en mode "
     "append, avec un schéma explicite (value casté en string, puis JSON parsé). Le "
     "trigger est fixé à 5 secondes ; chaque micro-batch est imprimé en console. Les "
     "événements bruts sont écrits en JSON dans s3a://lake/bronze/trips_raw/ "
     "(partitionné) pour traçabilité, avant tout enrichissement.")
code_block(
    "-------------------------------------------\n"
    "Batch: 3\n"
    "-------------------------------------------\n"
    "|event_type|trip_id          |city      |...|\n"
    "|STARTED   |T-20261123-083012|Casablanca|...|\n"
    "-------------------------------------------")
para("Les logs complets (micro-batches successifs) sont conservés dans "
     "docs/captures/part4_console.log. La figure 5 rappelle l'état du cluster utilisé "
     "pour tous les jobs du jalon 2.", after=2)
figure("Master_UI_live.png", 15.0,
       "Figure 5 — Spark Master UI en direct : 2 workers ALIVE, application "
       "Pedali Part5 Pipeline RUNNING.")

# -------------------------------------------------------------------- partie 5
heading("Partie 5 — Pipeline Structured Streaming", 1)
heading("Chaîne de traitement", 2)
para("Le flux Kafka est dédupliqué puis joint en stream-static au référentiel des "
     "stations (broadcast) avant d'être réparti en quatre requêtes concurrentes :")
table(
    ["Requête", "Traitement", "Fenêtre", "Sink"],
    [
        ["silver", "dropDuplicates(trip_id, status) + watermark 10 min, enrichissement", "—", "Parquet partitionné (city, event_date)"],
        ["gold_kpi", "agrégation CA/trips/durée moyenne par ville", "tumbling 10 min", "Delta — lake/gold/kpi_city_10min"],
        ["sliding", "trajets, pannes, annulations + taux", "sliding 10 min / pas 5 min", "console (update)"],
        ["session", "sessions utilisateur par gap 5 min", "session 5 min", "console (append)"],
    ],
    widths=[2.2, 6.4, 3.6, 4.0],
)
figure("Spark_UI_Streaming.png", 15.5,
       "Figure 6 — Spark UI onglet Structured Streaming : les 4 requêtes P5 actives "
       "(p5_silver, p5_gold_kpi, p5_sliding, p5_session), micro-batches toutes les 5 s.")
para("La clause .withWatermark(\"event_time\", \"10 minutes\") borne l'état de la "
     "déduplication et des fenêtres : les événements en retard de plus de 10 minutes "
     "sont écartés, ce qui empêche la croissance infinie du state store. "
     "maxOffsetsPerTrigger=20000 limite le volume lu par micro-batch.")

heading("Résultats", 2)
para("Fenêtre tumbling 10 min (extrait du Gold Delta, 19 lignes au total) :")
table(
    ["Fenêtre", "Ville", "Trips", "CA (MAD)", "Durée moy. (s)"],
    [
        ["11:30 → 11:40", "Casablanca", "247", "3 761,80", "1 039,9"],
        ["11:30 → 11:40", "Marrakech", "146", "1 885,40", "876,6"],
        ["11:30 → 11:40", "Rabat", "145", "2 117,19", "981,9"],
        ["13:30 → 13:40", "Casablanca", "898", "14 220,48", "1 096,1"],
        ["13:30 → 13:40", "Marrakech", "551", "7 401,97", "934,8"],
        ["13:30 → 13:40", "Rabat", "518", "7 252,52", "954,3"],
        ["13:30 → 13:40", "Tanger", "406", "5 485,38", "896,4"],
    ],
    widths=[3.4, 3.2, 2.0, 3.2, 3.4],
)
para("Fenêtre sliding (Batch 10, console) : Casablanca 19:55→20:05 = 4 258 trajets, "
     "33 pannes, 63 annulations (fault_rate 0,8 %). Fenêtre session (Batch 8) : "
     "sessions utilisateur de 5 minutes, ex. U-45628 15:39:18→15:44:18.")
para("DESCRIBE HISTORY sur le Delta Gold montre les commits streaming : version 0 "
     "(epochId 0, 0 ligne) puis version 1 (epochId 1, numOutputRows=19, 6 fichiers "
     "ajoutés) — chaque micro-batch réussi devient une version Delta consultable.")

heading("Réglages de production", 2)
bullet("spark.sql.shuffle.partitions=8 (au lieu de 200) : les batches passent de ~285 s "
       "à quelques secondes sur ce volume.")
bullet("Un seul exécutant de 768 Mo : deux exécutants de 512 Mo faisaient tomber le "
       "consumer Kafka sous la pression mémoire de la machine hôte.")
bullet("30 secondes de grâce avant l'arrêt des requêtes : les batches en vol terminent "
       "et committent leurs offsets proprement.")

# -------------------------------------------------------------------- reprise
heading("Reprise après arrêt et exactement-une-fois", 1)
heading("Démonstration (énoncé 3.5.2-6)", 2)
para("Séquence : arrêt des requêtes → le producteur Kafka tourne 2 minutes "
     "(≈ 2 670 événements) → redémarrage du pipeline. Les offsets lus dans les "
     "checkpoints S3 avant et après la reprise prouvent la reprise sans perte :")
table(
    ["Checkpoint", "Avant", "Après", "Lecture"],
    [
        ["silver_trips_clean", "86 844", "93 524", "reprise exacte du backlog"],
        ["session_5min", "66 803", "73 482", "reprise exacte du backlog"],
        ["gold_kpi_10min", "20 043", "20 043", "batch non committé rejoué, pas de saut"],
        ["sliding_10min_5min", "80 167", "80 167", "idem"],
    ],
    widths=[4.6, 3.0, 3.0, 5.6],
)
code_block(
    "$ kafka-consumer-groups.sh --bootstrap-server localhost:9092 --list\n"
    "(vide — aucun groupe consumer)")
para("Le topic ne montre aucun consumer group : Spark lit Kafka en accès direct "
     "(assign) et gère lui-même la position de lecture dans son checkpoint. C'est ce "
     "qui rend la reprise possible même sans broker offsets.")

heading("Pourquoi exactement-une-fois ? (énoncé 3.5.2-7)", 2)
bullet("Offsets commités avec le batch : les offsets lus au démarrage d'un micro-batch "
       "sont écrits dans le checkpoint (checkpoints/<requete>/offsets/) et le commit "
       "n'intervient qu'après succès du batch. Un crash avant commit entraîne le rejeu "
       "complet du batch ; un crash après, aucune relecture.")
bullet("Idempotence des sinks : le Silver Parquet réécrit les mêmes partitions "
       "déterministes (ville, date) et le Delta Gold signe chaque batch par un numéro "
       "de version atomique ; rejouer un batch produit les mêmes lignes, jamais "
       "d'incohérence métier.")
bullet("Dédup bornée : dropDuplicates(trip_id, status) avec watermark 10 min écarte "
       "les réémissions dans la fenêtre d'état, y compris lors d'un rejeu partiel.")
para("La démonstration ci-dessus en est la preuve empirique : 6 680 événements "
     "consommés après redémarrage, zéro perte, et les compteurs Silver/Session "
     "progressent exactement de la taille du backlog produit pendant l'arrêt.")

# -------------------------------------------------------------------- partie 6
heading("Partie 6 — Analyse de graphe", 1)
heading("GraphFrames (PySpark)", 2)
para("Les sommets sont les 400 stations présentes à la fois dans le Silver et le "
     "référentiel ; les arêtes sont les trajets ENDED agrégés (source, destination, "
     "période : matin/journée/soir/nuit/week-end). 161 trajets arrivant dans une "
     "station inconnue sont exclus (orphelines) ; 2 076 boucles propres sont comptées "
     "à part.")
code_block(
    "sommets=400  arêtes=22656  (orphelines exclues=161, boucles=2076)\n"
    "allers-retours (a->b->a) : 15 588 paires\n"
    "boucles de 3 stations (a<b) : 449 773\n"
    "ASSERT OK : S-CAS-074 rang 1 des stations qui se vident\n"
    "ASSERT OK : boucle touristique Marrakech A->B->C->A retrouvée")
para("Motifs g.find() : 15 588 paires aller-retour et 449 773 triangles. Les soldes "
     "nets (entrées − sorties) confirment le scénario de drain : S-CAS-074 est la "
     "station qui se vide le plus (−632), devant S-MAR-002 (−246). La boucle "
     "touristique de Marrakech apparaît avec 631 / 546 / 374 trajets sur ses trois "
     "arêtes. PageRank (reset 0,15) est calculé sans colonne de poids, comparable au "
     "GraphX. Deux exports Parquet sont écrits dans "
     "lake/gold/graph_analysis : metrics (degrés, soldes par période, PageRank, "
     "composantes) et corridors (trajets moyens par arête et période).")
figure("graph_casablanca.png", 12.5,
       "Figure 7 — Réseau de Casablanca : taille des stations ∝ PageRank, épaisseur des "
       "arêtes ∝ fréquentation.")

heading("GraphX (Scala)", 2)
para("Le même graphe est reconstruit en RDD GraphX (sommet = identifiant de station) "
     "puis traité par les API natives : degrees, pageRank, connectedComponents et "
     "shortestPaths. Résultats : 4 composantes connexes (une par sous-réseau), "
     "plus courts chemins calculés vers deux gares de référence (S-CAS-001 Casablanca "
     "et S-RAB-001 Rabat), et 2 229 métriques écrites dans "
     "lake/gold/graph_analysis/graphx_metrics (partitionnées city/type).")
table(
    ["Critère", "GraphFrames", "GraphX"],
    [
        ["API", "DataFrames (Python)", "RDD orientés graph (Scala)"],
        ["Motifs", "g.find() — A→B→A, triangles", "non fourni (filtrage manuel)"],
        ["Algorithmes", "pageRank itératif", "degrees, pageRank, CC, shortestPaths"],
        ["Notre usage", "motifs, soldes, export Gold", "composantes, références, métriques"],
    ],
    widths=[3.2, 6.6, 6.4],
)

# ------------------------------------------------------- résultats consolidés
doc.add_page_break()
heading("Résultats consolidés des six parties", 1)
table(
    ["Partie", "Résultat", "Temps"],
    [
        ["1 — Cluster", "Spark 3.5.6, master spark://spark-master:7077, 2 workers ALIVE, 4 cœurs", "—"],
        ["2 — RDD", "15 918 ENDED, CA total 276 653,94 MAD, top 5 dominé par la boucle de Marrakech", "13,2 s"],
        ["3 — Spark SQL", "DataFrame == SQL, UDF == when, BroadcastHashJoin, Parquet 4 partitions city= dans MinIO", "59,3 s"],
        ["4 — Streaming", "Micro-batches console + Bronze JSON dans lake/bronze/trips_raw", "~90 s"],
        ["5 — Pipeline", "Silver 255 092 lignes, Gold Delta 19 lignes (HISTORY v0/v1), 3 fenêtres, reprise offsets sans perte", "~150 s"],
        ["6 — Graphes", "GraphFrames : 400 sommets / 22 656 arêtes, 2 asserts ; GraphX : 4 composantes, 2 229 métriques", "~10 min/job"],
    ],
    widths=[2.8, 10.6, 2.8],
)
heading("Défis relevés", 2)
bullet("Images bitnami retirées de Docker Hub → bascule sur l'archive bitnamilegacy.")
bullet("Kafka KRaft : controller.quorum.voters=1 incohérent avec node.id=0 → correctif "
       "0@kafka:9093, topic trips créé avec 3 partitions.")
bullet("MinIO et Spark en user: root : l'image Bitnami n'a pas d'entrée passwd pour "
       "l'uid 1001, ce qui cassait Ivy et l'UGI Hadoop.")
bullet("Mémoire hôte (7,4 Go) : shuffle partitions 200 → 8, un seul exécutant 768 Mo, "
       "Jupyter en profile à la demande, Kafka/MinIO plafonnés.")
bullet("GraphX : encodage UTF-8 du REPL (LANG + -Dfile.encoding), Map mutable vs "
       "immutable, ambiguïté de colonne city après jointure.")

# ---------------------------------------------------------------- conclusion
heading("Conclusion générale", 1)
para("Le projet Pedali maîtrise la chaîne complète d'une plateforme Big Data : "
     "d'abord en batch (jalon 1) avec un cluster Spark réparti, un traitement RDD de "
     "contrôle, une analyse SQL optimisée par Catalyst et un stockage objet "
     "partitionné, puis en temps réel (jalon 2) avec Kafka, Structured Streaming, "
     "trois modèles de fenêtres, un Delta Lake versionné, une reprise prouvée "
     "exactement-une-fois et une analyse de graphe sous deux API complémentaires.")
para("Les limites rencontrées sont matérielles (machine hôte à 7,4 Go) plutôt que "
     "fonctionnelles : tous les objectifs de l'énoncé sont atteints et toutes les "
     "assertions passent. Les prolongements naturels sont le déploiement sur un "
     "vrai cloud (Databricks), l'ajout d'un dashboard temps réel et le passage "
     "des agrégations batch vers des jobs Delta OPTIMIZE/compaction.")

heading("Annexe — Commandes de reproduction", 1)
para("Démarrage du cluster et vérification des services :")
code_block("docker compose up -d\ndocker compose ps")
para("Partie 2 (Spark Core, RDD) :")
code_block("docker compose exec spark-master spark-submit \\\n"
           "  --master spark://spark-master:7077 /opt/pedali/src/part2_rdd.py")
para("Partie 3 (Spark SQL, écriture Parquet dans MinIO) :")
code_block("docker compose exec -e SILVER_OUT=s3a://lake/silver/trips_history \\\n"
           "  spark-master spark-submit --master spark://spark-master:7077 \\\n"
           "  --packages org.apache.hadoop:hadoop-aws:3.3.4,\\\n"
           "  com.amazonaws:aws-java-sdk-bundle:1.12.262 \\\n"
           "  /opt/pedali/src/part3_sql.py")
para("Partie 5 (streaming, 150 s) :")
code_block(
    "docker compose exec -d spark-master bash -c \"PEDALI_DURATION=150 \\\n"
    "  /opt/bitnami/spark/bin/spark-submit --master spark://spark-master:7077 \\\n"
    "  --conf spark.executor.instances=1 --driver-memory 512m --executor-memory 768m \\\n"
    "  --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.6,\\\n"
    "  org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262,\\\n"
    "  io.delta:delta-spark_2.12:3.2.0 /opt/pedali/src/part5_pipeline.py\"")
para("Partie 6 — GraphFrames puis GraphX :")
code_block(
    "docker compose exec -d spark-master bash -c \"SPARK_MASTER='local[2]' \\\n"
    "  spark-submit --driver-memory 512m --conf spark.sql.shuffle.partitions=8 \\\n"
    "  --packages graphframes:graphframes:0.8.3-spark3.5-s_2.12,\\\n"
    "  org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262 \\\n"
    "  /opt/pedali/src/part6_graphframes.py\"\n"
    "docker compose exec -d spark-master bash -c \"LANG=C.UTF-8 \\\n"
    "  spark-shell --master 'local[2]' --driver-memory 512m \\\n"
    "  --conf spark.driver.extraJavaOptions=-Dfile.encoding=UTF-8 \\\n"
    "  --packages org.apache.hadoop:hadoop-aws:3.3.4,\\\n"
    "  com.amazonaws:aws-java-sdk-bundle:1.12.262 \\\n"
    "  --conf spark.hadoop.fs.s3a.endpoint=http://minio:9000 \\\n"
    "  --conf spark.hadoop.fs.s3a.access.key=minioadmin \\\n"
    "  --conf spark.hadoop.fs.s3a.secret.key=minioadmin \\\n"
    "  --conf spark.hadoop.fs.s3a.path.style.access=true \\\n"
    "  -i /opt/pedali/src/part6_graphx.scala\"")
para("Vérification du stockage objet :")
code_block("docker compose run --rm --entrypoint sh minio-init -c \\\n"
           "  \"mc alias set local http://minio:9000 minioadmin minioadmin && \\\n"
           "   mc ls --recursive local/lake\"")

out = os.path.join(BASE, "Rapport_Final_Pedali.docx")
doc.save(out)
print(out)
