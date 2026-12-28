# AI & Entry-Level Tech Market Observatory

**A Microsoft Fabric consulting deliverable** for new graduates navigating the Pre-AI vs Post-AI shift in the entry-level labor market.

Prepared in the frame of a 2026 Master d'Excellence in Data Science & AI (SDIA) graduate project. The observatory uses **17 official institutional sources only**. It does not scrape YouTube, AJ+, GitHub, or LinkedIn. Sharing the finished report on GitHub or LinkedIn happens manually, outside the pipeline.

Repository: [achrafS133/ai-entry-level-tech-market](https://github.com/achrafS133/ai-entry-level-tech-market)

---

## Executive brief

College is still a sound investment for the **median** U.S. graduate — New York Fed researchers put the 2024 return at **12.5 percent**, with a median bachelor’s wage near **$80,000** versus **$47,000** for high school only. That headline sits next to a harder junior market after large language models became widely available in late 2022.

Verified Post-AI evidence in this repo:

| Finding | Value | Source |
| --- | --- | --- |
| Most AI-exposed major decile: initial employment | **−5 percentage points** | Census CES-WP-26-56 (SRC03) |
| Same group: full-quarter initial earnings | **−13 percent** (about **−5 percent** after two years) | SRC03 |
| Texas public-university exposed majors: in-state job within a year | **−1.7 percentage points** | Dallas Fed, Sep 2026 (SRC04) |
| Korean youth jobs, Jun 2022–Jun 2026 | **−285,000** (**94 percent** in high AI-exposure industries) | Bank of Korea Issue Note 2026-19, nttId=11064434 (SRC06) |
| U.S. 4-year Computer & Information Science enrollment, preliminary Fall 2026 | **−12.4 percent** | NSCRC (SRC14) |
| Median return to college, 2024 | **12.5 percent** | NY Fed (SRC01) |
| Young U.S. graduate underemployment (public lede only) | **~43 percent** (age 22–27, Dec 2025) | Bloomberg citing NY Fed (SRC08) — full article pending |

**Consulting interpretation.** Aggregate unemployment can stay low (Anthropic/CPS: **4.0 percent**) while new graduates in exposed fields lose first jobs, wages, or occupational matching. That pattern matches older recession-scarring evidence (AEA 2012: about **9 percent** initial earnings loss fading over **10 years**). The observatory reports those published figures. It does not invent a single national “AI unemployment rate.”

Read the graduate narrative: [`docs/consulting_brief_graduates.md`](docs/consulting_brief_graduates.md).

---

## Architecture

![Fabric Medallion architecture](assets/architecture_fabric_ortho.png)

```mermaid
flowchart LR
  S[17 official institutional sources] --> DF[Fabric Data Factory / Dataflow Gen2]
  DF --> B[OneLake Bronze<br/>Files/bronze/sources/]
  B --> SV[PySpark Silver + silver_dq_audit]
  SV --> G[Gold star schema Delta + V-Order]
  G --> DL[Direct Lake semantic model]
  DL --> PBI[Power BI 4-page consulting report]
  subgraph gov [Microsoft Purview]
    L[Lineage]
    SL[Sensitivity labels]
    E[Promoted / Certified]
  end
  S -.-> L
  G -.-> L
  DL -.-> E
```

| Layer | Artifact |
| --- | --- |
| Bronze | `data/sources_17.csv`, `data/metrics_verified.csv` → OneLake `Files/bronze/sources/` |
| Silver | `notebooks/nb_bronze_to_silver_dq.py` |
| Gold | `notebooks/nb_silver_to_gold_star.py` (`dim_source`, `dim_date`, `dim_geography`, `dim_role_skill`, `fact_labor_market_metrics`) |
| Semantic | `semantic_model/sm_ai_labor_directlake.tmdl`, `semantic_model/dax_measures.dax` |
| Report | `powerbi/dashboard_wireframe_spec.md`, `powerbi/theme_observatory.json` |
| Governance | `docs/purview_governance.md` |

Workspace and lakehouse IDs stay parameterized as `<WORKSPACE_ID>` and `<GOLD_LAKEHOUSE_ID>` (`config/fabric.env.example`). No secrets in Git.

Full write-up: [`docs/architecture.md`](docs/architecture.md).

---

## Zero-fabrication rule

1. Every metric row has `source_id`, `metric_name`, `period_tag` (`Pre-AI` / `Post-AI`), `year`, `region`, `value`, `unit`, and `source_citation`.
2. Numbers are copied from published pages or official PDFs. Chart values that were not labeled in text were **not** inferred.
3. Paywalled or blocked sources are `PENDING_MANUAL_EXTRACT`. SRC16 has **no** metric rows. SRC08 and SRC17 keep only **public lede** figures, labeled `VERIFIED_PUBLIC_LEDE`.
4. Demo rows are `PLACEHOLDER_EXAMPLE` and are dropped before Gold.
5. YouTube, AJ+, GitHub, and LinkedIn are forbidden in the source registry and pipeline.

---

## The 17 sources

| ID | Family | Publisher | Status |
| --- | --- | --- | --- |
| SRC01 | Macro & labor | NY Fed — *Is College Still Worth It?* | EXTRACTED |
| SRC02 | Macro & labor | NY Fed — *When College Might Not Be Worth It* | EXTRACTED |
| SRC03 | Macro & labor | U.S. Census CES-WP-26-56 | EXTRACTED |
| SRC04 | Macro & labor | Dallas Fed, 22 Sep 2026 | EXTRACTED |
| SRC05 | Macro & labor | World Bank MENAAP digital & AI skills | EXTRACTED |
| SRC06 | Macro & labor | Bank of Korea Issue Note 2026-19 (`nttId=11064434`) | EXTRACTED from official Issue Note page (brief URL was empty) |
| SRC07 | AI & junior market | Anthropic Economic Index, Dec 2026 | EXTRACTED |
| SRC08 | AI & junior market | Bloomberg / Lightcast | PENDING_MANUAL_EXTRACT (public lede only) |
| SRC09 | AI & junior market | NBER w27052 | EXTRACTED |
| SRC10 | AI & junior market | AEJ Applied 2012, doi:10.1257/app.4.1.1 | EXTRACTED |
| SRC11 | AI & junior market | National Academies report 25284 ch. 4 | EXTRACTED |
| SRC12 | AI & junior market | Nobel Economic Sciences 2024 | EXTRACTED (popular-information figure) |
| SRC13 | Education & hiring | IBM Think | EXTRACTED |
| SRC14 | Education & hiring | NSCRC preliminary Fall 2026 | EXTRACTED (preliminary) |
| SRC15 | Education & hiring | Charter on IBM entry-level hiring | EXTRACTED |
| SRC16 | Education & hiring | New York Times, 10 Aug 2025 | PENDING_MANUAL_EXTRACT (no numbers guessed) |
| SRC17 | Education & hiring | Wall Street Journal | PENDING_MANUAL_EXTRACT (public deck only) |

---

## Power BI pages

1. **Executive Overview — Pre-AI vs. Post-AI Entry-Level Shift**
2. **Junior Demand & Underemployment by Role, Major & Region**
3. **Skills Resilience & Actionable Strategy for New Graduates**
4. **Data Quality, 17 Sources & Methodology Transparency**

Wireframe: [`powerbi/dashboard_wireframe_spec.md`](powerbi/dashboard_wireframe_spec.md).

---

## Fabric setup

1. Create a Fabric workspace and Bronze / Silver / Gold lakehouses.
2. Copy `config/fabric.env.example` and set `WORKSPACE_ID` and `GOLD_LAKEHOUSE_ID` (do not commit the filled file).
3. Land `data/sources_17.csv` and `data/metrics_verified.csv` in `Files/bronze/sources/` with Data Factory or Dataflow Gen2.
4. Run `notebooks/nb_bronze_to_silver_dq.py`, then `notebooks/nb_silver_to_gold_star.py` (V-Order on).
5. Bind `semantic_model/sm_ai_labor_directlake.tmdl` in Direct Lake mode and import `semantic_model/dax_measures.dax`.
6. Build the four report pages from the wireframe; apply `powerbi/theme_observatory.json`.
7. Complete [`docs/purview_governance.md`](docs/purview_governance.md) before Promoted/Certified endorsement.

Local validation (no Fabric required):

```bash
pip install ruff pytest
ruff check notebooks tests
pytest -q
```

---

## Period tags

- **Pre-AI:** published evidence through calendar year 2022, plus later papers that explicitly describe the pre-ChatGPT baseline.
- **Post-AI:** 2023 onward, including studies that date the break to November 2022. Source-specific ChatGPT timing stays in `notes` / citations.

---

## License and use

Cite each underlying institution when you reuse a number. This repository is a consulting compilation and pipeline, not a substitute for the original papers.
