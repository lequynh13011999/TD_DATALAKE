# Plan du rapport Power BI — TD DATALAKE

**Modèle** : constellation (2 faits + dimensions partagées)  
**Sources** : CSV `DATAVIZ/powerbi/`  
**Hiérarchie recommandée** : `Pays → Ville` (dim_localisation)

---

## Navigation globale (toutes les pages)

| Élément | Détail |
|---|---|
| Segmentations synchronisées | `secteur`, `pays`, éventuellement `taille` |
| Boutons / onglets | Vue d'ensemble · Offres · Entreprises & avis · Comparatif · Détail |
| Thème | `theme_td_datalake.json` |
| Règle | masquer les `id_*` ; titres explicites ; couleurs cohérentes |

---

## PAGE 1 — Vue d'ensemble (Executive dashboard)

**Objectif** : photo globale du datalake décisionnel en 5 secondes.

### KPI (cartes)
| Mesure | Intitulé affiché |
|---|---|
| `Nb Offres` | Offres LinkedIn |
| `Nb Entreprises` | Entreprises |
| `Nb Pages Avis` | Pages avis Glassdoor |
| `Note Moyenne Glassdoor` | Note moyenne |
| `Nb Villes` | Villes couvertes |
| `Nb Secteurs` | Secteurs |

### Visualisations
| Visual | Champs | Pourquoi |
|---|---|---|
| Barres horizontales Top 10 | `Nb Offres` × `ville` | concentration géographique |
| Donut | `Nb Offres` × `type_emploi` | structure du marché |
| Colonnes | `Note Moyenne Glassdoor` × `secteur` | qualité employeur par secteur |
| Carte info / texte | définition du périmètre | LinkedIn EMP + Glassdoor SOC/AVI |

### Filtres page
- `pays`, `secteur`

---

## PAGE 2 — Offres LinkedIn (recrutement)

**Objectif** : comprendre *où*, *quoi*, *à quel niveau* on recrute.

### KPI
- `Nb Offres`
- `Nb Entreprises` (filtrées via offres)
- `Top Ville Offres` (mesure texte)

### Visualisations
| Visual | Champs | Pourquoi |
|---|---|---|
| Treemap | `Nb Offres` × `niveau_hierarchique` | volume par séniorité |
| Barres Top 10 | `Nb Offres` × `fonction` | métiers demandés |
| Barres / colonnes | `Nb Offres` × `type_emploi` | CDI, temps plein… |
| Matrice | `ville` × `niveau_hierarchique` × `Nb Offres` | croisement geo × séniorité |
| Graphique hiérarchie | drill **Pays → Ville** | navigation géo |
| Table détail | libellé, entreprise, ville, type, niveau, fonction | granularité offre |

### Segmentations
- `ville`, `type_emploi`, `niveau_hierarchique`, `fonction`

---

## PAGE 3 — Entreprises & avis Glassdoor

**Objectif** : qualité perçue des employeurs + profil société.

### KPI
- `Note Moyenne Glassdoor`
- `Note Moyenne Premier Avis`
- `Nb Pages Avis`
- `Note vs Global` (écart à la moyenne)

### Visualisations
| Visual | Champs | Pourquoi |
|---|---|---|
| Barres | note moyenne × `secteur` | benchmark sectoriel |
| Barres / colonnes | note moyenne × `taille` | effet taille d'entreprise |
| Scatter | X = `nb_avis_page`, Y = `note_moyenne`, légende = `secteur` | volume d'avis vs note |
| Histogramme / barres groupées | répartition des notes (tranches) | forme de la distribution |
| Table classée | entreprise, secteur, taille, note moy., note 1er avis, siège | top / flop employeurs |
| Cartes conditionnelles | note < 3,5 / entre 3,5–4 / > 4 | lecture rapide qualité |

### Segmentations
- `secteur`, `taille`, `type_entreprise`

---

## PAGE 4 — Croisement Offres × Entreprises (constellation)

**Objectif** : valoriser le **modèle constellation** (2 faits liés via `dim_entreprise`).

### KPI
- Offres des entreprises notées
- Note moyenne des entreprises qui recrutent
- Écart note (entreprises avec offres vs sans)

### Visualisations
| Visual | Champs | Pourquoi |
|---|---|---|
| Barres doubles / combo | `Nb Offres` + `Note Moyenne` par `secteur` | lien recrutement ↔ réputation |
| Table croisée | entreprise \| nb offres \| note \| secteur \| taille | vue unifiée |
| Nuage | X = nb offres (agrégé), Y = note, taille bulle = taille effectif (si possible) | attractivité |
| Top N | entreprises avec le plus d'offres + leur note | priorisation |

### Point méthodologique (à mettre en encadré texte)
> Les offres (LinkedIn) et les avis (Glassdoor) sont reliés par la dimension partagée **Entreprise** — schéma en constellation.

---

## PAGE 5 — Exploration / Dictionnaire (annexe TD)

**Objectif** : page “livrable pédagogique” pour le correcteur.

### Contenu
| Bloc | Contenu |
|---|---|
| Schéma | rappel étoile/constellation (image ou forme) |
| Dictionnaire | dims + faits + indicateurs |
| Sources | Landing → Curated → Production/CSV |
| Hiérarchie | Pays → Ville |
| Filtres | liste des segmentations du rapport |
| Mesures DAX | Nb Offres, Note Moyenne, etc. |

---

## Ordre de développement recommandé

1. **Page 1** — KPI + 3 visuals majeurs  
2. **Page 2** — offres + hiérarchie géo + table  
3. **Page 3** — avis + scatter + tableau classé  
4. **Page 4** — croisement constellation (différenciant TD)  
5. **Page 5** — doc / annexe  

---

## Checklist qualité avant rendu

- [ ] Relations 4 liens OK (3 pour offres + 1 pour avis)
- [ ] Hiérarchie Pays → Ville créée
- [ ] Mesures DAX créées (fichier `mesures_dax.txt`)
- [ ] Thème appliqué
- [ ] `id_*` masqués
- [ ] Titres + unités sur chaque visual
- [ ] Segmentations synchronisées entre pages 1–4
- [ ] Fichier enregistré : `TD_DATALAKE_Reporting.pbix`
