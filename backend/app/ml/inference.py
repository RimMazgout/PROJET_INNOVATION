"""
Inference service for VisA pcb1 anomaly detection.

Responsibilities
----------------
- Load the memory bank (.pth) and threshold (.json).
- Verify artefact hash coherence before accepting the threshold.
- Score an uploaded image (raw score + optional binary decision).
- Produce a 224x224 heatmap aligned with the full image (direct resize,
  no crop — see model.py for the alignment rationale).

Limitations documented
----------------------
- Trained on pcb1 only; results on other categories are undefined.
- Images are resized to 224x224 with aspect-ratio distortion (1.31->1.0).
  Small defects (<5% of image area) may be lost in the resize step.
- Coreset is random (reservoir sampling), not greedy minimax. Performance
  will differ from published PatchCore numbers.
- CPU-only; inference takes ~0.5-1 s per image at k=6381.
"""
from __future__ import annotations

import base64
import io
import json
import logging
import pathlib
from typing import Any

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from sklearn.neighbors import NearestNeighbors

from app.ml import model_state
from app.ml.model import FeatureExtractor, compute_artefact_hash

logger = logging.getLogger(__name__)

WEIGHTS_DIR = pathlib.Path(__file__).parent / "weights"


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class ModelNotLoadedError(Exception):
    """Raised when predict() is called before a successful load()."""


class ArtifactMismatchError(Exception):
    """Raised when threshold.json was calibrated on a different bank."""


# ---------------------------------------------------------------------------
# Inference service (singleton instance created at module level)
# ---------------------------------------------------------------------------

class InferenceService:
    """
    Thread-safe (read-only after load) inference service.

    States
    ------
    Initial / after failed load:
        model_loaded=False, threshold_loaded=False
        predict() raises ModelNotLoadedError

    After successful bank load, missing/invalid threshold:
        model_loaded=True, threshold_loaded=False
        predict() returns score + heatmap, decision=null

    After successful bank + threshold load:
        model_loaded=True, threshold_loaded=True
        predict() returns score + heatmap + binary decision
    """

    def __init__(self) -> None:
        self._extractor:  FeatureExtractor | None = None
        self._nn:         NearestNeighbors | None = None
        self._bank_meta:  dict             | None = None
        self._threshold:  float            | None = None

    # ------------------------------------------------------------------
    def load(self, bank_path: str | pathlib.Path,
             threshold_path: str | pathlib.Path) -> None:
        """
        Load memory bank and threshold.  Resets both flags on any failure.
        """
        # Reset state
        model_state.set_model_loaded(False)
        model_state.set_threshold_loaded(False)
        self._extractor = None
        self._nn        = None
        self._threshold = None

        # ── Load bank ─────────────────────────────────────────────────────────
        bank_path = pathlib.Path(bank_path)
        if not bank_path.exists():
            raise FileNotFoundError(f"Memory bank not found: {bank_path}")

        try:
            ckpt = torch.load(bank_path, map_location="cpu", weights_only=False)
        except Exception as exc:
            raise RuntimeError(f"Failed to load memory bank: {exc}") from exc

        if "memory_bank" not in ckpt or "meta" not in ckpt:
            raise RuntimeError("Memory bank file missing required keys "
                                "('memory_bank', 'meta').")

        bank      = ckpt["memory_bank"].numpy().astype(np.float32)
        meta      = ckpt["meta"]

        # Build NN index
        nn = NearestNeighbors(n_neighbors=1, algorithm="brute",
                              metric="euclidean")
        nn.fit(bank)

        # Build feature extractor from stored metadata
        extractor = FeatureExtractor(meta)

        self._nn         = nn
        self._bank_meta  = meta
        self._extractor  = extractor
        model_state.set_model_loaded(True)
        logger.info("Memory bank loaded: %s vectors, hash=%s…",
                    bank.shape[0], meta.get("artefact_hash", "?")[:16])

        # ── Load threshold ─────────────────────────────────────────────────────
        threshold_path = pathlib.Path(threshold_path)
        if not threshold_path.exists():
            logger.warning("Threshold file not found: %s — "
                           "scores will be returned without a decision.",
                           threshold_path)
            return

        try:
            with open(threshold_path, encoding="utf-8") as f:
                tdata = json.load(f)
        except Exception as exc:
            logger.warning("Could not read threshold file: %s", exc)
            return

        # Verify hash
        stored_hash   = tdata.get("artefact_hash", "")
        computed_hash = compute_artefact_hash(bank, meta)
        if stored_hash != computed_hash:
            msg = (f"Threshold rejected: artefact hash mismatch. "
                   f"The threshold was calibrated on a different memory bank. "
                   f"Re-run calibrate.py after train.py.")
            logger.error(msg)
            raise ArtifactMismatchError(msg)

        self._threshold = float(tdata["threshold"])
        model_state.set_threshold_loaded(True)
        logger.info("Threshold loaded: %.6f (p%s, n_calib=%s)",
                    self._threshold,
                    tdata.get("percentile", "?"),
                    tdata.get("n_calib", "?"))

    # ------------------------------------------------------------------
    def predict(self, pil_image: Image.Image) -> dict[str, Any]:
        """
        Score a PIL image and return a result dict.

        Returns
        -------
        {
          "anomaly_score":      float,
          "decision":           "normal" | "anomaly" | null,
          "decision_available": bool,
          "threshold_used":     float | null,
          "heatmap_b64":        str | null   # base64 PNG, 224x224
        }

        Heatmap notes
        -------------
        - Each of the 28x28 spatial positions corresponds to a region of
          the RESIZED 224x224 image (which covers the full original image
          with uniform distortion).
        - The heatmap is upsampled bilinearly to 224x224 before encoding.
        - Hot (high-score) regions indicate patches most distant from the
          training distribution.
        """
        if not model_state.is_model_loaded():
            raise ModelNotLoadedError(
                "Memory bank not loaded. The model is not ready.")

        # ── Feature extraction ────────────────────────────────────────────────
        patches = self._extractor.extract(pil_image)         # (784, 1536)
        dists, _ = self._nn.kneighbors(patches)              # (784, 1)
        dist_map  = dists.reshape(28, 28).astype(np.float32) # (28, 28)
        score     = float(dist_map.max())

        # ── Heatmap ───────────────────────────────────────────────────────────
        heatmap_t = torch.from_numpy(dist_map).unsqueeze(0).unsqueeze(0)
        heatmap_up = F.interpolate(heatmap_t, size=(224, 224),
                                   mode="bilinear",
                                   align_corners=False).squeeze().numpy()

        # Normalise to [0, 255] for PNG encoding
        h_min, h_max = heatmap_up.min(), heatmap_up.max()
        if h_max > h_min:
            heatmap_norm = ((heatmap_up - h_min) / (h_max - h_min) * 255).astype(np.uint8)
        else:
            heatmap_norm = np.zeros_like(heatmap_up, dtype=np.uint8)

        # Apply a simple red colormap: high score -> red, low -> blue
        import cv2
        heatmap_color = cv2.applyColorMap(heatmap_norm, cv2.COLORMAP_JET)
        heatmap_rgb   = cv2.cvtColor(heatmap_color, cv2.COLOR_BGR2RGB)
        buf = io.BytesIO()
        Image.fromarray(heatmap_rgb).save(buf, format="PNG")
        heatmap_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

        # ── Decision ──────────────────────────────────────────────────────────
        decision:           str | None   = None
        decision_available: bool         = False
        threshold_used:     float | None = None

        if model_state.is_threshold_loaded() and self._threshold is not None:
            decision           = "anomaly" if score > self._threshold else "normal"
            decision_available = True
            threshold_used     = self._threshold

        return {
            "anomaly_score":      round(score, 6),
            "decision":           decision,
            "decision_available": decision_available,
            "threshold_used":     threshold_used,
            "heatmap_b64":        heatmap_b64,
        }

    # ------------------------------------------------------------------
    def unload(self) -> None:
        self._extractor = None
        self._nn        = None
        self._threshold = None
        model_state.set_model_loaded(False)
        model_state.set_threshold_loaded(False)
        logger.info("InferenceService unloaded.")


# Module-level singleton — imported by main.py and routers
inference_service = InferenceService()
