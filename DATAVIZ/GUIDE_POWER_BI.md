# Guide Power BI — TD DATALAKE

## 0. Charger d'abord dans PostgreSQL (recommandé)

```powershell
# Créer TD_DATALAKE\ETL\postgres.env (voir postgres.env.example)
python TD_DATALAKE\ETL\04_PHASE4_etl_datalake_vers_dwh.py
python TD_DATALAKE\ETL\07_PHASE4_load_postgres.py
```

- Base : `td_datalake`
- Schéma : `dwh`
- Tables : `dim_entreprise`, `dim_localisation`, `dim_type_emploi`, `fait_offre_emploi`, `fait_avis_entreprise`

### Connexion Power BI → PostgreSQL
1. **Obtenir des données** → **PostgreSQL**
2. Serveur : `localhost` — Base de données : `td_datalake`
3. Mode : Import
4. Sélectionner les tables du schéma **`dwh`**
5. Créer les relations (section 3)

---

## 1. Variante CSV (sans Postgres)

```powershell
python TD_DATALAKE\ETL\04_PHASE4_etl_datalake_vers_dwh.py
python TD_DATALAKE\DATAVIZ\06_export_csv_pour_powerbi.py
```

Dossier : `TD_DATALAKE\DATAVIZ\powerbi\`

---

## 2. Relations (vue Modèle)

| De (fait) | Colonne | Vers (dim) | Colonne |
|---|---|---|---|
| fait_offre_emploi | id_entreprise | dim_entreprise | id_entreprise |
| fait_offre_emploi | id_localisation | dim_localisation | id_localisation |
| fait_offre_emploi | id_type_emploi | dim_type_emploi | id_type_emploi |
| fait_avis_entreprise | id_entreprise | dim_entreprise | id_entreprise |

Cardinalité : **Plusieurs → 1**, filtre **unique**.

---

## 3. Mesures DAX

Voir `mesures_dax.txt` :
- `Nb Offres`
- `Nb Entreprises`
- `Nb Pages Avis`
- `Note Moyenne Glassdoor`

---

## 4. Pages suggérées

1. **KPI** — cartes des mesures  
2. **Offres** — barres ville / niveau / type  
3. **Avis** — note par secteur + tableau entreprises  

Enregistrer : `TD_DATALAKE\DATAVIZ\TD_DATALAKE_Reporting.pbix`
