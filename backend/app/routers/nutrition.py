"""
Nutrition router — POST /api/v1/nutrition/analyze

Lit les valeurs visibles d'un tableau nutritionnel (image ou texte corrigé).
Ne calcule aucun score global et n'estime aucune valeur absente.
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.config import Settings, get_settings
from app.routers.ingredients import _decode_image
from app.services.nutrition_service import analyze_image, analyze_text

router = APIRouter(tags=["Nutrition"])

DISCLAIMER = (
    "Valeurs recopiées depuis l'étiquette par lecture automatique : vérifiez-les sur "
    "l'emballage. Une valeur « non disponible » n'a pas été lue, elle n'est pas nulle. "
    "Les repères affichés portent sur un nutriment à la fois et ne constituent ni un "
    "score global ni un avis médical."
)


@router.post("/nutrition/analyze")
async def analyze_nutrition(
    file: Optional[UploadFile] = File(default=None),
    text: Optional[str] = Form(default=None),
    settings: Settings = Depends(get_settings),
):
    """
    Fournir une image du tableau nutritionnel (file) ou son texte (text).

    Réponse : columns (en-têtes de colonnes lus), context, nutrients[]
    (key, label, status = lu | a_confirmer | suspect | non_disponible, entries[]
    avec basis/value/unit/qualifier pour chaque colonne, source_line,
    ocr_confidence, reference), energy, chart (anneau pour 100 g, barre pour
    100 ml, ou None), source (ocr | texte), ocr_text, ocr_method, blurry,
    needs_better_photo, quality_note, basis_note, disclaimer.
    """
    if text and text.strip():
        result = analyze_text(text.strip())
    elif file is not None:
        ct = (file.content_type or "").lower().split(";")[0].strip()
        if ct not in settings.allowed_image_types_list:
            raise HTTPException(status.HTTP_400_BAD_REQUEST,
                                f"Type MIME non supporté '{ct}'. Acceptés : {settings.allowed_image_types_list}")
        raw = await file.read(settings.max_upload_size_bytes + 1)
        if len(raw) > settings.max_upload_size_bytes:
            raise HTTPException(status.HTTP_400_BAD_REQUEST,
                                f"Fichier trop volumineux (> {settings.max_upload_size_bytes // (1024 * 1024)} Mo).")
        result = analyze_image(_decode_image(raw))
    else:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            "Fournissez une image (file) ou un texte (text).")

    read = [n for n in result["nutrients"] if n["status"] == "lu"]
    to_confirm = [n for n in result["nutrients"] if n["status"] in ("a_confirmer", "suspect")]
    result["found_count"] = len(read)
    result["confirm_count"] = len(to_confirm)
    result["needs_better_photo"] = result["blurry"] or len(read) < len(result["nutrients"])
    if result["blurry"]:
        result["quality_note"] = ("L'image est trop floue pour lire le tableau. Rapprochez-vous, "
                                  "stabilisez l'appareil et photographiez le tableau en face.")
    elif not read and not to_confirm:
        result["quality_note"] = ("Aucune valeur nutritionnelle n'a pu être lue de façon fiable. Vérifiez que "
                                  "la photo montre bien le tableau nutritionnel, net et sans reflet.")
    elif result["needs_better_photo"]:
        result["quality_note"] = ("Certaines valeurs n'ont pas pu être lues ou associées à leur colonne. "
                                  "Une photo plus nette du tableau, prise en face, permettrait de les compléter.")
    else:
        result["quality_note"] = None
    result["basis_note"] = ("Pour certaines lignes, la valeur ou sa base (100 g, 100 ml, portion) est à "
                            "confirmer : aucune classification ni graphique n'est calculé pour elles."
                            if to_confirm else None)
    result["disclaimer"] = DISCLAIMER
    return result
