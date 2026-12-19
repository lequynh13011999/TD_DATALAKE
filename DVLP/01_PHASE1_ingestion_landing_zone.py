# -*- coding: utf-8 -*-
"""
Phase 1 - Ingestion SOURCE -> LANDING ZONE + métadonnées techniques
"""

from datetime import datetime
import os
import fnmatch
import csv
import shutil

# =============================================================================
# CONFIG - chemins relatifs à ce script (portable)
# =============================================================================
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PATH_SOURCE = os.path.join(BASE_DIR, "DATALAKE", "0_SOURCE_WEB")
PATH_LANDING = os.path.join(BASE_DIR, "DATALAKE", "1_LANDING_ZONE")
PATH_META = PATH_LANDING
FICHIER_META_TECH = os.path.join(PATH_META, "metadonnee_technique.csv")

# 3 familles de fichiers HTML du TD
TYPES_OBJETS = {
    "INFO-EMP": {
        "filtre": "*INFO-EMP*.html",
        "categorie": "INFO_EMPLOI",
        "cible": os.path.join(PATH_LANDING, "LINKEDIN", "EMP"),
        "source_site": "LINKEDIN",
    },
    "INFO-SOC": {
        "filtre": "*INFO-SOC*.html",
        "categorie": "INFO_SOCIETE",
        "cible": os.path.join(PATH_LANDING, "GLASSDOOR", "SOC"),
        "source_site": "GLASSDOOR",
    },
    "AVIS-SOC": {
        "filtre": "*AVIS-SOC*.html",
        "categorie": "AVIS_SOCIETE",
        "cible": os.path.join(PATH_LANDING, "GLASSDOOR", "AVI"),
        "source_site": "GLASSDOOR",
    },
}


# =============================================================================
# TRT01 - date/heure système (métadonnée technique)
# =============================================================================
def get_datetime():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# =============================================================================
# TRT02 - lister + filtrer les fichiers d'un répertoire
# =============================================================================
def lister_fichiers(repertoire, filtre):
    """Retourne la liste des noms de fichiers correspondant au filtre."""
    tous = os.listdir(repertoire)
    return [nom for nom in tous if fnmatch.fnmatch(nom, filtre)]


# =============================================================================
# Préparation dossiers
# =============================================================================
def preparer_dossiers():
    os.makedirs(PATH_META, exist_ok=True)
    for cfg in TYPES_OBJETS.values():
        os.makedirs(cfg["cible"], exist_ok=True)


# =============================================================================
# TRT03 + TRT05 - copier un fichier + préparer ses lignes de métadonnées
# =============================================================================
def ingerer_fichier(id_objet, nom_fichier, type_objet, cfg, date_ingestion):
    """
    1) Copie le HTML source vers la Landing Zone (sans altération)
    2) Retourne les lignes métadonnées techniques au format ID / COLONNE / VALEUR
    """
    path_source = os.path.join(PATH_SOURCE, nom_fichier)
    path_cible = os.path.join(cfg["cible"], nom_fichier)

    # Copie fidèle (identique byte à byte)
    shutil.copy2(path_source, path_cible)

    # Métadonnées techniques (Dublin Core / consignes TD)
    lignes = [
        [str(id_objet), "date_heure_de_recuperation", date_ingestion],
        [str(id_objet), "nom_du_fichier_source", nom_fichier],
        [str(id_objet), "provenance_du_fichier_source", PATH_SOURCE],
        [str(id_objet), "nom_du_fichier_cible", nom_fichier],
        [str(id_objet), "localisation_du_fichier_cible", cfg["cible"]],
        [str(id_objet), "path_name_file_source", path_source],
        [str(id_objet), "path_name_file_cible", path_cible],
        [str(id_objet), "type_du_fichier_source", "html"],
        [str(id_objet), "categorie_du_fichier_source", cfg["categorie"]],
        [str(id_objet), "type_objet_source", type_objet],
        [str(id_objet), "source_site", cfg["source_site"]],
        [str(id_objet), "statut_copie", "OK"],
    ]
    return lignes


# =============================================================================
# TRT04 - écriture du CSV métadonnées techniques
# =============================================================================
def ecrire_metadonnees(lignes):
    with open(FICHIER_META_TECH, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(
            f, delimiter=";", quotechar='"', quoting=csv.QUOTE_ALL, lineterminator="\n"
        )
        writer.writerows(lignes)


# =============================================================================
# PIPELINE Phase 1
# =============================================================================
def main():
    print("=" * 80)
    print("PHASE 1 - Ingestion SOURCE -> LANDING ZONE + métadonnées techniques")
    print("=" * 80)
    print(f"Base TD_DATALAKE : {BASE_DIR}")
    print(f"Source           : {PATH_SOURCE}")
    print(f"Métadonnées      : {FICHIER_META_TECH}")
    print()

    preparer_dossiers()
    date_ingestion = get_datetime()

    # En-tête CSV (une seule fois)
    lignes_meta = [["ID_OBJET", "COLONNE", "VALEUR"]]
    id_objet = 0
    compteurs = {}

    # Parcourir les 3 types (EMP, SOC, AVI)
    for type_objet, cfg in TYPES_OBJETS.items():
        fichiers = lister_fichiers(PATH_SOURCE, cfg["filtre"])
        fichiers.sort()
        compteurs[type_objet] = len(fichiers)

        print(f">>> {type_objet} : {len(fichiers)} fichier(s) -> {cfg['cible']}")

        for nom_fichier in fichiers:
            try:
                lignes = ingerer_fichier(
                    id_objet, nom_fichier, type_objet, cfg, date_ingestion
                )
                lignes_meta.extend(lignes)
                id_objet += 1
            except Exception as exc:
                # Cas d'erreur de copie : on historise l'échec sans planter tout le batch
                print(f"  ERREUR copie {nom_fichier} : {exc}")
                lignes_meta.append([str(id_objet), "statut_copie", f"KO:{exc}"])
                lignes_meta.append(
                    [str(id_objet), "nom_du_fichier_source", nom_fichier]
                )
                id_objet += 1

    ecrire_metadonnees(lignes_meta)

    print()
    print("-" * 80)
    print("RÉSUMÉ")
    for type_objet, n in compteurs.items():
        print(f"  {type_objet:12} : {n:4} fichiers copiés")
    print(f"  TOTAL objets  : {id_objet}")
    print(f"  Lignes CSV    : {len(lignes_meta) - 1} (+ 1 en-tête)")
    print(f"  Fichier meta  : {FICHIER_META_TECH}")
    print("=" * 80)
    print("Phase 1 terminée.")


if __name__ == "__main__":
    main()
