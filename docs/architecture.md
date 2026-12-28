# Architecture — Microsoft Fabric Medallion observatory

This repository is a consulting data product, not a social-media dashboard. Evidence enters the platform only from the 17 institutional sources in `data/sources_17.csv`. GitHub and LinkedIn are used only for manual sharing of the finished report. They are not ingestion sources and they do not appear in the pipeline or architecture diagram.

```text
17 official sources
        |
        v
Fabric Data Factory / Dataflow Gen2
        |
        v
OneLake Bronze  Files/bronze/sources/
        |
        v
PySpark Silver  notebooks/nb_bronze_to_silver_dq.py
  silver_sources, silver_metrics, silver_dq_audit
        |
        v
PySpark Gold    notebooks/nb_silver_to_gold_star.py
  dim_source, dim_date, dim_geography, dim_role_skill
  fact_labor_market_metrics   (Delta + V-Order)
        |
        v
Direct Lake semantic model
  semantic_model/sm_ai_labor_directlake.tmdl
  semantic_model/dax_measures.dax
        |
        v
Power BI 4-page consulting report
        |
        v
Microsoft Purview lineage, sensitivity labels, endorsement
```

See `assets/architecture_fabric_ortho.png`.

## 1. Ingestion (Bronze)

Land the two CSV files in OneLake:

- `Files/bronze/sources/sources_17.csv`
- `Files/bronze/sources/metrics_verified.csv`

Recommended pattern: a Dataflow Gen2 or Copy activity that reads the Git working copy of `data/` and writes Parquet/CSV into the Bronze lakehouse. Keep the source files immutable. Do not scrape YouTube, AJ+, GitHub, or LinkedIn.

## 2. Silver (PySpark + data quality)

`notebooks/nb_bronze_to_silver_dq.py` enforces:

- schema contract from `data/schema_contract.json`
- source_id in `SRC01`–`SRC17`
- period tags `Pre-AI` / `Post-AI`
- completeness of keys and citations
- year range 1970–2026
- percent-like units bounded at ±200
- referential integrity metric → source
- exclusion of `PLACEHOLDER_EXAMPLE` rows
- no guessed metrics for `PENDING_MANUAL_EXTRACT` sources except verified public ledes

Every check writes a row to `silver_dq_audit`. A FAIL status stops the Gold load in Fabric.

**Period rule.** Calendar years through 2022 are treated as Pre-AI. Years from 2023 are Post-AI. Several sources date the labor-market break to ChatGPT in late 2022; that source-specific timing is kept in `notes` and `source_citation` rather than invented as a third period tag.

## 3. Gold (star schema, Delta, V-Order)

`notebooks/nb_silver_to_gold_star.py` builds:

| Table | Grain | Role |
| --- | --- | --- |
| `dim_source` | one row per SRC01–SRC17 | publisher, family, extract status |
| `dim_date` | year | calendar Pre/Post-AI flag |
| `dim_geography` | published region | US, Texas, Korea, MENAAP, Canada, Global |
| `dim_role_skill` | published role, major, or skill | computer science, health, youth, etc. |
| `fact_labor_market_metrics` | one published metric | value, unit, citation, period_tag |

V-Order is enabled (`spark.sql.parquet.vorder.enabled` and Delta table property `delta.parquet.vorder.enabled`) so Direct Lake can scan Gold without an Import refresh.

## 4. Semantic layer (Direct Lake)

`semantic_model/sm_ai_labor_directlake.tmdl` points at:

```text
https://onelake.dfs.fabric.microsoft.com/<WORKSPACE_ID>/<GOLD_LAKEHOUSE_ID>
```

Copy `config/fabric.env.example` and substitute real GUIDs in Fabric. Do not commit secrets. Measures live in `semantic_model/dax_measures.dax`.

## 5. Analytics

The 4-page Power BI report is specified in `powerbi/dashboard_wireframe_spec.md`. Theme: `powerbi/theme_observatory.json`.

## 6. Governance

See `docs/purview_governance.md` for lineage, sensitivity labels, Promoted/Certified endorsement, and refresh SOP.

## What is excluded

- YouTube and AJ+
- GitHub or LinkedIn as pipeline sources
- Fabricated statistics or guessed paywalled numbers
- Mixing demo rows into Gold facts
