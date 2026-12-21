"""
Deterministic tests for compute_pixel_auroc in evaluate.py.

These tests call the function directly with synthetic inputs whose
expected behaviour is derived from the algorithm's design.

Important note on the threshold grid:
  compute_pixel_auroc builds 202 thresholds using percentiles of the
  ANOMALOUS pixel scores.  With too few distinct anomalous pixel values
  (e.g., a 2x2 image with only 2 anomalous pixels), the percentile grid
  degenerates and the AUROC becomes unreliable.  Tests therefore use
  images large enough to avoid this degenerate case.
"""
import numpy as np
import pytest
from app.ml.evaluate import compute_pixel_auroc


def _make_pred_gt(size: int = 20) -> tuple[np.ndarray, np.ndarray]:
    """
    Return a (size x size) pred_map where the first size//4 diagonal pixels
    have high scores and all others have low scores, with gt=1 at those
    diagonal positions.  Provides enough distinct anomalous-pixel values for
    the percentile threshold grid.
    """
    rng  = np.random.default_rng(42)
    pred = rng.uniform(0.0, 0.3, (size, size)).astype(np.float32)
    gt   = np.zeros((size, size), dtype=np.uint8)
    n    = size // 4
    for i in range(n):
        pred[i, i] = 3.0 + i * 0.4   # high score, varies enough for percentiles
        gt[i, i]   = 1
    return pred, gt


# ---------------------------------------------------------------------------

def test_uses_argument_not_global():
    """
    compute_pixel_auroc must use its own gt_masks argument.
    Passing a different gt array must produce a different AUROC.
    """
    pred, gt_good = _make_pred_gt(20)

    # Defect at a low-score position -> poor AUROC
    gt_bad = np.zeros((20, 20), dtype=np.uint8)
    gt_bad[15, 15] = 1   # position with a low background score

    r_good = compute_pixel_auroc([pred], [gt_good])
    r_bad  = compute_pixel_auroc([pred], [gt_bad])

    assert r_good["pixel_auroc"] != r_bad["pixel_auroc"], (
        "AUROC must differ when gt_masks differ — "
        "function may be reading a global instead of its argument."
    )
    assert r_good["pixel_auroc"] > 0.8, (
        f"Expected high AUROC for well-separated scores, got {r_good['pixel_auroc']}"
    )
    assert r_bad["pixel_auroc"] < 0.2, (
        f"Expected low AUROC when defect is at a low-score pixel, got {r_bad['pixel_auroc']}"
    )


def test_good_separation():
    """High scores at defect positions, low scores elsewhere -> AUROC > 0.8."""
    pred, gt = _make_pred_gt(20)
    r = compute_pixel_auroc([pred], [gt])
    assert r["pixel_auroc"] > 0.8


def test_anti_correlated():
    """High scores at NON-defect positions -> AUROC < 0.2."""
    pred, gt = _make_pred_gt(20)
    # Invert: put high scores where gt=0 and low scores where gt=1
    pred_inv = pred.copy()
    n = 20 // 4
    for i in range(n):
        pred_inv[i, i] = 0.05        # make defect pixels LOW
        pred_inv[n + i, n + i] = 4.0  # make non-defect pixels HIGH
    r = compute_pixel_auroc([pred_inv], [gt])
    assert r["pixel_auroc"] < 0.2


def test_no_anomaly_pixels_returns_nan():
    """When gt has no positive pixels, the metric is undefined -> nan."""
    pred = np.ones((20, 20), dtype=np.float32)
    gt   = np.zeros((20, 20), dtype=np.uint8)
    r    = compute_pixel_auroc([pred], [gt])
    assert np.isnan(r["pixel_auroc"])
    assert np.isnan(r["pixel_au_pr"])


def test_multiple_images_mixed():
    """Normal image (gt=0) + anomaly image with good separation -> AUROC > 0.8."""
    pred_n = np.ones((20, 20), dtype=np.float32) * 0.1
    gt_n   = np.zeros((20, 20), dtype=np.uint8)
    pred_a, gt_a = _make_pred_gt(20)

    r = compute_pixel_auroc([pred_n, pred_a], [gt_n, gt_a])
    assert r["pixel_auroc"] > 0.8


def test_output_keys():
    pred, gt = _make_pred_gt(20)
    r = compute_pixel_auroc([pred], [gt])
    assert "pixel_auroc" in r
    assert "pixel_au_pr" in r
    assert 0.0 <= r["pixel_auroc"] <= 1.0
