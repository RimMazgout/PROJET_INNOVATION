"""
Inspection router — POST /api/v1/inspect

Accepts an image upload, validates it, runs inference, returns the result.

Validation strategy (defence-in-depth):
  1. MIME type declared by the client must be in ALLOWED_IMAGE_TYPES.
     (Client-supplied; not trusted alone.)
  2. File size is capped by reading at most MAX_UPLOAD_SIZE_BYTES + 1 byte.
     The extra byte lets us detect oversized files without loading them fully.
  3. The image is decoded with PIL. If PIL cannot open it, it is rejected
     regardless of the declared MIME type. This catches mismatched extensions,
     truncated files, and non-image content disguised as images.

Error responses:
  400  wrong MIME type, file too large, or image decoding failed
  503  model not loaded
"""
from __future__ import annotations

import io
import logging

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.config import Settings, get_settings
from app.ml import model_state
from app.ml.inference import ModelNotLoadedError, inference_service

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Inspection"])


@router.post("/inspect")
async def inspect_image(
    file: UploadFile,
    settings: Settings = Depends(get_settings),
):
    """
    Inspect an uploaded image for defects.

    Returns anomaly score, optional binary decision, and a heatmap (base64 PNG).

    Limitations:
    - Trained on VisA pcb1 only. Results on other products are undefined.
    - Images are resized to 224x224; small defects (<5% of image area) may
      be missed or reduced in the downsampled representation.
    - The heatmap covers the full resized 224x224 image, not the original
      pixel grid.
    - If 'decision_available' is false, no threshold is loaded; only the
      raw anomaly score is returned.
    """
    # ── 1. Validate declared MIME type ────────────────────────────────────────
    ct      = (file.content_type or "").lower().split(";")[0].strip()
    allowed = settings.allowed_image_types_list
    if ct not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported content type '{ct}'. Allowed: {allowed}",
        )

    # ── 2. Read with size limit enforced BEFORE loading fully in memory ───────
    max_bytes = settings.max_upload_size_bytes
    # Read one extra byte so we can detect files that are exactly at the limit
    raw = await file.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"File exceeds the {max_bytes // (1024*1024)} MB size limit. "
                f"Received at least {len(raw)} bytes."
            ),
        )

    # ── 3. Verify actual image format by decoding (not just trusting MIME) ────
    try:
        pil = Image.open(io.BytesIO(raw))
        # Force full decode to catch truncated files
        pil.verify()
        # Re-open after verify() (PIL closes the file after verify)
        pil = Image.open(io.BytesIO(raw)).convert("RGB")
    except UnidentifiedImageError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "File could not be decoded as an image. "
                "The content does not match a supported image format "
                "(JPEG, PNG, WebP)."
            ),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image is corrupt or truncated: {exc}",
        )

    # ── 4. Check model availability ───────────────────────────────────────────
    if not model_state.is_model_loaded():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "The anomaly detection model is not loaded. "
                "Ensure MODEL_WEIGHTS_PATH is set and the server "
                "completed startup without errors."
            ),
        )

    # ── 5. Run inference ──────────────────────────────────────────────────────
    try:
        result = inference_service.predict(pil)
    except ModelNotLoadedError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        )
    except Exception as exc:
        logger.exception("Inference error on file %s", file.filename)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference failed unexpectedly: {exc}",
        )

    return {
        **result,
        "filename":         file.filename,
        "model_loaded":     model_state.is_model_loaded(),
        "threshold_loaded": model_state.is_threshold_loaded(),
        "scope_warning": (
            "This model was trained on VisA pcb1 only. "
            "Results on other products are not meaningful."
        ),
    }
