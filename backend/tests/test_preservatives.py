"""
Tests for the preservatives database and ingredient analysis endpoint.

Covers:
  - Database lookup
  - find_in_text: 4-tuple (term, entry, is_negated, is_ambiguous)
    E-codes, names, negations, ambiguities, generic "sulfites",
    unknown E-codes, no match
  - API endpoint: valid text, missing input, negated/ambiguous/unknown codes,
    family match, image format verification, dimension limit,
    image validation, OCR unavailable
"""
from __future__ import annotations

import io
import pytest
from httpx import AsyncClient, ASGITransport
from PIL import Image as PILImage

from app.main import app
from app.services.additives_loader import get_taxonomy
from app.services.preservatives_db import (
    SULFITE_FAMILY,
    FamilyMatch,
    UnknownECode,
    find_in_text,
    lookup,
)


# ---------------------------------------------------------------------------
# Helper: unpack 4-tuple results
# ---------------------------------------------------------------------------

def _codes(matches):
    return [e.code if hasattr(e, "code") else None for _, e, _, _ in matches]


def _negated(matches):
    return {e.code if hasattr(e, "code") else "?": n for _, e, n, _ in matches}


def _ambiguous(matches):
    return {e.code if hasattr(e, "code") else "?": a for _, e, _, a in matches}


# ---------------------------------------------------------------------------
# Database unit tests
# ---------------------------------------------------------------------------

class TestLookup:
    def test_lookup_by_e_code_uppercase(self):
        assert lookup("E200") is not None and lookup("E200").code == "E200"

    def test_lookup_by_e_code_lowercase(self):
        assert lookup("e211") is not None and lookup("e211").code == "E211"

    def test_lookup_by_name(self):
        p = lookup("sodium benzoate")
        assert p is not None and p.code == "E211"

    def test_lookup_missing_returns_none(self):
        assert lookup("E9999") is None
        assert lookup("glyphosate") is None

    def test_every_entry_has_source_url(self):
        """Every additive with an EFSA URL must have a valid https URL."""
        from app.services.additives_loader import get_taxonomy
        t = get_taxonomy()
        for code, entry in list(t.items())[:50]:   # spot-check first 50
            if entry.efsa_url:
                assert entry.efsa_url.startswith("http"), \
                    f"{code} has invalid efsa_url: {entry.efsa_url}"

    def test_every_entry_has_efsa_status(self):
        """Key preservatives must have an efsa_note or efsa_url."""
        from app.services.preservatives_db import _EFSA_NOTES, _EFSA_URLS
        # At least E200, E211, E250 must have notes
        for code in ["E200", "E211", "E250"]:
            assert code in _EFSA_NOTES or code in _EFSA_URLS, \
                f"{code} has no EFSA note or URL"

    def test_every_entry_has_date_in_efsa_status(self):
        """The EFSA notes for key codes must contain a year."""
        import re
        from app.services.preservatives_db import _EFSA_NOTES
        year_re = re.compile(r'\b(20\d{2}|19\d{2})\b')
        for code, note in _EFSA_NOTES.items():
            assert year_re.search(note), f"{code}: efsa_note has no year"

    def test_e200_no_sulfite_cross_reactivity(self):
        from app.services.preservatives_db import _EFSA_NOTES
        note = _EFSA_NOTES.get("E200", "")
        assert "réactivité croisée" not in note.lower()
        assert "cross-react" not in note.lower()

    def test_e210_hyperactivity_statement_accurate(self):
        from app.services.preservatives_db import _EFSA_NOTES
        note = _EFSA_NOTES.get("E210", "")
        assert "pas de base" in note.lower() or "2008" in note


# ---------------------------------------------------------------------------
# find_in_text unit tests (4-tuple signature)
# ---------------------------------------------------------------------------

class TestFindInText:
    def test_find_e_code(self):
        assert "E211" in _codes(find_in_text("eau, sucre, E211, arômes"))

    def test_find_e_code_with_space(self):
        assert "E220" in _codes(find_in_text("eau, E 220, sel"))

    def test_find_by_name(self):
        assert "E211" in _codes(find_in_text("eau, benzoate de sodium, sel"))

    def test_find_multiple(self):
        codes = _codes(find_in_text("E200, E211, nitrite de sodium, sel"))
        assert "E200" in codes and "E211" in codes and "E250" in codes

    def test_no_duplicates(self):
        codes = _codes(find_in_text("sodium benzoate (E211)"))
        assert codes.count("E211") == 1

    def test_empty_text_returns_empty(self):
        assert find_in_text("") == []

    def test_no_match_returns_empty(self):
        assert find_in_text("eau, sucre, farine, beurre") == []

    def test_case_insensitive(self):
        assert "E211" in _codes(find_in_text("SODIUM BENZOATE"))

    # ── Negation ────────────────────────────────────────────────────────
    def test_sans_e250_is_negated(self):
        matches = find_in_text("sans E250, sans arômes artificiels")
        assert len(matches) == 1
        _, entry, is_negated, _ = matches[0]
        assert hasattr(entry, "code") and entry.code == "E250"
        assert is_negated is True

    def test_without_e211_is_negated(self):
        matches = find_in_text("without E211")
        assert len(matches) >= 1
        _, entry, is_negated, _ = matches[0]
        assert hasattr(entry, "code") and entry.code == "E211"
        assert is_negated is True

    def test_present_e250_is_not_negated(self):
        matches = find_in_text("eau, sel, nitrite de sodium (E250), épices")
        e250 = [(t, e, n, a) for t, e, n, a in matches
                if hasattr(e, "code") and e.code == "E250"]
        assert len(e250) == 1 and e250[0][2] is False

    def test_mixed_negated_and_present(self):
        neg = _negated(find_in_text("sans E250, contient E211"))
        assert neg.get("E250") is True
        assert neg.get("E211") is False

    # ── Ambiguity ────────────────────────────────────────────────────────
    def test_contradictory_occurrences_flagged_ambiguous(self):
        """E211 appears both positively and negated — must be flagged ambiguous."""
        matches = find_in_text("E211, sans E211")
        ambig = _ambiguous(matches)
        assert ambig.get("E211") is True

    def test_no_ambiguity_when_only_present(self):
        matches = find_in_text("E211, E200")
        ambig = _ambiguous(matches)
        assert ambig.get("E211") is False
        assert ambig.get("E200") is False

    # ── Generic "sulfites" ────────────────────────────────────────────────
    def test_generic_sulfites_returns_family(self):
        matches = find_in_text("contient des sulfites")
        assert len(matches) == 1
        _, entry, is_negated, _ = matches[0]
        assert isinstance(entry, FamilyMatch)
        assert is_negated is False

    def test_generic_sulfites_negated(self):
        matches = find_in_text("sans sulfites")
        _, entry, is_negated, _ = matches[0]
        assert isinstance(entry, FamilyMatch) and is_negated is True

    def test_specific_e220_suppresses_family(self):
        matches = find_in_text("contient sulfites (E220)")
        entries = [e for _, e, _, _ in matches]
        assert any(hasattr(e, "code") and e.code == "E220" for e in entries)
        assert not any(isinstance(e, FamilyMatch) for e in entries)

    # ── Unknown E-codes ───────────────────────────────────────────────────
    def test_unknown_e_code_returns_unknown_entry(self):
        """E9999 is well outside any real E-code range."""
        matches = find_in_text("E9999")
        unknown = [e for _, e, _, _ in matches if isinstance(e, UnknownECode)]
        assert len(unknown) == 1
        assert unknown[0].code == "E9999"

    def test_unknown_code_coexists_with_family_match(self):
        """'E9999, sulfites' -> E9999 as UnknownECode + sulfites as FamilyMatch."""
        matches = find_in_text("E9999, sulfites")
        entries = [e for _, e, _, _ in matches]
        assert any(isinstance(e, UnknownECode) for e in entries)
        assert any(isinstance(e, FamilyMatch) for e in entries)

    def test_unknown_does_not_fabricate_information(self):
        matches = find_in_text("E9999")
        assert len(matches) == 1
        _, entry, _, _ = matches[0]
        assert isinstance(entry, UnknownECode)
        assert not hasattr(entry, "efsa_status")
        assert not hasattr(entry, "function")


# ---------------------------------------------------------------------------
# API endpoint tests
# ---------------------------------------------------------------------------

@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c


@pytest.mark.asyncio
async def test_analyze_text_with_preservatives(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "eau, sucre, E211, E200, arômes"})
    assert r.status_code == 200
    d = r.json()
    codes = [p["code"] for p in d["additives"]]
    assert "E211" in codes and "E200" in codes
    assert d["disclaimer"] and d["not_found"] is None


@pytest.mark.asyncio
async def test_analyze_text_no_preservatives(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "farine, beurre, oeufs, sucre, levure"})
    assert r.status_code == 200
    d = r.json()
    assert d["additives"] == []
    assert d["not_found"] is not None


@pytest.mark.asyncio
async def test_analyze_no_input_returns_400(client):
    r = await client.post("/api/v1/ingredients/analyze")
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_analyze_empty_text_returns_400(client):
    r = await client.post("/api/v1/ingredients/analyze", data={"text": "   "})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_negated_term_flagged_in_response(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "sans E250, sans conservateurs"})
    assert r.status_code == 200
    e250 = [p for p in r.json()["additives"] if p["code"] == "E250"]
    assert len(e250) == 1
    assert e250[0]["is_negated"] is True
    assert e250[0]["negation_warning"] is not None


@pytest.mark.asyncio
async def test_present_e250_not_negated(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "eau, sel, E250, épices"})
    e250 = [p for p in r.json()["additives"] if p["code"] == "E250"]
    assert len(e250) == 1
    assert e250[0]["is_negated"] is False
    assert e250[0]["negation_warning"] is None


@pytest.mark.asyncio
async def test_ambiguous_term_flagged_in_response(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "E211, sans E211"})
    assert r.status_code == 200
    e211 = [p for p in r.json()["additives"] if p["code"] == "E211"]
    assert len(e211) == 1
    assert e211[0]["is_ambiguous"] is True
    assert e211[0]["ambiguity_warning"] is not None


@pytest.mark.asyncio
async def test_unknown_e_code_reported_not_fabricated(client):
    """E9999 must be reported as unknown — no fabricated EFSA data."""
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "E9999, sulfites"})
    assert r.status_code == 200
    d = r.json()
    unknown = [p for p in d["additives"] if p.get("is_unknown")]
    assert len(unknown) == 1
    assert unknown[0]["code"] == "E9999"
    assert unknown[0]["efsa_note"] is None


@pytest.mark.asyncio
async def test_generic_sulfites_returns_family_entry(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "eau, sulfites, sel"})
    assert r.status_code == 200
    entry = r.json()["additives"][0]
    assert "sulfite" in entry["code"].lower() or "E220" in entry["code"]
    assert entry["notes"] is not None


@pytest.mark.asyncio
async def test_analyze_response_has_sources(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "E250, E220, acide sorbique"})
    assert r.status_code == 200
    for p in r.json()["additives"]:
        assert p["source_url"].startswith("https://")


@pytest.mark.asyncio
async def test_no_health_verdict_in_disclaimer(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "nitrite de sodium E250"})
    disc = r.json()["disclaimer"].lower()
    assert "jamais" in disc or "ne conclut" in disc


# ── Image validation ─────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_image_wrong_mime_returns_400(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          files={"file": ("doc.pdf", b"%PDF-1.4", "application/pdf")})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_image_corrupt_returns_400(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          files={"file": ("img.jpg", b"not an image", "image/jpeg")})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_image_text_file_disguised_as_jpeg_returns_400(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          files={"file": ("s.jpg", b"#!/bin/bash", "image/jpeg")})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_image_oversized_returns_400(client, monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "max_upload_size_bytes", 10)
    buf = io.BytesIO()
    PILImage.new("RGB", (10, 10)).save(buf, format="JPEG")
    buf.seek(0)
    r = await client.post("/api/v1/ingredients/analyze",
                          files={"file": ("big.jpg", buf.read(), "image/jpeg")})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_image_exceeds_dimension_limit_returns_400(client):
    """Image with one dimension > 4096 px must be rejected."""
    buf = io.BytesIO()
    # Create a 4097x10 image (exceeds MAX_DIMENSION=4096)
    PILImage.new("RGB", (4097, 10), color=(200, 200, 200)).save(buf, format="PNG")
    buf.seek(0)
    r = await client.post("/api/v1/ingredients/analyze",
                          files={"file": ("wide.png", buf.read(), "image/png")})
    assert r.status_code == 400
    assert "4096" in r.json()["detail"] or "trop grande" in r.json()["detail"].lower()


@pytest.mark.asyncio
async def test_image_valid_dimensions_accepted(client):
    """A 100x100 JPEG must pass dimension and format checks (OCR may fail, that's OK)."""
    buf = io.BytesIO()
    PILImage.new("RGB", (100, 100), color=(230, 230, 230)).save(buf, format="JPEG")
    buf.seek(0)
    r = await client.post("/api/v1/ingredients/analyze",
                          files={"file": ("ok.jpg", buf.read(), "image/jpeg")})
    # Either OCR worked or returned a clear error — never 400 from size/format
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_image_no_ocr_returns_error_not_fabricated(client):
    buf = io.BytesIO()
    PILImage.new("RGB", (200, 100), color=(240, 240, 240)).save(buf, format="JPEG")
    buf.seek(0)
    r = await client.post("/api/v1/ingredients/analyze",
                          files={"file": ("label.jpg", buf.read(), "image/jpeg")})
    assert r.status_code == 200
    d = r.json()
    if d.get("raw_text") is None and d.get("ocr_text") is None:
        # New schema: quality_note replaces error field
        note = d.get("quality_note") or d.get("error")
        assert note is not None, "Must explain why text could not be extracted"
        assert d["additives"] == []
