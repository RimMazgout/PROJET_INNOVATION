"""
Fit the PatchCore memory bank for VisA pcb1 (Protocol A).

Streaming reservoir sampling (Algorithm R, Vitter 1985):
  - Processes one image at a time — peak RSS ~720 MB.
  - Each patch has equal probability k/N of appearing in the final bank.
  - Seed stored in the artefact for reproducibility.

Differences from the published PatchCore reference:
  - Random coreset (reservoir) instead of greedy minimax.
    Greedy is not implemented here because its duration on this CPU has
    not been measured; a future version may add it once timed.
  - sklearn NearestNeighbors (brute-force) instead of FAISS.
  - Single category (pcb1), not the full MVTec/VisA benchmark.
  Published AUROC numbers are therefore not expected to match.

Usage:
    python -m app.ml.train
"""
from __future__ import annotations

import json
import pathlib
import sys
import time
import datetime

import numpy as np
import torch
from PIL import Image

ROOT     = pathlib.Path(__file__).resolve().parents[4] / "innovation"
VISA     = ROOT / "data/raw/VisA"
WEIGHTS_DIR = pathlib.Path(__file__).parent / "weights"

CORESET_RATIO = 0.01
SEED          = 42


def main() -> None:
    import psutil, os
    proc = psutil.Process(os.getpid())
    rss  = lambda: proc.memory_info().rss / 1024**2

    # ── lazy imports kept here to avoid import-time cost in the API ─────────
    from app.ml.model   import FeatureExtractor, DEFAULT_META, compute_artefact_hash
    from app.ml.splits  import generate_split

    splits = generate_split()

    extractor = FeatureExtractor()
    print(f"[train] Backbone loaded. RSS={rss():.0f} MB")

    fit_paths = splits["fit"]
    n_total   = len(fit_paths) * 784          # 814 * 784 = 638 416
    k         = max(1, int(n_total * CORESET_RATIO))
    rng       = np.random.default_rng(SEED)

    reservoir = np.empty((k, 1536), dtype=np.float32)
    n_seen    = 0
    rss_peak  = rss()
    t0        = time.perf_counter()

    print(f"[train] Fitting {len(fit_paths)} images, coreset k={k} "
          f"(ratio={CORESET_RATIO})")

    for i, img_rel in enumerate(fit_paths):
        img_path = VISA / img_rel
        pil = Image.open(img_path)
        patches = extractor.extract(pil)   # (784, 1536)

        # Algorithm R reservoir sampling
        for p in patches:
            n_seen += 1
            if n_seen <= k:
                reservoir[n_seen - 1] = p
            else:
                j = int(rng.integers(0, n_seen))
                if j < k:
                    reservoir[j] = p

        rss_peak = max(rss_peak, rss())
        if (i + 1) % 100 == 0 or (i + 1) == len(fit_paths):
            elapsed = time.perf_counter() - t0
            print(f"  [{i+1}/{len(fit_paths)}] {elapsed:.0f}s elapsed, "
                  f"RSS={rss():.0f} MB, peak={rss_peak:.0f} MB")

    total_time = time.perf_counter() - t0
    print(f"[train] Feature extraction done in {total_time:.1f}s")

    # ── Build artefact ────────────────────────────────────────────────────────
    meta = dict(DEFAULT_META)
    meta.update({
        "coreset_method":    "reservoir_sampling_algorithm_r",
        "coreset_ratio":     CORESET_RATIO,
        "coreset_seed":      SEED,
        "n_bank_vectors":    k,
        "fit_size":          len(fit_paths),
        "category":          "pcb1",
        "protocol":          "A",
        "creation_timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "torch_version":     torch.__version__,
    })

    artefact_hash = compute_artefact_hash(reservoir, meta)
    meta["artefact_hash"] = artefact_hash

    WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = WEIGHTS_DIR / "pcb1_memory_bank.pth"
    torch.save({
        "memory_bank": torch.from_numpy(reservoir),
        "meta":        meta,
    }, out_path)

    size_mb = out_path.stat().st_size / 1024**2
    print(f"[train] Saved memory bank -> {out_path}  ({size_mb:.1f} MB)")
    print(f"[train] Artefact hash: {artefact_hash[:16]}...")
    print(f"[train] Peak RSS: {rss_peak:.0f} MB")
    print(f"[train] Total time: {total_time:.1f}s")


if __name__ == "__main__":
    main()
