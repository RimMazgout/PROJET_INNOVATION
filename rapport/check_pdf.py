# -*- coding: utf-8 -*-
"""Rend chaque page du PDF en image + detecte les debordements de marge."""
import pymupdf
import os
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PDF = "Rapport_Projet_Innovation_pdflatex.pdf"
OUTDIR = "pdf_pages"
os.makedirs(OUTDIR, exist_ok=True)

doc = pymupdf.open(PDF)
print(f"Nombre de pages: {len(doc)}")

# Marges attendues: 2.5cm partout, page A4 = 21 x 29.7 cm
cm_to_pt = 28.3465
page_w_pt, page_h_pt = 21 * cm_to_pt, 29.7 * cm_to_pt
margin_pt = 2.5 * cm_to_pt
tolerance = 3.0  # points de tolerance (environ 1mm)

issues = []

for i, page in enumerate(doc):
    pno = i + 1
    rect = page.rect
    # Rendu image 150 dpi
    pix = page.get_pixmap(dpi=150)
    pix.save(os.path.join(OUTDIR, f"page_{pno:02d}.png"))

    # Verifier les blocs de texte qui depassent la zone de marge
    text_dict = page.get_text("dict")
    for block in text_dict.get("blocks", []):
        bbox = block.get("bbox")
        if not bbox:
            continue
        x0, y0, x1, y1 = bbox
        if x0 < margin_pt - tolerance or x1 > page_w_pt - margin_pt + tolerance:
            txt = ""
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    txt += span.get("text", "")
            if txt.strip():
                issues.append((pno, "texte", x0, x1, txt.strip()[:60]))

    # Verifier les images/dessins qui depassent
    for img in page.get_images(full=True):
        pass  # positions traitees via get_image_bbox si besoin

    for xref in page.get_images(full=True):
        try:
            bbox = page.get_image_bbox(xref)
            if bbox and (bbox.x0 < margin_pt - tolerance or bbox.x1 > page_w_pt - margin_pt + tolerance):
                issues.append((pno, "image", bbox.x0, bbox.x1, "image debordante"))
        except Exception:
            pass

print(f"\n{len(issues)} depassement(s) potentiel(s) detecte(s):")
for pno, kind, x0, x1, txt in issues:
    print(f"  Page {pno} [{kind}] x0={x0:.1f} x1={x1:.1f} (limite droite={page_w_pt - margin_pt:.1f}) : {txt}")

doc.close()
print("\nRendu termine dans", OUTDIR)
