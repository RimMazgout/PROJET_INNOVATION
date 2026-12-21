"""
Deterministic vector-level unit tests for scoring logic.

These tests operate on synthetic numpy vectors, NOT on images passed through
the backbone. They verify the distance computation, image-score aggregation,
and heatmap hot-region logic independently of the backbone.
"""
import numpy as np
import pytest
from sklearn.neighbors import NearestNeighbors


@pytest.fixture
def simple_bank():
    """3-vector bank in R^3."""
    bank = np.array([[1.0, 0.0, 0.0],
                     [0.0, 1.0, 0.0],
                     [0.0, 0.0, 1.0]], dtype=np.float32)
    nn = NearestNeighbors(n_neighbors=1, algorithm="brute", metric="euclidean")
    nn.fit(bank)
    return nn


def test_distance_to_identical_vector(simple_bank):
    """A vector identical to a bank entry has distance 0."""
    q = np.array([[1.0, 0.0, 0.0]], dtype=np.float32)
    dist, _ = simple_bank.kneighbors(q)
    assert dist[0, 0] < 1e-6


def test_distance_known_value(simple_bank):
    """euclidean([2,0,0], [1,0,0]) == 1.0 exactly."""
    q = np.array([[2.0, 0.0, 0.0]], dtype=np.float32)
    dist, _ = simple_bank.kneighbors(q)
    assert abs(dist[0, 0] - 1.0) < 1e-5


def test_image_score_is_max_patch_distance(simple_bank):
    """Image score = max over all patch distances."""
    patches = np.array([
        [1.0, 0.0, 0.0],   # dist 0
        [0.0, 1.0, 0.0],   # dist 0
        [0.5, 0.5, 0.0],   # dist sqrt(0.5) ≈ 0.707
        [3.0, 0.0, 0.0],   # dist 2.0  <-- max
        [0.0, 0.0, 1.0],   # dist 0
    ], dtype=np.float32)
    dists, _ = simple_bank.kneighbors(patches)
    score = float(dists.max())
    assert abs(score - 2.0) < 1e-5


def test_heatmap_hot_region():
    """Max-distance patch maps to the correct spatial position in the heatmap."""
    bank2d = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
    nn = NearestNeighbors(n_neighbors=1, algorithm="brute", metric="euclidean")
    nn.fit(bank2d)

    # 2x2 grid: position (1,1) has a far-away patch
    patches = np.array([
        [1.0, 0.0],  # (0,0): dist 0
        [0.0, 1.0],  # (0,1): dist 0
        [0.0, 1.0],  # (1,0): dist 0
        [5.0, 0.0],  # (1,1): dist 4 — HOT
    ], dtype=np.float32)
    dists, _ = nn.kneighbors(patches)
    heatmap  = dists.reshape(2, 2)
    hot_pos  = tuple(int(x) for x in np.unravel_index(heatmap.argmax(), heatmap.shape))
    assert hot_pos == (1, 1)


def test_score_nonnegative():
    """All anomaly scores are >= 0 (Euclidean distances)."""
    rng  = np.random.default_rng(0)
    bank = rng.standard_normal((50, 8)).astype(np.float32)
    nn   = NearestNeighbors(n_neighbors=1, algorithm="brute", metric="euclidean")
    nn.fit(bank)
    queries = rng.standard_normal((20, 8)).astype(np.float32)
    dists, _ = nn.kneighbors(queries)
    assert (dists >= 0).all()
