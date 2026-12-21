"""
Tests for the date check service and endpoint.

Covered:
  - parse_date: valid formats, invalid inputs
  - check_date: DLC/DDM future/past/today, UNKNOWN, unreadable date
  - API endpoint: valid requests, type validation, missing date
"""
from __future__ import annotations

import pytest
from datetime import date
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.services.date_check import check_date, parse_date


# ---------------------------------------------------------------------------
# parse_date unit tests
# ---------------------------------------------------------------------------

class TestParseDate:
    def test_dd_mm_yyyy(self):
        assert parse_date("31/12/2025") == date(2025, 12, 31)

    def test_dd_mm_yy(self):
        assert parse_date("01/06/26") == date(2026, 6, 1)

    def test_mm_yyyy_uses_last_day(self):
        d = parse_date("02/2025")
        assert d == date(2025, 2, 28)

    def test_iso_format(self):
        assert parse_date("2024-11-15") == date(2024, 11, 15)

    def test_dot_separator(self):
        assert parse_date("15.03.2025") == date(2025, 3, 15)

    def test_invalid_returns_none(self):
        assert parse_date("not a date") is None
        assert parse_date("")           is None
        assert parse_date("99/99/9999") is None

    def test_ambiguous_without_year_returns_none(self):
        # "01/02" with no year is not parseable
        assert parse_date("01/02") is None


# ---------------------------------------------------------------------------
# check_date unit tests
# ---------------------------------------------------------------------------

class TestCheckDate:
    REF = date(2025, 6, 15)   # fixed reference date for determinism

    def test_dlc_future(self):
        r = check_date("20/06/2025", "DLC", self.REF)
        assert r.is_expired is False
        assert r.days_delta == 5
        assert "DLC non dépassée" in r.status_label

    def test_dlc_past(self):
        r = check_date("10/06/2025", "DLC", self.REF)
        assert r.is_expired is True
        assert r.days_delta == -5
        assert "DÉPASSÉE" in r.status_label.upper()

    def test_dlc_today(self):
        r = check_date("15/06/2025", "DLC", self.REF)
        assert r.days_delta == 0
        assert "aujourd'hui" in r.status_label.lower()

    def test_ddm_past_not_automatically_unsafe(self):
        """DDM expired: status must distinguish it from DLC expired."""
        r = check_date("01/01/2025", "DDM", self.REF)
        assert r.is_expired is True
        # Must mention DDM is different from DLC
        assert "DDM" in r.explanation
        assert "automatiquement" in r.explanation

    def test_ddm_future(self):
        r = check_date("31/12/2025", "DDM", self.REF)
        assert r.is_expired is False
        assert "DDM non dépassée" in r.status_label

    def test_unknown_type_no_conclusion(self):
        r = check_date("15/06/2025", "UNKNOWN", self.REF)
        assert r.is_expired is None
        assert r.days_delta is None
        assert "inconnu" in r.status_label.lower() or "Aucune" in r.explanation

    def test_unreadable_date_no_conclusion(self):
        r = check_date("illisible", "DLC", self.REF)
        assert r.parsed_date is None
        assert r.is_expired is None
        assert "illisible" in r.status_label.lower() or "Format" in r.status_label

    def test_empty_date_string(self):
        r = check_date("", "DLC", self.REF)
        assert r.parsed_date is None
        assert r.is_expired is None

    def test_result_has_source_url(self):
        r = check_date("20/06/2025", "DLC", self.REF)
        assert r.source_url.startswith("https://")
        assert "1169" in r.source_url

    def test_no_safe_or_dangerous_verdict(self):
        """check_date must never use 'sûr' or 'dangereux' as absolute verdicts."""
        for dt in ["DLC", "DDM", "UNKNOWN"]:
            r = check_date("01/01/2024", dt, self.REF)
            combined = (r.status_label + r.explanation).lower()
            # These phrases must NOT appear as absolute conclusions
            assert "ce produit est sûr" not in combined
            assert "ce produit est dangereux" not in combined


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
async def test_api_dlc_future(client):
    r = await client.post("/api/v1/date/check",
                          json={"raw_date": "31/12/2099", "date_type": "DLC"})
    assert r.status_code == 200
    d = r.json()
    assert d["is_expired"] is False
    assert d["parsed_date"] == "2099-12-31"


@pytest.mark.asyncio
async def test_api_dlc_past(client):
    r = await client.post("/api/v1/date/check",
                          json={"raw_date": "01/01/2020", "date_type": "DLC"})
    assert r.status_code == 200
    assert r.json()["is_expired"] is True


@pytest.mark.asyncio
async def test_api_ddm_past_distinguished(client):
    r = await client.post("/api/v1/date/check",
                          json={"raw_date": "01/01/2020", "date_type": "DDM"})
    assert r.status_code == 200
    d = r.json()
    assert d["is_expired"] is True
    assert "DDM" in d["explanation"]
    assert "automatiquement" in d["explanation"]


@pytest.mark.asyncio
async def test_api_unknown_type_no_conclusion(client):
    r = await client.post("/api/v1/date/check",
                          json={"raw_date": "15/06/2025", "date_type": "UNKNOWN"})
    assert r.status_code == 200
    d = r.json()
    assert d["is_expired"] is None
    assert d["days_delta"] is None


@pytest.mark.asyncio
async def test_api_unreadable_date(client):
    r = await client.post("/api/v1/date/check",
                          json={"raw_date": "??/??/????", "date_type": "DLC"})
    assert r.status_code == 200
    d = r.json()
    assert d["parsed_date"] is None
    assert d["is_expired"] is None


@pytest.mark.asyncio
async def test_api_invalid_date_type(client):
    r = await client.post("/api/v1/date/check",
                          json={"raw_date": "01/01/2025", "date_type": "INVALID"})
    assert r.status_code == 422   # pydantic validation error


@pytest.mark.asyncio
async def test_api_mm_yyyy_format(client):
    r = await client.post("/api/v1/date/check",
                          json={"raw_date": "12/2099", "date_type": "DDM"})
    assert r.status_code == 200
    d = r.json()
    assert d["parsed_date"] == "2099-12-31"   # last day of month
    assert d["is_expired"] is False
