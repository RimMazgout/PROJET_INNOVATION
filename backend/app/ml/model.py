"""
Feature extraction backbone and artefact utilities for PatchCore-style
anomaly detection on VisA pcb1.

Design decisions:
- Direct resize to 224x224 (no crop) so the full image is evaluated.
  The 1404x1070 aspect ratio (1.31) becomes 1.0 — uniform distortion,
  identical at fit / calibration / inference.
- Features from layer2 (512x28x28) and layer3 (1024x14x14) of
  WideResNet-50-2 (IMAGENET1K_V1). layer3 is upsampled to 28x28,
  both are neighbourhood-aggregated (3x3 avg pool), then concatenated
  -> 1536-dim feature per spatial position, 784 positions per image.
- Artefact hash: SHA-256 over (bank_bytes || sorted-JSON meta) so any
  change to the bank tensor or key metadata is detected.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

import numpy as np
import torch
import torch.nn.functional as F
import torchvision.models as tvm
import torchvision.transforms as T
import torchvision.transforms.functional as TF

# ---------------------------------------------------------------------------
# Canonical metadata keys that influence scores.
# build_transform() and compute_artefact_hash() must both use this structure.
# ---------------------------------------------------------------------------
DEFAULT_META: dict[str, Any] = {
    "backbone":          "wide_resnet50_2",
    "backbone_weights":  "IMAGENET1K_V1",
    "layers":            ["layer2", "layer3"],
    "img_size":          224,
    "transform":         "resize_224_224",   # NO crop — full image coverage
    "norm_mean":         [0.485, 0.456, 0.406],
    "norm_std":          [0.229, 0.224, 0.225],
    "score_aggregation": "max",
    "nn_k":              1,
}


def build_transform(meta: dict | None = None) -> T.Compose:
    """
    Return the image transform used at fit, calibration and inference.

    Must be called from the same metadata dict each time to guarantee
    identical preprocessing. Never recreate from memory.
    """
    m = meta or DEFAULT_META
    assert m["transform"] == "resize_224_224", \
        f"Unknown transform spec: {m['transform']}"
    size = m["img_size"]
    return T.Compose([
        T.Resize((size, size)),          # full image, no crop
        T.ToTensor(),
        T.Normalize(m["norm_mean"], m["norm_std"]),
    ])


def compute_artefact_hash(bank: np.ndarray, meta: dict) -> str:
    """
    SHA-256 over (bank_bytes || sorted-JSON meta).

    Covers every float in the bank and all metadata that influences scores.
    A single changed float or metadata value produces a different hash.
    """
    # Ensure canonical float32 C-contiguous representation
    bank_bytes = np.ascontiguousarray(bank).astype(np.float32).tobytes()

    hash_meta  = {k: meta[k] for k in [
        "backbone", "backbone_weights", "layers",
        "img_size", "transform", "norm_mean", "norm_std",
        "score_aggregation", "nn_k",
    ]}
    # bank_shape added separately so it reflects the actual tensor
    hash_meta["bank_shape"] = list(bank.shape)
    meta_bytes = json.dumps(hash_meta, sort_keys=True).encode("utf-8")

    return hashlib.sha256(bank_bytes + meta_bytes).hexdigest()


class FeatureExtractor:
    """
    Wraps WideResNet-50-2 and extracts 784 x 1536 patch features per image.

    The model is loaded once and kept in eval mode. Weights are loaded from
    the local torchvision cache (IMAGENET1K_V1); no network access after
    the first run.
    """

    def __init__(self, meta: dict | None = None) -> None:
        self.meta      = meta or DEFAULT_META
        self.transform = build_transform(self.meta)
        self._feat: dict[str, torch.Tensor] = {}

        weights = tvm.Wide_ResNet50_2_Weights.IMAGENET1K_V1
        self._model = tvm.wide_resnet50_2(weights=weights)
        self._model.eval()

        self._model.layer2.register_forward_hook(
            lambda _m, _i, o: self._feat.update(l2=o))
        self._model.layer3.register_forward_hook(
            lambda _m, _i, o: self._feat.update(l3=o))

    # ------------------------------------------------------------------
    def extract(self, pil_image) -> np.ndarray:
        """
        Extract patch features from a PIL image.

        Returns ndarray of shape (784, 1536) = 28*28 spatial positions,
        each with a 1536-dim descriptor.

        Pipeline:
          1. Resize to 224x224, normalise (ImageNet stats)
          2. Forward pass through frozen WideResNet-50-2
          3. layer2 output: 512 x 28 x 28
             layer3 output: 1024 x 14 x 14 -> bilinear upsample -> 1024 x 28 x 28
          4. 3x3 average-pool both (neighbourhood aggregation, padding=1)
          5. Concatenate -> 1536 x 28 x 28
          6. Reshape -> 784 x 1536
        """
        x = self.transform(pil_image.convert("RGB")).unsqueeze(0)
        with torch.no_grad():
            self._model(x)

        l2 = self._feat["l2"]                               # 1x512x28x28
        l3 = F.interpolate(self._feat["l3"], size=(28, 28),
                           mode="bilinear", align_corners=False)  # 1x1024x28x28

        l2 = F.avg_pool2d(l2, kernel_size=3, stride=1, padding=1)
        l3 = F.avg_pool2d(l3, kernel_size=3, stride=1, padding=1)

        combined = torch.cat([l2, l3], dim=1)               # 1x1536x28x28
        patches  = (combined.squeeze(0)
                             .permute(1, 2, 0)
                             .reshape(-1, 1536)
                             .numpy())                       # 784x1536
        return patches
