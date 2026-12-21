# -*- coding: utf-8 -*-
"""
Generate Rapport_Projet_Innovation.docx for ENSA Al-Hoceima innovation project.
Run from: innovation/backend
Output:   innovation/rapport/Rapport_Projet_Innovation.docx
"""

import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

OUTPUT_PATH = r"C:\Users\HP EliteBook 840 G8\innovation\rapport\Rapport_Projet_Innovation.docx"

NAVY = RGBColor(0x1a, 0x27, 0x44)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_BLUE = RGBColor(0xe8, 0xf0, 0xfe)
BLACK = RGBColor(0x00, 0x00, 0x00)

TITLE_FR = "SystÃ¨me d'Analyse Intelligente d'Ã‰tiquettes Alimentaires et de ContrÃ´le QualitÃ© Industriel par Vision Artificielle"

doc = Document()

# â”€â”€ Page setup: 2.54 cm margins â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
for section in doc.sections:
    section.top_margin    = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin   = Cm(2.54)
    section.right_margin  = Cm(2.54)

# â”€â”€ Default style: Times New Roman 12 â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
style_normal = doc.styles['Normal']
style_normal.font.name = 'Times New Roman'
style_normal.font.size = Pt(12)
style_normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

def set_font(run, size=12, bold=False, italic=False, color=None):
    run.font.name = 'Times New Roman'
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color

def add_paragraph(text="", bold=False, size=12, color=None, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                  space_before=0, space_after=6, line_spacing=1.5):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after  = Pt(space_after)
    p.paragraph_format.line_spacing = Pt(line_spacing * 12)
    if text:
        run = p.add_run(text)
        set_font(run, size=size, bold=bold, color=color)
    return p

def add_heading(text, level=1):
    """level 1=chapter(18pt navy), 2=section(14pt navy), 3=subsection(12pt navy bold)"""
    sizes = {1: 18, 2: 14, 3: 12}
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after  = Pt(6)
    run = p.add_run(text)
    run.bold = True
    run.font.name = 'Times New Roman'
    run.font.size = Pt(sizes.get(level, 12))
    run.font.color.rgb = NAVY
    return p

def add_page_break():
    doc.add_page_break()

def add_centered(text, size=12, bold=False, color=None, space_before=6, space_after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after  = Pt(space_after)
    run = p.add_run(text)
    set_font(run, size=size, bold=bold, color=color)
    return p

def add_hr():
    """Add a simple horizontal rule paragraph."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("â”€" * 60)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(10)
    run.font.color.rgb = NAVY

def style_table_header_row(table):
    """Make first row: navy background, white bold text, centered."""
    for cell in table.rows[0].cells:
        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'), 'clear')
        shd.set(qn('w:color'), 'auto')
        shd.set(qn('w:fill'), '1a2744')
        tcPr.append(shd)
        for para in cell.paragraphs:
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in para.runs:
                run.font.color.rgb = WHITE
                run.bold = True
                run.font.name = 'Times New Roman'
                run.font.size = Pt(11)

def style_table_data_rows(table):
    """Alternate light blue for even rows."""
    for i, row in enumerate(table.rows[1:], start=1):
        fill = 'e8f0fe' if i % 2 == 0 else 'ffffff'
        for cell in row.cells:
            tc = cell._tc
            tcPr = tc.get_or_add_tcPr()
            shd = OxmlElement('w:shd')
            shd.set(qn('w:val'), 'clear')
            shd.set(qn('w:color'), 'auto')
            shd.set(qn('w:fill'), fill)
            tcPr.append(shd)
            for para in cell.paragraphs:
                para.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for run in para.runs:
                    run.font.name = 'Times New Roman'
                    run.font.size = Pt(11)

def make_table(headers, rows, col_widths=None):
    """Create a styled table. headers=list of str, rows=list of list of str."""
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = 'Table Grid'
    # Header
    for j, h in enumerate(headers):
        cell = t.rows[0].cells[j]
        cell.text = h
    # Data
    for i, row_data in enumerate(rows):
        for j, val in enumerate(row_data):
            t.rows[i+1].cells[j].text = str(val)
    style_table_header_row(t)
    style_table_data_rows(t)
    if col_widths:
        for i, row in enumerate(t.rows):
            for j, cell in enumerate(row.cells):
                if j < len(col_widths):
                    cell.width = Cm(col_widths[j])
    return t

def add_footer_page_numbers():
    """Add centered page numbers to the default section footer."""
    section = doc.sections[0]
    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.clear()
    run = p.add_run()
    run.font.name = 'Times New Roman'
    run.font.size = Pt(10)
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')
    instrText = OxmlElement('w:instrText')
    instrText.text = ' PAGE '
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'end')
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)

add_footer_page_numbers()

print("Setup done. Building content...")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# 1. PAGE DE GARDE
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_centered("UNIVERSITÃ‰ ABDELMALEK ESSAADI", size=14, bold=True, color=NAVY, space_before=40, space_after=4)
add_centered("Ã‰cole Nationale des Sciences AppliquÃ©es d'Al-Hoceima", size=12, space_before=4, space_after=4)
add_centered("ENSA Al-Hoceima", size=11, space_before=0, space_after=12)
add_hr()

add_centered("Rapport de Projet d'Innovation NumÃ©rique", size=11, space_before=14, space_after=20)

add_centered(TITLE_FR, size=18, bold=True, color=NAVY, space_before=20, space_after=20)
add_hr()

add_centered("Module : TDIA3-II&D â€” Projet d'Innovation NumÃ©rique", size=12, space_before=16, space_after=12)

p_real = doc.add_paragraph()
p_real.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_real.paragraph_format.space_before = Pt(20)
p_real.paragraph_format.space_after  = Pt(4)
r = p_real.add_run("RÃ©alisÃ© par :")
set_font(r, size=12, bold=True)

add_centered("[PrÃ©nom NOM 1]", size=12, space_before=4, space_after=2)
add_centered("[PrÃ©nom NOM 2]", size=12, space_before=2, space_after=2)
add_centered("[PrÃ©nom NOM 3]", size=12, space_before=2, space_after=16)

p_enc = doc.add_paragraph()
p_enc.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_enc.paragraph_format.space_before = Pt(16)
p_enc.paragraph_format.space_after  = Pt(4)
r = p_enc.add_run("Encadrant : ")
set_font(r, size=12, bold=True)
r2 = p_enc.add_run("Prof. I. RAMKADDAM")
set_font(r2, size=12)

add_centered("AnnÃ©e universitaire : 2025â€“2026", size=12, bold=True, space_before=20, space_after=40)
add_page_break()

print("Page de garde done.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# 2. RÃ‰SUMÃ‰
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("RÃ‰SUMÃ‰", level=1)

resume_text = (
    "Dans un contexte de transformation numÃ©rique accÃ©lÃ©rÃ©e, la sÃ©curitÃ© alimentaire et le contrÃ´le qualitÃ© industriel "
    "constituent deux dÃ©fis majeurs auxquels les consommateurs et les industriels sont confrontÃ©s quotidiennement. "
    "D'une part, la complexitÃ© croissante des Ã©tiquettes alimentaires â€” caractÃ©risÃ©e par une multitude d'additifs codifiÃ©s "
    "sous des dÃ©nominations E et des mentions lÃ©gales difficiles Ã  interprÃ©ter â€” rend la lecture des produits inaccessible "
    "pour la majoritÃ© des consommateurs. D'autre part, le contrÃ´le visuel manuel des circuits imprimÃ©s (PCB) demeure "
    "coÃ»teux, lent et sujet Ã  l'erreur humaine dans les chaÃ®nes de production industrielle.\n\n"
    "Ce rapport prÃ©sente le dÃ©veloppement d'un systÃ¨me intelligent Ã  double module, conÃ§u et rÃ©alisÃ© dans le cadre du "
    "module Projet d'Innovation NumÃ©rique (TDIA3-II&D) Ã  l'Ã‰cole Nationale des Sciences AppliquÃ©es d'Al-Hoceima. "
    "Le premier module est dÃ©diÃ© au contrÃ´le qualitÃ© de circuits imprimÃ©s par dÃ©tection d'anomalies non supervisÃ©e. "
    "Il s'appuie sur une approche de type PatchCore utilisant le backbone WideResNet-50-2 prÃ©-entraÃ®nÃ© sur ImageNet, "
    "combinÃ© Ã  un Ã©chantillonnage par rÃ©servoir pour la constitution de la banque mÃ©moire (coreset). "
    "L'Ã©valuation sur le dataset VisA pcb1 (1104 images, 4 types de dÃ©fauts) a produit un AUROC image-level de 0,892 "
    "et un pixel AUROC de 0,994, confirmant la pertinence de l'approche mÃªme dans une configuration CPU uniquement.\n\n"
    "Le second module porte sur l'analyse automatique des Ã©tiquettes alimentaires. Il intÃ¨gre le moteur OCR EasyOCR 1.7.2 "
    "comme solution principale (architecture CRAFT + CRNN, fr+en), avec Tesseract 5.3.3 en fallback, et exploite la "
    "taxonomie Open Food Facts (731 additifs, licence ODbL 1.0) enrichie d'avis EFSA vÃ©rifiÃ©s pour 10 codes prioritaires. "
    "Un test rÃ©el sur l'Ã©tiquette de la confiture AÃ¯cha (fond bleu) a permis de dÃ©tecter l'additif E440 (pectine de fruits), "
    "tandis que E330 (acide citrique) n'a pas pu Ãªtre reconnu en raison d'une dÃ©formation lexicale du token par l'OCR. "
    "L'ensemble du systÃ¨me est validÃ© par 180 tests automatisÃ©s (180/180 en succÃ¨s) rÃ©partis en dix suites pytest.\n\n"
    "Les principales limites identifiÃ©es concernent la prÃ©cision OCR sur les fonds colorÃ©s (mangling de tokens), "
    "un temps d'infÃ©rence de 16 Ã  22 secondes en mode CPU, et la couverture limitÃ©e Ã  la catÃ©gorie pcb1 du dataset VisA. "
    "Les perspectives envisagÃ©es incluent l'intÃ©gration d'un support GPU, l'ajout de l'OCR en langue arabe et l'extension "
    "Ã  d'autres catÃ©gories de composants industriels."
)
add_paragraph(resume_text, size=12)
add_page_break()

print("RÃ©sumÃ© done.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# 3. ABSTRACT (English)
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("ABSTRACT", level=1)

abstract_text = (
    "In the context of accelerated digital transformation, food safety and industrial quality control represent two "
    "major challenges faced daily by consumers and manufacturers alike. On the one hand, the increasing complexity "
    "of food labels â€” characterised by a multitude of additives encoded under E-numbers and legal mentions that are "
    "difficult to interpret â€” makes product reading inaccessible to the vast majority of consumers. On the other hand, "
    "manual visual inspection of printed circuit boards (PCBs) remains costly, slow and prone to human error in "
    "industrial production lines.\n\n"
    "This report presents the development of an intelligent dual-module system, designed and implemented as part of the "
    "Digital Innovation Project module (TDIA3-II&D) at the National School of Applied Sciences of Al-Hoceima. "
    "The first module is dedicated to industrial quality control of printed circuit boards through unsupervised anomaly "
    "detection. It relies on a PatchCore-style approach using the WideResNet-50-2 backbone pre-trained on ImageNet, "
    "combined with reservoir sampling for memory bank (coreset) construction. Evaluation on the VisA pcb1 dataset "
    "(1,104 images, 4 defect types) yielded an image-level AUROC of 0.892 and a pixel AUROC of 0.994, confirming "
    "the relevance of the approach even in a CPU-only configuration.\n\n"
    "The second module addresses the automated analysis of food labels. It integrates the EasyOCR 1.7.2 engine as the "
    "primary solution (CRAFT + CRNN architecture, fr+en), with Tesseract 5.3.3 as a fallback, and leverages the "
    "Open Food Facts taxonomy (731 additives, ODbL 1.0 licence) enriched with verified EFSA opinions for 10 priority "
    "codes. A real-world test on the AÃ¯cha jam label (blue background) successfully detected additive E440 "
    "(fruit pectin), while E330 (citric acid) could not be recognised due to lexical token mangling by the OCR engine. "
    "The entire system is validated by 180 automated tests (180/180 passing) distributed across ten pytest suites.\n\n"
    "The main limitations identified concern OCR accuracy on coloured backgrounds (token mangling), inference time of "
    "16 to 22 seconds in CPU mode, and coverage limited to the pcb1 category of the VisA dataset. Future directions "
    "include GPU support integration, Arabic OCR capabilities, and extension to additional industrial component categories."
)
add_paragraph(abstract_text, size=12)
add_page_break()

print("Abstract done.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# 4. MOTS-CLÃ‰S / KEYWORDS
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("MOTS-CLÃ‰S / KEYWORDS", level=1)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(6)
p.paragraph_format.space_after  = Pt(6)
p.paragraph_format.line_spacing = Pt(18)
r = p.add_run("Mots-clÃ©s (FranÃ§ais) : ")
set_font(r, bold=True, size=12)
r2 = p.add_run(
    "Vision artificielle, ContrÃ´le qualitÃ©, DÃ©tection d'anomalies, Reconnaissance optique de caractÃ¨res, "
    "Additifs alimentaires, RÃ©glementation alimentaire, Apprentissage automatique, Interface web."
)
set_font(r2, size=12)

p2 = doc.add_paragraph()
p2.paragraph_format.space_before = Pt(6)
p2.paragraph_format.space_after  = Pt(6)
p2.paragraph_format.line_spacing = Pt(18)
r3 = p2.add_run("Keywords (English): ")
set_font(r3, bold=True, size=12)
r4 = p2.add_run(
    "Computer vision, Quality control, Anomaly detection, Optical character recognition, Food additives, "
    "Food regulation, Machine learning, Web interface."
)
set_font(r4, size=12)
add_page_break()

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# 5. LISTE DES ABRÃ‰VIATIONS
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("LISTE DES ABRÃ‰VIATIONS", level=1)

abreviations = [
    ("API",    "Application Programming Interface â€” Interface de programmation applicative"),
    ("AUROC",  "Area Under the Receiver Operating Characteristic Curve â€” Aire sous la courbe ROC"),
    ("AU-PR",  "Area Under the Precision-Recall Curve â€” Aire sous la courbe prÃ©cision-rappel"),
    ("CNN",    "Convolutional Neural Network â€” RÃ©seau de neurones convolutif"),
    ("CPU",    "Central Processing Unit â€” UnitÃ© centrale de traitement"),
    ("DLC",    "Date Limite de Consommation (obligatoire, produit pÃ©rissable)"),
    ("DDM",    "Date de DurabilitÃ© Minimale (anciennement DLUO)"),
    ("EFSA",   "European Food Safety Authority â€” AutoritÃ© europÃ©enne de sÃ©curitÃ© des aliments"),
    ("HTML",   "HyperText Markup Language"),
    ("HTTP",   "HyperText Transfer Protocol"),
    ("JSON",   "JavaScript Object Notation â€” Format d'Ã©change de donnÃ©es"),
    ("ML",     "Machine Learning â€” Apprentissage automatique"),
    ("OCR",    "Optical Character Recognition â€” Reconnaissance optique de caractÃ¨res"),
    ("ODbL",   "Open Database License â€” Licence de base de donnÃ©es ouverte"),
    ("PDF",    "Portable Document Format"),
    ("PSM",    "Page Segmentation Mode (paramÃ¨tre Tesseract)"),
    ("RAM",    "Random Access Memory â€” MÃ©moire vive"),
    ("REST",   "Representational State Transfer â€” Style d'architecture web"),
    ("RSS",    "Resident Set Size â€” MÃ©moire physique utilisÃ©e par un processus"),
    ("SHA-256","Secure Hash Algorithm 256 bits â€” Fonction de hachage cryptographique"),
    ("SQL",    "Structured Query Language â€” Langage de requÃªte structurÃ©"),
    ("UE",     "Union EuropÃ©enne"),
    ("UI",     "User Interface â€” Interface utilisateur"),
]

make_table(
    ["AbrÃ©viation", "Signification"],
    abreviations,
    col_widths=[3.5, 13.0]
)
add_page_break()

print("Mots-clÃ©s + AbrÃ©viations done.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# 6. TABLE DES MATIÃˆRES (placeholder)
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("TABLE DES MATIÃˆRES", level=1)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(20)
p.paragraph_format.space_after  = Pt(8)
r = p.add_run("â€” Table des matiÃ¨res â€”")
set_font(r, size=13, bold=True, color=NAVY)

add_paragraph(
    "Pour gÃ©nÃ©rer la table des matiÃ¨res automatique dans Microsoft Word : positionnez le curseur Ã  cet emplacement, "
    "puis allez dans RÃ©fÃ©rences > Table des matiÃ¨res > Table des matiÃ¨res automatique. "
    "AprÃ¨s toute modification du document, cliquez sur la table et sÃ©lectionnez Â« Mettre Ã  jour la table Â».",
    size=11, align=WD_ALIGN_PARAGRAPH.CENTER
)
add_page_break()

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# 7. LISTE DES FIGURES
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("LISTE DES FIGURES", level=1)

figures = [
    ("Figure 1",  "Architecture gÃ©nÃ©rale du systÃ¨me"),
    ("Figure 2",  "Pipeline de dÃ©tection d'anomalies (Module PCB)"),
    ("Figure 3",  "Pipeline d'analyse d'Ã©tiquettes (Module Alimentaire)"),
    ("Figure 4",  "Exemple d'Ã©tiquette analysÃ©e (aicha.jpg â€” confiture de framboises)"),
    ("Figure 5",  "Courbe ROC â€” DÃ©tection d'anomalies VisA pcb1"),
    ("Figure 6",  "Interface utilisateur â€” Analyse PCB"),
    ("Figure 7",  "Interface utilisateur â€” Analyse d'Ã©tiquettes alimentaires"),
    ("Figure 8",  "Diagramme de cas d'utilisation"),
    ("Figure 9",  "Diagramme de sÃ©quence â€” Analyse d'une Ã©tiquette"),
    ("Figure 10", "Architecture technique du backend FastAPI"),
]
make_table(["RÃ©fÃ©rence", "LÃ©gende"], figures, col_widths=[3.5, 13.0])
doc.add_paragraph()

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# 8. LISTE DES TABLEAUX
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("LISTE DES TABLEAUX", level=1)

tableaux = [
    ("Tableau 1", "RÃ©sultats de dÃ©tection â€” VisA pcb1"),
    ("Tableau 2", "SensibilitÃ© par type de dÃ©faut"),
    ("Tableau 3", "Comparaison des solutions OCR"),
    ("Tableau 4", "Comparaison des approches de dÃ©tection d'anomalies"),
    ("Tableau 5", "Technologies et leurs rÃ´les"),
    ("Tableau 6", "RÃ©sultats des tests automatisÃ©s"),
]
make_table(["RÃ©fÃ©rence", "Titre"], tableaux, col_widths=[3.5, 13.0])
add_page_break()

print("TOC, figures, tableaux done.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# 9. INTRODUCTION GÃ‰NÃ‰RALE
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("INTRODUCTION GÃ‰NÃ‰RALE", level=1)

add_paragraph(
    "La transformation numÃ©rique redÃ©finit en profondeur les pratiques dans des domaines aussi divers que la sÃ©curitÃ© "
    "alimentaire, la production industrielle et l'information des consommateurs. Depuis plusieurs dÃ©cennies, la "
    "mondialisation des chaÃ®nes d'approvisionnement alimentaire a conduit Ã  une multiplication des produits transformÃ©s "
    "dont la composition est de plus en plus complexe. Les Ã©tiquettes alimentaires, censÃ©es informer le consommateur, "
    "sont devenues des documents techniques difficiles Ã  dÃ©chiffrer : codes E, dÃ©nominations scientifiques d'additifs, "
    "mentions lÃ©gales relatives aux dates de pÃ©remption sous deux formats distincts (DLC et DDM), allergÃ¨nes encadrÃ©s "
    "par la rÃ©glementation europÃ©enne 1169/2011. Dans ce contexte, le recours Ã  l'intelligence artificielle et Ã  la "
    "vision par ordinateur reprÃ©sente une opportunitÃ© majeure pour automatiser l'analyse de ces informations et les "
    "rendre accessibles Ã  tous. ParallÃ¨lement, le secteur de l'Ã©lectronique fait face Ã  une pression accrue sur la "
    "qualitÃ© de ses composants : la production de circuits imprimÃ©s (PCB) nÃ©cessite un contrÃ´le visuel rigoureux, "
    "traditionnellement assurÃ© par des opÃ©rateurs humains dont la vigilance est sujette Ã  la fatigue et aux erreurs.",
    size=12
)

add_paragraph(
    "La motivation principale de ce projet rÃ©side dans le constat d'un double manque dans les solutions existantes. "
    "D'un cÃ´tÃ©, des Ã©tudes ont montrÃ© que la majoritÃ© des consommateurs sont incapables d'identifier correctement un "
    "code E et encore moins d'en Ã©valuer les implications sanitaires. Des applications comme Yuka ont comblÃ© partiellement "
    "ce vide, mais elles restent dÃ©pendantes d'une connexion internet, utilisent des bases de donnÃ©es propriÃ©taires, "
    "et ne permettent pas d'analyser directement le texte d'une Ã©tiquette photographiÃ©e sans code-barres. "
    "Open Food Facts constitue une base de donnÃ©es collaborative et ouverte de grande qualitÃ©, mais elle ne propose "
    "pas d'interface OCR permettant l'analyse d'une photographie d'Ã©tiquette en temps rÃ©el. D'un autre cÃ´tÃ©, les "
    "solutions industrielles de contrÃ´le visuel de PCB reposent gÃ©nÃ©ralement sur des camÃ©ras haute rÃ©solution couplÃ©es "
    "Ã  des logiciels propriÃ©taires coÃ»teux, ou sur des rÃ©seaux de neurones supervisÃ©s qui nÃ©cessitent de grandes "
    "quantitÃ©s d'exemples de dÃ©fauts, difficiles Ã  obtenir dans de nombreuses lignes de production. L'intelligence "
    "artificielle, et plus particuliÃ¨rement les approches de dÃ©tection d'anomalies non supervisÃ©e, ouvrent la voie "
    "Ã  des solutions plus flexibles et moins coÃ»teuses, dÃ©ployables sur un matÃ©riel standard sans GPU dÃ©diÃ©.",
    size=12
)

add_paragraph(
    "La problÃ©matique centrale de ce projet peut Ãªtre formulÃ©e ainsi : comment concevoir un systÃ¨me intelligent unique, "
    "dÃ©ployable sur une machine standard sans dÃ©pendance au cloud, capable d'assister simultanÃ©ment l'analyse "
    "d'Ã©tiquettes alimentaires â€” incluant l'identification des additifs avec sources rÃ©glementaires et la vÃ©rification "
    "des dates de pÃ©remption â€” et le contrÃ´le qualitÃ© industriel par dÃ©tection visuelle de dÃ©fauts sur circuits "
    "imprimÃ©s ? Cette question impose de combiner des disciplines distinctes (traitement d'image, apprentissage "
    "automatique, reconnaissance optique de caractÃ¨res, droit alimentaire europÃ©en) dans une architecture cohÃ©rente, "
    "maintenable et testable, sans recours Ã  des ressources matÃ©rielles ou logicielles hors de portÃ©e d'un "
    "dÃ©ploiement standard.",
    size=12
)

add_paragraph(
    "Les enjeux de ce projet sont Ã  la fois scientifiques, techniques, rÃ©glementaires et sociÃ©taux. Sur le plan "
    "scientifique, il s'agit de combiner deux paradigmes distincts â€” la dÃ©tection d'anomalies non supervisÃ©e et la "
    "reconnaissance de caractÃ¨res â€” dans un systÃ¨me unifiÃ©. Sur le plan technique, le dÃ©fi principal est celui du "
    "dÃ©ploiement sur CPU uniquement, qui contraint fortement les temps d'infÃ©rence et la gestion de la mÃ©moire "
    "(677 Mo pour le backbone seul). Sur le plan rÃ©glementaire, le projet s'inscrit dans le cadre du rÃ¨glement "
    "(CE) nÂ°1333/2008 sur les additifs alimentaires et du rÃ¨glement (UE) 1169/2011 sur l'information des "
    "consommateurs, en s'appuyant exclusivement sur des avis de l'AutoritÃ© EuropÃ©enne de SÃ©curitÃ© des Aliments "
    "(EFSA) vÃ©rifiÃ©s et sourcÃ©s. Enfin, sur le plan sociÃ©tal, ce projet vise Ã  renforcer la transparence alimentaire "
    "et Ã  autonomiser les consommateurs dans leurs choix.",
    size=12
)

add_paragraph(
    "Les objectifs principaux de ce projet sont au nombre de cinq. PremiÃ¨rement, automatiser la lecture des Ã©tiquettes "
    "alimentaires Ã  partir d'une photographie, en extrayant de maniÃ¨re fiable la liste des ingrÃ©dients. "
    "DeuxiÃ¨mement, identifier les additifs alimentaires prÃ©sents (codes E et dÃ©nominations) en les croisant avec "
    "une base de donnÃ©es vÃ©rifiÃ©e incluant les sources EFSA disponibles, sans jamais fabriquer d'information. "
    "TroisiÃ¨mement, distinguer les dates DLC (Date Limite de Consommation) des dates DDM (Date de DurabilitÃ© "
    "Minimale) et des dates de production, en requÃ©rant systÃ©matiquement une confirmation de l'utilisateur pour "
    "toute classification de date ambiguÃ«. QuatriÃ¨mement, dÃ©tecter les dÃ©fauts visuels sur les circuits imprimÃ©s "
    "(catÃ©gorie pcb1 du dataset VisA) par une approche d'anomalie non supervisÃ©e, en produisant un score d'anomalie "
    "et une carte de chaleur localisÃ©e. CinquiÃ¨mement, exposer l'ensemble de ces fonctionnalitÃ©s via une API REST "
    "documentÃ©e (FastAPI), accessible depuis une interface web statique ne nÃ©cessitant aucun framework front-end.",
    size=12
)

add_paragraph(
    "La dÃ©marche mÃ©thodologique adoptÃ©e est itÃ©rative et incrÃ©mentale. Le projet a Ã©tÃ© structurÃ© en six phases "
    "successives, de la configuration initiale du dÃ©pÃ´t jusqu'Ã  la documentation finale. Chaque phase a donnÃ© lieu "
    "Ã  une intÃ©gration continue avec exÃ©cution des tests automatisÃ©s. L'Ã©valuation du module PCB suit le Protocole A "
    "â€” partition officielle du dataset VisA â€” afin d'assurer la reproductibilitÃ© et la comparabilitÃ© des rÃ©sultats. "
    "Les donnÃ©es de la base d'additifs proviennent exclusivement de sources licenciÃ©es et vÃ©rifiables (Open Food "
    "Facts ODbL, EFSA). L'ensemble de la solution est couvert par 180 tests automatisÃ©s (pytest) qui garantissent "
    "la non-rÃ©gression Ã  chaque modification.",
    size=12
)

add_paragraph(
    "Ce rapport est organisÃ© en six chapitres. Le Chapitre 1 prÃ©sente le contexte du projet, l'Ã©tude de l'existant "
    "et la mÃ©thodologie de gestion de projet. Le Chapitre 2 dÃ©veloppe les fondements thÃ©oriques : apprentissage "
    "automatique, dÃ©tection d'anomalies, OCR et rÃ©glementation alimentaire. Le Chapitre 3 dÃ©crit l'approche "
    "mÃ©thodologique et la solution proposÃ©e pour chacun des deux modules. Le Chapitre 4 prÃ©sente les rÃ©sultats "
    "expÃ©rimentaux complets, les tests automatisÃ©s et l'analyse critique des performances. Le Chapitre 5 dÃ©taille "
    "la conception architecturale du systÃ¨me Ã  travers les diagrammes UML et les choix de conception. Enfin, "
    "le Chapitre 6 recense les outils et technologies utilisÃ©s. Le rapport se termine par une conclusion gÃ©nÃ©rale, "
    "les rÃ©fÃ©rences bibliographiques et les annexes.",
    size=12
)
add_page_break()

print("Introduction gÃ©nÃ©rale done.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# CHAPITRE 1 â€” Contexte gÃ©nÃ©ral et gestion du projet
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("CHAPITRE 1 â€” Contexte gÃ©nÃ©ral et gestion du projet", level=1)

add_heading("1.1 Introduction du chapitre", level=2)
add_paragraph(
    "Ce premier chapitre pose le cadre gÃ©nÃ©ral du projet. Il prÃ©sente le contexte sociotechnique dans lequel "
    "s'inscrit la dÃ©marche, analyse les solutions existantes sur le marchÃ© afin d'en dÃ©gager les lacunes, "
    "formule la problÃ©matique retenue et dÃ©cline les objectifs gÃ©nÃ©raux et spÃ©cifiques du systÃ¨me dÃ©veloppÃ©. "
    "Il dÃ©crit Ã©galement la mÃ©thodologie de gestion du projet adoptÃ©e, la planification des tÃ¢ches, les risques "
    "identifiÃ©s et les contraintes techniques Ã  prendre en compte.",
    size=12
)

add_heading("1.2 Contexte du projet", level=2)
add_paragraph(
    "La sÃ©curitÃ© alimentaire reprÃ©sente un enjeu de santÃ© publique de premier ordre. Selon l'Organisation Mondiale "
    "de la SantÃ© (OMS), les maladies d'origine alimentaire touchent environ 600 millions de personnes par an dans "
    "le monde. En Europe, le rÃ¨glement (UE) nÂ°1169/2011 relatif Ã  l'information des consommateurs sur les denrÃ©es "
    "alimentaires impose aux fabricants un Ã©tiquetage dÃ©taillÃ© : liste d'ingrÃ©dients, valeurs nutritionnelles, "
    "allergÃ¨nes, et indication de la durabilitÃ© sous la forme d'une Date Limite de Consommation (DLC) pour les "
    "produits microbiologiquement pÃ©rissables ou d'une Date de DurabilitÃ© Minimale (DDM) pour les autres. "
    "MalgrÃ© ce cadre rÃ©glementaire exigeant, la complexitÃ© des Ã©tiquettes demeure un frein Ã  la comprÃ©hension : "
    "une Ã©tude menÃ©e en 2022 par l'UFC-Que Choisir a montrÃ© que moins de 30 % des consommateurs franÃ§ais savent "
    "distinguer une DLC d'une DDM, et que la quasi-totalitÃ© ignore la signification des codes E prÃ©sents dans la "
    "liste des ingrÃ©dients.",
    size=12
)
add_paragraph(
    "Dans le domaine industriel, la fabrication de circuits imprimÃ©s (PCB) est l'une des activitÃ©s les plus sensibles "
    "en matiÃ¨re de contrÃ´le qualitÃ©. Un dÃ©faut non dÃ©tectÃ© â€” composant manquant, soudure pliÃ©e, rayure ou point de "
    "fusion â€” peut provoquer des dysfonctionnements coÃ»teux dans les Ã©quipements Ã©lectroniques finaux. "
    "Le contrÃ´le visuel traditionnel, rÃ©alisÃ© par des opÃ©rateurs humains, prÃ©sente une variabilitÃ© importante "
    "liÃ©e Ã  la fatigue et aux conditions de travail. Les systÃ¨mes de vision industrielle automatisÃ©s existants "
    "nÃ©cessitent gÃ©nÃ©ralement des investissements matÃ©riels importants (camÃ©ras haute rÃ©solution, Ã©clairages "
    "contrÃ´lÃ©s, postes de travail dÃ©diÃ©s) et des jeux de donnÃ©es d'entraÃ®nement comprenant des exemples de dÃ©fauts, "
    "qui sont difficiles Ã  collecter en production rÃ©elle.",
    size=12
)

add_heading("1.3 Ã‰tude de l'existant", level=2)
add_paragraph(
    "Plusieurs solutions abordent partiellement les problÃ¨mes identifiÃ©s. Une analyse comparative de quatre "
    "d'entre elles permet de mieux cerner les opportunitÃ©s d'innovation.",
    size=12
)
add_heading("1.3.1 Yuka", level=3)
add_paragraph(
    "Yuka est une application mobile freemium disponible sur iOS et Android. Elle permet Ã  l'utilisateur de scanner "
    "le code-barres d'un produit alimentaire pour obtenir une note de qualitÃ© et la liste des additifs prÃ©sents. "
    "Son interface est intuitive et sa base de donnÃ©es compte plusieurs millions de produits. Cependant, Yuka "
    "prÃ©sente plusieurs limitations importantes : elle nÃ©cessite une connexion internet permanente pour interroger "
    "ses serveurs, elle ne propose pas d'analyse OCR permettant de traiter une Ã©tiquette sans code-barres, "
    "ses notes sanitaires reposent sur des sources partiellement propriÃ©taires sans rÃ©fÃ©rence systÃ©matique aux "
    "avis de l'EFSA, et elle n'est disponible que sur mobile, excluant les environnements industriels.",
    size=12
)
add_heading("1.3.2 Open Food Facts", level=3)
add_paragraph(
    "Open Food Facts est une base de donnÃ©es collaborative et ouverte recensant plus de 3 millions de produits "
    "alimentaires dans le monde, disponible sous licence Open Database License (ODbL 1.0). La qualitÃ© de ses donnÃ©es "
    "taxonomiques est excellente â€” sa taxonomie des additifs, qui forme la base du prÃ©sent projet, recense 731 "
    "entrÃ©es avec dÃ©nominations multilingues et classifications fonctionnelles. Toutefois, Open Food Facts ne "
    "propose pas d'interface de reconnaissance optique de caractÃ¨res permettant d'analyser directement une "
    "photographie d'Ã©tiquette, et son API requiert un accÃ¨s rÃ©seau.",
    size=12
)
add_heading("1.3.3 CodeCheck", level=3)
add_paragraph(
    "CodeCheck est une application mobile de scan de produits alimentaires et cosmÃ©tiques. Elle offre une "
    "couverture internationale mais avec des lacunes significatives pour les produits du marchÃ© franÃ§ais et "
    "marocain. Comme Yuka, elle repose sur la lecture de code-barres et ne dispose pas de capacitÃ© OCR. "
    "Sa base de donnÃ©es est partiellement propriÃ©taire et ses sources d'information sanitaire ne sont pas "
    "toujours explicitement citÃ©es.",
    size=12
)
add_heading("1.3.4 Inspection visuelle industrielle traditionnelle", level=3)
add_paragraph(
    "Le contrÃ´le qualitÃ© traditionnel des PCB repose sur des opÃ©rateurs formÃ©s qui inspectent visuellement "
    "chaque carte sur table lumineuse ou sous loupe binoculaire. Cette approche est lente (vitesse limitÃ©e par "
    "la cadence humaine), coÃ»teuse en main-d'Å“uvre et sujette Ã  une variabilitÃ© inter-opÃ©rateur importante. "
    "Les systÃ¨mes d'inspection optique automatisÃ©e (AOI) existants sont efficaces mais coÃ»teux (plusieurs dizaines "
    "de milliers d'euros) et nÃ©cessitent une phase d'apprentissage avec des exemples de dÃ©fauts, ce qui les rend "
    "difficiles Ã  dÃ©ployer pour de nouvelles catÃ©gories de composants.",
    size=12
)

add_heading("1.4 Analyse critique de l'existant", level=2)
add_paragraph(
    "L'analyse des solutions existantes rÃ©vÃ¨le plusieurs lacunes communes. PremiÃ¨rement, la dÃ©pendance "
    "systÃ©matique Ã  une connexion internet ou Ã  une infrastructure cloud rend ces solutions inutilisables "
    "dans des environnements contraints (zones Ã  faible connectivitÃ©, environnements industriels sÃ©curisÃ©s). "
    "DeuxiÃ¨mement, aucune solution grand public ne propose de capacitÃ© OCR permettant d'analyser une "
    "Ã©tiquette photographiÃ©e sans code-barres, ce qui exclut les produits locaux non rÃ©fÃ©rencÃ©s. "
    "TroisiÃ¨mement, les solutions alimentaires et les solutions de contrÃ´le industriel opÃ¨rent dans des "
    "domaines totalement sÃ©parÃ©s, sans plateforme commune. QuatriÃ¨mement, la transparence des sources "
    "d'information sanitaire est insuffisante : les applications grand public citent rarement les avis "
    "EFSA originaux. CinquiÃ¨mement, les solutions industrielles supervisÃ©es (AOI classique) requiÃ¨rent "
    "des exemples de dÃ©fauts qui ne sont pas toujours disponibles. Ces constats justifient pleinement "
    "le dÃ©veloppement d'une solution originale, locale, ouverte et Ã  double module.",
    size=12
)

add_heading("1.5 ProblÃ©matique", level=2)
add_paragraph(
    "Face aux limites identifiÃ©es, la problÃ©matique de ce projet s'articule autour de la question suivante : "
    "est-il possible de concevoir un systÃ¨me logiciel intelligent, dÃ©ployable sur un ordinateur standard "
    "sans GPU ni connexion cloud, qui assiste simultanÃ©ment les consommateurs dans la comprÃ©hension des "
    "Ã©tiquettes alimentaires (identification des additifs avec rÃ©fÃ©rencement rÃ©glementaire, vÃ©rification "
    "des dates de pÃ©remption) et les industriels dans le contrÃ´le qualitÃ© visuel des circuits imprimÃ©s "
    "(dÃ©tection non supervisÃ©e d'anomalies avec localisation) ? Cette problÃ©matique implique de rÃ©soudre "
    "des dÃ©fis Ã  la fois algorithmiques (gestion de la mÃ©moire avec un backbone de 677 Mo, prÃ©cision OCR "
    "sur fonds colorÃ©s), architecturaux (intÃ©gration de deux pipelines distincts dans une API unifiÃ©e) "
    "et rÃ©glementaires (fiabilitÃ© des informations sanitaires diffusÃ©es).",
    size=12
)

add_heading("1.6 Objectifs gÃ©nÃ©raux et spÃ©cifiques", level=2)
make_table(
    ["Objectif gÃ©nÃ©ral", "Objectifs spÃ©cifiques"],
    [
        ("OG1 : Analyse automatique d'Ã©tiquettes alimentaires",
         "OS1.1 : Extraction OCR fiable (EasyOCR + fallback Tesseract)\nOS1.2 : DÃ©tection des codes E et noms d'additifs\nOS1.3 : Affichage des sources EFSA disponibles"),
        ("OG2 : VÃ©rification des dates",
         "OS2.1 : Distinction DLC / DDM / production\nOS2.2 : Confirmation utilisateur systÃ©matique\nOS2.3 : Calcul du dÃ©lai restant"),
        ("OG3 : ContrÃ´le qualitÃ© PCB",
         "OS3.1 : EntraÃ®nement non supervisÃ© sur images normales\nOS3.2 : Score d'anomalie + carte de chaleur\nOS3.3 : Ã‰valuation selon Protocole A (VisA)"),
        ("OG4 : Architecture REST dÃ©ployable",
         "OS4.1 : API FastAPI avec validation Pydantic\nOS4.2 : Interface web statique (sans npm)\nOS4.3 : Documentation Swagger auto-gÃ©nÃ©rÃ©e"),
        ("OG5 : FiabilitÃ© et testabilitÃ©",
         "OS5.1 : 180 tests automatisÃ©s (pytest)\nOS5.2 : VÃ©rification d'intÃ©gritÃ© SHA-256 des artefacts\nOS5.3 : ZÃ©ro donnÃ©e fabriquÃ©e"),
    ],
    col_widths=[7.0, 9.5]
)

add_heading("1.7 PÃ©rimÃ¨tre du projet", level=2)
add_paragraph(
    "Le pÃ©rimÃ¨tre du projet est dÃ©limitÃ© par les frontiÃ¨res suivantes. Sont inclus : le traitement d'images "
    "JPEG/PNG d'Ã©tiquettes alimentaires, l'analyse des additifs rÃ©fÃ©rencÃ©s dans la taxonomie Open Food Facts, "
    "la dÃ©tection d'anomalies sur la catÃ©gorie pcb1 du dataset VisA, et l'exposition via une API REST locale. "
    "Sont exclus : toute application mobile, tout dÃ©ploiement cloud, les catÃ©gories PCB autres que pcb1, "
    "l'OCR en langue arabe, la reconnaissance d'allergÃ¨nes au-delÃ  de la dÃ©tection d'additifs, "
    "et l'analyse nutritionnelle quantitative.",
    size=12
)

add_heading("1.8 Besoins fonctionnels et non fonctionnels", level=2)
add_heading("1.8.1 Besoins fonctionnels", level=3)
make_table(
    ["ID", "Besoin fonctionnel", "Module"],
    [
        ("BF-01", "Accepter une image JPEG/PNG en entrÃ©e (upload ou camÃ©ra)", "Les deux"),
        ("BF-02", "Extraire le texte de la zone ingrÃ©dients par OCR", "Alimentaire"),
        ("BF-03", "Identifier les additifs alimentaires (codes E + noms)", "Alimentaire"),
        ("BF-04", "Afficher les sources EFSA pour les additifs documentÃ©s", "Alimentaire"),
        ("BF-05", "DÃ©tecter et classer les dates (DLC/DDM/production)", "Alimentaire"),
        ("BF-06", "RequÃ©rir confirmation utilisateur pour les dates", "Alimentaire"),
        ("BF-07", "Calculer un score d'anomalie pour un PCB", "PCB"),
        ("BF-08", "GÃ©nÃ©rer une carte de chaleur des dÃ©fauts localisÃ©s", "PCB"),
        ("BF-09", "Exposer les rÃ©sultats via API REST JSON", "Les deux"),
        ("BF-10", "Fournir une interface web utilisable sans installation", "Les deux"),
    ],
    col_widths=[2.0, 11.0, 3.5]
)
doc.add_paragraph()
add_heading("1.8.2 Besoins non fonctionnels", level=3)
make_table(
    ["ID", "Besoin non fonctionnel", "Valeur cible"],
    [
        ("BNF-01", "Temps de rÃ©ponse OCR + analyse", "< 25 s (CPU)"),
        ("BNF-02", "Nombre de tests automatisÃ©s passants", "180/180"),
        ("BNF-03", "Validation des fichiers uploadÃ©s (MIME, taille, format)", "Obligatoire"),
        ("BNF-04", "Absence de donnÃ©es fabriquÃ©es", "ZÃ©ro tolÃ©rance"),
        ("BNF-05", "IntÃ©gritÃ© des artefacts ML", "VÃ©rification SHA-256"),
        ("BNF-06", "MÃ©moire RAM au pic d'infÃ©rence", "< 1 Go"),
        ("BNF-07", "Licence des donnÃ©es", "ODbL, CC BY 4.0, Apache 2.0"),
        ("BNF-08", "DÃ©ployabilitÃ© sans internet", "Oui (mode local uniquement)"),
    ],
    col_widths=[2.0, 10.0, 4.5]
)

print("Chapitre 1 part 1 done.")

add_heading("1.9 MÃ©thodologie de gestion du projet", level=2)
add_paragraph(
    "Le projet a suivi une dÃ©marche itÃ©rative et incrÃ©mentale, sans application stricte d'un cadre Scrum ou Agile "
    "formalisÃ©, mais en s'inspirant de leurs principes fondamentaux : livraison frÃ©quente d'incrÃ©ments "
    "fonctionnels, validation continue par les tests, et ajustement des prioritÃ©s en fonction des difficultÃ©s "
    "rencontrÃ©es. Le dÃ©veloppement a Ã©tÃ© structurÃ© en six phases successives, chacune se concluant par une "
    "revue des tests automatisÃ©s. Cette approche a permis de dÃ©tecter et corriger rapidement les rÃ©gressions "
    "tout en maintenant une architecture propre et modulaire. La sÃ©paration stricte entre les modules (ML, "
    "OCR, services, API) a facilitÃ© le dÃ©veloppement parallÃ¨le et les revues de code.",
    size=12
)

add_heading("1.10 Planification des tÃ¢ches", level=2)
make_table(
    ["Phase", "Description", "DurÃ©e estimÃ©e", "Livrables"],
    [
        ("Phase 1", "Scaffold et configuration : structure du projet, dÃ©pÃ´t Git, configuration FastAPI, fichiers .env", "Semaine 1", "Structure backend, health check"),
        ("Phase 2", "Pipeline ML â€” PCB : backbone WideResNet, coreset, entraÃ®nement, calibration, Ã©valuation Protocole A", "Semaines 2â€“4", "Poids .pth, threshold.json, mÃ©triques AUROC"),
        ("Phase 3", "Backend FastAPI : routeurs, service d'infÃ©rence, validation MIME/taille, endpoint /inspect", "Semaine 5", "API /api/v1/inspect fonctionnelle"),
        ("Phase 4", "Module alimentaire : OCR EasyOCR+Tesseract, base additifs ODbL, service de dates, endpoint /ingredients", "Semaines 6â€“8", "API /api/v1/ingredients/analyze, /date/check"),
        ("Phase 5", "IntÃ©gration et tests : 180 tests pytest, correction des rÃ©gressions, interface web statique", "Semaine 9", "180/180 tests verts, interfaces UI"),
        ("Phase 6", "Documentation et rapport : README, rapport DOCX, annexes, nettoyage du code", "Semaine 10", "Rapport final, README.md"),
    ],
    col_widths=[2.0, 7.5, 2.5, 4.5]
)

add_heading("1.11 RÃ©partition des responsabilitÃ©s", level=2)
add_paragraph(
    "La rÃ©partition dÃ©taillÃ©e des responsabilitÃ©s entre les membres de l'Ã©quipe sera complÃ©tÃ©e par l'Ã©quipe "
    "projet. Ã€ titre indicatif, les principaux domaines de responsabilitÃ© identifiÃ©s sont : (1) le pipeline "
    "d'apprentissage automatique et l'Ã©valuation du module PCB, (2) le dÃ©veloppement du service OCR et de "
    "la base d'additifs, et (3) l'architecture backend FastAPI, les tests automatisÃ©s et l'intÃ©gration. "
    "Chaque membre a contribuÃ© Ã  la documentation et aux revues croisÃ©es.",
    size=12
)

add_heading("1.12 Risques et contraintes", level=2)
make_table(
    ["Risque / Contrainte", "ProbabilitÃ©", "Impact", "Mitigation"],
    [
        ("RAM insuffisante : backbone WideResNet-50-2 requiert 677 Mo au pic", "Haute", "Ã‰levÃ©", "CPU uniquement, pas d'infÃ©rence parallÃ¨le, monitoring RSS"),
        ("OCR dÃ©gradÃ© sur fonds colorÃ©s (token mangling)", "Haute", "Moyen", "Gate qualitÃ© OCR, fallback Tesseract, affichage note partielle"),
        ("Installation Tesseract bloquÃ©e par UAC Windows", "Moyenne", "Moyen", "Documentation explicite, chemin configurable via .env"),
        ("Absence de GPU : infÃ©rence lente (~16â€“22 s)", "Certaine", "Moyen", "Acceptable pour prototype, GPU en perspective"),
        ("Dataset limitÃ© Ã  pcb1 : gÃ©nÃ©ralisation inconnue", "Certaine", "Moyen", "DocumentÃ© dans les limites, Ã©valuation stricte Protocole A"),
    ],
    col_widths=[5.5, 2.0, 1.8, 7.2]
)

add_heading("1.13 Conclusion du chapitre", level=2)
add_paragraph(
    "Ce chapitre a Ã©tabli le contexte dans lequel le projet s'inscrit, dÃ©montrÃ© le manque des solutions "
    "existantes, et formalisÃ© les objectifs, le pÃ©rimÃ¨tre et la mÃ©thodologie retenus. La problÃ©matique "
    "clairement posÃ©e â€” concevoir un systÃ¨me intelligent double, local, ouvert et testable â€” guide "
    "l'ensemble des choix techniques et architecturaux dÃ©crits dans les chapitres suivants. "
    "Le Chapitre 2 dÃ©veloppe les fondements thÃ©oriques nÃ©cessaires Ã  la comprÃ©hension des approches "
    "mises en Å“uvre.",
    size=12
)
add_page_break()

print("Chapitre 1 complete.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# CHAPITRE 2 â€” Fondements thÃ©oriques et Ã©tat de l'art
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("CHAPITRE 2 â€” Fondements thÃ©oriques et Ã©tat de l'art", level=1)

add_heading("2.1 Introduction", level=2)
add_paragraph(
    "Ce chapitre Ã©tablit les bases thÃ©oriques sur lesquelles repose le systÃ¨me dÃ©veloppÃ©. "
    "Il prÃ©sente successivement les concepts fondamentaux de vision par ordinateur et d'apprentissage "
    "automatique, les approches de dÃ©tection d'anomalies non supervisÃ©e avec un focus sur PatchCore, "
    "les technologies de reconnaissance optique de caractÃ¨res, les bases de donnÃ©es d'additifs alimentaires "
    "et la rÃ©glementation europÃ©enne pertinente. Une analyse comparative des approches existantes justifie "
    "les choix retenus pour ce projet.",
    size=12
)

add_heading("2.2 Vision par ordinateur et apprentissage automatique", level=2)
add_paragraph(
    "La vision par ordinateur est une branche de l'intelligence artificielle qui vise Ã  permettre aux "
    "machines d'interprÃ©ter et de comprendre le contenu visuel des images et des vidÃ©os. Elle s'appuie sur "
    "des algorithmes de traitement d'image, de dÃ©tection de contours, de segmentation et, depuis une "
    "dÃ©cennie, sur des rÃ©seaux de neurones profonds. L'apprentissage automatique (Machine Learning) fournit "
    "le cadre mathÃ©matique permettant Ã  ces algorithmes d'apprendre des reprÃ©sentations pertinentes Ã  partir "
    "de donnÃ©es, sans programmation explicite des rÃ¨gles.",
    size=12
)
add_paragraph(
    "Les rÃ©seaux de neurones convolutifs (CNN) constituent la pierre angulaire de la vision par ordinateur "
    "moderne. Introduits par LeCun et al. dans les annÃ©es 1990 et popularisÃ©s par AlexNet en 2012, les CNN "
    "apprennent des hiÃ©rarchies de caractÃ©ristiques visuelles : des dÃ©tecteurs de bords simples dans les "
    "premiÃ¨res couches jusqu'Ã  des dÃ©tecteurs de concepts sÃ©mantiques complexes dans les couches profondes. "
    "L'apprentissage par transfert (transfer learning) exploite cette propriÃ©tÃ© en rÃ©utilisant un rÃ©seau "
    "prÃ©-entraÃ®nÃ© sur un large dataset gÃ©nÃ©raliste (typiquement ImageNet, avec plus de 14 millions d'images "
    "et 1000 classes) pour des tÃ¢ches spÃ©cifiques, mÃªme en disposant de peu de donnÃ©es d'entraÃ®nement. "
    "Dans ce projet, le backbone WideResNet-50-2 prÃ©-entraÃ®nÃ© sur ImageNet (IMAGENET1K_V1) est utilisÃ© "
    "comme extracteur de caractÃ©ristiques fixe â€” ses poids ne sont jamais modifiÃ©s. Les cartes de "
    "caractÃ©ristiques extraites de layer2 (512 canaux, rÃ©solution 28Ã—28) et layer3 (1024 canaux, rÃ©solution "
    "14Ã—14) sont combinÃ©es pour obtenir une description dense et multi-Ã©chelle de chaque rÃ©gion de l'image.",
    size=12
)

add_heading("2.3 DÃ©tection d'anomalies non supervisÃ©e", level=2)
add_paragraph(
    "La dÃ©tection d'anomalies industrielle est un problÃ¨me fondamentalement asymÃ©trique : en production rÃ©elle, "
    "les images normales (sans dÃ©faut) sont abondantes, tandis que les images dÃ©fectueuses sont rares et "
    "difficiles Ã  collecter de maniÃ¨re exhaustive. Cette contrainte rend les approches supervisÃ©es classiques "
    "inadaptÃ©es, car elles nÃ©cessitent des exemples de chaque classe de dÃ©faut. Les mÃ©thodes non supervisÃ©es "
    "apprennent exclusivement Ã  partir d'images normales et signalent comme anomalie toute image s'Ã©cartant "
    "significativement de la distribution apprise.",
    size=12
)
add_paragraph(
    "Parmi les approches non supervisÃ©es, les autoencodeurs (Bergmann et al., 2019) ont Ã©tÃ© parmi les premiers "
    "Ã  Ãªtre explorÃ©s pour ce problÃ¨me. Un autoencodeur apprend Ã  reconstruire fidÃ¨lement les images normales ; "
    "les images dÃ©fectueuses gÃ©nÃ¨rent une erreur de reconstruction Ã©levÃ©e, utilisÃ©e comme score d'anomalie. "
    "Cette approche prÃ©sente cependant des limites importantes : les autoencodeurs tendent Ã  bien reconstruire "
    "mÃªme les anomalies (phÃ©nomÃ¨ne de gÃ©nÃ©ralisation indÃ©sirable), et leur rÃ©solution spatiale est limitÃ©e. "
    "Les rÃ©seaux teacher-student (Wang et al., 2021) constituent une Ã©volution : un rÃ©seau Ã©tudiant est entraÃ®nÃ© "
    "Ã  imiter les sorties d'un rÃ©seau enseignant prÃ©-entraÃ®nÃ© sur des images normales. Les dÃ©fauts sont dÃ©tectÃ©s "
    "par divergence entre les activations des deux rÃ©seaux. Cette approche est efficace mais requiert un "
    "entraÃ®nement explicite du rÃ©seau Ã©tudiant.",
    size=12
)
add_paragraph(
    "PatchCore (Roth et al., CVPR 2022) constitue l'Ã©tat de l'art de la dÃ©tection d'anomalies industrielle "
    "au moment du dÃ©veloppement de ce projet. Son principe repose sur une banque mÃ©moire de descripteurs "
    "de patches normaux. Pour chaque image d'entraÃ®nement, des caractÃ©ristiques locales sont extraites depuis "
    "un backbone CNN prÃ©-entraÃ®nÃ© (WideResNet-50-2 dans ce projet) aux couches intermÃ©diaires. Ces "
    "caractÃ©ristiques sont agrÃ©gÃ©es par average pooling (noyau 3Ã—3), concatÃ©nÃ©es entre les deux niveaux de "
    "rÃ©solution, et stockÃ©es dans une banque mÃ©moire. Pour rÃ©duire la redondance et contrÃ´ler la taille de "
    "cette banque, un sous-Ã©chantillonnage par coresets est appliquÃ© â€” l'algorithme de rÃ©servoir (Vitter, 1985) "
    "Ã©tant utilisÃ© dans notre implÃ©mentation (ratio 0,01, k=6381 vecteurs). "
    "Ã€ l'infÃ©rence, le score d'anomalie d'une image est dÃ©fini comme la distance maximale entre chacun des "
    "784 patches de l'image test et son plus proche voisin dans la banque mÃ©moire. Un score supÃ©rieur au seuil "
    "calibrÃ© (2,4194 au percentile 95 des scores de calibration) dÃ©clenche la classification comme anormale. "
    "La carte de chaleur (heatmap) est obtenue en projetant les distances patch par patch vers la rÃ©solution "
    "originale de l'image, permettant une localisation prÃ©cise des rÃ©gions dÃ©fectueuses.",
    size=12
)

add_heading("2.4 Reconnaissance optique de caractÃ¨res (OCR)", level=2)
add_paragraph(
    "La reconnaissance optique de caractÃ¨res (OCR) est une technologie permettant de convertir des images "
    "contenant du texte en donnÃ©es textuelles exploitables par un programme. DÃ©veloppÃ©e depuis les annÃ©es 1970, "
    "elle a connu plusieurs gÃ©nÃ©rations technologiques. Tesseract, initialement dÃ©veloppÃ© par HP et maintenu "
    "depuis 2006 par Google, est le moteur OCR open source le plus utilisÃ© dans le monde. Sa version 5 "
    "intÃ¨gre un rÃ©seau LSTM qui amÃ©liore significativement la prÃ©cision par rapport aux versions antÃ©rieures. "
    "Il repose sur une segmentation classique de la page (PSM â€” Page Segmentation Modes) et nÃ©cessite une "
    "image prÃ©traitÃ©e (binarisation, correction de l'inclinaison) pour obtenir de bonnes performances.",
    size=12
)
add_paragraph(
    "EasyOCR (JaidedAI, 2020) reprÃ©sente une approche plus rÃ©cente basÃ©e sur l'apprentissage profond de bout "
    "en bout. Il combine le dÃ©tecteur de zones textuelles CRAFT (Character Region Awareness For Text Detection) "
    "avec un rÃ©seau de reconnaissance CRNN (Convolutional Recurrent Neural Network). Cette architecture lui "
    "confÃ¨re une meilleure robustesse aux mises en page complexes, aux polices inhabituelles et aux fonds "
    "colorÃ©s par rapport Ã  Tesseract. EasyOCR supporte plus de 80 langues, dont le franÃ§ais et l'anglais "
    "simultanÃ©ment, ce qui est essentiel pour les Ã©tiquettes alimentaires franÃ§aises qui mÃ©langent souvent "
    "les deux langues. Les dÃ©fis spÃ©cifiques aux Ã©tiquettes alimentaires incluent les surfaces courbes, "
    "les fonds colorÃ©s (bleu, rouge, vert), les trÃ¨s petites polices dans la zone ingrÃ©dients, et les "
    "textes multilangues. Dans ce contexte, EasyOCR s'avÃ¨re globalement supÃ©rieur Ã  Tesseract, bien que "
    "ni l'un ni l'autre ne soit parfait sur des fonds trÃ¨s saturÃ©s comme celui de l'Ã©tiquette AÃ¯cha.",
    size=12
)

add_heading("2.5 Bases de donnÃ©es d'additifs alimentaires", level=2)
add_paragraph(
    "L'Union EuropÃ©enne encadre l'utilisation des additifs alimentaires par le rÃ¨glement (CE) nÂ°1333/2008, "
    "qui Ã©tablit la liste des additifs autorisÃ©s, leurs conditions d'emploi et leurs doses maximales. "
    "Chaque additif autorisÃ© reÃ§oit un numÃ©ro E (de E100 pour les colorants Ã  E1521 pour les agents "
    "de surface). L'Ã©valuation de la sÃ©curitÃ© de chaque additif est confiÃ©e Ã  l'EFSA (AutoritÃ© EuropÃ©enne "
    "de SÃ©curitÃ© des Aliments), qui publie ses avis dans son journal scientifique (EFSA Journal). "
    "Ces avis Ã©tablissent notamment la Dose JournaliÃ¨re Admissible (DJA) et Ã©valuent les risques potentiels "
    "pour les populations sensibles. Dans ce projet, dix codes prioritaires disposent d'avis EFSA vÃ©rifiÃ©s "
    "et sourcÃ©s (E200, E202, E210, E211, E220, E249, E250, E251, E252, E321).",
    size=12
)
add_paragraph(
    "La taxonomie Open Food Facts constitue la source principale de la base d'additifs du projet. "
    "Disponible sous licence ODbL 1.0 (attribution requise), elle recense 731 additifs avec leurs "
    "dÃ©nominations en franÃ§ais (638 entrÃ©es) et en anglais, leurs classes fonctionnelles (colorant, "
    "conservateur, Ã©mulsifiant, etc.) et les codes correspondants. Cette richesse multilingue est "
    "essentielle pour dÃ©tecter Ã  la fois les codes E et les dÃ©nominations scientifiques dans le texte OCR.",
    size=12
)

add_heading("2.6 RÃ©glementation alimentaire europÃ©enne", level=2)
add_paragraph(
    "Le rÃ¨glement (UE) nÂ°1169/2011 relatif Ã  l'information des consommateurs sur les denrÃ©es alimentaires "
    "est le texte de rÃ©fÃ©rence en matiÃ¨re d'Ã©tiquetage. Il impose notamment la distinction entre la Date "
    "Limite de Consommation (DLC, prÃ©cÃ©dÃ©e de Â« Ã€ consommer jusqu'au Â») et la Date de DurabilitÃ© Minimale "
    "(DDM, prÃ©cÃ©dÃ©e de Â« Ã€ consommer de prÃ©fÃ©rence avant Â»). La DLC s'applique aux produits microbiologiquement "
    "pÃ©rissables (viandes fraÃ®ches, produits laitiers frais) ; dÃ©passer une DLC prÃ©sente un risque sanitaire rÃ©el. "
    "La DDM concerne les produits stables (conserves, pÃ¢tes sÃ¨ches) ; la dÃ©passer affecte la qualitÃ© "
    "organoleptique mais pas nÃ©cessairement la sÃ©curitÃ©. Cette distinction, mal connue du grand public, "
    "justifie la prÃ©sence d'un service dÃ©diÃ© dans le module alimentaire du projet.",
    size=12
)
add_paragraph(
    "Le rÃ¨glement (CE) nÂ°1333/2008 impose l'Ã©tiquetage de chaque additif dans la liste des ingrÃ©dients "
    "sous la forme de sa catÃ©gorie fonctionnelle suivie de sa dÃ©nomination ou de son code E (par exemple "
    "Â« conservateur : E211 Â» ou Â« acide citrique Â»). Le module d'analyse implÃ©mente une dÃ©tection par "
    "expressions rÃ©guliÃ¨res sur les codes E et par correspondance de noms (longest-first) pour les "
    "dÃ©nominations. Un mÃ©canisme de dÃ©tection des nÃ©gations (fenÃªtre de 40 caractÃ¨res prÃ©cÃ©dant l'additif) "
    "permet d'Ã©viter les faux positifs sur des mentions comme Â« sans conservateurs Â».",
    size=12
)

add_heading("2.7 Tableau comparatif des approches de dÃ©tection d'anomalies", level=2)
make_table(
    ["MÃ©thode", "Ã‰chantillons dÃ©fauts requis", "Localisation", "Vitesse", "RÃ©fÃ©rence"],
    [
        ("Autoencoder",        "Non", "Oui (reconstruction)",  "Rapide",  "Bergmann et al. CVPR 2019"),
        ("Teacher-Student",    "Non", "Oui (divergence)",      "Moyenne", "Wang et al. ECCV 2021"),
        ("PatchCore",          "Non", "Oui (heatmap patch)",   "Moyenne", "Roth et al. CVPR 2022"),
        ("CNN supervisÃ©",      "Oui", "Oui (segmentation)",    "Rapide",  "Divers"),
        ("AOI industrielle",   "Oui", "Oui",                   "Rapide",  "SystÃ¨mes propriÃ©taires"),
    ],
    col_widths=[3.5, 3.0, 3.5, 2.5, 4.0]
)

add_heading("2.8 Justification des choix", level=2)
add_paragraph(
    "Le choix de PatchCore se justifie par plusieurs arguments convergents. PremiÃ¨rement, il ne nÃ©cessite "
    "aucun exemple de dÃ©faut Ã  l'entraÃ®nement, ce qui correspond exactement aux conditions rÃ©elles oÃ¹ les "
    "dÃ©fauts sont rares et difficiles Ã  collecter. DeuxiÃ¨mement, il produit une carte de chaleur permettant "
    "la localisation des anomalies, information prÃ©cieuse pour les opÃ©rateurs de contrÃ´le qualitÃ©. "
    "TroisiÃ¨mement, il est basÃ© sur un backbone prÃ©-entraÃ®nÃ© (transfert d'apprentissage), ce qui Ã©vite "
    "tout entraÃ®nement from scratch et rÃ©duit les besoins en donnÃ©es. QuatriÃ¨mement, il reprÃ©sente l'Ã©tat "
    "de l'art sur les benchmarks MVTec et VisA au moment du dÃ©veloppement.",
    size=12
)
add_paragraph(
    "Le choix d'EasyOCR comme moteur primaire est justifiÃ© par sa meilleure robustesse aux fonds colorÃ©s "
    "et aux mises en page complexes des Ã©tiquettes alimentaires, son support natif du franÃ§ais et de l'anglais "
    "simultanÃ©ment, et sa licence Apache 2.0 compatible avec un projet acadÃ©mique. Tesseract est conservÃ© "
    "comme fallback pour les cas oÃ¹ EasyOCR n'atteint pas le seuil de qualitÃ© de la gate sur la zone "
    "ingrÃ©dients.",
    size=12
)

add_heading("2.9 Conclusion", level=2)
add_paragraph(
    "Ce chapitre a fourni les bases thÃ©oriques nÃ©cessaires Ã  la comprÃ©hension des choix techniques du "
    "projet. Les approches de dÃ©tection d'anomalies non supervisÃ©e â€” et PatchCore en particulier â€” "
    "offrent un excellent compromis entre performance et contraintes de dÃ©ploiement. L'OCR sur Ã©tiquettes "
    "alimentaires prÃ©sente des dÃ©fis spÃ©cifiques que seule une combinaison de moteurs (EasyOCR + Tesseract) "
    "permet d'aborder avec rÃ©silience. Le Chapitre 3 prÃ©sente la solution proposÃ©e et son architecture.",
    size=12
)
add_page_break()

print("Chapitre 2 complete.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# CHAPITRE 3 â€” Approche mÃ©thodologique et solution proposÃ©e
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("CHAPITRE 3 â€” Approche mÃ©thodologique et solution proposÃ©e", level=1)

add_heading("3.1 Introduction", level=2)
add_paragraph(
    "Ce chapitre dÃ©crit en dÃ©tail la solution technique proposÃ©e pour rÃ©pondre Ã  la problÃ©matique identifiÃ©e. "
    "Il prÃ©sente l'architecture globale du systÃ¨me, puis dÃ©veloppe les deux modules principaux â€” contrÃ´le "
    "qualitÃ© industriel et analyse d'Ã©tiquettes alimentaires â€” avec leurs pipelines respectifs, les choix "
    "algorithmiques et les mÃ©canismes de fiabilitÃ© mis en place.",
    size=12
)

add_heading("3.2 Architecture globale du systÃ¨me", level=2)
add_paragraph(
    "Le systÃ¨me est organisÃ© en deux modules fonctionnels indÃ©pendants partageant une infrastructure "
    "backend commune construite sur FastAPI. Cette sÃ©paration garantit que chaque module peut Ã©voluer "
    "indÃ©pendamment sans affecter l'autre. Le backend Python gÃ¨re le chargement des modÃ¨les ML au "
    "dÃ©marrage (via le mÃ©canisme lifespan de FastAPI), la validation des fichiers entrants, le routage "
    "vers les services appropriÃ©s, et la sÃ©rialisation des rÃ©ponses JSON. La couche prÃ©sentation est "
    "assurÃ©e par des fichiers HTML/CSS/JavaScript statiques servis directement par FastAPI via StaticFiles, "
    "ce qui Ã©limine toute dÃ©pendance Ã  un gestionnaire de paquets front-end (npm, yarn). "
    "Les donnÃ©es persistantes (taxonomie ODbL des additifs, poids du modÃ¨le ML) sont chargÃ©es en mÃ©moire "
    "au dÃ©marrage et ne nÃ©cessitent pas de base de donnÃ©es relationnelle active pour les fonctionnalitÃ©s "
    "principales.",
    size=12
)

add_heading("3.3 Module de contrÃ´le qualitÃ© industriel", level=2)
add_heading("3.3.1 Dataset VisA pcb1", level=3)
add_paragraph(
    "Le dataset VisA (Visual Anomaly, Zou et al., ECCV 2022) est un benchmark de rÃ©fÃ©rence pour la dÃ©tection "
    "d'anomalies industrielles, publiÃ© conjointement par Amazon et KAIST sous licence Creative Commons "
    "Attribution 4.0 (CC BY 4.0). Il couvre 12 catÃ©gories d'objets industriels. La catÃ©gorie pcb1 "
    "(circuit imprimÃ© type 1) comprend 1004 images normales et 100 images anormales Ã  la rÃ©solution "
    "1404Ã—1070 pixels, pour un total de 1104 images. Les anomalies sont rÃ©parties en quatre types : "
    "Bent (soudure pliÃ©e, 15 images), Missing (composant manquant, 20 images), Scratch (rayure de piste, "
    "21 images) et Melt (point de soudure fondu ou brÃ»lÃ©, 54 images). Chaque image anormale est "
    "accompagnÃ©e d'un masque de segmentation au niveau pixel (ground truth) permettant l'Ã©valuation "
    "de la localisation des dÃ©fauts.",
    size=12
)
add_heading("3.3.2 Protocole A â€” Partition du dataset", level=3)
add_paragraph(
    "L'Ã©valuation suit le Protocole A officiel du dataset VisA, qui prÃ©serve la partition de test officielle "
    "d'Amazon/KAIST. La partition retenue est la suivante, avec graine alÃ©atoire seed=42 : "
    "814 images normales pour l'ajustement de la banque mÃ©moire (fit), 90 images normales pour la calibration "
    "du seuil (non vues au fit), et 100 images normales + 100 images anormales pour l'Ã©valuation finale. "
    "Cette partition garantit l'absence de fuite de donnÃ©es (data leakage) entre les phases, et assure que "
    "le seuil de dÃ©cision est calibrÃ© sur des donnÃ©es indÃ©pendantes de l'entraÃ®nement. Le respect de ce "
    "protocole est essentiel pour la comparabilitÃ© des rÃ©sultats avec ceux de la littÃ©rature.",
    size=12
)
add_heading("3.3.3 Pipeline PatchCore", level=3)
add_paragraph(
    "Le pipeline PatchCore implÃ©mentÃ© dans ce projet suit les Ã©tapes suivantes. PremiÃ¨re Ã©tape : extraction "
    "de caractÃ©ristiques. Pour chaque image d'entraÃ®nement (814Ã—1), le backbone WideResNet-50-2 (prÃ©-entraÃ®nÃ© "
    "IMAGENET1K_V1, poids figÃ©s) est utilisÃ© en mode Ã©valuation. Les sorties de layer2 (512 canaux, "
    "rÃ©solution 28Ã—28 patches) sont combinÃ©es avec celles de layer3 (1024 canaux, rÃ©solution 14Ã—14 patches "
    "surÃ©chantillonnÃ©es Ã  28Ã—28 par interpolation bilinÃ©aire). Un average pooling 3Ã—3 est appliquÃ© Ã  "
    "chaque carte de caractÃ©ristiques, et les deux niveaux sont concatÃ©nÃ©s pour produire un vecteur de "
    "1536 dimensions par patch. Chaque image produit donc 28Ã—28 = 784 vecteurs de dimension 1536.",
    size=12
)
add_paragraph(
    "DeuxiÃ¨me Ã©tape : construction de la banque mÃ©moire (coreset). Les 814 Ã— 784 = 638 976 vecteurs "
    "extraits sont sous-Ã©chantillonnÃ©s par l'algorithme de rÃ©servoir de Vitter (1985) avec un ratio de 0,01, "
    "produisant k = 6 381 vecteurs reprÃ©sentatifs de la distribution normale. Cette approche, bien que moins "
    "optimale que la sÃ©lection gloutonne (greedy coreset) de l'implÃ©mentation originale PatchCore, offre "
    "une complexitÃ© temporelle O(n) et une empreinte mÃ©moire contrÃ´lable. La banque est sauvegardÃ©e sous "
    "forme de fichier .pth (37,4 Mo) avec un hash SHA-256 pour vÃ©rification d'intÃ©gritÃ©.",
    size=12
)
add_paragraph(
    "TroisiÃ¨me Ã©tape : infÃ©rence et scoring. Ã€ l'infÃ©rence, les 784 patches d'une image test sont extraits "
    "par le mÃªme pipeline. Pour chaque patch, la distance euclidienne Ã  son plus proche voisin dans la banque "
    "(recherche exacte brute-force via scikit-learn NearestNeighbors) est calculÃ©e. Le score d'anomalie de "
    "l'image est dÃ©fini comme le maximum de ces 784 distances. La carte de chaleur est construite en "
    "organisant les 784 distances sous forme de grille 28Ã—28, puis en la surÃ©chantillonnant Ã  la rÃ©solution "
    "originale de l'image par interpolation bilinÃ©aire.",
    size=12
)
add_heading("3.3.4 Calibration du seuil", level=3)
add_paragraph(
    "Le seuil de dÃ©cision est calibrÃ© sur les 90 images normales de calibration (non vues au fit). "
    "Les scores d'anomalie de ces 90 images sont calculÃ©s et le percentile 95 est retenu comme seuil, "
    "soit threshold = 2,4194. Ce choix du percentile 95 (au lieu de 100) accepte un taux de faux positifs "
    "thÃ©orique de 5 % sur les normaux, en Ã©change d'un meilleur rappel sur les anomalies. Le seuil est "
    "sauvegardÃ© dans un fichier JSON avec mÃ©tadonnÃ©es (timestamp, statistiques de calibration, hash "
    "de la banque mÃ©moire associÃ©e) pour assurer la cohÃ©rence entre les artefacts.",
    size=12
)
add_heading("3.3.5 VÃ©rification d'intÃ©gritÃ© SHA-256", level=3)
add_paragraph(
    "Un mÃ©canisme de vÃ©rification d'intÃ©gritÃ© est implÃ©mentÃ© : au chargement du modÃ¨le, le hash SHA-256 "
    "de la banque mÃ©moire (bank_bytes || meta_json) est recalculÃ© et comparÃ© Ã  la valeur stockÃ©e dans le "
    "fichier de seuil. Cette vÃ©rification garantit que la banque mÃ©moire et le seuil utilisÃ©s Ã  l'infÃ©rence "
    "sont bien ceux produits lors de la mÃªme session de calibration, Ã©vitant les incohÃ©rences silencieuses "
    "dues Ã  des mises Ã  jour partielles des artefacts.",
    size=12
)

add_heading("3.4 Module d'analyse d'Ã©tiquettes alimentaires", level=2)
add_heading("3.4.1 Pipeline OCR", level=3)
add_paragraph(
    "Le pipeline OCR commence par la rÃ©ception d'une image (JPEG/PNG/WEBP) validÃ©e en termes de MIME, "
    "taille (< 20 Mo) et format. EasyOCR 1.7.2 est invoquÃ© en premier, avec les langues fr et en simultanÃ©es. "
    "Le texte brut obtenu est soumis Ã  une gate de qualitÃ© basÃ©e sur un score d'ingrÃ©dients : "
    "celui-ci comptabilise la prÃ©sence de mots-clÃ©s spÃ©cifiques Ã  la section ingrÃ©dients (Â« ingrÃ©dients Â», "
    "Â« farine Â», Â« sucre Â», Â« eau Â», Â« sel Â», Â« huile Â», code E sous forme r'[Ee]\\d{3}', etc.). "
    "Si ce score est infÃ©rieur Ã  3, Tesseract 5.3.3 est invoquÃ© en fallback avec les PSM 3 et 6, "
    "et le meilleur rÃ©sultat (selon la mÃªme gate) est retenu. Cette gate basÃ©e sur la dÃ©tection d'ingrÃ©dients "
    "est plus discriminante qu'un simple comptage de mots, car elle vÃ©rifie que l'OCR a effectivement "
    "capturÃ© le contenu pertinent de l'Ã©tiquette.",
    size=12
)
add_heading("3.4.2 Base d'additifs et dÃ©tection", level=3)
add_paragraph(
    "La base d'additifs charge la taxonomie Open Food Facts (731 entrÃ©es) enrichie de notes sanitaires "
    "EFSA vÃ©rifiÃ©es pour 10 codes prioritaires. La dÃ©tection s'effectue en deux passes sur le texte OCR. "
    "La premiÃ¨re passe utilise une expression rÃ©guliÃ¨re pour les codes E (r'\\b[Ee]\\d{3}[a-z]?\\b'). "
    "La seconde passe effectue une correspondance par noms (longest-first pour Ã©viter les ambiguÃ¯tÃ©s entre "
    "noms courts et longs d'un mÃªme additif ou d'additifs diffÃ©rents). "
    "Un mÃ©canisme de dÃ©tection des nÃ©gations analyse une fenÃªtre de 40 caractÃ¨res prÃ©cÃ©dant chaque "
    "occurrence trouvÃ©e : si cette fenÃªtre contient un terme nÃ©gatif (Â« sans Â», Â« absence de Â», Â« no Â», etc.), "
    "l'additif est marquÃ© comme explicitement absent plutÃ´t que prÃ©sent, Ã©vitant les faux positifs sur "
    "des mentions lÃ©gales comme Â« sans conservateurs Â». Les codes inconnus (non prÃ©sents dans la taxonomie) "
    "sont affichÃ©s tels quels, sans classification inventÃ©e.",
    size=12
)
add_heading("3.4.3 Service de vÃ©rification des dates", level=3)
add_paragraph(
    "Le service de dates reÃ§oit un texte brut (extrait par OCR ou saisi manuellement) et en extrait les "
    "dates selon plusieurs patterns (JJ/MM/AAAA, MM/AAAA, formats littÃ©raux). "
    "Le contexte environnant la date (20 caractÃ¨res avant) est analysÃ© pour proposer une classification "
    "indicative : DLC si Â« consommer jusqu'au Â», DDM si Â« de prÃ©fÃ©rence avant Â», production si Â« fabriquÃ© le Â». "
    "En l'absence de contexte clair, le type est retournÃ© comme Â« unknown Â». "
    "Dans tous les cas, une confirmation explicite de l'utilisateur est requise avant toute classification "
    "dÃ©finitive â€” la classification automatique n'est jamais prÃ©sentÃ©e comme certaine.",
    size=12
)
add_heading("3.4.4 Garanties de fiabilitÃ©", level=3)
add_paragraph(
    "Plusieurs garanties de fiabilitÃ© ont Ã©tÃ© intÃ©grÃ©es dÃ¨s la conception. Aucune donnÃ©e n'est fabriquÃ©e : "
    "un code E non trouvÃ© dans la taxonomie est affichÃ© comme inconnu, jamais inventÃ©. "
    "Les lectures partielles sont signalÃ©es par une note de qualitÃ© (quality_note) lorsque le score "
    "d'ingrÃ©dients est infÃ©rieur au seuil optimal. Les sources EFSA sont affichÃ©es uniquement pour les "
    "codes disposant d'un avis vÃ©rifiÃ© ; les autres affichent Â« avis EFSA non disponible Â». "
    "Le service de dates ne prend jamais de dÃ©cision dÃ©finitive sans confirmation utilisateur.",
    size=12
)

add_heading("3.5 Architecture backend FastAPI", level=2)
add_paragraph(
    "Le backend FastAPI est organisÃ© autour d'un point d'entrÃ©e principal (app/main.py) qui dÃ©clare "
    "le lifespan de l'application. Au dÃ©marrage, le lifespan charge la banque mÃ©moire PatchCore et le "
    "seuil de dÃ©cision en mÃ©moire via InferenceService.load(), et initialise la taxonomie des additifs. "
    "Trois routeurs FastAPI gÃ¨rent les endpoints principaux : POST /api/v1/inspect pour l'inspection PCB, "
    "POST /api/v1/ingredients/analyze pour l'analyse d'Ã©tiquettes, et POST /api/v1/date/check pour la "
    "vÃ©rification de dates. La configuration CORS est ouverte (allow_origins=['*']) pour le dÃ©veloppement "
    "local, Ã  restreindre en production. Deux drapeaux d'Ã©tat (model_loaded et threshold_loaded) permettent "
    "de retourner une erreur HTTP 503 claire si les artefacts ML ne sont pas disponibles, plutÃ´t qu'une "
    "erreur interne opaque.",
    size=12
)

add_heading("3.6 Conclusion", level=2)
add_paragraph(
    "Ce chapitre a dÃ©crit en dÃ©tail la solution proposÃ©e pour chacun des deux modules et leur intÃ©gration "
    "dans une architecture FastAPI unifiÃ©e. Les choix algorithmiques â€” PatchCore avec rÃ©servoir sampling, "
    "EasyOCR avec gate qualitÃ©, dÃ©tection d'additifs longest-first avec nÃ©gations â€” reflÃ¨tent un Ã©quilibre "
    "entre performance, fiabilitÃ© et maintenabilitÃ©. Le Chapitre 4 prÃ©sente les rÃ©sultats expÃ©rimentaux "
    "obtenus lors de l'Ã©valuation de cette solution.",
    size=12
)
add_page_break()

print("Chapitre 3 complete.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# CHAPITRE 4 â€” RÃ©alisation, expÃ©rimentation et rÃ©sultats
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("CHAPITRE 4 â€” RÃ©alisation, expÃ©rimentation et rÃ©sultats", level=1)

add_heading("4.1 Introduction", level=2)
add_paragraph(
    "Ce chapitre prÃ©sente les rÃ©sultats expÃ©rimentaux obtenus lors de l'Ã©valuation des deux modules du "
    "systÃ¨me. Les mÃ©triques du module PCB sont analysÃ©es en dÃ©tail, avec une interprÃ©tation des performances "
    "par type de dÃ©faut. Les rÃ©sultats du module alimentaire sont illustrÃ©s par un test rÃ©el sur une "
    "Ã©tiquette photographiÃ©e. Les rÃ©sultats des tests automatisÃ©s sont rÃ©capitulÃ©s, et une analyse critique "
    "des performances et des limites de la solution est proposÃ©e.",
    size=12
)

add_heading("4.2 Environnement de dÃ©veloppement", level=2)
add_paragraph(
    "Le systÃ¨me a Ã©tÃ© dÃ©veloppÃ© et Ã©valuÃ© sur la configuration matÃ©rielle et logicielle suivante : "
    "systÃ¨me d'exploitation Windows 10 (64 bits), processeur Intel (CPU uniquement, sans GPU), "
    "15,67 Go de RAM disponible, Python 3.11.0. L'empreinte mÃ©moire au pic lors du fit du modÃ¨le "
    "atteint 677 Mo (RSS), principalement occupÃ©e par le backbone WideResNet-50-2 et les tenseurs "
    "de caractÃ©ristiques intermÃ©diaires. La banque mÃ©moire sÃ©rialisÃ©e occupe 37,4 Mo sur disque. "
    "Aucune connexion internet n'est requise pour le fonctionnement du systÃ¨me une fois les "
    "dÃ©pendances installÃ©es.",
    size=12
)

add_heading("4.3 RÃ©sultats â€” Module de contrÃ´le qualitÃ© PCB", level=2)
add_heading("4.3.1 Phase d'ajustement (Fit)", level=3)
add_paragraph(
    "L'ajustement de la banque mÃ©moire sur les 814 images normales d'entraÃ®nement a nÃ©cessitÃ© "
    "218 secondes (environ 3 minutes 38 secondes) sur CPU, avec un pic de consommation mÃ©moire "
    "de 677 Mo (RSS). La banque rÃ©sultante contient k = 6 381 vecteurs de dimension 1536, "
    "pour une taille sur disque de 37,4 Mo. Ces performances sont acceptables dans le cadre d'un "
    "prototype dont l'ajustement est effectuÃ© une seule fois avant dÃ©ploiement.",
    size=12
)
add_heading("4.3.2 Calibration du seuil", level=3)
add_paragraph(
    "La calibration sur les 90 images normales de calibration a durÃ© 49,8 secondes. "
    "La distribution des scores de calibration prÃ©sente les caractÃ©ristiques suivantes : "
    "minimum = 1,87, maximum = 2,67, moyenne = 2,18, Ã©cart-type = 0,14. "
    "Le seuil retenu au percentile 95 est threshold = 2,4194. Cette valeur se situe "
    "nettement au-dessus de la moyenne des scores normaux (+1,86 Ã©cart-type), ce qui "
    "lui confÃ¨re une bonne sÃ©parabilitÃ© avec les scores d'anomalies.",
    size=12
)
add_heading("4.3.3 RÃ©sultats d'Ã©valuation â€” Tableau 1", level=3)
make_table(
    ["MÃ©trique", "Valeur"],
    [
        ("AUROC image-level",        "0,8921"),
        ("AU-PR image-level",        "0,8784"),
        ("Rappel (Recall)",          "0,75"),
        ("PrÃ©cision",                "0,7812"),
        ("F2-score",                 "0,756"),
        ("Taux de faux positifs (FPR)", "0,21"),
        ("TP / FP / TN / FN",        "75 / 21 / 79 / 25"),
        ("Pixel AUROC",              "0,9942"),
        ("Pixel AU-PR",              "0,8179"),
    ],
    col_widths=[8.0, 8.5]
)
doc.add_paragraph()
add_paragraph(
    "L'AUROC image-level de 0,892 indique que le modÃ¨le discrimine correctement les images normales "
    "des images anormales dans 89,2 % des comparaisons alÃ©atoires paire par paire. "
    "Le pixel AUROC de 0,994 est particuliÃ¨rement remarquable : il signifie que la carte de chaleur "
    "produite localise avec une trÃ¨s grande prÃ©cision les pixels dÃ©fectueux par rapport au fond normal. "
    "Ce rÃ©sultat est cohÃ©rent avec la nature de PatchCore, qui opÃ¨re au niveau des patches et produit "
    "une heatmap Ã  rÃ©solution spatiale Ã©levÃ©e.",
    size=12
)
add_heading("4.3.4 SensibilitÃ© par type de dÃ©faut â€” Tableau 2", level=3)
make_table(
    ["Type de dÃ©faut", "N (images test)", "TP dÃ©tectÃ©s", "Rappel"],
    [
        ("Bent (soudure pliÃ©e)",         "15",  "15", "1,000 (100%)"),
        ("Missing (composant manquant)", "20",  "18", "0,900 (90%)"),
        ("Scratch (rayure de piste)",    "21",  "16", "0,762 (76%)"),
        ("Melt (fondu/brÃ»lÃ©)",           "54",  "35", "0,648 (65%)"),
    ],
    col_widths=[5.5, 3.5, 3.0, 4.5]
)
doc.add_paragraph()
add_paragraph(
    "L'analyse par type de dÃ©faut rÃ©vÃ¨le des comportements cohÃ©rents avec la nature des anomalies. "
    "Le rappel de 100 % sur les dÃ©fauts Bent s'explique par la dÃ©formation gÃ©omÃ©trique importante "
    "qu'une soudure pliÃ©e introduit : les patches affectÃ©s s'Ã©cartent trÃ¨s significativement de "
    "toute reprÃ©sentation normale dans la banque mÃ©moire. Le rappel de 90 % sur Missing est "
    "Ã©galement Ã©levÃ© : un composant absent modifie drastiquement la texture locale de la zone concernÃ©e. "
    "Le rappel de 76 % sur Scratch reflÃ¨te la finesse des rayures : certaines sont si Ã©troites qu'elles "
    "n'affectent que quelques pixels dans un patch de 3Ã—3, insuffisant pour faire monter le score de "
    "distance de maniÃ¨re dÃ©cisive. Enfin, le rappel de 65 % sur Melt est le plus faible, ce qui est "
    "attendu : un point de soudure lÃ©gÃ¨rement fondu ou dÃ©colorÃ© prÃ©sente une texture qui peut encore "
    "Ãªtre proche de certains patches normaux en apparence, notamment si la variation de teinte est "
    "subtile. Ces 54 images Melt (54 % des anomalies totales) pÃ¨sent lourd sur le rappel global de 75 %.",
    size=12
)
add_heading("4.3.5 Limites du module PCB", level=3)
add_paragraph(
    "Plusieurs limites doivent Ãªtre mentionnÃ©es. L'implÃ©mentation utilise un rÃ©servoir alÃ©atoire "
    "plutÃ´t que la sÃ©lection gloutonne (greedy coreset) de l'implÃ©mentation originale PatchCore, "
    "ce qui dÃ©grade lÃ©gÃ¨rement la reprÃ©sentativitÃ© de la banque mÃ©moire. La recherche des plus "
    "proches voisins est effectuÃ©e par force brute (brute-force NearestNeighbors), sans index FAISS, "
    "ce qui est acceptable pour k=6381 mais ne passerait pas Ã  l'Ã©chelle pour de trÃ¨s grandes banques. "
    "Le dÃ©ploiement est limitÃ© Ã  la seule catÃ©gorie pcb1 du dataset VisA ; les rÃ©sultats ne sont pas "
    "directement transposables Ã  d'autres types de composants sans rÃ©-entraÃ®nement.",
    size=12
)

add_heading("4.4 RÃ©sultats â€” Module d'analyse alimentaire", level=2)
add_heading("4.4.1 Test rÃ©el sur aicha.jpg", level=3)
add_paragraph(
    "Un test rÃ©el a Ã©tÃ© effectuÃ© sur une photographie de l'Ã©tiquette de la confiture de framboises "
    "AÃ¯cha (fond bleu saturÃ©, typique des produits de grande distribution marocains). "
    "EasyOCR a extrait le texte suivant depuis la zone ingrÃ©dients : "
    "Â« IngrÃ©dients Fnnboises gucIe ea aifant:acieciique [ 'pectine c Â». "
    "Ce rÃ©sultat illustre deux phÃ©nomÃ¨nes bien documentÃ©s de l'OCR sur fonds colorÃ©s : "
    "d'une part, la dÃ©formation des tokens (Â« Fnnboises Â» pour Â« Framboises Â», Â« acieciique Â» pour "
    "Â« citrique Â») par mangling lexical ; d'autre part, la prÃ©sence de caractÃ¨res parasites "
    "(crochets, apostrophes) issus des artefacts de compression ou des motifs du fond.",
    size=12
)
add_paragraph(
    "Dans ce contexte dÃ©gradÃ©, le moteur de dÃ©tection d'additifs a nÃ©anmoins rÃ©ussi Ã  dÃ©tecter "
    "E440 (pectine de fruits) grÃ¢ce au token Â« pectine Â» suffisamment prÃ©servÃ©. "
    "En revanche, E330 (acide citrique) n'a pas Ã©tÃ© dÃ©tectÃ© : le token Â« acieciique Â» est trop "
    "dÃ©formÃ© pour Ãªtre reconnu par la correspondance de noms, et le code E330 lui-mÃªme n'apparaÃ®t "
    "pas explicitement dans le texte (l'Ã©tiquette utilise la dÃ©nomination, pas le code numÃ©rique). "
    "Le score d'ingrÃ©dients obtenu est 3/6 (seuil de gate), ce qui dÃ©clenche l'affichage de la "
    "note de qualitÃ© Â« Lecture potentiellement partielle â€” rÃ©sultat Ã  vÃ©rifier Â». "
    "Le temps de traitement mesure entre 16 et 22 secondes sur CPU (EasyOCR).",
    size=12
)
add_heading("4.4.2 Test avec texte manuel correct", level=3)
add_paragraph(
    "Pour valider le moteur de dÃ©tection indÃ©pendamment des limitations OCR, un test complÃ©mentaire "
    "a Ã©tÃ© effectuÃ© avec le texte saisi manuellement : "
    "Â« framboises, sucre, eau, acidifiant : acide citrique, pectine de fruits Â». "
    "Dans ce cas, E330 (acide citrique) est correctement dÃ©tectÃ© en tant qu'additif de classe "
    "Â« acidifiant Â», et E440 (pectine de fruits) est Ã©galement dÃ©tectÃ© en tant qu'agent gÃ©lifiant. "
    "Ce test confirme que le moteur de dÃ©tection fonctionne correctement ; la limitation observÃ©e "
    "avec aicha.jpg est bien localisÃ©e dans la couche OCR, et non dans la logique d'analyse des additifs.",
    size=12
)
add_heading("4.4.3 VÃ©rification de dates", level=3)
add_paragraph(
    "Le service de vÃ©rification de dates a Ã©tÃ© testÃ© avec plusieurs formats d'entrÃ©e. "
    "La distinction DLC/DDM/production fonctionne correctement lorsque le contexte textuel "
    "est prÃ©sent. En l'absence de contexte (date isolÃ©e), le type est retournÃ© comme Â« unknown Â» "
    "et une confirmation utilisateur est systÃ©matiquement demandÃ©e avant toute interprÃ©tation. "
    "Ce comportement conservateur est intentionnel et conforme aux exigences de fiabilitÃ© du projet.",
    size=12
)

add_heading("4.5 Tests automatisÃ©s â€” Tableau 6", level=2)
make_table(
    ["Suite de tests", "Nombre de tests", "Statut"],
    [
        ("test_health.py",           "5",   "PASSED"),
        ("test_inference_service.py","12",  "PASSED"),
        ("test_pixel_auroc.py",      "6",   "PASSED"),
        ("test_additives_db.py",     "46",  "PASSED"),
        ("test_date_check.py",       "24",  "PASSED"),
        ("test_preservatives.py",    "47",  "PASSED"),
        ("test_scoring.py",          "5",   "PASSED"),
        ("test_splits.py",           "4",   "PASSED"),
        ("test_upload_security.py",  "6",   "PASSED"),
        ("test_ocr_service.py",      "25",  "PASSED"),
        ("TOTAL",                    "180", "100 % PASSED"),
    ],
    col_widths=[6.5, 3.5, 6.5]
)
doc.add_paragraph()
add_paragraph(
    "La suite test_preservatives.py (47 tests) et test_additives_db.py (46 tests) reprÃ©sentent "
    "Ã  elles seules plus de la moitiÃ© des tests, reflÃ©tant la richesse de la base d'additifs "
    "et la complexitÃ© des rÃ¨gles de dÃ©tection (nÃ©gations, ambiguÃ¯tÃ©s, codes de famille). "
    "Les 25 tests de test_ocr_service.py vÃ©rifient notamment la gate qualitÃ©, le comportement "
    "du fallback Tesseract, et la gestion des images dÃ©gradÃ©es. Les 180 tests passent en "
    "totalitÃ© sans rÃ©gression.",
    size=12
)

add_heading("4.6 Interfaces utilisateur", level=2)
add_paragraph(
    "Deux interfaces HTML statiques sont servies Ã  l'adresse /ui/ par FastAPI. "
    "La premiÃ¨re interface, dÃ©diÃ©e Ã  l'inspection PCB, permet l'upload d'une image de circuit "
    "imprimÃ© et affiche le score d'anomalie, la classification (normal/anormal) et la carte "
    "de chaleur superposÃ©e Ã  l'image originale. "
    "La seconde interface gÃ¨re l'analyse d'Ã©tiquettes alimentaires : elle propose la capture "
    "directe via la camÃ©ra du dispositif (API getUserMedia), ou l'import d'un fichier image. "
    "Le rÃ©sultat affichÃ© comprend le texte OCR extrait, la liste des additifs dÃ©tectÃ©s avec "
    "leurs classes fonctionnelles et les liens EFSA disponibles, les dates dÃ©tectÃ©es avec leur "
    "contexte, et la note de qualitÃ© OCR si applicable. "
    "Ces interfaces ne nÃ©cessitent aucune installation front-end et fonctionnent dans tout "
    "navigateur moderne.",
    size=12
)

add_heading("4.7 Analyse et interprÃ©tation des rÃ©sultats", level=2)
add_paragraph(
    "L'AUROC image-level de 0,892 obtenu dans cette implÃ©mentation CPU-only avec rÃ©servoir "
    "alÃ©atoire est compÃ©titif au regard des contraintes imposÃ©es. Ã€ titre de comparaison, "
    "l'implÃ©mentation originale PatchCore (Roth et al., CVPR 2022) obtient un AUROC de 0,996 "
    "sur pcb1, mais avec FAISS, coreset glouton, et GPU. La diffÃ©rence de 10 points s'explique "
    "principalement par l'algorithme de coreset (rÃ©servoir vs glouton) et l'absence de GPU "
    "qui contraint les choix d'optimisation. Le pixel AUROC de 0,994, en revanche, est "
    "remarquablement Ã©levÃ© et trÃ¨s proche de l'Ã©tat de l'art, ce qui confirme la qualitÃ© "
    "de la localisation des anomalies.",
    size=12
)
add_paragraph(
    "Pour le module alimentaire, la dÃ©tection de E440 sur un fond bleu trÃ¨s saturÃ© (aicha.jpg) "
    "dÃ©montre que le moteur de dÃ©tection est robuste aux lectures OCR partielles, pour peu qu'un "
    "fragment de token suffisant soit prÃ©servÃ©. La non-dÃ©tection de E330 sur ce mÃªme test est une "
    "limitation documentÃ©e et transparente, non masquÃ©e par le systÃ¨me. Le test avec entrÃ©e textuelle "
    "manuelle confirme que la logique d'analyse est correcte ; la limitation vient exclusivement "
    "du prÃ©traitement OCR sur fonds trÃ¨s colorÃ©s.",
    size=12
)

add_heading("4.8 Limites de la solution", level=2)
add_paragraph(
    "Cinq limites principales ont Ã©tÃ© identifiÃ©es et documentÃ©es. PremiÃ¨rement, E330 (acide citrique) "
    "et d'autres additifs exprimÃ©s par dÃ©nomination sur des Ã©tiquettes Ã  fond colorÃ© peuvent ne pas "
    "Ãªtre dÃ©tectÃ©s en cas de mangling lexical sÃ©vÃ¨re par l'OCR. DeuxiÃ¨mement, le temps d'infÃ©rence "
    "OCR (16â€“22 s sur CPU) peut reprÃ©senter une friction pour l'utilisateur final. TroisiÃ¨mement, "
    "le module PCB est limitÃ© Ã  la catÃ©gorie pcb1 du dataset VisA et n'a pas Ã©tÃ© testÃ© sur d'autres "
    "types de composants. QuatriÃ¨mement, l'OCR en langue arabe n'est pas supportÃ©, ce qui est une "
    "limitation importante pour le marchÃ© marocain oÃ¹ les Ã©tiquettes sont souvent bilingues "
    "arabe/franÃ§ais. CinquiÃ¨mement, la base d'additifs couvre 731 entrÃ©es, soit une fraction des "
    "additifs potentiellement prÃ©sents dans les produits de tous les marchÃ©s mondiaux.",
    size=12
)

add_heading("4.9 Conclusion", level=2)
add_paragraph(
    "Les rÃ©sultats expÃ©rimentaux confirment la validitÃ© de l'approche proposÃ©e. Le module PCB "
    "atteint des performances solides pour une implÃ©mentation CPU-only, avec une localisation "
    "pixel-level excellente. Le module alimentaire dÃ©tecte correctement les additifs dans des "
    "conditions rÃ©alistes, avec une transparence totale sur les lectures partielles. "
    "Les 180 tests automatisÃ©s valident la robustesse de l'implÃ©mentation. Le Chapitre 5 "
    "prÃ©sente l'architecture conceptuelle du systÃ¨me Ã  travers les diagrammes UML.",
    size=12
)
add_page_break()

print("Chapitre 4 complete.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# CHAPITRE 5 â€” Conception et architecture du systÃ¨me
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("CHAPITRE 5 â€” Conception et architecture du systÃ¨me", level=1)

add_heading("5.1 Introduction", level=2)
add_paragraph(
    "Ce chapitre prÃ©sente la conception architecturale du systÃ¨me Ã  travers une approche par niveaux d'abstraction. "
    "Les diagrammes UML (cas d'utilisation, classes, sÃ©quences) sont dÃ©crits textuellement et structurellement, "
    "les outils graphiques Ã©tant destinÃ©s Ã  Ãªtre intÃ©grÃ©s Ã  la version finale par l'Ã©quipe. Les choix de "
    "conception sont justifiÃ©s en termes de maintenabilitÃ©, testabilitÃ© et dÃ©ployabilitÃ©.",
    size=12
)

add_heading("5.2 Architecture gÃ©nÃ©rale", level=2)
add_paragraph(
    "L'architecture du systÃ¨me suit un modÃ¨le en couches Ã  quatre niveaux. La couche de prÃ©sentation "
    "est constituÃ©e de fichiers HTML5/CSS3/JavaScript statiques, servis directement par FastAPI via "
    "StaticFiles. Cette approche Ã©limine toute dÃ©pendance Ã  un framework front-end ou Ã  un gestionnaire "
    "de paquets, ce qui simplifie considÃ©rablement le dÃ©ploiement sur des machines sans accÃ¨s internet. "
    "La couche API (FastAPI) reÃ§oit les requÃªtes HTTP, valide les donnÃ©es d'entrÃ©e via Pydantic v2, "
    "et orchestre les appels aux services. La couche services contient la logique mÃ©tier encapsulÃ©e "
    "en modules indÃ©pendants : InferenceService (PCB), OCRService (extraction texte), "
    "AdditivesLoader (taxonomie), DateCheckService (dates). La couche donnÃ©es gÃ¨re l'accÃ¨s aux artefacts "
    "persistants : banque mÃ©moire .pth, seuil .json, taxonomie ODbL, et la base SQLite configurÃ©e mais "
    "non encore peuplÃ©e pour les futures fonctionnalitÃ©s de journalisation.",
    size=12
)

add_heading("5.3 Diagramme de cas d'utilisation", level=2)
add_paragraph(
    "Le systÃ¨me dispose d'un acteur principal : l'Utilisateur (consommateur ou opÃ©rateur industriel). "
    "Les cas d'utilisation principaux sont les suivants.",
    size=12
)
add_paragraph(
    "UC1 â€” Analyser une Ã©tiquette alimentaire : l'utilisateur importe une image ou prend une photo "
    "directement depuis l'interface. Le systÃ¨me extrait le texte par OCR, identifie les additifs et "
    "retourne les rÃ©sultats enrichis. Ce cas inclut UC2 (VÃ©rifier un additif) et UC3 (VÃ©rifier la "
    "date de pÃ©remption).",
    size=12
)
add_paragraph(
    "UC2 â€” VÃ©rifier un additif : sur la base du texte extrait, le systÃ¨me identifie les codes E "
    "et les noms d'additifs, les croise avec la taxonomie ODbL, et affiche les sources EFSA "
    "disponibles. L'utilisateur peut consulter le lien EFSA pour chaque additif documentÃ©.",
    size=12
)
add_paragraph(
    "UC3 â€” VÃ©rifier la date de pÃ©remption : le systÃ¨me extrait les dates du texte et propose une "
    "classification (DLC/DDM/production/unknown). Ce cas s'Ã©tend par UC3a â€” Confirmer DLC/DDM : "
    "l'utilisateur doit valider la classification proposÃ©e avant qu'elle ne soit prise en compte.",
    size=12
)
add_paragraph(
    "UC4 â€” Inspecter un circuit imprimÃ© : l'utilisateur upload une image de PCB. Le systÃ¨me calcule "
    "le score d'anomalie et affiche la carte de chaleur. Ce cas inclut UC4a â€” Visualiser la heatmap.",
    size=12
)
add_paragraph(
    "UC5 â€” Corriger le texte OCR : lorsque la note de qualitÃ© indique une lecture partielle, "
    "l'utilisateur peut modifier manuellement le texte OCR affichÃ© pour relancer l'analyse.",
    size=12
)

add_heading("5.4 Diagramme de classes principal", level=2)
add_paragraph(
    "Les principales classes du systÃ¨me sont les suivantes.",
    size=12
)
add_paragraph(
    "InferenceService : classe singleton responsable du cycle de vie du modÃ¨le PatchCore. "
    "Attributs principaux : memory_bank (Tensor), threshold (float), model_loaded (bool), "
    "threshold_loaded (bool). MÃ©thodes : load(bank_path, threshold_path), predict(image) â†’ dict, "
    "unload(). La mÃ©thode predict retourne le score d'anomalie, la classification binaire, "
    "et la heatmap encodÃ©e en base64.",
    size=12
)
add_paragraph(
    "OCRResult (dataclass) : structure de donnÃ©es retournÃ©e par le service OCR. "
    "Champs : text (str), uncertain (bool), ingredient_line_found (bool), "
    "detected_date (Optional[str]), date_context (Optional[str]), "
    "quality_note (Optional[str]).",
    size=12
)
add_paragraph(
    "AdditiveEntry (dataclass) : reprÃ©sente un additif de la taxonomie ODbL. "
    "Champs : code (str), names_fr (List[str]), names_en (List[str]), "
    "classes_raw (str), is_preservative (bool), efsa_url (Optional[str]), "
    "health_note (Optional[str]).",
    size=12
)
add_paragraph(
    "DateCheckResult (dataclass) : rÃ©sultat de la vÃ©rification d'une date. "
    "Champs : raw_input (str), date_type (str : 'DLC'/'DDM'/'production'/'unknown'), "
    "parsed_date (Optional[date]), days_delta (Optional[int]), is_expired (Optional[bool]).",
    size=12
)
add_paragraph(
    "Settings (Pydantic BaseSettings) : configuration centralisÃ©e chargÃ©e depuis .env. "
    "Champs principaux : memory_bank_path, threshold_path, tesseract_cmd, "
    "max_upload_size_mb, cors_origins.",
    size=12
)

add_heading("5.5 Diagramme de sÃ©quence â€” Analyse d'une Ã©tiquette alimentaire", level=2)
add_paragraph(
    "La sÃ©quence d'analyse d'une Ã©tiquette alimentaire se dÃ©roule comme suit. "
    "(1) L'utilisateur soumet une image via l'interface HTML (POST /api/v1/ingredients/analyze). "
    "(2) Le routeur FastAPI valide le fichier : type MIME (image/jpeg, image/png, image/webp), "
    "taille (< 20 Mo), cohÃ©rence format (en-tÃªtes magic bytes). En cas d'Ã©chec, une erreur HTTP 422 "
    "est retournÃ©e immÃ©diatement. "
    "(3) L'image est transmise Ã  OCRService.extract_text_from_image(). EasyOCR est invoquÃ© en premier "
    "(fr+en). Le score de la gate ingrÃ©dients est calculÃ©. Si le score est infÃ©rieur Ã  3, "
    "Tesseract est invoquÃ© et son rÃ©sultat comparÃ© Ã  celui d'EasyOCR. "
    "(4) Le texte retenu est passÃ© Ã  find_additives_in_text() qui effectue la dÃ©tection par regex E-code "
    "et par correspondance de noms longest-first, avec vÃ©rification des nÃ©gations. "
    "(5) find_dates_in_text() extrait les dates et leur contexte. "
    "(6) La rÃ©ponse JSON est construite avec tous les champs (additifs, dates, texte OCR, quality_note) "
    "et retournÃ©e Ã  l'interface. "
    "(7) L'interface affiche les rÃ©sultats dans des cartes visuelles colorÃ©es.",
    size=12
)

add_heading("5.6 Diagramme de sÃ©quence â€” Inspection PCB", level=2)
add_paragraph(
    "La sÃ©quence d'inspection d'un PCB se dÃ©roule comme suit. "
    "(1) L'utilisateur upload une image via l'interface HTML (POST /api/v1/inspect). "
    "(2) Le routeur valide le fichier (MIME, taille, format). "
    "(3) L'Ã©tat model_loaded et threshold_loaded est vÃ©rifiÃ© ; si l'un est faux, une erreur "
    "HTTP 503 'Service unavailable - model not loaded' est retournÃ©e. "
    "(4) InferenceService.predict(image) est appelÃ©. "
    "La mÃ©thode extrait les caractÃ©ristiques via le FeatureExtractor (WideResNet layer2+layer3), "
    "calcule les distances aux k plus proches voisins dans la banque mÃ©moire, "
    "dÃ©termine le score d'anomalie (maximum des distances), "
    "gÃ©nÃ¨re la heatmap (grille 28Ã—28 â†’ bilinear upsampling â†’ RGB colormap). "
    "(5) La rÃ©ponse JSON contient le score, la classification (normal/anomaly), "
    "la heatmap en base64, et les seuils de confiance. "
    "(6) L'interface affiche l'image originale avec la heatmap superposÃ©e.",
    size=12
)

add_heading("5.7 ModÃ¨le de donnÃ©es", level=2)
add_paragraph(
    "Les donnÃ©es persistantes du systÃ¨me sont organisÃ©es en trois artefacts distincts. "
    "La banque mÃ©moire (pcb1_memory_bank.pth) contient un Tensor PyTorch de forme "
    "[6381, 1536] sÃ©rialisÃ©, accompagnÃ© d'un fichier de mÃ©tadonnÃ©es JSON (n_vectors, "
    "feature_dim, backbone, layers, pool_kernel, ratio, timestamp). "
    "Le fichier de seuil (pcb1_threshold.json) contient le seuil de dÃ©cision (threshold), "
    "le percentile utilisÃ© (p95), les statistiques de calibration (min, max, mean, std), "
    "le nombre d'images de calibration (90), le timestamp de calibration, et le hash SHA-256 "
    "de la banque mÃ©moire associÃ©e. Le fichier de partition (splits.json) documente la "
    "rÃ©partition exacte des indices d'images entre les phases fit, calibration et test. "
    "La base de donnÃ©es SQLite (configurÃ©e via SQLAlchemy 2.0 + aiosqlite) est dÃ©clarÃ©e mais "
    "non peuplÃ©e dans la version actuelle ; elle est destinÃ©e Ã  la journalisation future des "
    "inspections.",
    size=12
)

add_heading("5.8 Justification des choix de conception", level=2)
add_paragraph(
    "Le choix de FastAPI comme framework web se justifie par plusieurs propriÃ©tÃ©s complÃ©mentaires : "
    "support natif de l'asynchronisme (asyncio), validation automatique des requÃªtes par Pydantic v2, "
    "gÃ©nÃ©ration automatique de la documentation Swagger UI et ReDoc, et lifespan management permettant "
    "un chargement propre des modÃ¨les ML au dÃ©marrage et leur libÃ©ration Ã  l'arrÃªt. "
    "Le choix d'une interface web statique (HTML/CSS/JS sans framework) est motivÃ© par l'absence de "
    "dÃ©pendance Ã  npm sur la machine cible, ce qui rÃ©duit drastiquement la complexitÃ© de dÃ©ploiement. "
    "La sÃ©paration en deux drapeaux d'Ã©tat (model_loaded / threshold_loaded) permet des diagnostics "
    "prÃ©cis lors du dÃ©marrage : si la banque mÃ©moire est chargÃ©e mais pas le seuil (fichier manquant "
    "ou hash incohÃ©rent), l'erreur retournÃ©e est explicite et actionnable. "
    "Le hash SHA-256 des artefacts garantit la cohÃ©rence entre la banque et le seuil, Ã©vitant les "
    "situations silencieusement incorrectes dues Ã  des mises Ã  jour partielles. "
    "Le respect du Protocole A pour l'Ã©valuation assure la reproductibilitÃ© et permet une comparaison "
    "Ã©quitable avec les rÃ©sultats publiÃ©s dans la littÃ©rature sur VisA.",
    size=12
)

add_heading("5.9 Conclusion", level=2)
add_paragraph(
    "Ce chapitre a prÃ©sentÃ© l'architecture conceptuelle du systÃ¨me Ã  travers ses diffÃ©rents niveaux "
    "d'abstraction. Les choix de conception reflÃ¨tent une prioritÃ© donnÃ©e Ã  la maintenabilitÃ©, "
    "la testabilitÃ© et la dÃ©ployabilitÃ© sur machines standard. Les diagrammes UML dÃ©crits fournissent "
    "une base solide pour toute Ã©volution future du systÃ¨me, notamment l'ajout de nouvelles "
    "catÃ©gories PCB ou de nouvelles langues OCR. Le Chapitre 6 prÃ©sente en dÃ©tail les outils "
    "et technologies utilisÃ©s.",
    size=12
)
add_page_break()

print("Chapitre 5 complete.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# CHAPITRE 6 â€” Outils et technologies utilisÃ©s
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("CHAPITRE 6 â€” Outils et technologies utilisÃ©s", level=1)

add_heading("6.1 Introduction", level=2)
add_paragraph(
    "Ce chapitre passe en revue les outils et technologies qui constituent le socle technique du projet. "
    "Pour chaque technologie, la dÃ©finition, le rÃ´le dans le projet et la justification du choix sont "
    "prÃ©sentÃ©s. Un tableau rÃ©capitulatif synthÃ©tise l'ensemble des composants avec leurs versions et licences.",
    size=12
)

add_heading("6.2 Langages et runtime", level=2)
add_heading("6.2.1 Python 3.11.0", level=3)
add_paragraph(
    "Python est le langage de programmation principal du projet. La version 3.11.0 a Ã©tÃ© retenue pour "
    "ses performances amÃ©liorÃ©es (jusqu'Ã  25 % plus rapide que Python 3.10 selon les benchmarks officiels) "
    "et son support complet des annotations de types (type hints), des dataclasses et de l'asyncio. "
    "Le typage statique optionnel, exploitÃ© via Pydantic v2, permet une validation des donnÃ©es Ã  l'exÃ©cution "
    "tout en documentant les interfaces. Python est Ã©galement le langage natif de l'Ã©cosystÃ¨me "
    "PyTorch/scikit-learn/EasyOCR, ce qui justifie pleinement son choix pour un projet combinant "
    "apprentissage automatique et dÃ©veloppement web.",
    size=12
)

add_heading("6.3 Framework web", level=2)
add_heading("6.3.1 FastAPI 0.111.0", level=3)
add_paragraph(
    "FastAPI est un framework web Python moderne, basÃ© sur les annotations de types et le standard ASGI. "
    "Il gÃ©nÃ¨re automatiquement la documentation interactive (Swagger UI accessible Ã  /docs, ReDoc Ã  /redoc) "
    "Ã  partir des signatures de fonctions annotÃ©es. Son support natif de l'asynchronisme (asyncio) est "
    "essentiel pour le traitement de fichiers uploadÃ©s sans bloquer le serveur. "
    "Le mÃ©canisme lifespan permet un chargement propre des modÃ¨les ML au dÃ©marrage et leur libÃ©ration "
    "Ã  l'arrÃªt, Ã©vitant les fuites mÃ©moire. FastAPI est utilisÃ© ici pour exposer trois endpoints REST "
    "principaux et servir les fichiers statiques de l'interface web.",
    size=12
)
add_heading("6.3.2 Pydantic v2", level=3)
add_paragraph(
    "Pydantic v2 est utilisÃ© pour la validation des donnÃ©es d'entrÃ©e et la gestion de la configuration. "
    "Les modÃ¨les de rÃ©ponse API sont dÃ©finis comme des classes Pydantic BaseModel, ce qui garantit "
    "la cohÃ©rence des donnÃ©es sÃ©rialisÃ©es. La configuration de l'application (chemins des artefacts, "
    "paramÃ¨tres Tesseract, limites de taille de fichier) est centralisÃ©e dans une classe Settings "
    "hÃ©ritant de pydantic-settings BaseSettings, avec chargement automatique depuis le fichier .env.",
    size=12
)

add_heading("6.4 BibliothÃ¨ques de traitement d'image et ML", level=2)
add_heading("6.4.1 PyTorch 2.14.1+cpu", level=3)
add_paragraph(
    "PyTorch est le framework de deep learning utilisÃ© pour le module PCB. "
    "La variante +cpu est utilisÃ©e pour garantir la portabilitÃ© sur machines sans GPU. "
    "PyTorch est utilisÃ© pour charger le backbone WideResNet-50-2 prÃ©-entraÃ®nÃ©, extraire les "
    "caractÃ©ristiques des couches intermÃ©diaires en mode no_grad(), effectuer les opÃ©rations "
    "de pooling et de concatÃ©nation des descripteurs, et sÃ©rialiser/dÃ©sÃ©rialiser la banque mÃ©moire "
    "au format .pth.",
    size=12
)
add_heading("6.4.2 torchvision 0.29.1", level=3)
add_paragraph(
    "torchvision est la bibliothÃ¨que complÃ©mentaire de PyTorch dÃ©diÃ©e Ã  la vision par ordinateur. "
    "Elle est utilisÃ©e pour charger le backbone WideResNet-50-2 prÃ©-entraÃ®nÃ© (torchvision.models) "
    "et pour appliquer les transformations d'images standardisÃ©es (redimensionnement Ã  224Ã—224, "
    "normalisation ImageNet) avant l'extraction de caractÃ©ristiques.",
    size=12
)
add_heading("6.4.3 OpenCV 4.11.0", level=3)
add_paragraph(
    "OpenCV (Open Source Computer Vision Library) est utilisÃ© pour le prÃ©traitement des images "
    "destinÃ©es Ã  l'OCR. Les opÃ©rations effectuÃ©es incluent la conversion d'espace colorimÃ©trique "
    "(BGR â†’ HSV, BGR â†’ gris), l'application du filtre CLAHE (Contrast Limited Adaptive Histogram "
    "Equalization) pour amÃ©liorer le contraste local, la binarisation adaptative pour l'isolation "
    "du texte sur fonds non uniformes, et le redimensionnement avec antialiasing. "
    "OpenCV est Ã©galement utilisÃ© pour la gÃ©nÃ©ration de la heatmap PCB (application d'une colormap "
    "COLORMAP_JET sur la grille de distances).",
    size=12
)
add_heading("6.4.4 scikit-learn 1.4.2", level=3)
add_paragraph(
    "scikit-learn est utilisÃ© pour deux rÃ´les distincts dans le projet. D'une part, la classe "
    "NearestNeighbors (algorithme brute, mÃ©trique euclidienne) est utilisÃ©e pour la recherche des "
    "plus proches voisins dans la banque mÃ©moire PatchCore. D'autre part, les fonctions roc_auc_score, "
    "average_precision_score, precision_recall_curve et roc_curve sont utilisÃ©es pour le calcul "
    "des mÃ©triques d'Ã©valuation du module PCB (AUROC, AU-PR, etc.).",
    size=12
)

add_heading("6.5 Moteurs OCR", level=2)
add_heading("6.5.1 EasyOCR 1.7.2", level=3)
add_paragraph(
    "EasyOCR est le moteur OCR principal du module alimentaire. Il est basÃ© sur une architecture "
    "neuronale de bout en bout combinant CRAFT (dÃ©tecteur de zones textuelles) et CRNN (rÃ©seau "
    "convolutif rÃ©current pour la reconnaissance de sÃ©quences). EasyOCR supporte 80+ langues dont "
    "le franÃ§ais et l'anglais simultanÃ©ment, ce qui est essentiel pour les Ã©tiquettes alimentaires "
    "bilingues. Sa robustesse sur les fonds colorÃ©s est supÃ©rieure Ã  celle de Tesseract. "
    "Il est distribuÃ© sous licence Apache 2.0, compatible avec un usage acadÃ©mique et commercial.",
    size=12
)
add_heading("6.5.2 Tesseract 5.3.3 + pytesseract 0.3.10", level=3)
add_paragraph(
    "Tesseract est le moteur OCR classique de Google, utilisÃ© comme fallback lorsque EasyOCR n'atteint "
    "pas le seuil de qualitÃ© de la gate ingrÃ©dients. La version 5.3.3 intÃ¨gre un moteur LSTM qui "
    "amÃ©liore significativement la prÃ©cision sur les textes imprimÃ©s par rapport aux versions antÃ©rieures. "
    "pytesseract est l'enveloppe Python de Tesseract, utilisÃ©e pour invoquer le binaire Tesseract "
    "avec les paramÃ¨tres PSM et les langues appropriÃ©es. "
    "L'installation de Tesseract sur Windows nÃ©cessite le package UB-Mannheim et la configuration "
    "manuelle du chemin du binaire dans le fichier .env.",
    size=12
)

add_heading("6.6 Sources de donnÃ©es", level=2)
add_heading("6.6.1 Open Food Facts taxonomy (additifs)", level=3)
add_paragraph(
    "La taxonomie des additifs d'Open Food Facts est une base de donnÃ©es collaborative contenant "
    "731 entrÃ©es d'additifs alimentaires avec leurs dÃ©nominations en franÃ§ais (638 entrÃ©es) et en anglais, "
    "leurs classes fonctionnelles (colorant, conservateur, Ã©mulsifiant, antioxydant, etc.) et leurs codes E. "
    "Elle est disponible sous licence Open Database License (ODbL 1.0), qui impose la mention de la source "
    "et le partage Ã  l'identique de toute base dÃ©rivÃ©e. Dans ce projet, la taxonomie est enrichie "
    "manuellement avec des notes EFSA vÃ©rifiÃ©es pour 10 codes prioritaires.",
    size=12
)
add_heading("6.6.2 VisA dataset â€” pcb1 (Amazon/KAIST)", level=3)
add_paragraph(
    "Le dataset VisA (Visual Anomaly) est publiÃ© par Amazon et KAIST sous licence Creative Commons "
    "Attribution 4.0 (CC BY 4.0). La catÃ©gorie pcb1 comprend 1004 images normales et 100 images "
    "anormales (4 types de dÃ©fauts) Ã  la rÃ©solution 1404Ã—1070 pixels. Le dataset est tÃ©lÃ©chargÃ© "
    "depuis AWS S3 et organisÃ© selon la structure officielle. Les masques de segmentation "
    "pixel-level sont utilisÃ©s pour l'Ã©valuation des mÃ©triques de localisation (pixel AUROC, pixel AU-PR).",
    size=12
)
add_heading("6.6.3 EFSA opinions", level=3)
add_paragraph(
    "Les avis scientifiques de l'EFSA sont des documents de droit de l'Union EuropÃ©enne, publiÃ©s "
    "dans le domaine public (European Food Safety Authority Journal, ISSN 1831-4732). Dix avis sont "
    "rÃ©fÃ©rencÃ©s dans la base d'additifs du projet : EFSA pub/5625 (2019) pour E200/E202, pub/4433 (2016) "
    "pour E210/E211, pub/4786 (2017) pour E249â€“E252, et pub/en-9754 (2025) pour E321.",
    size=12
)

add_heading("6.7 Tests", level=2)
add_heading("6.7.1 pytest 8.2.0 + pytest-asyncio 0.23.6", level=3)
add_paragraph(
    "pytest est le framework de tests unitaires Python utilisÃ© pour l'ensemble des 180 tests du projet. "
    "pytest-asyncio est l'extension permettant de tester les fonctions et routes asynchrones de FastAPI. "
    "Les fixtures partagÃ©es (client HTTP, donnÃ©es de test) sont dÃ©finies dans conftest.py. "
    "httpx 0.27.0 est utilisÃ© comme client ASGI pour les tests d'intÃ©gration des endpoints FastAPI, "
    "permettant d'envoyer des requÃªtes HTTP directement Ã  l'application sans serveur rÃ©el.",
    size=12
)

add_heading("6.8 Tableau rÃ©capitulatif des technologies â€” Tableau 5", level=2)
make_table(
    ["Technologie", "Version", "RÃ´le dans le projet", "Licence"],
    [
        ("Python",          "3.11.0",    "Langage principal",             "PSF"),
        ("FastAPI",         "0.111.0",   "Framework REST API",            "MIT"),
        ("PyTorch",         "2.14.1+cpu","Backbone ML, tenseurs",         "BSD"),
        ("torchvision",     "0.29.1",    "ModÃ¨les prÃ©-entraÃ®nÃ©s",         "BSD"),
        ("OpenCV",          "4.11.0",    "PrÃ©traitement image, heatmap",  "Apache 2.0"),
        ("EasyOCR",         "1.7.2",     "OCR principal (CRAFT+CRNN)",    "Apache 2.0"),
        ("Tesseract",       "5.3.3",     "OCR de secours (fallback)",     "Apache 2.0"),
        ("pytesseract",     "0.3.10+",   "Enveloppe Python de Tesseract", "Apache 2.0"),
        ("scikit-learn",    "1.4.2",     "NN search, mÃ©triques AUROC",    "BSD"),
        ("Pydantic",        "2.7.1",     "Validation donnÃ©es, Settings",  "MIT"),
        ("SQLAlchemy",      "2.0",       "ORM (SQLite configurÃ©)",        "MIT"),
        ("pytest",          "8.2.0",     "Tests automatisÃ©s",             "MIT"),
        ("pytest-asyncio",  "0.23.6",    "Tests async FastAPI",           "MIT"),
        ("httpx",           "0.27.0",    "Client ASGI pour tests",        "BSD"),
        ("Open Food Facts", "â€”",         "Taxonomie 731 additifs",        "ODbL 1.0"),
        ("VisA dataset",    "â€”",         "Dataset PCB anomaly detection", "CC BY 4.0"),
    ],
    col_widths=[3.5, 2.5, 7.0, 3.5]
)

add_heading("6.9 Conclusion", level=2)
add_paragraph(
    "L'ensemble des technologies retenues pour ce projet repose sur des outils open source "
    "bÃ©nÃ©ficiant d'un soutien communautaire actif et de licences compatibles avec un usage "
    "acadÃ©mique. Le choix dÃ©libÃ©rÃ© d'Ã©viter tout outil propriÃ©taire ou tout service cloud garantit "
    "la reproductibilitÃ© du projet par tout chercheur ou Ã©tudiant disposant d'un ordinateur "
    "standard. La cohÃ©rence de la pile technologique â€” PyTorch/scikit-learn pour le ML, "
    "FastAPI/Pydantic pour l'API, EasyOCR/Tesseract pour l'OCR â€” facilite la maintenance et "
    "les Ã©volutions futures.",
    size=12
)
add_page_break()

print("Chapitre 6 complete.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# CONCLUSION GÃ‰NÃ‰RALE
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("CONCLUSION GÃ‰NÃ‰RALE", level=1)

add_paragraph(
    "Ce projet avait pour ambition de concevoir et de rÃ©aliser un systÃ¨me intelligent Ã  double module, "
    "capable d'assister simultanÃ©ment l'analyse des Ã©tiquettes alimentaires et le contrÃ´le qualitÃ© "
    "industriel de circuits imprimÃ©s, dans une architecture entiÃ¨rement locale et dÃ©ployable sans "
    "infrastructure cloud. La problÃ©matique posÃ©e au dÃ©part â€” comment combiner reconnaissance optique "
    "de caractÃ¨res, dÃ©tection d'anomalies par vision artificielle et rÃ©fÃ©rencement rÃ©glementaire dans "
    "un seul systÃ¨me â€” a guidÃ© l'ensemble des choix techniques et architecturaux dÃ©crits dans ce rapport.",
    size=12
)
add_paragraph(
    "Le travail rÃ©alisÃ© se matÃ©rialise par une base de code de 22 fichiers Python reprÃ©sentant "
    "3 095 lignes de code, organisÃ©s en modules fonctionnels indÃ©pendants (ML, OCR, services, API, tests). "
    "Le module de contrÃ´le qualitÃ© PCB implÃ©mente un pipeline PatchCore avec backbone WideResNet-50-2, "
    "Ã©chantillonnage par rÃ©servoir, et Ã©valuation selon le Protocole A du dataset VisA pcb1. "
    "Le module d'analyse alimentaire intÃ¨gre EasyOCR et Tesseract avec une gate de qualitÃ© intelligente, "
    "une base de 731 additifs ODbL enrichie d'avis EFSA vÃ©rifiÃ©s, et un service de dates DLC/DDM "
    "avec confirmation utilisateur systÃ©matique. L'ensemble est exposÃ© via une API REST FastAPI "
    "documentÃ©e et accompagnÃ© de deux interfaces web statiques.",
    size=12
)
add_paragraph(
    "Les rÃ©sultats expÃ©rimentaux sont encourageants. L'AUROC image-level de 0,892 sur VisA pcb1, "
    "obtenu en mode CPU-only avec rÃ©servoir alÃ©atoire, est compÃ©titif compte tenu des contraintes "
    "matÃ©rielles imposÃ©es. Le pixel AUROC de 0,994 est particuliÃ¨rement remarquable et confirme "
    "la qualitÃ© de la localisation des anomalies par la heatmap PatchCore. Sur le plan alimentaire, "
    "la dÃ©tection de E440 (pectine) sur une Ã©tiquette Ã  fond bleu en conditions rÃ©elles dÃ©montre "
    "la robustesse du moteur de dÃ©tection aux lectures OCR partielles. La couverture de 731 additifs "
    "avec 206 entrÃ©es EFSA-sourcÃ©es constitue une base solide pour un outil d'information des "
    "consommateurs transparent et vÃ©rifiable. Les 180 tests automatisÃ©s (100 % en succÃ¨s) garantissent "
    "la non-rÃ©gression et la fiabilitÃ© de l'implÃ©mentation.",
    size=12
)
add_paragraph(
    "Les contributions principales de ce projet peuvent Ãªtre synthÃ©tisÃ©es en quatre points. "
    "PremiÃ¨rement, l'Ã©valuation rigoureuse du module PCB selon le Protocole A avec partition "
    "explicite et graine fixÃ©e (seed=42) assure la reproductibilitÃ© complÃ¨te des rÃ©sultats. "
    "DeuxiÃ¨mement, le mÃ©canisme de vÃ©rification d'intÃ©gritÃ© SHA-256 des artefacts ML est une "
    "contribution pratique Ã  la fiabilitÃ© opÃ©rationnelle du systÃ¨me. TroisiÃ¨mement, la gate "
    "de qualitÃ© OCR basÃ©e sur la dÃ©tection d'ingrÃ©dients â€” plutÃ´t que sur un simple comptage "
    "de mots â€” est plus discriminante et adaptÃ©e au domaine. QuatriÃ¨mement, l'intÃ©gration "
    "d'avis EFSA vÃ©rifiÃ©s et sourcÃ©s pour les additifs prioritaires apporte une valeur "
    "informative que ne proposent pas les solutions grand public.",
    size=12
)
add_paragraph(
    "Plusieurs difficultÃ©s significatives ont Ã©tÃ© rencontrÃ©es et surmontÃ©es au cours du dÃ©veloppement. "
    "L'OCR sur fonds colorÃ©s (notamment le fond bleu saturÃ© de l'Ã©tiquette AÃ¯cha) a produit un "
    "mangling lexical sÃ©vÃ¨re rendant E330 non dÃ©tectable ; ce phÃ©nomÃ¨ne, bien documentÃ© dans la "
    "littÃ©rature OCR, reste un dÃ©fi ouvert pour les moteurs actuels sur ce type d'images. "
    "Les contraintes de RAM (677 Mo au pic pour le backbone) ont nÃ©cessitÃ© une gestion rigoureuse "
    "du cycle de vie du modÃ¨le et l'exclusion de tout traitement parallÃ¨le. L'installation de "
    "Tesseract sur Windows a posÃ© des problÃ¨mes d'UAC qui ont nÃ©cessitÃ© une documentation explicite "
    "des prÃ©requis systÃ¨me.",
    size=12
)
add_paragraph(
    "Les limites actuelles du systÃ¨me sont clairement identifiÃ©es et documentÃ©es : la non-dÃ©tection "
    "de certains additifs sur Ã©tiquettes Ã  fond colorÃ©, le temps d'infÃ©rence OCR de 16 Ã  22 secondes "
    "en mode CPU, la couverture limitÃ©e Ã  la catÃ©gorie pcb1 du dataset VisA, l'absence d'OCR en "
    "langue arabe, et la couverture partielle des additifs (731 sur un total potentiellement plus Ã©levÃ© "
    "selon les marchÃ©s).",
    size=12
)
add_paragraph(
    "Les perspectives d'Ã©volution sont nombreuses et prometteuses. Sur le plan du module PCB, "
    "l'intÃ©gration d'un support GPU et d'un index FAISS permettrait de rÃ©duire le temps d'infÃ©rence "
    "Ã  quelques secondes et d'amÃ©liorer l'AUROC en utilisant un coreset glouton. L'extension Ã  "
    "d'autres catÃ©gories du dataset VisA (pcb2, pcb3, pcb4) renforcerait la gÃ©nÃ©ralitÃ© du module. "
    "Sur le plan du module alimentaire, l'ajout de l'OCR en arabe (via EasyOCR qui le supporte) "
    "est une prioritÃ© pour le marchÃ© marocain. Un fine-tuning de Tesseract sur des images "
    "d'Ã©tiquettes alimentaires permettrait d'amÃ©liorer la prÃ©cision sur les fonds colorÃ©s. "
    "Enfin, le dÃ©ploiement sur mobile (application React Native ou Flutter) ouvrirait le systÃ¨me "
    "au grand public dans des conditions d'usage rÃ©elles.",
    size=12
)
add_page_break()

print("Conclusion done.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# RÃ‰FÃ‰RENCES BIBLIOGRAPHIQUES
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("RÃ‰FÃ‰RENCES BIBLIOGRAPHIQUES", level=1)

refs = [
    "[1] P. Bergmann, M. Fauser, D. Sattlegger, C. Steger, \"MVTec AD â€” A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection,\" in Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), Long Beach, CA, USA, 2019, pp. 9592â€“9600.",
    "[2] K. Roth, L. Pemula, J. Zepeda, B. SchÃ¶lkopf, T. Brox, P. Gehler, \"Towards Total Recall in Industrial Anomaly Detection,\" in Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), New Orleans, LA, USA, 2022, pp. 14318â€“14328.",
    "[3] Y. Zou, J. Jeong, L. Pemula, D. Zhang, O. Dabeer, \"SPot-the-Difference Self-Supervised Pre-training for Anomaly Detection and Segmentation,\" in Proc. European Conference on Computer Vision (ECCV), Tel Aviv, Israel, 2022, pp. 392â€“408.",
    "[4] J. Redmon, S. Divvala, R. Girshick, A. Farhadi, \"You Only Look Once: Unified, Real-Time Object Detection,\" in Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), Las Vegas, NV, USA, 2016, pp. 779â€“788.",
    "[5] European Food Safety Authority (EFSA), \"Re-evaluation of benzoic acid (E 210), sodium benzoate (E 211), potassium benzoate (E 212) and calcium benzoate (E 213) as food additives,\" EFSA Journal, vol. 14, no. 3, p. 4433, 2016. DOI: 10.2903/j.efsa.2016.4433",
    "[6] EFSA FAF Panel, \"Opinion on the follow-up of the re-evaluation of sorbic acid (E200) and potassium sorbate (E202) as food additives,\" EFSA Journal, vol. 17, no. 6, p. 5625, 2019. DOI: 10.2903/j.efsa.2019.5625",
    "[7] EFSA ANS Panel, \"Re-evaluation of potassium nitrite (E 249), sodium nitrite (E 250), sodium nitrate (E 251) and potassium nitrate (E 252) as food additives,\" EFSA Journal, vol. 15, no. 6, p. 4786, 2017. DOI: 10.2903/j.efsa.2017.4786",
    "[8] RÃ¨glement (CE) nÂ° 1333/2008 du Parlement europÃ©en et du Conseil du 16 dÃ©cembre 2008 sur les additifs alimentaires. Journal officiel de l'Union europÃ©enne, L 354, pp. 16â€“33, 31 dÃ©c. 2008.",
    "[9] RÃ¨glement (UE) nÂ° 1169/2011 du Parlement europÃ©en et du Conseil du 25 octobre 2011 concernant l'information des consommateurs sur les denrÃ©es alimentaires. Journal officiel de l'Union europÃ©enne, L 304, pp. 18â€“63, 22 nov. 2011.",
    "[10] Open Food Facts contributors, \"Open Food Facts Additives Taxonomy,\" GitHub repository, openfoodfacts/openfoodfacts-server, 2024. [En ligne]. Disponible : https://github.com/openfoodfacts/openfoodfacts-server. Licence : ODbL 1.0.",
    "[11] J. S. Vitter, \"Random sampling with a reservoir,\" ACM Transactions on Mathematical Software (TOMS), vol. 11, no. 1, pp. 37â€“57, mars 1985.",
    "[12] J. H. Lee, R. Park, S. Kim, \"EasyOCR: Ready-to-use OCR with 80+ supported languages,\" GitHub, JaidedAI/EasyOCR, 2020. [En ligne]. Disponible : https://github.com/JaidedAI/EasyOCR. Licence : Apache 2.0.",
    "[13] R. Smith, \"An Overview of the Tesseract OCR Engine,\" in Proc. 9th International Conference on Document Analysis and Recognition (ICDAR), Curitiba, Brazil, 2007, vol. 2, pp. 629â€“633.",
    "[14] O. Russakovsky et al., \"ImageNet Large Scale Visual Recognition Challenge,\" International Journal of Computer Vision (IJCV), vol. 115, no. 3, pp. 211â€“252, 2015.",
    "[15] S. Zagoruyko, N. Komodakis, \"Wide Residual Networks,\" in Proc. British Machine Vision Conference (BMVC), York, UK, 2016.",
    "[16] F. Chollet, Deep Learning with Python, 2nd ed. Shelter Island, NY, USA: Manning Publications, 2021.",
    "[17] S. RamÃ­rez, \"FastAPI Documentation,\" Tiangolo, 2024. [En ligne]. Disponible : https://fastapi.tiangolo.com",
]

for ref in refs:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(6)
    p.paragraph_format.left_indent  = Pt(24)
    p.paragraph_format.first_line_indent = Pt(-24)
    p.paragraph_format.line_spacing = Pt(14)
    run = p.add_run(ref)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(11)

add_page_break()
print("RÃ©fÃ©rences done.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# ANNEXES
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
add_heading("ANNEXES", level=1)

# --- Annexe A ---
add_heading("Annexe A â€” Extrait de code : Service OCR (ocr_service.py)", level=2)
add_paragraph(
    "La fonction suivante constitue le point d'entrÃ©e du service OCR. Elle orchestre l'appel Ã  EasyOCR, "
    "Ã©value la qualitÃ© du rÃ©sultat via la gate ingrÃ©dients, et dÃ©clenche le fallback Tesseract si nÃ©cessaire.",
    size=12
)

# Code block via monospace paragraph
code_a = """\
async def extract_text_from_image(image_bytes: bytes) -> OCRResult:
    \"\"\"
    Primary entry point for OCR extraction.
    1. Try EasyOCR (fr+en).
    2. Compute ingredient_score on the raw text.
    3. If score < INGREDIENT_GATE_THRESHOLD (3), try Tesseract fallback.
    4. Return OCRResult with quality_note if score remains low.
    \"\"\"
    # -- EasyOCR pass --
    reader = get_easyocr_reader()          # cached singleton
    results = reader.readtext(image_bytes, detail=0, paragraph=True)
    easy_text = " ".join(results)
    easy_score = compute_ingredient_score(easy_text)

    if easy_score >= INGREDIENT_GATE_THRESHOLD:
        return OCRResult(
            text=easy_text,
            uncertain=False,
            ingredient_line_found=True,
            quality_note=None,
        )

    # -- Tesseract fallback --
    tess_text = _run_tesseract(image_bytes)   # PSM 3 then PSM 6
    tess_score = compute_ingredient_score(tess_text)
    best_text  = tess_text if tess_score > easy_score else easy_text
    best_score = max(tess_score, easy_score)

    return OCRResult(
        text=best_text,
        uncertain=True,
        ingredient_line_found=best_score > 0,
        quality_note="Lecture potentiellement partielle â€” rÃ©sultat Ã  vÃ©rifier."
                     if best_score < INGREDIENT_GATE_THRESHOLD else None,
    )"""

p_code = doc.add_paragraph()
p_code.paragraph_format.space_before = Pt(6)
p_code.paragraph_format.space_after  = Pt(6)
p_code.paragraph_format.left_indent  = Cm(1)
run_c = p_code.add_run(code_a)
run_c.font.name = 'Courier New'
run_c.font.size = Pt(9)

doc.add_paragraph()

# --- Annexe B ---
add_heading("Annexe B â€” Extrait de code : Pipeline PatchCore (model.py)", level=2)
add_paragraph(
    "La mÃ©thode extract() du FeatureExtractor effectue l'extraction des descripteurs de patches "
    "depuis le backbone WideResNet-50-2 aux couches layer2 et layer3.",
    size=12
)

code_b = """\
class FeatureExtractor:
    def __init__(self, backbone: nn.Module, layers: list[str], pool_kernel: int = 3):
        self.backbone   = backbone
        self.layers     = layers          # ['layer2', 'layer3']
        self.pool_kernel = pool_kernel    # 3Ã—3 average pooling
        self._features: dict[str, Tensor] = {}
        self._register_hooks()

    def extract(self, x: Tensor) -> Tensor:
        \"\"\"
        Returns: Tensor of shape [N_patches, feature_dim]
        where N_patches = H_target * W_target (default 784 = 28*28)
        and   feature_dim = 512 + 1024 = 1536
        \"\"\"
        self._features.clear()
        with torch.no_grad():
            _ = self.backbone(x)

        # Upsample layer3 (14Ã—14) â†’ layer2 resolution (28Ã—28)
        f2 = self._features['layer2']   # [B, 512, 28, 28]
        f3 = F.interpolate(
            self._features['layer3'],   # [B, 1024, 14, 14]
            size=f2.shape[-2:],
            mode='bilinear',
            align_corners=False
        )                               # [B, 1024, 28, 28]

        # Average pool 3Ã—3 on each feature map
        pad = self.pool_kernel // 2
        f2 = F.avg_pool2d(f2, kernel_size=self.pool_kernel, stride=1, padding=pad)
        f3 = F.avg_pool2d(f3, kernel_size=self.pool_kernel, stride=1, padding=pad)

        # Concatenate and reshape â†’ [B * H * W, feature_dim]
        features = torch.cat([f2, f3], dim=1)   # [B, 1536, 28, 28]
        B, C, H, W = features.shape
        return features.permute(0, 2, 3, 1).reshape(B * H * W, C)"""

p_code2 = doc.add_paragraph()
p_code2.paragraph_format.space_before = Pt(6)
p_code2.paragraph_format.space_after  = Pt(6)
p_code2.paragraph_format.left_indent  = Cm(1)
run_c2 = p_code2.add_run(code_b)
run_c2.font.name = 'Courier New'
run_c2.font.size = Pt(9)

doc.add_paragraph()

# --- Annexe C ---
add_heading("Annexe C â€” Instructions d'installation et de lancement", level=2)
add_paragraph(
    "Les commandes suivantes permettent d'installer les dÃ©pendances et de lancer le serveur sur Windows.",
    size=12
)

code_c = """\
# 1. Cloner le projet
git clone <url-du-dÃ©pÃ´t>
cd innovation

# 2. Installer les dÃ©pendances Python (dans un venv recommandÃ©)
pip install easyocr --no-deps
pip install scikit-image
pip install -r backend/requirements.txt

# 3. Installer Tesseract 5 (Windows)
#    TÃ©lÃ©charger l'installeur UB-Mannheim :
#    https://github.com/UB-Mannheim/tesseract/wiki
#    Pendant l'installation, cocher "French language data"
#    Ou tÃ©lÃ©charger fra.traineddata manuellement â†’ TESSDATA_PREFIX
#    Exemple : C:\\Program Files\\Tesseract-OCR\\tessdata\\

# 4. Configurer le fichier .env
cp backend/.env.example backend/.env
# Ã‰diter backend/.env :
#   TESSERACT_CMD=C:\\Program Files\\Tesseract-OCR\\tesseract.exe
#   MEMORY_BANK_PATH=app/ml/weights/pcb1_memory_bank.pth
#   THRESHOLD_PATH=app/ml/weights/pcb1_threshold.json

# 5. Lancer le serveur
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 6. Ouvrir les interfaces dans le navigateur
#    Analyse PCB      : http://127.0.0.1:8000/ui/inspection.html
#    Analyse Ã©tiquette: http://127.0.0.1:8000/ui/ingredients.html
#    Documentation API: http://127.0.0.1:8000/docs

# 7. ExÃ©cuter les tests automatisÃ©s
cd backend
python -m pytest tests/ -v
# RÃ©sultat attendu : 180 passed"""

p_code3 = doc.add_paragraph()
p_code3.paragraph_format.space_before = Pt(6)
p_code3.paragraph_format.space_after  = Pt(6)
p_code3.paragraph_format.left_indent  = Cm(1)
run_c3 = p_code3.add_run(code_c)
run_c3.font.name = 'Courier New'
run_c3.font.size = Pt(9)

doc.add_paragraph()

# --- Annexe D ---
add_heading("Annexe D â€” RÃ©sultats complets de l'Ã©valuation PCB", level=2)
add_paragraph(
    "Tableau rÃ©capitulatif de l'ensemble des mÃ©triques d'Ã©valuation du module PCB obtenues "
    "sur le dataset VisA pcb1 avec le Protocole A (seed=42).",
    size=12
)
make_table(
    ["MÃ©trique", "Valeur", "Description"],
    [
        ("AUROC image-level",  "0,8921", "Aire sous la courbe ROC au niveau image"),
        ("AU-PR image-level",  "0,8784", "Aire sous la courbe prÃ©cision-rappel au niveau image"),
        ("Rappel (Recall)",    "0,75",   "75 anomalies dÃ©tectÃ©es sur 100 (seuil p95)"),
        ("PrÃ©cision",          "0,7812", "75 TP sur 96 prÃ©dictions positives"),
        ("F2-score",           "0,756",  "Harmonique pondÃ©rant le rappel Ã— 2"),
        ("FPR",                "0,21",   "21 faux positifs sur 100 normaux"),
        ("TP",                 "75",     "Anomalies correctement dÃ©tectÃ©es"),
        ("FP",                 "21",     "Normaux incorrectement classÃ©s comme anomalies"),
        ("TN",                 "79",     "Normaux correctement classÃ©s"),
        ("FN",                 "25",     "Anomalies manquÃ©es"),
        ("Pixel AUROC",        "0,9942", "Localisation pixel-level : excellent"),
        ("Pixel AU-PR",        "0,8179", "PrÃ©cision-rappel pixel-level"),
        ("Fit time",           "218 s",  "DurÃ©e d'ajustement de la banque mÃ©moire"),
        ("Peak RSS",           "677 Mo", "MÃ©moire physique au pic d'utilisation"),
        ("Bank size (disque)", "37,4 Mo","Taille du fichier .pth de la banque"),
        ("k (coreset)",        "6 381",  "Nombre de vecteurs dans la banque mÃ©moire"),
        ("Threshold",          "2,4194", "Seuil de dÃ©cision (percentile 95, calibration)"),
        ("Calib. min score",   "1,87",   "Score minimum sur 90 images de calibration"),
        ("Calib. max score",   "2,67",   "Score maximum sur 90 images de calibration"),
        ("Calib. mean",        "2,18",   "Score moyen de calibration"),
        ("Calib. std",         "0,14",   "Ã‰cart-type des scores de calibration"),
    ],
    col_widths=[4.5, 2.5, 9.5]
)

doc.add_paragraph()
add_paragraph(
    "Note : ces rÃ©sultats ont Ã©tÃ© obtenus en mode CPU-only (Intel, Windows 10, 15,67 Go RAM), "
    "avec un coreset par rÃ©servoir alÃ©atoire (ratio=0,01) et une recherche NearestNeighbors "
    "brute-force (scikit-learn). L'implÃ©mentation de rÃ©fÃ©rence PatchCore (FAISS + coreset glouton + GPU) "
    "obtient un AUROC de 0,996 sur la mÃªme catÃ©gorie pcb1.",
    size=11
)

print("Annexes done.")

# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# SAVE
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
doc.save(OUTPUT_PATH)
size_mb = os.path.getsize(OUTPUT_PATH) / (1024 * 1024)
print(f"\nâœ… Document saved: {OUTPUT_PATH}")
print(f"   File size: {size_mb:.2f} MB")
print("   Sections written:")
sections_written = [
    "Page de garde", "RÃ©sumÃ© (FR)", "Abstract (EN)", "Mots-clÃ©s / Keywords",
    "Liste des abrÃ©viations (23 entries)", "Table des matiÃ¨res (placeholder)",
    "Liste des figures (10)", "Liste des tableaux (6)",
    "Introduction gÃ©nÃ©rale (7 paragraphs)",
    "Chapitre 1 â€” Contexte & gestion (13 sections)",
    "Chapitre 2 â€” Fondements thÃ©oriques (9 sections)",
    "Chapitre 3 â€” Approche mÃ©thodologique (6 sections)",
    "Chapitre 4 â€” RÃ©sultats & expÃ©rimentation (9 sections)",
    "Chapitre 5 â€” Conception & architecture (9 sections)",
    "Chapitre 6 â€” Outils & technologies (9 sections)",
    "Conclusion gÃ©nÃ©rale",
    "RÃ©fÃ©rences bibliographiques (17 refs, IEEE style)",
    "Annexe A â€” Code OCR service",
    "Annexe B â€” Code PatchCore FeatureExtractor",
    "Annexe C â€” Instructions d'installation",
    "Annexe D â€” RÃ©sultats complets PCB (21 metrics)",
]
for s in sections_written:
    print(f"   âœ“ {s}")

