"""
Tests for the extended additives database (ODbL taxonomy) and find_in_text.

Covers:
  - Taxonomy loading statistics
  - Known codes: conservateurs, colorants, émulsifiants
  - French names with and without accents
  - Unknown codes
  - Negations and ambiguities
  - API endpoint: known, unknown, negated, ambiguous, no match
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.services.additives_loader import get_taxonomy, get_stats
from app.services.preservatives_db import (
    FamilyMatch, UnknownECode,
    find_in_text, lookup,
)


# ---------------------------------------------------------------------------
# Taxonomy loading
# ---------------------------------------------------------------------------

class TestTaxonomyLoad:
    def test_total_entries_above_700(self):
        s = get_stats()
        assert s["total_entries"] >= 700, f"Expected >=700 entries, got {s['total_entries']}"

    def test_preservatives_count(self):
        s = get_stats()
        assert s["preservatives"] >= 40, f"Expected >=40 preservatives, got {s['preservatives']}"

    def test_french_names_coverage(self):
        s = get_stats()
        assert s["with_french_name"] >= 600

    def test_efsa_links_present(self):
        s = get_stats()
        assert s["with_efsa_source"] >= 100

    def test_e211_is_preservative(self):
        t = get_taxonomy()
        e = t.get("E211")
        assert e is not None
        assert e.is_preservative

    def test_e100_is_colorant(self):
        t = get_taxonomy()
        e = t.get("E100")
        assert e is not None
        assert any("colour" in c or "Colorant" in c for c in e.classes_raw + e.classes_fr)

    def test_e471_is_emulsifier(self):
        t = get_taxonomy()
        e = t.get("E471")
        assert e is not None
        assert any("emulsifier" in c.lower() or "mulsifiant" in c for c in e.classes_raw + e.classes_fr)


# ---------------------------------------------------------------------------
# Lookup by code and name
# ---------------------------------------------------------------------------

class TestLookup:
    def test_lookup_by_uppercase_code(self):
        assert lookup("E211") is not None

    def test_lookup_by_lowercase_code(self):
        assert lookup("e211") is not None

    def test_lookup_by_french_name(self):
        e = lookup("benzoate de sodium")
        assert e is not None and e.code == "E211"

    def test_lookup_by_french_name_with_accent(self):
        # "curcumine" (FR name for E100)
        e = lookup("curcumine")
        assert e is not None and e.code == "E100"

    def test_lookup_colorant_french(self):
        # "tartrazine" is E102 in French
        e = lookup("tartrazine")
        assert e is not None and e.code == "E102"

    def test_lookup_emulsifier_french(self):
        t = get_taxonomy()
        e = t.get("E471")
        assert e is not None
        # At least one French name
        assert len(e.names_fr) > 0

    def test_lookup_missing_returns_none(self):
        # E9999 is well outside any valid E-code range
        assert lookup("E9999") is None

    def test_non_additive_term_returns_none(self):
        assert lookup("glyphosate") is None


# ---------------------------------------------------------------------------
# find_in_text — codes, names, negations, ambiguities, unknown
# ---------------------------------------------------------------------------

def _codes(matches):
    return [e.code if hasattr(e, "code") else None for _, e, _, _ in matches]

def _neg(matches):
    return {e.code if hasattr(e, "code") else "?": n for _, e, n, _ in matches}

def _amb(matches):
    return {e.code if hasattr(e, "code") else "?": a for _, e, _, a in matches}


class TestFindInText:
    # ── Basic detection ──────────────────────────────────────────────────
    def test_find_e211(self):
        assert "E211" in _codes(find_in_text("conservateur E211"))

    def test_find_e_code_with_space(self):
        assert "E220" in _codes(find_in_text("E 220"))

    def test_find_colorant_e102(self):
        assert "E102" in _codes(find_in_text("colorant E102, tartrazine"))

    def test_find_by_french_name_no_accent(self):
        # "tartrazine" (no accent needed)
        matches = find_in_text("colorant tartrazine")
        assert "E102" in _codes(matches)

    def test_find_by_french_name_with_accent(self):
        matches = find_in_text("colorant curcumine")
        assert "E100" in _codes(matches)

    def test_find_multiple_categories(self):
        # Preservative + colorant + emulsifier
        codes = _codes(find_in_text("E211, E102, E471"))
        assert "E211" in codes
        assert "E102" in codes
        assert "E471" in codes

    def test_no_duplicates(self):
        codes = _codes(find_in_text("benzoate de sodium (E211)"))
        assert codes.count("E211") == 1

    def test_empty_text(self):
        assert find_in_text("") == []

    def test_no_match(self):
        assert find_in_text("eau, farine, sucre, sel") == []

    def test_no_match_message_non_exhaustive(self):
        """Empty result does not prove absence of additives — tested via API."""
        assert find_in_text("eau, beurre, oeufs") == []

    # ── Negation ────────────────────────────────────────────────────────
    def test_sans_e211_is_negated(self):
        neg = _neg(find_in_text("sans E211"))
        assert neg.get("E211") is True

    def test_without_e250_is_negated(self):
        neg = _neg(find_in_text("without E250"))
        assert neg.get("E250") is True

    def test_present_e250_not_negated(self):
        neg = _neg(find_in_text("nitrite de sodium E250"))
        assert neg.get("E250") is False

    # ── Ambiguity ────────────────────────────────────────────────────────
    def test_contradictory_flagged(self):
        amb = _amb(find_in_text("E211, sans E211"))
        assert amb.get("E211") is True

    def test_no_ambiguity_when_only_present(self):
        amb = _amb(find_in_text("E211, E200"))
        assert amb.get("E211") is False

    # ── Unknown codes ────────────────────────────────────────────────────
    def test_unknown_e_code(self):
        matches = find_in_text("E952")  # Acesulfame… check if in taxonomy
        # E952 may or may not be in the taxonomy — just verify type
        from app.services.additives_loader import get_taxonomy
        in_tax = "E952" in get_taxonomy()
        entries = [e for _, e, _, _ in matches]
        if not in_tax:
            assert any(isinstance(e, UnknownECode) for e in entries)
        else:
            assert any(hasattr(e, "code") and e.code == "E952" for e in entries)

    def test_very_unknown_code(self):
        """E998 is not a real E-code — must be reported as unknown."""
        matches = find_in_text("E998")
        assert len(matches) == 1
        _, entry, _, _ = matches[0]
        assert isinstance(entry, UnknownECode)

    # ── Sulfites family ──────────────────────────────────────────────────
    def test_generic_sulfites_family(self):
        matches = find_in_text("contient sulfites")
        entries = [e for _, e, _, _ in matches]
        assert any(isinstance(e, FamilyMatch) for e in entries)

    def test_specific_e220_suppresses_family(self):
        matches = find_in_text("sulfites E220")
        entries = [e for _, e, _, _ in matches]
        assert any(hasattr(e, "code") and e.code == "E220" for e in entries)
        assert not any(isinstance(e, FamilyMatch) for e in entries)

    # ── OCR-style erroneous text ──────────────────────────────────────────
    def test_ocr_error_space_in_code(self):
        """'E 211' (space inserted by OCR) must still be matched."""
        assert "E211" in _codes(find_in_text("conservateur E 211"))

    def test_ocr_error_unrecognised_char(self):
        """'E21l' (OCR reads l as 1) — not a valid code, should be unknown or absent."""
        matches = find_in_text("E21l")
        # 'E21l' doesn't match the E\d{3} pattern — should return empty
        assert len(matches) == 0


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
async def test_api_e211_found(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "eau, sucre, conservateur E211"})
    assert r.status_code == 200
    d = r.json()
    codes = [p["code"] for p in d["additives"]]
    assert "E211" in codes
    e211 = next(p for p in d["additives"] if p["code"] == "E211")
    assert e211["source_url"].startswith("https://")
    assert e211["is_preservative"] is True


@pytest.mark.asyncio
async def test_api_colorant_e102_not_preservative(client):
    """E102 is a colorant — the API must report it correctly."""
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "colorant E102"})
    assert r.status_code == 200
    d = r.json()
    codes = [p["code"] for p in d["additives"]]
    assert "E102" in codes
    e102 = next(p for p in d["additives"] if p["code"] == "E102")
    assert e102["is_preservative"] is False
    assert "Colorant" in (e102.get("category") or "")


@pytest.mark.asyncio
async def test_api_french_name_with_accent(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "colorant curcumine, E200"})
    assert r.status_code == 200
    codes = [p["code"] for p in r.json()["additives"]]
    assert "E100" in codes
    assert "E200" in codes


@pytest.mark.asyncio
async def test_api_no_match_message_non_exhaustive(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "eau, farine, beurre, oeufs"})
    assert r.status_code == 200
    d = r.json()
    assert d["additives"] == []
    assert d["not_found"] is not None
    # Must clarify this doesn't PROVE absence of additives
    assert "ne prouve pas" in d["not_found"].lower() or "peut ne pas" in d["not_found"].lower()


@pytest.mark.asyncio
async def test_api_unknown_code_reported(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "E998, eau, sel"})
    assert r.status_code == 200
    unknown = [p for p in r.json()["additives"] if p.get("is_unknown")]
    assert len(unknown) >= 1
    assert unknown[0]["code"] == "E998"
    assert unknown[0].get("efsa_note") is None  # no fabricated data


@pytest.mark.asyncio
async def test_api_negated_term(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "sans E250, sans conservateurs"})
    assert r.status_code == 200
    e250 = next((p for p in r.json()["additives"] if p["code"] == "E250"), None)
    assert e250 is not None
    assert e250["is_negated"] is True


@pytest.mark.asyncio
async def test_api_ambiguous_term(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "E211, sans E211"})
    assert r.status_code == 200
    e211 = next((p for p in r.json()["additives"] if p["code"] == "E211"), None)
    assert e211 is not None
    assert e211["is_ambiguous"] is True


@pytest.mark.asyncio
async def test_api_attribution_in_response(client):
    """ODbL requires attribution — it must appear in the response."""
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "E211"})
    assert r.status_code == 200
    entries = r.json()["additives"]
    assert len(entries) >= 1
    attrib = entries[0].get("attribution", "")
    assert "Open Food Facts" in attrib or "ODbL" in attrib


@pytest.mark.asyncio
async def test_api_no_fabricated_efsa_on_unknown(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "E998"})
    unknown = [p for p in r.json()["additives"] if p.get("is_unknown")]
    assert unknown
    assert unknown[0].get("efsa_note") is None


@pytest.mark.asyncio
async def test_api_no_dangerous_safe_verdict(client):
    r = await client.post("/api/v1/ingredients/analyze",
                          data={"text": "E250, E211"})
    disc = r.json()["disclaimer"].lower()
    assert "jamais" in disc
