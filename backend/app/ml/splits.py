"""
Protocol A split generator for VisA pcb1.

fit   : 814 of the 904 official train normals (shuffled, seed 42)
calib :  90 remaining train normals (threshold calibration only)
test  : 100 normal + 100 anomaly from official 1cls.csv test split
        → never read until evaluate.py

All paths are relative to data/raw/VisA/ so the JSON is portable.
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
from typing import Any

ROOT       = pathlib.Path(__file__).resolve().parents[4] / "innovation"  # project root
SPLIT_CSV  = ROOT / "data/raw/VisA_download/split_csv/1cls.csv"
VISA_BASE  = ROOT / "data/raw/VisA"
OUT_JSON   = ROOT / "data/processed/splits_pcb1.json"

SEED       = 42
FIT_SIZE   = 814   # out of 904 official train normals


def _relative(path: str) -> str:
    """Return path relative to VISA_BASE (forward slashes)."""
    return pathlib.Path(path).as_posix()


def generate_split(force: bool = False) -> dict[str, Any]:
    """
    Generate and persist Protocol A split.

    If splits_pcb1.json already exists and force=False, load and return it
    without regenerating — guarantees the split never changes between runs.
    """
    if OUT_JSON.exists() and not force:
        with open(OUT_JSON, encoding="utf-8") as f:
            data = json.load(f)
        print(f"[splits] Loaded existing split from {OUT_JSON}")
        return data

    if not SPLIT_CSV.exists():
        sys.exit(f"[splits] ERROR: {SPLIT_CSV} not found.")

    # ── Read pcb1 rows from official CSV ─────────────────────────────────────
    train_normal: list[str] = []
    test_normal:  list[str] = []
    test_anomaly: list[str] = []
    test_masks:   list[str] = []

    with open(SPLIT_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["object"] != "pcb1":
                continue
            img  = _relative(row["image"])
            mask = _relative(row["mask"]) if row["mask"] else ""
            if row["split"] == "train" and row["label"] == "normal":
                train_normal.append(img)
            elif row["split"] == "test" and row["label"] == "normal":
                test_normal.append(img)
            elif row["split"] == "test" and row["label"] == "anomaly":
                test_anomaly.append(img)
                test_masks.append(mask)

    assert len(train_normal) == 904,   f"Expected 904 train normals, got {len(train_normal)}"
    assert len(test_normal)  == 100,   f"Expected 100 test normals,  got {len(test_normal)}"
    assert len(test_anomaly) == 100,   f"Expected 100 test anomalies,got {len(test_anomaly)}"

    # ── Shuffle + split train into fit / calib ────────────────────────────────
    import numpy as np
    rng = np.random.default_rng(SEED)
    idx = rng.permutation(len(train_normal)).tolist()

    fit_paths   = [train_normal[i] for i in idx[:FIT_SIZE]]
    calib_paths = [train_normal[i] for i in idx[FIT_SIZE:]]

    # ── Sanity: no overlap ────────────────────────────────────────────────────
    fit_set   = set(fit_paths)
    calib_set = set(calib_paths)
    test_set  = set(test_normal) | set(test_anomaly)
    assert len(fit_set & calib_set) == 0, "Overlap between fit and calib"
    assert len(fit_set & test_set)  == 0, "Overlap between fit and test"
    assert len(calib_set & test_set) == 0, "Overlap between calib and test"

    data: dict[str, Any] = {
        "protocol":     "A",
        "seed":         SEED,
        "fit_size":     FIT_SIZE,
        "calib_size":   len(calib_paths),
        "fit":          fit_paths,
        "calib":        calib_paths,
        "test_normal":  test_normal,
        "test_anomaly": test_anomaly,
        "test_masks":   test_masks,
        "visa_base":    VISA_BASE.as_posix(),
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    print(f"[splits] Generated split -> {OUT_JSON}")
    print(f"  fit={len(fit_paths)}  calib={len(calib_paths)}  "
          f"test_normal={len(test_normal)}  test_anomaly={len(test_anomaly)}")
    return data


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="Regenerate even if file exists")
    args = ap.parse_args()
    generate_split(force=args.force)
