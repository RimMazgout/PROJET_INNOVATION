"""
Parser for the Open Food Facts additives taxonomy (additives.txt).

Source: https://github.com/openfoodfacts/openfoodfacts-server/blob/main/taxonomies/additives.txt
License: ODbL 1.0 (Open Database License) — open use with attribution.
Attribution: Open Food Facts contributors, openfoodfacts.org

The taxonomy file uses a custom key:value format:
  - Lines starting with '<lang>: ' give names/synonyms in that language.
  - 'additives_classes:en:' gives the functional category.
  - 'efsa_evaluation_url:en:' and 'efsa_evaluation_date:en:' link to EFSA source.
  - 'e_number:en:' gives the numeric part of the E-code.

This module loads the file into a dict keyed by E-code (uppercase, e.g. 'E211').
It is imported by preservatives_db.py which builds the runtime index.
"""
from __future__ import annotations

import pathlib
import re
from dataclasses import dataclass, field
from typing import Optional


TAXONOMY_PATH = (
    pathlib.Path(__file__).resolve().parents[4]
    / "innovation"
    / "data"
    / "additives_source"
    / "additives.txt"
)

# Map ODbL class tags to human-readable French labels
_CLASS_FR = {
    "en:antioxidant":       "Antioxydant",
    "en:carrier":           "Support / solvant",
    "en:coagulant":         "Coagulant",
    "en:colour":            "Colorant",
    "en:emulsifier":        "Émulsifiant",
    "en:firming-agent":     "Affermissant",
    "en:flavour-enhancer":  "Exhausteur de goût",
    "en:flour-treatment":   "Traitement de la farine",
    "en:gelling-agent":     "Gélifiant",
    "en:glazing-agent":     "Agent d'enrobage",
    "en:humectant":         "Humectant",
    "en:preservative":      "Conservateur",
    "en:propellent-gas":    "Gaz propulseur",
    "en:raising-agent":     "Levurant",
    "en:sequestrant":       "Séquestrant",
    "en:stabiliser":        "Stabilisant",
    "en:sweetener":         "Édulcorant",
    "en:thickener":         "Épaississant",
    "en:acidity-regulator": "Correcteur d'acidité",
    "en:anti-caking-agent": "Antiagglomérant",
    "en:anti-foaming-agent":"Antimousse",
    "en:bulking-agent":     "Agent de charge",
    "en:foaming-agent":     "Agent moussant",
    "en:packaging-gas":     "Gaz d'emballage",
    "en:modified-starch":   "Amidon modifié",
}


@dataclass
class AdditiveEntry:
    code:           str              # "E211"
    names_fr:       list[str]        # French canonical name + synonyms
    names_en:       list[str]        # English names
    classes_raw:    list[str]        # e.g. ["en:preservative"]
    classes_fr:     list[str]        # e.g. ["Conservateur"]
    is_preservative: bool
    efsa_url:       Optional[str]
    efsa_date:      Optional[str]
    e_number:       Optional[str]    # numeric part, e.g. "211"
    wikidata:       Optional[str]
    # Computed at load time
    all_names_lower: list[str] = field(default_factory=list)


def _normalise(s: str) -> str:
    """Strip, decode and normalise a name string."""
    return s.strip().rstrip(",;").strip()


def load_taxonomy(path: pathlib.Path = TAXONOMY_PATH) -> dict[str, AdditiveEntry]:
    """
    Parse the Open Food Facts additives.txt taxonomy.

    Returns a dict mapping uppercase E-code (e.g. 'E211') -> AdditiveEntry.
    Entries without a detectable E-code are skipped.
    """
    if not path.exists():
        return {}

    # Read all blocks separated by blank lines
    text = path.read_text(encoding="utf-8", errors="replace")

    entries: dict[str, AdditiveEntry] = {}
    current: dict[str, list[str]] = {}

    def _flush(block: dict[str, list[str]]) -> None:
        """Extract an AdditiveEntry from a block of key:value lines."""
        en_names = [_normalise(n) for n in block.get("en", []) if n.strip()]
        fr_names = [_normalise(n) for n in block.get("fr", []) if n.strip()]

        # Determine E-code from the English names list (first token matching E\d+)
        code = None
        for n in en_names:
            m = re.match(r'^(E\d+[a-z]?(?:\([ivxIVX]+\))?)', n, re.IGNORECASE)
            if m:
                code = m.group(1).upper()
                break

        if not code:
            # Try e_number field
            enums = block.get("e_number", [])
            if enums:
                code = "E" + enums[0].strip()

        if not code:
            return

        classes_raw = [c.strip() for c in block.get("additives_classes", [])]
        classes_fr  = [_CLASS_FR.get(c, c) for c in classes_raw]
        is_pres     = any("preservative" in c for c in classes_raw)

        efsa_urls  = block.get("efsa_evaluation_url", [])
        efsa_dates = block.get("efsa_evaluation_date", [])
        wikidatas  = block.get("wikidata", [])

        entry = AdditiveEntry(
            code            = code,
            names_fr        = [n for n in fr_names if n],
            names_en        = [n for n in en_names if n],
            classes_raw     = classes_raw,
            classes_fr      = classes_fr,
            is_preservative = is_pres,
            efsa_url        = efsa_urls[0].strip()  if efsa_urls  else None,
            efsa_date       = efsa_dates[0].strip() if efsa_dates else None,
            e_number        = code[1:],
            wikidata        = wikidatas[0].strip()  if wikidatas  else None,
        )

        # Build lookup-friendly lowercased names list
        all_names = set()
        for n in (entry.names_fr + entry.names_en):
            all_names.add(n.lower())
        # Also add bare E-code variants
        all_names.add(code.lower())
        # Variants without space: "e211" and "e 211"
        entry.all_names_lower = sorted(all_names, key=len, reverse=True)

        entries[code] = entry

    # --- Parse lines ---
    _SKIP_PREFIXES = ("#", "stopwords:", "synonyms:", "<")
    # language tag line: "fr: ...", "en: ..."
    _LANG_RE = re.compile(r'^([a-z]{2,5}(?:_[a-z]{2,4})?): (.*)')
    # key:lang: line: "additives_classes:en: ...", "efsa_evaluation_url:en: ..."
    _KEY_RE  = re.compile(r'^([a-z_]+):(?:en|fr|xx): (.*)')

    for raw in text.splitlines():
        line = raw.strip()

        # Blank line = end of block
        if not line:
            if current:
                _flush(current)
                current = {}
            continue

        # Skip comments and special directives
        if any(line.startswith(p) for p in _SKIP_PREFIXES):
            continue

        # Key-language lines (additives_classes:en:, efsa_evaluation_url:en:, ...)
        m = _KEY_RE.match(line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            current.setdefault(key, []).extend(
                [v.strip() for v in val.split(",") if v.strip()]
            )
            continue

        # Language lines (en: ..., fr: ..., etc.)
        m = _LANG_RE.match(line)
        if m:
            lang, val = m.group(1), m.group(2).strip()
            # Only keep en and fr for our purposes
            if lang in ("en", "fr", "xx"):
                current.setdefault(lang, []).extend(
                    [v.strip() for v in val.split(",") if v.strip()]
                )

    # Flush last block
    if current:
        _flush(current)

    return entries


# ---------------------------------------------------------------------------
# Module-level cache — loaded once at import time
# ---------------------------------------------------------------------------
_CACHE: dict[str, AdditiveEntry] | None = None


def get_taxonomy() -> dict[str, AdditiveEntry]:
    global _CACHE
    if _CACHE is None:
        _CACHE = load_taxonomy()
    return _CACHE


def get_stats() -> dict:
    t = get_taxonomy()
    preservatives = [e for e in t.values() if e.is_preservative]
    with_efsa = [e for e in t.values() if e.efsa_url]
    with_fr   = [e for e in t.values() if e.names_fr]
    return {
        "total_entries":    len(t),
        "preservatives":    len(preservatives),
        "with_efsa_source": len(with_efsa),
        "with_french_name": len(with_fr),
    }
