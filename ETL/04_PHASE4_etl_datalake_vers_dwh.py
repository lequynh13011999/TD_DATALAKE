# -*- coding: utf-8 -*-
"""
Phase 4 - ETL : métadonnées descriptives du Datalake -> Datawarehouse (CSV)
Modèle en étoile : dimensions + tables de faits.
"""

import csv
import os
import re
from collections import defaultdict

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PATH_META_DESC = os.path.join(
    BASE_DIR, "DATALAKE", "2_CURATED_ZONE", "METADONNEES", "metadonnee_descriptive.csv"
)
PATH_BDD = os.path.join(BASE_DIR, "DATALAKE", "3_PRODUCTION_ZONE", "BDD")


def normaliser_nom(nom):
    if not nom or nom == "NULL":
        return "INCONNU"
    texte = nom.strip().lower()
    texte = re.sub(r"\s+", " ", texte)
    return texte


def deduire_pays(ville):
    if not ville or ville == "NULL":
        return "INCONNU"
    v = ville.lower()
    if ", fr" in v or "france" in v:
        return "France"
    if ", " in ville:
        return ville.split(",")[-1].strip() or "INCONNU"
    return "INCONNU"



def normaliser_localisation(ville):
    if not ville or ville.strip().upper() == "NULL":
        return "INCONNU", "INCONNU"

    texte = " ".join(ville.strip().split())
    pays = deduire_pays(texte)
    parties = [x.strip() for x in texte.split(",")]

    # Ne pas confondre une commune et une zone
    zones = {
        "lyon area": "R\u00e9gion lyonnaise",
        "r\u00e9gion de lyon": "R\u00e9gion lyonnaise",
        "paris area": "R\u00e9gion parisienne",
        "r\u00e9gion de paris": "R\u00e9gion parisienne",
        "paris et p\u00e9riph\u00e9rie": "R\u00e9gion parisienne",
        "lille area": "R\u00e9gion lilloise",
        "departement des hauts-de-seine":
            "D\u00e9partement des Hauts-de-Seine",
    }

    # Supprimer le code postal initial
    if len(parties) > 1 and re.fullmatch(r"\d{5}", parties[0]):
        parties.pop(0)

    premier = parties[0]

    if premier.lower() in zones:
        return zones[premier.lower()], "France"

    # Regrouper les arrondissements de Lyon et Paris
    if re.fullmatch(r"Lyon\s+\d{1,2}", premier, re.I):
        return "Lyon", "France"

    if re.fullmatch(r"Paris\s+\d{1,2}", premier, re.I):
        return "Paris", "France"

    if premier.lower() in ("paris", "lyon"):
        return premier.title(), "France"

    # Retirer les suffixes geographiques francais
    if pays == "France":
        return premier, pays

    return texte, pays


def to_float(valeur):
    try:
        return float(str(valeur).replace(",", "."))
    except (TypeError, ValueError):
        return None


def charger_pivot_descriptif(chemin):
    """ID_OBJET -> {colonne: valeur}"""
    objets = defaultdict(dict)
    with open(chemin, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter=";"):
            objets[row["ID_OBJET"]][row["COLONNE"]] = row["VALEUR"]
    return objets


def ecrire_csv(chemin, entetes, lignes):
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";", quotechar='"', quoting=csv.QUOTE_ALL)
        w.writerow(entetes)
        w.writerows(lignes)


class DimensionStore:
    """Génère des clés surrogate à partir d'une clé métier."""

    def __init__(self, key_fields):
        self.key_fields = key_fields
        self.by_key = {}
        self.rows = []
        self._next_id = 1

    def get_or_create(self, **attrs):
        cle = tuple(attrs.get(k, "NULL") for k in self.key_fields)
        if cle in self.by_key:
            return self.by_key[cle]
        oid = self._next_id
        self._next_id += 1
        self.by_key[cle] = oid
        row = {"id": oid}
        row.update(attrs)
        self.rows.append(row)
        return oid


def main():
    print("=" * 80)
    print("PHASE 4 - ETL Datalake (descriptif) -> DWH CSV (étoile)")
    print("=" * 80)

    if not os.path.exists(PATH_META_DESC):
        raise FileNotFoundError(
            f"Fichier manquant : {PATH_META_DESC}\nLancez d'abord la Phase 2."
        )

    os.makedirs(PATH_BDD, exist_ok=True)
    objets = charger_pivot_descriptif(PATH_META_DESC)

    dim_entreprise = DimensionStore(["nom_norm"])
    dim_localisation = DimensionStore(["ville", "pays"])
    dim_type_emploi = DimensionStore(["type_emploi", "niveau_hierarchique", "fonction"])

    # Index entreprises riches (SOC) par nom normalisé
    profils_soc = {}
    for oid, d in objets.items():
        if d.get("type_objet_source") != "INFO-SOC":
            continue
        nom = d.get("nom_entreprise", "NULL")
        profils_soc[normaliser_nom(nom)] = d

    faits_offres = []
    faits_avis = []
    id_fait_offre = 1
    id_fait_avis = 1

    for oid, d in sorted(objets.items(), key=lambda x: int(x[0])):
        type_objet = d.get("type_objet_source")

        if type_objet == "INFO-EMP":
            nom = d.get("nom_entreprise", "NULL")
            nom_norm = normaliser_nom(nom)
            profil = profils_soc.get(nom_norm, {})

            id_ent = dim_entreprise.get_or_create(
                nom_norm=nom_norm,
                nom_entreprise=profil.get("nom_entreprise", nom),
                ville_siege=profil.get("ville_entreprise", "NULL"),
                taille=profil.get("taille_entreprise", "NULL"),
                secteur=profil.get("secteur_entreprise", "NULL"),
                annee_fondation=profil.get("annee_fondation", "NULL"),
                type_entreprise=profil.get("type_entreprise", "NULL"),
                site_web=profil.get("site_web", "NULL"),
            )

            ville_brute = d.get("ville_emploi", "NULL")
            ville, pays = normaliser_localisation(ville_brute)
            id_loc = dim_localisation.get_or_create(
                ville=ville,
                pays=pays,
            )

            id_type = dim_type_emploi.get_or_create(
                type_emploi=d.get("type_emploi", "NULL"),
                niveau_hierarchique=d.get("niveau_hierarchique", "NULL"),
                fonction=d.get("fonction", "NULL"),
            )

            faits_offres.append(
                [
                    id_fait_offre,
                    oid,
                    id_ent,
                    id_loc,
                    id_type,
                    d.get("libelle_emploi", "NULL"),
                    1,
                ]
            )
            id_fait_offre += 1

        elif type_objet in ("INFO-SOC", "AVIS-SOC"):
            nom = d.get("nom_entreprise", "NULL")
            nom_norm = normaliser_nom(nom)
            profil = profils_soc.get(nom_norm, d if type_objet == "INFO-SOC" else {})

            id_ent = dim_entreprise.get_or_create(
                nom_norm=nom_norm,
                nom_entreprise=profil.get("nom_entreprise", nom),
                ville_siege=profil.get("ville_entreprise", d.get("ville_entreprise", "NULL")),
                taille=profil.get("taille_entreprise", "NULL"),
                secteur=profil.get("secteur_entreprise", "NULL"),
                annee_fondation=profil.get("annee_fondation", "NULL"),
                type_entreprise=profil.get("type_entreprise", "NULL"),
                site_web=profil.get("site_web", "NULL"),
            )

            if type_objet == "AVIS-SOC":
                faits_avis.append(
                    [
                        id_fait_avis,
                        oid,
                        id_ent,
                        to_float(d.get("note_moyenne_entreprise")),
                        d.get("nb_avis_sur_page"),
                        to_float(d.get("premier_avis_note")),
                        d.get("premier_avis_auteur", "NULL"),
                    ]
                )
                id_fait_avis += 1

    # Enrichir dim_entreprise déjà créée sans profil SOC (mise à jour attributs si dispo)
    # (déjà géré à la création via profils_soc)

    ecrire_csv(
        os.path.join(PATH_BDD, "dim_entreprise.csv"),
        [
            "id_entreprise",
            "nom_entreprise",
            "ville_siege",
            "taille",
            "secteur",
            "annee_fondation",
            "type_entreprise",
            "site_web",
        ],
        [
            [
                r["id"],
                r["nom_entreprise"],
                r["ville_siege"],
                r["taille"],
                r["secteur"],
                r["annee_fondation"],
                r["type_entreprise"],
                r["site_web"],
            ]
            for r in dim_entreprise.rows
        ],
    )

    ecrire_csv(
        os.path.join(PATH_BDD, "dim_localisation.csv"),
        ["id_localisation", "ville", "pays"],
        [[r["id"], r["ville"], r["pays"]] for r in dim_localisation.rows],
    )

    ecrire_csv(
        os.path.join(PATH_BDD, "dim_type_emploi.csv"),
        ["id_type_emploi", "type_emploi", "niveau_hierarchique", "fonction"],
        [
            [r["id"], r["type_emploi"], r["niveau_hierarchique"], r["fonction"]]
            for r in dim_type_emploi.rows
        ],
    )

    ecrire_csv(
        os.path.join(PATH_BDD, "fait_offre_emploi.csv"),
        [
            "id_fait_offre",
            "id_objet_source",
            "id_entreprise",
            "id_localisation",
            "id_type_emploi",
            "libelle_emploi",
            "nb_offre",
        ],
        faits_offres,
    )

    ecrire_csv(
        os.path.join(PATH_BDD, "fait_avis_entreprise.csv"),
        [
            "id_fait_avis",
            "id_objet_source",
            "id_entreprise",
            "note_moyenne",
            "nb_avis_page",
            "note_premier_avis",
            "auteur_premier_avis",
        ],
        faits_avis,
    )

    print(f"dim_entreprise      : {len(dim_entreprise.rows)}")
    print(f"dim_localisation    : {len(dim_localisation.rows)}")
    print(f"dim_type_emploi     : {len(dim_type_emploi.rows)}")
    print(f"fait_offre_emploi   : {len(faits_offres)}")
    print(f"fait_avis_entreprise: {len(faits_avis)}")
    print(f"Sortie              : {PATH_BDD}")
    print("=" * 80)
    print("ETL Phase 4 terminé.")


if __name__ == "__main__":
    main()
