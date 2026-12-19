# -*- coding: utf-8 -*-
"""
Phase 2 - Extraction des métadonnées descriptives
Landing Zone -> Curated Zone (metadonnee_descriptive.csv)

Lit metadonnee_technique.csv pour connaître chaque objet HTML cible,
parse le HTML (BeautifulSoup), extrait les champs descriptifs.
"""

from datetime import datetime
import csv
import os
import re
from collections import defaultdict

from bs4 import BeautifulSoup

# =============================================================================
# CONFIG
# =============================================================================
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PATH_META = os.path.join(BASE_DIR, "DATALAKE", "2_CURATED_ZONE", "METADONNEES")
FICHIER_META_TECH = os.path.join(
    BASE_DIR,
    "DATALAKE",
    "1_LANDING_ZONE",
    "metadonnee_technique.csv"
)
FICHIER_META_DESC = os.path.join(PATH_META, "metadonnee_descriptive.csv")


def get_datetime():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def nettoyer(valeur):
    """Normalise une valeur textuelle pour le CSV."""
    if valeur is None:
        return "NULL"
    texte = str(valeur).replace("\xa0", " ").strip()
    texte = re.sub(r"\s+", " ", texte)
    return texte if texte else "NULL"


def safe_text(element):
    if element is None:
        return "NULL"
    return nettoyer(element.get_text(" ", strip=True) if hasattr(element, "get_text") else element)


# =============================================================================
# LECTURE métadonnées techniques -> index par objet
# =============================================================================
def charger_objets_depuis_meta_technique(chemin_csv):
    """
    Transforme le CSV technique (ID/COLONNE/VALEUR) en dict :
      { id_objet: {colonne: valeur, ...}, ... }
    """
    objets = defaultdict(dict)
    with open(chemin_csv, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for row in reader:
            oid = row["ID_OBJET"]
            objets[oid][row["COLONNE"]] = row["VALEUR"]
    return objets


# =============================================================================
# PARSERS HTML - Glassdoor SOCIÉTÉ
# =============================================================================
def extraire_nom_entreprise_SOC(soup):
    h1 = soup.find("h1", class_=re.compile("tightAll"))
    if h1 and h1.get("data-company"):
        return nettoyer(h1["data-company"])
    if h1:
        return safe_text(h1)
    return "NULL"


def _info_entity_map(soup):
    """Map label -> valeur depuis les blocs infoEntity."""
    mapping = {}
    for bloc in soup.find_all("div", class_="infoEntity"):
        label = bloc.find("label")
        span = bloc.find("span")
        if label and span:
            mapping[nettoyer(label.get_text()).lower()] = safe_text(span)
    return mapping


def extraire_ville_entreprise_SOC(soup):
    m = _info_entity_map(soup)
    for cle in ("siège social", "siege social", "headquarters"):
        if cle in m:
            return m[cle]
    return "NULL"


def extraire_taille_entreprise_SOC(soup):
    m = _info_entity_map(soup)
    return m.get("taille", "NULL")


# --- champs perso (≥2 exigés par le TD) ---
def extraire_secteur_entreprise_SOC(soup):
    m = _info_entity_map(soup)
    return m.get("secteur", "NULL")


def extraire_annee_fondation_SOC(soup):
    m = _info_entity_map(soup)
    return m.get("fondé en", m.get("fonde en", "NULL"))


def extraire_type_entreprise_SOC(soup):
    m = _info_entity_map(soup)
    return m.get("type", "NULL")


def extraire_site_web_SOC(soup):
    m = _info_entity_map(soup)
    return m.get("site web", "NULL")


# =============================================================================
# PARSERS HTML - Glassdoor AVIS
# =============================================================================
def extraire_nom_entreprise_AVI(soup):
    bloc = soup.find("div", class_="header cell info")
    if bloc:
        noeud = bloc.find(attrs={"data-company": True})
        if noeud and noeud.get("data-company"):
            return nettoyer(noeud["data-company"])
        return safe_text(bloc)
    h1 = soup.find("h1")
    return safe_text(h1)


def extraire_note_moy_entreprise_AVI(soup):
    noeud = soup.select_one(
        "div.v2__EIReviewsRatingsStylesV2__ratingNum.v2__EIReviewsRatingsStylesV2__large"
    )
    if noeud:
        return safe_text(noeud)
    # fallback
    star = soup.select_one("span.value-title[title]")
    if star:
        return nettoyer(star.get("title"))
    return "NULL"


def extraire_nb_avis_page_AVI(soup):
    """Champ perso : nombre d'avis présents sur la page."""
    return str(len(soup.find_all("li", class_="empReview")))


def extraire_premier_avis_AVI(soup):

    reviews = soup.find_all("li", class_="empReview")

    if not reviews:
        return {
            "premier_avis_auteur": "NULL",
            "premier_avis_note": "NULL",
            "premier_avis_extrait": "NULL",
            "premier_avis_avantages": "NULL",
            "premier_avis_inconvenients": "NULL",
        }

    r = BeautifulSoup(str(reviews[0]), "lxml")

    auteur = r.select_one("span.authorJobTitle")
    note = r.select_one("span.value-title[title]")
    extrait = r.select_one("p.mainText")

    avantages = "NULL"
    inconvenients = "NULL"

    # Recherche par intitule
    for titre in r.find_all("p"):

        libelle = titre.get_text(strip=True).lower()

        if libelle in ("avantages", "pros"):
            contenu = titre.find_next_sibling()

            if contenu:
                avantages = safe_text(contenu)

        elif libelle in ("inconvénients", "cons"):
            contenu = titre.find_next_sibling()

            if contenu:
                inconvenients = safe_text(contenu)

    return {
        "premier_avis_auteur": safe_text(auteur),
        "premier_avis_note": nettoyer(note.get("title")) if note else "NULL",
        "premier_avis_extrait": safe_text(extrait),
        "premier_avis_avantages": avantages,
        "premier_avis_inconvenients": inconvenients,
    }

# =============================================================================
# PARSERS HTML - LinkedIn EMPLOI
# =============================================================================
def extraire_libelle_emploi_EMP(soup):
    noeud = soup.select_one("h1.topcard__title")
    return safe_text(noeud)


def extraire_nom_entreprise_EMP(soup):
    noeud = soup.select_one("span.topcard__flavor a.topcard__org-name-link")
    if noeud:
        return safe_text(noeud)
    noeuds = soup.select("span.topcard__flavor")
    return safe_text(noeuds[0]) if noeuds else "NULL"


def extraire_ville_emploi_EMP(soup):
    noeud = soup.select_one("span.topcard__flavor.topcard__flavor--bullet")
    return safe_text(noeud)


def extraire_texte_emploi_EMP(soup):
    noeud = soup.select_one("div.description__text")
    texte = safe_text(noeud)
    # tronquer pour garder un CSV raisonnable
    if texte != "NULL" and len(texte) > 500:
        return texte[:500] + "..."
    return texte


def _criteres_emploi(soup):
    """Map critère LinkedIn -> valeur."""
    mapping = {}
    for item in soup.select("li.job-criteria__item"):
        h3 = item.find("h3")
        spans = item.select("span.job-criteria__text")
        if h3 and spans:
            mapping[nettoyer(h3.get_text()).lower()] = safe_text(spans[0])
    return mapping


# --- champs perso (≥2 exigés) ---
def extraire_type_emploi_EMP(soup):
    m = _criteres_emploi(soup)
    for cle in ("type d’emploi", "type d'emploi", "type d emploi", "employment type"):
        if cle in m:
            return m[cle]
    # recherche souple
    for cle, val in m.items():
        if "emploi" in cle or "employment" in cle:
            return val
    return "NULL"


def extraire_niveau_hierarchique_EMP(soup):
    m = _criteres_emploi(soup)
    for cle in ("niveau hiérarchique", "niveau hierarchique", "seniority level"):
        if cle in m:
            return m[cle]
    for cle, val in m.items():
        if "hiérarch" in cle or "hierarch" in cle or "seniority" in cle:
            return val
    return "NULL"


def extraire_fonction_EMP(soup):
    m = _criteres_emploi(soup)
    for cle, val in m.items():
        if "fonction" in cle or "function" in cle:
            return val
    return "NULL"


# =============================================================================
# EXTRACTION selon type d'objet
# =============================================================================
def extraire_descriptif(soup, type_objet):
    """Retourne un dict {colonne: valeur} selon le type source."""
    champs = {"date_extraction": get_datetime()}

    if type_objet == "INFO-SOC":
        champs.update(
            {
                "nom_entreprise": extraire_nom_entreprise_SOC(soup),
                "ville_entreprise": extraire_ville_entreprise_SOC(soup),
                "taille_entreprise": extraire_taille_entreprise_SOC(soup),
                "secteur_entreprise": extraire_secteur_entreprise_SOC(soup),  # perso
                "annee_fondation": extraire_annee_fondation_SOC(soup),  # perso
                "type_entreprise": extraire_type_entreprise_SOC(soup),
                "site_web": extraire_site_web_SOC(soup),
            }
        )
    elif type_objet == "AVIS-SOC":
        champs.update(
            {
                "nom_entreprise": extraire_nom_entreprise_AVI(soup),
                "note_moyenne_entreprise": extraire_note_moy_entreprise_AVI(soup),
                "nb_avis_sur_page": extraire_nb_avis_page_AVI(soup),  # perso
            }
        )
        champs.update(extraire_premier_avis_AVI(soup))  # perso (plusieurs champs)
    elif type_objet == "INFO-EMP":
        champs.update(
            {
                "libelle_emploi": extraire_libelle_emploi_EMP(soup),
                "nom_entreprise": extraire_nom_entreprise_EMP(soup),
                "ville_emploi": extraire_ville_emploi_EMP(soup),
                "texte_offre": extraire_texte_emploi_EMP(soup),
                "type_emploi": extraire_type_emploi_EMP(soup),  # perso
                "niveau_hierarchique": extraire_niveau_hierarchique_EMP(soup),  # perso
                "fonction": extraire_fonction_EMP(soup),
            }
        )
    else:
        champs["erreur"] = f"type_objet inconnu: {type_objet}"

    return champs


def ouvrir_html(chemin):
    with open(chemin, "r", encoding="utf-8", errors="ignore") as f:
        return BeautifulSoup(f.read(), "lxml")


# =============================================================================
# PIPELINE
# =============================================================================
def main():
    print("=" * 80)
    print("PHASE 2 - Extraction métadonnées descriptives (Landing -> Curated)")
    print("=" * 80)

    if not os.path.exists(FICHIER_META_TECH):
        raise FileNotFoundError(
            f"Métadonnées techniques introuvables : {FICHIER_META_TECH}\n"
            "Exécutez d'abord 01_PHASE1_ingestion_landing_zone.py"
        )

    os.makedirs(PATH_META, exist_ok=True)
    objets = charger_objets_depuis_meta_technique(FICHIER_META_TECH)
    print(f"Objets lus depuis meta technique : {len(objets)}")

    lignes = [["ID_OBJET", "COLONNE", "VALEUR"]]
    ok = ko = 0
    stats = defaultdict(int)

    # Tri numérique des IDs
    for oid in sorted(objets.keys(), key=lambda x: int(x)):
        meta = objets[oid]
        type_objet = meta.get("type_objet_source", "")
        path_cible = meta.get("path_name_file_cible") or os.path.join(
            meta.get("localisation_du_fichier_cible", ""),
            meta.get("nom_du_fichier_cible", ""),
        )

        stats[type_objet] += 1

        try:
            if not path_cible or not os.path.exists(path_cible):
                raise FileNotFoundError(f"fichier cible absent: {path_cible}")

            soup = ouvrir_html(path_cible)
            champs = extraire_descriptif(soup, type_objet)
            champs["type_objet_source"] = type_objet
            champs["fichier_source_landing"] = path_cible

            for colonne, valeur in champs.items():
                lignes.append([oid, colonne, valeur])
            ok += 1

            if ok % 100 == 0:
                print(f"  ... {ok} objets traités")

        except Exception as exc:
            ko += 1
            lignes.append([oid, "statut_extraction", f"KO:{exc}"])
            lignes.append([oid, "type_objet_source", type_objet])

    with open(FICHIER_META_DESC, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(
            f, delimiter=";", quotechar='"', quoting=csv.QUOTE_ALL, lineterminator="\n"
        )
        writer.writerows(lignes)

    print()
    print("-" * 80)
    print("RÉSUMÉ")
    for t, n in sorted(stats.items()):
        print(f"  {t:12} : {n:4}")
    print(f"  OK           : {ok}")
    print(f"  KO           : {ko}")
    print(f"  Lignes CSV   : {len(lignes) - 1} (+ 1 en-tête)")
    print(f"  Fichier      : {FICHIER_META_DESC}")
    print("=" * 80)
    print("Phase 2 terminée.")


if __name__ == "__main__":
    main()
