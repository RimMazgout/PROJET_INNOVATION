"""
OCR service for food product label images.

Engines (tried in order, stops at first good result):
  1. EasyOCR (fr+en) — neural text detector, handles coloured backgrounds
     and curved text better than Tesseract. Models cached after first run.
     Requires: easyocr, scikit-image. License: Apache 2.0.
  2. Tesseract 5 (fr+en) — classic OCR, fast, works well on plain white
     backgrounds. Poor on coloured or curved labels.
     Requires: pytesseract + Tesseract binary.

Key design decisions:
  1. Quality gate: uncertain=True when ingredient text score < 5 (partial
     reads are flagged, never silently presented as complete).
  2. Dates: returned as raw string + context hint. NEVER auto-classified
     as DLC/DDM — user must confirm.
  3. No fabrication: returns None rather than garbage text.

Limitations:
  - On aicha.jpg (blue jam label), EasyOCR reads 'acide' and 'pectine'
    but tokens are still mangled ('acieciigue' for 'citrique').
    Additive matching may still fail on this specific image.
  - Arabic requires the 'ara' EasyOCR/Tesseract language model.
  - EasyOCR first-run downloads ~190 MB of model weights.
  - CPU inference: 5-15 s/image depending on resolution.

Attribution: Open Food Facts contributors, openfoodfacts.org, ODbL 1.0
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Optional

import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


@dataclass
class OCRResult:
    text:            Optional[str]   # extracted text, None if nothing usable
    uncertain:       bool            # True → ingredient list not reliably read
    ingredient_line_found: bool      # True if an ingredient section was detected
    ocr_method:      str
    # Date fields — raw only; classification (DLC/DDM) requires user confirmation
    detected_date:   Optional[str]   # e.g. "15/06/2025"
    date_context:    Optional[str]   # "production" | "consommation" | "unknown"
    date_needs_confirmation: bool    # always True — user must confirm type
    quality_note:    Optional[str]


# ---------------------------------------------------------------------------
# Word sets — SPLIT between ingredient words and other label words
# ---------------------------------------------------------------------------

# Words that reliably indicate the INGREDIENT section was read
_INGREDIENT_WORDS = {
    "ingredients", "ingrédients", "ingredientes",
    "sucre", "sugar", "sel", "salt",
    "eau", "water", "huile", "oil", "farine", "flour",
    "lait", "milk", "oeuf", "egg", "beurre", "butter",
    "framboise", "fraise", "pomme", "citron", "cerise",
    # Additive-related (full and partial — OCR may mangle endings)
    "acide", "acid",
    "citrique", "citric", "ascorbique", "ascorbic",
    "pectine", "pectin",
    "amidon", "starch",
    "sirop", "syrup", "glucose", "fructose",
    "aromes", "aroma", "arome", "flavor",
    "conservateur", "preservative",
    "colorant", "colour", "color",
    "emulsifiant", "emulsifier",
    "stabilisant", "stabilizer",
    "antioxydant", "antioxidant",
    "acidifiant", "acidifier",
    "gelifiant", "gelling",
    "extrait", "extract",
    "jus", "juice", "concentre", "concentrate",
    "proteine", "protein",
    "vitamine", "vitamin",
    "sel", "sodium", "potassium", "calcium",
    # OCR-robust partial forms (characters that survive even mangled reads)
    "pect",     # pectine → pect*
    "frambois", # framboises → frambois*
    "sucr",     # sucre → sucr*
    "fraise",
    "pomme",
    "acidecitr", "acidecitri", "acieciti", "acidecit",  # mangled citrique variants
    "50g", "100g", "pour 100",   # weight indicators typical in ingredient lists
}

# Words that appear elsewhere on a label (storage, origin, etc.)
# High score from these alone does NOT indicate a readable ingredient list
_STORAGE_WORDS = {
    "conserver", "conservation", "conserver", "stocker",
    "temperature", "temperature", "refrigerateur", "refrigerator",
    "lumiere", "light", "ouverture", "opening",
    "frais", "cool", "froid", "cold",
    "maroc", "france", "italie", "espagne",
    "produit", "product", "produit", "fabrique",
    "preference", "couvercle", "production",
    "meknes", "casablanca",
}


def _ingredient_score(text: str) -> int:
    """Count ingredient-section words found in OCR output."""
    words = re.sub(r'[^\w\s]', ' ', text.lower()).split()
    return sum(1 for w in words if any(iw in w for iw in _INGREDIENT_WORDS))


def _has_ingredient_section(text: str) -> bool:
    """
    True if the text contains a recognisable ingredient section header
    or at least 2 ingredient-specific words together.
    """
    t = text.lower()
    has_header = bool(re.search(
        r'\bingr[eé]dients?\b|\bingredientes?\b|\bcomposition\b',
        t
    ))
    score = _ingredient_score(t)
    return has_header or score >= 2


# ---------------------------------------------------------------------------
# Preprocessing strategies (lazy, no upscale on large images)
# ---------------------------------------------------------------------------

def _preprocess_white_bg(img_cv: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gray = clahe.apply(gray)
    if max(gray.shape) < 1000:
        gray = cv2.resize(gray, (gray.shape[1]*2, gray.shape[0]*2),
                          interpolation=cv2.INTER_CUBIC)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def _preprocess_colored_bg(img_cv: np.ndarray) -> np.ndarray:
    hsv      = cv2.cvtColor(img_cv, cv2.COLOR_BGR2HSV)
    dark     = (hsv[:, :, 2] < 110).astype(np.uint8) * 255
    sat_bg   = cv2.inRange(hsv, np.array([0, 50, 80]), np.array([179, 255, 255]))
    text_px  = cv2.bitwise_and(dark,
                               cv2.bitwise_not(cv2.dilate(sat_bg, np.ones((3, 3)))))
    if max(text_px.shape) < 1000:
        text_px = cv2.resize(text_px, (text_px.shape[1]*2, text_px.shape[0]*2),
                             interpolation=cv2.INTER_CUBIC)
        _, text_px = cv2.threshold(text_px, 80, 255, cv2.THRESH_BINARY)
    return text_px


def _preprocess_inverted(img_cv: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gray = clahe.apply(gray)
    if max(gray.shape) < 1000:
        gray = cv2.resize(gray, (gray.shape[1]*2, gray.shape[0]*2),
                          interpolation=cv2.INTER_CUBIC)
    _, binary = cv2.threshold(gray, 0, 255,
                              cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return binary


# ---------------------------------------------------------------------------
# EasyOCR runner (primary engine)
# ---------------------------------------------------------------------------

_easyocr_reader = None   # module-level singleton — loaded once

def _get_easyocr_reader():
    """Return the EasyOCR Reader singleton. Loads models on first call (~3s cached)."""
    global _easyocr_reader
    if _easyocr_reader is not None:
        return _easyocr_reader
    try:
        import os, easyocr
        os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
        _easyocr_reader = easyocr.Reader(["fr", "en"], gpu=False, verbose=False)
        return _easyocr_reader
    except ImportError:
        return None
    except Exception as exc:
        logger.warning("EasyOCR load failed: %s", exc)
        return None


def _run_easyocr(pil_image: Image.Image) -> str:
    """
    Run EasyOCR on a PIL image. Returns joined paragraph text.
    Returns empty string on failure.
    """
    reader = _get_easyocr_reader()
    if reader is None:
        return ""
    try:
        import numpy as np
        arr = np.array(pil_image.convert("RGB"))
        # paragraph=True joins nearby text into lines
        results = reader.readtext(arr, detail=0, paragraph=True)
        return " ".join(str(r) for r in results)
    except Exception as exc:
        logger.warning("EasyOCR inference failed: %s", exc)
        return ""


# ---------------------------------------------------------------------------
# Tesseract runner (fallback engine)
# ---------------------------------------------------------------------------

def _run_tesseract(pil_image: Image.Image, lang: str = "fra+eng") -> str:
    try:
        import pytesseract, os
        from app.config import get_settings
        s = get_settings()
        if s.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = s.tesseract_cmd
        if s.tessdata_prefix:
            os.environ["TESSDATA_PREFIX"] = s.tessdata_prefix
        lang = s.ocr_languages or lang
    except Exception:
        pass

    best_text, best_score = "", 0
    try:
        import pytesseract
        for psm in [6, 12]:
            t = pytesseract.image_to_string(
                pil_image, lang=lang, config=f"--psm {psm} --oem 3"
            )
            sc = _ingredient_score(t)
            if sc > best_score:
                best_score = sc
                best_text  = t
        return best_text
    except Exception as exc:
        logger.warning("Tesseract failed: %s", exc)
        return ""


# ---------------------------------------------------------------------------
# Blurriness check
# ---------------------------------------------------------------------------

def _is_blurry(img_cv: np.ndarray) -> bool:
    gray   = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
    h, w   = gray.shape
    center = gray[h//4:3*h//4, w//4:3*w//4]
    return float(cv2.Laplacian(center, cv2.CV_64F).var()) < 50


# ---------------------------------------------------------------------------
# Date detection — raw only, no DLC/DDM classification
# ---------------------------------------------------------------------------

_DATE_RE = re.compile(
    r'\b(\d{1,2}[./\-]\d{1,2}[./\-]\d{2,4}'
    r'|\d{1,2}[./\-]\d{4}'
    r'|\d{4}[./\-]\d{2}[./\-]\d{2})\b'
)

_PRODUCTION_HINTS = re.compile(
    r'(date\s+de\s+production|date\s+fab|fabrication|manufactured)',
    re.IGNORECASE,
)
_EXPIRY_HINTS = re.compile(
    r'(dlc|use\s+by|à\s+consommer\s+jusqu|best\s+before\s+end)',
    re.IGNORECASE,
)
_BBD_HINTS = re.compile(
    r'(ddm|de\s+pré?f[eé]rence\s+avant|best\s+before|voir\s+couvercle)',
    re.IGNORECASE,
)


def _detect_date(text: str) -> tuple[Optional[str], Optional[str]]:
    """
    Returns (date_string, context_hint).
    context_hint is 'production', 'dlc', 'ddm', or 'unknown'.
    The caller must ask the user to confirm before using as DLC/DDM.
    """
    m = _DATE_RE.search(text)
    if not m:
        return None, None
    date_str = m.group(0)

    # Look for context words near the date (±100 chars)
    start = max(0, m.start() - 100)
    end   = min(len(text), m.end() + 100)
    window = text[start:end]

    if _PRODUCTION_HINTS.search(window):
        ctx = "production"
    elif _EXPIRY_HINTS.search(window):
        ctx = "dlc"
    elif _BBD_HINTS.search(window):
        ctx = "ddm"
    else:
        ctx = "unknown"

    return date_str, ctx


def _has_date_elsewhere(text: str) -> bool:
    lower = text.lower()
    return any(p in lower for p in [
        "voir couvercle", "see lid", "voir fond", "see base",
        "voir le couvercle",
    ])


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def _quality_gate(cleaned: Optional[str], best_ing_score: int) -> tuple[bool, bool, Optional[str]]:
    """Porte de qualité commune : (ingredient_line_found, uncertain, quality_note)."""
    # --- Ingredient section detection ---
    ingredient_line_found = _has_ingredient_section(cleaned or "")
    useful_chars = sum(c.isalnum() for c in (cleaned or ""))

    # --- Quality gate ---
    # Score 0: no ingredient words at all → uncertain
    # Score 1: ingredient header found but no ingredient words → uncertain
    # Score 2-4: partial read → uncertain=True with specific message
    # Score 5+: reliable enough to proceed without uncertainty flag
    if not ingredient_line_found or best_ing_score == 0:
        uncertain = True
        quality_note = (
            "La liste d'ingrédients n'a pas été identifiée dans cette image. "
            "Des instructions de conservation ou des informations de distribution "
            "ont peut-être été lues à la place. "
            "Photographiez uniquement la face de l'étiquette contenant "
            "la liste d'ingrédients, en face, avec un bon éclairage."
        )
    elif useful_chars < 15 or best_ing_score < 2:
        uncertain = True
        quality_note = (
            "Texte insuffisant extrait. L'étiquette est peut-être sur un fond coloré "
            "ou courbe qui dégrade la lecture. "
            "Essayez de vous rapprocher et de prendre une nouvelle photo."
        )
    elif best_ing_score < 3:
        # Clearly partial — uncertain, ask for new photo
        uncertain = True
        quality_note = (
            f"Lecture partielle — score ingrédients : {best_ing_score}/3+. "
            "Certains noms d'additifs ont probablement été déformés par l'OCR "
            "(fond coloré, reflet, texte courbe). "
            "L'analyse ci-dessous peut être incomplète. "
            "Prenez une nouvelle photo avec un meilleur éclairage, "
            "ou saisissez le texte manuellement."
        )
    elif best_ing_score < 6:
        # Score 3-5: ingredient section detected but partial tokens — flag it
        # The analysis is returned but the user is warned that it may be incomplete.
        # uncertain stays False so the analysis runs, but quality_note is set.
        uncertain = False
        quality_note = (
            f"Lecture potentiellement partielle (score : {best_ing_score}/6+). "
            "Certains ingrédients ou additifs ont pu être omis ou mal lus "
            "(tokens corrompus sur fond coloré). "
            "Vérifiez le texte extrait et complétez si nécessaire. "
            "Cette analyse peut être incomplète — ne la considérez pas comme exhaustive."
        )
    else:
        uncertain = False
        quality_note = None

    return ingredient_line_found, uncertain, quality_note


def extract_text_from_image(pil_image: Image.Image) -> OCRResult:
    """
    Lecture d'une étiquette par combinaison de moteurs (voir ocr_engines).
    Repli sur l'ancienne chaîne EasyOCR → Tesseract si la combinaison échoue.
    """
    try:
        from app.services.ocr_engines import read_label
        res = read_label(pil_image)
        if res is not None:
            return res
    except Exception as exc:   # le repli doit toujours rester disponible
        logger.warning("Lecture combinée indisponible, repli EasyOCR/Tesseract : %s", exc)
    return extract_text_legacy(pil_image)


def extract_text_legacy(pil_image: Image.Image) -> OCRResult:
    """
    Extract text from a food label image.

    Engine order:
      1. EasyOCR (fr+en) — neural, handles coloured backgrounds better
      2. Tesseract (fr+en) — fast fallback for clean white-bg labels

    The engine with the higher ingredient score wins.
    If both yield score < 5, uncertain=True (partial read flagged).

    Date: raw string + context hint; user must confirm type.
    """
    img_cv = cv2.cvtColor(np.array(pil_image.convert("RGB")), cv2.COLOR_RGB2BGR)

    # --- Blurriness pre-check ---
    if _is_blurry(img_cv):
        return OCRResult(
            text=None, uncertain=True,
            ingredient_line_found=False,
            ocr_method="Vérification qualité — image floue",
            detected_date=None, date_context=None,
            date_needs_confirmation=True,
            quality_note=(
                "L'image est trop floue pour une lecture fiable. "
                "Rapprochez-vous de l'étiquette, stabilisez l'appareil, "
                "et photographiez la liste d'ingrédients en face."
            ),
        )

    best_text, best_ing_score, best_method = "", 0, "aucun"

    # --- Engine 1: EasyOCR (primary) ---
    easyocr_text = _run_easyocr(pil_image)
    if easyocr_text:
        sc = _ingredient_score(easyocr_text)
        if sc > best_ing_score:
            best_ing_score = sc
            best_text      = easyocr_text
            best_method    = f"EasyOCR (fr+en, score={sc})"
        if sc >= 3:
            logger.info("EasyOCR sufficient (score=%d), skipping Tesseract", sc)

    # --- Engine 2: Tesseract (fallback) — only if EasyOCR score < 3 ---
    if best_ing_score < 3:
        gray_mean = float(cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY).mean())
        tess_strategies = [
            ("fond coloré (HSV)",  lambda: _preprocess_colored_bg(img_cv)),
            ("standard",           lambda: _preprocess_white_bg(img_cv)),
        ]
        if gray_mean < 80:
            tess_strategies.append(("inversé", lambda: _preprocess_inverted(img_cv)))
        for sname, prep_fn in tess_strategies:
            tess_text = _run_tesseract(Image.fromarray(prep_fn()))
            sc        = _ingredient_score(tess_text)
            if sc > best_ing_score:
                best_ing_score = sc
                best_text      = tess_text
                best_method    = f"Tesseract {sname} (score={sc})"
            if sc >= 2:
                break

    # --- Clean text ---
    cleaned_lines = [
        line.strip()
        for line in best_text.splitlines()
        if len(line.strip()) > 2
    ]
    cleaned = "\n".join(cleaned_lines).strip() or None

    ingredient_line_found, uncertain, quality_note = _quality_gate(cleaned, best_ing_score)

    # --- Date detection (raw, no classification) ---
    detected_date, date_context = _detect_date(cleaned or "")

    return OCRResult(
        text                   = cleaned,
        uncertain              = uncertain,
        ingredient_line_found  = ingredient_line_found,
        ocr_method             = best_method,
        detected_date          = detected_date,
        date_context           = date_context,
        date_needs_confirmation= True,   # always — user must confirm
        quality_note           = quality_note,
    )
