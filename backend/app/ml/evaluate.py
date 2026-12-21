"""
Final evaluation on the official VisA pcb1 test set (Protocol A).

Reads the test set ONCE, after the threshold is fixed and saved.
Computes real metrics — no values are invented.

Image-level metrics  : AUROC, AU-PR, TP, FP, TN, FN, Recall, Precision,
                       F2-score, FPR (all at the calibrated threshold).
Pixel-level metrics  : AUROC and AU-PR (official VisA compute_localization_metrics
                       logic, re-implemented locally to match the reference).
Sensitivity by type  : Recall per defect class from image_anno.csv.

Results saved to data/processed/evaluation_results.json.

Usage:
    python -m app.ml.evaluate
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys
import time
from typing import Any

import cv2
import numpy as np
import torch
from PIL import Image
from sklearn.metrics import auc, roc_auc_score, precision_recall_curve

ROOT        = pathlib.Path(__file__).resolve().parents[4] / "innovation"
VISA        = ROOT / "data/raw/VisA"
WEIGHTS_DIR = pathlib.Path(__file__).parent / "weights"
ANNO_CSV    = VISA / "pcb1/image_anno.csv"


# ---------------------------------------------------------------------------
# Pixel-level AUROC  — mirrors the official VisA metrics.py logic
# ---------------------------------------------------------------------------
def compute_pixel_auroc(pred_maps: list[np.ndarray],
                        gt_masks:  list[np.ndarray]) -> dict[str, float]:
    """
    pred_maps : list of (224,224) float32 heatmaps (one per test image, incl. normals)
    gt_masks  : list of (224,224) uint8 binary masks (0=normal pixel, 1=defect pixel)

    Normal images must have all-zero gt_masks.
    Follows the official VisA convention of including normal images.

    Threshold grid: 100 percentiles of anomalous-pixel scores +
                    100 uniformly spaced values + 2 extremes = 202 total,
                    sorted descending without explicit deduplication.
    """
    # Uses the function's own gt_masks argument — no global variable
    pred_all = np.concatenate([m.flatten() for m in pred_maps])
    gt_all   = np.concatenate([m.flatten() for m in gt_masks])

    pred_gt = pred_all[gt_all == 1]
    if len(pred_gt) == 0:
        return {"pixel_auroc": float("nan"), "pixel_au_pr": float("nan")}

    percents   = np.linspace(100, 0, num=100)
    th_gt_per  = np.percentile(pred_gt, percents)
    th_unif    = np.linspace(pred_gt.max(), pred_gt.min(), num=100)
    th_min     = pred_all.min() - 1e-8
    th_max     = pred_all.max() + 1e-8
    thresholds = np.flip(np.sort(np.concatenate([th_gt_per, th_unif,
                                                  [th_min, th_max]])))

    n_true  = int((gt_all == 1).sum())
    n_false = int((gt_all == 0).sum())

    fprs, tprs, precs = [], [], []
    for th in thresholds:
        p    = (pred_all > th).astype(np.uint8)
        tp   = int((p & (gt_all == 1)).sum())
        fp   = int((p & (gt_all == 0)).sum())
        tpr  = tp / n_true  if n_true  > 0 else 0.0
        fpr  = fp / n_false if n_false > 0 else 0.0
        prec = tp / (tp + fp) if (tp + fp) > 0 else 1.0
        tprs.append(tpr); fprs.append(fpr); precs.append(prec)

    pixel_auroc = auc(fprs, tprs)
    pixel_au_pr = auc(tprs, precs)
    return {"pixel_auroc": round(pixel_auroc, 4),
            "pixel_au_pr": round(pixel_au_pr, 4)}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    from app.ml.inference import inference_service
    from app.ml.splits    import generate_split
    from app.ml.model     import FeatureExtractor
    import torch.nn.functional as F
    from sklearn.neighbors import NearestNeighbors

    # ── Load model (bank + threshold) ─────────────────────────────────────────
    bank_path      = WEIGHTS_DIR / "pcb1_memory_bank.pth"
    threshold_path = WEIGHTS_DIR / "pcb1_threshold.json"
    for p in (bank_path, threshold_path):
        if not p.exists():
            sys.exit(f"[evaluate] ERROR: {p} not found. Run train.py + calibrate.py first.")

    inference_service.load(bank_path, threshold_path)

    with open(threshold_path) as f:
        tdata = json.load(f)
    threshold = float(tdata["threshold"])
    print(f"[evaluate] Threshold: {threshold:.6f}")

    # ── Load splits (test only) ───────────────────────────────────────────────
    splits = generate_split()
    test_normal  = splits["test_normal"]    # 100 paths
    test_anomaly = splits["test_anomaly"]   # 100 paths
    test_masks   = splits["test_masks"]     # 100 mask paths

    # ── Load defect-type labels from image_anno.csv ───────────────────────────
    type_labels: dict[str, str] = {}
    with open(ANNO_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["label"] != "normal":
                stem = pathlib.Path(row["image"]).stem
                type_labels[stem] = row["label"]

    # ── Build NN index ────────────────────────────────────────────────────────
    ckpt      = torch.load(bank_path, map_location="cpu", weights_only=False)
    bank      = ckpt["memory_bank"].numpy().astype(np.float32)
    meta      = ckpt["meta"]
    nn        = NearestNeighbors(n_neighbors=1, algorithm="brute",
                                 metric="euclidean")
    nn.fit(bank)
    extractor = FeatureExtractor(meta)

    # ── Score all 200 test images ─────────────────────────────────────────────
    print(f"[evaluate] Scoring {len(test_normal)+len(test_anomaly)} test images...")
    t0 = time.perf_counter()

    scores_normal:    list[float]       = []
    scores_anomaly:   list[float]       = []
    heatmaps_normal:  list[np.ndarray]  = []
    heatmaps_anomaly: list[np.ndarray]  = []

    def score_image(img_rel: str) -> tuple[float, np.ndarray]:
        pil      = Image.open(VISA / img_rel)
        patches  = extractor.extract(pil)
        dists, _ = nn.kneighbors(patches)
        dist_map = dists.reshape(28, 28).astype(np.float32)
        score    = float(dist_map.max())
        ht  = torch.from_numpy(dist_map).unsqueeze(0).unsqueeze(0)
        hu  = F.interpolate(ht, (224, 224), mode="bilinear",
                            align_corners=False).squeeze().numpy()
        return score, hu

    for img_rel in test_normal:
        s, h = score_image(img_rel)
        scores_normal.append(s); heatmaps_normal.append(h)

    for img_rel in test_anomaly:
        s, h = score_image(img_rel)
        scores_anomaly.append(s); heatmaps_anomaly.append(h)

    elapsed = time.perf_counter() - t0
    print(f"[evaluate] Scored 200 images in {elapsed:.1f}s")

    # ── Image-level metrics ───────────────────────────────────────────────────
    all_scores = np.array(scores_normal + scores_anomaly, dtype=np.float32)
    all_labels = np.array([0]*len(scores_normal) + [1]*len(scores_anomaly))

    auroc = round(float(roc_auc_score(all_labels, all_scores)), 4)
    prec_arr, rec_arr, _ = precision_recall_curve(all_labels, all_scores)
    au_pr = round(float(auc(rec_arr, prec_arr)), 4)

    preds = (all_scores > threshold).astype(int)
    tp = int(((preds == 1) & (all_labels == 1)).sum())
    fp = int(((preds == 1) & (all_labels == 0)).sum())
    tn = int(((preds == 0) & (all_labels == 0)).sum())
    fn = int(((preds == 0) & (all_labels == 1)).sum())

    recall    = round(tp / (tp + fn) if (tp + fn) > 0 else 0.0, 4)
    precision = round(tp / (tp + fp) if (tp + fp) > 0 else 0.0, 4)
    f2        = round((5 * precision * recall) / (4 * precision + recall)
                      if (4 * precision + recall) > 0 else 0.0, 4)
    fpr_val   = round(fp / (fp + tn) if (fp + tn) > 0 else 0.0, 4)

    print("\n=== Image-level metrics ===")
    print(f"  AUROC      : {auroc}")
    print(f"  AU-PR      : {au_pr}")
    print(f"  TP={tp}  FP={fp}  TN={tn}  FN={fn}")
    print(f"  Recall     : {recall}")
    print(f"  Precision  : {precision}")
    print(f"  F2-score   : {f2}")
    print(f"  FPR        : {fpr_val}")

    # ── Sensitivity by defect type ────────────────────────────────────────────
    type_results: dict[str, Any] = {}
    anomaly_stems = [pathlib.Path(p).stem for p in test_anomaly]
    for defect_type in ["bent", "melt", "scratch", "missing"]:
        idx = [i for i, stem in enumerate(anomaly_stems)
               if defect_type in type_labels.get(stem, "")]
        if not idx:
            continue
        type_scores = [scores_anomaly[i] for i in idx]
        type_tp     = sum(1 for s in type_scores if s > threshold)
        type_recall = round(type_tp / len(type_scores), 4)
        type_results[defect_type] = {
            "n": len(idx), "tp": type_tp, "recall": type_recall
        }
        print(f"  {defect_type:10s}: n={len(idx):2d}  recall={type_recall}")

    # ── Pixel-level metrics ───────────────────────────────────────────────────
    print("\n=== Pixel-level metrics ===")
    gt_maps_list:   list[np.ndarray] = []
    pred_maps_list: list[np.ndarray] = []

    for h in heatmaps_normal:
        pred_maps_list.append(h)
        gt_maps_list.append(np.zeros((224, 224), dtype=np.uint8))

    mask_errors: list[str] = []
    for img_rel, mask_rel, h in zip(test_anomaly, test_masks, heatmaps_anomaly):
        pred_maps_list.append(h)
        mask_path = VISA / mask_rel
        mask_orig = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        if mask_orig is None:
            # Fail explicitly — do not silently substitute a zero mask
            mask_errors.append(str(mask_path))
            gt_maps_list.append(np.zeros((224, 224), dtype=np.uint8))
        else:
            mask_bin = (mask_orig > 0).astype(np.uint8)
            mask_224 = cv2.resize(mask_bin, (224, 224),
                                  interpolation=cv2.INTER_NEAREST)
            gt_maps_list.append(mask_224)

    if mask_errors:
        print(f"  WARNING: {len(mask_errors)} mask(s) could not be loaded "
              f"and were replaced by zero masks. Pixel metrics are unreliable.")
        for e in mask_errors:
            print(f"    Missing: {e}")

    # Pass gt_maps_list as the argument (not a global variable)
    pix = compute_pixel_auroc(pred_maps_list, gt_maps_list)
    print(f"  Pixel AUROC : {pix['pixel_auroc']}")
    print(f"  Pixel AU-PR : {pix['pixel_au_pr']}")
    print()
    print("Note: pixel metrics are computed at 224x224.")
    print("  Images are resized from 1404x1070 to 224x224 (direct resize, no crop).")
    print("  Heatmap upsampled bilinearly; masks downsampled with INTER_NEAREST.")
    print("  INTER_NEAREST preserves class boundaries but may drop thin defect regions.")
    print("  Defect pixels near image borders ARE included (no crop-excluded zone).")
    print("  However, fine-grained pixel coverage is not guaranteed at 224x224.")

    # ── Save results ──────────────────────────────────────────────────────────
    results: dict[str, Any] = {
        "protocol":            "A",
        "category":            "pcb1",
        "threshold":           threshold,
        "n_test_normal":       len(test_normal),
        "n_test_anomaly":      len(test_anomaly),
        "mask_load_errors":    mask_errors,
        "image_level": {
            "auroc": auroc, "au_pr": au_pr,
            "tp": tp, "fp": fp, "tn": tn, "fn": fn,
            "recall": recall, "precision": precision,
            "f2_score": f2, "fpr": fpr_val,
        },
        "pixel_level":         pix,
        "sensitivity_by_type": type_results,
        "normal_scores":  [round(float(s), 6) for s in scores_normal],
        "anomaly_scores": [round(float(s), 6) for s in scores_anomaly],
    }
    out_path = ROOT / "data/processed/evaluation_results.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\n[evaluate] Results saved -> {out_path}")


if __name__ == "__main__":
    main()
