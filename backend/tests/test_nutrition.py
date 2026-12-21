# -*- coding: utf-8 -*-
"""Tests déterministes de la lecture nutritionnelle (sans OCR) et de la route."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.nutrition_service import analyze_text

client = TestClient(app)


def by_key(res):
    return {n["key"]: n for n in res["nutrients"]}


def entry(n, basis):
    return next((e for e in n["entries"] if e["basis"] == basis), None)


# ── Cas nominal ─────────────────────────────────────────────────────────────
def test_tableau_francais_pour_100g():
    r = analyze_text(
        "Valeurs nutritionnelles moyennes pour 100 g\nÉnergie 1046 kJ / 250 kcal\n"
        "Matières grasses 3,2 g\ndont acides gras saturés 1,1 g\nGlucides 45 g\n"
        "dont sucres 27,5 g\nProtéines 6,8 g\nSel 0,45 g")
    n = by_key(r)
    assert all(x["status"] == "lu" for x in n.values())
    assert (n["fat"]["value"], n["sugars"]["value"], n["protein"]["value"], n["salt"]["value"]) == (3.2, 27.5, 6.8, 0.45)
    assert all(x["basis"] == "100 g" for x in n.values())
    assert n["sugars"]["reference"]["level"] == "élevée" and n["fat"]["reference"]["level"] == "moyenne"
    assert r["energy"]["kj"] == "1046" and r["energy"]["basis"] == "100 g"
    assert r["chart"]["type"] == "ring" and r["chart"]["grams"] == 27.5


# ── Erreur 1 : colonnes ─────────────────────────────────────────────────────
def test_colonnes_portion_puis_100g_sur_une_ligne():
    r = analyze_text("Par portion 30 g | pour 100 g — Sucres 8 g 26,7 g")
    s = by_key(r)["sugars"]
    assert s["status"] == "lu"
    assert entry(s, "portion")["value"] == 8 and entry(s, "portion")["portion"] == "30 g"
    assert entry(s, "100 g")["value"] == 26.7
    assert s["value"] == 26.7 and s["basis"] == "100 g"          # jamais 8 g pour 100 g
    assert s["reference"]["level"] == "élevée"                     # 26,7 > 22,5
    assert r["chart"]["grams"] == 26.7


def test_colonnes_100g_puis_portion_sur_plusieurs_lignes():
    r = analyze_text("Valeurs nutritionnelles\nPour 100 g   Par portion (30 g)   %AR*\n"
                     "Sucres 26,7 g 8 g 9 %\nSel 0,5 g 0,15 g 3 %")
    n = by_key(r)
    assert entry(n["sugars"], "100 g")["value"] == 26.7 and entry(n["sugars"], "portion")["value"] == 8
    assert entry(n["salt"], "100 g")["value"] == 0.5


def test_deux_valeurs_sans_entete_a_confirmer():
    r = analyze_text("Valeurs nutritionnelles\nSucres 8 g 26,7 g")
    s = by_key(r)["sugars"]
    assert s["status"] == "a_confirmer" and "à confirmer" in s["note"]
    assert s["reference"] is None and r["chart"] is None


def test_nombre_de_valeurs_different_des_colonnes_a_confirmer():
    r = analyze_text("Pour 100 g | Par portion 30 g\nSucres 26,7 g")
    s = by_key(r)["sugars"]
    assert s["status"] == "a_confirmer" and s["reference"] is None and r["chart"] is None


def test_valeur_sans_base_a_confirmer():
    r = analyze_text("Informations nutritionnelles\nSucres 12 g\nSel 1 g")
    n = by_key(r)
    assert n["sugars"]["status"] == "a_confirmer" and n["sugars"]["reference"] is None
    assert r["chart"] is None


# ── Erreur 2 : bornes « inférieur à » ──────────────────────────────────────
def test_borne_qui_traverse_les_categories_indeterminee():
    s = by_key(analyze_text("Sucres < 30 g pour 100 g"))["sugars"]
    assert s["status"] == "lu" and s["qualifier"] == "<"
    assert s["reference"]["level"] == "indéterminée"


@pytest.mark.parametrize("text,level", [
    ("Sucres < 5 g pour 100 g", "faible"),          # 0 ≤ x < 5 ≤ 5 : entièrement faible
    ("Sucres < 0,5 g pour 100 g", "faible"),
    ("Sel < 0,01 g pour 100 g", "faible"),
    ("Sel < 0,3 g pour 100 ml", "faible"),
    ("Sucres < 6 g pour 100 g", "indéterminée"),    # peut être faible ou moyenne
    ("Sucres < 22,5 g pour 100 g", "indéterminée"),
    ("Sucres > 25 g pour 100 g", "élevée"),         # x > 25 > 22,5 : entièrement élevée
    ("Sucres > 22,5 g pour 100 g", "élevée"),
    ("Sucres > 10 g pour 100 g", "indéterminée"),
])
def test_bornes_classification(text, level):
    assert by_key(analyze_text(text))[text.split()[0].lower().replace("sucres", "sugars").replace("sel", "salt")]["reference"]["level"] == level


def test_borne_jamais_dans_le_graphique():
    assert analyze_text("Sucres < 5 g pour 100 g")["chart"] is None


# ── Erreur 3 : texte hors tableau ───────────────────────────────────────────
@pytest.mark.parametrize("text", [
    "Ingrédients : sucre, 20 g de fruits pour 100 g",
    "sucre, 20 g de fruits pour 100 g",
    "Préparée avec 50 g de fruits pour 100 g. Teneur totale en sucres 60 g de sucre pour 100 g",
    "Ingrédients : eau, sucre, sel 1 g",
])
def test_texte_hors_tableau_aucune_quantite(text):
    r = analyze_text(text)
    assert all(n["value"] is None for n in r["nutrients"])
    assert r["chart"] is None


def test_ligne_ingredients_ignoree_dans_un_vrai_tableau():
    r = analyze_text("Ingrédients : sucre, 20 g de fruits pour 100 g\n"
                     "Valeurs nutritionnelles pour 100 g\nSucres 45 g")
    assert by_key(r)["sugars"]["value"] == 45


def test_liste_ingredients_sans_valeurs():
    r = analyze_text("Ingrédients : farine de blé, sucre, sel, huile de tournesol")
    assert all(x["status"] == "non_disponible" and x["value"] is None for x in r["nutrients"])


# ── Erreur 4 : graphique pour les liquides ──────────────────────────────────
def test_liquide_barre_en_g_pour_100ml():
    r = analyze_text("Nutrition per 100ml\nFat 0g\nof which sugars 10.6g\nProtein 0g\nSalt 0.01g")
    c = r["chart"]
    assert c["type"] == "bar" and c["unit_label"] == "g pour 100 ml"
    assert c["grams"] == 10.6 and "fraction" not in c
    assert "ne représente pas une part du volume" in c["caption"]


def test_solide_anneau_en_g_pour_100g():
    c = analyze_text("pour 100 g\nSucres 12 g")["chart"]
    assert c["type"] == "ring" and c["fraction"] == 0.12


# ── Mises en page de vrais tableaux (texte recopié des photos Open Food Facts) ──
def test_disposition_coca_cola_100ml_et_canette():
    r = analyze_text("DECLARATION NUTRITIONNELLE\nPOUR : 100ml 330ml (%*)\nEnergie : 180kJ/ 594kJ/\n"
                     "42kcal 139kcal (7%)\nMatières grasses : 0g 0g (0%)\n"
                     "dont acides gras saturés : 0g 0g (0%)\nGlucides : 10.6g 35g (13%)\n"
                     "dont sucres : 10.6g 35g (39%)\nProtéines : 0g 0g (0%)\nSel : 0g 0g (0%)")
    n = by_key(r)
    assert entry(n["sugars"], "100 ml")["value"] == 10.6
    assert entry(n["sugars"], "portion")["value"] == 35 and entry(n["sugars"], "portion")["portion"] == "330 ml"
    assert n["fat"]["value"] == 0 and n["salt"]["value"] == 0
    assert r["chart"]["type"] == "bar" and r["chart"]["grams"] == 10.6


def test_disposition_nutella_colonne_unite():
    r = analyze_text("Valeurs nutritionnelles / Pour / Per je 100 g  Par portion / Per portie 15 g  %* par portion\n"
                     "Matières grasses / Vetten / Fett (g) 30,9 4,6 7\n"
                     "dont sucres / waarvan suikers / davon Zucker (g) 56,3 8,4 9\n"
                     "Protéines / Eiwitten / Eiweiß (g) 6,3 0,9 2\nSel / Zout / Salz (g) 0,107 0,016 0")
    n = by_key(r)
    assert entry(n["fat"], "100 g")["value"] == 30.9 and entry(n["fat"], "portion")["value"] == 4.6
    assert entry(n["sugars"], "100 g")["value"] == 56.3
    assert entry(n["protein"], "100 g")["value"] == 6.3
    assert entry(n["salt"], "100 g")["value"] == 0.107
    assert all(len(x["entries"]) == 2 for x in n.values())   # la colonne % n'est pas une valeur


@pytest.mark.parametrize("line", [
    "Protéines sucres { 10.69 0g 0g (0",          # « 10.6g » lu « 10.69 » et lignes fusionnées
    "vetten /fett 4,39 1,1g 2%",                   # « 4,3g » lu « 4,39 »
])
def test_lignes_ocr_corrompues_aucune_valeur_inventee(line):
    r = analyze_text("Valeurs nutritionnelles pour 100 g\n" + line)
    for n in r["nutrients"]:
        assert n["status"] != "lu", (n["label"], n["entries"])


# ── Autres garde-fous ───────────────────────────────────────────────────────
def test_par_portion_seule_pas_de_repere_ni_graphique():
    r = analyze_text("Par portion (30 g) : sucres 8 g, protéines 2 g, sel 0,2 g")
    n = by_key(r)
    assert n["sugars"]["basis"] == "portion" and n["sugars"]["portion"] == "30 g"
    assert n["sugars"]["reference"]["level"] is None and r["chart"] is None


def test_valeur_incoherente_suspecte():
    assert by_key(analyze_text("pour 100 g\nSucres 275 g"))["sugars"]["status"] == "suspect"


def test_route_texte_et_erreurs():
    d = client.post("/api/v1/nutrition/analyze", data={"text": "Par portion 30 g | pour 100 g\nSucres 8 g 26,7 g"}).json()
    s = by_key(d)["sugars"]
    assert s["value"] == 26.7 and d["source"] == "texte" and d["disclaimer"]
    assert client.post("/api/v1/nutrition/analyze").status_code == 400
    assert client.post("/api/v1/nutrition/analyze",
                       files={"file": ("x.txt", b"bonjour", "text/plain")}).status_code == 400


def test_traductions_entre_nom_et_valeur():
    r = analyze_text("Déclaration nutritionnelle\n100g 25g %RI*/25\n"
                     "MATIERES GRASSES VETTEN/FETT 4,3g 1,1g 2%\n"
                     "dont sucres/waarvan 5,5g 1,4g 2%\nSEL/ZOUT/SALZ 1,1g 0,28g 5%")
    n = by_key(r)
    assert entry(n["fat"], "100 g")["value"] == 4.3 and entry(n["fat"], "portion")["portion"] == "25 g"
    assert entry(n["sugars"], "100 g")["value"] == 5.5
    assert entry(n["salt"], "100 g")["value"] == 1.1


def test_lettre_o_devant_unite_lue_comme_zero():
    r = analyze_text("POUR : 100ml 330ml\nMatières grasses : Og Og (0%)\nSel : Og Og")
    n = by_key(r)
    assert n["fat"]["value"] == 0 and n["salt"]["value"] == 0


def test_connecteur_apres_valeur_coupe_toujours():
    n = by_key(analyze_text("pour 100 g\nMatières grasses 12 g dont acides gras saturés 5 g"))
    assert n["fat"]["value"] == 12 and len(n["fat"]["entries"]) == 1
