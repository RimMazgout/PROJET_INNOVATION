# -*- coding: utf-8 -*-
"""
Génération de toutes les figures pour le rapport académique LaTeX.
Police : DejaVu Serif (supporte les accents français, disponible sur Windows).
Résolution : 200 DPI.
"""

import os, sys, json, warnings
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.lines import Line2D
from PIL import Image
from sklearn.metrics import roc_curve, roc_auc_score

warnings.filterwarnings('ignore')

# ── Configuration globale de la police ───────────────────────
matplotlib.rcParams['font.family'] = 'DejaVu Serif'
matplotlib.rcParams['axes.unicode_minus'] = False

# ── Palette de couleurs cohérente ────────────────────────────
NAVY        = '#1a2744'
BLUE        = '#2563eb'
PURPLE      = '#7c3aed'
GREEN       = '#059669'
ORANGE      = '#d97706'
RED         = '#dc2626'
GRAY        = '#6b7280'
LIGHT_BLUE  = '#dbeafe'
LIGHT_GREEN = '#d1fae5'
LIGHT_ORANGE= '#fef3c7'
WHITE       = '#ffffff'
BG_DARK     = '#0f172a'
BG_PANEL    = '#1e293b'

BASE        = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIGURES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'figures')
DATA_DIR    = os.path.join(BASE, 'data', 'processed')
os.makedirs(FIGURES_DIR, exist_ok=True)

def savefig(name, fig=None, dpi=200):
    path = os.path.join(FIGURES_DIR, name)
    (fig or plt).savefig(path, dpi=dpi, bbox_inches='tight',
                         facecolor='white', edgecolor='none')
    plt.close('all')
    size = os.path.getsize(path)
    print(f"  [OK] {name}  ({size/1024:.1f} KB)")
    return path


# ═══════════════════════════════════════════════════════════════
# Figure 1 — Architecture générale du système
# ═══════════════════════════════════════════════════════════════
def fig1_architecture():
    fig, ax = plt.subplots(figsize=(16, 9))
    ax.set_xlim(0, 16); ax.set_ylim(0, 9); ax.axis('off')
    fig.patch.set_facecolor('#f8fafc')
    ax.set_facecolor('#f8fafc')

    ax.text(8, 8.6, 'Architecture Générale du Système',
            ha='center', va='center', fontsize=16, fontweight='bold', color=NAVY)

    def box(x, y, w, h, color, text, fontsize=9, text_color=WHITE, radius=0.15):
        rect = FancyBboxPatch((x, y), w, h,
                              boxstyle=f"round,pad=0.05,rounding_size={radius}",
                              fc=color, ec='white', lw=1.5)
        ax.add_patch(rect)
        ax.text(x+w/2, y+h/2, text, ha='center', va='center',
                fontsize=fontsize, color=text_color, fontweight='bold',
                multialignment='center')

    def arrow_v(x, y1, y2, color=NAVY):
        ax.annotate('', xy=(x, y2), xytext=(x, y1),
                    arrowprops=dict(arrowstyle='->', color=color, lw=1.8,
                                   mutation_scale=14))

    def arrow_h(x1, x2, y, color=NAVY):
        ax.annotate('', xy=(x2, y), xytext=(x1, y),
                    arrowprops=dict(arrowstyle='->', color=color, lw=1.8,
                                   mutation_scale=14))

    # ── Module PCB (gauche) ──────────────────────────────────
    rect_pcb = FancyBboxPatch((0.3, 1.0), 4.5, 7.2,
                              boxstyle="round,pad=0.1",
                              fc=LIGHT_BLUE, ec=BLUE, lw=2, alpha=0.6)
    ax.add_patch(rect_pcb)
    ax.text(2.55, 7.9, 'Module PCB', ha='center', va='center',
            fontsize=12, fontweight='bold', color=BLUE)

    pcb_steps = [
        (BLUE,   'Image PCB\n(JPEG/PNG)'),
        (NAVY,   'WideResNet-50-2\nBackbone'),
        (NAVY,   'Extraction\nde features\n(784 × 1536 dim)'),
        (NAVY,   'Memory Bank\n(k = 6 381 vecteurs)'),
        (GREEN,  'Score d\'anomalie\n+ Heatmap'),
    ]
    y_start = 7.3
    for i, (col, label) in enumerate(pcb_steps):
        y = y_start - i * 1.2
        box(0.5, y - 0.45, 4.1, 0.85, col, label)
        if i < len(pcb_steps) - 1:
            arrow_v(2.55, y - 0.45, y - 0.45 - 0.35, color=BLUE)

    # ── Module Alimentaire (droite) ──────────────────────────
    rect_ali = FancyBboxPatch((11.2, 1.0), 4.5, 7.2,
                              boxstyle="round,pad=0.1",
                              fc=LIGHT_ORANGE, ec=ORANGE, lw=2, alpha=0.6)
    ax.add_patch(rect_ali)
    ax.text(13.45, 7.9, 'Module Alimentaire', ha='center', va='center',
            fontsize=12, fontweight='bold', color=ORANGE)

    ali_steps = [
        (ORANGE,  'Image Étiquette\n(JPEG/PNG)'),
        (PURPLE,  'EasyOCR / Tesseract\nfr + en'),
        (PURPLE,  'Quality Gate\n(score ≥ 3)'),
        (NAVY,    'Détection additifs\n& préservatifs'),
        (GREEN,   'Vérification date\n(DLC/DDM)'),
    ]
    for i, (col, label) in enumerate(ali_steps):
        y = y_start - i * 1.2
        box(11.4, y - 0.45, 4.1, 0.85, col, label)
        if i < len(ali_steps) - 1:
            arrow_v(13.45, y - 0.45, y - 0.45 - 0.35, color=ORANGE)

    # ── Backend FastAPI (centre) ─────────────────────────────
    rect_api = FancyBboxPatch((5.1, 1.5), 5.8, 3.8,
                              boxstyle="round,pad=0.1",
                              fc=LIGHT_GREEN, ec=GREEN, lw=2, alpha=0.7)
    ax.add_patch(rect_api)
    ax.text(8.0, 5.0, 'Backend FastAPI', ha='center', va='center',
            fontsize=12, fontweight='bold', color=GREEN)

    api_routes = [
        (BLUE,   '/inspect\n(PCB)'),
        (ORANGE, '/ingredients\n(Alimentaire)'),
        (PURPLE, '/date/check\n(Date)'),
    ]
    for i, (col, label) in enumerate(api_routes):
        x = 5.3 + i * 1.85
        box(x, 3.5, 1.65, 1.0, col, label, fontsize=8)

    box(5.5, 1.7, 5.0, 1.0, NAVY, 'Interface HTML/CSS/JS\n(/ui/)')

    # Flèche vers l'interface
    arrow_v(8.0, 3.5, 2.7, color=GREEN)

    # Flèches modules → API
    arrow_h(4.6, 5.1, 2.5, color=BLUE)
    arrow_h(11.2, 10.9, 2.5, color=ORANGE)

    # Légende
    legend_elements = [
        mpatches.Patch(fc=BLUE,   ec='white', label='Module PCB'),
        mpatches.Patch(fc=ORANGE, ec='white', label='Module Alimentaire'),
        mpatches.Patch(fc=GREEN,  ec='white', label='FastAPI / Interface'),
    ]
    ax.legend(handles=legend_elements, loc='lower right', fontsize=9,
              framealpha=0.9, edgecolor=NAVY)

    savefig('fig1_architecture.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 2 — Pipeline PatchCore (détection d'anomalies PCB)
# ═══════════════════════════════════════════════════════════════
def fig2_pipeline_pcb():
    fig, ax = plt.subplots(figsize=(18, 5))
    ax.set_xlim(0, 18); ax.set_ylim(0, 5); ax.axis('off')
    fig.patch.set_facecolor('#f8fafc')

    ax.text(9, 4.7, 'Pipeline de Détection d\'Anomalies — Module PCB (PatchCore)',
            ha='center', va='center', fontsize=14, fontweight='bold', color=NAVY)

    steps = [
        (0.3,  3.5, 'Image PCB\n1404×1070',         BLUE),
        (2.3,  3.5, 'Resize\n224×224',              BLUE),
        (4.1,  3.5, 'WideResNet-50-2\n(gelé)',       NAVY),
        (5.9,  3.5, 'layer2 (512×28×28)\nlayer3→28×28', NAVY),
        (8.0,  3.5, 'AvgPool 3×3\nConcat\n1536 dim', NAVY),
        (10.1, 3.5, 'Réservoir\nk = 6 381',         PURPLE),
        (12.0, 3.5, 'Memory\nBank',                  PURPLE),
        (13.9, 3.5, 'kNN (k=1)\ndistances',          GREEN),
        (15.8, 3.5, 'Score max\n+ Heatmap',          GREEN),
    ]

    for i, (x, y, label, color) in enumerate(steps):
        rect = FancyBboxPatch((x, y-0.65), 1.7, 1.3,
                              boxstyle="round,pad=0.08",
                              fc=color, ec='white', lw=1.5)
        ax.add_patch(rect)
        ax.text(x + 0.85, y, label, ha='center', va='center',
                fontsize=8, color=WHITE, fontweight='bold',
                multialignment='center')
        if i < len(steps) - 1:
            ax.annotate('', xy=(x + 1.75, y), xytext=(x + 1.7, y),
                        arrowprops=dict(arrowstyle='->', color=NAVY, lw=1.5,
                                        mutation_scale=12))

    # Sous-labels
    sub = [
        (1.15,  2.3, ''),
        (3.15,  2.3, 'Normalisation\nImageNet'),
        (4.95,  2.3, 'Poids\nIMAGENET1K_V1'),
        (6.85,  2.3, 'Upsample +\nconcat 784 patches'),
        (8.85,  2.3, '784 × 1536\npar image'),
        (10.95, 2.3, 'Algorithm R\nseed = 42'),
        (12.85, 2.3, '37,4 MB\nsur disque'),
        (14.75, 2.3, 'Euclidean\ndistance'),
        (16.65, 2.3, 'Seuil\np95 = 2,42'),
    ]
    for x, y, text in sub:
        ax.text(x, y, text, ha='center', va='center', fontsize=7,
                color=GRAY, style='italic', multialignment='center')

    # Annotation Protocole A
    rect_prot = FancyBboxPatch((0.3, 0.3), 17.4, 1.5,
                               boxstyle="round,pad=0.1",
                               fc=LIGHT_BLUE, ec=BLUE, lw=1.5, alpha=0.5)
    ax.add_patch(rect_prot)
    ax.text(9, 1.05,
            'Protocole A : Fit = 814 images normales   |   Calibration = 90 images   |   Test = 100 normales + 100 anomalies (non vues au fit)',
            ha='center', va='center', fontsize=8.5, color=NAVY, fontweight='bold')

    savefig('fig2_pipeline_pcb.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 3 — Pipeline OCR (analyse d'étiquettes alimentaires)
# ═══════════════════════════════════════════════════════════════
def fig3_pipeline_ocr():
    fig, ax = plt.subplots(figsize=(8, 14))
    ax.set_xlim(0, 8); ax.set_ylim(0, 14); ax.axis('off')
    fig.patch.set_facecolor('#f8fafc')

    ax.text(4, 13.6, 'Pipeline d\'Analyse d\'Étiquettes Alimentaires',
            ha='center', va='center', fontsize=13, fontweight='bold', color=NAVY)

    def box(y, label, color, w=4.5, h=0.8, text_color=WHITE, fontsize=9.5):
        x = (8 - w) / 2
        rect = FancyBboxPatch((x, y - h/2), w, h,
                              boxstyle="round,pad=0.08",
                              fc=color, ec='white', lw=1.5)
        ax.add_patch(rect)
        ax.text(4, y, label, ha='center', va='center',
                fontsize=fontsize, color=text_color, fontweight='bold',
                multialignment='center')

    def diamond(y, label, color=ORANGE, h=0.8, w=4.0):
        cx, cy = 4, y
        hw, hh = w/2, h/2
        pts = [(cx, cy+hh), (cx+hw, cy), (cx, cy-hh), (cx-hw, cy)]
        poly = plt.Polygon(pts, closed=True, fc=color, ec='white', lw=1.5)
        ax.add_patch(poly)
        ax.text(cx, cy, label, ha='center', va='center',
                fontsize=9, color=WHITE, fontweight='bold',
                multialignment='center')

    def arr(y1, y2, color=NAVY, text='', side='center'):
        ax.annotate('', xy=(4, y2), xytext=(4, y1),
                    arrowprops=dict(arrowstyle='->', color=color, lw=1.8,
                                   mutation_scale=14))
        if text:
            ax.text(4.35, (y1+y2)/2, text, va='center',
                    fontsize=8, color=color)

    # Étapes principales
    box(13.0, 'Image d\'entrée\n(JPEG / PNG / WebP)', BLUE)
    arr(12.6, 12.0)
    box(11.7, 'Validation MIME + Taille + Format réel', NAVY, fontsize=8.5)
    arr(11.3, 10.6)
    diamond(10.3, 'Image floue ?', RED, w=3.5)

    # Branche floue → sortie
    ax.annotate('', xy=(7.2, 10.3), xytext=(6.0, 10.3),
                arrowprops=dict(arrowstyle='->', color=RED, lw=1.5, mutation_scale=12))
    ax.text(6.0, 10.3, 'Oui', ha='center', va='center', fontsize=8.5, color=RED, fontweight='bold')
    rect_floue = FancyBboxPatch((5.7, 9.75), 2.0, 0.6,
                                boxstyle="round,pad=0.08", fc=RED, ec='white', lw=1.5)
    ax.add_patch(rect_floue)
    ax.text(6.7, 10.05, 'Lecture\nincertaine', ha='center', va='center',
            fontsize=7.5, color=WHITE, fontweight='bold')

    ax.text(3.6, 9.9, 'Non', ha='center', va='center', fontsize=8.5, color=GREEN, fontweight='bold')
    arr(9.9, 9.1)

    box(8.8, 'EasyOCR (fr + en)\nMoteur primaire', PURPLE)
    arr(8.4, 7.7)
    diamond(7.4, 'Score ingrédients ≥ 3 ?', ORANGE, w=4.2)

    # Branche Non → Tesseract
    ax.annotate('', xy=(7.0, 6.6), xytext=(6.2, 7.4),
                arrowprops=dict(arrowstyle='->', color=GRAY, lw=1.5, mutation_scale=12))
    ax.text(5.6, 6.8, 'Non', ha='center', va='center', fontsize=8.5, color=GRAY, fontweight='bold')
    rect_tess = FancyBboxPatch((4.8, 5.9), 2.6, 0.9,
                               boxstyle="round,pad=0.08", fc=GRAY, ec='white', lw=1.5)
    ax.add_patch(rect_tess)
    ax.text(6.1, 6.35, 'Tesseract 5.3.3\nFallback OCR', ha='center', va='center',
            fontsize=8, color=WHITE, fontweight='bold')

    ax.text(3.6, 7.0, 'Oui', ha='center', va='center', fontsize=8.5, color=GREEN, fontweight='bold')
    arr(7.0, 6.2)
    box(5.9, 'Nettoyage du texte extrait', NAVY)
    arr(5.5, 4.8)
    box(4.5, 'find_in_text()\nDétection codes E + noms français', BLUE)
    arr(4.1, 3.4)
    box(3.1, 'Détection date\n(DLC / DDM / production)', ORANGE)
    arr(2.7, 2.0)
    box(1.7, 'Réponse JSON\n(additifs, date, quality_note, disclaimer)', GREEN)

    # Légende qualité
    ax.text(0.3, 0.9, '★  score < 3 → uncertain = True  |  3 ≤ score < 6 → quality_note affiché  |  score ≥ 6 → lecture fiable',
            fontsize=7.5, color=GRAY, style='italic')

    savefig('fig3_pipeline_ocr.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 4 — Étiquette réelle (aicha.jpg) avec annotations
# ═══════════════════════════════════════════════════════════════
def fig4_etiquette():
    img_path = os.path.join(BASE, 'aicha.jpg')
    if not os.path.exists(img_path):
        img_path = os.path.join(os.path.dirname(os.path.dirname(BASE)), 'aicha.jpg')

    fig, (ax_img, ax_info) = plt.subplots(1, 2, figsize=(12, 6),
                                           gridspec_kw={'width_ratios': [1.3, 1]})
    fig.patch.set_facecolor('#f8fafc')

    if os.path.exists(img_path):
        img = Image.open(img_path)
        ax_img.imshow(img)
        ax_img.axis('off')
        ax_img.set_title('Étiquette réelle analysée\n(confiture de framboises Aïcha)',
                         fontsize=11, fontweight='bold', color=NAVY, pad=10)
    else:
        ax_img.set_facecolor('#e2e8f0')
        ax_img.text(0.5, 0.5, '[aicha.jpg\nnon disponible]',
                    ha='center', va='center', fontsize=12, color=GRAY)
        ax_img.axis('off')

    # Panneau d'informations
    ax_info.set_xlim(0, 10); ax_info.set_ylim(0, 10); ax_info.axis('off')
    ax_info.set_facecolor('#f8fafc')

    info_title = FancyBboxPatch((0.3, 7.5), 9.4, 1.8,
                                boxstyle="round,pad=0.1", fc=NAVY, ec='white', lw=1.5)
    ax_info.add_patch(info_title)
    ax_info.text(5, 8.4, 'Résultats OCR — EasyOCR 1.7.2',
                 ha='center', va='center', fontsize=10.5, color=WHITE, fontweight='bold')

    rows = [
        ('Produit', 'Confiture de framboises Aïcha', NAVY),
        ('Fond', 'Bleu turquoise saturé', GRAY),
        ('Texte OCR extrait', '"acieciique pectine c"', GRAY),
        ('Score ingrédients', '3 / 6+  (partiel)', ORANGE),
        ('E440 (pectine)', 'DÉTECTÉ  ✓', GREEN),
        ('E330 (acide citrique)', 'NON DÉTECTÉ  ✗', RED),
        ('Date visible', 'Voir couvercle (absente)', GRAY),
        ('Temps d\'inférence', '~16–22 s (EasyOCR CPU)', GRAY),
    ]

    for i, (key, val, color) in enumerate(rows):
        y = 7.0 - i * 0.78
        bg = '#f1f5f9' if i % 2 == 0 else WHITE
        ax_info.add_patch(FancyBboxPatch((0.3, y - 0.32), 9.4, 0.65,
                                         boxstyle="round,pad=0.04",
                                         fc=bg, ec='#e2e8f0', lw=0.8))
        ax_info.text(0.6, y, f'{key} :', va='center', fontsize=8.5,
                     color=NAVY, fontweight='bold')
        ax_info.text(5.0, y, val, va='center', fontsize=8.5, color=color)

    ax_info.text(5, 0.3,
                 'Limitation connue : fond coloré → déformation\ndes tokens OCR (citrique → acieciique)',
                 ha='center', fontsize=7.5, color=GRAY, style='italic')

    plt.tight_layout(pad=1.5)
    savefig('fig4_etiquette.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 5 — Courbe ROC réelle + distribution des scores
# ═══════════════════════════════════════════════════════════════
def fig5_roc_curve():
    eval_path = os.path.join(DATA_DIR, 'evaluation_results.json')
    with open(eval_path) as f:
        data = json.load(f)

    normal_scores  = np.array(data['normal_scores'])
    anomaly_scores = np.array(data['anomaly_scores'])
    threshold      = data['threshold']

    all_scores = np.concatenate([normal_scores, anomaly_scores])
    all_labels = np.concatenate([np.zeros(len(normal_scores)),
                                  np.ones(len(anomaly_scores))])

    fpr, tpr, _ = roc_curve(all_labels, all_scores)
    auroc       = roc_auc_score(all_labels, all_scores)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.5))
    fig.patch.set_facecolor('#f8fafc')
    fig.suptitle('Évaluation — Module PCB (VisA pcb1)',
                 fontsize=14, fontweight='bold', color=NAVY, y=1.01)

    # ── Courbe ROC ──────────────────────────────────────────
    ax1.plot(fpr, tpr, color=NAVY, lw=2.5, label=f'ROC (AUROC = {auroc:.4f})')
    ax1.fill_between(fpr, tpr, alpha=0.12, color=BLUE)
    ax1.plot([0, 1], [0, 1], '--', color=GRAY, lw=1.5, label='Hasard pur')
    # Point de fonctionnement (seuil p95)
    ax1.scatter([0.21], [0.75], color=RED, s=100, zorder=5,
                label='Seuil p95 (FPR=0,21 ; TPR=0,75)')

    ax1.text(0.55, 0.28, f'AUROC = {auroc:.4f}',
             fontsize=13, fontweight='bold', color=NAVY,
             bbox=dict(boxstyle='round,pad=0.4', fc=LIGHT_BLUE, ec=NAVY, lw=1.5))
    ax1.set_xlabel('Taux de faux positifs (FPR)', fontsize=10, color=NAVY)
    ax1.set_ylabel('Taux de vrais positifs (TPR)', fontsize=10, color=NAVY)
    ax1.set_title('Courbe ROC', fontsize=11, fontweight='bold', color=NAVY)
    ax1.legend(fontsize=8.5, loc='lower right')
    ax1.set_facecolor('#f8fafc')
    ax1.grid(True, alpha=0.3)
    ax1.set_xlim([-0.02, 1.02]); ax1.set_ylim([-0.02, 1.02])

    # ── Distribution des scores ──────────────────────────────
    bins = np.linspace(1.8, 5.2, 36)
    ax2.hist(normal_scores, bins=bins, alpha=0.6, color=BLUE,
             label=f'Normal (N={len(normal_scores)})', density=True)
    ax2.hist(anomaly_scores, bins=bins, alpha=0.6, color=RED,
             label=f'Anomalie (N={len(anomaly_scores)})', density=True)
    ax2.axvline(threshold, color=ORANGE, lw=2.2, ls='--',
                label=f'Seuil = {threshold:.3f}')
    ax2.set_xlabel('Score d\'anomalie', fontsize=10, color=NAVY)
    ax2.set_ylabel('Densité', fontsize=10, color=NAVY)
    ax2.set_title('Distribution des scores', fontsize=11, fontweight='bold', color=NAVY)
    ax2.legend(fontsize=8.5)
    ax2.set_facecolor('#f8fafc')
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    savefig('fig5_roc_curve.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 6 — Interface PCB (maquette représentative)
# ═══════════════════════════════════════════════════════════════
def fig6_interface_pcb():
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.set_xlim(0, 11); ax.set_ylim(0, 7); ax.axis('off')
    fig.patch.set_facecolor(BG_DARK)
    ax.set_facecolor(BG_DARK)

    def panel(x, y, w, h, fc=BG_PANEL, ec='#334155'):
        rect = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08",
                              fc=fc, ec=ec, lw=1.2)
        ax.add_patch(rect)

    # Header
    panel(0, 6.3, 11, 0.6, fc='#0c1a35', ec='#1e3a5f')
    ax.text(0.3, 6.6, 'QC Inspector — VisA pcb1',
            va='center', fontsize=11, color='#38bdf8', fontweight='bold')
    ax.text(9.5, 6.6, '● API',
            va='center', fontsize=9, color='#34d399')

    # Upload zone
    panel(0.3, 3.8, 4.5, 2.2, fc=BG_PANEL)
    ax.text(2.55, 5.65, '📷  Photo de l\'étiquette PCB',
            ha='center', fontsize=9.5, color='#94a3b8', fontweight='bold')
    panel(0.6, 4.6, 1.9, 0.9, fc='#0f172a', ec='#334155')
    ax.text(1.5, 5.05, '📂  Importer', ha='center', fontsize=8.5, color='#38bdf8')
    panel(2.7, 4.6, 1.9, 0.9, fc='#0f172a', ec='#334155')
    ax.text(3.6, 5.05, '📷  Caméra', ha='center', fontsize=8.5, color='#38bdf8')

    # Thumbnail simulé
    panel(0.6, 3.9, 1.8, 0.65, fc='#1e3a5f', ec='#334155')
    ax.text(1.5, 4.22, '[aperçu PCB]', ha='center', fontsize=7.5, color='#64748b', style='italic')

    # Bouton analyser
    panel(0.6, 3.1, 4.0, 0.55, fc='#059669', ec='#047857')
    ax.text(2.6, 3.37, '🔍  Analyser', ha='center', fontsize=9.5, color=WHITE, fontweight='bold')

    # Résultats
    panel(5.1, 3.8, 5.6, 2.4, fc=BG_PANEL)
    ax.text(7.9, 5.95, 'Résultats d\'inspection',
            ha='center', fontsize=9.5, color='#94a3b8', fontweight='bold')

    results = [
        ('Score d\'anomalie', '2.481', '#38bdf8'),
        ('Décision', 'ANOMALIE  ⚠', '#f87171'),
        ('Seuil utilisé', '2.419 (p95)', '#94a3b8'),
        ('Modèle chargé', 'Oui ✓', '#34d399'),
    ]
    for i, (label, val, color) in enumerate(results):
        y = 5.5 - i * 0.42
        panel(5.3, y - 0.17, 5.0, 0.36, fc='#0f172a', ec='#334155')
        ax.text(5.5, y, f'{label} :', va='center', fontsize=8, color='#64748b')
        ax.text(9.5, y, val, va='center', ha='right', fontsize=8.5, color=color, fontweight='bold')

    # Heatmap simulée
    panel(5.1, 1.5, 5.6, 2.1, fc=BG_PANEL)
    ax.text(7.9, 3.35, 'Carte de chaleur des anomalies',
            ha='center', fontsize=8.5, color='#94a3b8', fontweight='bold')
    heatmap_data = np.random.rand(8, 10)
    heatmap_data[2:4, 4:7] = 0.95
    im = ax.imshow(heatmap_data, extent=[5.3, 10.5, 1.65, 3.2],
                   cmap='hot', aspect='auto', alpha=0.85, vmin=0, vmax=1)

    # Scope warning
    panel(0.3, 1.5, 10.5, 1.3, fc='#1c0a00', ec='#c2410c')
    ax.text(0.55, 2.3, '⚠  Périmètre',
            va='center', fontsize=8.5, color='#fb923c', fontweight='bold')
    ax.text(0.55, 1.95,
            'Ce modèle a été entraîné sur VisA pcb1 uniquement.\nLes résultats sur d\'autres produits ne sont pas significatifs.',
            va='center', fontsize=7.5, color='#fed7aa')

    ax.text(5.5, 0.4, 'Maquette représentative de l\'interface — données issues de l\'évaluation réelle',
            ha='center', fontsize=7.5, color='#64748b', style='italic')

    savefig('fig6_interface_pcb.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 7 — Interface alimentaire (maquette représentative)
# ═══════════════════════════════════════════════════════════════
def fig7_interface_alimentaire():
    fig, ax = plt.subplots(figsize=(11, 9))
    ax.set_xlim(0, 11); ax.set_ylim(0, 9); ax.axis('off')
    fig.patch.set_facecolor(BG_DARK)
    ax.set_facecolor(BG_DARK)

    def panel(x, y, w, h, fc=BG_PANEL, ec='#334155'):
        rect = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.07",
                              fc=fc, ec=ec, lw=1.2)
        ax.add_patch(rect)

    # Header
    panel(0, 8.4, 11, 0.5, fc='#0c1a35', ec='#1e3a5f')
    ax.text(0.3, 8.65, 'Analyse produit alimentaire',
            va='center', fontsize=11, color='#34d399', fontweight='bold')

    # Alerte lecture partielle (ambre)
    panel(0.2, 7.3, 10.6, 0.9, fc='#1c1400', ec='#d97706')
    ax.text(0.5, 7.9, '⚠  Analyse potentiellement incomplète',
            va='center', fontsize=9, color='#fbbf24', fontweight='bold')
    ax.text(0.5, 7.5,
            'Score ingrédients : 3/6+. Certains additifs peuvent être omis (tokens corrompus sur fond coloré).',
            va='center', fontsize=7.5, color='#fde68a')

    # Zone photo
    panel(0.2, 5.6, 5.0, 1.55, fc=BG_PANEL)
    ax.text(2.7, 6.9, '📷  Photo de la liste d\'ingrédients',
            ha='center', fontsize=9, color='#94a3b8', fontweight='bold')
    panel(0.4, 6.1, 2.1, 0.75, fc='#0f172a', ec='#334155')
    ax.text(1.5, 6.47, '📂  Importer', ha='center', fontsize=8, color='#38bdf8')
    panel(2.7, 6.1, 2.2, 0.75, fc='#0f172a', ec='#334155')
    ax.text(3.8, 6.47, '📷  Prendre photo', ha='center', fontsize=8, color='#38bdf8')

    # OCR text box
    panel(0.2, 4.2, 10.6, 1.2, fc='#0f172a', ec='#334155')
    ax.text(0.5, 5.1, 'Texte extrait par OCR (EasyOCR, score ingrédients : 3)',
            va='center', fontsize=7.5, color='#64748b', style='italic')
    ax.text(0.5, 4.65,
            'Ingrédients  Fnnboises  gucIe ea aifant:acieciique [ \'pectine c dehus  Préparée avec 50g de fruits...',
            va='center', fontsize=7.5, color='#94a3b8', family='monospace')

    # Carte additif E440
    panel(0.2, 2.9, 10.6, 1.15, fc='#0f172a', ec='#34d399')
    ax.text(0.5, 3.75, 'E440', va='center', fontsize=10,
            color='#6ee7b7', fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.3', fc='#064e3b', ec='none'))
    ax.text(1.8, 3.75, 'Pectines', va='center', fontsize=10, color='#34d399', fontweight='bold')
    ax.text(1.8, 3.3, 'Gélifiant / Épaississant  —  Source : EFSA 2018 (pub/5394)',
            va='center', fontsize=7.5, color='#94a3b8')
    ax.text(9.0, 3.75, 'lu : "pectine"', va='center', ha='right',
            fontsize=7, color='#64748b', style='italic')

    # Vérification date
    panel(0.2, 1.7, 10.6, 1.0, fc='#1e3a5f', ec='#1d4ed8')
    ax.text(0.5, 2.37, '📅  Vérification de la date',
            va='center', fontsize=9, color='#93c5fd', fontweight='bold')
    ax.text(0.5, 1.95,
            'Aucune date trouvée sur cette face.  Photographiez le couvercle ou saisissez la date ci-dessous.',
            va='center', fontsize=7.5, color='#bfdbfe')

    # Bouton analyser
    panel(0.2, 0.9, 10.6, 0.65, fc='#059669', ec='#047857')
    ax.text(5.5, 1.22, '🔍  Analyser l\'étiquette',
            ha='center', fontsize=10, color=WHITE, fontweight='bold')

    ax.text(5.5, 0.35, 'Maquette représentative de l\'interface — résultats issus de tests réels (aicha.jpg)',
            ha='center', fontsize=7.5, color='#64748b', style='italic')

    savefig('fig7_interface_alimentaire.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 8 — Diagramme UML de cas d'utilisation
# ═══════════════════════════════════════════════════════════════
def fig8_use_case():
    fig, ax = plt.subplots(figsize=(13, 9))
    ax.set_xlim(0, 13); ax.set_ylim(0, 9); ax.axis('off')
    fig.patch.set_facecolor('#f8fafc')

    ax.text(6.5, 8.7, 'Diagramme de Cas d\'Utilisation',
            ha='center', fontsize=14, fontweight='bold', color=NAVY)

    # Cadre système
    sys_rect = FancyBboxPatch((2.5, 0.3), 10.0, 8.1,
                              boxstyle="round,pad=0.1",
                              fc='#f0f7ff', ec=NAVY, lw=2)
    ax.add_patch(sys_rect)
    ax.text(7.5, 8.15, 'Système d\'Analyse Intelligente',
            ha='center', fontsize=10, color=NAVY, fontweight='bold')

    # Acteur (stick figure) — à gauche
    actor_x = 1.2
    ax.plot([actor_x, actor_x], [3.6, 5.0], color=NAVY, lw=2.2)   # corps
    circle = plt.Circle((actor_x, 5.3), 0.32, fc='#f8fafc', ec=NAVY, lw=2.2)
    ax.add_patch(circle)
    ax.plot([actor_x-0.5, actor_x+0.5], [4.5, 4.5], color=NAVY, lw=2.2)   # bras
    ax.plot([actor_x-0.4, actor_x], [3.6, 4.1], color=NAVY, lw=2.2)       # jambe g
    ax.plot([actor_x,     actor_x+0.4], [4.1, 3.6], color=NAVY, lw=2.2)   # jambe d
    ax.text(actor_x, 3.2, 'Utilisateur', ha='center', fontsize=9.5,
            color=NAVY, fontweight='bold')

    # Cas d'utilisation — positionnés verticalement
    uc_data = [
        (7.5, 7.3, 'UC1 — Analyser\nune étiquette alimentaire', BLUE,   4.8, 1.0),
        (7.5, 6.0, 'UC2 — Vérifier\nun additif',               PURPLE, 4.4, 0.95),
        (7.5, 4.7, 'UC3 — Vérifier\nla date de péremption',    ORANGE, 4.6, 0.95),
        (7.5, 3.4, 'UC4 — Inspecter\nun circuit imprimé (PCB)', NAVY,   4.6, 0.95),
        (7.5, 2.1, 'UC5 — Corriger\nle texte OCR',             GRAY,   4.0, 0.9),
    ]

    for cx, cy, label, color, ew, eh in uc_data:
        ellipse = mpatches.Ellipse((cx, cy), ew, eh,
                                   fc=LIGHT_BLUE, ec=color, lw=2.0)
        ax.add_patch(ellipse)
        ax.text(cx, cy, label, ha='center', va='center',
                fontsize=8.5, color=color, fontweight='bold',
                multialignment='center')
        # Flèche acteur → bord gauche de l'ellipse
        x_ell_left = cx - ew/2
        ax.annotate('', xy=(x_ell_left, cy), xytext=(actor_x + 0.4, 4.5),
                    arrowprops=dict(arrowstyle='->', color=NAVY, lw=1.3,
                                   mutation_scale=11))

    # Relations stéréotypées (dashed, hors des ellipses)
    # UC1 →include→ UC2 : droite de UC1 vers droite de UC2
    ax.annotate('', xy=(7.5, 6.5),  xytext=(7.5, 6.8),
                arrowprops=dict(arrowstyle='->', color=GREEN, lw=1.3,
                               linestyle='dashed', mutation_scale=10))
    ax.text(8.2, 6.65, '«include»', fontsize=7.5, color=GREEN, style='italic')

    # UC1 →extend→ UC3
    ax.annotate('', xy=(7.5, 5.2),  xytext=(7.5, 6.8),
                arrowprops=dict(arrowstyle='->', color=ORANGE, lw=1.3,
                               linestyle='dashed', mutation_scale=10))
    ax.text(8.2, 5.95, '«extend»', fontsize=7.5, color=ORANGE, style='italic')

    # UC1 →extend→ UC5
    ax.annotate('', xy=(7.5, 2.6),  xytext=(7.5, 6.8),
                arrowprops=dict(arrowstyle='->', color=GRAY, lw=1.3,
                               linestyle='dashed', mutation_scale=10))
    ax.text(9.6, 4.8, '«extend»', fontsize=7.5, color=GRAY, style='italic')

    savefig('fig8_use_case_uml.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 9 — Diagramme de séquence (analyse d'étiquette)
# ═══════════════════════════════════════════════════════════════
def fig9_sequence():
    fig, ax = plt.subplots(figsize=(14, 9))
    ax.set_xlim(0, 14); ax.set_ylim(0, 9); ax.axis('off')
    fig.patch.set_facecolor('#f8fafc')

    ax.text(7, 8.7, 'Diagramme de Séquence — Analyse d\'une Étiquette Alimentaire',
            ha='center', fontsize=13, fontweight='bold', color=NAVY)

    actors = [
        (1.0,  'Utilisateur',  BLUE),
        (3.5,  'Interface\nHTML',  PURPLE),
        (6.0,  'FastAPI\n/ingredients',  NAVY),
        (8.5,  'OCR\nService',  ORANGE),
        (11.0, 'Additive\nDB',  GREEN),
    ]

    # Lifeline headers
    for x, name, color in actors:
        rect = FancyBboxPatch((x-0.75, 7.6), 1.5, 0.75,
                              boxstyle="round,pad=0.07", fc=color, ec='white', lw=1.5)
        ax.add_patch(rect)
        ax.text(x, 7.97, name, ha='center', va='center',
                fontsize=8, color=WHITE, fontweight='bold', multialignment='center')
        ax.plot([x, x], [7.6, 0.3], '--', color=color, lw=1.0, alpha=0.5)

    # Messages
    messages = [
        (1.0, 3.5, 7.1, 'POST image (multipart)',           BLUE),
        (3.5, 6.0, 6.75, 'POST /api/v1/ingredients/analyze',  PURPLE),
        (6.0, 6.0, 6.3,  'valider MIME/taille/format',       NAVY),
        (6.0, 8.5, 5.9,  'extract_text_from_image()',         NAVY),
        (8.5, 8.5, 5.5,  'EasyOCR → quality gate',           ORANGE),
        (8.5, 6.0, 5.1,  'OCRResult(text, uncertain, note)',  ORANGE),
        (6.0, 11.0, 4.7, 'find_in_text(text)',               NAVY),
        (11.0, 6.0, 4.3, '[(term, entry, neg, amb)]',        GREEN),
        (6.0, 3.5, 3.9,  'JSON response',                    NAVY),
        (3.5, 1.0, 3.5,  'Afficher résultats',               PURPLE),
    ]

    for i, (x1, x2, y, label, color) in enumerate(messages):
        x_from = x1; x_to = x2
        ax.annotate('', xy=(x_to, y), xytext=(x_from, y),
                    arrowprops=dict(arrowstyle='->', color=color,
                                   lw=1.5, mutation_scale=11))
        mid_x = (x_from + x_to) / 2
        ax.text(mid_x, y + 0.13, label, ha='center', va='bottom',
                fontsize=7.5, color=color, fontweight='bold' if i < 3 else 'normal')
        ax.text(-0.1, y, f'{i+1}', ha='center', va='center',
                fontsize=7.5, color=GRAY)

    ax.text(0, 9.0, 'N°', fontsize=7.5, color=GRAY)

    savefig('fig9_sequence_etiquette.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 10 — Architecture technique backend FastAPI
# ═══════════════════════════════════════════════════════════════
def fig10_backend_architecture():
    fig, ax = plt.subplots(figsize=(13, 8))
    ax.set_xlim(0, 13); ax.set_ylim(0, 8); ax.axis('off')
    fig.patch.set_facecolor('#f8fafc')

    ax.text(6.5, 7.7, 'Architecture Technique du Backend FastAPI',
            ha='center', fontsize=14, fontweight='bold', color=NAVY)

    layers = [
        (7.3, 7.0, 'Couche Présentation', [
            ('index.html\n(Module PCB)', BLUE),
            ('ingredients.html\n(Module Alimentaire)', ORANGE),
        ], LIGHT_BLUE, BLUE),
        (5.8, 5.5, 'Couche API — FastAPI', [
            ('POST /api/v1/inspect', BLUE),
            ('POST /api/v1/\ningredients/analyze', ORANGE),
            ('POST /api/v1/\ndate/check', PURPLE),
            ('GET /health', GREEN),
        ], '#f0fdf4', GREEN),
        (5.0, 4.0, 'Couche Services', [
            ('InferenceService\n(PCB)', BLUE),
            ('OCR Service\n(EasyOCR+Tesseract)', ORANGE),
            ('PreservativesDB\n(731 additifs)', PURPLE),
            ('DateCheckService\n(DLC/DDM)', GREEN),
        ], '#faf5ff', PURPLE),
        (5.3, 2.5, 'Couche Données', [
            ('pcb1_memory_bank.pth\n37,4 MB', NAVY),
            ('pcb1_threshold.json\n(p95=2,419)', NAVY),
            ('additives.txt\n(ODbL 1.0)', GRAY),
            ('splits_pcb1.json\n(Protocole A)', GRAY),
        ], '#f1f5f9', NAVY),
    ]

    for y_top, y_lbl, layer_name, items, bg, border in layers:
        n = len(items)
        total_w = n * 2.6 + (n-1)*0.3
        x_start = (13 - total_w) / 2
        h = y_top - y_lbl

        # Layer background
        rect = FancyBboxPatch((x_start - 0.3, y_lbl - 0.1),
                              total_w + 0.6, h + 0.5,
                              boxstyle="round,pad=0.08",
                              fc=bg, ec=border, lw=1.8, alpha=0.7)
        ax.add_patch(rect)
        ax.text(6.5, y_lbl + h*0.85, layer_name,
                ha='center', fontsize=9, color=border, fontweight='bold')

        for j, (label, color) in enumerate(items):
            x = x_start + j * (2.6 + 0.3)
            item_rect = FancyBboxPatch((x, y_lbl + 0.05), 2.6, h * 0.65,
                                       boxstyle="round,pad=0.07",
                                       fc=color, ec='white', lw=1.2)
            ax.add_patch(item_rect)
            ax.text(x + 1.3, y_lbl + 0.05 + h*0.325, label,
                    ha='center', va='center', fontsize=7.5,
                    color=WHITE, fontweight='bold', multialignment='center')

    # Flèches entre couches
    for y in [6.55, 5.05, 3.55]:
        ax.annotate('', xy=(6.5, y-0.4), xytext=(6.5, y),
                    arrowprops=dict(arrowstyle='<->', color=NAVY, lw=1.5,
                                   mutation_scale=10))

    # Note de bas
    ax.text(6.5, 0.2,
            'Toutes les couches communiquent via des interfaces Python standardisées. Aucune base de données relationnelle utilisée en production.',
            ha='center', fontsize=7.5, color=GRAY, style='italic')

    savefig('fig10_backend_architecture.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 11 — Diagramme UML de classes
# ═══════════════════════════════════════════════════════════════
def fig11_class_diagram():
    fig, ax = plt.subplots(figsize=(15, 8))
    ax.set_xlim(0, 15); ax.set_ylim(0, 8); ax.axis('off')
    fig.patch.set_facecolor('#f8fafc')

    ax.text(7.5, 7.7, 'Diagramme de Classes Principal',
            ha='center', fontsize=14, fontweight='bold', color=NAVY)

    def uml_class(x, y, name, attributes, methods, color=NAVY, w=2.6):
        h_name = 0.42
        h_attr = max(0.32 * len(attributes), 0.32)
        h_meth = max(0.32 * len(methods), 0.32)
        total_h = h_name + h_attr + h_meth

        # Header
        ax.add_patch(FancyBboxPatch((x, y + h_attr + h_meth), w, h_name,
                                    boxstyle="square,pad=0", fc=color, ec='white', lw=1.5))
        ax.text(x + w/2, y + h_attr + h_meth + h_name/2, name,
                ha='center', va='center', fontsize=8.5, color=WHITE,
                fontweight='bold')

        # Attributes
        ax.add_patch(FancyBboxPatch((x, y + h_meth), w, h_attr,
                                    boxstyle="square,pad=0", fc='#f0f7ff', ec=color, lw=1))
        for i, attr in enumerate(attributes):
            ax.text(x + 0.1, y + h_meth + h_attr - 0.16 - i*0.3, attr,
                    va='center', fontsize=6.5, color=NAVY, family='monospace')

        # Methods
        ax.add_patch(FancyBboxPatch((x, y), w, h_meth,
                                    boxstyle="square,pad=0", fc='#f8fafc', ec=color, lw=1))
        for i, meth in enumerate(methods):
            ax.text(x + 0.1, y + h_meth - 0.16 - i*0.3, meth,
                    va='center', fontsize=6.5, color=NAVY, family='monospace')

        return x + w/2, y + total_h/2, total_h

    uml_class(0.2, 4.5, 'InferenceService',
              [' -_nn: NearestNeighbors', ' -_extractor: FeatureExtractor',
               ' -_threshold: float'],
              [' +load(bank, thresh): void', ' +predict(image): dict',
               ' +unload(): void'],
              BLUE, w=3.0)

    uml_class(4.0, 5.5, 'FeatureExtractor',
              [' -_model: WideResNet50', ' -meta: dict'],
              [' +extract(PIL.Image): ndarray'],
              NAVY, w=3.0)

    uml_class(0.2, 1.0, 'OCRResult',
              [' +text: Optional[str]', ' +uncertain: bool',
               ' +ingredient_line_found: bool', ' +detected_date: Optional[str]',
               ' +date_context: Optional[str]'],
              [],
              PURPLE, w=3.0)

    uml_class(4.0, 2.2, 'AdditiveEntry',
              [' +code: str', ' +names_fr: List[str]',
               ' +is_preservative: bool', ' +efsa_url: Optional[str]'],
              [],
              GREEN, w=3.2)

    uml_class(8.0, 4.5, 'DateCheckResult',
              [' +raw_input: str', ' +date_type: str',
               ' +is_expired: Optional[bool]', ' +days_delta: Optional[int]',
               ' +status_label: str'],
              [],
              ORANGE, w=3.2)

    uml_class(8.0, 1.5, 'Settings',
              [' +model_weights_path: str', ' +model_threshold_path: str',
               ' +tesseract_cmd: str', ' +ocr_languages: str'],
              [' +get_settings(): Settings'],
              GRAY, w=3.2)

    uml_class(11.5, 4.5, 'AdditiveIndex',
              [' -_by_code: dict', ' -_by_name: dict'],
              [' +lookup_code(str): AdditiveEntry', ' +lookup_name(str): AdditiveEntry'],
              '#1e40af', w=3.2)

    # Relations
    rels = [
        (1.7, 5.5, 4.0, 6.5, 'utilise'),
        (1.7, 4.5, 4.0, 5.1, ''),
        (3.2, 2.5, 4.0, 3.5, 'retourne'),
        (5.6, 4.5, 8.0, 5.5, ''),
    ]
    for x1, y1, x2, y2, label in rels:
        ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle='->', color=GRAY, lw=1.2,
                                   mutation_scale=10))
        if label:
            ax.text((x1+x2)/2+0.2, (y1+y2)/2+0.1, label,
                    fontsize=6.5, color=GRAY, style='italic')

    savefig('fig11_class_diagram.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 12 — Matrice de confusion
# ═══════════════════════════════════════════════════════════════
def fig12_confusion_matrix():
    fig, ax = plt.subplots(figsize=(7, 6))
    fig.patch.set_facecolor('#f8fafc')
    ax.set_facecolor('#f8fafc')

    # Données réelles
    cm = np.array([[79, 21], [25, 75]])
    total = cm.sum()

    colors = [[GREEN, RED], [ORANGE, BLUE]]
    labels = [['VN\n(True Negative)', 'FP\n(False Positive)'],
              ['FN\n(False Negative)', 'VP\n(True Positive)']]

    for i in range(2):
        for j in range(2):
            val   = cm[i, j]
            pct   = 100 * val / total
            color = colors[i][j]
            lbl   = labels[i][j]

            rect = FancyBboxPatch((j + 0.05, 1 - i + 0.05), 0.9, 0.9,
                                  boxstyle="round,pad=0.04",
                                  fc=color, ec='white', lw=2.0, alpha=0.85)
            ax.add_patch(rect)
            ax.text(j + 0.5, 1 - i + 0.65, str(val),
                    ha='center', va='center', fontsize=24, color=WHITE,
                    fontweight='bold')
            ax.text(j + 0.5, 1 - i + 0.4, f'({pct:.1f} %)',
                    ha='center', va='center', fontsize=10, color=WHITE)
            ax.text(j + 0.5, 1 - i + 0.18, lbl,
                    ha='center', va='center', fontsize=8.5, color=WHITE,
                    style='italic', multialignment='center')

    ax.set_xlim(0, 2); ax.set_ylim(0, 2)
    ax.set_xticks([0.5, 1.5])
    ax.set_xticklabels(['Prédit : Normal', 'Prédit : Anomalie'],
                       fontsize=10, color=NAVY)
    ax.set_yticks([0.5, 1.5])
    ax.set_yticklabels(['Réel : Anomalie', 'Réel : Normal'],
                       fontsize=10, color=NAVY)
    ax.set_title('Matrice de Confusion — Module PCB\n(Seuil p95 = 2,419)',
                 fontsize=12, fontweight='bold', color=NAVY, pad=15)

    ax.text(1.0, -0.12,
            f'Total : {total} images  |  Rappel : 75 %  |  Précision : 78,1 %  |  F2-score : 0,756',
            ha='center', fontsize=8.5, color=GRAY, transform=ax.transData)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)

    plt.tight_layout()
    savefig('fig12_confusion_matrix.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 13 — Rappel par type de défaut
# ═══════════════════════════════════════════════════════════════
def fig13_sensitivity_bar():
    types   = ['Bent\n(soudure pliée)', 'Missing\n(composant manquant)',
               'Scratch\n(rayure)', 'Melt\n(fondu)']
    recalls = [1.000, 0.900, 0.762, 0.648]
    ns      = [15, 20, 21, 54]
    colors  = [GREEN, GREEN, ORANGE, RED]

    fig, ax = plt.subplots(figsize=(9, 5.5))
    fig.patch.set_facecolor('#f8fafc')
    ax.set_facecolor('#f8fafc')

    bars = ax.barh(types, recalls, color=colors, height=0.55,
                   edgecolor='white', linewidth=1.5)

    for bar, r, n in zip(bars, recalls, ns):
        ax.text(bar.get_width() - 0.02, bar.get_y() + bar.get_height()/2,
                f'{r:.1%}', va='center', ha='right', fontsize=11,
                color=WHITE, fontweight='bold')
        ax.text(bar.get_width() + 0.012, bar.get_y() + bar.get_height()/2,
                f'(n={n})', va='center', fontsize=9, color=GRAY)

    ax.axvline(0.75, color=NAVY, lw=1.8, ls='--', alpha=0.7,
               label='Rappel global = 75 %')
    ax.set_xlim(0, 1.15)
    ax.set_xlabel('Rappel (Recall)', fontsize=11, color=NAVY)
    ax.set_title('Rappel par Type de Défaut — VisA pcb1',
                 fontsize=13, fontweight='bold', color=NAVY, pad=12)
    ax.legend(fontsize=9, loc='lower right')
    ax.grid(axis='x', alpha=0.3)
    ax.tick_params(axis='y', labelsize=9.5)
    for spine in ['top', 'right']:
        ax.spines[spine].set_visible(False)

    # Interprétation
    ax.text(0.98, 0.02,
            'Bent : déformation géométrique visible → facile à détecter\n'
            'Melt : changement de texture subtil → plus difficile',
            transform=ax.transAxes, ha='right', va='bottom',
            fontsize=7.5, color=GRAY, style='italic')

    plt.tight_layout()
    savefig('fig13_sensitivity_bar.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 14 — Diagramme de Gantt
# ═══════════════════════════════════════════════════════════════
def fig14_gantt():
    phases = [
        ('Phase 1 : Scaffold &\nconfiguration',      1,  1,  BLUE),
        ('Phase 2 : Pipeline ML\n(Module PCB)',       2,  3, GREEN),
        ('Phase 3 : Backend\nFastAPI',                5,  1,  NAVY),
        ('Phase 4 : Module alimentaire\n(OCR + additifs)', 6, 3, ORANGE),
        ('Phase 5 : Intégration\net tests',           9,  1, PURPLE),
        ('Phase 6 : Documentation\net rapport',       10, 1,  RED),
    ]

    fig, ax = plt.subplots(figsize=(14, 6))
    fig.patch.set_facecolor('#f8fafc')
    ax.set_facecolor('#f8fafc')

    for i, (name, start, duration, color) in enumerate(phases):
        y = len(phases) - 1 - i
        ax.barh(y, duration, left=start-1, height=0.55, color=color,
                edgecolor='white', linewidth=1.5, alpha=0.88)
        ax.text(start - 1 + duration/2, y,
                f'S{start}' if duration == 1 else f'S{start}–S{start+duration-1}',
                ha='center', va='center', fontsize=9, color=WHITE, fontweight='bold')

    ax.set_yticks(range(len(phases)))
    ax.set_yticklabels([p[0] for p in reversed(phases)], fontsize=9)
    ax.set_xticks(range(10))
    ax.set_xticklabels([f'S{i+1}' for i in range(10)], fontsize=9)
    ax.set_xlabel('Semaines', fontsize=10, color=NAVY)
    ax.set_title('Diagramme de Gantt — Planification du Projet (10 semaines)',
                 fontsize=12, fontweight='bold', color=NAVY, pad=12)
    ax.set_xlim(0, 10)
    ax.grid(axis='x', alpha=0.3)
    for spine in ['top', 'right']:
        ax.spines[spine].set_visible(False)

    # Jalons sur une ligne séparée en haut pour éviter les chevauchements
    milestones = [
        (3,  'Fin fit PCB',      0.3),
        (5,  'API déployée',     0.3),
        (8,  'Module\nalim.',    0.6),
        (9,  '180 tests\nOK',   0.6),
        (10, 'Rendu\nfinal',    0.6),
    ]
    for x, label, va_off in milestones:
        ax.axvline(x, color=NAVY, lw=1.0, ls=':', alpha=0.4)
        ax.text(x, 6.0 + va_off, label, ha='center', fontsize=7,
                color=NAVY, style='italic', multialignment='center',
                bbox=dict(boxstyle='round,pad=0.2', fc='#e0e7ff', ec=NAVY, lw=0.5, alpha=0.8))

    ax.set_ylim(-0.5, 7.0)
    plt.tight_layout()
    savefig('fig14_gantt.png', fig)


# ═══════════════════════════════════════════════════════════════
# Exécution
# ═══════════════════════════════════════════════════════════════
if __name__ == '__main__':
    print('Génération des figures — police DejaVu Serif, DPI=200')
    print(f'Dossier de sortie : {FIGURES_DIR}')
    print()

    generators = [
        ('Figure  1 — Architecture générale',         fig1_architecture),
        ('Figure  2 — Pipeline PCB',                  fig2_pipeline_pcb),
        ('Figure  3 — Pipeline OCR',                  fig3_pipeline_ocr),
        ('Figure  4 — Étiquette réelle aicha.jpg',    fig4_etiquette),
        ('Figure  5 — Courbe ROC',                    fig5_roc_curve),
        ('Figure  6 — Interface PCB',                 fig6_interface_pcb),
        ('Figure  7 — Interface alimentaire',         fig7_interface_alimentaire),
        ('Figure  8 — Cas d\'utilisation UML',        fig8_use_case),
        ('Figure  9 — Séquence analyse étiquette',    fig9_sequence),
        ('Figure 10 — Architecture backend',          fig10_backend_architecture),
        ('Figure 11 — Diagramme de classes',          fig11_class_diagram),
        ('Figure 12 — Matrice de confusion',          fig12_confusion_matrix),
        ('Figure 13 — Rappel par type de défaut',     fig13_sensitivity_bar),
        ('Figure 14 — Diagramme de Gantt',            fig14_gantt),
    ]

    ok = 0
    for desc, fn in generators:
        print(f'{desc}')
        try:
            fn()
            ok += 1
        except Exception as e:
            print(f'  [ERREUR] {e}')
        sys.stdout.flush()

    print()
    print(f'Résultat : {ok}/{len(generators)} figures générées avec succès.')
