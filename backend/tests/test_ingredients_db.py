# -*- coding: utf-8 -*-
"""Tests de la reconnaissance des ingrédients ordinaires (taxonomie Open Food Facts)."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import ingredients_db as db

client = TestClient(app)


def items(text):
    return {i["read"].strip(): i for i in db.analyze_list(text)["items"]}


def test_taxonomie_chargee_par_langue():
    s = db.get_stats()
    assert s["loaded"] and s["entries_total"] > 5000
    for lg in ("fr", "en", "ar"):
        assert s["entries_by_language"][lg] > 0
    assert len(s["sha256"]) == 64


def test_distinction_ingredient_additif_fonction():
    r = items("Ingrédients : Framboises, sucre, eau, acidifiant : acide citrique, pectine de fruits.")
    assert r["Framboises"]["status"] == "reconnu" and r["Framboises"]["label"] == "framboise"
    assert r["sucre"]["status"] == "reconnu"
    assert r["acidifiant"]["status"] == "fonction"
    assert r["acide citrique"]["status"] == "additif" and r["acide citrique"]["additive_code"] == "E330"
    assert r["pectine de fruits"]["status"] == "additif"


def test_jamais_de_code_e_pour_un_ingredient_ordinaire():
    res = db.analyze_list("Ingrédients : farine de blé, sucre, sel, lait, œufs, huile de tournesol")
    for i in res["items"]:
        assert i["status"] in ("reconnu", "partiel") and i["additive_code"] is None


@pytest.mark.parametrize("text,label", [
    ("Ingrédients : FARINE DE BLÉ", "farine de blé"),
    ("Ingrédients : farine de ble", "farine de blé"),          # sans accent
    ("Ingrédients : Farines de blé", "farine de blé"),         # pluriel
    ("Ingredients: wheat flour", "farine de blé"),             # anglais
    ("Ingrédients : huile d’olive", "huile d'olive"),          # apostrophe typographique
])
def test_accents_variantes_langues(text, label):
    it = db.analyze_list(text)["items"][0]
    assert it["status"] == "reconnu" and it["label"].lower() == label


@pytest.mark.parametrize("text", ["المكونات: سكر", "المكونات: السكر", "المكونات: سُكَّر"])
def test_arabe_avec_article_et_diacritiques(text):
    it = db.analyze_list(text)["items"][0]
    assert it["status"] == "reconnu" and it["id"] == "en:sugar"


def test_negation_et_traces():
    r = items("Ingrédients : farine de blé, sans sucres ajoutés, sel. Traces éventuelles de fruits à coque.")
    assert r["sans sucres ajoutés"]["negated"] is True and r["sans sucres ajoutés"]["status"] == "reconnu"
    assert r["sel"]["negated"] is False
    tr = r["Traces éventuelles de fruits à coque"]
    assert tr["trace"] is True and tr["label"] == "fruits à coque"


@pytest.mark.parametrize("word", ["Fnnboises", "sucer", "sell", "lai", "gucIe", "farinne"])
def test_pas_de_correspondance_approximative(word):
    it = db.analyze_list("Ingrédients : " + word)["items"][0]
    assert it["status"] == "inconnu" and it["label"] is None


def test_partiel_signale_le_reste_non_reconnu():
    it = db.analyze_list("Ingrédients : xqzt farine de blé")["items"][0]
    assert it["status"] == "partiel" and it["matched"] == "farine de ble"
    assert "le reste" in it["note"]


def test_un_mot_court_ne_suffit_pas_pour_un_partiel():
    it = db.analyze_list("Ingrédients : qwrt de eau")["items"][0]
    assert it["status"] == "inconnu"


def test_erreur_ocr_signalee_comme_possible():
    it = db.analyze_list("Ingrédients : SUucre")["items"][0]
    assert it["status"] == "inconnu" and it["ocr_suspect"] is True


def test_texte_ocr_sans_entete_n_est_pas_une_liste():
    res = db.analyze_list("Mixed drink - Boisson pétillante avec de la vodka au goût de citron", require_header=True)
    assert res["header_found"] is False and res["items"] == [] and res["note"]
    res = db.analyze_list("PRIMARY INGREDIENT ORIGIN: NETHERLANDS", require_header=True)
    assert res["header_found"] is False


def test_route_analyse_texte_contient_les_ingredients():
    d = client.post("/api/v1/ingredients/analyze",
                    data={"text": "Ingrédients : sucre, sel, acide citrique"}).json()
    st = {i["read"]: i["status"] for i in d["ingredients"]["items"]}
    assert st == {"sucre": "reconnu", "sel": "reconnu", "acide citrique": "additif"}
    assert "Open Food Facts" in d["ingredients"]["attribution"]
    assert any(a["code"] == "E330" for a in d["additives"])   # la base d'additifs est conservée


def test_route_statistiques_taxonomie():
    d = client.get("/api/v1/ingredients/taxonomy").json()
    assert d["loaded"] and "ODbL" in d["licence"] and d["entries_by_language"]["ar"] > 0
