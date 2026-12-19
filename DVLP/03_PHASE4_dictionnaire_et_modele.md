# Phase 4 - Dictionnaire de données & modèle décisionnel

## Objectif dataviz
Analyser les offres d'emploi LinkedIn et les entreprises Glassdoor (profil + avis) :
nombre d'offres par ville / type / niveau, note moyenne des entreprises par secteur, répartition des tailles.

## Modèle en étoile

```
                    ┌─────────────────┐
                    │ dim_localisation│
                    └────────▲────────┘
                             │
┌─────────────────┐   ┌──────┴──────────┐   ┌─────────────────┐
│ dim_entreprise  │◄──┤ fait_offre_emploi│──►│ dim_type_emploi │
└────────▲────────┘   └─────────────────┘   └─────────────────┘
         │
         │            ┌──────────────────┐
         └────────────┤ fait_avis_entreprise│
                      └──────────────────┘
```

## Dictionnaire

### dim_entreprise
| Attribut | Type | Description | Source |
|---|---|---|---|
| id_entreprise | int PK | Clé surrogate | ETL |
| nom_entreprise | string | Nom normalisé | SOC / EMP / AVI |
| ville_siege | string | Siège social | SOC |
| taille | string | Tranche d'effectifs | SOC |
| secteur | string | Secteur d'activité | SOC |
| annee_fondation | string | Année de création | SOC |
| type_entreprise | string | Forme / statut | SOC |
| site_web | string | URL | SOC |

### dim_localisation
| Attribut | Type | Description | Source |
|---|---|---|---|
| id_localisation | int PK | Clé surrogate | ETL |
| ville | string | Ville / zone de l'offre | EMP.ville_emploi |
| pays | string | Déduit du libellé | ETL |

### dim_type_emploi
| Attribut | Type | Description | Source |
|---|---|---|---|
| id_type_emploi | int PK | Clé surrogate | ETL |
| type_emploi | string | CDI, temps plein… | EMP |
| niveau_hierarchique | string | Junior, confirmé… | EMP |
| fonction | string | Famille de métier | EMP |

### fait_offre_emploi
| Attribut | Type | Description |
|---|---|---|
| id_fait_offre | int PK | Clé du fait |
| id_objet_source | int | Lien datalake (meta) |
| id_entreprise | int FK | → dim_entreprise |
| id_localisation | int FK | → dim_localisation |
| id_type_emploi | int FK | → dim_type_emploi |
| libelle_emploi | string | Titre de l'offre |
| nb_offre | int | Indicateur (=1) |

### fait_avis_entreprise
| Attribut | Type | Description |
|---|---|---|
| id_fait_avis | int PK | Clé du fait |
| id_objet_source | int | Lien datalake |
| id_entreprise | int FK | → dim_entreprise |
| note_moyenne | float | Indicateur Glassdoor |
| nb_avis_page | int | Nb avis sur la page |
| note_premier_avis | float | Note du 1er avis |
| auteur_premier_avis | string | Profil auteur |

## Stockage
CSV dans `DATALAKE/3_PRODUCTION_ZONE/BDD/` 
