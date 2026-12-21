"""
Ingredients router — POST /api/v1/ingredients/analyze

Simplified flow: image → OCR → analysis → result.
No mandatory text field. The user uploads or photographs the label;
the extracted text is returned for display (read-only, not for editing
in this endpoint — the UI may allow correction before a second call).

Error handling:
  400  invalid file type, too large, corrupt image, oversized dimensions
  200  with uncertain=True when OCR quality is too low
  200  with additives=[] and not_found message when nothing is recognised
"""
from __future__ import annotations

import io
import logging
from typing import Optional

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, File, status
from fastapi.responses import JSONResponse
from PIL import Image, UnidentifiedImageError

from app.config import Settings, get_settings
from app.services.ocr_service import extract_text_from_image
from app.services.preservatives_db import find_in_text, build_response_entry
from app.services.ingredients_db import analyze_list, get_stats as ingredient_stats

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Ingredients"])

MAX_DIMENSION = 4096   # px per side before OCR


def _decode_image(raw: bytes) -> Image.Image:
    """Decode, verify format, check dimensions. Raises HTTPException on failure."""
    ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
    try:
        pil = Image.open(io.BytesIO(raw))
        pil.verify()
        pil = Image.open(io.BytesIO(raw))
        fmt = (pil.format or "").upper()
        if fmt not in ALLOWED_FORMATS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Format réel '{fmt}' non accepté. "
                    f"Formats supportés : JPEG, PNG, WebP."
                ),
            )
        w, h = pil.size
        if w > MAX_DIMENSION or h > MAX_DIMENSION:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Image trop grande ({w}×{h} px). "
                    f"Dimension maximale : {MAX_DIMENSION} px par côté."
                ),
            )
        return pil.convert("RGB")
    except HTTPException:
        raise
    except (UnidentifiedImageError, Exception) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image illisible ou corrompue : {exc}",
        )


@router.post("/ingredients/analyze")
async def analyze_ingredients(
    file: Optional[UploadFile]  = File(default=None),
    text: Optional[str]         = Form(default=None),
    settings: Settings          = Depends(get_settings),
):
    """
    Analyse une étiquette alimentaire.

    Fournissez SOIT une image (file), SOIT un texte déjà extrait (text),
    SOIT les deux (l'image est lue par OCR, le texte manuel est prioritaire
    si renseigné).

    Réponse :
      ocr_text        : texte extrait par OCR (None si aucune image fournie)
      ocr_uncertain   : True si la qualité de lecture est insuffisante
      ocr_method      : méthode utilisée
      quality_note    : explication si la qualité est mauvaise
      detected_date   : date trouvée dans l'image, ou None
      date_on_label   : True si une date a été détectée
      additives       : additifs reconnus avec informations
      not_found       : message si aucun additif reconnu
      disclaimer      : avertissement sur les limites de l'analyse

    Limitations :
      - L'OCR ne garantit pas une lecture complète sur fond coloré.
      - La présence d'un additif ne renseigne pas sur la quantité consommée.
      - Cette application ne conclut jamais qu'un produit est sûr ou dangereux.
    """
    ocr_result  = None
    analysis_text = None

    # ── 1. Image → OCR ────────────────────────────────────────────────────
    if file is not None:
        ct = (file.content_type or "").lower().split(";")[0].strip()
        allowed = settings.allowed_image_types_list
        if ct not in allowed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Type MIME non supporté '{ct}'. Acceptés : {allowed}",
            )
        raw = await file.read(settings.max_upload_size_bytes + 1)
        if len(raw) > settings.max_upload_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Fichier trop volumineux (> {settings.max_upload_size_bytes // (1024*1024)} Mo).",
            )
        pil = _decode_image(raw)
        ocr_result = extract_text_from_image(pil)

    # ── 2. Text priority: manual overrides OCR ────────────────────────────
    if text and text.strip():
        analysis_text = text.strip()
    elif ocr_result and ocr_result.text and not ocr_result.uncertain:
        analysis_text = ocr_result.text
    elif ocr_result and ocr_result.text and ocr_result.uncertain:
        return JSONResponse({
            "ocr_text":               ocr_result.text,
            "ocr_uncertain":          True,
            "ingredient_line_found":  ocr_result.ingredient_line_found,
            "ocr_method":             ocr_result.ocr_method,
            "quality_note":           ocr_result.quality_note,
            "detected_date":          ocr_result.detected_date,
            "date_context":           ocr_result.date_context,
            "date_needs_confirmation": True,
            "additives":              [],
            "ingredients":            _ingredients(ocr_result.text, uncertain=True, from_ocr=True),
            "not_found":              (
                "Lecture incertaine — l'analyse des additifs n'a pas été effectuée. "
                "Reprenez la photo ou saisissez le texte manuellement ci-dessus."
            ),
            "disclaimer":             _disclaimer(),
        })
    elif ocr_result and not ocr_result.text:
        return JSONResponse({
            "ocr_text":               None,
            "ocr_uncertain":          True,
            "ingredient_line_found":  False,
            "ocr_method":             ocr_result.ocr_method,
            "quality_note":           ocr_result.quality_note or "Aucun texte extrait.",
            "detected_date":          None,
            "date_context":           None,
            "date_needs_confirmation": True,
            "additives":              [],
            "not_found":              None,
            "disclaimer":             _disclaimer(),
        })
    elif not file and not text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Fournissez une image (file) ou un texte (text).",
        )

    if not analysis_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Aucun texte utilisable pour l'analyse. Fournissez une image ou saisissez le texte.",
        )

    # ── 3. Analyse des additifs ────────────────────────────────────────────
    matches  = find_in_text(analysis_text)
    additives = [
        build_response_entry(term, entry, is_neg, is_amb)
        for term, entry, is_neg, is_amb in matches
    ]

    unknown_codes = [a["code"] for a in additives if a.get("is_unknown")]
    known         = [a for a in additives if not a.get("is_unknown")]

    if not known and not unknown_codes:
        not_found_msg = (
            "Aucun additif reconnu dans ce texte. "
            "Cela ne prouve pas l'absence d'additifs : les noms peuvent "
            "ne pas correspondre aux termes couverts par la base, "
            "ou le texte OCR peut contenir des erreurs de lecture."
            + (" L'OCR a signalé une lecture potentiellement partielle —"
               " des additifs ont pu être manqués."
               if (ocr_result and ocr_result.quality_note) else "")
        )
    elif not known and unknown_codes:
        not_found_msg = (
            f"Codes détectés ({', '.join(unknown_codes)}) mais non couverts "
            "par la base de référence. Consultez la fiche EFSA officielle."
        )
    else:
        not_found_msg = None

    return {
        "ocr_text":      ocr_result.text if ocr_result else None,
        "ocr_uncertain": ocr_result.uncertain if ocr_result else False,
        "ingredient_line_found": ocr_result.ingredient_line_found if ocr_result else False,
        "ocr_method":    ocr_result.ocr_method if ocr_result else "Texte saisi manuellement",
        "quality_note":  ocr_result.quality_note if ocr_result else None,
        "detected_date": ocr_result.detected_date if ocr_result else None,
        "date_context":  ocr_result.date_context if ocr_result else None,
        "date_needs_confirmation": True,
        "additives":     additives,
        "ingredients":   _ingredients(analysis_text, uncertain=bool(ocr_result and ocr_result.quality_note and not (text and text.strip())),
                                 from_ocr=not (text and text.strip())),
        "not_found":     not_found_msg,
        "disclaimer":    _disclaimer(),
    }


def _ingredients(text, uncertain: bool, from_ocr: bool = False) -> dict:
    """Ingrédients ordinaires reconnus (taxonomie OFF). Aucun code E ni avis de santé."""
    if not text:
        return {"items": [], "counts": {}, "reading_uncertain": uncertain, "header_found": False}
    res = analyze_list(text, require_header=from_ocr)
    res["reading_uncertain"] = uncertain
    return res


@router.get("/ingredients/taxonomy")
def taxonomy_stats():
    """Statistiques réelles de la taxonomie d'ingrédients chargée (entrées par langue)."""
    s = ingredient_stats()
    return {**s, "licence": "ODbL 1.0 (base) / DbCL 1.0 (contenus)",
            "attribution": "Open Food Facts contributors — https://openfoodfacts.org"}


def _disclaimer() -> str:
    return (
        "Informations issues de sources officielles (EFSA, règlement UE 1333/2008). "
        "La présence d'un additif sur une étiquette ne permet pas de connaître "
        "la quantité consommée. "
        "Cette application ne conclut jamais qu'un produit est dangereux ou sûr. "
        "Attribution données : Open Food Facts contributors, openfoodfacts.org, ODbL 1.0."
    )
