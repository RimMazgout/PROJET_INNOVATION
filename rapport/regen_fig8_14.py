# -*- coding: utf-8 -*-
"""Regénère fig8 et fig14 avec les corrections."""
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
ORANGE='#d97706'; RED='#dc2626'; GRAY='#6b7280'; LIGHT_BLUE='#dbeafe'
WHITE='#ffffff'

def save(name, fig, dpi=200):
    path = os.path.join(FIGURES_DIR, name)
    fig.savefig(path, dpi=dpi, bbox_inches='tight', facecolor='white', edgecolor='none')
    plt.close('all')
    print(f'  [OK] {name}  ({os.path.getsize(path)/1024:.1f} KB)')


# ═══════════════════════════════════════════════════════════════
# Figure 8 — Diagramme UML de cas d'utilisation (corrigé)
# ═══════════════════════════════════════════════════════════════
fig, ax = plt.subplots(figsize=(13, 9))
ax.set_xlim(0, 13); ax.set_ylim(0, 9); ax.axis('off')
fig.patch.set_facecolor('#f8fafc')

ax.text(6.5, 8.7, "Diagramme de Cas d'Utilisation",
        ha='center', fontsize=14, fontweight='bold', color=NAVY)

# Cadre système
sys_rect = FancyBboxPatch((2.5, 0.3), 10.0, 8.1,
                          boxstyle="round,pad=0.1",
                          fc='#f0f7ff', ec=NAVY, lw=2)
ax.add_patch(sys_rect)
ax.text(7.5, 8.15, "Système d'Analyse Intelligente",
        ha='center', fontsize=10, color=NAVY, fontweight='bold')

# Acteur (stick figure) — gauche du cadre
actor_x = 1.2
ax.plot([actor_x, actor_x], [3.6, 5.0], color=NAVY, lw=2.2)
circle = plt.Circle((actor_x, 5.3), 0.32, fc='#f8fafc', ec=NAVY, lw=2.2)
ax.add_patch(circle)
ax.plot([actor_x-0.5, actor_x+0.5], [4.5, 4.5], color=NAVY, lw=2.2)
ax.plot([actor_x-0.4, actor_x],     [3.6, 4.1], color=NAVY, lw=2.2)
ax.plot([actor_x,     actor_x+0.4], [4.1, 3.6], color=NAVY, lw=2.2)
ax.text(actor_x, 3.1, 'Utilisateur', ha='center', fontsize=9.5,
        color=NAVY, fontweight='bold')

# Cas d'utilisation
uc_data = [
    (7.5, 7.3, "UC1 — Analyser\nune étiquette alimentaire", BLUE,   5.0, 1.0),
    (7.5, 6.0, "UC2 — Vérifier\nun additif",               PURPLE, 4.4, 0.95),
    (7.5, 4.7, "UC3 — Vérifier\nla date de péremption",    ORANGE, 4.8, 0.95),
    (7.5, 3.4, "UC4 — Inspecter\nun circuit imprimé (PCB)", NAVY,   4.8, 0.95),
    (7.5, 2.1, "UC5 — Corriger\nle texte OCR",             GRAY,   4.0, 0.9),
]

for cx, cy, label, color, ew, eh in uc_data:
    ellipse = mpatches.Ellipse((cx, cy), ew, eh,
                               fc=LIGHT_BLUE, ec=color, lw=2.0)
    ax.add_patch(ellipse)
    ax.text(cx, cy, label, ha='center', va='center',
            fontsize=8.5, color=color, fontweight='bold',
            multialignment='center')
    # Flèche acteur → bord gauche de l'ellipse
    x_target = cx - ew/2
    ax.annotate('', xy=(x_target, cy), xytext=(actor_x + 0.4, 4.6),
                arrowprops=dict(arrowstyle='->', color=NAVY, lw=1.3,
                               mutation_scale=11))

# Relations stéréotypées à droite des ellipses (pas de chevauchement)
rel_x = 10.3  # colonne des étiquettes relations

# UC1 →include→ UC2
ax.annotate('', xy=(7.5+4.4/2+0.1, 6.0), xytext=(7.5+5.0/2+0.1, 7.3),
            arrowprops=dict(arrowstyle='->', color=GREEN, lw=1.3,
                           linestyle='dashed', mutation_scale=10,
                           connectionstyle='arc3,rad=0.0'))
ax.text(rel_x, 6.65, '«include»', fontsize=8, color=GREEN,
        style='italic', fontweight='bold',
        bbox=dict(boxstyle='round,pad=0.2', fc='#f0fdf4', ec=GREEN, lw=0.8))

# UC1 →extend→ UC3
ax.annotate('', xy=(7.5+4.8/2+0.1, 4.7), xytext=(7.5+5.0/2+0.1, 7.3),
            arrowprops=dict(arrowstyle='->', color=ORANGE, lw=1.3,
                           linestyle='dashed', mutation_scale=10,
                           connectionstyle='arc3,rad=0.1'))
ax.text(rel_x, 5.95, '«extend»', fontsize=8, color=ORANGE,
        style='italic', fontweight='bold',
        bbox=dict(boxstyle='round,pad=0.2', fc='#fffbeb', ec=ORANGE, lw=0.8))

# UC1 →extend→ UC5
ax.annotate('', xy=(7.5+4.0/2+0.1, 2.1), xytext=(7.5+5.0/2+0.1, 7.3),
            arrowprops=dict(arrowstyle='->', color=GRAY, lw=1.3,
                           linestyle='dashed', mutation_scale=10,
                           connectionstyle='arc3,rad=0.2'))
ax.text(rel_x, 4.65, '«extend»', fontsize=8, color=GRAY,
        style='italic', fontweight='bold',
        bbox=dict(boxstyle='round,pad=0.2', fc='#f1f5f9', ec=GRAY, lw=0.8))

save('fig8_use_case_uml.png', fig)


# ═══════════════════════════════════════════════════════════════
# Figure 14 — Diagramme de Gantt (corrigé, jalons bien espacés)
# ═══════════════════════════════════════════════════════════════
phases = [
    ('Phase 1 : Scaffold &\nconfiguration',           1,  1,  BLUE),
    ('Phase 2 : Pipeline ML\n(Module PCB)',            2,  3, GREEN),
    ('Phase 3 : Backend\nFastAPI',                     5,  1,  NAVY),
    ('Phase 4 : Module alimentaire\n(OCR + additifs)', 6,  3, ORANGE),
    ('Phase 5 : Intégration\net tests',                9,  1, PURPLE),
    ('Phase 6 : Documentation\net rapport',            10, 1,  RED),
]

fig, ax = plt.subplots(figsize=(14, 6.5))
fig.patch.set_facecolor('#f8fafc')
ax.set_facecolor('#f8fafc')

for i, (name, start, duration, color) in enumerate(phases):
    y = len(phases) - 1 - i
    ax.barh(y, duration, left=start-1, height=0.55, color=color,
            edgecolor='white', linewidth=1.5, alpha=0.88)
    label_txt = f'S{start}' if duration == 1 else f'S{start}–S{start+duration-1}'
    ax.text(start - 1 + duration/2, y, label_txt,
            ha='center', va='center', fontsize=9.5, color=WHITE, fontweight='bold')

ax.set_yticks(range(len(phases)))
ax.set_yticklabels([p[0] for p in reversed(phases)], fontsize=9.5)
ax.set_xticks(range(10))
ax.set_xticklabels([f'S{i+1}' for i in range(10)], fontsize=9.5)
ax.set_xlabel('Semaines', fontsize=11, color=NAVY)
ax.set_title('Diagramme de Gantt — Planification du Projet (10 semaines)',
             fontsize=13, fontweight='bold', color=NAVY, pad=15)
ax.set_xlim(0, 10)
ax.set_ylim(-0.5, 6.5)
ax.grid(axis='x', alpha=0.3)
for spine in ['top', 'right']:
    ax.spines[spine].set_visible(False)

# Jalons : alternance haut/bas pour éviter le chevauchement
milestones = [
    (3,  'Fin fit\nPCB',           5.9, True),
    (5,  'API\ndéployée',          5.9, False),
    (8,  'Fin module\nalimentaire', 5.5, True),
    (9,  '180 tests\npassés',      5.5, False),
    (10, 'Rendu\nfinal',           5.9, True),
]
for x, label, y_lbl, left_align in milestones:
    ax.axvline(x, color='#94a3b8', lw=1.2, ls=':', alpha=0.7)
    ha = 'right' if left_align else 'left'
    xoff = -0.08 if left_align else 0.08
    ax.text(x + xoff, y_lbl, label,
            ha=ha, va='center', fontsize=7.5, color=NAVY,
            style='italic', multialignment='center',
            bbox=dict(boxstyle='round,pad=0.25', fc='#e0e7ff',
                      ec='#6366f1', lw=0.7, alpha=0.9))

plt.tight_layout()
save('fig14_gantt.png', fig)

print('\nDone — 2 figures corrigées.')
