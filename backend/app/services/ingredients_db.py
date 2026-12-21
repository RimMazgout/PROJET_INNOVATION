"""
Reconnaissance des ingrédients ordinaires à partir de la taxonomie
« ingredients » d'Open Food Facts (data/additives_source/ingredients_off.txt).

Données : © Open Food Facts contributors — https://openfoodfacts.org
Base sous Open Database License (ODbL 1.0), contenus sous Database Contents
License (DbCL 1.0). Voir data/additives_source/LICENCE_OPEN_FOOD_FACTS.md.

Règles :
  - correspondance EXACTE après normalisation (casse, accents, apostrophes,
    pluriel simple, article arabe « ال », synonymes déclarés par la taxonomie) ;
    aucune correspondance approximative : un mot mal lu reste « non reconnu » ;
  - les additifs restent gérés par la base d'additifs existante : un élément
    reconnu comme additif n'est jamais présenté comme ingrédient ordinaire,
    et cette taxonomie n'attribue aucun code E ;
  - aucune information de santé n'est tirée de cette taxonomie.
"""
from __future__ import annotations

import hashlib
import logging
import pathlib
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)

TAXONOMY_PATH = pathlib.Path(__file__).resolve().parents[3] / "data" / "additives_source" / "ingredients_off.txt"
LANGS = ("fr", "en", "ar")          # langues indexées ; « xx » = nom valable dans toutes les langues
ATTRIBUTION = ("Ingrédients : taxonomie Open Food Facts (openfoodfacts.org), "
               "base sous licence ODbL 1.0, contenus sous DbCL 1.0.")
ATTRIBUTION_URL = "https://world.openfoodfacts.org/terms-of-use"

# Libellés de fonction d'additif (« acidifiant : acide citrique ») : ce ne sont
# pas des ingrédients, ils annoncent la fonction de l'élément suivant.
FUNCTION_WORDS = {
    "acidifiant", "acidifiants", "correcteur d'acidite", "correcteurs d'acidite", "regulateur d'acidite",
    "antioxydant", "antioxydants", "agent de charge", "agent de traitement de la farine", "affermissant",
    "colorant", "colorants", "conservateur", "conservateurs", "edulcorant", "edulcorants",
    "emulsifiant", "emulsifiants", "epaississant", "epaississants", "exhausteur de gout", "exhausteurs de gout",
    "gelifiant", "gelifiants", "stabilisant", "stabilisants", "humectant", "levure chimique",
    "poudre a lever", "poudres a lever", "agent levant", "agents levants", "antiagglomerant",
    "anti-agglomerant", "agent d'enrobage", "sequestrant", "amidon modifie",
    "acidity regulator", "acidity regulators", "acid", "antioxidant", "antioxidants", "colour", "color",
    "colours", "colors", "preservative", "preservatives", "sweetener", "sweeteners", "emulsifier",
    "emulsifiers", "thickener", "thickeners", "gelling agent", "stabiliser", "stabilizer", "stabilisers",
    "stabilizers", "flavour enhancer", "flavor enhancer", "raising agent", "raising agents",
    "anti-caking agent", "glazing agent",
    "مادة حافظة", "مواد حافظة", "محلي", "ملون", "مستحلب", "مثبت", "منظم الحموضة",
}
STOP_SINGLE = {"de", "du", "des", "la", "le", "les", "d", "l", "et", "a", "au", "aux", "en", "avec",
               "of", "and", "the", "with", "in", "from", "or", "ou", "et/ou", "و", "من", "مع"}
NEG_RE = re.compile(r"^(?:sans|without|free from|no added|no|aucun|aucune|ne contient pas|0 ?%|ohne|بدون|خالي من)\s+")
TRACE_RE = re.compile(r"^(?:traces? (?:eventuelles? )?(?:de|d')|peut contenir(?: des traces de)?|may contain(?: traces of)?|"
                      r"contains? traces of|يحتوي على آثار)\s*")
# Début / fin de la liste d'ingrédients
LIST_START = re.compile(r"\bingr[eé]dients\b\s*[:：]?|\bingr[eé]dient\s*[:：]|المكونات\s*[:：]?|مكونات\s*[:：]", re.I)
LIST_END = re.compile(r"\b(?:a conserver|à conserver|conserver|contains?|allerg[eè]nes?|peut contenir|may contain|"
                      r"valeurs? nutritionnelles?|nutrition|a consommer|à consommer|date|dlc|ddm|"
                      r"fabriqu[eé]|manufactured|produit par|distribu[eé]|lot\b|poids net|net weight|"
                      r"pr[eé]par[eé]e? avec)", re.I)


# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------
_AR_DIAC = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).strip().lower()
    s = s.replace("’", "'").replace("`", "'").replace("œ", "oe").replace("æ", "ae").replace("ß", "ss")
    if re.search(r"[\u0600-\u06ff]", s):
        s = _AR_DIAC.sub("", s)
        s = re.sub("[أإآٱ]", "ا", s).replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c) or "\u0600" <= c <= "\u06ff")
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"[\s\-_]+", " ", s)
    s = re.sub(r"\s*'\s*", "'", s)
    return s.strip(" .,;:*·•")


def variants(n: str) -> list[str]:
    """Variantes d'écriture déterministes (pluriels simples, article arabe)."""
    out = [n]
    words = n.split(" ")
    if re.search(r"[\u0600-\u06ff]", n):
        w = [x[2:] if x.startswith("ال") and len(x) > 4 else x for x in words]
        out.append(" ".join(w))
        if n.startswith("و") and len(n) > 3:
            out.append(n[1:])
    else:
        sing = [w[:-1] if len(w) > 3 and w[-1] in "sx" and not w.endswith("ss") else w for w in words]
        out.append(" ".join(sing))
        if len(words) > 1:  # « farines de blé » : seul le premier mot porte le pluriel
            out.append(" ".join([sing[0]] + words[1:]))
    seen, res = set(), []
    for v in out:
        if v and v not in seen:
            seen.add(v); res.append(v)
    return res


# ---------------------------------------------------------------------------
# Chargement de la taxonomie
# ---------------------------------------------------------------------------
@dataclass
class Ingredient:
    id: str
    names: dict[str, list[str]] = field(default_factory=dict)
    parents: list[str] = field(default_factory=list)

    def label(self, lang: str = "fr") -> str:
        for lg in (lang, "fr", "en", "xx"):
            if self.names.get(lg):
                return self.names[lg][0]
        return self.id.split(":", 1)[1]


@dataclass
class Taxonomy:
    entries: dict[str, Ingredient]
    index: dict[str, list[str]]           # nom normalisé -> ids
    synonyms: dict[str, str]              # mot normalisé -> forme de référence
    stats: dict
    max_words: int


_TAX: Optional[Taxonomy] = None
_LINE = re.compile(r"^([a-z]{2,3}|xx):\s*(.+)$")
_PROP = re.compile(r"^[a-z0-9_]+:[a-z]{2,3}:")


def _split_names(v: str) -> list[str]:
    return [x.strip() for x in re.split(r",(?![^()]*\))", v) if x.strip()]


def load(path: pathlib.Path = TAXONOMY_PATH) -> Taxonomy:
    entries: dict[str, Ingredient] = {}
    synonyms: dict[str, str] = {}
    lang_entries = {lg: 0 for lg in LANGS + ("xx",)}
    lang_names = {lg: 0 for lg in LANGS + ("xx",)}
    if not path.exists():
        logger.warning("Taxonomie des ingrédients absente : %s", path)
        return Taxonomy({}, {}, {}, {"loaded": False, "path": str(path)}, 1)

    raw = path.read_bytes()
    block: list[str] = []

    def flush():
        if not block:
            return
        names: dict[str, list[str]] = {}
        parents: list[str] = []
        first = None
        for ln in block:
            if ln.startswith("<"):
                parents.append(ln[1:].strip().replace(" ", ""))
                continue
            if _PROP.match(ln):
                continue
            m = _LINE.match(ln)
            if m:
                lg, vals = m.group(1), _split_names(m.group(2))
                if first is None:
                    first = f"{lg}:{vals[0]}" if vals else None
                if lg in LANGS or lg == "xx":
                    names.setdefault(lg, []).extend(vals)
        if first and names:
            iid = norm(first)
            ing = entries.setdefault(iid, Ingredient(iid))
            for lg, vs in names.items():
                ing.names.setdefault(lg, []).extend(vs)
            ing.parents.extend(p for p in parents if p not in ing.parents)

    for line in raw.decode("utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s:
            flush(); block = []; continue
        if s.startswith("#"):
            continue
        m = re.match(r"^synonyms:(fr|en):\s*(.+)$", s)
        if m:
            words = [norm(w) for w in _split_names(m.group(2))]
            for w in words[1:]:
                synonyms.setdefault(w, words[0])
            continue
        if re.match(r"^stopwords:", s):
            continue
        block.append(s)
    flush()

    index: dict[str, list[str]] = {}
    max_words = 1
    for iid, ing in entries.items():
        for lg, vs in ing.names.items():
            if vs:
                lang_entries[lg] += 1
            for v in vs:
                n = norm(v)
                if not n or len(n) < 2:
                    continue
                lang_names[lg] += 1
                ids = index.setdefault(n, [])
                if iid not in ids:
                    ids.append(iid)
                max_words = max(max_words, len(n.split(" ")))

    stats = {
        "loaded": True, "path": str(path), "sha256": hashlib.sha256(raw).hexdigest(),
        "entries_total": len(entries),
        "entries_by_language": lang_entries, "names_by_language": lang_names,
        "indexed_names": len(index), "synonym_words": len(synonyms),
    }
    logger.info("Taxonomie ingrédients : %d entrées, %d noms indexés", len(entries), len(index))
    return Taxonomy(entries, index, synonyms, stats, min(max_words, 8))


def get_taxonomy() -> Taxonomy:
    global _TAX
    if _TAX is None:
        _TAX = load()
    return _TAX


def get_stats() -> dict:
    return get_taxonomy().stats


# ---------------------------------------------------------------------------
# Analyse d'une liste d'ingrédients
# ---------------------------------------------------------------------------
def extract_list(text: str, join_lines: bool = False) -> tuple[str, bool]:
    """Renvoie (texte de la liste, en-tête trouvé).
    join_lines=True (texte OCR) : un retour à la ligne qui ne suit pas un
    séparateur est un simple retour de mise en page (« Acesulfame⏎Potassium »)."""
    m = LIST_START.search(text)
    body = text[m.end():] if m else text
    end = LIST_END.search(body)
    if end and end.start() > 0:
        body = body[:end.start()]
    if join_lines:
        body = re.sub(r"-\s*\n\s*(?=[a-zà-ÿ])", "", body)                 # coupure de mot « com-⏎plet »
        body = re.sub(r"(?<![,;،؛.:)\]])\s*\n\s*", " ", body)
    return body.strip(), bool(m)


def split_items(body: str) -> list[str]:
    # Les parenthèses ouvrent des sous-ingrédients : on les traite comme des séparateurs.
    parts = re.split(r"[,;،؛\n()\[\]{}]|(?<!\d)\.(?!\d)|\s+[-–—]\s+", body)
    out = []
    for p in parts:
        # « acidifiant : acide citrique » -> fonction puis ingrédient
        for q in re.split(r"\s*[:：]\s*", p):
            q = q.strip()
            if q:
                out.append(q)
    return out


_QTY = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:%|g|mg|kg|ml|cl|l)\b|\b\d+(?:[.,]\d+)?\s*%|\(\s*\)|^\d+\s*$")
_ADD_WORDS = re.compile(r"\b(?:natural|naturel(?:le)?s?|artificial|artificiel(?:le)?s?|organic|bio|"
                        r"biologique|added|ajoute(?:e)?s?|pasteurised|pasteurized|pasteurise(?:e)?s?)\b")


def _looks_garbled(s: str) -> bool:
    """Indice (non certain) d'erreur de lecture OCR."""
    if re.search(r"[0-9]", s) and re.search(r"[a-z]", s):
        return True
    if re.search(r"[@#$€£{}\[\]|\\^~<>]", s):
        return True
    if re.search(r"[A-Z]", s[1:]) and re.search(r"[a-z]", s):   # « gucIe », « SUucre »
        return True
    letters = re.sub(r"[^a-zàâäéèêëîïôöùûüç]", "", s.lower())
    if letters and not re.search(r"[aeiouyàâäéèêëîïôöùûü]", letters) and len(letters) > 2:
        return True
    return bool(re.search(r"[bcdfghjklmnpqrstvwxz]{5,}", letters))


def _lookup(tax: Taxonomy, n: str) -> Optional[str]:
    for v in variants(n):
        ids = tax.index.get(v)
        if ids:
            return ids[0]
        w = " ".join(tax.synonyms.get(x, x) for x in v.split(" "))
        ids = tax.index.get(w)
        if ids:
            return ids[0]
    return None


def _additive(n: str) -> Optional[tuple[str, str]]:
    """(code, terme) si l'élément est un additif de la base existante (exact ou contenu)."""
    from app.services.preservatives_db import _get_index
    idx = _get_index()
    m = re.search(r"\be\s?(\d{3,4}[a-z]?)\b", n)
    if m:
        return ("E" + m.group(1).upper(), m.group(0))
    entry = idx.lookup_name(n)
    if entry:
        return (entry.code, n)
    for name in idx.all_names_sorted:
        if len(name) >= 5 and re.search(r"(?<![a-z])" + re.escape(name) + r"(?![a-z])", n):
            e = idx.lookup_name(name)
            if e:
                return (e.code, name)
    return None


def analyze_list(text: str, require_header: bool = False) -> dict:
    """require_header=True pour un texte OCR : sans en-tête « Ingrédients », le
    texte lu (publicité, adresse, conseils…) n'est pas traité comme une liste."""
    tax = get_taxonomy()
    body, header = extract_list(text, join_lines=require_header)
    if require_header and not header:
        return {"header_found": False, "list_text": "", "items": [],
                "counts": {k: 0 for k in ("reconnu", "partiel", "additif", "fonction", "inconnu")},
                "note": ("Aucune liste d'ingrédients repérée (en-tête « Ingrédients » absent du texte lu). "
                         "Photographiez la face qui porte la liste."),
                "attribution": ATTRIBUTION, "attribution_url": ATTRIBUTION_URL,
                "taxonomy_loaded": tax.stats.get("loaded", False)}
    items = []
    for raw in split_items(body):
        n = norm(raw)
        neg = trace = False
        m = TRACE_RE.match(n)
        if m:
            trace, n = True, n[m.end():]
        m = NEG_RE.match(n)
        if m:
            neg, n = True, n[m.end():]
        n = _QTY.sub(" ", n)
        n = re.sub(r"\s+", " ", n).strip(" .'-")
        if not n or n in STOP_SINGLE or len(n) < 2:
            continue
        item = {"read": raw.strip(), "normalized": n, "negated": neg, "trace": trace,
                "status": "inconnu", "id": None, "label": None, "family": None,
                "additive_code": None, "matched": None, "note": None}

        if n in FUNCTION_WORDS or norm(raw) in FUNCTION_WORDS:
            item.update(status="fonction", note="Fonction d'additif annoncée (pas un ingrédient).")
        elif (a := _additive(n)):
            item.update(status="additif", additive_code=a[0], matched=a[1],
                        note="Additif : voir la fiche de la base d'additifs.")
        elif (iid := _lookup(tax, n)):
            _fill(item, tax, iid, "reconnu")
        else:
            stripped = _ADD_WORDS.sub(" ", n)
            stripped = re.sub(r"\s+", " ", stripped).strip()
            if stripped and stripped != n and (iid := _lookup(tax, stripped)):
                _fill(item, tax, iid, "reconnu")
                item["note"] = "Reconnu sans le qualificatif (« naturel », « bio »…)."
            else:
                part = _partial(tax, n)
                if part:
                    _fill(item, tax, part[0], "partiel")
                    item["matched"] = part[1]
                    item["note"] = (f"Seule l'expression « {part[1]} » est reconnue ; "
                                    "le reste n'est pas dans la base ou a été mal lu.")
                else:
                    item["note"] = ("Texte qui ressemble à une erreur de lecture : comparez avec l'étiquette."
                                    if _looks_garbled(raw) else
                                    "Absent de la base, ou mal lu : comparez avec l'étiquette.")
                    item["ocr_suspect"] = _looks_garbled(raw)
        items.append(item)

    counts = {k: sum(1 for i in items if i["status"] == k) for k in ("reconnu", "partiel", "additif", "fonction", "inconnu")}
    return {"header_found": header, "list_text": body, "items": items, "counts": counts,
            "attribution": ATTRIBUTION, "attribution_url": ATTRIBUTION_URL,
            "taxonomy_loaded": tax.stats.get("loaded", False)}


def _fill(item: dict, tax: Taxonomy, iid: str, status: str) -> None:
    ing = tax.entries[iid]
    fam = None
    if ing.parents:
        p = tax.entries.get(norm(ing.parents[0]))
        fam = p.label("fr") if p else None
    item.update(status=status, id=iid, label=ing.label("fr"), family=fam,
                label_en=ing.label("en"), label_ar=(ing.names.get("ar") or [None])[0])


def _partial(tax: Taxonomy, n: str) -> Optional[tuple[str, str]]:
    """Plus longue sous-expression connue (mots entiers). Un mot seul doit faire
    au moins 4 lettres et ne pas être un mot vide : sinon rien."""
    words = n.split(" ")
    if len(words) < 2:
        return None
    for size in range(min(len(words) - 1, tax.max_words), 0, -1):
        for i in range(0, len(words) - size + 1):
            sub = " ".join(words[i:i + size])
            if size == 1 and (len(sub) < 4 or sub in STOP_SINGLE):
                continue
            iid = _lookup(tax, sub)
            if iid:
                return iid, sub
    return None
