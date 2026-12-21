# Rapport de Projet d'Innovation — ENSA Al-Hoceima 2025-2026

## Contenu du dossier

```
rapport/
├── Rapport_Projet_Innovation.tex          # Version XeLaTeX (Times New Roman)
├── Rapport_Projet_Innovation_pdflatex.tex # Version pdflatex (Latin Modern)
├── generate_figures.py                    # Script Python pour générer les figures
├── figures/                               # Dossier des 14 figures PNG
│   ├── fig1_architecture.png             (147 KB)
│   ├── fig2_pipeline_pcb.png             (100 KB)
│   ├── fig3_pipeline_ocr.png             (113 KB)
│   ├── fig4_etiquette.png               (2524 KB) — image réelle aicha.jpg
│   ├── fig5_roc_curve.png                (142 KB) — données réelles evaluation_results.json
│   ├── fig6_interface_pcb.png            (102 KB)
│   ├── fig7_interface_alimentaire.png    (132 KB)
│   ├── fig8_use_case_uml.png             (180 KB)
│   ├── fig9_sequence_etiquette.png       (124 KB)
│   ├── fig10_backend_architecture.png    (118 KB)
│   ├── fig11_class_diagram.png           (147 KB)
│   ├── fig12_confusion_matrix.png         (91 KB)
│   ├── fig13_sensitivity_bar.png          (72 KB)
│   └── fig14_gantt.png                    (98 KB)
└── README.md                              # Ce fichier
```

---

## Compilation sur Overleaf (recommandé)

1. Créer un compte sur [overleaf.com](https://www.overleaf.com) (gratuit)
2. Cliquer sur **New Project → Upload Project**
3. Uploader le ZIP `Rapport_Innovation_Overleaf.zip`
4. Dans le menu **Settings** (engrenage), changer le compilateur en **XeLaTeX**
5. Cliquer sur **Recompile**

> La version XeLaTeX utilise Times New Roman via `fontspec`.
> Si vous préférez la version pdflatex (Latin Modern), sélectionnez
> `Rapport_Projet_Innovation_pdflatex.tex` comme fichier principal et
> compilez avec **pdfLaTeX**.

---

## Compilation locale

### Avec TeX Live (Linux/Mac/Windows)

```bash
# XeLaTeX (deux passes pour les références croisées)
xelatex -interaction=nonstopmode Rapport_Projet_Innovation.tex
xelatex -interaction=nonstopmode Rapport_Projet_Innovation.tex

# OU pdflatex
pdflatex -interaction=nonstopmode Rapport_Projet_Innovation_pdflatex.tex
pdflatex -interaction=nonstopmode Rapport_Projet_Innovation_pdflatex.tex
```

### Installation de TeX Live

- Windows : [tug.org/texlive](https://tug.org/texlive/)
- Ubuntu/Debian : `sudo apt install texlive-full`
- macOS : [MacTeX](https://tug.org/mactex/)

---

## Régénérer les figures

```bash
cd rapport/
pip install matplotlib pillow scikit-learn numpy
python generate_figures.py
```

Toutes les figures sont générées en 200 DPI dans le dossier `figures/`.

---

## Structure du rapport

| Chapitre | Titre | Pages est. |
|----------|-------|-----------|
| — | Résumé / Abstract / Abréviations | 3 |
| — | Introduction générale | 3 |
| 1 | Contexte général et gestion du projet | 8 |
| 2 | Fondements théoriques et état de l'art | 10 |
| 3 | Approche méthodologique et solution proposée | 12 |
| 4 | Réalisation, expérimentation et résultats | 15 |
| 5 | Conception et architecture du système | 12 |
| 6 | Outils et technologies utilisés | 8 |
| — | Conclusion générale | 2 |
| — | Références (17) + Annexes (4) | 10 |
| **Total** | | **~83 pages** |

---

## Figures générées

| Figure | Description | Données source |
|--------|-------------|---------------|
| fig1 | Architecture système globale | Schéma manuel |
| fig2 | Pipeline PatchCore | Schéma manuel |
| fig3 | Pipeline OCR (flowchart) | Schéma manuel |
| fig4 | Étiquette Aïcha + annotations | `aicha.jpg` réel |
| fig5 | Courbe ROC + distributions | `evaluation_results.json` réel |
| fig6 | Interface PCB (mockup) | Schéma manuel |
| fig7 | Interface alimentaire (mockup) | Schéma manuel |
| fig8 | Diagramme UML use case | Schéma manuel |
| fig9 | Diagramme de séquence | Schéma manuel |
| fig10 | Architecture backend | Schéma manuel |
| fig11 | Diagramme de classes UML | Schéma manuel |
| fig12 | Matrice de confusion | `evaluation_results.json` réel |
| fig13 | Rappel par type de défaut | `evaluation_results.json` réel |
| fig14 | Diagramme de Gantt | Schéma manuel |

---

## Notes

- Les figures fig4, fig5, fig12 et fig13 utilisent des **données réelles** du projet.
- Les accents français sont gérés directement par XeLaTeX (UTF-8 natif avec fontspec).
- La version pdflatex utilise des commandes LaTeX classiques (`\'e`, `\`a`, etc.)
  pour la compatibilité maximale.
- Toutes les licences des outils utilisés sont libres (MIT, BSD, Apache 2.0).
