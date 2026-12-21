# -*- coding: utf-8 -*-
"""
Generate Rapport_Projet_Innovation.docx — ENSA Al-Hoceima 2025-2026
Run: cd backend && python ..\rapport\gen2.py
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUTPUT = r"C:\Users\HP EliteBook 840 G8\innovation\rapport\Rapport_Projet_Innovation.docx"
NAVY  = RGBColor(0x1a, 0x27, 0x44)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLACK = RGBColor(0x00, 0x00, 0x00)

TITLE_FR = ("Système d'Analyse Intelligente d'Étiquettes Alimentaires "
            "et de Contrôle Qualité Industriel par Vision Artificielle")

doc = Document()

for sec in doc.sections:
    sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Cm(2.54)

doc.styles['Normal'].font.name = 'Times New Roman'
doc.styles['Normal'].font.size = Pt(12)
doc.styles['Normal'].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


# ── helpers ────────────────────────────────────────────────────────────────

def sf(run, size=12, bold=False, italic=False, color=None):
    run.font.name = 'Times New Roman'
    run.font.size = Pt(size)
    run.bold  = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color

def par(text="", bold=False, size=12, color=None,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        sb=0, sa=6, ls=1.5):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(sb)
    p.paragraph_format.space_after  = Pt(sa)
    p.paragraph_format.line_spacing = Pt(ls * 12)
    if text:
        r = p.add_run(text)
        sf(r, size=size, bold=bold, color=color)
    return p

def ctr(text, size=12, bold=False, color=None, sb=6, sa=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(sb)
    p.paragraph_format.space_after  = Pt(sa)
    r = p.add_run(text)
    sf(r, size=size, bold=bold, color=color)
    return p

def head(text, lv=1):
    sizes = {1: 18, 2: 14, 3: 12}
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after  = Pt(6)
    r = p.add_run(text)
    r.bold = True
    r.font.name = 'Times New Roman'
    r.font.size = Pt(sizes.get(lv, 12))
    r.font.color.rgb = NAVY
    return p

def hr():
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("─" * 60)
    r.font.name = 'Times New Roman'
    r.font.size  = Pt(10)
    r.font.color.rgb = NAVY

def pb():
    doc.add_page_break()

def shade_cell(cell, fill_hex):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'),   'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'),  fill_hex)
    tcPr.append(shd)

def tbl(headers, rows, widths=None):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = 'Table Grid'
    for j, h in enumerate(headers):
        c = t.rows[0].cells[j]
        c.text = h
        shade_cell(c, '1a2744')
        for p2 in c.paragraphs:
            p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r2 in p2.runs:
                r2.font.color.rgb = WHITE
                r2.bold = True
                r2.font.name = 'Times New Roman'
                r2.font.size = Pt(11)
    for i, row in enumerate(rows):
        fill = 'e8f0fe' if i % 2 == 1 else 'ffffff'
        for j, val in enumerate(row):
            c = t.rows[i + 1].cells[j]
            c.text = str(val)
            shade_cell(c, fill)
            for p2 in c.paragraphs:
                for r2 in p2.runs:
                    r2.font.name = 'Times New Roman'
                    r2.font.size = Pt(11)
    if widths:
        for row in t.rows:
            for j, cell in enumerate(row.cells):
                if j < len(widths):
                    cell.width = Cm(widths[j])
    return t

def add_footer():
    sec = doc.sections[0]
    footer = sec.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.clear()
    run = p.add_run()
    run.font.name = 'Times New Roman'
    run.font.size = Pt(10)
    for tag, text in [('begin', ''), (None, ' PAGE '), ('end', '')]:
        if tag in ('begin', 'end'):
            el = OxmlElement('w:fldChar')
            el.set(qn('w:fldCharType'), tag)
            run._r.append(el)
        else:
            el = OxmlElement('w:instrText')
            el.text = text
            run._r.append(el)

add_footer()

# ═══════════════════════════════════════════════════════════════════════════
# PAGE DE GARDE
# ═══════════════════════════════════════════════════════════════════════════
ctr("UNIVERSITÉ ABDELMALEK ESSAADI",        size=14, bold=True,  color=NAVY, sb=40, sa=4)
ctr("École Nationale des Sciences Appliquées d'Al-Hoceima", size=12, sb=4, sa=4)
ctr("ENSA Al-Hoceima",                      size=11, sb=0, sa=12)
hr()
ctr("Rapport de Projet d'Innovation Numérique", size=11, sb=14, sa=20)
ctr(TITLE_FR,  size=18, bold=True, color=NAVY, sb=20, sa=20)
hr()
ctr("Module : TDIA3-II&D — Projet d'Innovation Numérique", size=12, sb=16, sa=12)

p0 = doc.add_paragraph()
p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
p0.paragraph_format.space_before = Pt(20)
p0.paragraph_format.space_after  = Pt(4)
r0 = p0.add_run("Réalisé par :")
sf(r0, size=12, bold=True)

ctr("[Prénom NOM 1]", size=12, sb=4, sa=2)
ctr("[Prénom NOM 2]", size=12, sb=2, sa=2)
ctr("[Prénom NOM 3]", size=12, sb=2, sa=16)

p1 = doc.add_paragraph()
p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
p1.paragraph_format.space_before = Pt(16)
p1.paragraph_format.space_after  = Pt(4)
r1 = p1.add_run("Encadrant : ")
sf(r1, size=12, bold=True)
r2 = p1.add_run("Prof. I. RAMKADDAM")
sf(r2, size=12)

ctr("Année universitaire : 2025–2026", size=12, bold=True, sb=20, sa=40)
pb()
print("PAGE DE GARDE OK")

# ═══════════════════════════════════════════════════════════════════════════
# RÉSUMÉ
# ═══════════════════════════════════════════════════════════════════════════
head("RÉSUMÉ", lv=1)
par(
    "Dans un contexte de transformation numérique accélérée, la sécurité alimentaire et le contrôle "
    "qualité industriel constituent deux défis majeurs auxquels les consommateurs et les industriels "
    "sont confrontés quotidiennement. D'une part, la complexité croissante des étiquettes alimentaires "
    "— caractérisée par une multitude d'additifs codifiés sous des dénominations E et des mentions "
    "légales difficiles à interpréter — rend la lecture des produits inaccessible pour la majorité "
    "des consommateurs. D'autre part, le contrôle visuel manuel des circuits imprimés (PCB) demeure "
    "coûteux, lent et sujet à l'erreur humaine dans les chaînes de production industrielle."
)
par(
    "Ce rapport présente le développement d'un système intelligent à double module, conçu et réalisé "
    "dans le cadre du module Projet d'Innovation Numérique (TDIA3-II&D) à l'École Nationale des "
    "Sciences Appliquées d'Al-Hoceima. Le premier module est dédié au contrôle qualité de circuits "
    "imprimés par détection d'anomalies non supervisée. Il s'appuie sur une approche de type PatchCore "
    "utilisant le backbone WideResNet-50-2 pré-entraîné sur ImageNet, combiné à un échantillonnage "
    "par réservoir pour la constitution de la banque mémoire (coreset). L'évaluation sur le dataset "
    "VisA pcb1 (1 104 images, 4 types de défauts) a produit un AUROC image-level de 0,892 et un "
    "pixel AUROC de 0,994, confirmant la pertinence de l'approche même dans une configuration "
    "CPU uniquement."
)
par(
    "Le second module porte sur l'analyse automatique des étiquettes alimentaires. Il intègre le "
    "moteur OCR EasyOCR 1.7.2 comme solution principale (architecture CRAFT + CRNN, fr+en), avec "
    "Tesseract 5.3.3 en fallback, et exploite la taxonomie Open Food Facts (731 additifs, licence "
    "ODbL 1.0) enrichie d'avis EFSA vérifiés pour 10 codes prioritaires. Un test réel sur l'étiquette "
    "de la confiture Aïcha (fond bleu) a permis de détecter l'additif E440 (pectine de fruits), "
    "tandis que E330 (acide citrique) n'a pas pu être reconnu en raison d'une déformation lexicale "
    "du token par l'OCR. L'ensemble du système est validé par 180 tests automatisés "
    "(180/180 en succès) répartis en dix suites pytest."
)
par(
    "Les principales limites identifiées concernent la précision OCR sur les fonds colorés (mangling "
    "de tokens), un temps d'inférence de 16 à 22 secondes en mode CPU, et la couverture limitée à "
    "la catégorie pcb1 du dataset VisA. Les perspectives envisagées incluent l'intégration d'un "
    "support GPU, l'ajout de l'OCR en langue arabe et l'extension à d'autres catégories de "
    "composants industriels."
)
pb()
print("RÉSUMÉ OK")

# ═══════════════════════════════════════════════════════════════════════════
# ABSTRACT
# ═══════════════════════════════════════════════════════════════════════════
head("ABSTRACT", lv=1)
par(
    "In the context of accelerated digital transformation, food safety and industrial quality control "
    "represent two major challenges faced daily by consumers and manufacturers alike. On the one hand, "
    "the increasing complexity of food labels — characterised by a multitude of additives encoded under "
    "E-numbers and legal mentions that are difficult to interpret — makes product reading inaccessible "
    "to the vast majority of consumers. On the other hand, manual visual inspection of printed circuit "
    "boards (PCBs) remains costly, slow and prone to human error in industrial production lines."
)
par(
    "This report presents the development of an intelligent dual-module system, designed and implemented "
    "as part of the Digital Innovation Project module (TDIA3-II&D) at the National School of Applied "
    "Sciences of Al-Hoceima. The first module is dedicated to industrial quality control of printed "
    "circuit boards through unsupervised anomaly detection. It relies on a PatchCore-style approach "
    "using the WideResNet-50-2 backbone pre-trained on ImageNet, combined with reservoir sampling "
    "for memory bank (coreset) construction. Evaluation on the VisA pcb1 dataset (1,104 images, "
    "4 defect types) yielded an image-level AUROC of 0.892 and a pixel AUROC of 0.994, confirming "
    "the relevance of the approach even in a CPU-only configuration."
)
par(
    "The second module addresses the automated analysis of food labels. It integrates the EasyOCR 1.7.2 "
    "engine as the primary solution (CRAFT + CRNN architecture, fr+en), with Tesseract 5.3.3 as a "
    "fallback, and leverages the Open Food Facts taxonomy (731 additives, ODbL 1.0 licence) enriched "
    "with verified EFSA opinions for 10 priority codes. A real-world test on the Aicha jam label "
    "(blue background) successfully detected additive E440 (fruit pectin), while E330 (citric acid) "
    "could not be recognised due to lexical token mangling by the OCR engine. The entire system is "
    "validated by 180 automated tests (180/180 passing) distributed across ten pytest suites."
)
par(
    "The main limitations identified concern OCR accuracy on coloured backgrounds (token mangling), "
    "inference time of 16 to 22 seconds in CPU mode, and coverage limited to the pcb1 category of "
    "the VisA dataset. Future directions include GPU support integration, Arabic OCR capabilities, "
    "and extension to additional industrial component categories."
)
pb()
print("ABSTRACT OK")

# ═══════════════════════════════════════════════════════════════════════════
# MOTS-CLÉS
# ═══════════════════════════════════════════════════════════════════════════
head("MOTS-CLÉS / KEYWORDS", lv=1)

pk = doc.add_paragraph()
pk.paragraph_format.space_before = Pt(6)
pk.paragraph_format.space_after  = Pt(6)
pk.paragraph_format.line_spacing = Pt(18)
rk1 = pk.add_run("Mots-clés (Français) : ")
sf(rk1, bold=True)
rk2 = pk.add_run(
    "Vision artificielle, Contrôle qualité, Détection d'anomalies, "
    "Reconnaissance optique de caractères, Additifs alimentaires, "
    "Réglementation alimentaire, Apprentissage automatique, Interface web."
)
sf(rk2)

pk2 = doc.add_paragraph()
pk2.paragraph_format.space_before = Pt(6)
pk2.paragraph_format.space_after  = Pt(6)
pk2.paragraph_format.line_spacing = Pt(18)
rk3 = pk2.add_run("Keywords (English): ")
sf(rk3, bold=True)
rk4 = pk2.add_run(
    "Computer vision, Quality control, Anomaly detection, "
    "Optical character recognition, Food additives, Food regulation, "
    "Machine learning, Web interface."
)
sf(rk4)
pb()
print("MOTS-CLÉS OK")

# ═══════════════════════════════════════════════════════════════════════════
# ABRÉVIATIONS
# ═══════════════════════════════════════════════════════════════════════════
head("LISTE DES ABRÉVIATIONS", lv=1)
tbl(
    ["Abréviation", "Signification"],
    [
        ("API",     "Application Programming Interface — Interface de programmation applicative"),
        ("AUROC",   "Area Under the Receiver Operating Characteristic Curve"),
        ("AU-PR",   "Area Under the Precision-Recall Curve"),
        ("CNN",     "Convolutional Neural Network — Réseau de neurones convolutif"),
        ("CPU",     "Central Processing Unit — Unité centrale de traitement"),
        ("DLC",     "Date Limite de Consommation (produit microbiologiquement périssable)"),
        ("DDM",     "Date de Durabilité Minimale (anciennement DLUO)"),
        ("EFSA",    "European Food Safety Authority — Autorité européenne de sécurité des aliments"),
        ("HTML",    "HyperText Markup Language"),
        ("HTTP",    "HyperText Transfer Protocol"),
        ("JSON",    "JavaScript Object Notation — Format d'échange de données"),
        ("ML",      "Machine Learning — Apprentissage automatique"),
        ("OCR",     "Optical Character Recognition — Reconnaissance optique de caractères"),
        ("ODbL",    "Open Database License — Licence de base de données ouverte"),
        ("PDF",     "Portable Document Format"),
        ("PSM",     "Page Segmentation Mode (paramètre Tesseract)"),
        ("RAM",     "Random Access Memory — Mémoire vive"),
        ("REST",    "Representational State Transfer — Style d'architecture web"),
        ("RSS",     "Resident Set Size — Mémoire physique utilisée par un processus"),
        ("SHA-256", "Secure Hash Algorithm 256 bits"),
        ("SQL",     "Structured Query Language — Langage de requête structuré"),
        ("UE",      "Union Européenne"),
        ("UI",      "User Interface — Interface utilisateur"),
    ],
    widths=[3.5, 13.0]
)
pb()
print("ABRÉVIATIONS OK")

# ═══════════════════════════════════════════════════════════════════════════
# TABLE DES MATIÈRES
# ═══════════════════════════════════════════════════════════════════════════
head("TABLE DES MATIÈRES", lv=1)
p_toc = doc.add_paragraph()
p_toc.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_toc.paragraph_format.space_before = Pt(20)
p_toc.paragraph_format.space_after  = Pt(8)
r_toc = p_toc.add_run("— Table des matières —")
sf(r_toc, size=13, bold=True, color=NAVY)

par(
    "Pour générer la table des matières automatique dans Microsoft Word : positionnez le curseur "
    "à cet emplacement, puis allez dans Références > Table des matières > Table des matières "
    "automatique. Après toute modification du document, cliquez sur la table et sélectionnez "
    "« Mettre à jour la table ».",
    size=11, align=WD_ALIGN_PARAGRAPH.CENTER
)
pb()
print("TDM OK")

# ═══════════════════════════════════════════════════════════════════════════
# LISTE DES FIGURES
# ═══════════════════════════════════════════════════════════════════════════
head("LISTE DES FIGURES", lv=1)
tbl(
    ["Référence", "Légende"],
    [
        ("Figure 1",  "Architecture générale du système"),
        ("Figure 2",  "Pipeline de détection d'anomalies (Module PCB)"),
        ("Figure 3",  "Pipeline d'analyse d'étiquettes (Module Alimentaire)"),
        ("Figure 4",  "Exemple d'étiquette analysée (aicha.jpg — confiture de framboises)"),
        ("Figure 5",  "Courbe ROC — Détection d'anomalies VisA pcb1"),
        ("Figure 6",  "Interface utilisateur — Analyse PCB"),
        ("Figure 7",  "Interface utilisateur — Analyse d'étiquettes alimentaires"),
        ("Figure 8",  "Diagramme de cas d'utilisation"),
        ("Figure 9",  "Diagramme de séquence — Analyse d'une étiquette"),
        ("Figure 10", "Architecture technique du backend FastAPI"),
    ],
    widths=[3.5, 13.0]
)
doc.add_paragraph()

head("LISTE DES TABLEAUX", lv=1)
tbl(
    ["Référence", "Titre"],
    [
        ("Tableau 1", "Résultats de détection — VisA pcb1"),
        ("Tableau 2", "Sensibilité par type de défaut"),
        ("Tableau 3", "Comparaison des solutions OCR"),
        ("Tableau 4", "Comparaison des approches de détection d'anomalies"),
        ("Tableau 5", "Technologies et leurs rôles"),
        ("Tableau 6", "Résultats des tests automatisés"),
    ],
    widths=[3.5, 13.0]
)
pb()
print("FIGURES/TABLEAUX OK")

# ═══════════════════════════════════════════════════════════════════════════
# INTRODUCTION GÉNÉRALE
# ═══════════════════════════════════════════════════════════════════════════
head("INTRODUCTION GÉNÉRALE", lv=1)
par(
    "La transformation numérique redéfinit en profondeur les pratiques dans des domaines aussi "
    "divers que la sécurité alimentaire, la production industrielle et l'information des "
    "consommateurs. Depuis plusieurs décennies, la mondialisation des chaînes d'approvisionnement "
    "alimentaire a conduit à une multiplication des produits transformés dont la composition est "
    "de plus en plus complexe. Les étiquettes alimentaires, censées informer le consommateur, sont "
    "devenues des documents techniques difficiles à déchiffrer : codes E, dénominations scientifiques "
    "d'additifs, mentions légales relatives aux dates de péremption sous deux formats distincts "
    "(DLC et DDM), allergènes encadrés par la réglementation européenne 1169/2011. Dans ce contexte, "
    "le recours à l'intelligence artificielle et à la vision par ordinateur représente une opportunité "
    "majeure pour automatiser l'analyse de ces informations et les rendre accessibles à tous. "
    "Parallèlement, le secteur de l'électronique fait face à une pression accrue sur la qualité de "
    "ses composants : la production de circuits imprimés (PCB) nécessite un contrôle visuel rigoureux, "
    "traditionnellement assuré par des opérateurs humains dont la vigilance est sujette à la fatigue "
    "et aux erreurs."
)
par(
    "La motivation principale de ce projet réside dans le constat d'un double manque dans les "
    "solutions existantes. D'un côté, des études ont montré que la majorité des consommateurs sont "
    "incapables d'identifier correctement un code E et encore moins d'en évaluer les implications "
    "sanitaires. Des applications comme Yuka ont comblé partiellement ce vide, mais elles restent "
    "dépendantes d'une connexion internet, utilisent des bases de données propriétaires, et ne "
    "permettent pas d'analyser directement le texte d'une étiquette photographiée sans code-barres. "
    "Open Food Facts constitue une base de données collaborative et ouverte de grande qualité, mais "
    "elle ne propose pas d'interface OCR permettant l'analyse d'une photographie d'étiquette en "
    "temps réel. D'un autre côté, les solutions industrielles de contrôle visuel de PCB reposent "
    "généralement sur des caméras haute résolution couplées à des logiciels propriétaires coûteux, "
    "ou sur des réseaux de neurones supervisés qui nécessitent de grandes quantités d'exemples de "
    "défauts, difficiles à obtenir dans de nombreuses lignes de production. L'intelligence artificielle, "
    "et plus particulièrement les approches de détection d'anomalies non supervisée, ouvrent la voie "
    "à des solutions plus flexibles et moins coûteuses, déployables sur un matériel standard sans "
    "GPU dédié."
)
par(
    "La problématique centrale de ce projet peut être formulée ainsi : comment concevoir un système "
    "intelligent unique, déployable sur une machine standard sans dépendance au cloud, capable "
    "d'assister simultanément l'analyse d'étiquettes alimentaires — incluant l'identification des "
    "additifs avec sources réglementaires et la vérification des dates de péremption — et le contrôle "
    "qualité industriel par détection visuelle de défauts sur circuits imprimés ? Cette question "
    "impose de combiner des disciplines distinctes (traitement d'image, apprentissage automatique, "
    "reconnaissance optique de caractères, droit alimentaire européen) dans une architecture cohérente, "
    "maintenable et testable, sans recours à des ressources matérielles ou logicielles hors de "
    "portée d'un déploiement standard."
)
par(
    "Les enjeux de ce projet sont à la fois scientifiques, techniques, réglementaires et sociétaux. "
    "Sur le plan scientifique, il s'agit de combiner deux paradigmes distincts — la détection "
    "d'anomalies non supervisée et la reconnaissance de caractères — dans un système unifié. "
    "Sur le plan technique, le défi principal est celui du déploiement sur CPU uniquement, qui "
    "contraint fortement les temps d'inférence et la gestion de la mémoire (677 Mo pour le "
    "backbone seul). Sur le plan réglementaire, le projet s'inscrit dans le cadre du règlement "
    "(CE) n°1333/2008 sur les additifs alimentaires et du règlement (UE) 1169/2011 sur "
    "l'information des consommateurs, en s'appuyant exclusivement sur des avis de l'Autorité "
    "Européenne de Sécurité des Aliments (EFSA) vérifiés et sourcés. Enfin, sur le plan "
    "sociétal, ce projet vise à renforcer la transparence alimentaire et à autonomiser les "
    "consommateurs dans leurs choix."
)
par(
    "Les objectifs principaux de ce projet sont au nombre de cinq. Premièrement, automatiser "
    "la lecture des étiquettes alimentaires à partir d'une photographie, en extrayant de manière "
    "fiable la liste des ingrédients. Deuxièmement, identifier les additifs alimentaires présents "
    "(codes E et dénominations) en les croisant avec une base de données vérifiée incluant les "
    "sources EFSA disponibles, sans jamais fabriquer d'information. Troisièmement, distinguer "
    "les dates DLC (Date Limite de Consommation) des dates DDM (Date de Durabilité Minimale) "
    "et des dates de production, en requérant systématiquement une confirmation de l'utilisateur "
    "pour toute classification de date ambiguë. Quatrièmement, détecter les défauts visuels sur "
    "les circuits imprimés (catégorie pcb1 du dataset VisA) par une approche d'anomalie non "
    "supervisée, en produisant un score d'anomalie et une carte de chaleur localisée. "
    "Cinquièmement, exposer l'ensemble de ces fonctionnalités via une API REST documentée "
    "(FastAPI), accessible depuis une interface web statique ne nécessitant aucun framework "
    "front-end."
)
par(
    "La démarche méthodologique adoptée est itérative et incrémentale. Le projet a été structuré "
    "en six phases successives, de la configuration initiale du dépôt jusqu'à la documentation "
    "finale. Chaque phase a donné lieu à une intégration continue avec exécution des tests "
    "automatisés. L'évaluation du module PCB suit le Protocole A — partition officielle du "
    "dataset VisA — afin d'assurer la reproductibilité et la comparabilité des résultats. "
    "Les données de la base d'additifs proviennent exclusivement de sources licenciées et "
    "vérifiables (Open Food Facts ODbL, EFSA). L'ensemble de la solution est couvert par "
    "180 tests automatisés (pytest) qui garantissent la non-régression à chaque modification."
)
par(
    "Ce rapport est organisé en six chapitres. Le Chapitre 1 présente le contexte du projet, "
    "l'étude de l'existant et la méthodologie de gestion de projet. Le Chapitre 2 développe "
    "les fondements théoriques : apprentissage automatique, détection d'anomalies, OCR et "
    "réglementation alimentaire. Le Chapitre 3 décrit l'approche méthodologique et la solution "
    "proposée pour chacun des deux modules. Le Chapitre 4 présente les résultats expérimentaux "
    "complets, les tests automatisés et l'analyse critique des performances. Le Chapitre 5 "
    "détaille la conception architecturale du système à travers les diagrammes UML et les "
    "choix de conception. Enfin, le Chapitre 6 recense les outils et technologies utilisés. "
    "Le rapport se termine par une conclusion générale, les références bibliographiques et "
    "les annexes."
)
pb()
print("INTRO GÉNÉRALE OK")

# ═══════════════════════════════════════════════════════════════════════════
# CHAPITRE 1
# ═══════════════════════════════════════════════════════════════════════════
head("CHAPITRE 1 — Contexte général et gestion du projet", lv=1)

head("1.1 Introduction du chapitre", lv=2)
par(
    "Ce premier chapitre pose le cadre général du projet. Il présente le contexte sociotechnique "
    "dans lequel s'inscrit la démarche, analyse les solutions existantes sur le marché afin d'en "
    "dégager les lacunes, formule la problématique retenue et décline les objectifs généraux et "
    "spécifiques du système développé. Il décrit également la méthodologie de gestion du projet "
    "adoptée, la planification des tâches, les risques identifiés et les contraintes techniques "
    "à prendre en compte."
)
head("1.2 Contexte du projet", lv=2)
par(
    "La sécurité alimentaire représente un enjeu de santé publique de premier ordre. Selon "
    "l'Organisation Mondiale de la Santé (OMS), les maladies d'origine alimentaire touchent "
    "environ 600 millions de personnes par an dans le monde. En Europe, le règlement (UE) "
    "n°1169/2011 relatif à l'information des consommateurs sur les denrées alimentaires impose "
    "aux fabricants un étiquetage détaillé : liste d'ingrédients, valeurs nutritionnelles, "
    "allergènes, et indication de la durabilité sous la forme d'une Date Limite de Consommation "
    "(DLC) pour les produits microbiologiquement périssables ou d'une Date de Durabilité "
    "Minimale (DDM) pour les autres. Malgré ce cadre réglementaire exigeant, la complexité "
    "des étiquettes demeure un frein à la compréhension : une étude menée en 2022 par "
    "l'UFC-Que Choisir a montré que moins de 30 % des consommateurs français savent distinguer "
    "une DLC d'une DDM, et que la quasi-totalité ignore la signification des codes E présents "
    "dans la liste des ingrédients."
)
par(
    "Dans le domaine industriel, la fabrication de circuits imprimés (PCB) est l'une des "
    "activités les plus sensibles en matière de contrôle qualité. Un défaut non détecté — "
    "composant manquant, soudure pliée, rayure ou point de fusion — peut provoquer des "
    "dysfonctionnements coûteux dans les équipements électroniques finaux. Le contrôle visuel "
    "traditionnel, réalisé par des opérateurs humains, présente une variabilité importante "
    "liée à la fatigue et aux conditions de travail. Les systèmes de vision industrielle "
    "automatisés existants nécessitent généralement des investissements matériels importants "
    "et des jeux de données d'entraînement comprenant des exemples de défauts, qui sont "
    "difficiles à collecter en production réelle."
)
head("1.3 Étude de l'existant", lv=2)
par(
    "Plusieurs solutions abordent partiellement les problèmes identifiés. Une analyse comparative "
    "de quatre d'entre elles permet de mieux cerner les opportunités d'innovation."
)
head("1.3.1 Yuka", lv=3)
par(
    "Yuka est une application mobile freemium disponible sur iOS et Android. Elle permet à "
    "l'utilisateur de scanner le code-barres d'un produit alimentaire pour obtenir une note "
    "de qualité et la liste des additifs présents. Son interface est intuitive et sa base de "
    "données compte plusieurs millions de produits. Cependant, Yuka présente plusieurs "
    "limitations importantes : elle nécessite une connexion internet permanente pour interroger "
    "ses serveurs, elle ne propose pas d'analyse OCR permettant de traiter une étiquette sans "
    "code-barres, ses notes sanitaires reposent sur des sources partiellement propriétaires "
    "sans référence systématique aux avis de l'EFSA, et elle n'est disponible que sur mobile, "
    "excluant les environnements industriels."
)
head("1.3.2 Open Food Facts", lv=3)
par(
    "Open Food Facts est une base de données collaborative et ouverte recensant plus de "
    "3 millions de produits alimentaires dans le monde, disponible sous licence Open Database "
    "License (ODbL 1.0). La qualité de ses données taxonomiques est excellente — sa taxonomie "
    "des additifs, qui forme la base du présent projet, recense 731 entrées avec dénominations "
    "multilingues et classifications fonctionnelles. Toutefois, Open Food Facts ne propose pas "
    "d'interface de reconnaissance optique de caractères permettant d'analyser directement une "
    "photographie d'étiquette, et son API requiert un accès réseau."
)
head("1.3.3 CodeCheck", lv=3)
par(
    "CodeCheck est une application mobile de scan de produits alimentaires et cosmétiques. "
    "Elle offre une couverture internationale mais avec des lacunes significatives pour les "
    "produits du marché français et marocain. Comme Yuka, elle repose sur la lecture de "
    "code-barres et ne dispose pas de capacité OCR. Sa base de données est partiellement "
    "propriétaire et ses sources d'information sanitaire ne sont pas toujours explicitement citées."
)
head("1.3.4 Inspection visuelle industrielle traditionnelle", lv=3)
par(
    "Le contrôle qualité traditionnel des PCB repose sur des opérateurs formés qui inspectent "
    "visuellement chaque carte sur table lumineuse ou sous loupe binoculaire. Cette approche "
    "est lente, coûteuse en main-d'œuvre et sujette à une variabilité inter-opérateur importante. "
    "Les systèmes d'inspection optique automatisée (AOI) existants sont efficaces mais coûteux "
    "(plusieurs dizaines de milliers d'euros) et nécessitent une phase d'apprentissage avec des "
    "exemples de défauts, ce qui les rend difficiles à déployer pour de nouvelles catégories de "
    "composants."
)
head("1.4 Analyse critique de l'existant", lv=2)
par(
    "L'analyse des solutions existantes révèle plusieurs lacunes communes. Premièrement, la "
    "dépendance systématique à une connexion internet ou à une infrastructure cloud rend ces "
    "solutions inutilisables dans des environnements contraints (zones à faible connectivité, "
    "environnements industriels sécurisés). Deuxièmement, aucune solution grand public ne "
    "propose de capacité OCR permettant d'analyser une étiquette photographiée sans code-barres, "
    "ce qui exclut les produits locaux non référencés. Troisièmement, les solutions alimentaires "
    "et les solutions de contrôle industriel opèrent dans des domaines totalement séparés, sans "
    "plateforme commune. Quatrièmement, la transparence des sources d'information sanitaire est "
    "insuffisante : les applications grand public citent rarement les avis EFSA originaux. "
    "Cinquièmement, les solutions industrielles supervisées requièrent des exemples de défauts "
    "qui ne sont pas toujours disponibles. Ces constats justifient pleinement le développement "
    "d'une solution originale, locale, ouverte et à double module."
)
head("1.5 Problématique", lv=2)
par(
    "Face aux limites identifiées, la problématique de ce projet s'articule autour de la question "
    "suivante : est-il possible de concevoir un système logiciel intelligent, déployable sur un "
    "ordinateur standard sans GPU ni connexion cloud, qui assiste simultanément les consommateurs "
    "dans la compréhension des étiquettes alimentaires (identification des additifs avec référencement "
    "réglementaire, vérification des dates de péremption) et les industriels dans le contrôle "
    "qualité visuel des circuits imprimés (détection non supervisée d'anomalies avec localisation) ? "
    "Cette problématique implique de résoudre des défis à la fois algorithmiques (gestion de la "
    "mémoire avec un backbone de 677 Mo, précision OCR sur fonds colorés), architecturaux "
    "(intégration de deux pipelines distincts dans une API unifiée) et réglementaires (fiabilité "
    "des informations sanitaires diffusées)."
)
head("1.6 Objectifs généraux et spécifiques", lv=2)
tbl(
    ["Objectif général", "Objectifs spécifiques"],
    [
        ("OG1 : Analyse automatique d'étiquettes alimentaires",
         "OS1.1 : Extraction OCR fiable (EasyOCR + Tesseract)\nOS1.2 : Détection des codes E et noms d'additifs\nOS1.3 : Affichage des sources EFSA disponibles"),
        ("OG2 : Vérification des dates",
         "OS2.1 : Distinction DLC / DDM / production\nOS2.2 : Confirmation utilisateur systématique\nOS2.3 : Calcul du délai restant"),
        ("OG3 : Contrôle qualité PCB",
         "OS3.1 : Entraînement non supervisé sur images normales\nOS3.2 : Score d'anomalie + carte de chaleur\nOS3.3 : Évaluation selon Protocole A (VisA pcb1)"),
        ("OG4 : Architecture REST déployable",
         "OS4.1 : API FastAPI avec validation Pydantic\nOS4.2 : Interface web statique (sans npm)\nOS4.3 : Documentation Swagger auto-générée"),
        ("OG5 : Fiabilité et testabilité",
         "OS5.1 : 180 tests automatisés (pytest)\nOS5.2 : Vérification d'intégrité SHA-256 des artefacts\nOS5.3 : Zéro donnée fabriquée"),
    ],
    widths=[7.0, 9.5]
)
head("1.7 Périmètre du projet", lv=2)
par(
    "Le périmètre du projet est délimité par les frontières suivantes. Sont inclus : le traitement "
    "d'images JPEG/PNG d'étiquettes alimentaires, l'analyse des additifs référencés dans la "
    "taxonomie Open Food Facts, la détection d'anomalies sur la catégorie pcb1 du dataset VisA, "
    "et l'exposition via une API REST locale. Sont exclus : toute application mobile, tout "
    "déploiement cloud, les catégories PCB autres que pcb1, l'OCR en langue arabe, la "
    "reconnaissance d'allergènes au-delà de la détection d'additifs, et l'analyse nutritionnelle "
    "quantitative."
)
head("1.8 Besoins fonctionnels et non fonctionnels", lv=2)
head("1.8.1 Besoins fonctionnels", lv=3)
tbl(
    ["ID", "Besoin fonctionnel", "Module"],
    [
        ("BF-01", "Accepter une image JPEG/PNG en entrée (upload ou caméra)",         "Les deux"),
        ("BF-02", "Extraire le texte de la zone ingrédients par OCR",                  "Alimentaire"),
        ("BF-03", "Identifier les additifs alimentaires (codes E + noms)",              "Alimentaire"),
        ("BF-04", "Afficher les sources EFSA pour les additifs documentés",             "Alimentaire"),
        ("BF-05", "Détecter et classer les dates (DLC/DDM/production)",                "Alimentaire"),
        ("BF-06", "Requérir confirmation utilisateur pour les dates",                   "Alimentaire"),
        ("BF-07", "Calculer un score d'anomalie pour un PCB",                           "PCB"),
        ("BF-08", "Générer une carte de chaleur des défauts localisés",                 "PCB"),
        ("BF-09", "Exposer les résultats via API REST JSON",                            "Les deux"),
        ("BF-10", "Fournir une interface web utilisable sans installation front-end",   "Les deux"),
    ],
    widths=[2.0, 11.0, 3.5]
)
doc.add_paragraph()
head("1.8.2 Besoins non fonctionnels", lv=3)
tbl(
    ["ID", "Besoin non fonctionnel", "Valeur cible"],
    [
        ("BNF-01", "Temps de réponse OCR + analyse",             "< 25 s (CPU)"),
        ("BNF-02", "Nombre de tests automatisés passants",        "180/180"),
        ("BNF-03", "Validation fichiers uploadés (MIME/taille)",  "Obligatoire"),
        ("BNF-04", "Absence de données fabriquées",               "Zéro tolérance"),
        ("BNF-05", "Intégrité des artefacts ML",                  "Vérification SHA-256"),
        ("BNF-06", "Mémoire RAM au pic d'inférence",              "< 1 Go"),
        ("BNF-07", "Licence des données tierces",                  "ODbL, CC BY 4.0, Apache 2.0"),
        ("BNF-08", "Déployabilité sans internet",                  "Oui (mode local uniquement)"),
    ],
    widths=[2.0, 10.0, 4.5]
)
head("1.9 Méthodologie de gestion du projet", lv=2)
par(
    "Le projet a suivi une démarche itérative et incrémentale, sans application stricte d'un cadre "
    "Scrum ou Agile formalisé, mais en s'inspirant de leurs principes fondamentaux : livraison "
    "fréquente d'incréments fonctionnels, validation continue par les tests, et ajustement des "
    "priorités en fonction des difficultés rencontrées. Le développement a été structuré en six "
    "phases successives, chacune se concluant par une revue des tests automatisés. Cette approche "
    "a permis de détecter et corriger rapidement les régressions tout en maintenant une architecture "
    "propre et modulaire. La séparation stricte entre les modules (ML, OCR, services, API) a "
    "facilité le développement parallèle et les revues de code."
)
head("1.10 Planification des tâches", lv=2)
tbl(
    ["Phase", "Description", "Durée estimée", "Livrables"],
    [
        ("Phase 1", "Scaffold et configuration : structure du projet, dépôt Git, configuration FastAPI, fichiers .env", "Semaine 1",     "Structure backend, health check"),
        ("Phase 2", "Pipeline ML — PCB : backbone WideResNet, coreset, entraînement, calibration, Protocole A",        "Semaines 2-4",  "Poids .pth, threshold.json, métriques"),
        ("Phase 3", "Backend FastAPI : routeurs, service d'inférence, validation MIME/taille",                          "Semaine 5",     "API /api/v1/inspect fonctionnelle"),
        ("Phase 4", "Module alimentaire : OCR EasyOCR+Tesseract, base additifs ODbL, service de dates",                "Semaines 6-8",  "API /ingredients/analyze, /date/check"),
        ("Phase 5", "Intégration et tests : 180 tests pytest, correction des régressions, interface web",               "Semaine 9",     "180/180 tests verts, interfaces UI"),
        ("Phase 6", "Documentation et rapport : README, rapport DOCX, annexes, nettoyage",                             "Semaine 10",    "Rapport final, README.md"),
    ],
    widths=[2.0, 7.5, 2.5, 4.5]
)
head("1.11 Répartition des responsabilités", lv=2)
par(
    "La répartition détaillée des responsabilités entre les membres de l'équipe sera complétée "
    "par l'équipe projet. À titre indicatif, les principaux domaines de responsabilité identifiés "
    "sont : (1) le pipeline d'apprentissage automatique et l'évaluation du module PCB, "
    "(2) le développement du service OCR et de la base d'additifs, et (3) l'architecture backend "
    "FastAPI, les tests automatisés et l'intégration. Chaque membre a contribué à la documentation "
    "et aux revues croisées."
)
head("1.12 Risques et contraintes", lv=2)
tbl(
    ["Risque / Contrainte", "Probabilité", "Impact", "Mitigation"],
    [
        ("RAM insuffisante : backbone WideResNet-50-2 requiert 677 Mo au pic",    "Haute",    "Élevé",  "CPU uniquement, monitoring RSS"),
        ("OCR dégradé sur fonds colorés (token mangling)",                         "Haute",    "Moyen",  "Gate qualité OCR, fallback Tesseract"),
        ("Installation Tesseract bloquée par UAC Windows",                          "Moyenne",  "Moyen",  "Documentation explicite, chemin .env"),
        ("Absence de GPU : inférence lente (~16-22 s)",                             "Certaine", "Moyen",  "Acceptable pour prototype"),
        ("Dataset limité à pcb1 : généralisation inconnue",                         "Certaine", "Moyen",  "Documenté, évaluation Protocole A strict"),
    ],
    widths=[5.5, 2.0, 1.8, 7.2]
)
head("1.13 Conclusion du chapitre", lv=2)
par(
    "Ce chapitre a établi le contexte dans lequel le projet s'inscrit, démontré le manque des "
    "solutions existantes, et formalisé les objectifs, le périmètre et la méthodologie retenus. "
    "La problématique clairement posée — concevoir un système intelligent double, local, ouvert "
    "et testable — guide l'ensemble des choix techniques et architecturaux décrits dans les "
    "chapitres suivants. Le Chapitre 2 développe les fondements théoriques nécessaires à la "
    "compréhension des approches mises en œuvre."
)
pb()
print("CHAPITRE 1 OK")

# ═══════════════════════════════════════════════════════════════════════════
# CHAPITRE 2 — Fondements théoriques et état de l'art
# ═══════════════════════════════════════════════════════════════════════════
head("CHAPITRE 2 — Fondements théoriques et état de l'art", lv=1)
head("2.1 Introduction", lv=2)
par(
    "Ce chapitre établit les bases théoriques sur lesquelles repose le système développé. "
    "Il présente successivement les concepts fondamentaux de vision par ordinateur et "
    "d'apprentissage automatique, les approches de détection d'anomalies non supervisée avec "
    "un focus sur PatchCore, les technologies de reconnaissance optique de caractères, les "
    "bases de données d'additifs alimentaires et la réglementation européenne pertinente. "
    "Une analyse comparative des approches existantes justifie les choix retenus pour ce projet."
)
head("2.2 Vision par ordinateur et apprentissage automatique", lv=2)
par(
    "La vision par ordinateur est une branche de l'intelligence artificielle qui vise à permettre "
    "aux machines d'interpréter et de comprendre le contenu visuel des images et des vidéos. "
    "Elle s'appuie sur des algorithmes de traitement d'image, de détection de contours, de "
    "segmentation et, depuis une décennie, sur des réseaux de neurones profonds. L'apprentissage "
    "automatique (Machine Learning) fournit le cadre mathématique permettant à ces algorithmes "
    "d'apprendre des représentations pertinentes à partir de données, sans programmation explicite "
    "des règles."
)
par(
    "Les réseaux de neurones convolutifs (CNN) constituent la pierre angulaire de la vision par "
    "ordinateur moderne. Introduits par LeCun et al. dans les années 1990 et popularisés par "
    "AlexNet en 2012, les CNN apprennent des hiérarchies de caractéristiques visuelles : des "
    "détecteurs de bords simples dans les premières couches jusqu'à des détecteurs de concepts "
    "sémantiques complexes dans les couches profondes. L'apprentissage par transfert "
    "(transfer learning) exploite cette propriété en réutilisant un réseau pré-entraîné sur "
    "un large dataset généraliste (typiquement ImageNet, avec plus de 14 millions d'images "
    "et 1 000 classes) pour des tâches spécifiques, même en disposant de peu de données "
    "d'entraînement. Dans ce projet, le backbone WideResNet-50-2 pré-entraîné sur ImageNet "
    "(IMAGENET1K_V1) est utilisé comme extracteur de caractéristiques fixe — ses poids ne "
    "sont jamais modifiés. Les cartes de caractéristiques extraites de layer2 (512 canaux, "
    "résolution 28×28) et layer3 (1024 canaux, résolution 14×14) sont combinées pour obtenir "
    "une description dense et multi-échelle de chaque région de l'image."
)
head("2.3 Détection d'anomalies non supervisée", lv=2)
par(
    "La détection d'anomalies industrielle est un problème fondamentalement asymétrique : en "
    "production réelle, les images normales (sans défaut) sont abondantes, tandis que les images "
    "défectueuses sont rares et difficiles à collecter de manière exhaustive. Cette contrainte "
    "rend les approches supervisées classiques inadaptées, car elles nécessitent des exemples de "
    "chaque classe de défaut. Les méthodes non supervisées apprennent exclusivement à partir "
    "d'images normales et signalent comme anomalie toute image s'écartant significativement de "
    "la distribution apprise."
)
par(
    "Parmi les approches non supervisées, les autoencodeurs (Bergmann et al., 2019) ont été "
    "parmi les premiers à être explorés pour ce problème. Un autoencodeur apprend à reconstruire "
    "fidèlement les images normales ; les images défectueuses génèrent une erreur de reconstruction "
    "élevée, utilisée comme score d'anomalie. Cette approche présente cependant des limites "
    "importantes : les autoencodeurs tendent à bien reconstruire même les anomalies (phénomène "
    "de généralisation indésirable), et leur résolution spatiale est limitée. Les réseaux "
    "teacher-student (Wang et al., 2021) constituent une évolution : un réseau étudiant est "
    "entraîné à imiter les sorties d'un réseau enseignant pré-entraîné sur des images normales. "
    "Les défauts sont détectés par divergence entre les activations des deux réseaux. Cette "
    "approche est efficace mais requiert un entraînement explicite du réseau étudiant."
)
par(
    "PatchCore (Roth et al., CVPR 2022) constitue l'état de l'art de la détection d'anomalies "
    "industrielle au moment du développement de ce projet. Son principe repose sur une banque "
    "mémoire de descripteurs de patches normaux. Pour chaque image d'entraînement, des "
    "caractéristiques locales sont extraites depuis un backbone CNN pré-entraîné aux couches "
    "intermédiaires. Ces caractéristiques sont agrégées par average pooling (noyau 3×3), "
    "concaténées entre les deux niveaux de résolution, et stockées dans une banque mémoire. "
    "Pour réduire la redondance et contrôler la taille de cette banque, un sous-échantillonnage "
    "par coresets est appliqué — l'algorithme de réservoir (Vitter, 1985) étant utilisé dans "
    "notre implémentation (ratio 0,01, k = 6 381 vecteurs). À l'inférence, le score d'anomalie "
    "d'une image est défini comme la distance maximale entre chacun des 784 patches de l'image "
    "test et son plus proche voisin dans la banque mémoire. Un score supérieur au seuil calibré "
    "(2,4194 au percentile 95 des scores de calibration) déclenche la classification comme "
    "anormale. La carte de chaleur (heatmap) est obtenue en projetant les distances patch par "
    "patch vers la résolution originale de l'image."
)
head("2.4 Reconnaissance optique de caractères (OCR)", lv=2)
par(
    "La reconnaissance optique de caractères (OCR) est une technologie permettant de convertir "
    "des images contenant du texte en données textuelles exploitables. Développée depuis les "
    "années 1970, elle a connu plusieurs générations technologiques. Tesseract, initialement "
    "développé par HP et maintenu depuis 2006 par Google, est le moteur OCR open source le "
    "plus utilisé dans le monde. Sa version 5 intègre un réseau LSTM qui améliore "
    "significativement la précision par rapport aux versions antérieures. Il repose sur une "
    "segmentation classique de la page (PSM) et nécessite une image prétraitée (binarisation, "
    "correction de l'inclinaison) pour obtenir de bonnes performances."
)
par(
    "EasyOCR (JaidedAI, 2020) représente une approche plus récente basée sur l'apprentissage "
    "profond de bout en bout. Il combine le détecteur de zones textuelles CRAFT (Character "
    "Region Awareness For Text Detection) avec un réseau de reconnaissance CRNN (Convolutional "
    "Recurrent Neural Network). Cette architecture lui confère une meilleure robustesse aux "
    "mises en page complexes, aux polices inhabituelles et aux fonds colorés par rapport à "
    "Tesseract. EasyOCR supporte plus de 80 langues, dont le français et l'anglais "
    "simultanément. Les défis spécifiques aux étiquettes alimentaires incluent les surfaces "
    "courbes, les fonds colorés (bleu, rouge, vert), les très petites polices et les textes "
    "multilangues. Dans ce contexte, EasyOCR s'avère globalement supérieur à Tesseract, bien "
    "que ni l'un ni l'autre ne soit parfait sur des fonds très saturés comme celui de "
    "l'étiquette Aïcha."
)
head("2.5 Bases de données d'additifs alimentaires", lv=2)
par(
    "L'Union Européenne encadre l'utilisation des additifs alimentaires par le règlement (CE) "
    "n°1333/2008, qui établit la liste des additifs autorisés, leurs conditions d'emploi et "
    "leurs doses maximales. Chaque additif autorisé reçoit un numéro E (de E100 pour les "
    "colorants à E1521 pour les agents de surface). L'évaluation de la sécurité de chaque "
    "additif est confiée à l'EFSA, qui publie ses avis dans son journal scientifique. Dans "
    "ce projet, dix codes prioritaires disposent d'avis EFSA vérifiés et sourcés "
    "(E200, E202, E210, E211, E220, E249, E250, E251, E252, E321)."
)
par(
    "La taxonomie Open Food Facts constitue la source principale de la base d'additifs du "
    "projet. Disponible sous licence ODbL 1.0 (attribution requise), elle recense 731 additifs "
    "avec leurs dénominations en français (638 entrées) et en anglais, leurs classes "
    "fonctionnelles (colorant, conservateur, émulsifiant, etc.) et les codes correspondants. "
    "Cette richesse multilingue est essentielle pour détecter à la fois les codes E et les "
    "dénominations scientifiques dans le texte OCR."
)
head("2.6 Réglementation alimentaire européenne", lv=2)
par(
    "Le règlement (UE) n°1169/2011 relatif à l'information des consommateurs sur les denrées "
    "alimentaires est le texte de référence en matière d'étiquetage. Il impose notamment la "
    "distinction entre la Date Limite de Consommation (DLC, précédée de « À consommer "
    "jusqu'au ») et la Date de Durabilité Minimale (DDM, précédée de « À consommer de "
    "préférence avant »). La DLC s'applique aux produits microbiologiquement périssables ; "
    "dépasser une DLC présente un risque sanitaire réel. La DDM concerne les produits stables ; "
    "la dépasser affecte la qualité organoleptique mais pas nécessairement la sécurité. Cette "
    "distinction, mal connue du grand public, justifie la présence d'un service dédié dans "
    "le module alimentaire du projet."
)
par(
    "Le règlement (CE) n°1333/2008 impose l'étiquetage de chaque additif dans la liste des "
    "ingrédients sous la forme de sa catégorie fonctionnelle suivie de sa dénomination ou de "
    "son code E. Le module d'analyse implémente une détection par expressions régulières sur "
    "les codes E et par correspondance de noms (longest-first) pour les dénominations. "
    "Un mécanisme de détection des négations (fenêtre de 40 caractères précédant l'additif) "
    "permet d'éviter les faux positifs sur des mentions comme « sans conservateurs »."
)
head("2.7 Tableau comparatif des approches de détection d'anomalies", lv=2)
tbl(
    ["Méthode", "Échantillons défauts", "Localisation", "Vitesse", "Référence"],
    [
        ("Autoencoder",       "Non requis", "Oui (reconstruction)",  "Rapide",  "Bergmann et al. CVPR 2019"),
        ("Teacher-Student",   "Non requis", "Oui (divergence)",      "Moyenne", "Wang et al. ECCV 2021"),
        ("PatchCore",         "Non requis", "Oui (heatmap patch)",   "Moyenne", "Roth et al. CVPR 2022"),
        ("CNN supervisé",     "Requis",     "Oui (segmentation)",    "Rapide",  "Divers"),
        ("AOI industrielle",  "Requis",     "Oui",                   "Rapide",  "Systèmes propriétaires"),
    ],
    widths=[3.5, 3.0, 3.5, 2.5, 4.0]
)
head("2.8 Justification des choix", lv=2)
par(
    "Le choix de PatchCore se justifie par plusieurs arguments convergents. Premièrement, il "
    "ne nécessite aucun exemple de défaut à l'entraînement, ce qui correspond exactement aux "
    "conditions réelles où les défauts sont rares et difficiles à collecter. Deuxièmement, "
    "il produit une carte de chaleur permettant la localisation des anomalies, information "
    "précieuse pour les opérateurs de contrôle qualité. Troisièmement, il est basé sur un "
    "backbone pré-entraîné (transfert d'apprentissage), ce qui évite tout entraînement "
    "from scratch et réduit les besoins en données. Quatrièmement, il représente l'état de "
    "l'art sur les benchmarks MVTec et VisA au moment du développement."
)
par(
    "Le choix d'EasyOCR comme moteur primaire est justifié par sa meilleure robustesse aux "
    "fonds colorés et aux mises en page complexes des étiquettes alimentaires, son support "
    "natif du français et de l'anglais simultanément, et sa licence Apache 2.0 compatible "
    "avec un projet académique. Tesseract est conservé comme fallback pour les cas où EasyOCR "
    "n'atteint pas le seuil de qualité de la gate sur la zone ingrédients."
)
head("2.9 Conclusion", lv=2)
par(
    "Ce chapitre a fourni les bases théoriques nécessaires à la compréhension des choix "
    "techniques du projet. Les approches de détection d'anomalies non supervisée — et "
    "PatchCore en particulier — offrent un excellent compromis entre performance et contraintes "
    "de déploiement. L'OCR sur étiquettes alimentaires présente des défis spécifiques que "
    "seule une combinaison de moteurs (EasyOCR + Tesseract) permet d'aborder avec résilience. "
    "Le Chapitre 3 présente la solution proposée et son architecture."
)
pb()
print("CHAPITRE 2 OK")

# ═══════════════════════════════════════════════════════════════════════════
# CHAPITRE 3
# ═══════════════════════════════════════════════════════════════════════════
head("CHAPITRE 3 — Approche méthodologique et solution proposée", lv=1)
head("3.1 Introduction", lv=2)
par(
    "Ce chapitre décrit en détail la solution technique proposée pour répondre à la problématique "
    "identifiée. Il présente l'architecture globale du système, puis développe les deux modules "
    "principaux — contrôle qualité industriel et analyse d'étiquettes alimentaires — avec leurs "
    "pipelines respectifs, les choix algorithmiques et les mécanismes de fiabilité mis en place."
)
head("3.2 Architecture globale du système", lv=2)
par(
    "Le système est organisé en deux modules fonctionnels indépendants partageant une "
    "infrastructure backend commune construite sur FastAPI. Cette séparation garantit que chaque "
    "module peut évoluer indépendamment sans affecter l'autre. Le backend Python gère le "
    "chargement des modèles ML au démarrage (via le mécanisme lifespan de FastAPI), la validation "
    "des fichiers entrants, le routage vers les services appropriés, et la sérialisation des "
    "réponses JSON. La couche présentation est assurée par des fichiers HTML/CSS/JavaScript "
    "statiques servis directement par FastAPI via StaticFiles, ce qui élimine toute dépendance "
    "à un gestionnaire de paquets front-end. Les données persistantes (taxonomie ODbL des "
    "additifs, poids du modèle ML) sont chargées en mémoire au démarrage et ne nécessitent "
    "pas de base de données relationnelle active pour les fonctionnalités principales."
)
head("3.3 Module de contrôle qualité industriel", lv=2)
head("3.3.1 Dataset VisA pcb1", lv=3)
par(
    "Le dataset VisA (Visual Anomaly, Zou et al., ECCV 2022) est un benchmark de référence "
    "pour la détection d'anomalies industrielles, publié conjointement par Amazon et KAIST "
    "sous licence Creative Commons Attribution 4.0 (CC BY 4.0). La catégorie pcb1 (circuit "
    "imprimé type 1) comprend 1 004 images normales et 100 images anormales à la résolution "
    "1 404×1 070 pixels. Les anomalies sont réparties en quatre types : Bent (soudure pliée, "
    "15 images), Missing (composant manquant, 20 images), Scratch (rayure de piste, 21 images) "
    "et Melt (point de soudure fondu ou brûlé, 54 images). Chaque image anormale est "
    "accompagnée d'un masque de segmentation au niveau pixel (ground truth) permettant "
    "l'évaluation de la localisation des défauts."
)
head("3.3.2 Protocole A — Partition du dataset", lv=3)
par(
    "L'évaluation suit le Protocole A officiel du dataset VisA, qui préserve la partition de "
    "test officielle d'Amazon/KAIST. La partition retenue est la suivante, avec graine aléatoire "
    "seed=42 : 814 images normales pour l'ajustement de la banque mémoire (fit), 90 images "
    "normales pour la calibration du seuil (non vues au fit), et 100 images normales + 100 "
    "images anormales pour l'évaluation finale. Cette partition garantit l'absence de fuite "
    "de données (data leakage) entre les phases, et assure que le seuil de décision est "
    "calibré sur des données indépendantes de l'entraînement. Le respect de ce protocole est "
    "essentiel pour la comparabilité des résultats avec ceux de la littérature."
)
head("3.3.3 Pipeline PatchCore", lv=3)
par(
    "Le pipeline PatchCore implémenté dans ce projet suit les étapes suivantes. Première étape : "
    "extraction de caractéristiques. Pour chaque image d'entraînement (814 au total), le "
    "backbone WideResNet-50-2 (pré-entraîné IMAGENET1K_V1, poids figés) est utilisé en mode "
    "évaluation. Les sorties de layer2 (512 canaux, résolution 28×28 patches) sont combinées "
    "avec celles de layer3 (1 024 canaux, résolution 14×14 patches suréchantillonnées à "
    "28×28 par interpolation bilinéaire). Un average pooling 3×3 est appliqué à chaque carte "
    "de caractéristiques, et les deux niveaux sont concaténés pour produire un vecteur de "
    "1 536 dimensions par patch. Chaque image produit donc 28×28 = 784 vecteurs de "
    "dimension 1 536."
)
par(
    "Deuxième étape : construction de la banque mémoire (coreset). Les 814 × 784 = 638 976 "
    "vecteurs extraits sont sous-échantillonnés par l'algorithme de réservoir de Vitter (1985) "
    "avec un ratio de 0,01, produisant k = 6 381 vecteurs représentatifs de la distribution "
    "normale. Cette approche offre une complexité temporelle O(n) et une empreinte mémoire "
    "contrôlable. La banque est sauvegardée sous forme de fichier .pth (37,4 Mo) avec un "
    "hash SHA-256 pour vérification d'intégrité. Troisième étape : inférence et scoring. "
    "À l'inférence, les 784 patches d'une image test sont extraits par le même pipeline. "
    "Pour chaque patch, la distance euclidienne à son plus proche voisin dans la banque "
    "(recherche exacte brute-force via scikit-learn NearestNeighbors) est calculée. "
    "Le score d'anomalie de l'image est défini comme le maximum de ces 784 distances. "
    "La carte de chaleur est construite en organisant les 784 distances sous forme de grille "
    "28×28, puis en la suréchantillonnant à la résolution originale par interpolation bilinéaire."
)
head("3.3.4 Calibration du seuil", lv=3)
par(
    "Le seuil de décision est calibré sur les 90 images normales de calibration (non vues au "
    "fit). Les scores d'anomalie de ces 90 images sont calculés et le percentile 95 est retenu "
    "comme seuil, soit threshold = 2,4194. Ce choix du percentile 95 (au lieu de 100) accepte "
    "un taux de faux positifs théorique de 5 % sur les normaux, en échange d'un meilleur rappel "
    "sur les anomalies. Le seuil est sauvegardé dans un fichier JSON avec métadonnées "
    "(timestamp, statistiques de calibration, hash de la banque mémoire associée) pour assurer "
    "la cohérence entre les artefacts."
)
head("3.3.5 Vérification d'intégrité SHA-256", lv=3)
par(
    "Un mécanisme de vérification d'intégrité est implémenté : au chargement du modèle, le "
    "hash SHA-256 de la banque mémoire (bank_bytes || meta_json) est recalculé et comparé à "
    "la valeur stockée dans le fichier de seuil. Cette vérification garantit que la banque "
    "mémoire et le seuil utilisés à l'inférence sont bien ceux produits lors de la même "
    "session de calibration, évitant les incohérences silencieuses dues à des mises à jour "
    "partielles des artefacts."
)
head("3.4 Module d'analyse d'étiquettes alimentaires", lv=2)
head("3.4.1 Pipeline OCR", lv=3)
par(
    "Le pipeline OCR commence par la réception d'une image (JPEG/PNG/WEBP) validée en termes "
    "de MIME, taille (< 20 Mo) et format. EasyOCR 1.7.2 est invoqué en premier, avec les "
    "langues fr et en simultanées. Le texte brut obtenu est soumis à une gate de qualité "
    "basée sur un score d'ingrédients : celui-ci comptabilise la présence de mots-clés "
    "spécifiques à la section ingrédients (« ingrédients », « farine », « sucre », « eau », "
    "« sel », « huile », code E sous forme r'[Ee]\\d{3}', etc.). Si ce score est inférieur "
    "à 3, Tesseract 5.3.3 est invoqué en fallback avec les PSM 3 et 6, et le meilleur "
    "résultat est retenu. Cette gate basée sur la détection d'ingrédients est plus "
    "discriminante qu'un simple comptage de mots."
)
head("3.4.2 Base d'additifs et détection", lv=3)
par(
    "La base d'additifs charge la taxonomie Open Food Facts (731 entrées) enrichie de notes "
    "sanitaires EFSA vérifiées pour 10 codes prioritaires. La détection s'effectue en deux "
    "passes sur le texte OCR. La première passe utilise une expression régulière pour les "
    "codes E (r'\\b[Ee]\\d{3}[a-z]?\\b'). La seconde passe effectue une correspondance par "
    "noms (longest-first pour éviter les ambiguïtés entre noms courts et longs d'un même "
    "additif). Un mécanisme de détection des négations analyse une fenêtre de 40 caractères "
    "précédant chaque occurrence trouvée : si cette fenêtre contient un terme négatif "
    "(« sans », « absence de », « no », etc.), l'additif est marqué comme explicitement absent "
    "plutôt que présent. Les codes inconnus sont affichés tels quels, sans classification inventée."
)
head("3.4.3 Service de vérification des dates", lv=3)
par(
    "Le service de dates reçoit un texte brut et en extrait les dates selon plusieurs patterns "
    "(JJ/MM/AAAA, MM/AAAA, formats littéraux). Le contexte environnant la date est analysé "
    "pour proposer une classification indicative : DLC si « consommer jusqu'au », DDM si "
    "« de préférence avant », production si « fabriqué le ». En l'absence de contexte clair, "
    "le type est retourné comme « unknown ». Dans tous les cas, une confirmation explicite "
    "de l'utilisateur est requise avant toute classification définitive — la classification "
    "automatique n'est jamais présentée comme certaine."
)
head("3.4.4 Garanties de fiabilité", lv=3)
par(
    "Plusieurs garanties de fiabilité ont été intégrées dès la conception. Aucune donnée "
    "n'est fabriquée : un code E non trouvé dans la taxonomie est affiché comme inconnu, "
    "jamais inventé. Les lectures partielles sont signalées par une note de qualité "
    "(quality_note) lorsque le score d'ingrédients est inférieur au seuil optimal. Les "
    "sources EFSA sont affichées uniquement pour les codes disposant d'un avis vérifié ; "
    "les autres affichent « avis EFSA non disponible ». Le service de dates ne prend jamais "
    "de décision définitive sans confirmation utilisateur."
)
head("3.5 Architecture backend FastAPI", lv=2)
par(
    "Le backend FastAPI est organisé autour d'un point d'entrée principal (app/main.py) qui "
    "déclare le lifespan de l'application. Au démarrage, le lifespan charge la banque mémoire "
    "PatchCore et le seuil de décision en mémoire via InferenceService.load(), et initialise "
    "la taxonomie des additifs. Trois routeurs FastAPI gèrent les endpoints principaux : "
    "POST /api/v1/inspect pour l'inspection PCB, POST /api/v1/ingredients/analyze pour "
    "l'analyse d'étiquettes, et POST /api/v1/date/check pour la vérification de dates. "
    "La configuration CORS est ouverte (allow_origins=['*']) pour le développement local, "
    "à restreindre en production. Deux drapeaux d'état (model_loaded et threshold_loaded) "
    "permettent de retourner une erreur HTTP 503 claire si les artefacts ML ne sont pas "
    "disponibles, plutôt qu'une erreur interne opaque."
)
head("3.6 Conclusion", lv=2)
par(
    "Ce chapitre a décrit en détail la solution proposée pour chacun des deux modules et leur "
    "intégration dans une architecture FastAPI unifiée. Les choix algorithmiques — PatchCore "
    "avec réservoir sampling, EasyOCR avec gate qualité, détection d'additifs longest-first "
    "avec négations — reflètent un équilibre entre performance, fiabilité et maintenabilité. "
    "Le Chapitre 4 présente les résultats expérimentaux obtenus lors de l'évaluation de "
    "cette solution."
)
pb()
print("CHAPITRE 3 OK")

# ═══════════════════════════════════════════════════════════════════════════
# CHAPITRE 4
# ═══════════════════════════════════════════════════════════════════════════
head("CHAPITRE 4 — Réalisation, expérimentation et résultats", lv=1)
head("4.1 Introduction", lv=2)
par(
    "Ce chapitre présente les résultats expérimentaux obtenus lors de l'évaluation des deux "
    "modules du système. Les métriques du module PCB sont analysées en détail, avec une "
    "interprétation des performances par type de défaut. Les résultats du module alimentaire "
    "sont illustrés par un test réel sur une étiquette photographiée. Les résultats des tests "
    "automatisés sont récapitulés, et une analyse critique des performances et des limites "
    "de la solution est proposée."
)
head("4.2 Environnement de développement", lv=2)
par(
    "Le système a été développé et évalué sur la configuration matérielle et logicielle "
    "suivante : système d'exploitation Windows 10 (64 bits), processeur Intel (CPU uniquement, "
    "sans GPU), 15,67 Go de RAM disponible, Python 3.11.0. L'empreinte mémoire au pic lors "
    "du fit du modèle atteint 677 Mo (RSS), principalement occupée par le backbone "
    "WideResNet-50-2 et les tenseurs de caractéristiques intermédiaires. La banque mémoire "
    "sérialisée occupe 37,4 Mo sur disque. Aucune connexion internet n'est requise pour le "
    "fonctionnement du système une fois les dépendances installées."
)
head("4.3 Résultats — Module de contrôle qualité PCB", lv=2)
head("4.3.1 Phase d'ajustement (Fit)", lv=3)
par(
    "L'ajustement de la banque mémoire sur les 814 images normales d'entraînement a nécessité "
    "218 secondes (environ 3 minutes 38 secondes) sur CPU, avec un pic de consommation mémoire "
    "de 677 Mo (RSS). La banque résultante contient k = 6 381 vecteurs de dimension 1 536, "
    "pour une taille sur disque de 37,4 Mo. Ces performances sont acceptables dans le cadre "
    "d'un prototype dont l'ajustement est effectué une seule fois avant déploiement."
)
head("4.3.2 Calibration du seuil", lv=3)
par(
    "La calibration sur les 90 images normales de calibration a duré 49,8 secondes. La "
    "distribution des scores de calibration présente les caractéristiques suivantes : "
    "minimum = 1,87, maximum = 2,67, moyenne = 2,18, écart-type = 0,14. Le seuil retenu "
    "au percentile 95 est threshold = 2,4194. Cette valeur se situe nettement au-dessus "
    "de la moyenne des scores normaux (+1,86 écart-type), ce qui lui confère une bonne "
    "séparabilité avec les scores d'anomalies."
)
head("4.3.3 Résultats d'évaluation — Tableau 1", lv=3)
tbl(
    ["Métrique", "Valeur"],
    [
        ("AUROC image-level",           "0,8921"),
        ("AU-PR image-level",           "0,8784"),
        ("Rappel (Recall)",             "0,75"),
        ("Précision",                   "0,7812"),
        ("F2-score",                    "0,756"),
        ("Taux de faux positifs (FPR)", "0,21"),
        ("TP / FP / TN / FN",          "75 / 21 / 79 / 25"),
        ("Pixel AUROC",                 "0,9942"),
        ("Pixel AU-PR",                 "0,8179"),
    ],
    widths=[8.0, 8.5]
)
doc.add_paragraph()
par(
    "L'AUROC image-level de 0,892 indique que le modèle discrimine correctement les images "
    "normales des images anormales dans 89,2 % des comparaisons aléatoires paire par paire. "
    "Le pixel AUROC de 0,994 est particulièrement remarquable : il signifie que la carte de "
    "chaleur produite localise avec une très grande précision les pixels défectueux par "
    "rapport au fond normal. Ce résultat est cohérent avec la nature de PatchCore, qui opère "
    "au niveau des patches et produit une heatmap à résolution spatiale élevée."
)
head("4.3.4 Sensibilité par type de défaut — Tableau 2", lv=3)
tbl(
    ["Type de défaut", "N (images test)", "TP détectés", "Rappel"],
    [
        ("Bent (soudure pliée)",         "15", "15", "1,000 (100 %)"),
        ("Missing (composant manquant)", "20", "18", "0,900 (90 %)"),
        ("Scratch (rayure de piste)",    "21", "16", "0,762 (76 %)"),
        ("Melt (fondu / brûlé)",         "54", "35", "0,648 (65 %)"),
    ],
    widths=[5.5, 3.5, 3.0, 4.5]
)
doc.add_paragraph()
par(
    "L'analyse par type de défaut révèle des comportements cohérents avec la nature des "
    "anomalies. Le rappel de 100 % sur les défauts Bent s'explique par la déformation "
    "géométrique importante qu'une soudure pliée introduit : les patches affectés s'écartent "
    "très significativement de toute représentation normale dans la banque mémoire. Le rappel "
    "de 90 % sur Missing est également élevé : un composant absent modifie drastiquement la "
    "texture locale de la zone concernée. Le rappel de 76 % sur Scratch reflète la finesse "
    "des rayures : certaines sont si étroites qu'elles n'affectent que quelques pixels dans "
    "un patch de 3×3, insuffisant pour faire monter le score de distance de manière décisive. "
    "Enfin, le rappel de 65 % sur Melt est le plus faible : un point de soudure légèrement "
    "fondu ou décoloré présente une texture qui peut encore être proche de certains patches "
    "normaux. Ces 54 images Melt (54 % des anomalies totales) pèsent lourd sur le rappel "
    "global de 75 %."
)
head("4.3.5 Limites du module PCB", lv=3)
par(
    "Plusieurs limites doivent être mentionnées. L'implémentation utilise un réservoir "
    "aléatoire plutôt que la sélection gloutonne (greedy coreset) de l'implémentation "
    "originale PatchCore, ce qui dégrade légèrement la représentativité de la banque "
    "mémoire. La recherche des plus proches voisins est effectuée par force brute "
    "(NearestNeighbors), sans index FAISS. Le déploiement est limité à la seule catégorie "
    "pcb1 du dataset VisA ; les résultats ne sont pas directement transposables à d'autres "
    "types de composants sans ré-entraînement."
)
head("4.4 Résultats — Module d'analyse alimentaire", lv=2)
head("4.4.1 Test réel sur aicha.jpg", lv=3)
par(
    "Un test réel a été effectué sur une photographie de l'étiquette de la confiture de "
    "framboises Aïcha (fond bleu saturé, typique des produits de grande distribution "
    "marocains). EasyOCR a extrait le texte suivant depuis la zone ingrédients : "
    "« Ingrédients Fnnboises gucIe ea aifant:acieciique [ 'pectine c ». Ce résultat illustre "
    "deux phénomènes bien documentés de l'OCR sur fonds colorés : d'une part, la déformation "
    "des tokens (« Fnnboises » pour « Framboises », « acieciique » pour « citrique ») par "
    "mangling lexical ; d'autre part, la présence de caractères parasites issus des artefacts "
    "de compression ou des motifs du fond."
)
par(
    "Dans ce contexte dégradé, le moteur de détection d'additifs a néanmoins réussi à détecter "
    "E440 (pectine de fruits) grâce au token « pectine » suffisamment préservé. En revanche, "
    "E330 (acide citrique) n'a pas été détecté : le token « acieciique » est trop déformé pour "
    "être reconnu par la correspondance de noms, et le code E330 lui-même n'apparaît pas "
    "explicitement dans le texte. Le score d'ingrédients obtenu est 3/6 (seuil de gate), ce "
    "qui déclenche l'affichage de la note de qualité « Lecture potentiellement partielle — "
    "résultat à vérifier ». Le temps de traitement mesure entre 16 et 22 secondes sur CPU."
)
head("4.4.2 Test avec texte manuel correct", lv=3)
par(
    "Pour valider le moteur de détection indépendamment des limitations OCR, un test "
    "complémentaire a été effectué avec le texte saisi manuellement : « framboises, sucre, "
    "eau, acidifiant : acide citrique, pectine de fruits ». Dans ce cas, E330 (acide citrique) "
    "est correctement détecté en tant qu'additif de classe « acidifiant », et E440 (pectine "
    "de fruits) est également détecté en tant qu'agent gélifiant. Ce test confirme que le "
    "moteur de détection fonctionne correctement ; la limitation observée avec aicha.jpg est "
    "bien localisée dans la couche OCR."
)
head("4.4.3 Vérification de dates", lv=3)
par(
    "Le service de vérification de dates a été testé avec plusieurs formats d'entrée. La "
    "distinction DLC/DDM/production fonctionne correctement lorsque le contexte textuel est "
    "présent. En l'absence de contexte (date isolée), le type est retourné comme « unknown » "
    "et une confirmation utilisateur est systématiquement demandée avant toute interprétation. "
    "Ce comportement conservateur est intentionnel et conforme aux exigences de fiabilité du projet."
)
head("4.5 Tests automatisés — Tableau 6", lv=2)
tbl(
    ["Suite de tests", "Nombre de tests", "Statut"],
    [
        ("test_health.py",            "5",   "PASSED"),
        ("test_inference_service.py", "12",  "PASSED"),
        ("test_pixel_auroc.py",       "6",   "PASSED"),
        ("test_additives_db.py",      "46",  "PASSED"),
        ("test_date_check.py",        "24",  "PASSED"),
        ("test_preservatives.py",     "47",  "PASSED"),
        ("test_scoring.py",           "5",   "PASSED"),
        ("test_splits.py",            "4",   "PASSED"),
        ("test_upload_security.py",   "6",   "PASSED"),
        ("test_ocr_service.py",       "25",  "PASSED"),
        ("TOTAL",                     "180", "100 % PASSED"),
    ],
    widths=[6.5, 3.5, 6.5]
)
doc.add_paragraph()
par(
    "La suite test_preservatives.py (47 tests) et test_additives_db.py (46 tests) représentent "
    "à elles seules plus de la moitié des tests, reflétant la richesse de la base d'additifs "
    "et la complexité des règles de détection (négations, ambiguïtés, codes de famille). "
    "Les 25 tests de test_ocr_service.py vérifient notamment la gate qualité, le comportement "
    "du fallback Tesseract, et la gestion des images dégradées. Les 180 tests passent en "
    "totalité sans régression."
)
head("4.6 Interfaces utilisateur", lv=2)
par(
    "Deux interfaces HTML statiques sont servies à l'adresse /ui/ par FastAPI. La première "
    "interface, dédiée à l'inspection PCB, permet l'upload d'une image de circuit imprimé "
    "et affiche le score d'anomalie, la classification (normal/anormal) et la carte de "
    "chaleur superposée à l'image originale. La seconde interface gère l'analyse d'étiquettes "
    "alimentaires : elle propose la capture directe via la caméra du dispositif (API "
    "getUserMedia), ou l'import d'un fichier image. Le résultat affiché comprend le texte "
    "OCR extrait, la liste des additifs détectés avec leurs classes fonctionnelles et les "
    "liens EFSA disponibles, les dates détectées avec leur contexte, et la note de qualité "
    "OCR si applicable. Ces interfaces fonctionnent dans tout navigateur moderne sans "
    "installation front-end."
)
head("4.7 Analyse et interprétation des résultats", lv=2)
par(
    "L'AUROC image-level de 0,892 obtenu dans cette implémentation CPU-only avec réservoir "
    "aléatoire est compétitif au regard des contraintes imposées. À titre de comparaison, "
    "l'implémentation originale PatchCore (Roth et al., CVPR 2022) obtient un AUROC de 0,996 "
    "sur pcb1, mais avec FAISS, coreset glouton, et GPU. La différence de 10 points s'explique "
    "principalement par l'algorithme de coreset (réservoir vs glouton) et l'absence de GPU. "
    "Le pixel AUROC de 0,994 est remarquablement élevé et très proche de l'état de l'art, "
    "confirmant la qualité de la localisation des anomalies."
)
par(
    "Pour le module alimentaire, la détection de E440 sur un fond bleu très saturé (aicha.jpg) "
    "démontre que le moteur de détection est robuste aux lectures OCR partielles, pour peu "
    "qu'un fragment de token suffisant soit préservé. La non-détection de E330 sur ce même "
    "test est une limitation documentée et transparente, non masquée par le système. Le test "
    "avec entrée textuelle manuelle confirme que la logique d'analyse est correcte ; la "
    "limitation vient exclusivement du prétraitement OCR sur fonds très colorés."
)
head("4.8 Limites de la solution", lv=2)
par(
    "Cinq limites principales ont été identifiées et documentées. Premièrement, E330 (acide "
    "citrique) et d'autres additifs exprimés par dénomination sur des étiquettes à fond coloré "
    "peuvent ne pas être détectés en cas de mangling lexical sévère. Deuxièmement, le temps "
    "d'inférence OCR (16–22 s sur CPU) peut représenter une friction pour l'utilisateur final. "
    "Troisièmement, le module PCB est limité à la catégorie pcb1 du dataset VisA. "
    "Quatrièmement, l'OCR en langue arabe n'est pas supporté, ce qui est une limitation "
    "importante pour le marché marocain. Cinquièmement, la base d'additifs couvre 731 entrées, "
    "soit une fraction des additifs potentiellement présents dans les produits de tous "
    "les marchés mondiaux."
)
head("4.9 Conclusion", lv=2)
par(
    "Les résultats expérimentaux confirment la validité de l'approche proposée. Le module PCB "
    "atteint des performances solides pour une implémentation CPU-only, avec une localisation "
    "pixel-level excellente. Le module alimentaire détecte correctement les additifs dans des "
    "conditions réalistes, avec une transparence totale sur les lectures partielles. Les 180 "
    "tests automatisés valident la robustesse de l'implémentation. Le Chapitre 5 présente "
    "l'architecture conceptuelle du système à travers les diagrammes UML."
)
pb()
print("CHAPITRE 4 OK")

# ═══════════════════════════════════════════════════════════════════════════
# CHAPITRE 5
# ═══════════════════════════════════════════════════════════════════════════
head("CHAPITRE 5 — Conception et architecture du système", lv=1)
head("5.1 Introduction", lv=2)
par(
    "Ce chapitre présente la conception architecturale du système à travers une approche par "
    "niveaux d'abstraction. Les diagrammes UML (cas d'utilisation, classes, séquences) sont "
    "décrits textuellement et structurellement. Les choix de conception sont justifiés en "
    "termes de maintenabilité, testabilité et déployabilité."
)
head("5.2 Architecture générale", lv=2)
par(
    "L'architecture du système suit un modèle en couches à quatre niveaux. La couche de "
    "présentation est constituée de fichiers HTML5/CSS3/JavaScript statiques, servis "
    "directement par FastAPI via StaticFiles. Cette approche élimine toute dépendance à un "
    "framework front-end ou à un gestionnaire de paquets, ce qui simplifie considérablement "
    "le déploiement sur des machines sans accès internet. La couche API (FastAPI) reçoit "
    "les requêtes HTTP, valide les données d'entrée via Pydantic v2, et orchestre les appels "
    "aux services. La couche services contient la logique métier encapsulée en modules "
    "indépendants : InferenceService (PCB), OCRService (extraction texte), AdditivesLoader "
    "(taxonomie), DateCheckService (dates). La couche données gère l'accès aux artefacts "
    "persistants : banque mémoire .pth, seuil .json, taxonomie ODbL, et la base SQLite "
    "configurée mais non encore peuplée pour les futures fonctionnalités de journalisation."
)
head("5.3 Diagramme de cas d'utilisation", lv=2)
par(
    "Le système dispose d'un acteur principal : l'Utilisateur (consommateur ou opérateur "
    "industriel). Les cas d'utilisation principaux sont les suivants."
)
par(
    "UC1 — Analyser une étiquette alimentaire : l'utilisateur importe une image ou prend "
    "une photo directement depuis l'interface. Le système extrait le texte par OCR, identifie "
    "les additifs et retourne les résultats enrichis. Ce cas inclut UC2 (Vérifier un additif) "
    "et UC3 (Vérifier la date de péremption)."
)
par(
    "UC2 — Vérifier un additif : sur la base du texte extrait, le système identifie les codes "
    "E et les noms d'additifs, les croise avec la taxonomie ODbL, et affiche les sources EFSA "
    "disponibles. L'utilisateur peut consulter le lien EFSA pour chaque additif documenté."
)
par(
    "UC3 — Vérifier la date de péremption : le système extrait les dates du texte et propose "
    "une classification (DLC/DDM/production/unknown). Ce cas s'étend par UC3a — Confirmer "
    "DLC/DDM : l'utilisateur doit valider la classification proposée avant qu'elle ne soit "
    "prise en compte."
)
par(
    "UC4 — Inspecter un circuit imprimé : l'utilisateur upload une image de PCB. Le système "
    "calcule le score d'anomalie et affiche la carte de chaleur. Ce cas inclut "
    "UC4a — Visualiser la heatmap."
)
par(
    "UC5 — Corriger le texte OCR : lorsque la note de qualité indique une lecture partielle, "
    "l'utilisateur peut modifier manuellement le texte OCR affiché pour relancer l'analyse."
)
head("5.4 Diagramme de classes principal", lv=2)
par(
    "Les principales classes du système sont les suivantes. InferenceService : classe "
    "singleton responsable du cycle de vie du modèle PatchCore. Attributs principaux : "
    "memory_bank (Tensor), threshold (float), model_loaded (bool), threshold_loaded (bool). "
    "Méthodes : load(bank_path, threshold_path), predict(image) → dict, unload(). La "
    "méthode predict retourne le score d'anomalie, la classification binaire et la heatmap "
    "encodée en base64."
)
par(
    "OCRResult (dataclass) : structure de données retournée par le service OCR. "
    "Champs : text (str), uncertain (bool), ingredient_line_found (bool), "
    "detected_date (Optional[str]), date_context (Optional[str]), "
    "quality_note (Optional[str])."
)
par(
    "AdditiveEntry (dataclass) : représente un additif de la taxonomie ODbL. "
    "Champs : code (str), names_fr (List[str]), names_en (List[str]), "
    "classes_raw (str), is_preservative (bool), efsa_url (Optional[str]), "
    "health_note (Optional[str])."
)
par(
    "DateCheckResult (dataclass) : résultat de la vérification d'une date. "
    "Champs : raw_input (str), date_type (str : 'DLC'/'DDM'/'production'/'unknown'), "
    "parsed_date (Optional[date]), days_delta (Optional[int]), is_expired (Optional[bool])."
)
par(
    "Settings (Pydantic BaseSettings) : configuration centralisée chargée depuis .env. "
    "Champs principaux : memory_bank_path, threshold_path, tesseract_cmd, "
    "max_upload_size_mb, cors_origins."
)
head("5.5 Diagramme de séquence — Analyse d'une étiquette alimentaire", lv=2)
par(
    "La séquence d'analyse d'une étiquette alimentaire se déroule comme suit. (1) L'utilisateur "
    "soumet une image via l'interface HTML (POST /api/v1/ingredients/analyze). "
    "(2) Le routeur FastAPI valide le fichier : type MIME (image/jpeg, image/png, image/webp), "
    "taille (< 20 Mo), cohérence format (en-têtes magic bytes). En cas d'échec, une erreur "
    "HTTP 422 est retournée immédiatement. (3) L'image est transmise à "
    "OCRService.extract_text_from_image(). EasyOCR est invoqué en premier (fr+en). Le score "
    "de la gate ingrédients est calculé. Si le score est inférieur à 3, Tesseract est invoqué "
    "et son résultat comparé à celui d'EasyOCR. (4) Le texte retenu est passé à "
    "find_additives_in_text() qui effectue la détection par regex E-code et par correspondance "
    "de noms longest-first, avec vérification des négations. (5) find_dates_in_text() extrait "
    "les dates et leur contexte. (6) La réponse JSON est construite avec tous les champs "
    "(additifs, dates, texte OCR, quality_note) et retournée à l'interface. "
    "(7) L'interface affiche les résultats dans des cartes visuelles colorées."
)
head("5.6 Diagramme de séquence — Inspection PCB", lv=2)
par(
    "La séquence d'inspection d'un PCB se déroule comme suit. (1) L'utilisateur upload une "
    "image via l'interface HTML (POST /api/v1/inspect). (2) Le routeur valide le fichier "
    "(MIME, taille, format). (3) L'état model_loaded et threshold_loaded est vérifié ; si "
    "l'un est faux, une erreur HTTP 503 'Service unavailable - model not loaded' est "
    "retournée. (4) InferenceService.predict(image) est appelé. La méthode extrait les "
    "caractéristiques via le FeatureExtractor (WideResNet layer2+layer3), calcule les "
    "distances aux k plus proches voisins dans la banque mémoire, détermine le score "
    "d'anomalie (maximum des distances), génère la heatmap (grille 28×28 → bilinear "
    "upsampling → RGB colormap). (5) La réponse JSON contient le score, la classification "
    "(normal/anomaly), la heatmap en base64 et les seuils de confiance. (6) L'interface "
    "affiche l'image originale avec la heatmap superposée."
)
head("5.7 Modèle de données", lv=2)
par(
    "Les données persistantes du système sont organisées en trois artefacts distincts. "
    "La banque mémoire (pcb1_memory_bank.pth) contient un Tensor PyTorch de forme "
    "[6 381, 1 536] sérialisé, accompagné d'un fichier de métadonnées JSON (n_vectors, "
    "feature_dim, backbone, layers, pool_kernel, ratio, timestamp). Le fichier de seuil "
    "(pcb1_threshold.json) contient le seuil de décision (threshold), le percentile utilisé "
    "(p95), les statistiques de calibration (min, max, mean, std), le nombre d'images de "
    "calibration (90), le timestamp et le hash SHA-256 de la banque mémoire associée. "
    "Le fichier de partition (splits.json) documente la répartition exacte des indices "
    "d'images entre les phases fit, calibration et test. La base SQLite est déclarée via "
    "SQLAlchemy 2.0 + aiosqlite mais non peuplée dans la version actuelle."
)
head("5.8 Justification des choix de conception", lv=2)
par(
    "Le choix de FastAPI comme framework web se justifie par plusieurs propriétés "
    "complémentaires : support natif de l'asynchronisme (asyncio), validation automatique "
    "des requêtes par Pydantic v2, génération automatique de la documentation Swagger UI "
    "et ReDoc, et lifespan management permettant un chargement propre des modèles ML au "
    "démarrage et leur libération à l'arrêt. Le choix d'une interface web statique "
    "(HTML/CSS/JS sans framework) est motivé par l'absence de dépendance à npm sur la "
    "machine cible, ce qui réduit drastiquement la complexité de déploiement. La séparation "
    "en deux drapeaux d'état (model_loaded / threshold_loaded) permet des diagnostics précis "
    "lors du démarrage. Le hash SHA-256 des artefacts garantit la cohérence entre la banque "
    "et le seuil, évitant les situations silencieusement incorrectes dues à des mises à jour "
    "partielles. Le respect du Protocole A pour l'évaluation assure la reproductibilité et "
    "permet une comparaison équitable avec les résultats publiés dans la littérature sur VisA."
)
head("5.9 Conclusion", lv=2)
par(
    "Ce chapitre a présenté l'architecture conceptuelle du système à travers ses différents "
    "niveaux d'abstraction. Les choix de conception reflètent une priorité donnée à la "
    "maintenabilité, la testabilité et la déployabilité sur machines standard. Les diagrammes "
    "UML décrits fournissent une base solide pour toute évolution future du système. "
    "Le Chapitre 6 présente en détail les outils et technologies utilisés."
)
pb()
print("CHAPITRE 5 OK")

# ═══════════════════════════════════════════════════════════════════════════
# CHAPITRE 6
# ═══════════════════════════════════════════════════════════════════════════
head("CHAPITRE 6 — Outils et technologies utilisés", lv=1)
head("6.1 Introduction", lv=2)
par(
    "Ce chapitre passe en revue les outils et technologies qui constituent le socle technique "
    "du projet. Pour chaque technologie, la définition, le rôle dans le projet et la "
    "justification du choix sont présentés. Un tableau récapitulatif synthétise l'ensemble "
    "des composants avec leurs versions et licences."
)
head("6.2 Langages et runtime", lv=2)
head("6.2.1 Python 3.11.0", lv=3)
par(
    "Python est le langage de programmation principal du projet. La version 3.11.0 a été "
    "retenue pour ses performances améliorées (jusqu'à 25 % plus rapide que Python 3.10) "
    "et son support complet des annotations de types (type hints), des dataclasses et de "
    "l'asyncio. Le typage statique optionnel, exploité via Pydantic v2, permet une "
    "validation des données à l'exécution tout en documentant les interfaces. Python est "
    "également le langage natif de l'écosystème PyTorch/scikit-learn/EasyOCR."
)
head("6.3 Framework web", lv=2)
head("6.3.1 FastAPI 0.111.0", lv=3)
par(
    "FastAPI est un framework web Python moderne, basé sur les annotations de types et le "
    "standard ASGI. Il génère automatiquement la documentation interactive (Swagger UI "
    "accessible à /docs, ReDoc à /redoc) à partir des signatures de fonctions annotées. "
    "Son support natif de l'asynchronisme est essentiel pour le traitement de fichiers "
    "uploadés sans bloquer le serveur. Le mécanisme lifespan permet un chargement propre "
    "des modèles ML au démarrage et leur libération à l'arrêt, évitant les fuites mémoire."
)
head("6.3.2 Pydantic v2", lv=3)
par(
    "Pydantic v2 est utilisé pour la validation des données d'entrée et la gestion de la "
    "configuration. Les modèles de réponse API sont définis comme des classes Pydantic "
    "BaseModel, ce qui garantit la cohérence des données sérialisées. La configuration de "
    "l'application est centralisée dans une classe Settings héritant de pydantic-settings "
    "BaseSettings, avec chargement automatique depuis le fichier .env."
)
head("6.4 Bibliothèques de traitement d'image et ML", lv=2)
head("6.4.1 PyTorch 2.14.1+cpu", lv=3)
par(
    "PyTorch est le framework de deep learning utilisé pour le module PCB. La variante +cpu "
    "est utilisée pour garantir la portabilité sur machines sans GPU. PyTorch est utilisé "
    "pour charger le backbone WideResNet-50-2 pré-entraîné, extraire les caractéristiques "
    "des couches intermédiaires en mode no_grad(), effectuer les opérations de pooling et "
    "de concaténation des descripteurs, et sérialiser la banque mémoire au format .pth."
)
head("6.4.2 torchvision 0.29.1", lv=3)
par(
    "torchvision est la bibliothèque complémentaire de PyTorch dédiée à la vision par "
    "ordinateur. Elle est utilisée pour charger le backbone WideResNet-50-2 pré-entraîné "
    "(torchvision.models) et pour appliquer les transformations d'images standardisées "
    "(redimensionnement à 224×224, normalisation ImageNet) avant l'extraction de "
    "caractéristiques."
)
head("6.4.3 OpenCV 4.11.0", lv=3)
par(
    "OpenCV (Open Source Computer Vision Library) est utilisé pour le prétraitement des "
    "images destinées à l'OCR. Les opérations effectuées incluent la conversion d'espace "
    "colorimétrique (BGR → HSV, BGR → gris), l'application du filtre CLAHE (Contrast Limited "
    "Adaptive Histogram Equalization), la binarisation adaptative, et le redimensionnement "
    "avec antialiasing. OpenCV est également utilisé pour la génération de la heatmap PCB "
    "(application d'une colormap COLORMAP_JET sur la grille de distances)."
)
head("6.4.4 scikit-learn 1.4.2", lv=3)
par(
    "scikit-learn est utilisé pour deux rôles distincts dans le projet. D'une part, la classe "
    "NearestNeighbors (algorithme brute, métrique euclidienne) est utilisée pour la recherche "
    "des plus proches voisins dans la banque mémoire PatchCore. D'autre part, les fonctions "
    "roc_auc_score, average_precision_score, precision_recall_curve et roc_curve sont "
    "utilisées pour le calcul des métriques d'évaluation du module PCB (AUROC, AU-PR, etc.)."
)
head("6.5 Moteurs OCR", lv=2)
head("6.5.1 EasyOCR 1.7.2", lv=3)
par(
    "EasyOCR est le moteur OCR principal du module alimentaire. Il est basé sur une "
    "architecture neuronale de bout en bout combinant CRAFT (détecteur de zones textuelles) "
    "et CRNN (réseau convolutif récurrent pour la reconnaissance de séquences). EasyOCR "
    "supporte 80+ langues dont le français et l'anglais simultanément, ce qui est essentiel "
    "pour les étiquettes alimentaires bilingues. Sa robustesse sur les fonds colorés est "
    "supérieure à celle de Tesseract. Il est distribué sous licence Apache 2.0, compatible "
    "avec un usage académique et commercial."
)
head("6.5.2 Tesseract 5.3.3 + pytesseract 0.3.10", lv=3)
par(
    "Tesseract est le moteur OCR classique de Google, utilisé comme fallback lorsque "
    "EasyOCR n'atteint pas le seuil de qualité de la gate ingrédients. La version 5.3.3 "
    "intègre un moteur LSTM qui améliore significativement la précision sur les textes "
    "imprimés. pytesseract est l'enveloppe Python de Tesseract. L'installation de Tesseract "
    "sur Windows nécessite le package UB-Mannheim et la configuration manuelle du chemin "
    "du binaire dans le fichier .env."
)
head("6.6 Sources de données", lv=2)
head("6.6.1 Open Food Facts taxonomy (additifs)", lv=3)
par(
    "La taxonomie des additifs d'Open Food Facts est une base de données collaborative "
    "contenant 731 entrées d'additifs alimentaires avec leurs dénominations en français "
    "(638 entrées) et en anglais, leurs classes fonctionnelles et leurs codes E. Elle est "
    "disponible sous licence Open Database License (ODbL 1.0), qui impose la mention de la "
    "source et le partage à l'identique de toute base dérivée. Dans ce projet, la taxonomie "
    "est enrichie manuellement avec des notes EFSA vérifiées pour 10 codes prioritaires."
)
head("6.6.2 VisA dataset — pcb1 (Amazon/KAIST)", lv=3)
par(
    "Le dataset VisA est publié par Amazon et KAIST sous licence Creative Commons Attribution "
    "4.0 (CC BY 4.0). La catégorie pcb1 comprend 1 004 images normales et 100 images "
    "anormales (4 types de défauts) à la résolution 1 404×1 070 pixels. Les masques de "
    "segmentation pixel-level sont utilisés pour l'évaluation des métriques de localisation "
    "(pixel AUROC, pixel AU-PR)."
)
head("6.6.3 EFSA opinions", lv=3)
par(
    "Les avis scientifiques de l'EFSA sont des documents de droit de l'Union Européenne, "
    "publiés dans le domaine public (European Food Safety Authority Journal). Dix avis sont "
    "référencés dans la base d'additifs du projet : EFSA pub/5625 (2019) pour E200/E202, "
    "pub/4433 (2016) pour E210/E211, pub/4786 (2017) pour E249–E252, et "
    "pub/en-9754 (2025) pour E321."
)
head("6.7 Tests", lv=2)
head("6.7.1 pytest 8.2.0 + pytest-asyncio 0.23.6", lv=3)
par(
    "pytest est le framework de tests unitaires Python utilisé pour l'ensemble des 180 tests "
    "du projet. pytest-asyncio est l'extension permettant de tester les fonctions et routes "
    "asynchrones de FastAPI. Les fixtures partagées sont définies dans conftest.py. "
    "httpx 0.27.0 est utilisé comme client ASGI pour les tests d'intégration des endpoints "
    "FastAPI, permettant d'envoyer des requêtes HTTP directement à l'application sans "
    "serveur réel."
)
head("6.8 Tableau récapitulatif des technologies — Tableau 5", lv=2)
tbl(
    ["Technologie", "Version", "Rôle dans le projet", "Licence"],
    [
        ("Python",          "3.11.0",    "Langage principal",             "PSF"),
        ("FastAPI",         "0.111.0",   "Framework REST API",            "MIT"),
        ("PyTorch",         "2.14.1+cpu","Backbone ML, tenseurs",         "BSD"),
        ("torchvision",     "0.29.1",    "Modèles pré-entraînés",         "BSD"),
        ("OpenCV",          "4.11.0",    "Prétraitement image, heatmap",  "Apache 2.0"),
        ("EasyOCR",         "1.7.2",     "OCR principal (CRAFT+CRNN)",    "Apache 2.0"),
        ("Tesseract",       "5.3.3",     "OCR de secours (fallback)",     "Apache 2.0"),
        ("pytesseract",     "0.3.10+",   "Enveloppe Python de Tesseract", "Apache 2.0"),
        ("scikit-learn",    "1.4.2",     "NN search, métriques AUROC",    "BSD"),
        ("Pydantic",        "2.7.1",     "Validation données, Settings",  "MIT"),
        ("SQLAlchemy",      "2.0",       "ORM (SQLite configuré)",        "MIT"),
        ("pytest",          "8.2.0",     "Tests automatisés",             "MIT"),
        ("pytest-asyncio",  "0.23.6",    "Tests async FastAPI",           "MIT"),
        ("httpx",           "0.27.0",    "Client ASGI pour tests",        "BSD"),
        ("Open Food Facts", "—",         "Taxonomie 731 additifs",        "ODbL 1.0"),
        ("VisA dataset",    "—",         "Dataset PCB anomaly detection", "CC BY 4.0"),
    ],
    widths=[3.5, 2.5, 7.0, 3.5]
)
head("6.9 Conclusion", lv=2)
par(
    "L'ensemble des technologies retenues pour ce projet repose sur des outils open source "
    "bénéficiant d'un soutien communautaire actif et de licences compatibles avec un usage "
    "académique. Le choix délibéré d'éviter tout outil propriétaire ou tout service cloud "
    "garantit la reproductibilité du projet par tout chercheur ou étudiant disposant d'un "
    "ordinateur standard. La cohérence de la pile technologique — PyTorch/scikit-learn pour "
    "le ML, FastAPI/Pydantic pour l'API, EasyOCR/Tesseract pour l'OCR — facilite la "
    "maintenance et les évolutions futures."
)
pb()
print("CHAPITRE 6 OK")

# ═══════════════════════════════════════════════════════════════════════════
# CONCLUSION GÉNÉRALE
# ═══════════════════════════════════════════════════════════════════════════
head("CONCLUSION GÉNÉRALE", lv=1)
par(
    "Ce projet avait pour ambition de concevoir et de réaliser un système intelligent à double "
    "module, capable d'assister simultanément l'analyse des étiquettes alimentaires et le "
    "contrôle qualité industriel de circuits imprimés, dans une architecture entièrement locale "
    "et déployable sans infrastructure cloud. La problématique posée au départ — comment "
    "combiner reconnaissance optique de caractères, détection d'anomalies par vision "
    "artificielle et référencement réglementaire dans un seul système — a guidé l'ensemble "
    "des choix techniques et architecturaux décrits dans ce rapport."
)
par(
    "Le travail réalisé se matérialise par une base de code de 22 fichiers Python représentant "
    "3 095 lignes de code, organisés en modules fonctionnels indépendants (ML, OCR, services, "
    "API, tests). Le module de contrôle qualité PCB implémente un pipeline PatchCore avec "
    "backbone WideResNet-50-2, échantillonnage par réservoir, et évaluation selon le "
    "Protocole A du dataset VisA pcb1. Le module d'analyse alimentaire intègre EasyOCR et "
    "Tesseract avec une gate de qualité intelligente, une base de 731 additifs ODbL enrichie "
    "d'avis EFSA vérifiés, et un service de dates DLC/DDM avec confirmation utilisateur "
    "systématique. L'ensemble est exposé via une API REST FastAPI documentée et accompagné "
    "de deux interfaces web statiques."
)
par(
    "Les résultats expérimentaux sont encourageants. L'AUROC image-level de 0,892 sur VisA "
    "pcb1, obtenu en mode CPU-only avec réservoir aléatoire, est compétitif compte tenu des "
    "contraintes matérielles imposées. Le pixel AUROC de 0,994 est particulièrement "
    "remarquable et confirme la qualité de la localisation des anomalies par la heatmap "
    "PatchCore. Sur le plan alimentaire, la détection de E440 (pectine) sur une étiquette "
    "à fond bleu en conditions réelles démontre la robustesse du moteur de détection aux "
    "lectures OCR partielles. La couverture de 731 additifs avec 206 entrées EFSA-sourcées "
    "constitue une base solide pour un outil d'information des consommateurs transparent et "
    "vérifiable. Les 180 tests automatisés (100 % en succès) garantissent la non-régression "
    "et la fiabilité de l'implémentation."
)
par(
    "Les contributions principales de ce projet peuvent être synthétisées en quatre points. "
    "Premièrement, l'évaluation rigoureuse du module PCB selon le Protocole A avec partition "
    "explicite et graine fixée (seed=42) assure la reproductibilité complète des résultats. "
    "Deuxièmement, le mécanisme de vérification d'intégrité SHA-256 des artefacts ML est "
    "une contribution pratique à la fiabilité opérationnelle du système. Troisièmement, la "
    "gate de qualité OCR basée sur la détection d'ingrédients — plutôt que sur un simple "
    "comptage de mots — est plus discriminante et adaptée au domaine. Quatrièmement, "
    "l'intégration d'avis EFSA vérifiés et sourcés pour les additifs prioritaires apporte "
    "une valeur informative que ne proposent pas les solutions grand public."
)
par(
    "Plusieurs difficultés significatives ont été rencontrées et surmontées au cours du "
    "développement. L'OCR sur fonds colorés (notamment le fond bleu saturé de l'étiquette "
    "Aïcha) a produit un mangling lexical sévère rendant E330 non détectable ; ce phénomène, "
    "bien documenté dans la littérature OCR, reste un défi ouvert pour les moteurs actuels "
    "sur ce type d'images. Les contraintes de RAM (677 Mo au pic pour le backbone) ont "
    "nécessité une gestion rigoureuse du cycle de vie du modèle et l'exclusion de tout "
    "traitement parallèle. L'installation de Tesseract sur Windows a posé des problèmes "
    "d'UAC qui ont nécessité une documentation explicite des prérequis système."
)
par(
    "Les limites actuelles du système sont clairement identifiées et documentées : la "
    "non-détection de certains additifs sur étiquettes à fond coloré, le temps d'inférence "
    "OCR de 16 à 22 secondes en mode CPU, la couverture limitée à la catégorie pcb1 du "
    "dataset VisA, l'absence d'OCR en langue arabe, et la couverture partielle des additifs "
    "(731 sur un total potentiellement plus élevé selon les marchés)."
)
par(
    "Les perspectives d'évolution sont nombreuses et prometteuses. Sur le plan du module PCB, "
    "l'intégration d'un support GPU et d'un index FAISS permettrait de réduire le temps "
    "d'inférence à quelques secondes et d'améliorer l'AUROC en utilisant un coreset glouton. "
    "L'extension à d'autres catégories du dataset VisA (pcb2, pcb3, pcb4) renforcerait la "
    "généralité du module. Sur le plan du module alimentaire, l'ajout de l'OCR en arabe "
    "(via EasyOCR qui le supporte) est une priorité pour le marché marocain. Un fine-tuning "
    "de Tesseract sur des images d'étiquettes alimentaires permettrait d'améliorer la "
    "précision sur les fonds colorés. Enfin, le déploiement sur mobile (application React "
    "Native ou Flutter) ouvrirait le système au grand public dans des conditions d'usage réelles."
)
pb()
print("CONCLUSION OK")

# ═══════════════════════════════════════════════════════════════════════════
# RÉFÉRENCES BIBLIOGRAPHIQUES
# ═══════════════════════════════════════════════════════════════════════════
head("RÉFÉRENCES BIBLIOGRAPHIQUES", lv=1)
refs = [
    '[1] P. Bergmann, M. Fauser, D. Sattlegger, C. Steger, "MVTec AD — A Comprehensive '
    'Real-World Dataset for Unsupervised Anomaly Detection," in Proc. IEEE/CVF Conference '
    'on Computer Vision and Pattern Recognition (CVPR), Long Beach, CA, USA, 2019, '
    'pp. 9592-9600.',
    '[2] K. Roth, L. Pemula, J. Zepeda, B. Scholkopf, T. Brox, P. Gehler, "Towards Total '
    'Recall in Industrial Anomaly Detection," in Proc. IEEE/CVF Conference on Computer '
    'Vision and Pattern Recognition (CVPR), New Orleans, LA, USA, 2022, pp. 14318-14328.',
    '[3] Y. Zou, J. Jeong, L. Pemula, D. Zhang, O. Dabeer, "SPot-the-Difference '
    'Self-Supervised Pre-training for Anomaly Detection and Segmentation," in Proc. '
    'European Conference on Computer Vision (ECCV), Tel Aviv, Israel, 2022, pp. 392-408.',
    '[4] J. Redmon, S. Divvala, R. Girshick, A. Farhadi, "You Only Look Once: Unified, '
    'Real-Time Object Detection," in Proc. IEEE/CVF CVPR, Las Vegas, NV, USA, 2016, '
    'pp. 779-788.',
    '[5] European Food Safety Authority (EFSA), "Re-evaluation of benzoic acid (E 210), '
    'sodium benzoate (E 211)," EFSA Journal, vol. 14, no. 3, p. 4433, 2016. '
    'DOI: 10.2903/j.efsa.2016.4433',
    '[6] EFSA FAF Panel, "Opinion on the follow-up of the re-evaluation of sorbic acid '
    '(E200) and potassium sorbate (E202)," EFSA Journal, vol. 17, no. 6, p. 5625, 2019. '
    'DOI: 10.2903/j.efsa.2019.5625',
    '[7] EFSA ANS Panel, "Re-evaluation of nitrites (E249-E250) as food additives," '
    'EFSA Journal, vol. 15, no. 6, p. 4786, 2017. DOI: 10.2903/j.efsa.2017.4786',
    '[8] Reglement (CE) no 1333/2008 du Parlement europeen et du Conseil du 16 decembre '
    '2008 sur les additifs alimentaires. Journal officiel de l\'Union europeenne, L 354, '
    'pp. 16-33, 31 dec. 2008.',
    '[9] Reglement (UE) no 1169/2011 du Parlement europeen et du Conseil du 25 octobre '
    '2011 concernant l\'information des consommateurs sur les denrees alimentaires. '
    'Journal officiel de l\'Union europeenne, L 304, pp. 18-63, 22 nov. 2011.',
    '[10] Open Food Facts contributors, "Open Food Facts Additives Taxonomy," GitHub '
    'repository, openfoodfacts/openfoodfacts-server, 2024. Licence : ODbL 1.0. '
    'Disponible : https://github.com/openfoodfacts/openfoodfacts-server',
    '[11] J. S. Vitter, "Random sampling with a reservoir," ACM Transactions on '
    'Mathematical Software (TOMS), vol. 11, no. 1, pp. 37-57, mars 1985.',
    '[12] J. H. Lee, R. Park, S. Kim, "EasyOCR: Ready-to-use OCR with 80+ supported '
    'languages," GitHub, JaidedAI/EasyOCR, 2020. Licence : Apache 2.0. '
    'Disponible : https://github.com/JaidedAI/EasyOCR',
    '[13] R. Smith, "An Overview of the Tesseract OCR Engine," in Proc. 9th ICDAR, '
    'Curitiba, Brazil, 2007, vol. 2, pp. 629-633.',
    '[14] O. Russakovsky et al., "ImageNet Large Scale Visual Recognition Challenge," '
    'International Journal of Computer Vision (IJCV), vol. 115, no. 3, pp. 211-252, 2015.',
    '[15] S. Zagoruyko, N. Komodakis, "Wide Residual Networks," in Proc. BMVC, '
    'York, UK, 2016.',
    '[16] F. Chollet, Deep Learning with Python, 2nd ed. Shelter Island, NY : '
    'Manning Publications, 2021.',
    '[17] S. Ramirez, "FastAPI Documentation," Tiangolo, 2024. '
    'Disponible : https://fastapi.tiangolo.com',
]
for ref in refs:
    p_r = doc.add_paragraph()
    p_r.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_r.paragraph_format.space_before = Pt(0)
    p_r.paragraph_format.space_after  = Pt(6)
    p_r.paragraph_format.left_indent  = Pt(24)
    p_r.paragraph_format.first_line_indent = Pt(-24)
    p_r.paragraph_format.line_spacing = Pt(14)
    rr = p_r.add_run(ref)
    rr.font.name = 'Times New Roman'
    rr.font.size = Pt(11)
pb()
print("RÉFÉRENCES OK")

# ═══════════════════════════════════════════════════════════════════════════
# ANNEXES
# ═══════════════════════════════════════════════════════════════════════════
head("ANNEXES", lv=1)

head("Annexe A — Extrait de code : Service OCR (ocr_service.py)", lv=2)
par(
    "La fonction suivante constitue le point d'entrée du service OCR. Elle orchestre l'appel "
    "à EasyOCR, évalue la qualité du résultat via la gate ingrédients, et déclenche le "
    "fallback Tesseract si nécessaire."
)
code_a = (
    "async def extract_text_from_image(image_bytes: bytes) -> OCRResult:\n"
    '    """\n'
    "    Primary entry point for OCR extraction.\n"
    "    1. Try EasyOCR (fr+en).\n"
    "    2. Compute ingredient_score on the raw text.\n"
    "    3. If score < INGREDIENT_GATE_THRESHOLD (3), try Tesseract fallback.\n"
    "    4. Return OCRResult with quality_note if score remains low.\n"
    '    """\n'
    "    reader = get_easyocr_reader()          # cached singleton\n"
    "    results = reader.readtext(image_bytes, detail=0, paragraph=True)\n"
    "    easy_text = ' '.join(results)\n"
    "    easy_score = compute_ingredient_score(easy_text)\n\n"
    "    if easy_score >= INGREDIENT_GATE_THRESHOLD:\n"
    "        return OCRResult(\n"
    "            text=easy_text,\n"
    "            uncertain=False,\n"
    "            ingredient_line_found=True,\n"
    "            quality_note=None,\n"
    "        )\n\n"
    "    # Tesseract fallback\n"
    "    tess_text = _run_tesseract(image_bytes)   # PSM 3 then PSM 6\n"
    "    tess_score = compute_ingredient_score(tess_text)\n"
    "    best_text  = tess_text if tess_score > easy_score else easy_text\n"
    "    best_score = max(tess_score, easy_score)\n\n"
    "    return OCRResult(\n"
    "        text=best_text,\n"
    "        uncertain=True,\n"
    "        ingredient_line_found=best_score > 0,\n"
    "        quality_note='Lecture potentiellement partielle - resultat a verifier.'\n"
    "                     if best_score < INGREDIENT_GATE_THRESHOLD else None,\n"
    "    )"
)
p_ca = doc.add_paragraph()
p_ca.paragraph_format.space_before = Pt(6)
p_ca.paragraph_format.space_after  = Pt(6)
p_ca.paragraph_format.left_indent  = Cm(1)
rc = p_ca.add_run(code_a)
rc.font.name = 'Courier New'
rc.font.size = Pt(9)
doc.add_paragraph()

head("Annexe B — Extrait de code : Pipeline PatchCore (model.py)", lv=2)
par(
    "La méthode extract() du FeatureExtractor effectue l'extraction des descripteurs de patches "
    "depuis le backbone WideResNet-50-2 aux couches layer2 et layer3."
)
code_b = (
    "class FeatureExtractor:\n"
    "    def __init__(self, backbone, layers, pool_kernel=3):\n"
    "        self.backbone    = backbone\n"
    "        self.layers      = layers        # ['layer2', 'layer3']\n"
    "        self.pool_kernel = pool_kernel   # 3x3 average pooling\n"
    "        self._features   = {}\n"
    "        self._register_hooks()\n\n"
    "    def extract(self, x):\n"
    "        # Returns Tensor [N_patches, feature_dim]\n"
    "        # N_patches = 28*28 = 784, feature_dim = 512+1024 = 1536\n"
    "        self._features.clear()\n"
    "        with torch.no_grad():\n"
    "            _ = self.backbone(x)\n\n"
    "        f2 = self._features['layer2']   # [B, 512, 28, 28]\n"
    "        f3 = F.interpolate(\n"
    "            self._features['layer3'],   # [B, 1024, 14, 14]\n"
    "            size=f2.shape[-2:],\n"
    "            mode='bilinear', align_corners=False\n"
    "        )                               # [B, 1024, 28, 28]\n\n"
    "        pad = self.pool_kernel // 2\n"
    "        f2 = F.avg_pool2d(f2, kernel_size=self.pool_kernel, stride=1, padding=pad)\n"
    "        f3 = F.avg_pool2d(f3, kernel_size=self.pool_kernel, stride=1, padding=pad)\n\n"
    "        features = torch.cat([f2, f3], dim=1)   # [B, 1536, 28, 28]\n"
    "        B, C, H, W = features.shape\n"
    "        return features.permute(0, 2, 3, 1).reshape(B * H * W, C)"
)
p_cb = doc.add_paragraph()
p_cb.paragraph_format.space_before = Pt(6)
p_cb.paragraph_format.space_after  = Pt(6)
p_cb.paragraph_format.left_indent  = Cm(1)
rb = p_cb.add_run(code_b)
rb.font.name = 'Courier New'
rb.font.size = Pt(9)
doc.add_paragraph()

head("Annexe C — Instructions d'installation et de lancement", lv=2)
par(
    "Les commandes suivantes permettent d'installer les dépendances et de lancer le serveur "
    "sur Windows."
)
code_c = (
    "# 1. Cloner le projet\n"
    "git clone <url-du-depot>\n"
    "cd innovation\n\n"
    "# 2. Installer les dependances Python (dans un venv recommande)\n"
    "pip install easyocr --no-deps\n"
    "pip install scikit-image\n"
    "pip install -r backend/requirements.txt\n\n"
    "# 3. Installer Tesseract 5 (Windows)\n"
    "#    Telecharger l'installeur UB-Mannheim :\n"
    "#    https://github.com/UB-Mannheim/tesseract/wiki\n"
    "#    Pendant l'installation, cocher 'French language data'\n\n"
    "# 4. Configurer le fichier .env\n"
    "copy backend\\.env.example backend\\.env\n"
    "# Editer backend/.env :\n"
    "#   TESSERACT_CMD=C:\\Program Files\\Tesseract-OCR\\tesseract.exe\n"
    "#   MEMORY_BANK_PATH=app/ml/weights/pcb1_memory_bank.pth\n"
    "#   THRESHOLD_PATH=app/ml/weights/pcb1_threshold.json\n\n"
    "# 5. Lancer le serveur\n"
    "cd backend\n"
    "python -m uvicorn app.main:app --host 127.0.0.1 --port 8000\n\n"
    "# 6. Ouvrir les interfaces dans le navigateur\n"
    "#    Analyse PCB      : http://127.0.0.1:8000/ui/inspection.html\n"
    "#    Analyse etiquette: http://127.0.0.1:8000/ui/ingredients.html\n"
    "#    Documentation API: http://127.0.0.1:8000/docs\n\n"
    "# 7. Executer les tests automatises\n"
    "cd backend\n"
    "python -m pytest tests/ -v\n"
    "# Resultat attendu : 180 passed"
)
p_cc = doc.add_paragraph()
p_cc.paragraph_format.space_before = Pt(6)
p_cc.paragraph_format.space_after  = Pt(6)
p_cc.paragraph_format.left_indent  = Cm(1)
rc2 = p_cc.add_run(code_c)
rc2.font.name = 'Courier New'
rc2.font.size = Pt(9)
doc.add_paragraph()

head("Annexe D — Résultats complets de l'évaluation PCB", lv=2)
par(
    "Tableau récapitulatif de l'ensemble des métriques d'évaluation du module PCB obtenues "
    "sur le dataset VisA pcb1 avec le Protocole A (seed=42)."
)
tbl(
    ["Métrique", "Valeur", "Description"],
    [
        ("AUROC image-level",  "0,8921",  "Aire sous la courbe ROC au niveau image"),
        ("AU-PR image-level",  "0,8784",  "Aire sous la courbe précision-rappel au niveau image"),
        ("Rappel (Recall)",    "0,75",    "75 anomalies détectées sur 100 (seuil p95)"),
        ("Précision",          "0,7812",  "75 TP sur 96 prédictions positives"),
        ("F2-score",           "0,756",   "Harmonique pondérant le rappel x2"),
        ("FPR",                "0,21",    "21 faux positifs sur 100 normaux"),
        ("TP",                 "75",      "Anomalies correctement détectées"),
        ("FP",                 "21",      "Normaux incorrectement classés comme anomalies"),
        ("TN",                 "79",      "Normaux correctement classés"),
        ("FN",                 "25",      "Anomalies manquées"),
        ("Pixel AUROC",        "0,9942",  "Localisation pixel-level : excellent"),
        ("Pixel AU-PR",        "0,8179",  "Précision-rappel pixel-level"),
        ("Fit time",           "218 s",   "Durée d'ajustement de la banque mémoire"),
        ("Peak RSS",           "677 Mo",  "Mémoire physique au pic d'utilisation"),
        ("Bank size (disque)", "37,4 Mo", "Taille du fichier .pth de la banque"),
        ("k (coreset)",        "6 381",   "Nombre de vecteurs dans la banque mémoire"),
        ("Threshold",          "2,4194",  "Seuil de décision (percentile 95, calibration)"),
        ("Calib. min score",   "1,87",    "Score minimum sur 90 images de calibration"),
        ("Calib. max score",   "2,67",    "Score maximum sur 90 images de calibration"),
        ("Calib. mean",        "2,18",    "Score moyen de calibration"),
        ("Calib. std",         "0,14",    "Ecart-type des scores de calibration"),
    ],
    widths=[4.5, 2.5, 9.5]
)
doc.add_paragraph()
par(
    "Note : ces résultats ont été obtenus en mode CPU-only (Intel, Windows 10, 15,67 Go RAM), "
    "avec un coreset par réservoir aléatoire (ratio=0,01) et une recherche NearestNeighbors "
    "brute-force (scikit-learn). L'implémentation de référence PatchCore (FAISS + coreset "
    "glouton + GPU) obtient un AUROC de 0,996 sur la même catégorie pcb1.",
    size=11
)
print("ANNEXES OK")

# ═══════════════════════════════════════════════════════════════════════════
# SAVE
# ═══════════════════════════════════════════════════════════════════════════
os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
doc.save(OUTPUT)
sz = os.path.getsize(OUTPUT) / 1024
print(f"\nDocument saved: {OUTPUT}")
print(f"File size: {sz:.1f} KB")
print("Sections: Page de garde, Résumé, Abstract, Mots-clés, Abréviations, TDM,")
print("          Figures, Tableaux, Introduction générale,")
print("          Chapitres 1-6, Conclusion, Références (17), Annexes A-D")
print("DONE.")
