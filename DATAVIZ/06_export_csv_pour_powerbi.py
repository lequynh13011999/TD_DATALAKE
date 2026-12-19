# -*- coding: utf-8 -*-
"""
Exporte les tables DWH vers DATAVIZ/powerbi/ en CSV UTF-8 BOM
optimisé pour Power BI Desktop (séparateur ; — locale FR).
"""

import csv
import os

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PATH_BDD = os.path.join(BASE_DIR, "DATALAKE", "3_PRODUCTION_ZONE", "BDD")
PATH_PBI = os.path.join(os.path.dirname(__file__), "powerbi")

# Colonnes à typer en nombre dans Power BI
NUMERIC_COLS = {
    "dim_entreprise.csv": ["id_entreprise"],
    "dim_localisation.csv": ["id_localisation"],
    "dim_type_emploi.csv": ["id_type_emploi"],
    "fait_offre_emploi.csv": [
        "id_fait_offre",
        "id_objet_source",
        "id_entreprise",
        "id_localisation",
        "id_type_emploi",
        "nb_offre",
    ],
    "fait_avis_entreprise.csv": [
        "id_fait_avis",
        "id_objet_source",
        "id_entreprise",
        "note_moyenne",
        "nb_avis_page",
        "note_premier_avis",
    ],
}


def convertir_valeur(col, val, numeric_cols):
    if val in (None, "", "None", "NULL") and col in numeric_cols:
        return None
    if col not in numeric_cols:
        return val
    try:
        if "." in str(val):
            return float(val)
        return int(val)
    except ValueError:
        try:
            return float(val)
        except ValueError:
            return val


def exporter_table(nom_fichier):
    src = os.path.join(PATH_BDD, nom_fichier)
    dst = os.path.join(PATH_PBI, nom_fichier)
    numeric_cols = set(NUMERIC_COLS.get(nom_fichier, []))

    with open(src, "r", encoding="utf-8", newline="") as f_in:
        rows = list(csv.DictReader(f_in, delimiter=";"))
        fieldnames = list(rows[0].keys()) if rows else []

    with open(dst, "w", encoding="utf-8-sig", newline="") as f_out:
        writer = csv.DictWriter(
            f_out,
            fieldnames=fieldnames,
            delimiter=";",
            quotechar='"',
            quoting=csv.QUOTE_MINIMAL,
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            out = {
                k: convertir_valeur(k, v, numeric_cols) for k, v in row.items()
            }
            writer.writerow(out)

    return dst, len(rows)


def main():
    # Ne pas supprimer le dossier (le .pbix peut être ouvert) : on écrase seulement les CSV
    os.makedirs(PATH_PBI, exist_ok=True)

    print("=" * 70)
    print("Export CSV pour Power BI")
    print("=" * 70)
    for nom in sorted(NUMERIC_COLS.keys()):
        chemin, n = exporter_table(nom)
        print(f"  OK  {nom:28} {n:4} lignes -> {chemin}")
    print()
    print(f"Dossier à importer dans Power BI :\n  {PATH_PBI}")
    print("=" * 70)


if __name__ == "__main__":
    main()
