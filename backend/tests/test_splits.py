"""Tests for Protocol A split generation."""
import json, pathlib, pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]  # innovation/


@pytest.fixture(scope="module")
def splits():
    from app.ml.splits import generate_split
    return generate_split()


def test_split_counts(splits):
    assert len(splits["fit"])          == 814
    assert len(splits["calib"])        == 90
    assert len(splits["test_normal"])  == 100
    assert len(splits["test_anomaly"]) == 100
    assert len(splits["test_masks"])   == 100


def test_split_no_overlap(splits):
    fit   = set(splits["fit"])
    calib = set(splits["calib"])
    test  = set(splits["test_normal"]) | set(splits["test_anomaly"])
    assert len(fit & calib) == 0,  "fit/calib overlap"
    assert len(fit & test)  == 0,  "fit/test overlap"
    assert len(calib & test) == 0, "calib/test overlap"


def test_split_reproducible():
    from app.ml.splits import generate_split
    s1 = generate_split()
    s2 = generate_split()
    assert s1["fit"]   == s2["fit"]
    assert s1["calib"] == s2["calib"]


def test_split_json_exists():
    out = ROOT / "data/processed/splits_pcb1.json"
    assert out.exists()
    with open(out) as f:
        d = json.load(f)
    assert d["protocol"] == "A"
    assert d["seed"]     == 42
