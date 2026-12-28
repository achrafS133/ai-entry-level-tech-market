# Microsoft Purview governance checklist

Use this list before endorsing the observatory for graduate advising. The product is evidence from 17 institutions, not a forecast engine.

## 1. Lineage

Register these assets in Microsoft Purview (or Fabric OneLake catalog with Purview):

| Asset | Type | Upstream | Downstream |
| --- | --- | --- | --- |
| `data/sources_17.csv` | Bronze file | 17 official URLs | `silver_sources` |
| `data/metrics_verified.csv` | Bronze file | published source text | `silver_metrics` |
| `notebooks/nb_bronze_to_silver_dq.py` | process | Bronze files | `silver_*`, `silver_dq_audit` |
| `notebooks/nb_silver_to_gold_star.py` | process | Silver tables | Gold star schema |
| `fact_labor_market_metrics` | Gold table | Silver metrics | Direct Lake model |
| `sm_ai_labor_directlake` | semantic model | Gold lakehouse | Power BI report |

Expected lineage path:

```text
institutional URL → Bronze CSV → Silver Delta → Gold Delta (V-Order) → Direct Lake → Power BI
```

Do not register GitHub or LinkedIn as data sources. They are distribution channels only.

## 2. Sensitivity labels

| Asset | Recommended label | Reason |
| --- | --- | --- |
| Source registry and verified metrics | Public / General | Published institutional numbers with citations |
| `silver_dq_audit` | Internal | Operational quality log |
| Fabric workspace IDs in `config/fabric.env` | Confidential | Environment identifiers |
| Power BI report | Public / General after Certified endorsement | Consulting deliverable |

No PII is ingested. If a future extract includes person-level records, stop the pipeline and apply Restricted.

## 3. Endorsement

**Promoted** (data owner) when:

- [ ] All 17 `source_id` values exist in `data/sources_17.csv`
- [ ] Every Gold fact has a non-empty `source_citation`
- [ ] `silver_dq_audit` has no FAIL rows for the latest run
- [ ] Placeholder rows are absent from Gold
- [ ] Paywalled sources are `PENDING_MANUAL_EXTRACT` rather than guessed

**Certified** (governance steward) when:

- [ ] Purview lineage matches the Medallion diagram
- [ ] Sensitivity labels applied
- [ ] Direct Lake IDs are parameterized (`<WORKSPACE_ID>`, `<GOLD_LAKEHOUSE_ID>`)
- [ ] Page 4 of the Power BI report shows pending sources (SRC08 remaining body, SRC16, SRC17 remaining body)
- [ ] README zero-fabrication statement is current

## 4. Refresh SOP

1. Re-read each source URL listed in `data/sources_17.csv`.
2. Add new rows to `data/metrics_verified.csv` only with a citation. Never fill gaps.
3. If a source is still paywalled, keep `PENDING_MANUAL_EXTRACT`.
4. Run Bronze land → Silver notebook → Gold notebook.
5. Confirm `silver_dq_audit` all PASS.
6. Open the Direct Lake model (no Import refresh required if V-Order Gold is current).
7. Review Page 4 coverage cards.
8. Re-certify only if checks still pass.

Cadence: quarterly, or within 10 business days of a material update from NY Fed, Census, Dallas Fed, Anthropic, NSCRC, or Bank of Korea.

## 5. Access

Grant report viewers Read on the Gold lakehouse and the semantic model. Keep notebook and pipeline edit rights with the data owner. Workspace admins rotate any Fabric service principals outside Git.
