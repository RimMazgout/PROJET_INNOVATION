"""
Date check router — POST /api/v1/date/check

Accepts a date string and date type (DLC / DDM / UNKNOWN) and returns
a comparison with today's date plus contextual information.

No automatic conclusion is drawn from the date alone:
- storage conditions are unknown
- the date type must be confirmed by the user
- an ambiguous or unreadable date returns an explicit "unknown" response
"""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, field_validator

from app.services.date_check import check_date

router = APIRouter(tags=["Date"])


class DateCheckRequest(BaseModel):
    raw_date:  str
    date_type: str   # "DLC", "DDM", or "UNKNOWN"

    @field_validator("date_type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        allowed = {"DLC", "DDM", "UNKNOWN"}
        if v.upper() not in allowed:
            raise ValueError(f"date_type must be one of {allowed}")
        return v.upper()


@router.post("/date/check")
def check_product_date(req: DateCheckRequest):
    """
    Compare a food product date to today.

    date_type:
      - DLC  (Date Limite de Consommation / use-by) — safety-related
      - DDM  (Date de Durabilité Minimale / best-before) — quality-related
      - UNKNOWN — type not legible or not stated

    Returns:
      parsed_date, days_delta, is_expired, status_label, explanation,
      source reference.

    Does NOT conclude that a product is safe or unsafe.
    """
    result = check_date(req.raw_date, req.date_type)
    return {
        "raw_input":    result.raw_input,
        "date_type":    result.date_type,
        "parsed_date":  result.parsed_date.isoformat() if result.parsed_date else None,
        "today":        result.today.isoformat()       if result.today        else None,
        "days_delta":   result.days_delta,
        "is_expired":   result.is_expired,
        "status_label": result.status_label,
        "explanation":  result.explanation,
        "source_url":   result.source_url,
        "source_label": result.source_label,
    }
