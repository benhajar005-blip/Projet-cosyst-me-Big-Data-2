"""Genere le rapport Jalon 1 (DOCX) : page de garde EMSI, sommaire, figures."""
import os

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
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
sec.top_margin = Cm(2.2)
sec.bottom_margin = Cm(2.0)
sec.left_margin = Cm(2.5)
sec.right_margin = Cm(2.5)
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
r = hdr.add_run("Rapport Jalon 1")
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
para("", after=30)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run().add_picture(os.path.join(IMG, "logo_emsi.png"), width=Cm(7.2))
para("", after=14)
para("École Marocaine des Sciences de l'Ingénieur", 15, bold=True,
     color=BLEU, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("Rabat", 11, align=WD_ALIGN_PARAGRAPH.CENTER, after=18)

p = para("Module : Écosystème Big Data 2", 12, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
p = para("5ᵉ année — Année universitaire 2026 – 2027", 11,
         align=WD_ALIGN_PARAGRAPH.CENTER, after=46)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(10)
r = p.add_run("RAPPORT — JALON 1")
r.font.size = Pt(30)
r.bold = True
r.font.color.rgb = BLEU

para("Mise en place d'un écosystème Big Data et traitement distribué avec Spark",
     14, align=WD_ALIGN_PARAGRAPH.CENTER, after=6)
para("Cluster Docker, Spark Core (RDD), Spark SQL (DataFrames) et stockage objet MinIO",
     10.5, italic=True, color=GRIS, align=WD_ALIGN_PARAGRAPH.CENTER, after=70)

para("Réalisé par", 9, color=GRIS, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
para("Hajar Benlemlih", 14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
para("Ferdaous Elmousati", 14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=60)
para("Novembre 2026", 10, color=GRIS, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)

doc.add_page_break()

# ------------------------------------------------------------------- sommaire
para("Sommaire", 15, bold=True, color=BLEU, before=0, after=8)
toc = doc.add_paragraph()
toc.paragraph_format.space_after = Pt(8)
field(toc, 'TOC \\o "1-2" \\h \\z \\u')

# ---------------------------------------------------------------- introduction
heading("Introduction", 1)
para("Ce rapport présente le premier jalon du projet Pedali.ma, plateforme de location de "
     "vélos, trottinettes et scooters. L'objectif est de déployer un écosystème Big Data "
     "local — Kafka, Spark, MinIO et Jupyter — puis de traiter un historique de trajets "
     "en trois étapes : mise en place du cluster et positionnement des composants, "
     "traitement bas niveau avec Spark Core (RDD), et analyse avec Spark SQL (DataFrames).")
para("Le jeu de données contient 50 000 événements, dont 15 918 trajets terminés (ENDED) "
     "répartis sur quatre villes : Casablanca, Marrakech, Rabat et Tanger. Tous les "
     "traitements sont exécutés sur le cluster Spark (un master, deux workers) et les "
     "résultats nettoyés sont stockés dans MinIO au format Parquet partitionné.")

# ------------------------------------------------------------- environnement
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

# ------------------------------------------------------------------- conclusion
heading("Limites et conclusion", 1)
para("Les mesures locales sont bruitées par le démarrage de la JVM sous Windows ; les "
     "temps de référence retenus sont ceux du cluster. Le générateur arrondit price_mad à "
     "deux décimales, les agrégats sont donc exacts au centime.")
para("Ce jalon valide la chaîne complète : cluster Spark opérationnel, ingestion et "
     "traitement RDD, analyse SQL avec plan optimisé, et stockage objet partitionné dans "
     "MinIO. Les Parties 4 et 5 pourront s'appuyer sur cette base pour le streaming et "
     "l'explication des anomalies.")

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
para("Vérification du stockage objet :")
code_block("docker compose run --rm --entrypoint sh minio-init -c \\\n"
           "  \"mc alias set local http://minio:9000 minioadmin minioadmin && \\\n"
           "   mc ls --recursive local/lake\"")

out = os.path.join(BASE, "Rapport_Jalon1_Pedali.docx")
doc.save(out)
print(out)
