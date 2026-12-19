# -*- coding: utf-8 -*-
"""
Phase 4 - Dataviz / reporting à partir du DWH CSV (modèle en étoile)
Génère des graphiques PNG + un rapport HTML dans DATAVIZ/output/
"""

import csv
import os
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PATH_BDD = os.path.join(BASE_DIR, "DATALAKE", "3_PRODUCTION_ZONE", "BDD")
PATH_OUT = os.path.join(os.path.dirname(__file__), "output")


def lire_csv(nom):
    chemin = os.path.join(PATH_BDD, nom)
    with open(chemin, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def top_n(counter_dict, n=10):
    return sorted(counter_dict.items(), key=lambda x: x[1], reverse=True)[:n]


def save_barh(labels, values, title, filename, xlabel="Nombre"):
    fig, ax = plt.subplots(figsize=(10, 5.5))
    y = range(len(labels))
    ax.barh(y, values, color="#2c6e8a")
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    fig.tight_layout()
    out = os.path.join(PATH_OUT, filename)
    fig.savefig(out, dpi=120)
    plt.close(fig)
    return filename


def main():
    print("=" * 80)
    print("PHASE 4 - Dataviz reporting")
    print("=" * 80)

    os.makedirs(PATH_OUT, exist_ok=True)

    offres = lire_csv("fait_offre_emploi.csv")
    avis = lire_csv("fait_avis_entreprise.csv")
    dim_ent = {r["id_entreprise"]: r for r in lire_csv("dim_entreprise.csv")}
    dim_loc = {r["id_localisation"]: r for r in lire_csv("dim_localisation.csv")}
    dim_type = {r["id_type_emploi"]: r for r in lire_csv("dim_type_emploi.csv")}

    # --- agrégations ---
    offres_par_ville = defaultdict(int)
    offres_par_niveau = defaultdict(int)
    offres_par_type = defaultdict(int)
    for f in offres:
        ville = dim_loc.get(f["id_localisation"], {}).get("ville", "NULL")
        typ = dim_type.get(f["id_type_emploi"], {})
        offres_par_ville[ville] += int(f["nb_offre"])
        offres_par_niveau[typ.get("niveau_hierarchique", "NULL")] += int(f["nb_offre"])
        offres_par_type[typ.get("type_emploi", "NULL")] += int(f["nb_offre"])

    note_par_secteur = defaultdict(list)
    for f in avis:
        ent = dim_ent.get(f["id_entreprise"], {})
        secteur = ent.get("secteur", "NULL") or "NULL"
        try:
            note = float(f["note_moyenne"]) if f["note_moyenne"] not in ("", "None", None) else None
        except ValueError:
            note = None
        if note is not None:
            note_par_secteur[secteur].append(note)

    moy_secteur = {
        s: sum(vals) / len(vals) for s, vals in note_par_secteur.items() if vals
    }

    # --- graphiques ---
    images = []

    top_villes = top_n(offres_par_ville, 10)
    images.append(
        save_barh(
            [x[0] for x in top_villes],
            [x[1] for x in top_villes],
            "Top 10 villes - nombre d'offres LinkedIn",
            "01_offres_par_ville.png",
        )
    )

    top_niveaux = top_n(offres_par_niveau, 8)
    images.append(
        save_barh(
            [x[0] for x in top_niveaux],
            [x[1] for x in top_niveaux],
            "Offres par niveau hiérarchique",
            "02_offres_par_niveau.png",
        )
    )

    top_types = top_n(offres_par_type, 8)
    images.append(
        save_barh(
            [x[0] for x in top_types],
            [x[1] for x in top_types],
            "Offres par type d'emploi",
            "03_offres_par_type.png",
        )
    )

    top_secteurs = sorted(moy_secteur.items(), key=lambda x: x[1], reverse=True)[:10]
    images.append(
        save_barh(
            [x[0] for x in top_secteurs],
            [round(x[1], 2) for x in top_secteurs],
            "Note moyenne Glassdoor par secteur (top 10)",
            "04_note_moyenne_par_secteur.png",
            xlabel="Note moyenne",
        )
    )

    # --- rapport HTML ---
    nb_offres = len(offres)
    nb_avis = len(avis)
    nb_ent = len(dim_ent)
    note_globale = []
    for f in avis:
        try:
            if f["note_moyenne"] not in ("", "None", None):
                note_globale.append(float(f["note_moyenne"]))
        except ValueError:
            pass
    note_moy = round(sum(note_globale) / len(note_globale), 2) if note_globale else "N/A"

    blocs_img = "\n".join(
        f'<section><h2>{img.replace("_", " ").replace(".png", "")}</h2>'
        f'<img src="{img}" alt="{img}"/></section>'
        for img in images
    )

    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8"/>
  <title>TD DATALAKE - Reporting BI</title>
  <style>
    body {{ font-family: Georgia, serif; margin: 2rem; background: #f7f4ef; color: #1f2a30; }}
    h1 {{ color: #16384a; }}
    .kpi {{ display: flex; gap: 1rem; flex-wrap: wrap; margin: 1.5rem 0; }}
    .kpi div {{ background: #fff; border: 1px solid #d7d0c4; padding: 1rem 1.4rem; min-width: 140px; }}
    .kpi strong {{ display: block; font-size: 1.6rem; color: #2c6e8a; }}
    img {{ max-width: 100%; border: 1px solid #d7d0c4; background: #fff; }}
    section {{ margin: 2rem 0; }}
  </style>
</head>
<body>
  <h1>Reporting BI - Offres LinkedIn & Avis Glassdoor</h1>
  <p>Source : Datawarehouse CSV (Phase 4) alimenté depuis le Datalake Curated Zone.</p>
  <div class="kpi">
    <div><strong>{nb_offres}</strong>offres d'emploi</div>
    <div><strong>{nb_avis}</strong>pages d'avis</div>
    <div><strong>{nb_ent}</strong>entreprises</div>
    <div><strong>{note_moy}</strong>note moyenne globale</div>
  </div>
  {blocs_img}
</body>
</html>
"""
    rapport = os.path.join(PATH_OUT, "rapport_bi.html")
    with open(rapport, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Graphiques : {PATH_OUT}")
    for img in images:
        print(f"  - {img}")
    print(f"Rapport    : {rapport}")
    print("=" * 80)
    print("Dataviz Phase 4 terminée.")


if __name__ == "__main__":
    main()
