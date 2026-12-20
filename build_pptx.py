# -*- coding: utf-8 -*-
"""Presentation Pedali (Jalons 1 & 2) — style Canva/Pinterest : 16 diapos,
cartes arrondies, palette douce, notes speech, transitions avancees."""
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Emu, Inches, Pt
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(BASE, "docs", "rapport", "images")

# ----------------------------------------------------------------- palette
CREAM = RGBColor(0xFA, 0xF6, 0xF1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CLAY = RGBColor(0xD9, 0x8E, 0x73)
CLAY_DK = RGBColor(0xC4, 0x78, 0x5E)
SAGE = RGBColor(0x8F, 0xA9, 0x8E)
BLUE = RGBColor(0x8F, 0xB3, 0xCC)
SAND = RGBColor(0xED, 0xE0, 0xD4)
BLUSH = RGBColor(0xF6, 0xE7, 0xDE)
INK = RGBColor(0x3D, 0x3A, 0x36)
MUTED = RGBColor(0x8A, 0x85, 0x80)
CONSOLE = RGBColor(0x2E, 0x2B, 0x28)
MINT = RGBColor(0xC9, 0xD9, 0xC6)

SERIF = "Georgia"
SANS = "Calibri"

SW, SH = Inches(13.333), Inches(7.5)
M = Inches(0.7)                      # marge laterale
CW = SW - 2 * M                      # largeur utile

prs = Presentation()
prs.slide_width = SW
prs.slide_height = SH
BLANK = prs.slide_layouts[6]

NOTES = {}


# ----------------------------------------------------------------- helpers
def new_slide(bg=CREAM):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = bg
    return s


def rect(s, x, y, w, h, fill, rounded=False, radius=0.06, line=None, line_w=1.0):
    shp = s.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE, x, y, w, h)
    if rounded:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_w)
    shp.shadow.inherit = False
    return shp


def oval(s, x, y, w, h, fill, line=None, line_w=1.0):
    shp = s.shapes.add_shape(MSO_SHAPE.OVAL, x, y, w, h)
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_w)
    shp.shadow.inherit = False
    return shp


def text(s, x, y, w, h, runs, size=14, color=INK, bold=False, font=SANS,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.15,
         space_after=0, wrap=True, italic=False, caps_spacing=None):
    """runs : str ou liste [(txt, {opts}), ...] ou liste de paragraphs [ [runs], ... ]"""
    tb = s.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    if isinstance(runs, str):
        paras = [[(runs, {})]]
    elif runs and isinstance(runs[0], tuple):
        paras = [runs]
    else:
        paras = runs
    for i, prun in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        if not prun:
            prun = [("", {})]
        for t, o in prun:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", italic)
            f.color.rgb = o.get("color", color)
    return tb


def eyebrow(s, txt, x=None, y=None, color=CLAY):
    x = M if x is None else x
    y = Inches(0.55) if y is None else y
    text(s, x, y, CW, Inches(0.3), txt.upper(), size=11.5, color=color,
         bold=True, font=SANS)


def title(s, txt, sub=None, x=None, y=None, size=30, color=INK):
    x = M if x is None else x
    y = Inches(0.9) if y is None else y
    text(s, x, y, CW, Inches(0.6), txt, size=size, color=color, bold=True, font=SERIF)
    if sub:
        text(s, x, y + Inches(0.62), CW, Inches(0.35), sub, size=13,
             color=MUTED, font=SANS)


def footer(s, n):
    text(s, SW - M - Inches(1.2), SH - Inches(0.5), Inches(1.2), Inches(0.3),
         f"{n:02d} / 16", size=10, color=MUTED, align=PP_ALIGN.RIGHT)
    rect(s, M, SH - Inches(0.44), Inches(0.5), Pt(2.5), CLAY)


def place_img(s, name, x, y, w, h, caption=None):
    """Image 'contain' centree dans le cadre (x,y,w,h)."""
    path = os.path.join(IMG, name)
    iw, ih = Image.open(path).size
    ratio = iw / ih
    box = w / h
    if ratio >= box:
        dw, dh = w, Emu(int(w / ratio))
    else:
        dh, dw = h, Emu(int(h * ratio))
    dx = x + int((w - dw) / 2)
    dy = y + int((h - dh) / 2)
    s.shapes.add_picture(path, dx, dy, dw, dh)
    if caption:
        text(s, x, y + h + Inches(0.06), w, Inches(0.3), caption, size=9.5,
             color=MUTED, italic=True, align=PP_ALIGN.CENTER)


def stat_pill(s, x, y, w, h, big, label, accent=CLAY, big_size=30):
    rect(s, x, y, w, h, WHITE, rounded=True, radius=0.12)
    rect(s, x, y, Inches(0.09), h, accent, rounded=False)
    text(s, x + Inches(0.3), y + Inches(0.16), w - Inches(0.45), Inches(0.55),
         big, size=big_size, color=accent, bold=True, font=SERIF)
    text(s, x + Inches(0.3), y + h - Inches(0.52), w - Inches(0.45), Inches(0.4),
         label, size=11.5, color=INK, font=SANS)


def card(s, x, y, w, h, head, body, accent=CLAY, fill=WHITE, head_size=14.5,
         body_size=12, bullet=False):
    rect(s, x, y, w, h, fill, rounded=True, radius=0.07)
    text(s, x + Inches(0.28), y + Inches(0.2), w - Inches(0.55), Inches(0.35),
         head, size=head_size, color=accent, bold=True, font=SERIF)
    if bullet:
        paras = [[("\u25CF  ", {"color": accent, "size": body_size - 1.5}),
                  (b, {"color": INK, "size": body_size})] for b in body]
        text(s, x + Inches(0.28), y + Inches(0.62), w - Inches(0.55),
             h - Inches(0.8), paras, font=SANS, line_spacing=1.2, space_after=5)
    else:
        text(s, x + Inches(0.28), y + Inches(0.62), w - Inches(0.55),
             h - Inches(0.8), body, size=body_size, color=INK, font=SANS,
             line_spacing=1.22)


def rows_table(s, x, y, w, headers, rows, fracs, row_h=Inches(0.34),
               head_h=Inches(0.4), size=11):
    """Table 'Canva' dessinee en shapes : bandeau clay + lignes alternees."""
    cols = [Emu(int(w * f)) for f in fracs]
    rect(s, x, y, w, head_h, CLAY, rounded=True, radius=0.14)
    cx = x
    for i, htxt in enumerate(headers):
        text(s, cx + Inches(0.14), y + Inches(0.07), cols[i] - Inches(0.2),
             head_h, htxt, size=size, color=WHITE, bold=True, font=SANS)
        cx += cols[i]
    ry = y + head_h + Inches(0.05)
    for j, row in enumerate(rows):
        rect(s, x, ry, w, row_h, WHITE if j % 2 == 0 else BLUSH)
        cx = x
        for i, val in enumerate(row):
            text(s, cx + Inches(0.14), ry + Inches(0.055), cols[i] - Inches(0.2),
                 row_h, str(val), size=size - 0.5, color=INK, font=SANS)
            cx += cols[i]
        ry += row_h
    return ry


def numbered_item(s, x, y, w, n, head, body, accent=CLAY):
    d = Inches(0.42)
    oval(s, x, y, d, d, accent)
    text(s, x, y + Inches(0.055), d, d, str(n), size=13, color=WHITE,
         bold=True, align=PP_ALIGN.CENTER, font=SANS)
    text(s, x + Inches(0.6), y - Inches(0.01), w - Inches(0.6), Inches(0.32),
         head, size=13.5, color=INK, bold=True, font=SERIF)
    text(s, x + Inches(0.6), y + Inches(0.3), w - Inches(0.6), Inches(0.55),
         body, size=11, color=MUTED, font=SANS, line_spacing=1.12)


def set_notes(s, i, txt):
    s.notes_slide.notes_text_frame.text = txt
    NOTES[i] = True


# =============================================================== 01 — couverture
s = new_slide(CLAY)
rect(s, 0, 0, SW, Inches(0.14), CLAY_DK)
rect(s, SW - Inches(3.6), SH - Inches(0.14), Inches(3.6), Inches(0.14), CLAY_DK)
# logo sur carte blanche
rect(s, M, Inches(0.7), Inches(2.6), Inches(0.85), WHITE, rounded=True, radius=0.14)
s.shapes.add_picture(os.path.join(IMG, "logo_emsi.png"),
                     M + Inches(0.35), Inches(0.87), width=Inches(1.9))
text(s, M, Inches(1.95), Inches(9.5), Inches(0.4),
     "ÉCOLE MAROCAINE DES SCIENCES DE L'INGÉNIEUR  ·  RABAT",
     size=12.5, color=BLUSH, bold=True)
text(s, M, Inches(2.45), Inches(11.6), Inches(1.5),
     "Plateforme Big Data\nPedali.ma", size=48, color=WHITE, bold=True,
     font=SERIF, line_spacing=1.05)
rect(s, M, Inches(4.35), Inches(1.6), Pt(3), WHITE)
text(s, M, Inches(4.62), Inches(11.4), Inches(0.9),
     "Du cluster Spark distribué au pipeline temps réel\n"
     "Spark Core · Spark SQL · Kafka · Delta Lake · GraphFrames & GraphX",
     size=15.5, color=BLUSH, font=SANS, line_spacing=1.3)
# bandeau bas
rect(s, 0, SH - Inches(1.15), SW, Inches(1.15), CLAY_DK)
text(s, M, SH - Inches(0.92), Inches(7.5), Inches(0.4),
     [("Hajar Benlemlih", {"bold": True, "size": 15}),
      ("   ·   ", {"color": BLUSH, "size": 15}),
      ("Ferdaous Elmousati", {"bold": True, "size": 15})],
     color=WHITE, font=SANS)
text(s, M, SH - Inches(0.52), Inches(7.5), Inches(0.3),
     "Rapport final — Jalons 1 & 2  ·  Écosystème Big Data 2", size=11.5,
     color=BLUSH, font=SANS)
text(s, SW - M - Inches(4), SH - Inches(0.78), Inches(4), Inches(0.5),
     "Novembre – Décembre 2026", size=12.5, color=WHITE, align=PP_ALIGN.RIGHT,
     font=SANS, bold=True)
set_notes(s, 1, "Bonjour. Nous sommes Hajar Benlemlih et Ferdaous Elmousati, "
    "étudiantes en cinquième année à l'EMSI, et nous vous présentons aujourd'hui "
    "le rapport final de notre projet Pedali.ma, module Écosystème Big Data 2. "
    "Notre travail couvre les deux jalons du projet : le premier jalon a posé les "
    "bases de notre écosystème Big Data local — un cluster Spark, Kafka, MinIO — "
    "avec les traitements batch, et le second jalon a prolongé la chaîne en temps "
    "réel jusqu'à l'analyse de graphe. En quinze minutes, nous allons vous montrer "
    "l'architecture, les six parties techniques, les résultats mesurés et les défis "
    "que nous avons relevés.")

# =============================================================== 02 — plan
s = new_slide()
eyebrow(s, "Sommaire")
title(s, "Le parcours de notre projet", "De la mise en place du cluster à l'analyse de graphe")
items = [
    ("Le projet Pedali.ma", "Contexte, objectifs et architecture de la plateforme"),
    ("Le jeu de données", "50 000 événements de trajets, 4 villes, 400 stations"),
    ("Jalon 1 — Parties 1 à 3", "Cluster Spark, RDD, Spark SQL et stockage MinIO"),
    ("Jalon 2 — Parties 4 et 5", "Kafka, Structured Streaming, fenêtres et Delta Lake"),
    ("Reprise & exactement-une-fois", "Démonstration des offsets et explication"),
    ("Jalon 2 — Partie 6", "GraphFrames et GraphX : le graphe des stations"),
    ("Défis & optimisations", "Les bugs corrigés et les réglages de production"),
    ("Résultats & conclusion", "Bilan chiffré des six parties et perspectives"),
]
col_w = (CW - Inches(0.6)) / 2
for i, (h, b) in enumerate(items):
    col, row = i // 4, i % 4
    numbered_item(s, M + col * (col_w + Inches(0.6)),
                  Inches(2.15) + row * Inches(1.18), col_w, i + 1, h, b)
footer(s, 2)
set_notes(s, 2, "Voici le plan de la présentation. Nous commencerons par situer "
    "le projet Pedali et son architecture, puis nous passerons au jeu de données "
    "utilisé. Nous détaillerons ensuite le jalon 1 avec ses trois parties — le "
    "cluster, les RDD et Spark SQL — avant d'aborder le jalon 2 : le streaming "
    "Kafka, le pipeline à fenêtres, la démonstration de reprise après arrêt, et "
    "l'analyse de graphe. Nous terminerons par les défis techniques rencontrés "
    "lors du développement, puis par un bilan chiffré des six parties et les "
    "perspectives de notre travail.")

# =============================================================== 03 — le projet
s = new_slide()
eyebrow(s, "Contexte")
title(s, "Pedali.ma, la mobilité urbaine marocaine",
      "Plateforme de location de vélos, trottinettes et scooters")
card(s, M, Inches(2.15), (CW - Inches(0.5)) / 2, Inches(2.5), "Le contexte",
     "Pedali.ma est une plateforme marocaine de mobilité urbaine : elle met à "
     "disposition des vélos, trottinettes et scooters dans quatre grandes villes "
     "— Casablanca, Marrakech, Rabat et Tanger. Chaque trajet génère une série "
     "d'événements (réservation, déverrouillage, fin de trajet, panne, "
     "annulation) qui doivent être exploités pour piloter le réseau.",
     accent=CLAY)
x2 = M + (CW - Inches(0.5)) / 2 + Inches(0.5)
card(s, x2, Inches(2.15), (CW - Inches(0.5)) / 2, Inches(2.5), "Nos objectifs",
     ["Déployer un écosystème Big Data complet en local (Docker)",
      "Traiter l'historique de trajets en batch avec Spark",
      "Ingestion temps réel Kafka et fenêtres temporelles",
      "Analyser le graphe stations-trijets sous deux API"],
     accent=SAGE, bullet=True)
chips = ["Spark 3.5", "Kafka KRaft", "MinIO (S3)", "Delta Lake",
         "GraphFrames", "GraphX (Scala)", "Docker Compose"]
cx = M
for c in chips:
    w = Inches(0.42 + 0.105 * len(c))
    rect(s, cx, Inches(5.1), w, Inches(0.44), SAND, rounded=True, radius=0.5)
    text(s, cx, Inches(5.19), w, Inches(0.3), c, size=11.5, color=INK,
         align=PP_ALIGN.CENTER, bold=True)
    cx += w + Inches(0.18)
rect(s, M, Inches(5.95), CW, Inches(0.85), BLUSH, rounded=True, radius=0.12)
text(s, M + Inches(0.35), Inches(6.14), CW - Inches(0.7), Inches(0.5),
     "Deux jalons : le Jalon 1 (Parties 1-3) valide le batch sur cluster — "
     "le Jalon 2 (Parties 4-6) ajoute le temps réel, les fenêtres, la reprise "
     "et les graphes.", size=13, color=INK, italic=True, font=SANS)
footer(s, 3)
set_notes(s, 3, "Pedali.ma est une application marocaine de véhicules partagés : "
    "on débloque un vélo, une trottinette ou un scooter avec l'application, on "
    "roule, puis on termine le trajet. Chaque étape de ce cycle produit un "
    "événement, et c'est ce flux d'événements que nous exploitons. Notre "
    "objectif était double : d'une part construire un écosystème Big Data "
    "complet en local avec Docker — ce qui nous a permis de maîtriser chaque "
    "brique — et d'autre part traiter les données en deux temps : d'abord le "
    "batch historique, puis le temps réel. Vous voyez en bas les briques "
    "techniques maîtrisées : Spark, Kafka, MinIO, Delta Lake et les deux API "
    "de graphe. Le projet se découpe en deux jalons qui s'appuient l'un sur "
    "l'autre.")

# =============================================================== 04 — architecture
s = new_slide()
eyebrow(s, "Architecture")
title(s, "Un écosystème complet en local",
      "Docker Compose : Spark standalone + Kafka KRaft + MinIO + Jupyter")
services = [
    ("Spark Master", "Cluster manager\ndriver · UI 4040", "7077 · 8080", CLAY),
    ("Spark Workers ×2", "Exécuteurs\n2 cœurs · 1 Gio", "8081 · 8082", CLAY),
    ("Kafka (KRaft)", "Journal d'événements\ntopic trips · 3 partitions", "9092", SAGE),
    ("MinIO", "Stockage objet S3\nbucket lake", "9000 · 9001", BLUE),
    ("Jupyter", "Validation PySpark\nà la demande", "8888", MUTED),
]
gap = Inches(0.28)
cw = (CW - gap * 4) / 5
for i, (name, role, ports, accent) in enumerate(services):
    x = M + i * (cw + gap)
    rect(s, x, Inches(2.3), cw, Inches(2.5), WHITE, rounded=True, radius=0.09)
    rect(s, x, Inches(2.3), cw, Inches(0.13), accent, rounded=False)
    text(s, x + Inches(0.18), Inches(2.62), cw - Inches(0.36), Inches(0.7),
         name, size=14, color=INK, bold=True, font=SERIF, line_spacing=1.05)
    text(s, x + Inches(0.18), Inches(3.42), cw - Inches(0.36), Inches(0.9),
         role, size=11, color=MUTED, font=SANS, line_spacing=1.25)
    rect(s, x + Inches(0.18), Inches(4.28), cw - Inches(0.36), Inches(0.36),
         BLUSH, rounded=True, radius=0.5)
    text(s, x + Inches(0.18), Inches(4.35), cw - Inches(0.36), Inches(0.25),
         ports, size=10.5, color=CLAY_DK, bold=True, align=PP_ALIGN.CENTER)
rect(s, M, Inches(5.3), CW, Inches(1.35), WHITE, rounded=True, radius=0.08)
text(s, M + Inches(0.35), Inches(5.5), Inches(2.6), Inches(0.4),
     "Trois couches de données", size=14, color=CLAY, bold=True, font=SERIF)
layers = [("bronze", "données brutes JSON", SAGE),
          ("silver", "enrichi, partitionné", BLUE),
          ("gold", "KPI Delta + graphes", CLAY)]
lx = M + Inches(3.3)
for name, desc, col in layers:
    rect(s, lx, Inches(5.55), Inches(2.75), Inches(0.85), CREAM, rounded=True,
         radius=0.12)
    rect(s, lx + Inches(0.16), Inches(5.72), Inches(0.16), Inches(0.5), col)
    text(s, lx + Inches(0.45), Inches(5.7), Inches(2.2), Inches(0.3),
         name, size=13, color=INK, bold=True, font=SERIF)
    text(s, lx + Inches(0.45), Inches(6.0), Inches(2.2), Inches(0.3), desc,
         size=10, color=MUTED)
    lx += Inches(2.95)
footer(s, 4)
set_notes(s, 4, "Voici notre architecture. Tout est orchestré par Docker Compose "
    "sur notre machine : un conteneur Spark master qui porte le driver, deux "
    "workers qui exécutent les tâches — soit quatre cœurs au total — un broker "
    "Kafka en mode KRaft avec le topic trips découpé en trois partitions, MinIO "
    "qui fait office de stockage objet compatible S3 avec le bucket lake, et "
    "Jupyter pour la validation. Côté données, nous avons adopté la "
    "modélisation en trois couches : bronze pour les données brutes telles que "
    "reçues de Kafka, silver pour les données enrichies et partitionnées par "
    "ville, et gold pour les indicateurs prêts à consommer — les KPI au format "
    "Delta et les métriques de graphe. Cette architecture du jalon 1 a servi de "
    "socle au jalon 2, qui n'a rien changé à l'infrastructure.")

# =============================================================== 05 — donnees
s = new_slide()
eyebrow(s, "Données")
title(s, "50 000 événements de trajets",
      "Historique généré par producer.py — du 9 au 15 novembre 2026")
stats = [
    ("50 000", "événements générés", CLAY),
    ("15 918", "trajets terminés (ENDED)", SAGE),
    ("4", "villes : Casablanca, Marrakech,\nRabat, Tanger", BLUE),
    ("400", "stations dans le référentiel", CLAY_DK),
]
gap = Inches(0.3)
pw = (CW - gap * 3) / 4
for i, (big, lab, col) in enumerate(stats):
    stat_pill(s, M + i * (pw + gap), Inches(2.25), pw, Inches(1.55), big, lab,
              accent=col, big_size=32)
card(s, M, Inches(4.15), (CW - Inches(0.4)) / 2, Inches(1.35),
     "Répartition des statuts",
     "RESERVED 16 847  ·  UNLOCKED 15 960  ·  ENDED 15 918  ·  "
     "CANCELLED 891  ·  FAULT_REPORTED 384", accent=SAGE, body_size=11.5)
card(s, M + (CW - Inches(0.4)) / 2 + Inches(0.4), Inches(4.15),
     (CW - Inches(0.4)) / 2, Inches(1.35), "Qualité constatée",
     "16 531 trajets uniques, 2 541 en retard, 961 doublons filtrés — "
     "le nettoyage fait partie du pipeline.", accent=CLAY, body_size=11.5)
rect(s, M, Inches(5.8), CW, Inches(0.9), BLUSH, rounded=True, radius=0.1)
text(s, M + Inches(0.35), Inches(5.99), CW - Inches(0.7), Inches(0.55),
     "Format : JSONL — un événement par ligne, 13 champs (event_type, trip_id, "
     "city, station_id, duration_s, price_mad, battery_pct…), joint au "
     "référentiel de 400 stations (8 champs).", size=12.5, color=INK, font=SANS)
footer(s, 5)
set_notes(s, 5, "Le jeu de données est un historique de trajets généré par le "
    "producteur fourni : 50 000 événements couvrant une semaine, du 9 au 15 "
    "novembre. Parmi eux, 15 918 sont des trajets terminés, ce sont eux qui "
    "portent le chiffre d'affaires. On retrouve les cinq statuts du cycle de "
    "vie : réservation, déverrouillage, fin de trajet, annulation et "
    "signalement de panne. Côté qualité, le générateur introduit "
    "volontairement 961 doublons et 2 541 trajets en retard — c'est utile car "
    "notre pipeline de streaming devra justement gérer la déduplication et les "
    "événements en retard grâce au watermark. Le format est JSONL, un objet "
    "par ligne, et chaque trajet sera joint au référentiel des 400 stations "
    "pour enrichir les données.")

# =============================================================== 06 — P1 cluster
s = new_slide()
eyebrow(s, "Jalon 1 · Partie 1")
title(s, "Le cluster Spark et ses acteurs",
      "Spark 3.5.6 en mode standalone — master + 2 workers, 4 cœurs")
card(s, M, Inches(2.15), Inches(5.4), Inches(4.3), "Les quatre rôles",
     ["Driver — crée la SparkSession, construit le DAG et planifie les "
      "tâches (spark-submit dans spark-master)",
      "Executors — deux JVM sur worker-1 et worker-2, elles exécutent les "
      "tâches et gardent les partitions en mémoire (persist)",
      "Cluster Manager — le master standalone alloue les ressources et "
      "supervise les workers",
      "SparkContext — point d'entrée unique, expose defaultParallelism et "
      "appName"], accent=CLAY, bullet=True, body_size=11.5)
place_img(s, "Master UI.jpg", M + Inches(5.8), Inches(2.35), Inches(6.1),
          Inches(2.35), "Spark Master UI : deux workers ALIVE, 4 cœurs, 2 Gio")
rect(s, M + Inches(5.8), Inches(5.3), Inches(6.1), Inches(1.15), BLUSH,
     rounded=True, radius=0.1)
text(s, M + Inches(6.1), Inches(5.5), Inches(5.5), Inches(0.8),
     [[("Deux limites de MapReduce corrigées :", {"bold": True, "size": 12,
                                                   "color": CLAY_DK})],
      [("1. plus d'écritures disque entre chaque job (persist + DAG unique) — "
        "2. un pipeline généraliste : transformations lazy enchaînées.",
        {"size": 11.5, "color": INK})]], font=SANS, line_spacing=1.2)
footer(s, 6)
set_notes(s, 6, "La partie 1 consistait à positionner les composants du cluster. "
    "Quatre rôles à connaître : le driver, qui tourne dans le conteneur "
    "spark-master via spark-submit et qui construit le DAG ; les executors, "
    "les JVM réparties sur les deux workers, qui exécutent les tâches et "
    "stockent les partitions en mémoire grâce à persist ; le cluster manager, "
    "le master standalone qui alloue les ressources ; et le SparkContext, point "
    "d'entrée unique. La capture montre l'état réel : deux workers ALIVE, "
    "quatre cœurs, deux gigaoctets de mémoire. Nous profitons de cette partie "
    "pour rappeler les deux limites de MapReduce que Spark corrige : les "
    "écritures disque entre chaque job, et l'absence de pipeline généraliste — "
    "grâce aux transformations lazy, notre partie 2 enchaîne tout dans un seul "
    "DAG.")

# =============================================================== 07 — P2 RDD
s = new_slide()
eyebrow(s, "Jalon 1 · Partie 2")
title(s, "Spark Core : le contrôle par les RDD",
      "15 918 trajets ENDED — chiffre d'affaires calculé en 13,2 s sur cluster")
card(s, M, Inches(2.15), Inches(3.7), Inches(1.75), "Transformations (lazy)",
     "textFile · map(json.loads) · filter(ENDED) · reduceByKey · sortBy · "
     "takeOrdered · persist", accent=SAGE, body_size=11)
card(s, M + Inches(4.0), Inches(2.15), Inches(3.7), Inches(1.75),
     "Actions (déclenchent un job)",
     "count · collect · sum · takeOrdered · toDebugString",
     accent=CLAY, body_size=11)
card(s, M + Inches(8.0), Inches(2.15), CW - Inches(8.0), Inches(1.75),
     "Shuffle & stages",
     "reduceByKey et sortBy coupent le DAG : 18 stages, 14 exécutés, 4 sautés "
     "grâce au cache.", accent=BLUE, body_size=11)
rows_table(s, M, Inches(4.2), Inches(5.6),
           ["Ville", "Chiffre d'affaires (MAD)"],
           [["Casablanca", "114 023,63"], ["Marrakech", "59 185,71"],
            ["Rabat", "57 259,36"], ["Tanger", "46 185,24"],
            ["Total", "276 653,94"]],
           [0.5, 0.5], row_h=Inches(0.31), size=11.5)
place_img(s, "stages.jpg", M + Inches(6.1), Inches(4.2), Inches(5.8),
          Inches(2.3), "Spark UI : 14 stages exécutés, 4 sautés (cache du RDD)")
footer(s, 7)
set_notes(s, 7, "La partie 2 est le cœur du premier jalon : le traitement bas "
    "niveau avec les RDD. Le pipeline lit le fichier JSON ligne par ligne, le "
    "parse, filtre les trajets terminés, puis calcule les indicateurs. Deux "
    "familles d'opérations : les transformations lazy, comme filter ou "
    "reduceByKey, qui ne font rien tant qu'on ne les déclenche pas ; et les "
    "actions, comme count ou collect, qui lancent réellement le job. Le RDD "
    "filtré est persisté en mémoire pour ne pas reparser le fichier à chaque "
    "action. Les reduceByKey provoquent un shuffle, ce qui coupe le DAG en "
    "stages : la Spark UI en affiche 18, dont 14 exécutés et 4 sautés parce que "
    "le cache a servi. Résultat : 276 653,94 MAD de chiffre d'affaires, avec "
    "Casablanca en tête, et 13,2 secondes sur le cluster contre 54,7 en local.")

# =============================================================== 08 — P3 SQL
s = new_slide()
eyebrow(s, "Jalon 1 · Partie 3")
title(s, "Spark SQL : le plan optimisé",
      "Schéma explicite, BroadcastHashJoin et écriture Parquet dans MinIO")
card(s, M, Inches(2.15), Inches(5.6), Inches(1.35), "Schéma explicite",
     "Deux StructType (13 + 8 champs) : aucune inférence, types stables, "
     "pas de scan supplémentaire.", accent=CLAY, body_size=11.5)
card(s, M, Inches(3.65), Inches(5.6), Inches(1.35), "Jointure : explain(True)",
     "BroadcastHashJoin (BuildRight) : les 400 stations sont diffusées sur "
     "chaque executor — pas de shuffle.", accent=SAGE, body_size=11.5)
card(s, M, Inches(5.15), Inches(5.6), Inches(1.35), "UDF ou natif ?",
     "trip_band : UDF Python 8,04 s vs when/otherwise 1,08 s — même "
     "résultat, 7× plus rapide en natif.", accent=BLUE, body_size=11.5)
place_img(s, "MinIO.jpg", M + Inches(6.1), Inches(2.5), Inches(5.8),
          Inches(2.2), "Parquet Silver partitionné city= dans s3a://lake/silver")
rect(s, M + Inches(6.1), Inches(5.15), Inches(5.8), Inches(1.35), BLUSH,
     rounded=True, radius=0.09)
text(s, M + Inches(6.4), Inches(5.33), Inches(5.2), Inches(1.05),
     [[("Le constat :", {"bold": True, "size": 12.5, "color": CLAY_DK})],
      [("DataFrame = SQL (assertion d'égalité) · Catalyst réordonne les "
        "filtres et choisit la jointure · Tungsten gère le format binaire.",
        {"size": 11.5, "color": INK})]], font=SANS, line_spacing=1.2)
footer(s, 8)
set_notes(s, 8, "La partie 3 passe aux DataFrames. Trois points clés. Premièrement, "
    "le schéma est déclaré explicitement avec deux StructType : aucune "
    "inférence, donc pas de scan supplémentaire et des types stables. "
    "Deuxièmement, la jointure entre les trajets et les stations a été analysée "
    "avec explain(True) : Spark retient un BroadcastHashJoin parce que le "
    "référentiel ne compte que 400 lignes — il le diffuse sur chaque executor "
    "et évite un coûteux shuffle. Troisièmement, nous avons comparé une UDF "
    "Python à la fonction native when pour classer les trajets : même "
    "résultat, mais 8 secondes contre 1 — Catalyst ne peut pas optimiser une "
    "UDF, car il ne voit pas son contenu. Le résultat est écrit en Parquet "
    "partitionné par ville dans MinIO, comme le montre la capture avec les "
    "quatre dossiers city= et le marqueur _SUCCESS.")

# =============================================================== 09 — P4 streaming
s = new_slide()
eyebrow(s, "Jalon 2 · Partie 4")
title(s, "De Kafka à la couche Bronze",
      "readStream format=kafka — trigger 5 s, micro-batches en console")
card(s, M, Inches(2.15), Inches(5.5), Inches(2.0), "L'ingestion",
     ["Topic trips (3 partitions) lu en mode append avec schéma explicite",
      "Chaque micro-batch imprimé en console (Batch 1, 2, 3…)",
      "Écriture JSON brute dans s3a://lake/bronze/trips_raw pour traçabilité"],
     accent=CLAY, bullet=True, body_size=11.5)
card(s, M, Inches(4.4), Inches(5.5), Inches(1.7), "Puis…",
     "La partie 5 reprend ce flux pour le dédupliquer, l'enrichir et le "
     "répartir en quatre requêtes de fenêtres concurrentes.", accent=SAGE,
     body_size=11.5)
# bloc console
cx = M + Inches(6.0)
rect(s, cx, Inches(2.15), Inches(5.9), Inches(3.95), CONSOLE, rounded=True,
     radius=0.05)
text(s, cx + Inches(0.3), Inches(2.38), Inches(5.3), Inches(0.3),
     "part4_console.log", size=11, color=SAND, bold=True, font="Consolas")
rect(s, cx + Inches(0.3), Inches(2.75), Inches(5.3), Pt(1), MUTED)
console_lines = [
    "-------------------------------------------",
    "Batch: 3",
    "-------------------------------------------",
    "|event_type|trip_id         |city      |",
    "|STARTED   |T-20261123-08301|Casablanca|",
    "|ENDED     |T-20261123-08317|Rabat     |",
    "|UNLOCKED  |T-20261123-08322|Marrakech |",
    "-------------------------------------------",
    "",
    "bronze/trips_raw : 161 fichiers JSON",
    "(partition city= / event_date=)",
]
paras = [[(l, {"color": MINT if l.startswith(("Batch", "|", "bronze")) else SAND,
               "size": 11})] for l in console_lines]
text(s, cx + Inches(0.3), Inches(2.95), Inches(5.3), Inches(3.0), paras,
     font="Consolas", line_spacing=1.28)
footer(s, 9)
set_notes(s, 9, "Le jalon 2 démarre avec la partie 4 : l'ingestion temps réel. "
    "Nous lisons le topic Kafka avec readStream au format kafka, en mode "
    "append, avec un schéma explicite — value casté en string puis parsé en "
    "JSON. Le trigger est réglé à cinq secondes : toutes les cinq secondes, "
    "Spark consomme ce qui est arrivé et crée un micro-batch, visible en "
    "console comme vous le voyez à droite, avec la structure du Batch 3. Parallèlement, "
    "chaque micro-batch est écrit en JSON brut dans la couche bronze de MinIO, "
    "partitionné par ville et par date. Ce n'est qu'après cette étape de "
    "traçabilité que la partie 5 va consommer ce flux pour l'enrichir. La "
    "capture de droite est tirée du log réel part4_console.log.")

# =============================================================== 10 — P5 pipeline
s = new_slide()
eyebrow(s, "Jalon 2 · Partie 5")
title(s, "Le pipeline à quatre fenêtres",
      "Dédup + enrichissement → Silver, trois fenêtres → Gold Delta")
rows_table(s, M, Inches(2.2), Inches(7.0),
           ["Requête", "Traitement", "Fenêtre", "Sink"],
           [["silver", "dedup + watermark 10 min + enrich.", "—", "Parquet ville/date"],
            ["gold_kpi", "CA, trips, durée moyenne / ville", "tumbling 10 min", "Delta Gold"],
            ["sliding", "trajets, pannes, annulations", "10 min / pas 5 min", "console"],
            ["session", "sessions utilisateur par gap", "session 5 min", "console"]],
           [0.16, 0.38, 0.24, 0.22], row_h=Inches(0.42), size=10.5)
place_img(s, "Spark_UI_Streaming.png", M + Inches(7.5), Inches(2.2),
          Inches(4.4), Inches(2.48), "Spark UI : 4 requêtes actives, batches / 5 s")
card(s, M, Inches(4.65), Inches(7.0), Inches(1.65), "Résultats mesurés",
     "Silver : 255 092 lignes · Gold Delta : 19 lignes (DESCRIBE HISTORY "
     "v0 → v1) · sliding Batch 10 : 4 258 trajets sur Casablanca 19:55→20:05 "
     "· session Batch 8 : gaps de 5 min.", accent=CLAY, body_size=11.5)
rect(s, M + Inches(7.5), Inches(5.15), Inches(4.4), Inches(1.15), BLUSH,
     rounded=True, radius=0.1)
text(s, M + Inches(7.75), Inches(5.33), Inches(3.9), Inches(0.85),
     [[("Watermark 10 min :", {"bold": True, "size": 12, "color": CLAY_DK})],
      [("borne l'état de la dédup et des fenêtres — les événements trop "
        "tardifs sont écartés, pas de croissance infinie.",
        {"size": 10.5, "color": INK})]], font=SANS, line_spacing=1.18)
footer(s, 10)
set_notes(s, 10, "La partie 5 est le pipeline de production. Le flux Kafka est "
    "dédupliqué — dropDuplicates sur trip_id et status — puis joint en "
    "stream-static au référentiel des stations diffusé en broadcast. Ensuite "
    "le flux se sépare en quatre requêtes concurrentes : la première écrit le "
    "Silver enrichi, partitionné par ville et date ; la seconde agrège les "
    "indicateurs par ville en fenêtre tumbling de dix minutes et les écrit au "
    "format Delta dans le Gold ; la troisième calcule des fenêtres glissantes "
    "de dix minutes avec un pas de cinq minutes ; la quatrième regroupe les "
    "sessions utilisateur avec un gap de cinq minutes. La clause watermark à "
    "dix minutes borne l'état : sans elle, la mémoire croîtrait à l'infini. "
    "Résultat : 255 092 lignes en Silver et 19 lignes de KPI en Gold, dont "
    "l'historique Delta est visible à droite dans la Spark UI.")

# =============================================================== 11 — reprise
s = new_slide()
eyebrow(s, "Fiabilité")
title(s, "Reprise après arrêt — exactement-une-fois",
      "Démonstration énoncé 3.5.2 : arrêt, backlog de 2 min, redémarrage")
rows_table(s, M, Inches(2.2), Inches(6.9),
           ["Checkpoint S3", "Avant", "Après", "Lecture"],
           [["silver_trips_clean", "86 844", "93 524", "reprise exacte"],
            ["session_5min", "66 803", "73 482", "reprise exacte"],
            ["gold_kpi_10min", "20 043", "20 043", "pas de saut"],
            ["sliding_10min_5min", "80 167", "80 167", "idem"]],
           [0.32, 0.18, 0.18, 0.32], row_h=Inches(0.38), size=10.5)
rect(s, M, Inches(4.35), Inches(6.9), Inches(0.75), CONSOLE, rounded=True,
     radius=0.1)
text(s, M + Inches(0.25), Inches(4.53), Inches(6.4), Inches(0.4),
     "$ kafka-consumer-groups.sh --list   →   (vide : Spark gère ses "
     "offsets dans son checkpoint)", size=11, color=MINT, font="Consolas")
card(s, M + Inches(7.4), Inches(2.2), CW - Inches(7.4), Inches(2.9),
     "Les trois piliers",
     ["Offsets commités avec le batch : crash avant = rejeu complet, "
      "crash après = aucune relecture",
      "Sinks idempotents : Parquet réécrit les mêmes partitions, Delta "
      "signe chaque batch d'un numéro de version",
      "Dédup bornée : dropDuplicates + watermark écarte les réémissions "
      "même lors d'un rejeu partiel"],
     accent=SAGE, bullet=True, body_size=11)
rect(s, M, Inches(5.4), CW, Inches(1.15), BLUSH, rounded=True, radius=0.1)
text(s, M + Inches(0.35), Inches(5.58), CW - Inches(0.7), Inches(0.85),
     [[("Preuve empirique :", {"bold": True, "size": 13, "color": CLAY_DK})],
      [("6 680 événements consommés après redémarrage, zéro perte — les "
        "compteurs Silver et Session progressent exactement de la taille du "
        "backlog produit pendant l'arrêt.", {"size": 12.5, "color": INK})]],
     font=SANS, line_spacing=1.25)
footer(s, 11)
set_notes(s, 11, "Ce slide est probablement le plus important côté fiabilité. "
    "Nous avons démontré la reprise après arrêt, exigée par l'énoncé en "
    "3.5.2 : nous arrêtions les requêtes, laissons le producteur tourner "
    "deux minutes pendant environ 2 670 événements, puis nous redémarrons le "
    "pipeline. Le tableau montre les offsets lus dans les checkpoints S3 avant "
    "et après : le Silver passe de 86 844 à 93 524, exactement la taille du "
    "backlog, sans perte ni doublon. La particularité de Spark : aucun groupe "
    "consumer n'apparaît dans Kafka, parce que Spark lit en accès direct et "
    "gère lui-même sa position de lecture dans son checkpoint. Pourquoi "
    "exactement-une-fois ? Trois piliers : les offsets sont commités avec le "
    "batch, les sinks sont idempotents grâce à Delta qui numérorote chaque "
    "version, et la déduplication est bornée par le watermark. Le tout a été "
    "vérifié concrètement : 6 680 événements rejoués, zéro perte.")

# =============================================================== 12 — P6 graphes
s = new_slide()
eyebrow(s, "Jalon 2 · Partie 6")
title(s, "Le réseau des stations comme un graphe",
      "400 sommets · 22 656 arêtes — GraphFrames (Python) et GraphX (Scala)")
place_img(s, "graph_casablanca.png", M, Inches(2.2), Inches(5.6),
          Inches(3.4), "Réseau de Casablanca : taille ∝ PageRank, "
          "épaisseur ∝ fréquentation")
stats2 = [("400", "sommets", CLAY), ("22 656", "arêtes", SAGE),
          ("4", "composantes", BLUE), ("2 293", "métriques", CLAY_DK)]
gx, gy = M + Inches(6.1), Inches(2.2)
for i, (big, lab, col) in enumerate(stats2):
    x = gx + (i % 2) * Inches(2.95)
    y = gy + (i // 2) * Inches(1.35)
    stat_pill(s, x, y, Inches(2.7), Inches(1.15), big, lab, accent=col,
              big_size=24)
card(s, gx, Inches(5.0), CW - Inches(6.1), Inches(1.55),
     "Ce que disent les algorithmes",
     ["Motifs find() : 15 588 aller-retours · 449 773 triangles",
      "Drain : S-CAS-074 se vide en premier (−632) — assert OK",
      "Boucle touristique Marrakech retrouvée (631/546/374) — assert OK"],
     accent=CLAY, bullet=True, body_size=11)
footer(s, 12)
set_notes(s, 12, "Dernière partie technique, l'analyse de graphe. Nous "
    "construisons un réseau où chaque station est un sommet et chaque trajet "
    "terminé une arête pondérée par la période de la journée. Résultat : 400 "
    "sommets et 22 656 arêtes, après exclusion de 161 trajets arrivant dans "
    "des stations inconnues. Avec GraphFrames, en Python, nous cherchons des "
    "motifs avec find() : 15 588 paires aller-retour et près de 449 000 "
    "triangles. Deux assertions valides notre analyse : la station S-CAS-074 "
    "est celle qui se vide le plus — c'est un scénario de drain crédible — et "
    "la boucle touristique de Marrakech apparaît avec ses trois arêtes très "
    "fréquentées. La visualisation montre le réseau de Casablanca, la taille "
    "des stations proportionnelle au PageRank. Côté GraphX, en Scala, nous "
    "avons calculé les degrés, le PageRank, les composantes connexes — quatre "
    "au total — et les plus courts chemins, pour 2 293 métriques exportées.")

# =============================================================== 13 — defis
s = new_slide()
eyebrow(s, "Retour d'expérience")
title(s, "Les défis relevés pendant le développement",
      "Cinq incidents racines identifiés et corrigés")
defis = [
    ("Images Docker indisponibles",
     "bitnami/* retiré de Docker Hub → bascule sur l'archive bitnamilegacy"),
    ("Kafka KRaft ne démarrait pas",
     "controller.quorum.voters incohérent avec node.id=0 → correctif 0@kafka:9093"),
    ("Ivy et UGI en échec",
     "l'image Bitnami n'a pas d'entrée passwd pour l'uid 1001 → user: root"),
    ("Mémoire hôte saturée (7,4 Go)",
     "shuffle partitions 200 → 8, un seul exécutant 768 Mo, Jupyter à la demande"),
    ("GraphX silencieusement faux",
     "encodage UTF-8 du REPL, Map mutable vs immutable, colonne city ambiguë"),
]
for i, (h, b) in enumerate(defis):
    col, row = i % 2, i // 2
    if i == 4:
        x, y, w = M, Inches(2.2) + 2 * Inches(1.32), CW
    else:
        w = (CW - Inches(0.5)) / 2
        x = M + col * (w + Inches(0.5))
        y = Inches(2.2) + row * Inches(1.32)
    rect(s, x, y, w, Inches(1.14), WHITE, rounded=True, radius=0.1)
    d = Inches(0.46)
    oval(s, x + Inches(0.25), y + Inches(0.34), d, d, CLAY)
    text(s, x + Inches(0.25), y + Inches(0.41), d, d, str(i + 1), size=14,
         color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    text(s, x + Inches(0.9), y + Inches(0.2), w - Inches(1.15), Inches(0.35),
         h, size=13.5, color=INK, bold=True, font=SERIF)
    text(s, x + Inches(0.9), y + Inches(0.56), w - Inches(1.15), Inches(0.5),
         b, size=11, color=MUTED, font=SANS, line_spacing=1.12)
rect(s, M, Inches(6.25), CW, Inches(0.6), BLUSH, rounded=True, radius=0.16)
text(s, M, Inches(6.38), CW, Inches(0.35),
     "Aucun bug n'a été masqué : chaque incident a une cause racine documentée "
     "dans le journal du projet.", size=12, color=CLAY_DK, italic=True,
     align=PP_ALIGN.CENTER, font=SANS)
footer(s, 13)
set_notes(s, 13, "Avant les résultats, un retour d'expérience honnête sur les "
    "difficultés rencontrées. Cinq incidents, tous avec une cause racine "
    "identifiée. Un : les images Docker officielles Bitnami ont été retirées "
    "de Docker Hub, nous sommes passés à l'archive bitnamilegacy. Deux : "
    "Kafka refusait de démarrer à cause d'un quorum de contrôleur incohérent "
    "avec l'identifiant de nœud. Trois : Spark et MinIO cassaient car l'image "
    "Bitnami n'a pas d'entrée passwd pour l'identifiant utilisateur 1001 — "
    "solution : tourner en root dans les conteneurs. Quatre : sur une machine "
    "à 7,4 Go, le streaming tombait en mémoire — nous avons divisé les "
    "partitions de shuffle par 25 et réduit à un seul exécutant. Cinq : "
    "GraphX échouait silencieusement sur l'encodage UTF-8 et des bugs de "
    "typage Scala. Tout est documenté dans le journal du projet.")

# =============================================================== 14 — resultats
s = new_slide()
eyebrow(s, "Bilan")
title(s, "Résultats consolidés des six parties",
      "Toutes les assertions passent — ASSERT OK sur l'ensemble de la chaîne")
rows_table(s, M, Inches(2.2), CW,
           ["Partie", "Résultat mesuré", "Temps"],
           [["1 · Cluster", "Spark 3.5.6, master spark://spark-master:7077, 2 workers ALIVE, 4 cœurs", "—"],
            ["2 · RDD", "15 918 ENDED · CA total 276 653,94 MAD · top 5 dominé par la boucle de Marrakech", "13,2 s"],
            ["3 · Spark SQL", "DataFrame = SQL · BroadcastHashJoin · Parquet 4 partitions city= dans MinIO", "59,3 s"],
            ["4 · Streaming", "Micro-batches console + Bronze JSON dans lake/bronze/trips_raw", "~90 s"],
            ["5 · Pipeline", "Silver 255 092 lignes · Gold Delta 19 lignes · 3 fenêtres · reprise sans perte", "~150 s"],
            ["6 · Graphes", "400 sommets / 22 656 arêtes · 2 asserts · 4 composantes · 2 293 métriques", "~10 min"]],
           [0.14, 0.72, 0.14], row_h=Inches(0.5), size=11)
rect(s, M, Inches(5.85), CW, Inches(0.85), BLUSH, rounded=True, radius=0.12)
text(s, M + Inches(0.35), Inches(6.04), CW - Inches(0.7), Inches(0.5),
     "De l'analyse batch au graphe : une chaîne complète, du fichier JSON "
     "brut jusqu'aux KPI Delta et aux métriques de réseau, sans rupture de "
     "modèle de données.", size=12.5, color=INK, italic=True, font=SANS)
footer(s, 14)
set_notes(s, 14, "Voici le bilan chiffré des six parties. Le cluster tourne "
    "avec Spark 3.5.6 et deux workers ALIVE. La partie 2 calcule le chiffre "
    "d'affaires en 13,2 secondes. La partie 3 valide l'égalité DataFrame et "
    "SQL avec un BroadcastHashJoin et écrit le Parquet partitionné. La "
    "partie 4 ingère le flux Kafka en bronze. La partie 5 produit 255 092 "
    "lignes en Silver et 19 lignes de KPI en Gold avec une reprise sans "
    "perte. La partie 6 analyse le graphe : 400 sommets, 22 656 arêtes, "
    "quatre composantes et 2 293 métriques. Toutes les assertions des six "
    "parties passent : c'est ce qui nous a permis de conclure chaque étape "
    "sans la valider à la main. Vous remarquez que les temps du jalon 2 "
    "incluent les pauses laissées ouvertes pour inspecter l'interface Spark.")

# =============================================================== 15 — conclusion
s = new_slide()
eyebrow(s, "Conclusion")
title(s, "Une chaîne maîtrisée de bout en bout",
      "Du batch distribué au temps réel, puis à l'analyse de graphe")
card(s, M, Inches(2.15), (CW - Inches(0.5)) / 2, Inches(3.0), "Ce qui est validé",
     ["Cluster Spark opérationnel et documenté (Docker Compose)",
      "Traitement RDD de contrôle et analyse SQL optimisée par Catalyst",
      "Stockage objet en trois couches : bronze, silver, gold",
      "Streaming Kafka : fenêtres, watermark, Delta versionné",
      "Reprise exactement-une-fois prouvée par les offsets",
      "Graphe analysé sous deux API : GraphFrames et GraphX"],
     accent=SAGE, bullet=True, body_size=11.5)
card(s, M + (CW - Inches(0.5)) / 2 + Inches(0.5), Inches(2.15),
     (CW - Inches(0.5)) / 2, Inches(3.0), "Perspectives",
     ["Déploiement sur un vrai cloud (Databricks) — compte à créer",
      "Dashboard temps réel des KPI (streaming → BI)",
      "Compaction et OPTIMIZE des tables Delta en production",
      "Modèles de prédiction de demande par station et par créneau"],
     accent=CLAY, bullet=True, body_size=11.5)
rect(s, M, Inches(5.5), CW, Inches(1.15), CLAY, rounded=True, radius=0.1)
text(s, M + Inches(0.45), Inches(5.72), CW - Inches(0.9), Inches(0.75),
     "Les limites rencontrées sont matérielles — une machine à 7,4 Go — "
     "plutôt que fonctionnelles : tous les objectifs de l'énoncé sont atteints.",
     size=13.5, color=WHITE, bold=True, font=SANS, line_spacing=1.2)
footer(s, 15)
set_notes(s, 15, "En conclusion, notre projet a validé une chaîne complète. "
    "Côté jalon 1, nous maîtrisons un cluster Spark réparti, un traitement "
    "RDD de contrôle, une analyse SQL optimisée par le moteur Catalyst et un "
    "stockage objet en trois couches. Côté jalon 2, nous avons ajouté "
    "l'ingestion Kafka, trois modèles de fenêtres temporelles, un Delta Lake "
    "versionné, une reprise prouvée exactement-une-fois, et une analyse de "
    "graphe sous deux API complémentaires. Les limites que nous avons "
    "rencontrées sont avant tout matérielles : une machine de 7,4 Go impose "
    "des réglages serrés, mais aucun objectif fonctionnel n'a été sacrifié. "
    "Les perspectives : un déploiement cloud sur Databricks — pour lequel il "
    "nous reste à créer un compte —, un dashboard temps réel, et l'optimisation "
    "des tables Delta en production.")

# =============================================================== 16 — merci
s = new_slide(CLAY)
rect(s, 0, 0, SW, Inches(0.14), CLAY_DK)
rect(s, SW - Inches(3.6), SH - Inches(0.14), Inches(3.6), Inches(0.14), CLAY_DK)
text(s, M, Inches(2.0), CW, Inches(0.4), "MERCI DE VOTRE ATTENTION",
     size=13, color=BLUSH, bold=True, align=PP_ALIGN.CENTER)
text(s, M, Inches(2.5), CW, Inches(1.2), "Des questions ?",
     size=46, color=WHITE, bold=True, font=SERIF, align=PP_ALIGN.CENTER)
rect(s, SW / 2 - Inches(0.8), Inches(3.9), Inches(1.6), Pt(3), WHITE)
text(s, M, Inches(4.35), CW, Inches(0.5),
     [("Hajar Benlemlih", {"bold": True, "size": 17}),
      ("      ·      ", {"color": BLUSH, "size": 17}),
      ("Ferdaous Elmousati", {"bold": True, "size": 17})],
     color=WHITE, align=PP_ALIGN.CENTER, font=SANS)
text(s, M, Inches(4.95), CW, Inches(0.4),
     "EMSI  ·  Écosystème Big Data 2  ·  Rapport final Jalons 1 & 2",
     size=13, color=BLUSH, align=PP_ALIGN.CENTER, font=SANS)
rect(s, SW / 2 - Inches(2.6), Inches(5.7), Inches(5.2), Inches(0.62),
     CLAY_DK, rounded=True, radius=0.5)
text(s, SW / 2 - Inches(2.6), Inches(5.83), Inches(5.2), Inches(0.35),
     "Projet Pedali.ma  ·  Novembre – Décembre 2026", size=12.5, color=WHITE,
     align=PP_ALIGN.CENTER, bold=True, font=SANS)
set_notes(s, 16, "Nous avons terminé. Pour résumer en une phrase : nous avons "
    "construit et documenté, de bout en bout, une plateforme Big Data capable "
    "de traiter les trajets Pedali.ma aussi bien en batch historique qu'en "
    "temps réel, jusqu'à l'analyse du réseau de stations. Le rapport final de "
    "quinze pages reprend l'ensemble des deux jalons avec les commandes de "
    "reproduction, et tout le code est versionné. Nous vous remercions de "
    "votre attention et restons à votre disposition pour vos questions.")


# ------------------------------------------------------- transitions avancees
ADV = [
    ("fade", {}, 700), ("push", {"dir": "d"}, 800), ("wipe", {"dir": "d"}, 750),
    ("cover", {"dir": "l"}, 800), ("split", {"orient": "horz", "dir": "out"}, 850),
    ("dissolve", {}, 900), ("wheel", {"spokes": "4"}, 800), ("circle", {}, 850),
    ("blinds", {"dir": "horz"}, 750), ("push", {"dir": "l"}, 800),
    ("zoom", {"dir": "in"}, 850), ("pull", {"dir": "u"}, 800),
    ("checker", {"dir": "horz"}, 800), ("cover", {"dir": "u"}, 750),
    ("fade", {}, 700), ("newsflash", {}, 650),
]


def transition_xml(kind, attrs, dur):
    inner = "".join(f' {k}="{v}"' for k, v in attrs.items())
    choice = (f'<p:transition spd="med" p14:dur="{dur}">'
              f'<p:{kind}{inner}/></p:transition>')
    fallback = (f'<p:transition spd="med"><p:{kind}{inner}/></p:transition>')
    return parse_xml(
        '<mc:AlternateContent %s '
        'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
        '<mc:Choice xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main"'
        ' Requires="p14">%s</mc:Choice>'
        '<mc:Fallback>%s</mc:Fallback></mc:AlternateContent>'
        % (nsdecls("p"), choice, fallback))


def inject_transitions(path, specs):
    p2 = Presentation(path)
    for slide, (kind, attrs, dur) in zip(p2.slides, specs):
        sld = slide._element
        anchor = sld.find(qn("p:clrMapOvr"))
        if anchor is None:
            anchor = sld.find(qn("p:cSld"))
        sld.insert(list(sld).index(anchor) + 1, transition_xml(kind, attrs, dur))
    p2.save(path)


def check_bounds(path):
    p2 = Presentation(path)
    sw, sh = p2.slide_width, p2.slide_height
    bad = []
    for i, slide in enumerate(p2.slides, 1):
        for shp in slide.shapes:
            if shp.left is None:
                continue
            if (shp.left < -1000 or shp.top < -1000
                    or shp.left + (shp.width or 0) > sw + 1000
                    or shp.top + (shp.height or 0) > sh > 0 and shp.top + (shp.height or 0) > sh + 1000):
                bad.append((i, shp.shape_type, shp.left, shp.top))
    return bad


OUT = os.path.join(BASE, "Presentation_Pedali.pptx")
prs.save(OUT)
inject_transitions(OUT, ADV)

p2 = Presentation(OUT)
n_sl = len(p2.slides._sldIdLst)
n_notes = sum(1 for sl in p2.slides if sl.has_notes_slide
              and sl.notes_slide.notes_text_frame.text.strip())
n_pic = sum(1 for sl in p2.slides for sh in sl.shapes if sh.shape_type == 13)
import zipfile, re
z = zipfile.ZipFile(OUT)
n_tr = sum(len(re.findall(r"<p:transition", z.read(f).decode("utf8", "ignore")))
           for f in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", f))
print(f"[ok] {OUT}")
print(f"  diapos={n_sl}  transitions(presence)={n_tr}  notes={n_notes}  images={n_pic}")
print(f"  taille={os.path.getsize(OUT)} o")
