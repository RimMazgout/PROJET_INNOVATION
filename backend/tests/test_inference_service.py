"""
Tests for InferenceService: load, hash mismatch, states, predict behaviour.
"""
import json
import pathlib
import tempfile

import numpy as np
import pytest
import torch
from PIL import Image

import app.ml.model_state as model_state
from app.ml.inference import (
    ArtifactMismatchError,
    InferenceService,
    ModelNotLoadedError,
)
from app.ml.model import DEFAULT_META, compute_artefact_hash

WEIGHTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "app/ml/weights"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_tiny_bank(n: int = 20, dim: int = 1536) -> np.ndarray:
    rng = np.random.default_rng(1)
    return rng.standard_normal((n, dim)).astype(np.float32)


def _write_bank(path: pathlib.Path, bank: np.ndarray,
                meta: dict | None = None) -> dict:
    m = dict(DEFAULT_META) if meta is None else dict(meta)
    m.update({
        "category": "pcb1", "protocol": "A", "fit_size": bank.shape[0],
        "coreset_ratio": 0.01, "n_bank_vectors": bank.shape[0],
        "artefact_hash": compute_artefact_hash(bank, m),
    })
    torch.save({"memory_bank": torch.from_numpy(bank), "meta": m}, path)
    return m


def _write_threshold(path: pathlib.Path, threshold: float,
                     artefact_hash: str) -> None:
    data = {
        "threshold":     threshold,
        "percentile":    95,
        "n_calib":       5,
        "calib_scores":  [threshold - 0.1] * 5,
        "artefact_hash": artefact_hash,
        "protocol":      "A",
        "timestamp":     "2024-01-01T00:00:00Z",
    }
    with open(path, "w") as f:
        json.dump(data, f)


def _reset():
    model_state.set_model_loaded(False)
    model_state.set_threshold_loaded(False)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_initial_state():
    _reset()
    assert not model_state.is_model_loaded()
    assert not model_state.is_threshold_loaded()
    assert not model_state.is_model_ready()


def test_predict_raises_when_not_loaded():
    _reset()
    svc = InferenceService()
    pil = Image.new("RGB", (224, 224))
    with pytest.raises(ModelNotLoadedError):
        svc.predict(pil)


def test_load_missing_bank_raises():
    _reset()
    svc = InferenceService()
    with pytest.raises(FileNotFoundError):
        svc.load("/nonexistent/bank.pth", "/nonexistent/threshold.json")
    assert not model_state.is_model_loaded()


def test_load_corrupt_bank_raises():
    _reset()
    svc = InferenceService()
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "bad.pth"
        p.write_bytes(b"not a pth file")
        with pytest.raises(RuntimeError):
            svc.load(p, pathlib.Path(td) / "t.json")
    assert not model_state.is_model_loaded()


def test_load_bank_missing_key_raises():
    _reset()
    svc = InferenceService()
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "nokey.pth"
        torch.save({"wrong_key": torch.zeros(5, 5)}, p)
        with pytest.raises(RuntimeError, match="missing required keys"):
            svc.load(p, pathlib.Path(td) / "t.json")
    assert not model_state.is_model_loaded()


def test_load_bank_only_model_loaded_threshold_not():
    _reset()
    svc  = InferenceService()
    bank = _make_tiny_bank()
    with tempfile.TemporaryDirectory() as td:
        bp = pathlib.Path(td) / "bank.pth"
        _write_bank(bp, bank)
        svc.load(bp, pathlib.Path(td) / "missing_threshold.json")
    assert model_state.is_model_loaded()
    assert not model_state.is_threshold_loaded()


def test_hash_mismatch_raises_and_clears_threshold():
    _reset()
    svc  = InferenceService()
    bank = _make_tiny_bank()
    with tempfile.TemporaryDirectory() as td:
        bp = pathlib.Path(td) / "bank.pth"
        tp = pathlib.Path(td) / "thresh.json"
        meta = _write_bank(bp, bank)
        # Write threshold with a WRONG hash
        _write_threshold(tp, threshold=1.5, artefact_hash="wrong_hash_value")
        with pytest.raises(ArtifactMismatchError):
            svc.load(bp, tp)
    assert model_state.is_model_loaded()       # bank loaded OK
    assert not model_state.is_threshold_loaded()  # threshold rejected


def test_load_bank_and_threshold_success():
    _reset()
    svc  = InferenceService()
    bank = _make_tiny_bank()
    with tempfile.TemporaryDirectory() as td:
        bp   = pathlib.Path(td) / "bank.pth"
        tp   = pathlib.Path(td) / "thresh.json"
        meta = _write_bank(bp, bank)
        _write_threshold(tp, threshold=1.5,
                         artefact_hash=meta["artefact_hash"])
        svc.load(bp, tp)
    assert model_state.is_model_loaded()
    assert model_state.is_threshold_loaded()
    assert model_state.is_model_ready()
    svc.unload()


def test_predict_returns_score_without_threshold():
    """Bank loaded, no threshold → score returned, decision=None."""
    _reset()
    svc  = InferenceService()
    bank = _make_tiny_bank()
    with tempfile.TemporaryDirectory() as td:
        bp = pathlib.Path(td) / "bank.pth"
        _write_bank(bp, bank)
        svc.load(bp, pathlib.Path(td) / "missing.json")

    pil    = Image.new("RGB", (224, 224))
    result = svc.predict(pil)
    assert isinstance(result["anomaly_score"], float)
    assert result["anomaly_score"] >= 0
    assert result["decision"] is None
    assert result["decision_available"] is False
    svc.unload()


def test_predict_returns_decision_with_threshold():
    """Bank + matching threshold → decision is 'normal' or 'anomaly'."""
    _reset()
    svc  = InferenceService()
    bank = _make_tiny_bank()
    with tempfile.TemporaryDirectory() as td:
        bp   = pathlib.Path(td) / "bank.pth"
        tp   = pathlib.Path(td) / "thresh.json"
        meta = _write_bank(bp, bank)
        # Set a very high threshold so a random image is 'normal'
        _write_threshold(tp, threshold=999.0,
                         artefact_hash=meta["artefact_hash"])
        svc.load(bp, tp)

    pil    = Image.new("RGB", (224, 224))
    result = svc.predict(pil)
    assert result["decision"] in ("normal", "anomaly")
    assert result["decision_available"] is True
    assert result["threshold_used"] == pytest.approx(999.0, abs=0.001)
    svc.unload()


def test_unload_resets_both_flags():
    _reset()
    svc  = InferenceService()
    bank = _make_tiny_bank()
    with tempfile.TemporaryDirectory() as td:
        bp   = pathlib.Path(td) / "bank.pth"
        tp   = pathlib.Path(td) / "thresh.json"
        meta = _write_bank(bp, bank)
        _write_threshold(tp, threshold=1.5,
                         artefact_hash=meta["artefact_hash"])
        svc.load(bp, tp)
        assert model_state.is_model_ready()
        svc.unload()

    assert not model_state.is_model_loaded()
    assert not model_state.is_threshold_loaded()


@pytest.mark.skipif(
    not (WEIGHTS_DIR / "pcb1_memory_bank.pth").exists(),
    reason="Real weights not found — skipping integration test",
)
def test_real_bank_load_and_predict():
    """Integration test with the actual trained bank and threshold."""
    _reset()
    svc = InferenceService()
    svc.load(
        WEIGHTS_DIR / "pcb1_memory_bank.pth",
        WEIGHTS_DIR / "pcb1_threshold.json",
    )
    assert model_state.is_model_loaded()
    assert model_state.is_threshold_loaded()

    pil    = Image.new("RGB", (224, 224), color=(128, 128, 128))
    result = svc.predict(pil)
    assert isinstance(result["anomaly_score"], float)
    assert result["anomaly_score"] >= 0
    assert result["decision"] in ("normal", "anomaly")
    assert result["heatmap_b64"] is not None
    svc.unload()
