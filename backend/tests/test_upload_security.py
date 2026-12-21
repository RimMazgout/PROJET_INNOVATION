"""
Tests for upload validation in POST /api/v1/inspect.

Covers:
  - wrong MIME type -> 400
  - file exceeding size limit -> 400
  - file with correct MIME but corrupt content -> 400
  - file with correct MIME but actually a text file -> 400
  - model not loaded -> 503
  - valid image with model loaded -> 200 with expected keys
"""
from __future__ import annotations

import io
import json

import pytest
from httpx import AsyncClient, ASGITransport
from PIL import Image

from app.main import app
import app.ml.model_state as model_state


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _jpeg_bytes(w: int = 32, h: int = 32) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color=(128, 100, 80)).save(buf, format="JPEG")
    return buf.getvalue()


def _png_bytes(w: int = 32, h: int = 32) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color=(10, 20, 30)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c


# ---------------------------------------------------------------------------
# Tests that do NOT require a loaded model
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_wrong_mime_type_returns_400(client):
    r = await client.post(
        "/api/v1/inspect",
        files={"file": ("doc.pdf", b"%PDF-1.4 fake", "application/pdf")},
    )
    assert r.status_code == 400
    assert "content type" in r.json()["detail"].lower()


@pytest.mark.asyncio
async def test_oversized_file_returns_400(client, monkeypatch):
    from app.config import get_settings
    s = get_settings()
    # Temporarily lower the limit to 10 bytes
    monkeypatch.setattr(s, "max_upload_size_bytes", 10)
    big = b"\xff\xd8\xff" + b"X" * 100   # fake JPEG header + padding
    r = await client.post(
        "/api/v1/inspect",
        files={"file": ("big.jpg", big, "image/jpeg")},
    )
    assert r.status_code == 400
    assert "size limit" in r.json()["detail"].lower() or \
           "exceeds" in r.json()["detail"].lower()


@pytest.mark.asyncio
async def test_corrupt_image_returns_400(client):
    """MIME says JPEG but content is not a valid image."""
    r = await client.post(
        "/api/v1/inspect",
        files={"file": ("fake.jpg", b"this is not an image at all", "image/jpeg")},
    )
    assert r.status_code == 400
    detail = r.json()["detail"].lower()
    assert "image" in detail or "decoded" in detail or "corrupt" in detail


@pytest.mark.asyncio
async def test_text_file_disguised_as_png_returns_400(client):
    r = await client.post(
        "/api/v1/inspect",
        files={"file": ("script.png", b"#!/bin/bash\necho hello", "image/png")},
    )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_model_not_loaded_returns_503(client, monkeypatch):
    """When model is not loaded, endpoint returns 503 regardless of image."""
    monkeypatch.setattr(model_state, "_model_loaded", False)
    r = await client.post(
        "/api/v1/inspect",
        files={"file": ("ok.jpg", _jpeg_bytes(), "image/jpeg")},
    )
    assert r.status_code == 503
    assert "model" in r.json()["detail"].lower()


# ---------------------------------------------------------------------------
# Integration test: valid image with real model loaded
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_valid_jpeg_with_model_returns_score(monkeypatch):
    """
    Requires the real memory bank and threshold to be present.
    Skipped automatically if they are absent.
    """
    import pathlib
    weights = pathlib.Path(__file__).resolve().parents[1] / "app/ml/weights"
    bank_p  = weights / "pcb1_memory_bank.pth"
    thr_p   = weights / "pcb1_threshold.json"

    if not bank_p.exists() or not thr_p.exists():
        pytest.skip("Real weights not found — skipping integration test")

    from app.ml.inference import inference_service
    model_state.set_model_loaded(False)
    model_state.set_threshold_loaded(False)
    inference_service.load(bank_p, thr_p)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        r = await c.post(
            "/api/v1/inspect",
            files={"file": ("test.jpg", _jpeg_bytes(224, 224), "image/jpeg")},
        )

    assert r.status_code == 200
    data = r.json()
    assert "anomaly_score" in data
    assert isinstance(data["anomaly_score"], float)
    assert data["anomaly_score"] >= 0
    assert "decision" in data
    assert "heatmap_b64" in data
    assert data["heatmap_b64"] is not None

    inference_service.unload()
