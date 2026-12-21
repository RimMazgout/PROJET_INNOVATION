"""
Date validation service for food product labels.

Handles:
  - DLC  (Date Limite de Consommation)  — "à consommer jusqu'au"
          A food past its DLC may no longer be safe regardless of appearance.
  - DDM  (Date de Durabilité Minimale)  — "à consommer de préférence avant le"
          A food past its DDM may have degraded quality but is not automatically
          unsafe.  The distinction is mandated by EU Regulation 1169/2011.
  - UNKNOWN — date type not stated or not legible; no conclusion possible.

Important limitations (embedded in every result):
  - This service compares dates only. It cannot assess storage conditions,
    packaging integrity, or any other safety factor.
  - A non-expired DLC does not confirm the product is safe to eat.
  - An expired DDM does not confirm the product is unsafe.
  - When the date type is UNKNOWN, no conclusion is emitted.

Sources:
  - EU Regulation (EC) No 1169/2011 on food information to consumers,
    Articles 24 (DLC) and 2(1)(r) (DDM).
    https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32011R1169
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional


# ---------------------------------------------------------------------------
# Date parsing
# ---------------------------------------------------------------------------

# Supported formats (day optional for DDM which often appears as MM/YYYY or MM.YYYY)
_DATE_PATTERNS: list[tuple[str, str]] = [
    (r'\b(\d{2})[./\-](\d{2})[./\-](\d{4})\b', "DD/MM/YYYY"),
    (r'\b(\d{2})[./\-](\d{2})[./\-](\d{2})\b',  "DD/MM/YY"),
    (r'\b(\d{2})[./\-](\d{4})\b',                "MM/YYYY"),
    (r'\b(\d{4})[./\-](\d{2})[./\-](\d{2})\b',  "YYYY-MM-DD"),
]


def parse_date(raw: str) -> Optional[date]:
    """
    Attempt to parse a raw date string into a date object.
    Returns None if no supported format matches or the date is invalid.
    Does not guess ambiguous formats (e.g. 01/02 is not parsed without year).
    """
    s = raw.strip()

    # DD/MM/YYYY or DD.MM.YYYY or DD-MM-YYYY
    m = re.search(r'\b(\d{1,2})[./\-](\d{1,2})[./\-](\d{4})\b', s)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            pass

    # DD/MM/YY
    m = re.search(r'\b(\d{2})[./\-](\d{2})[./\-](\d{2})\b', s)
    if m:
        try:
            year = 2000 + int(m.group(3))
            return date(year, int(m.group(2)), int(m.group(1)))
        except ValueError:
            pass

    # MM/YYYY (DDM without day — use last day of month)
    m = re.search(r'\b(\d{1,2})[./\-](\d{4})\b', s)
    if m:
        try:
            import calendar
            month, year = int(m.group(1)), int(m.group(2))
            last_day = calendar.monthrange(year, month)[1]
            return date(year, month, last_day)
        except ValueError:
            pass

    # YYYY-MM-DD (ISO)
    m = re.search(r'\b(\d{4})[./\-](\d{2})[./\-](\d{2})\b', s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass

    return None


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class DateCheckResult:
    # Input
    raw_input:   str           # the string the user provided
    date_type:   str           # "DLC", "DDM", or "UNKNOWN"
    parsed_date: Optional[date]  # None if parsing failed

    # Comparison
    today:        Optional[date]  # today's date at check time
    days_delta:   Optional[int]   # positive = future, negative = past, 0 = today
    is_expired:   Optional[bool]  # None when date_type is UNKNOWN or parse failed

    # Textual output
    status_label: str   # brief human-readable status
    explanation:  str   # longer explanation with caveats
    source_url:   str   # official regulatory source
    source_label: str


_SOURCE_URL   = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32011R1169"
_SOURCE_LABEL = "Règlement UE 1169/2011 — Articles 24 (DLC) et 2(1)(r) (DDM)"

_CAVEATS = (
    "Cette comparaison porte uniquement sur la date. "
    "Elle ne tient pas compte des conditions de conservation, "
    "de l'intégrité de l'emballage ou d'autres facteurs. "
    "La présence d'une date non dépassée ne garantit pas que le produit est consommable."
)


def check_date(raw: str, date_type: str, reference: Optional[date] = None) -> DateCheckResult:
    """
    Compare a product date to today (or a provided reference).

    Parameters
    ----------
    raw        : string as entered by the user (e.g. "31/12/2024")
    date_type  : "DLC", "DDM", or "UNKNOWN"
    reference  : override today's date (for testing)

    Returns a DateCheckResult with all fields populated.
    No conclusion is drawn when date_type is UNKNOWN or the date cannot be parsed.
    """
    today = reference or date.today()
    dt    = parse_date(raw)

    if date_type == "UNKNOWN" or not raw.strip():
        return DateCheckResult(
            raw_input   = raw,
            date_type   = date_type,
            parsed_date = dt,
            today       = today,
            days_delta  = None,
            is_expired  = None,
            status_label= "Date ou type inconnu",
            explanation = (
                "Le type de date (DLC ou DDM) ou la date elle-même n'est pas "
                "clairement identifiable. "
                "Aucune conclusion automatique n'est possible. "
                "Vérifiez l'étiquette originale du produit."
            ),
            source_url  = _SOURCE_URL,
            source_label= _SOURCE_LABEL,
        )

    if dt is None:
        return DateCheckResult(
            raw_input   = raw,
            date_type   = date_type,
            parsed_date = None,
            today       = today,
            days_delta  = None,
            is_expired  = None,
            status_label= "Date illisible ou format non reconnu",
            explanation = (
                f"Le texte « {raw} » n'a pas pu être interprété comme une date. "
                "Formats reconnus : JJ/MM/AAAA, JJ/MM/AA, MM/AAAA, AAAA-MM-JJ. "
                "Corrigez le texte et relancez l'analyse."
            ),
            source_url  = _SOURCE_URL,
            source_label= _SOURCE_LABEL,
        )

    delta      = (dt - today).days
    is_expired = delta < 0

    if date_type == "DLC":
        if delta > 0:
            status = f"DLC non dépassée ({delta} jour(s) restant(s))"
            expl   = (
                f"La date limite de consommation ({dt.strftime('%d/%m/%Y')}) "
                f"est dans {delta} jour(s). "
                "Une DLC non dépassée ne garantit pas que le produit est consommable : "
                "les conditions de conservation et l'intégrité de l'emballage "
                "doivent également être vérifiées. "
                + _CAVEATS
            )
        elif delta == 0:
            status = "DLC : aujourd'hui est le dernier jour"
            expl   = (
                f"La date limite de consommation est aujourd'hui ({dt.strftime('%d/%m/%Y')}). "
                "Selon le règlement UE 1169/2011, le produit ne doit pas être consommé "
                "après ce jour. " + _CAVEATS
            )
        else:
            status = f"DLC DÉPASSÉE ({abs(delta)} jour(s) de retard)"
            expl   = (
                f"La date limite de consommation ({dt.strftime('%d/%m/%Y')}) "
                f"est dépassée depuis {abs(delta)} jour(s). "
                "Selon le règlement UE 1169/2011 (article 24), les denrées dont "
                "la DLC est dépassée ne doivent pas être commercialisées. "
                "Cette application ne peut pas évaluer l'état réel du produit."
            )

    else:  # DDM
        if delta > 0:
            status = f"DDM non dépassée ({delta} jour(s) restant(s))"
            expl   = (
                f"La date de durabilité minimale ({dt.strftime('%d/%m/%Y')}) "
                f"est dans {delta} jour(s). "
                + _CAVEATS
            )
        elif delta == 0:
            status = "DDM : aujourd'hui est le dernier jour de durabilité minimale"
            expl   = (
                f"La DDM est aujourd'hui ({dt.strftime('%d/%m/%Y')}). "
                + _CAVEATS
            )
        else:
            status = f"DDM dépassée ({abs(delta)} jour(s))"
            expl   = (
                f"La date de durabilité minimale ({dt.strftime('%d/%m/%Y')}) "
                f"est dépassée depuis {abs(delta)} jour(s). "
                "Contrairement à la DLC, une DDM dépassée ne signifie pas "
                "automatiquement que le produit est impropre à la consommation : "
                "les caractéristiques organoleptiques peuvent avoir diminué. "
                "Évaluez l'aspect, l'odeur et l'état de l'emballage. "
                + _CAVEATS
            )

    return DateCheckResult(
        raw_input   = raw,
        date_type   = date_type,
        parsed_date = dt,
        today       = today,
        days_delta  = delta,
        is_expired  = is_expired,
        status_label= status,
        explanation = expl,
        source_url  = _SOURCE_URL,
        source_label= _SOURCE_LABEL,
    )
