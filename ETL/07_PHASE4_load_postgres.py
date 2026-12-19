# -*- coding: utf-8 -*-
"""
Phase 4 — Chargement du DWH CSV vers PostgreSQL
Lit les credentials depuis TD_DATALAKE/ETL/postgres.env
"""

import csv
import os
import sys

import psycopg2
from psycopg2.extras import execute_batch

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PATH_BDD = os.path.join(BASE_DIR, "DATALAKE", "3_PRODUCTION_ZONE", "BDD")
PATH_SQL = os.path.join(os.path.dirname(__file__), "sql", "01_schema_dwh.sql")
PATH_ENV = os.path.join(os.path.dirname(__file__), "postgres.env")

TABLES = [
    # ordre : dimensions avant faits (FK)
    (
        "dim_entreprise",
        "dim_entreprise.csv",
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
        {"id_entreprise": int},
    ),
    (
        "dim_localisation",
        "dim_localisation.csv",
        ["id_localisation", "ville", "pays"],
        {"id_localisation": int},
    ),
    (
        "dim_type_emploi",
        "dim_type_emploi.csv",
        ["id_type_emploi", "type_emploi", "niveau_hierarchique", "fonction"],
        {"id_type_emploi": int},
    ),
    (
        "fait_offre_emploi",
        "fait_offre_emploi.csv",
        [
            "id_fait_offre",
            "id_objet_source",
            "id_entreprise",
            "id_localisation",
            "id_type_emploi",
            "libelle_emploi",
            "nb_offre",
        ],
        {
            "id_fait_offre": int,
            "id_objet_source": int,
            "id_entreprise": int,
            "id_localisation": int,
            "id_type_emploi": int,
            "nb_offre": int,
        },
    ),
    (
        "fait_avis_entreprise",
        "fait_avis_entreprise.csv",
        [
            "id_fait_avis",
            "id_objet_source",
            "id_entreprise",
            "note_moyenne",
            "nb_avis_page",
            "note_premier_avis",
            "auteur_premier_avis",
        ],
        {
            "id_fait_avis": int,
            "id_objet_source": int,
            "id_entreprise": int,
            "note_moyenne": float,
            "nb_avis_page": int,
            "note_premier_avis": float,
        },
    ),
]


def charger_env(chemin):
    if not os.path.exists(chemin):
        raise FileNotFoundError(
            f"Fichier credentials manquant : {chemin}\n"
            "Copie postgres.env.example vers postgres.env et renseigne mot de passe."
        )
    cfg = {}
    with open(chemin, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip().strip('"').strip("'")
    requis = ["PGHOST", "PGPORT", "PGUSER", "PGPASSWORD", "PGDATABASE"]
    manquants = [k for k in requis if not cfg.get(k)]
    if manquants:
        raise ValueError(f"Clés manquantes dans postgres.env : {manquants}")
    return cfg


def cast_valeur(col, val, casts):
    if val is None or val == "" or val == "NULL" or val == "None":
        return None
    if col not in casts:
        return val
    try:
        return casts[col](val)
    except (TypeError, ValueError):
        return None


def lire_csv(chemin, colonnes, casts):
    with open(chemin, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        rows = []
        for row in reader:
            rows.append(tuple(cast_valeur(c, row.get(c), casts) for c in colonnes))
        return rows


def ensure_database(cfg):
    """Crée la base td_datalake si elle n'existe pas."""
    dbname = cfg["PGDATABASE"]
    conn = psycopg2.connect(
        host=cfg["PGHOST"],
        port=cfg["PGPORT"],
        user=cfg["PGUSER"],
        password=cfg["PGPASSWORD"],
        dbname="postgres",
    )
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (dbname,))
    if not cur.fetchone():
        cur.execute(f'CREATE DATABASE "{dbname}"')
        print(f"Base créée : {dbname}")
    else:
        print(f"Base existante : {dbname}")
    cur.close()
    conn.close()


def main():
    print("=" * 80)
    print("PHASE 4 — Chargement DWH CSV -> PostgreSQL")
    print("=" * 80)

    cfg = charger_env(PATH_ENV)
    ensure_database(cfg)

    conn = psycopg2.connect(
        host=cfg["PGHOST"],
        port=cfg["PGPORT"],
        user=cfg["PGUSER"],
        password=cfg["PGPASSWORD"],
        dbname=cfg["PGDATABASE"],
    )
    cur = conn.cursor()

    with open(PATH_SQL, "r", encoding="utf-8") as f:
        cur.execute(f.read())
    print("Schéma dwh appliqué.")

    for table, fichier, colonnes, casts in TABLES:
        chemin = os.path.join(PATH_BDD, fichier)
        if not os.path.exists(chemin):
            raise FileNotFoundError(
                f"CSV manquant : {chemin}\nLancez d'abord 04_PHASE4_etl_datalake_vers_dwh.py"
            )
        rows = lire_csv(chemin, colonnes, casts)
        placeholders = ", ".join(["%s"] * len(colonnes))
        cols_sql = ", ".join(colonnes)
        sql = f"INSERT INTO dwh.{table} ({cols_sql}) VALUES ({placeholders})"
        execute_batch(cur, sql, rows, page_size=200)
        print(f"  dwh.{table:22} : {len(rows):4} lignes")

    conn.commit()

    print()
    print("Contrôle COUNT(*) :")
    for table, *_ in TABLES:
        cur.execute(f"SELECT COUNT(*) FROM dwh.{table}")
        print(f"  {table:22} = {cur.fetchone()[0]}")

    cur.close()
    conn.close()
    print("=" * 80)
    print("Chargement PostgreSQL terminé.")
    print(
        f"Connexion Power BI : PostgreSQL // {cfg['PGHOST']}:{cfg['PGPORT']} / "
        f"base {cfg['PGDATABASE']} / schéma dwh"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        sys.exit(1)
