-- TD DATALAKE — schéma Datawarehouse (modèle en étoile)
-- Base cible : td_datalake

CREATE SCHEMA IF NOT EXISTS dwh;

DROP TABLE IF EXISTS dwh.fait_avis_entreprise CASCADE;
DROP TABLE IF EXISTS dwh.fait_offre_emploi CASCADE;
DROP TABLE IF EXISTS dwh.dim_type_emploi CASCADE;
DROP TABLE IF EXISTS dwh.dim_localisation CASCADE;
DROP TABLE IF EXISTS dwh.dim_entreprise CASCADE;

CREATE TABLE dwh.dim_entreprise (
    id_entreprise     INTEGER PRIMARY KEY,
    nom_entreprise    TEXT,
    ville_siege       TEXT,
    taille            TEXT,
    secteur           TEXT,
    annee_fondation   TEXT,
    type_entreprise   TEXT,
    site_web          TEXT
);

CREATE TABLE dwh.dim_localisation (
    id_localisation   INTEGER PRIMARY KEY,
    ville             TEXT,
    pays              TEXT
);

CREATE TABLE dwh.dim_type_emploi (
    id_type_emploi        INTEGER PRIMARY KEY,
    type_emploi           TEXT,
    niveau_hierarchique   TEXT,
    fonction              TEXT
);

CREATE TABLE dwh.fait_offre_emploi (
    id_fait_offre     INTEGER PRIMARY KEY,
    id_objet_source   INTEGER,
    id_entreprise     INTEGER REFERENCES dwh.dim_entreprise (id_entreprise),
    id_localisation   INTEGER REFERENCES dwh.dim_localisation (id_localisation),
    id_type_emploi    INTEGER REFERENCES dwh.dim_type_emploi (id_type_emploi),
    libelle_emploi    TEXT,
    nb_offre          INTEGER
);

CREATE TABLE dwh.fait_avis_entreprise (
    id_fait_avis          INTEGER PRIMARY KEY,
    id_objet_source       INTEGER,
    id_entreprise         INTEGER REFERENCES dwh.dim_entreprise (id_entreprise),
    note_moyenne          DOUBLE PRECISION,
    nb_avis_page          INTEGER,
    note_premier_avis     DOUBLE PRECISION,
    auteur_premier_avis   TEXT
);

CREATE INDEX IF NOT EXISTS idx_fait_offre_ent ON dwh.fait_offre_emploi (id_entreprise);
CREATE INDEX IF NOT EXISTS idx_fait_offre_loc ON dwh.fait_offre_emploi (id_localisation);
CREATE INDEX IF NOT EXISTS idx_fait_offre_typ ON dwh.fait_offre_emploi (id_type_emploi);
CREATE INDEX IF NOT EXISTS idx_fait_avis_ent  ON dwh.fait_avis_entreprise (id_entreprise);
