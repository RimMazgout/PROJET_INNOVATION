"""
Tests for the /health endpoint.

Covered cases:
  1. MODEL_WEIGHTS_PATH explicitly set to "" → model_ready must be False.
     Isolated from the real environment via monkeypatch.
  2. MODEL_WEIGHTS_PATH set to a non-existent file path → model_ready must still
     be False (a path string alone does not prove a model is loaded).
  3. model_ready becomes True only when set_model_ready(True) is called explicitly,
     simulating a successful load by the inference service. This case documents the
     contract; the real inference-service load will be tested in Phase 2.

NOTE: The case of a genuinely usable model (weights file present + loaded into memory)
will be tested in Phase 2 when inference.py is implemented.
"""
import pytest

import app.ml.model_state as model_state


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _reset_model_state():
    """Force model_state back to False between tests."""
    model_state.set_model_ready(False)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_health_returns_200(async_client):
    """Health endpoint is always reachable and returns HTTP 200."""
    _reset_model_state()
    response = await async_client.get("/health")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_health_shape(async_client):
    """Response body contains the expected keys."""
    _reset_model_state()
    data = (await async_client.get("/health")).json()
    assert "status" in data
    assert "environment" in data
    assert "model_ready" in data
    assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_model_ready_false_when_no_weights_path(async_client, monkeypatch):
    """
    Case 1 — MODEL_WEIGHTS_PATH is explicitly set to an empty string.
    Isolated from any real environment value via monkeypatch.
    model_ready must be False: no load was performed.
    """
    _reset_model_state()

    from app.config import get_settings
    settings = get_settings()
    # Explicitly patch to empty string regardless of what .env or the
    # environment may contain, so this test is not environment-dependent.
    monkeypatch.setattr(settings, "model_weights_path", "")

    data = (await async_client.get("/health")).json()
    assert data["model_ready"] is False


@pytest.mark.asyncio
async def test_model_ready_false_when_path_set_but_file_missing(
    async_client, monkeypatch, tmp_path
):
    """
    Case 2 — MODEL_WEIGHTS_PATH points to a non-existent file.
    model_ready must still be False: the path has not been loaded.
    The inference service (Phase 2) is responsible for validating the file
    and calling set_model_ready(True) only on success.
    """
    _reset_model_state()
    nonexistent = str(tmp_path / "model_that_does_not_exist.pth")

    # Patch the settings so the path appears set
    from app.config import get_settings
    settings = get_settings()
    monkeypatch.setattr(settings, "model_weights_path", nonexistent)

    # model_state was never set to True → model_ready must remain False
    data = (await async_client.get("/health")).json()
    assert data["model_ready"] is False


@pytest.mark.asyncio
async def test_model_ready_true_only_after_explicit_set(async_client):
    """
    Case 3 — Verifies the contract: model_ready becomes True if and only if
    set_model_ready(True) is called (by the inference service after a real load).
    Resets to False afterwards to avoid polluting other tests.
    """
    _reset_model_state()
    assert (await async_client.get("/health")).json()["model_ready"] is False

    model_state.set_model_ready(True)
    assert (await async_client.get("/health")).json()["model_ready"] is True

    # Always clean up
    model_state.set_model_ready(False)
    assert (await async_client.get("/health")).json()["model_ready"] is False
