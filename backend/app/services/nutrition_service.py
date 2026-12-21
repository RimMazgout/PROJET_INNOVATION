"""
Lecture des valeurs nutritionnelles visibles sur un tableau d'étiquette.

Principe : on ne renvoie QUE ce qui est lu. Une valeur absente, incohérente
ou sans unité est marquée « non disponible » ou « suspecte », jamais estimée.

Nutriments recherchés : matières grasses, sucres, protéines, sel
(+ énergie si elle est lisible).

Repères de lecture (par nutriment, jamais de score global) :
  UK Department of Health / Food Standards Agency, « Guide to creating a front
  of pack (FoP) nutrition label for pre-packed products sold through retail
  outlets », 2016 — seuils « faible / moyen / élevé » pour 100 g et 100 ml.
"""
from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Optional

import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

FSA_URL = ("https://www.gov.uk/government/publications/"
           "front-of-pack-nutrition-labelling-guidance")
FSA_LABEL = "UK Department of Health & FSA — repères d'étiquetage nutritionnel (2016)"
WHO_SALT_URL = "https://www.who.int/news-room/fact-sheets/detail/salt-reduction"
WHO_SUGAR_URL = "https://www.who.int/publications/i/item/9789241549028"

# Seuils FSA : (faible si <=, élevé si >) en g, pour 100 g / pour 100 ml.
FSA_THRESHOLDS = {
    "fat":    {"100 g": (3.0, 17.5),  "100 ml": (1.5, 8.75)},
    "sugars": {"100 g": (5.0, 22.5),  "100 ml": (2.5, 11.25)},
    "salt":   {"100 g": (0.3, 1.5),   "100 ml": (0.3, 0.75)},
}

NUTRIENTS = [
    # clé, libellé, motifs (texte sans accents, minuscules)
    ("fat",     "Matières grasses", [r"matieres?\s*grasses?", r"\blipides\b", r"\bgraisses\b", r"\bfat\b", r"\bgrasas\b", r"\bvetten\b", r"\bfett\b"]),
    ("sugars",  "Sucres",           [r"\bsucres?\b", r"\bsugars?\b", r"\bazucares\b", r"\bsuikers\b", r"\bzucker\b"]),
    ("protein", "Protéines",        [r"\bproteines?\b", r"\bproteins?\b", r"\bproteinas\b", r"\beiwitten\b", r"\beiwei(?:ss|b|s)\b"]),
    ("salt",    "Sel",              [r"\bsel\b", r"\bsalt\b", r"\bsal\b", r"\bzout\b", r"\bsalz\b"]),
]


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace("ß", "ss").replace("œ", "oe")
    # Confusions OCR fréquentes entre O et 0 au contact d'un chiffre.
    s = re.sub(r"(?<=[\d,.])o|o(?=[,.]\d)", "0", s)
    s = re.sub(r"(?<![a-z0-9])o(?=\s*m?g\b)", "0", s)
    return s


def _to_float(n: str) -> float:
    return float(n.replace(",", "."))


def _fmt(v: float) -> str:
    return (f"{v:.2f}".rstrip("0").rstrip(".")).replace(".", ",")


@dataclass
class Row:
    text: str
    conf: Optional[float] = None   # confiance moyenne EasyOCR (0–1), None pour Tesseract


@dataclass
class Reading:
    rows: list[Row] = field(default_factory=list)
    method: str = ""

    @property
    def text(self) -> str:
        return "\n".join(r.text for r in self.rows)


# ---------------------------------------------------------------------------
# OCR ligne par ligne (les tableaux ont besoin des lignes, pas des paragraphes)
# ---------------------------------------------------------------------------
def _prepare(pil: Image.Image) -> Image.Image:
    img = pil.convert("RGB")
    w, h = img.size
    if max(w, h) < 1400:                       # petits tableaux : agrandir
        f = 1400 / max(w, h)
        img = img.resize((int(w * f), int(h * f)), Image.LANCZOS)
    elif max(w, h) > 2000:                     # photos de téléphone : réduire (temps CPU)
        f = 2000 / max(w, h)
        img = img.resize((int(w * f), int(h * f)), Image.LANCZOS)
    return img


def _easyocr_rows(pil: Image.Image) -> Reading:
    from app.services.ocr_service import _get_easyocr_reader
    reader = _get_easyocr_reader()
    if reader is None:
        return Reading(method="EasyOCR indisponible")
    try:
        res = reader.readtext(np.array(pil), detail=1, paragraph=False)
    except Exception as exc:                     # pragma: no cover
        logger.warning("EasyOCR (nutrition) a échoué : %s", exc)
        return Reading(method="EasyOCR en échec")
    items = []
    for box, txt, conf in res:
        ys = [p[1] for p in box]; xs = [p[0] for p in box]
        items.append((sum(ys) / 4, min(xs), max(ys) - min(ys), str(txt), float(conf)))
    if not items:
        return Reading(method="EasyOCR (lignes)")
    tol = max(8.0, float(np.median([i[2] for i in items])) * 0.6)
    items.sort(key=lambda i: i[0])
    rows, cur = [], [items[0]]
    for it in items[1:]:
        if abs(it[0] - np.mean([c[0] for c in cur])) <= tol:
            cur.append(it)
        else:
            rows.append(cur); cur = [it]
    rows.append(cur)
    out = []
    for r in rows:
        r.sort(key=lambda i: i[1])
        out.append(Row(" ".join(i[3] for i in r), round(float(np.mean([i[4] for i in r])), 2)))
    return Reading(out, "EasyOCR (lecture par lignes)")


def _tesseract_rows(pil: Image.Image) -> Reading:
    try:
        import os
        import pytesseract
        from app.config import get_settings
        s = get_settings()
        if s.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = s.tesseract_cmd
        if s.tessdata_prefix:
            os.environ["TESSDATA_PREFIX"] = s.tessdata_prefix
        gray = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2GRAY)
        gray = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY, 31, 10)
        txt = pytesseract.image_to_string(Image.fromarray(gray),
                                          lang=s.ocr_languages or "fra+eng",
                                          config="--psm 6 --oem 3")
        return Reading([Row(l.strip()) for l in txt.splitlines() if l.strip()],
                       "Tesseract (lecture par lignes)")
    except Exception as exc:
        logger.warning("Tesseract (nutrition) a échoué : %s", exc)
        return Reading(method="Tesseract indisponible")


def _is_blurry(pil: Image.Image) -> bool:
    gray = cv2.cvtColor(np.array(pil.convert("RGB")), cv2.COLOR_RGB2GRAY)
    h, w = gray.shape
    return float(cv2.Laplacian(gray[h // 4:3 * h // 4, w // 4:3 * w // 4], cv2.CV_64F).var()) < 50


# ---------------------------------------------------------------------------
# Analyse du texte
# ---------------------------------------------------------------------------
# Règles de fiabilité (aucune valeur n'est affichée si l'une d'elles échoue) :
#   1. Contexte nutritionnel : en-tête de tableau, colonnes « pour 100 g /
#      100 ml / portion », énergie, ou au moins deux nutriments chiffrés.
#   2. Lignes de la liste d'ingrédients ignorées.
#   3. Association nom → valeur : entre les deux, seulement de la ponctuation
#      de tableau (pas de virgule ni de mot) ; une valeur suivie de « de … »
#      (« 20 g de fruits ») désigne autre chose.
#   4. Association valeur → colonne : autant de valeurs que de colonnes, ou une
#      base écrite juste après la valeur. Sinon : « valeur ou base à confirmer ».
INGREDIENT_ROW = re.compile(r"ingr\w{0,2}dients?|\bcomposition\b|\bcontient\b")
CONTEXT_RE = re.compile(r"valeurs? nutritionnelles?|nutrition|informations? nutritionnelles?|"
                        r"declaration nutritionnelle|energie|energy|\bkcal\b|\bkj\b")
BASIS_RE = re.compile(
    r"(?P<portion>(?:par|per|pour\s+une?|/)\s*(?:portion|portie|serving|part|bouteille|canette|bottle|can)\b"
    r"(?:\s*(?:de|of|=|:)?\s*\(?\s*(?P<psize>\d{1,4}(?:[.,]\d{1,2})?)\s*(?P<punit>g|ml|cl)\b\s*\)?)?)"
    r"|(?P<bottle>\b1\s*x\s*(?P<bsize>\d{1,4})\s*(?P<bunit>ml|cl|g)\b)"
    r"|(?P<b100>(?:(?:pour|per|par)\s*|/\s*)?100\s*(?P<hunit>g|m[l1]))(?![a-z0-9])"
    r"|(?P<pct>%\s*\*?\s*(?:(?:ar|ri|vnr|aj|aqr)\b|(?:par|per|pour)\s*(?:portion|portie|serving)\b)?(?:\s*\*?\s*/\s*\d{1,4}\s*(?:g|ml)?)?|\b(?:ar|ri|vnr|aj)\s*\*?\s*\(?%\)?)")
VALUE_RE = re.compile(
    r"(?P<q><|≤|>|≥|inf(?:erieur)?\.?\s*a\b|moins de|plus de)?\s*"
    r"(?P<n>\d{1,3}(?:[.,]\d{1,3})?)\s*(?P<u>mg|g)(?![a-z0-9])")
_P = r"[\s:.\-–—_|()*…{}\[\]=]"
GAP_OK = re.compile(rf"^{_P}*(?:/{_P}*[a-z]+{_P}*)*/?{_P}*(?:(?:totaux|total|totals){_P}*)?$")
OTHER_THING = re.compile(r"^\s*(?:de|d'|du|des|of)\s*[a-z]")
_STOP_BASE = (r"\bdont\b|\bof which\b|\bwaarvan\b|\bdavon\b|satur|\bglucides\b|carbohydrate|"
              r"koolhydraten|kohlenhydrate|\bfibres?\b|\benergie\b|\benergy\b")
NUTRIENT_PATTERNS = {key: ps for key, _, ps in NUTRIENTS}
CONNECTOR_RE = re.compile(r"dont|of which|waarvan|davon")
STOP_BY_KEY = {key: re.compile(_STOP_BASE + "|" + "|".join(p for k, _, ps in NUTRIENTS if k != key for p in ps))
               for key, _, _ in NUTRIENTS}
SIZE_RE = re.compile(r"(?<![\d.,])(?P<size>\d{2,4})\s*(?P<unit>ml|cl|g)(?![a-z0-9])")
BASIS_LABEL = {"100 g": "pour 100 g", "100 ml": "pour 100 ml", "portion": "par portion"}


def _basis_tokens(t: str) -> list[dict]:
    out = []
    for m in BASIS_RE.finditer(t):
        if m.group("pct"):
            kind, size = "pct", None
        elif m.group("b100"):
            kind, size = ("100 ml" if m.group("hunit").startswith("m") else "100 g"), None
        else:
            kind = "portion"
            s, u = (m.group("psize"), m.group("punit")) if m.group("portion") else (m.group("bsize"), m.group("bunit"))
            size = f"{s.replace('.', ',')} {u}" if s else None
        out.append({"kind": kind, "portion": size, "start": m.start(), "end": m.end()})
    return out


def _mask(t: str, tokens: list[dict]) -> str:
    chars = list(t)
    for tk in tokens:
        for i in range(tk["start"], tk["end"]):
            chars[i] = " "
    return "".join(chars)


def _qualifier(q: Optional[str]) -> Optional[str]:
    if not q:
        return None
    return ">" if q.strip() in (">", "≥", "plus de") else "<"


def _entry(v: re.Match, basis: Optional[str], portion: Optional[str]) -> dict:
    value, unit, q = _to_float(v.group("n")), v.group("u"), _qualifier(v.group("q"))
    return {"basis": basis, "portion": portion, "value": value, "unit": unit, "qualifier": q,
            "value_display": (f"{q} {_fmt(value)}" if q else _fmt(value))}


def _first_nutrient_pos(t: str) -> Optional[int]:
    pos = [m.start() for _, _, ps in NUTRIENTS for p in ps for m in re.finditer(p, t)]
    return min(pos) if pos else None


def _columns_by_row(rows: list[Row]) -> list[list[dict]]:
    """Colonnes en vigueur pour chaque ligne : dernières bases lues dans un
    en-tête (ligne, ou début de ligne avant le premier nutriment, qui contient
    « 100 g / 100 ml / portion » et aucune valeur de nutriment).
    Dans un en-tête, une taille isolée (« 330ml », « 15 g ») est une colonne portion."""
    current, out = [], []
    for row in rows:
        t = _norm(row.text)
        if INGREDIENT_ROW.search(t):
            out.append(current); continue
        cut = _first_nutrient_pos(t)
        head = t if cut is None else t[:cut]
        toks = _basis_tokens(head)
        if any(tk["kind"] in ("100 g", "100 ml", "portion") for tk in toks):
            rest = _mask(head, toks)
            sizes = [{"kind": "portion", "portion": f"{m.group('size')} {m.group('unit')}",
                      "start": m.start(), "end": m.end()} for m in SIZE_RE.finditer(rest)]
            rest2 = _mask(rest, sizes)
            if not VALUE_RE.search(rest2) and not re.search(r"\d", re.sub(r"%", "", rest2).replace("*", "")):
                merged = []
                for tk in sorted(toks + sizes, key=lambda x: x["start"]):
                    prev = merged[-1] if merged else None
                    # « Par portion / Per portie 15 g » : une seule colonne portion.
                    if prev and prev["kind"] == "portion" and tk["kind"] == "portion" \
                            and (prev["portion"] is None or tk["portion"] is None):
                        prev["portion"] = prev["portion"] or tk["portion"]
                        prev["end"] = tk["end"]
                        continue
                    merged.append(dict(tk))
                current = merged
        out.append(current)
    return out


UNIT_COL_RE = re.compile(r"\(\s*(?P<u>mg|g)\s*\)")
BARE_RE = re.compile(r"(?P<q><|≤|>|≥)?\s*(?<![\w,.])(?P<n>\d{1,3}(?:[.,]\d{1,3})?)(?![\w,.])")


def _parse_row(t: str, m: re.Match, columns: list[dict], key: str) -> Optional[dict]:
    """Valeurs associées au nutriment trouvé en m, ou None si aucune valeur fiable."""
    seg = t[m.end():]
    # « dont / waarvan / davon / of which » n'ouvrent un autre nutriment qu'après
    # une valeur ; juste après le nom, ce sont des traductions (« sucres/waarvan suikers »).
    stop = None
    for s in STOP_BY_KEY[key].finditer(seg):
        if CONNECTOR_RE.fullmatch(s.group(0).strip()) and not VALUE_RE.search(seg[:s.start()]):
            continue
        stop = s
        break
    if stop:
        seg = seg[:stop.start()]
    toks = _basis_tokens(seg)
    masked = _mask(seg, toks)
    unit_col = UNIT_COL_RE.search(masked)
    if unit_col and not VALUE_RE.search(masked[unit_col.end():]):
        # Tableau à colonne d'unité : « Sel (g) 0,107 0,016 0 ».
        unit = unit_col.group("u")
        gap = masked[:unit_col.start()]
        after = masked[unit_col.end():]
        values = [_Bare(v, unit, unit_col.end()) for v in BARE_RE.finditer(after)]
        masked_gap_end = unit_col.end()
        if not values:
            return None
    else:
        gap = None
        values = list(VALUE_RE.finditer(masked))
        if not values:
            return None
        masked_gap_end = values[0].start()
        gap = masked[:masked_gap_end]
    same = [{"start": x.start(), "end": x.end()} for p in NUTRIENT_PATTERNS[key] for x in re.finditer(p, gap)]
    units = [{"start": u.start(), "end": u.end()} for u in UNIT_COL_RE.finditer(gap)]
    if not GAP_OK.match(_mask(gap, same + units)):
        return None                                   # « sucre, 20 g … » ou chiffre parasite
    first_end = values[0].end()
    if OTHER_THING.match(masked[first_end:]):
        return None                                   # « 20 g de fruits »
    trailing = [tk for tk in toks if tk["kind"] != "pct" and tk["start"] >= first_end]
    cols_all = list(columns)
    cols = [c for c in cols_all if c["kind"] != "pct"]

    def mapped(pairs):
        return [_entry(v, c["kind"], c["portion"]) for v, c in pairs if c["kind"] != "pct"]

    if len(values) == 1 and trailing and not cols:
        b = trailing[0]
        return {"entries": [_entry(values[0], b["kind"], b["portion"])], "reliable": True, "explicit": True}
    if cols and len(values) == len(cols):
        return {"entries": mapped(zip(values, cols)), "reliable": True, "explicit": True}
    if cols and len(values) == len(cols_all):
        return {"entries": mapped(zip(values, cols_all)), "reliable": True, "explicit": True}
    note = ("Plusieurs valeurs sur la ligne, sans correspondance sûre avec les colonnes du tableau."
            if len(values) > 1 or cols else "La base de la valeur (100 g, 100 ml ou portion) n'a pas été lue.")
    return {"entries": [_entry(v, None, None) for v in values], "reliable": False, "explicit": False,
            "note": note}


class _Bare:
    """Nombre lu dans une colonne dont l'unité est donnée par l'en-tête de ligne « (g) »."""
    def __init__(self, m: re.Match, unit: str, offset: int):
        self._m, self._u, self._o = m, unit, offset

    def group(self, name):
        return self._u if name == "u" else self._m.group(name)

    def start(self):
        return self._o + self._m.start()

    def end(self):
        return self._o + self._m.end()


def _level(key: str, e: dict) -> Optional[str]:
    if key not in FSA_THRESHOLDS or e["basis"] not in ("100 g", "100 ml"):
        return None
    low, high = FSA_THRESHOLDS[key][e["basis"]]
    g = e["value"] / 1000 if e["unit"] == "mg" else e["value"]
    if e["qualifier"] == "<":      # valeur réelle comprise entre 0 et g
        return "faible" if g <= low else "indéterminée"
    if e["qualifier"] == ">":      # valeur réelle supérieure à g
        return "élevée" if g >= high else "indéterminée"
    return "faible" if g <= low else "élevée" if g > high else "moyenne"


def _reference(key: str, label: str, e: dict) -> Optional[dict]:
    """Repère FSA pour une valeur lue (jamais un verdict sur le produit)."""
    if key == "protein":
        return {"level": None, "text": "Les protéines ne font pas partie des repères « à limiter » "
                "de l'étiquetage nutritionnel.", "source_url": FSA_URL, "source_label": FSA_LABEL}
    if e["basis"] not in ("100 g", "100 ml"):
        return {"level": None,
                "text": "Repère non applicable : la valeur n'est pas exprimée pour 100 g ou 100 ml.",
                "source_url": FSA_URL, "source_label": FSA_LABEL}
    low, high = FSA_THRESHOLDS[key][e["basis"]]
    level = _level(key, e)
    name = label.lower()
    head = (f"Pour {e['basis']}, le repère FSA classe une teneur en {name} comme faible jusqu'à "
            f"{_fmt(low)} g et élevée au-delà de {_fmt(high)} g. ")
    if level == "indéterminée":
        body = (f"La valeur lue est une borne (« {e['value_display']} {e['unit']} ») : la teneur réelle "
                "peut se trouver dans plusieurs catégories. Catégorie indéterminée.")
    elif e["qualifier"]:
        body = (f"La valeur lue est une borne (« {e['value_display']} {e['unit']} ») qui reste entièrement "
                f"dans la catégorie « {level} ».")
    else:
        body = f"La valeur lue correspond à une teneur « {level} »."
    txt = head + body + " Ce repère porte sur ce seul nutriment : il ne juge pas le produit, ni la quantité consommée."
    extra = None
    if key == "salt":
        extra = {"text": "L'OMS recommande moins de 5 g de sel par jour pour un adulte.",
                 "url": WHO_SALT_URL, "label": "OMS — Réduction de la consommation de sel"}
    elif key == "sugars":
        extra = {"text": "L'OMS recommande de limiter les sucres libres à moins de 10 % de l'apport "
                         "énergétique. Le tableau indique les sucres totaux, qui incluent aussi "
                         "les sucres naturellement présents (fruits, lait).",
                 "url": WHO_SUGAR_URL, "label": "OMS — Lignes directrices sur les sucres (2015)"}
    return {"level": level, "text": txt, "source_url": FSA_URL, "source_label": FSA_LABEL, "extra": extra}


def parse_nutrition(reading: Reading) -> dict:
    rows = reading.rows
    columns = _columns_by_row(rows)
    norm_rows = [_norm(r.text) for r in rows]
    nutrients, any_explicit, valued = [], False, 0

    for key, label, pats in NUTRIENTS:
        found, name_row = None, None
        for row, t, cols in zip(rows, norm_rows, columns):
            if INGREDIENT_ROW.search(t):
                continue
            for p in pats:
                for m in re.finditer(p, t):
                    parsed = _parse_row(t, m, cols, key)
                    if parsed:
                        found = (row, parsed); break
                    name_row = name_row or row
                if found: break
            if found: break
        item = {"key": key, "label": label, "status": "non_disponible", "entries": [],
                "value": None, "value_display": None, "unit": None, "qualifier": None, "basis": None,
                "portion": None, "source_line": None, "ocr_confidence": None, "note": None,
                "reference": None}
        if found:
            row, parsed = found
            valued += 1
            any_explicit = any_explicit or parsed["explicit"]
            entries = parsed["entries"]
            primary = next((e for e in entries if e["basis"] in ("100 g", "100 ml")), entries[0])
            item.update(entries=entries, source_line=row.text, ocr_confidence=row.conf,
                        **{k: primary[k] for k in ("value", "value_display", "unit", "qualifier", "basis", "portion")})
            grams = primary["value"] / 1000 if primary["unit"] == "mg" else primary["value"]
            if not parsed["reliable"]:
                item.update(status="a_confirmer", note="Valeur ou base à confirmer. " + parsed["note"])
            elif primary["basis"] in ("100 g", "100 ml") and grams > 100:
                item.update(status="suspect",
                            note=f"Valeur lue incohérente ({_fmt(primary['value'])} {primary['unit']} pour {primary['basis']}).")
            elif row.conf is not None and row.conf < 0.35:
                item.update(status="suspect", note="Lecture OCR peu sûre sur cette ligne.")
            else:
                item["status"] = "lu"
                item["reference"] = _reference(key, label, primary)
        elif name_row:
            item["note"] = "Le nom du nutriment a été lu, mais pas de valeur associée de façon fiable."
        nutrients.append(item)

    energy = _energy(rows, norm_rows, columns)
    context = (any(CONTEXT_RE.search(t) for t in norm_rows if not INGREDIENT_ROW.search(t))
               or any(columns) or any_explicit or energy is not None or valued >= 2)
    if not context:
        for n in nutrients:
            if n["status"] != "non_disponible":
                n.update(status="non_disponible", entries=[], value=None, value_display=None, unit=None,
                         qualifier=None, basis=None, portion=None, reference=None,
                         note="Aucun contexte de tableau nutritionnel reconnu : la valeur n'est pas affichée.")

    col_kinds = []
    for cols in columns:
        for c in cols:
            if c["kind"] == "pct":
                continue
            label = BASIS_LABEL[c["kind"]] + (f" ({c['portion']})" if c["kind"] == "portion" and c["portion"] else "")
            if label not in col_kinds:
                col_kinds.append(label)
    return {"columns": col_kinds, "context": bool(context), "nutrients": nutrients,
            "energy": energy if context else None, "chart": _chart(nutrients)}


def _energy(rows, norm_rows, columns) -> Optional[dict]:
    for row, t, cols in zip(rows, norm_rows, columns):
        if INGREDIENT_ROW.search(t) or not re.search(r"energie|energy|kcal|\bkj\b", t):
            continue
        kj = re.search(r"(\d{1,4}(?:[.,]\d)?)\s*kj\b", t)
        kc = re.search(r"(\d{1,4}(?:[.,]\d)?)\s*kcal\b", t)
        if not (kj or kc):
            continue
        cols = [c for c in cols if c["kind"] != "pct"]
        basis = cols[0]["kind"] if len(cols) == 1 else None
        if basis is None and cols:
            # Plusieurs colonnes : on associe les valeurs kJ dans l'ordre des colonnes.
            kjs = re.findall(r"(\d{1,4}(?:[.,]\d)?)\s*kj\b", t)
            if len(kjs) == len(cols) and cols[0]["kind"] in ("100 g", "100 ml"):
                basis = cols[0]["kind"]
        if basis is None:
            trailing = [tk for tk in _basis_tokens(t) if tk["kind"] != "pct"]
            basis = trailing[0]["kind"] if len(trailing) == 1 else None
        return {"kj": _fmt(_to_float(kj.group(1))) if kj else None,
                "kcal": _fmt(_to_float(kc.group(1))) if kc else None,
                "basis": basis, "basis_confirmed": basis is not None and len(cols) <= 1,
                "source_line": row.text}
    return None


def _chart(nutrients: list[dict]) -> Optional[dict]:
    """Un seul graphique, construit sur une valeur lue de façon fiable.
    - pour 100 g : anneau (part en masse : x g sur 100 g) ;
    - pour 100 ml : barre en g pour 100 ml (jamais une part du volume)."""
    by = {n["key"]: n for n in nutrients}

    def usable(n, basis):
        e = next((e for e in n["entries"] if e["basis"] == basis), None)
        return e if (n["status"] == "lu" and e and e["qualifier"] is None) else None

    for key in ("sugars", "fat", "protein", "salt"):
        e = usable(by[key], "100 g")
        if e:
            g = e["value"] / 1000 if e["unit"] == "mg" else e["value"]
            return {"type": "ring", "key": key, "label": by[key]["label"], "grams": round(g, 3),
                    "basis": "100 g", "fraction": round(g / 100, 4),
                    "caption": f"{_fmt(g)} g de {by[key]['label'].lower()} pour 100 g de produit."}
    for key in ("sugars", "fat", "salt"):
        e = usable(by[key], "100 ml")
        if e:
            g = e["value"] / 1000 if e["unit"] == "mg" else e["value"]
            low, high = FSA_THRESHOLDS[key]["100 ml"]
            return {"type": "bar", "key": key, "label": by[key]["label"], "grams": round(g, 3),
                    "basis": "100 ml", "unit_label": "g pour 100 ml",
                    "scale_max": round(max(high * 1.6, g * 1.15), 3), "low": low, "high": high,
                    "caption": (f"{_fmt(g)} g pour 100 ml de {by[key]['label'].lower()}, placé sur une échelle "
                                f"en grammes avec les repères FSA des boissons (faible ≤ {_fmt(low)} g, "
                                f"élevée > {_fmt(high)} g pour 100 ml). La barre ne représente pas une "
                                f"part du volume.")}
    return None


def _rapid_rows(pil: Image.Image) -> Reading:
    try:
        from app.services.ocr_engines import _boxes_rapid, _lines, _rapid
        if _rapid() is None:
            return Reading(method="RapidOCR indisponible")
        boxes = _boxes_rapid(np.array(pil))
        conf = float(np.mean([b[5] for b in boxes])) if boxes else None
        return Reading([Row(l, round(conf, 2) if conf is not None else None) for l in _lines(boxes)],
                       "RapidOCR PP-OCRv4 (lecture par lignes)")
    except Exception as exc:
        logger.warning("RapidOCR (nutrition) a échoué : %s", exc)
        return Reading(method="RapidOCR en échec")


def analyze_image(pil: Image.Image) -> dict:
    # Le test de netteté n'empêche pas la lecture : il sert à expliquer un échec.
    blurry = _is_blurry(pil)
    img = _prepare(pil)

    def n_read(res):
        return sum(n["status"] == "lu" for n in res["nutrients"])

    tried = []
    best, best_res, found = None, None, -1
    # RapidOCR d'abord (rapide) ; EasyOCR puis Tesseract seulement si nécessaire.
    for reader in (_rapid_rows, _easyocr_rows, _tesseract_rows):
        if found >= 3:
            break
        rd = reader(img)
        tried.append(rd.method)
        if not rd.rows:
            continue
        res = parse_nutrition(rd)
        if n_read(res) > found:
            best, best_res, found = rd, res, n_read(res)
    if best is None:
        best, best_res, found = Reading(method=" ; ".join(tried)), parse_nutrition(Reading()), 0
    return {"blurry": blurry and found == 0, "source": "ocr", "ocr_text": best.text or None,
            "ocr_method": f"{best.method} — essayés : {' ; '.join(tried)}", **best_res}


def analyze_text(text: str) -> dict:
    rows = [Row(l.strip()) for l in text.splitlines() if l.strip()]
    return {"blurry": False, "source": "texte", "ocr_text": text, "ocr_method": "Texte saisi ou corrigé",
            **parse_nutrition(Reading(rows, "texte"))}
