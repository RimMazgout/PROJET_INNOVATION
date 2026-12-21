# -*- coding: utf-8 -*-
"""Regénère fig9 et fig10 avec corrections."""
import os, sys
os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

FIGURES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'figures')

import matplotlib
matplotlib.use('Agg')
matplotlib.rcParams['font.family'] = 'DejaVu Serif'
matplotlib.rcParams['axes.unicode_minus'] = False
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch

NAVY='#1a2744'; BLUE='#2563eb'; PURPLE='#7c3aed'; GREEN='#059669'
ORANGE='#d97706'; RED='#dc2626'; GRAY='#6b7280'
LIGHT_BLUE='#dbeafe'; LIGHT_GREEN='#d1fae5'; WHITE='#ffffff'

def save(name, fig, dpi=200):
    path = os.path.join(FIGURES_DIR, name)
    fig.savefig(path, dpi=dpi, bbox_inches='tight', facecolor='white', edgecolor='none')
    plt.close('all')
    print(f'  [OK] {name}  ({os.path.getsize(path)/1024:.1f} KB)')


# ═══════════════════════════════════════════════════════════════
# Figure 9 — Diagramme de séquence (corrigé : lifelines complètes)
# ═══════════════════════════════════════════════════════════════
actors = [
    (1.4,  'Utilisateur',          BLUE),
    (3.8,  'Interface\nHTML',      PURPLE),
    (6.2,  'FastAPI\n/ingredients', NAVY),
    (8.6,  'OCR\nService',         ORANGE),
    (11.0, 'Additive\nDB',         GREEN),
]

HEADER_Y = 9.0
LINE_TOP  = HEADER_Y - 0.45
LINE_BOT  = 0.6
N_MSGS    = 10

# Espacement uniforme des messages
msg_ys = [LINE_TOP - 0.65 - i * ((LINE_TOP - LINE_BOT - 0.65) / (N_MSGS - 1))
          for i in range(N_MSGS)]

fig, ax = plt.subplots(figsize=(14, 8))
ax.set_xlim(0, 13); ax.set_ylim(0, 9.8); ax.axis('off')
fig.patch.set_facecolor('#f8fafc')

ax.text(6.5, 9.65,
        "Diagramme de Séquence — Analyse d'une Étiquette Alimentaire",
        ha='center', fontsize=13, fontweight='bold', color=NAVY)

# En-têtes et lifelines
for x, name, color in actors:
    rect = FancyBboxPatch((x-0.75, LINE_TOP + 0.05), 1.5, 0.75,
                          boxstyle="round,pad=0.07", fc=color, ec='white', lw=1.5)
    ax.add_patch(rect)
    ax.text(x, LINE_TOP + 0.42, name, ha='center', va='center',
            fontsize=8.5, color=WHITE, fontweight='bold', multialignment='center')
    ax.plot([x, x], [LINE_TOP + 0.05, LINE_BOT], '--', color=color,
            lw=1.1, alpha=0.55)

# Numéros de ligne
for i, y in enumerate(msg_ys):
    ax.text(0.15, y, str(i+1), ha='center', va='center',
            fontsize=8, color=GRAY)
ax.text(0.15, LINE_TOP + 0.42, 'N°', ha='center', fontsize=8, color=GRAY)

# Messages (xfrom, xto, label, color, bold)
messages = [
    (actors[0][0], actors[1][0], "POST image (multipart)",              BLUE,   True),
    (actors[1][0], actors[2][0], "POST /api/v1/ingredients/analyze",    PURPLE, True),
    (actors[2][0], actors[2][0], "valider MIME / taille / format",      NAVY,   True),  # self
    (actors[2][0], actors[3][0], "extract_text_from_image()",           NAVY,   False),
    (actors[3][0], actors[3][0], "EasyOCR → quality gate",             ORANGE, False),  # self
    (actors[3][0], actors[2][0], "OCRResult(text, uncertain, note)",    ORANGE, False),
    (actors[2][0], actors[4][0], "find_in_text(text)",                  NAVY,   False),
    (actors[4][0], actors[2][0], "[(term, entry, neg, amb)]",           GREEN,  False),
    (actors[2][0], actors[1][0], "JSON response",                       NAVY,   False),
    (actors[1][0], actors[0][0], "Afficher résultats",                  PURPLE, False),
]

for i, (x1, x2, label, color, bold) in enumerate(messages):
    y = msg_ys[i]
    if x1 == x2:   # auto-message (self-call)
        loop_w, loop_h = 0.9, 0.22
        ax.annotate('', xy=(x1 + loop_w, y - loop_h),
                    xytext=(x1 + loop_w, y),
                    arrowprops=dict(arrowstyle='->', color=color, lw=1.4,
                                   mutation_scale=10))
        ax.plot([x1, x1 + loop_w, x1 + loop_w], [y, y, y - loop_h],
                color=color, lw=1.4)
        ax.text(x1 + loop_w + 0.12, y - loop_h/2, label,
                va='center', fontsize=8, color=color,
                fontweight='bold' if bold else 'normal')
    else:
        ax.annotate('', xy=(x2, y), xytext=(x1, y),
                    arrowprops=dict(arrowstyle='->', color=color, lw=1.6,
                                   mutation_scale=12))
        mid = (x1 + x2) / 2
        ax.text(mid, y + 0.1, label, ha='center', va='bottom',
                fontsize=8, color=color,
                fontweight='bold' if bold else 'normal')

save('fig9_sequence_etiquette.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 10 — Architecture backend FastAPI (corrigée : 4 couches nettes)
# ═══════════════════════════════════════════════════════════════
fig, ax = plt.subplots(figsize=(14, 10))
ax.set_xlim(0, 14); ax.set_ylim(0, 9.8); ax.axis('off')
fig.patch.set_facecolor('#f8fafc')

ax.text(7, 9.5, 'Architecture Technique du Backend FastAPI',
        ha='center', fontsize=14, fontweight='bold', color=NAVY)

# ── Paramètres des couches ───────────────────────────────────
layers = [
    # (y_bottom, height, label, bg, border, items)
    (7.6, 1.4, 'Couche Présentation',
     '#f0f9ff', BLUE,
     [('index.html\n(Module PCB)', BLUE),
      ('ingredients.html\n(Module Alimentaire)', ORANGE)]),

    (5.7, 1.4, 'Couche API — FastAPI',
     '#f0fdf4', GREEN,
     [('POST /api/v1/\ninspect', BLUE),
      ('POST /api/v1/\ningredients/analyze', ORANGE),
      ('POST /api/v1/\ndate/check', PURPLE),
      ('GET /health', GREEN)]),

    (3.8, 1.4, 'Couche Services',
     '#faf5ff', PURPLE,
     [('InferenceService\n(PCB)', BLUE),
      ('OCR Service\n(EasyOCR + Tesseract)', ORANGE),
      ('PreservativesDB\n(731 additifs)', PURPLE),
      ('DateCheckService\n(DLC/DDM)', GREEN)]),

    (1.3, 1.9, 'Couche Données',
     '#f1f5f9', NAVY,
     [('pcb1_memory_bank.pth\n37,4 MB', NAVY),
      ('pcb1_threshold.json\np95 = 2,419', NAVY),
      ('additives.txt\n(ODbL 1.0)', GRAY),
      ('splits_pcb1.json\n(Protocole A)', GRAY)]),
]

for y_bot, h, lname, bg, border, items in layers:
    # Cadre de la couche
    rect = FancyBboxPatch((0.4, y_bot), 13.2, h,
                          boxstyle="round,pad=0.08",
                          fc=bg, ec=border, lw=1.8, alpha=0.85)
    ax.add_patch(rect)
    # Label couche (en haut à gauche)
    ax.text(0.75, y_bot + h - 0.22, lname,
            va='center', fontsize=9.5, color=border, fontweight='bold')

    n = len(items)
    item_w = 12.0 / n
    for j, (label, color) in enumerate(items):
        x = 0.7 + j * item_w
        item_h = h - 0.42
        item_rect = FancyBboxPatch((x, y_bot + 0.05), item_w - 0.25, item_h,
                                   boxstyle="round,pad=0.07",
                                   fc=color, ec='white', lw=1.2)
        ax.add_patch(item_rect)
        ax.text(x + (item_w - 0.25)/2, y_bot + 0.05 + item_h/2, label,
                ha='center', va='center', fontsize=8.5,
                color=WHITE, fontweight='bold', multialignment='center')

# Connecteurs entre couches : lignes simples avec petits triangles
cx = 7.0
for i in range(len(layers) - 1):
    y_top  = layers[i][0]                     # bas couche supérieure
    y_next = layers[i+1][0] + layers[i+1][1]  # haut couche inférieure
    gap_mid = (y_top + y_next) / 2
    # Ligne verticale
    ax.plot([cx, cx], [y_top, y_next], color=NAVY, lw=2.0, zorder=5)
    # Triangle vers le bas (pointe en bas)
    tri_size = 0.09
    ax.fill([cx - tri_size, cx + tri_size, cx],
            [y_top - 0.01, y_top - 0.01, y_top - tri_size*1.6],
            color=NAVY, zorder=6)
    # Triangle vers le haut (pointe en haut)
    ax.fill([cx - tri_size, cx + tri_size, cx],
            [y_next + 0.01, y_next + 0.01, y_next + tri_size*1.6],
            color=NAVY, zorder=6)

# Note en bas
ax.text(7, 0.6,
        'Toutes les couches communiquent via des interfaces Python standardisées. '
        'Aucune base de données relationnelle utilisée en production.',
        ha='center', fontsize=8, color=GRAY, style='italic')

save('fig10_backend_architecture.png', fig)

print('\nDone — 2 figures corrigées.')

