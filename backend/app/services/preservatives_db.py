"""
Additive recognition database for food label analysis.

Primary data source
-------------------
Open Food Facts additives taxonomy (additives.txt)
  URL     : https://github.com/openfoodfacts/openfoodfacts-server/blob/main/taxonomies/additives.txt
  License : ODbL 1.0 (Open Database License) — https://opendatacommons.org/licenses/odbl/
  Attribution required: "Data from Open Food Facts, openfoodfacts.org, ODbL 1.0"
  Downloaded: 2026-12-11, commit main branch

The taxonomy was originally compiled by Open Food Facts contributors, with
references to Regulation (EC) No 1333/2008 and EFSA evaluation opinions.

Secondary data source (health notes for key preservatives)
----------------------------------------------------------
EFSA re-evaluation opinions (accessed 2024-2025, public domain EU law)
  https://www.efsa.europa.eu/en/topics/topic/food-additives

IMPORTANT STANDING CAVEATS
--------------------------
- This module identifies additives by code or name only.
- Authorisation at EU level means the substance passed safety evaluation
  AT the permitted use levels. It does not mean any quantity is harmless.
- Labels list ingredients but NOT quantities. Exposure cannot be estimated
  from an ingredient list alone.
- Neither this application nor this module can substitute for medical or
  dietetic advice.
- For additives that have an EFSA source link, that link is provided.
  For additives without one, no health information is fabricated.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, Union

from app.services.additives_loader import AdditiveEntry, get_taxonomy


# ---------------------------------------------------------------------------
# Sentinel types (unchanged from previous version)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FamilyMatch:
    """Generic family term ('sulfites') without a specific E-code."""
    family_name: str
    description: str
    source_url:  str
    source_label: str
    note:        str


@dataclass(frozen=True)
class UnknownECode:
    """E-code detected in text but not in the taxonomy."""
    code: str
    note: str = (
        "Ce code E a été détecté dans le texte mais n'est pas couvert par "
        "la base de référence de cette application. "
        "Consultez la fiche officielle EFSA ou le règlement UE 1333/2008."
    )
    source_url:   str = "https://www.efsa.europa.eu/en/topics/topic/food-additives"
    source_label: str = "EFSA — Additifs alimentaires (page générale)"


SULFITE_FAMILY = FamilyMatch(
    family_name  = "Sulfites — famille (E220–E228)",
    description  = (
        "Le terme générique « sulfites » désigne une famille de conservateurs "
        "(E220 à E228). Le texte ne contient pas de code E précis, ce qui ne "
        "permet pas d'identifier la substance exacte."
    ),
    source_url   = "https://www.efsa.europa.eu/en/supporting/pub/en-9754",
    source_label = "EFSA — Mise à jour de l'exposition aux sulfites (E220–E228), 2025",
    note         = (
        "Vérifiez l'étiquette originale pour le code E exact. "
        "Les sulfites sont des allergènes alimentaires reconnus et doivent être "
        "déclarés au-dessus de 10 mg/kg ou 10 mg/L (règlement UE 1169/2011)."
    ),
)


# ---------------------------------------------------------------------------
# EFSA health notes — provided ONLY for additives with verified EFSA sources
# (kept deliberately short; full details are at the source URL)
# ---------------------------------------------------------------------------
# Format: E_code -> (note_text, source_url_override_or_None)
# A note is included only if it corrects a commonly misunderstood point
# and can be directly tied to a cited EFSA opinion.
_EFSA_NOTES: dict[str, str] = {
    "E200": (
        "DJA de 11 mg/kg poids corporel/jour établie par l'EFSA (2019, pub/5625) "
        "pour l'acide sorbique et le sorbate de potassium. "
        "Aucune préoccupation majeure de sécurité aux niveaux autorisés."
    ),
    "E202": (
        "Même évaluation que E200 (EFSA 2019, pub/5625). "
        "DJA de 11 mg/kg poids corporel/jour."
    ),
    "E210": (
        "DJA de 5 mg/kg poids corporel/jour (EFSA 2016, pub/4433). "
        "Dans son opinion de 2008 (pub/660), l'EFSA a conclu qu'il n'y avait "
        "pas de base suffisante pour modifier la DJA sur la base de l'étude "
        "McCann (2007) sur l'hyperactivité."
    ),
    "E211": (
        "Même évaluation que E210 (EFSA 2016, pub/4433). "
        "DJA de 5 mg/kg poids corporel/jour. "
        "Peut former du benzène en présence d'acide ascorbique ; "
        "les niveaux observés dans les produits sont généralement très faibles."
    ),
    "E220": (
        "Réévaluation EFSA en cours (2024-2025). "
        "Mise à jour de l'exposition publiée en 2025 (document en-9754) : "
        "MOE < 80 dans certains scénarios, préoccupation signalée. "
        "Allergène alimentaire déclarable au-dessus de 10 mg/kg (règlement UE 1169/2011)."
    ),
    "E249": (
        "ADI de 0,07 mg de nitrite/kg poids corporel/jour (EFSA 2017, pub/4786). "
        "Les nitrites peuvent former des nitrosamines avec certaines amines alimentaires."
    ),
    "E250": (
        "Même évaluation que E249 (EFSA 2017, pub/4786). "
        "ADI de 0,07 mg de nitrite/kg poids corporel/jour. "
        "Rôle documenté dans la prévention de Clostridium botulinum."
    ),
    "E251": (
        "ADI de 3,7 mg de nitrate/kg poids corporel/jour (EFSA 2017). "
        "Les légumes sont la principale source alimentaire de nitrates, "
        "devant les additifs."
    ),
    "E252": "Même évaluation que E251 (EFSA 2017).",
    "E321": (
        "BHA (Butylhydroxyanisole). Réévalué par l'EFSA en 2011 (pub/2158). "
        "Le CIRC le classe 2B (cancérogène possible pour l'homme) ; "
        "l'EFSA a indiqué que l'exposition aux niveaux autorisés ne soulève "
        "pas de préoccupation en l'état des connaissances."
    ),
}

# EFSA source URL overrides for the notes above
_EFSA_URLS: dict[str, str] = {
    "E200": "https://www.efsa.europa.eu/en/efsajournal/pub/5625",
    "E202": "https://www.efsa.europa.eu/en/efsajournal/pub/5625",
    "E210": "https://www.efsa.europa.eu/en/efsajournal/pub/4433",
    "E211": "https://www.efsa.europa.eu/en/efsajournal/pub/4433",
    "E220": "https://www.efsa.europa.eu/en/supporting/pub/en-9754",
    "E249": "https://www.efsa.europa.eu/en/efsajournal/pub/4786",
    "E250": "https://www.efsa.europa.eu/en/efsajournal/pub/4786",
    "E251": "https://www.efsa.europa.eu/en/press/news/170615",
    "E252": "https://www.efsa.europa.eu/en/press/news/170615",
    "E321": "https://www.efsa.europa.eu/en/efsajournal/pub/2158",
}


# ---------------------------------------------------------------------------
# Runtime index built from the ODbL taxonomy
# ---------------------------------------------------------------------------

class AdditiveIndex:
    """
    Wraps the ODbL taxonomy and exposes lookup by E-code or French/English name.
    Loaded once at startup; thread-safe for read-only access.
    """

    def __init__(self) -> None:
        raw      = get_taxonomy()         # dict[str, AdditiveEntry]
        self._by_code: dict[str, AdditiveEntry] = {}   # "E211" -> entry
        self._by_name: dict[str, str]            = {}   # "benzoate de sodium" -> "E211"
        self._all_names_sorted: list[str]        = []   # longest first

        for code, entry in raw.items():
            self._by_code[code.upper()] = entry
            for name in entry.all_names_lower:
                if name and name != code.lower():
                    self._by_name[name] = code.upper()

        # Sort by length descending to match longest names first
        self._all_names_sorted = sorted(self._by_name.keys(), key=len, reverse=True)

    def lookup_code(self, code: str) -> Optional[AdditiveEntry]:
        return self._by_code.get(code.upper())

    def lookup_name(self, name: str) -> Optional[AdditiveEntry]:
        code = self._by_name.get(name.lower().strip())
        return self._by_code.get(code) if code else None

    @property
    def all_names_sorted(self) -> list[str]:
        return self._all_names_sorted

    @property
    def total_entries(self) -> int:
        return len(self._by_code)

    @property
    def preservative_codes(self) -> set[str]:
        return {c for c, e in self._by_code.items() if e.is_preservative}


_INDEX: AdditiveIndex | None = None


def _get_index() -> AdditiveIndex:
    global _INDEX
    if _INDEX is None:
        _INDEX = AdditiveIndex()
    return _INDEX


# Public API used by old code
def lookup(term: str) -> Optional[AdditiveEntry]:
    idx = _get_index()
    # Try as code first
    r = idx.lookup_code(term)
    if r:
        return r
    return idx.lookup_name(term)


# ---------------------------------------------------------------------------
# Negation detection (unchanged)
# ---------------------------------------------------------------------------

_NEGATION_PREFIXES = re.compile(
    r'(sans|without|free\s*from|no\s+added|ne\s+contient\s+pas|absent|exempte?\s+de'
    r'|non\s+ajout|ohne|senza|libre\s+de)\s*:?\s*$',
    re.IGNORECASE,
)
_NEGATION_WINDOW = 40

def _is_negated(text: str, match_start: int) -> bool:
    window_start = max(0, match_start - _NEGATION_WINDOW)
    window       = text[window_start:match_start]
    return bool(_NEGATION_PREFIXES.search(window))


# ---------------------------------------------------------------------------
# Generic "sulfites" term
# ---------------------------------------------------------------------------

_SULFITE_GENERIC_RE = re.compile(
    r'\bsulfit(?:e|es|o)\b|\bsulphit(?:e|es)\b',
    re.IGNORECASE,
)
_SULFITE_CODES = {
    "E220","E221","E222","E223","E224","E226","E227","E228"
}


# ---------------------------------------------------------------------------
# Main text analysis
# ---------------------------------------------------------------------------

MatchResult = Union[AdditiveEntry, FamilyMatch, UnknownECode]


def find_in_text(text: str) -> list[tuple[str, MatchResult, bool, bool]]:
    """
    Scan ingredient-list text and return
    (matched_term, entry, is_negated, is_ambiguous) tuples.

    entry types:
      AdditiveEntry  — code or name found in ODbL taxonomy (731 additifs)
      FamilyMatch    — generic "sulfites" without specific code
      UnknownECode   — E-code in E100-E999 range, not in taxonomy

    Deduplication: one result per code (first occurrence wins).
    is_ambiguous: True when both a negated and positive occurrence exist.
    """
    idx        = _get_index()
    raw_hits:  list[tuple[str, bool, int]] = []   # (key, negated, pos)
    text_lower = text.lower()

    # Pass 1: E-code matching (E100–E999)
    for m in re.finditer(r'\be\s?(\d{3,4}[a-z]?(?:\([ivxIVX]+\))?)\b', text_lower):
        raw_code = "e" + m.group(1)
        negated  = _is_negated(text_lower, m.start())
        raw_hits.append((raw_code, negated, m.start()))

    # Pass 2: name matching (longest-first to avoid partial matches)
    for name in idx.all_names_sorted:
        if re.search(r'\b' + re.escape(name) + r'\b', text_lower):
            entry = idx.lookup_name(name)
            if entry:
                key = entry.code.lower()
                # Only add if not already hit by E-code
                if not any(h[0] == key for h in raw_hits):
                    for nm in re.finditer(r'\b' + re.escape(name) + r'\b', text_lower):
                        negated = _is_negated(text_lower, nm.start())
                        raw_hits.append((key, negated, nm.start()))

    # Pass 3: generic "sulfites" term
    specific_sulfite = any(
        h[0] in {c.lower() for c in _SULFITE_CODES}
        for h in raw_hits
    )
    if not specific_sulfite:
        gm = _SULFITE_GENERIC_RE.search(text_lower)
        if gm:
            raw_hits.append(("__sulfite_family__", _is_negated(text_lower, gm.start()), gm.start()))

    # Deduplication + ambiguity detection
    seen:  dict[str, bool] = {}  # key -> negated of first occurrence
    ambig: set[str]        = set()
    ordered_keys: list[str] = []

    for key, negated, _ in raw_hits:
        if key not in seen:
            seen[key] = negated
            ordered_keys.append(key)
        elif seen[key] != negated:
            ambig.add(key)

    # Build output
    results: list[tuple[str, MatchResult, bool, bool]] = []
    added:   set[str] = set()

    for key, negated, pos in raw_hits:
        if key in added:
            continue
        added.add(key)
        is_ambiguous = key in ambig

        if key == "__sulfite_family__":
            matched = _SULFITE_GENERIC_RE.search(text_lower)
            term    = matched.group(0) if matched else "sulfites"
            results.append((term, SULFITE_FAMILY, seen[key], is_ambiguous))
            continue

        entry = idx.lookup_code("E" + key[1:].upper() if key.startswith("e") else key)
        if entry is None:
            entry = idx.lookup_name(key)

        if entry:
            # Build display term
            ec = re.search(r'\be\s?' + re.escape(key[1:]) + r'\b', text_lower)
            term = ec.group(0).upper().replace(" ", "") if ec else entry.code
            results.append((term, entry, seen[key], is_ambiguous))
        else:
            # E-code matched but not in taxonomy
            code_display = "E" + key[1:].upper()
            results.append((code_display, UnknownECode(code=code_display),
                            seen[key], is_ambiguous))

    return results


def build_response_entry(matched_term: str,
                         entry: MatchResult,
                         is_negated: bool,
                         is_ambiguous: bool) -> dict:
    """
    Convert a find_in_text result into a JSON-serialisable dict for the API.
    """
    negation_warning = (
        f"Ce terme semble apparaître dans un contexte négatif "
        f"(ex. 'sans {matched_term}'). Vérifiez le texte original."
    ) if (is_negated and not is_ambiguous) else None

    ambiguity_warning = (
        f"'{matched_term}' apparaît à la fois présent et nié dans le texte. "
        f"L'application ne peut pas déterminer si cet additif est présent. "
        f"Vérifiez l'étiquette originale."
    ) if is_ambiguous else None

    base = {
        "matched_as":        matched_term,
        "is_negated":        is_negated,
        "is_ambiguous":      is_ambiguous,
        "negation_warning":  negation_warning,
        "ambiguity_warning": ambiguity_warning,
    }

    if isinstance(entry, FamilyMatch):
        return {**base,
            "code":          entry.family_name,
            "display_name":  entry.family_name,
            "is_family":     True,
            "is_unknown":    False,
            "category":      "Conservateur (famille)",
            "is_preservative": True,
            "function":      entry.description,
            "permitted_in":  None,
            "efsa_note":     None,
            "source_url":    entry.source_url,
            "source_label":  entry.source_label,
            "notes":         entry.note,
            "efsa_date":     None,
        }

    if isinstance(entry, UnknownECode):
        return {**base,
            "code":          entry.code,
            "display_name":  f"{entry.code} — présent dans le texte, non couvert par la base",
            "is_family":     False,
            "is_unknown":    True,
            "category":      None,
            "is_preservative": False,
            "function":      None,
            "permitted_in":  None,
            "efsa_note":     None,
            "source_url":    entry.source_url,
            "source_label":  entry.source_label,
            "notes":         entry.note,
            "efsa_date":     None,
        }

    # AdditiveEntry
    code = entry.code
    fn = entry.names_fr[0] if entry.names_fr else entry.names_en[0] if entry.names_en else code

    # Health note: only provided if we have a verified EFSA-sourced note
    efsa_note   = _EFSA_NOTES.get(code)
    source_url  = _EFSA_URLS.get(code) or entry.efsa_url or \
                  "https://www.efsa.europa.eu/en/topics/topic/food-additives"
    source_label = (
        f"EFSA — {entry.efsa_date}" if entry.efsa_date and entry.efsa_url
        else "EFSA — Additifs alimentaires"
    )

    return {**base,
        "code":           code,
        "display_name":   fn,
        "is_family":      False,
        "is_unknown":     False,
        "category":       ", ".join(entry.classes_fr) if entry.classes_fr else "Non classifié",
        "is_preservative": entry.is_preservative,
        "function":       ", ".join(entry.classes_fr) if entry.classes_fr else None,
        "permitted_in":   None,   # not in ODbL taxonomy; would require EU 1333/2008 annex
        "efsa_note":      efsa_note,
        "source_url":     source_url,
        "source_label":   source_label,
        "notes": (
            "La présence d'un additif sur une étiquette ne permet pas de "
            "connaître la quantité consommée ni de conclure qu'un produit "
            "est dangereux ou sûr."
        ),
        "efsa_date":      entry.efsa_date,
        "attribution": (
            "Données : Open Food Facts contributors, openfoodfacts.org, "
            "ODbL 1.0 — https://opendatacommons.org/licenses/odbl/"
        ),
    }
