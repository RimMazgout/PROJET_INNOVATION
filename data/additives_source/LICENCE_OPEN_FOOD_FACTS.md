# Données Open Food Facts : licence et attribution

Fichiers concernés dans ce dossier :

| Fichier | Contenu | Utilisé par |
|---|---|---|
| `additives.txt` | Taxonomie des additifs | `backend/app/services/additives_loader.py` |
| `additives_classes.txt` | Classes fonctionnelles des additifs | idem |
| `ingredients_off.txt` | Taxonomie des ingrédients (noms multilingues, synonymes, parents) | `backend/app/services/ingredients_db.py` |

Les photos d'emballages de `data/photos_reelles_off/` viennent aussi d'Open Food Facts
(sources listées dans `data/photos_reelles_off/SOURCES.txt`).

## Licences

Selon les conditions d'utilisation d'Open Food Facts
(https://world.openfoodfacts.org/terms-of-use, consultées le 21/12/2026) :

- la **base de données** est sous **Open Database License (ODbL 1.0)** :
  https://opendatacommons.org/licenses/odbl/1-0/ ;
- les **contenus individuels** de la base sont sous **Database Contents License (DbCL 1.0)** :
  https://opendatacommons.org/licenses/dbcl/1-0/ ;
- les **photos de produits** sont sous **Creative Commons Attribution-ShareAlike (CC BY-SA)**.
  Elles peuvent contenir des éléments protégés par des droits de tiers (marques, graphismes
  des emballages). Dans ce projet, elles servent uniquement de jeu de test local ; elles ne
  sont pas affichées dans l'interface.

## Obligations appliquées dans ce projet

1. **Attribution.** L'interface et les réponses de l'API mentionnent « Open Food Facts »,
   la licence et un lien vers https://openfoodfacts.org (champ `attribution` des réponses,
   pied de page de l'interface, section des ingrédients).
2. **Partage à l'identique (ODbL).** L'index construit en mémoire à partir de
   `ingredients_off.txt` est une base dérivée. Il n'est ni enregistré ni redistribué. Si une
   version dérivée de la taxonomie est un jour publiée (fichier exporté, API publique de la
   base), elle devra l'être sous ODbL 1.0, avec la même attribution.
3. **Fichiers non modifiés.** `ingredients_off.txt` est utilisé tel quel. Son empreinte
   SHA-256 est calculée au chargement et exposée par `GET /api/v1/ingredients/taxonomy`.
4. **Pas de garantie.** Open Food Facts ne garantit ni l'exactitude ni l'exhaustivité de ses
   données, qui ne doivent pas servir à des fins médicales. L'application n'en tire aucune
   affirmation de santé et n'attribue aucun code E à partir de la taxonomie des ingrédients.
