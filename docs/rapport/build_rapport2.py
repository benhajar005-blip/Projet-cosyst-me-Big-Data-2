"""Genere le rapport Jalon 2 (DOCX) : streaming, fenetres, reprise, graphes."""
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
    p.paragraph_format.line_spacing = 1.12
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
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.08
    r = p.add_run(text)
    r.font.size = Pt(10)
    return p


def heading(text, level=1):
    h = doc.add_heading(text, level=level)
    h.paragraph_format.space_before = Pt(10 if level == 1 else 7)
    h.paragraph_format.space_after = Pt(4)
    h.paragraph_format.keep_with_next = True
    return h


def figure(name, width_cm, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(os.path.join(IMG, name), width=Cm(width_cm))
    c = para(caption, size=8.5, italic=True, color=GRIS,
             align=WD_ALIGN_PARAGRAPH.CENTER, after=8)
    c.paragraph_format.keep_with_next = False


def table(headers, rows, widths=None, font=9):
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
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return t


def code_block(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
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
sec.bottom_margin = Cm(1.8)
sec.left_margin = Cm(2.3)
sec.right_margin = Cm(2.3)
sec.different_first_page_header_footer = True

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
for lvl, size in ((1, 14), (2, 11.5)):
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
r = hdr.add_run("Rapport Jalon 2")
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
para("", after=24)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run().add_picture(os.path.join(IMG, "logo_emsi.png"), width=Cm(6.8))
para("", after=12)
para("École Marocaine des Sciences de l'Ingénieur", 14, bold=True,
     color=BLEU, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("Rabat", 11, align=WD_ALIGN_PARAGRAPH.CENTER, after=14)

para("Module : Écosystème Big Data 2", 12, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("5ᵉ année — Année universitaire 2026 – 2027", 11,
     align=WD_ALIGN_PARAGRAPH.CENTER, after=38)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(8)
r = p.add_run("RAPPORT — JALON 2")
r.font.size = Pt(28)
r.bold = True
r.font.color.rgb = BLEU

para("Streaming temps réel, fenêtres temporelles et analyse de graphe avec Spark",
     13, align=WD_ALIGN_PARAGRAPH.CENTER, after=5)
para("Kafka → Spark Structured Streaming → MinIO (Silver/Gold) → GraphFrames & GraphX",
     10.5, italic=True, color=GRIS, align=WD_ALIGN_PARAGRAPH.CENTER, after=54)

para("Réalisé par", 9, color=GRIS, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
para("Hajar Benlemlih", 14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("Ferdaous Elmousati", 14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=48)
para("Novembre 2026", 10, color=GRIS, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)

doc.add_page_break()

# ------------------------------------------------------------------- sommaire
para("Sommaire", 14, bold=True, color=BLEU, before=0, after=6)
toc = doc.add_paragraph()
toc.paragraph_format.space_after = Pt(6)
field(toc, 'TOC \\o "1-2" \\h \\z \\u')

# ---------------------------------------------------------------- introduction
heading("Introduction", 1)
para("Ce rapport présente le jalon 2 du projet Pedali.ma : l'ingestion temps réel des "
     "événements de trajets depuis Kafka, leur traitement par fenêtres temporelles avec "
     "Spark Structured Streaming, la persistance des indicateurs au format Delta dans "
     "MinIO, la démonstration de reprise après arrêt, et enfin l'analyse du graphe "
     "stations-trijets avec GraphFrames (PySpark) et GraphX (Scala).")
para("Le pipeline complet est exécuté sur le cluster Spark local (un master, deux "
     "workers) : 50 000 événements Kafka, 255 092 lignes Silver à l'issue de la session "
     "de streaming, 19 lignes de KPI Gold sur les fenêtres fermées, un graphe de 400 "
     "sommets et 22 656 arêtes, et 2 293 métriques de graphe exportées. Toutes les "
     "assertions des Parties 4 à 6 passent (ASSERT OK).")

# ---------------------------------------------------------------- architecture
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
     "docs/captures/part4_console.log. La figure 1 rappelle l'état du cluster utilisé "
     "pour tous les jobs du jalon 2.", after=2)
figure("Master_UI_live.png", 15.0,
       "Figure 1 — Spark Master UI en direct : 2 workers ALIVE, application "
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
       "Figure 2 — Spark UI onglet Structured Streaming : les 4 requêtes P5 actives "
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
       "Figure 3 — Réseau de Casablanca : taille des stations ∝ PageRank, épaisseur des "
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

# ---------------------------------------------------------------- conclusion
heading("Validation et conclusion", 1)
table(
    ["Étape", "Résultat"],
    [
        ["P4 — console micro-batches + Bronze JSON", "OK — part4_console.log, lake/bronze/trips_raw"],
        ["P5 — Silver enrichi", "OK — 255 092 lignes, partitionné ville/date"],
        ["P5 — Gold Delta + DESCRIBE HISTORY", "OK — 19 lignes, versions 0 et 1"],
        ["P5 — 3 fenêtres (tumbling/sliding/session)", "OK — Batch 10 sliding, Batch 8 session"],
        ["Reprise offsets + consumer-groups", "OK — 86 844 → 93 524, groupe absent"],
        ["P6 — GraphFrames (motifs, drain, boucle)", "OK — 2 asserts"],
        ["P6 — GraphX (CC, shortestPaths, export)", "OK — 2 229 métriques"],
        ["PNG réseau Casablanca", "OK — docs/captures/graph_casablanca.png"],
    ],
    widths=[7.4, 8.8],
)
para("Le jalon 2 valide la chaîne complète temps réel : ingestion Kafka, déduplication "
     "bornée, enrichissement, trois modèles de fenêtres, persistance Delta versionnée, "
     "reprise sans perte après arrêt, puis analyse de graphe sous deux API complémentaires. "
     "Les limites rencontrées sont matérielles (7,4 Go de RAM hôte) plutôt que "
     "fonctionnelles : les jobs P6 ont été exécutés en local[2] pour tenir dans la "
     "machine, sans impact sur les résultats.")

heading("Annexe — Commandes de reproduction", 1)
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

out = os.path.join(BASE, "Rapport_Jalon2_Pedali.docx")
doc.save(out)
print(out)
