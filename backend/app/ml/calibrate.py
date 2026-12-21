"""
Threshold calibration for VisA pcb1 (Protocol A).

Scores the 90 calibration-set normals and sets the decision threshold at
the 95th percentile. The threshold is saved BEFORE the test set is read.

The artefact hash links this threshold file to the exact memory bank that
produced it. load() in inference.py will reject a threshold whose hash
does not match the loaded bank.

Usage:
    python -m app.ml.calibrate
"""
from __future__ import annotations

import datetime
import json
import pathlib
import sys
import time

import numpy as np
import torch
from sklearn.neighbors import NearestNeighbors
from PIL import Image

WEIGHTS_DIR = pathlib.Path(__file__).parent / "weights"
ROOT        = pathlib.Path(__file__).resolve().parents[4] / "innovation"
VISA        = ROOT / "data/raw/VisA"
PERCENTILE  = 95


def main() -> None:
    from app.ml.model  import FeatureExtractor, compute_artefact_hash
    from app.ml.splits import generate_split

    # ── Load memory bank ──────────────────────────────────────────────────────
    bank_path = WEIGHTS_DIR / "pcb1_memory_bank.pth"
    if not bank_path.exists():
        sys.exit(f"[calibrate] ERROR: {bank_path} not found. Run train.py first.")

    ckpt = torch.load(bank_path, map_location="cpu", weights_only=False)
    bank = ckpt["memory_bank"].numpy().astype(np.float32)
    meta = ckpt["meta"]
    print(f"[calibrate] Bank loaded: {bank.shape}, hash prefix={meta['artefact_hash'][:16]}...")

    # ── Build NN index ────────────────────────────────────────────────────────
    nn = NearestNeighbors(n_neighbors=1, algorithm="brute", metric="euclidean")
    nn.fit(bank)
    print(f"[calibrate] NN index built over {bank.shape[0]} vectors")

    # ── Score calibration images ──────────────────────────────────────────────
    splits      = generate_split()
    calib_paths = splits["calib"]
    extractor   = FeatureExtractor(meta)

    print(f"[calibrate] Scoring {len(calib_paths)} calibration normals...")
    t0     = time.perf_counter()
    scores = []

    for img_rel in calib_paths:
        pil     = Image.open(VISA / img_rel)
        patches = extractor.extract(pil)                     # (784, 1536)
        dists, _ = nn.kneighbors(patches)                    # (784, 1)
        scores.append(float(dists.max()))

    elapsed = time.perf_counter() - t0
    scores_arr = np.array(scores, dtype=np.float32)
    threshold  = float(np.percentile(scores_arr, PERCENTILE))

    print(f"[calibrate] Done in {elapsed:.1f}s ({elapsed/len(calib_paths):.2f}s/img)")
    print(f"[calibrate] Score distribution (n={len(scores)}):")
    print(f"  min={scores_arr.min():.4f}  max={scores_arr.max():.4f}")
    print(f"  mean={scores_arr.mean():.4f}  std={scores_arr.std():.4f}")
    print(f"  p50={np.percentile(scores_arr,50):.4f}  "
          f"p95={np.percentile(scores_arr,95):.4f}  "
          f"p99={np.percentile(scores_arr,99):.4f}")
    print(f"[calibrate] Threshold (p{PERCENTILE}) = {threshold:.6f}")

    # ── Recompute artefact hash to link threshold to this exact bank ──────────
    artefact_hash = compute_artefact_hash(bank, meta)
    assert artefact_hash == meta["artefact_hash"], \
        "Hash mismatch when re-computing — bank may have been modified."

    # ── Save threshold ────────────────────────────────────────────────────────
    out = {
        "threshold":      threshold,
        "percentile":     PERCENTILE,
        "n_calib":        len(scores),
        "calib_scores":   [round(float(s), 6) for s in scores_arr],
        "artefact_hash":  artefact_hash,
        "protocol":       "A",
        "timestamp":      datetime.datetime.utcnow().isoformat() + "Z",
    }
    out_path = WEIGHTS_DIR / "pcb1_threshold.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"[calibrate] Threshold saved -> {out_path}")


if __name__ == "__main__":
    main()
