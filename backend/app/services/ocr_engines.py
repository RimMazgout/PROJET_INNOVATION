"""
Lecture d'étiquette par combinaison de moteurs OCR (processeur seul).

Étapes :
  1. RapidOCR (PP-OCRv4, ONNX, ~16 Mo de modèles) lit toute l'image :
     rapide, il fournit les zones de texte et repère l'en-tête « Ingrédients ».
  2. Si un en-tête est trouvé, la zone située dessous est recadrée, agrandie
     et relue par EasyOCR, plus robuste sur les fonds colorés.
  3. Si aucune lecture n'est exploitable : EasyOCR sur l'image entière,
     puis Tesseract en dernier recours.
  4. La lecture retenue est celle qui donne le plus d'éléments reconnus par
     les bases d'ingrédients et d'additifs. Ce critère est général : aucune
     photo n'a de traitement particulier.
  5. Correction limitée aux confusions de caractères connues de l'OCR
     (l/I/1, 0/O, rn/m), appliquée seulement quand le mot lu est inconnu et
     que le mot corrigé existe dans les bases. Chaque correction est renvoyée.

Si un moteur ne se charge pas, il est ignoré ; si la combinaison échoue,
ocr_service.extract_text_legacy() (EasyOCR puis Tesseract) prend le relais.
"""
from __future__ import annotations

import logging
import re
import time
from functools import lru_cache
from typing import Optional

import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

_RAPID = None
_RAPID_FAILED = False
HEADER_RE = re.compile(r"ingr[eé]dients?|ingredientes|المكونات|مكونات")
END_RE = re.compile(r"conserv|contains?\b|allerg|peut contenir|may contain|nutrition|fabriqu|manufactur|"
                    r"produit (?:par|du|en)|distribu|poids net|net weight|pr[eé]par[eé]|a consommer|"
                    r"à consommer|best before|dlc|ddm|lot\b|e-?mail|www\.|\.com\b")
MAX_SIDE = 2000          # au-delà, l'image est réduite pour la lecture d'ensemble


def _rapid():
    global _RAPID, _RAPID_FAILED
    if _RAPID is None and not _RAPID_FAILED:
        try:
            from rapidocr_onnxruntime import RapidOCR
            _RAPID = RapidOCR()
        except Exception as exc:
            _RAPID_FAILED = True
            logger.warning("RapidOCR indisponible (repli sur EasyOCR/Tesseract) : %s", exc)
    return _RAPID


def engines_status() -> dict:
    from app.services.ocr_service import _get_easyocr_reader
    return {"rapidocr": _rapid() is not None, "easyocr": _get_easyocr_reader() is not None}


# ---------------------------------------------------------------------------
# Lecture brute
# ---------------------------------------------------------------------------
def _resize_max(arr: np.ndarray, side: int) -> tuple[np.ndarray, float]:
    h, w = arr.shape[:2]
    f = min(1.0, side / max(h, w))
    if f < 1.0:
        arr = cv2.resize(arr, (int(w * f), int(h * f)), interpolation=cv2.INTER_AREA)
    return arr, f


def _boxes_rapid(arr: np.ndarray) -> list[tuple[float, float, float, float, str, float]]:
    """(y_haut, y_bas, x_gauche, x_droite, texte, confiance) pour chaque zone."""
    eng = _rapid()
    if eng is None:
        return []
    res, _ = eng(arr)
    out = []
    for box, txt, conf in res or []:
        ys = [p[1] for p in box]; xs = [p[0] for p in box]
        out.append((min(ys), max(ys), min(xs), max(xs), str(txt), float(conf)))
    return out


def _lines(boxes) -> list[str]:
    """Regroupe les zones en lignes de lecture (haut → bas, gauche → droite)."""
    if not boxes:
        return []
    items = sorted(boxes, key=lambda b: (b[0] + b[1]) / 2)
    hmed = float(np.median([b[1] - b[0] for b in items]))
    rows, cur = [], [items[0]]
    for b in items[1:]:
        cy = (b[0] + b[1]) / 2
        if abs(cy - np.mean([(c[0] + c[1]) / 2 for c in cur])) <= hmed * 0.6:
            cur.append(b)
        else:
            rows.append(cur); cur = [b]
    rows.append(cur)
    return [" ".join(b[4] for b in sorted(r, key=lambda b: b[2])) for r in rows]


def _easyocr_text(arr: np.ndarray) -> str:
    from app.services.ocr_service import _get_easyocr_reader
    rd = _get_easyocr_reader()
    if rd is None:
        return ""
    try:
        return "\n".join(str(t) for t in rd.readtext(arr, detail=0, paragraph=True))
    except Exception as exc:
        logger.warning("EasyOCR a échoué : %s", exc)
        return ""


# ---------------------------------------------------------------------------
# Correction des confusions de caractères, validée par les bases
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _vocab() -> frozenset:
    from app.services import ingredients_db as db
    from app.services.preservatives_db import _get_index
    words = set()
    for name in db.get_taxonomy().index:
        words.update(re.findall(r"[a-z]{3,}", name))
    for name in _get_index().all_names_sorted:
        words.update(re.findall(r"[a-z]{3,}", db.norm(name)))
    words.update({"ingredients", "ingredient", "ingredientes", "contains", "contient", "traces"})
    return frozenset(words)


_SWAPS = [("l", "i"), ("i", "l"), ("1", "i"), ("1", "l"), ("0", "o"), ("rn", "m"), ("vv", "w")]


def fix_confusions(text: str) -> tuple[str, list[dict]]:
    """Remplace un mot inconnu par sa variante à confusion de caractères connue,
    seulement si cette variante existe dans les bases. Renvoie les corrections."""
    from app.services import ingredients_db as db
    vocab = _vocab()
    fixes = []

    def repl(m):
        raw = m.group(0)
        low = db.norm(raw)
        if len(low) < 4 or low in vocab or not re.fullmatch(r"[a-z0-9]+", low):
            return raw
        for a, b in _SWAPS:
            if a not in low:
                continue
            # une seule position modifiée à la fois, puis toutes les positions
            cands = [low[:i] + b + low[i + len(a):] for i in range(len(low)) if low.startswith(a, i)]
            cands.append(low.replace(a, b))
            for c in cands:
                if c in vocab:
                    out = c.upper() if raw.isupper() else (c.capitalize() if raw[:1].isupper() else c)
                    fixes.append({"read": raw, "corrected": out, "rule": f"{a}→{b}"})
                    return out
        return raw

    return re.sub(r"[A-Za-z0-9]+", repl, text), fixes


# ---------------------------------------------------------------------------
# Évaluation d'une lecture (critère général, identique pour toutes les images)
# ---------------------------------------------------------------------------
def _score(text: str) -> tuple[float, bool]:
    from app.services import ingredients_db as db
    res = db.analyze_list(text or "", require_header=True)
    c = res["counts"]
    return c["reconnu"] + c["additif"] + 0.5 * c["partiel"] - 0.25 * c["inconnu"], res["header_found"]


# ---------------------------------------------------------------------------
# Lecture combinée
# ---------------------------------------------------------------------------
def read_label(pil_image: Image.Image):
    from app.services.ocr_service import (OCRResult, _detect_date, _ingredient_score, _is_blurry,
                                          _quality_gate, _preprocess_white_bg, _run_tesseract)
    if _rapid() is None:
        return None                       # repli complet sur l'ancienne chaîne

    t0 = time.time()
    full = np.array(pil_image.convert("RGB"))
    small, f = _resize_max(full, MAX_SIDE)
    boxes = _boxes_rapid(small)
    rapid_text = "\n".join(_lines(boxes))
    blurry = _is_blurry(cv2.cvtColor(small, cv2.COLOR_RGB2BGR))
    confident = len(boxes) >= 3 and float(np.mean([b[5] for b in boxes])) >= 0.85
    if blurry and not confident:
        return OCRResult(text=None, uncertain=True, ingredient_line_found=False,
                         ocr_method="Vérification qualité — image floue", detected_date=None,
                         date_context=None, date_needs_confirmation=True,
                         quality_note=("L'image est trop floue pour une lecture fiable. Rapprochez-vous de "
                                       "l'étiquette, stabilisez l'appareil et photographiez la liste en face."))

    candidates = []                      # (score, en-tête trouvé, texte, méthode)

    def add(text, method):
        fixed, fixes = fix_confusions(text)
        s, hdr = _score(fixed)
        candidates.append((s, hdr, fixed, method, fixes))

    add(rapid_text, "RapidOCR PP-OCRv4")
    from app.services import ingredients_db as db
    first = db.analyze_list(candidates[0][2], require_header=True)
    rapid_clean = (first["header_found"] and candidates[0][0] >= 3
                   and first["counts"]["inconnu"] <= 1)

    # Zone de la liste : sous l'en-tête, jusqu'à la première section suivante.
    hdrs = [] if rapid_clean else [b for b in boxes if HEADER_RE.search(db.norm(fix_confusions(b[4])[0]))]
    if hdrs:
        hb = min(hdrs, key=lambda b: b[0])
        hh = max(8.0, hb[1] - hb[0])
        below = sorted(b for b in boxes if b[0] > hb[1] + hh * 0.3)
        ends = [b[0] for b in below if END_RE.search(db.norm(b[4]))]
        y_end = min(ends) if ends else min(small.shape[0], hb[0] + hh * 12)
        y_end = min(y_end, hb[0] + small.shape[0] * 0.5)
        x0 = max(0.0, hb[2] - hh * 2)
        Y0, Y1, X0 = int(max(0, hb[0] - hh * 0.3) / f), int(y_end / f), int(x0 / f)
        crop = full[Y0:max(Y1, Y0 + 1), X0:]
        if crop.size:
            # Agrandissement réglé sur la hauteur des lignes de texte de la zone
            # (pas sur l'en-tête, souvent plus grand) ; 2× si aucune ligne n'a été détectée.
            inner = [b[1] - b[0] for b in boxes if hb[1] <= b[0] < y_end]
            line_h = (float(np.median(inner)) if inner else hh / 2) / f
            zoom = float(np.clip(40.0 / max(line_h, 1.0), 1.0, 3.0)) if inner else 2.0
            crop = cv2.resize(crop, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_CUBIC)
            crop, _ = _resize_max(crop, 2600)
            add(_easyocr_text(crop), f"EasyOCR (zone ingrédients ×{zoom:.1f})")

    best = max(candidates, key=lambda c: (c[0], c[1]))
    if best[0] < 3:
        add(_easyocr_text(small), "EasyOCR (image entière)")
        best = max(candidates, key=lambda c: (c[0], c[1]))
    if best[0] <= 0:
        t = _run_tesseract(Image.fromarray(_preprocess_white_bg(cv2.cvtColor(small, cv2.COLOR_RGB2BGR))))
        if t:
            add(t, "Tesseract (dernier recours)")
            best = max(candidates, key=lambda c: (c[0], c[1]))

    score, header, text, method, fixes = best
    cleaned = "\n".join(l.strip() for l in text.splitlines() if len(l.strip()) > 2).strip() or None
    ingredient_line_found, uncertain, quality_note = _quality_gate(cleaned, _ingredient_score(cleaned or ""))

    # Fragments inconnus dans la liste : la lecture est signalée comme partielle.
    lst = db.analyze_list(cleaned or "", require_header=True)
    unknown = lst["counts"]["inconnu"] + lst["counts"]["partiel"]
    if not uncertain and quality_note is None and unknown:
        quality_note = (f"Lecture potentiellement partielle : {unknown} fragment(s) de la liste n'ont pas été "
                        "reconnus (mots déformés ou absents des bases). Vérifiez sur l'étiquette.")
    if not lst["header_found"] and not uncertain:
        uncertain = True
        quality_note = quality_note or ("L'en-tête « Ingrédients » n'a pas été lu : la liste n'est peut-être pas "
                                        "sur cette face, ou elle est illisible.")

    date_text = (cleaned or "") + "\n" + rapid_text
    detected_date, date_context = _detect_date(date_text)
    methods = " ; ".join(sorted({c[3] for c in candidates}))
    res = OCRResult(text=cleaned, uncertain=uncertain, ingredient_line_found=ingredient_line_found,
                    ocr_method=f"{method} — retenu parmi : {methods} ({time.time() - t0:.0f} s)",
                    detected_date=detected_date, date_context=date_context,
                    date_needs_confirmation=True, quality_note=quality_note)
    res.corrections = fixes
    return res
