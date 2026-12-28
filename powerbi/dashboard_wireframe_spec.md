# Power BI dashboard wireframe — AI & Entry-Level Tech Market Observatory

Consulting report for new graduates. Every visual must bind to Direct Lake measures and display the source citation. Do not plot `PLACEHOLDER_EXAMPLE` rows. Pending sources appear on Page 4 as coverage gaps, never as invented values.

Theme: `powerbi/theme_observatory.json`  
Semantic model: `semantic_model/sm_ai_labor_directlake.tmdl`  
Slicers on every page: `period_tag`, `region`, `family`, `source_id`, `role_or_skill`.

## Page 1 — Executive Overview: Pre-AI vs. Post-AI Entry-Level Shift

**Purpose.** Give a graduate or hiring manager the verified shift in one screen.

| Zone | Visual | Fields / measures | Consulting takeaway |
| --- | --- | --- | --- |
| KPI strip | Cards | College Return Median; Census Top-Decile Initial Employment (pp); Graduate Underemployment Public Lede; NSCRC 4-Yr CIS Enrollment Change (%) | College can still pay for the median graduate (NY Fed 12.5% in 2024) while AI-exposed junior outcomes weakened after ChatGPT. |
| Left | Clustered column | Pre-AI Value vs Post-AI Value by selected metric family | Compare only metrics that share a unit. |
| Right | Line | Metric YoY where a source published more than one year | Do not interpolate missing years. |
| Bottom | Table | metric_name, value, unit, period_tag, source_id, source_citation | Citation is mandatory. |

**Talk track.** The observatory does not claim a single national “AI unemployment rate.” It shows published institutional findings side by side, with Pre-AI recession scarring (AEA 2012; NBER 2020) as the baseline for interpreting Post-AI graduate losses.

## Page 2 — Junior Demand & Underemployment by Role, Major & Region

**Purpose.** Show where junior demand and underemployment concentrated.

| Zone | Visual | Fields / measures | Consulting takeaway |
| --- | --- | --- | --- |
| Map / bar | Bar | region vs selected junior-demand metric | US, Texas, Korea, MENAAP, Canada, and Global are separate evidence bases. |
| Matrix | Matrix | role_or_skill × metric_name × value | Computer science / computing majors and high-AI-exposure industries carry the published Post-AI declines. |
| Callout | Card | SRC03 −5 pp initial employment; SRC04 −1.7 pp Texas employment; SRC06 −285,000 Korean youth jobs | These are source-specific estimates, not a pooled causal effect. |
| Table | Table | SRC08 public lede: ~43% underemployment for US graduates age 22–27 as of December 2025 | Full Bloomberg text remains `PENDING_MANUAL_EXTRACT`. |

**Talk track.** Dallas Fed and Census both find weaker outcomes for more AI-exposed majors after late 2022. Bank of Korea finds youth employment losses concentrated in high-exposure industries. Anthropic finds little change in aggregate unemployment by exposure, which can coexist with weaker first-job outcomes for new graduates.

## Page 3 — Skills Resilience & Actionable Strategy for New Graduates

**Purpose.** Translate verified findings into graduate actions without inventing labor-market odds.

| Zone | Visual | Fields / measures | Consulting takeaway |
| --- | --- | --- | --- |
| Enrollment | Clustered bar | SRC14 CIS vs Health enrollment changes, Fall 2026 preliminary | Computing enrollment is falling; health majors are rising. |
| Skills gap | Bar | SRC05 employer difficulty finding digital talent (Lebanon 77%, Egypt 71%, Saudi Arabia 52%) | The published gap is application skill, not mere tool exposure. |
| Hiring plans | Cards | SRC13 / SRC15 IBM plan to triple US entry-level hiring | One employer plan is not a market-wide recovery. |
| Action list | Text | Narrative from `docs/consulting_brief_graduates.md` | Finish on time, prefer complementary skills, get applied experience, treat recession-style scarring as a real risk. |

**Talk track.** NY Fed: finishing in five or six years cuts the median return. World Bank: entry-level roles often ask for three to four years of experience. Dallas Fed: returning to graduate school in the same AI-exposed field showed limited earnings protection in Texas.

## Page 4 — Data Quality, 17 Sources & Methodology Transparency

**Purpose.** Make the evidence chain auditable.

| Zone | Visual | Fields / measures | Consulting takeaway |
| --- | --- | --- | --- |
| Coverage | Cards | Sources Extracted; Sources Pending Manual Extract; Source Coverage % | 17 sources only. |
| Registry | Table | source_id, publisher, title, url, extract_status, access_notes | SRC08, SRC16, SRC17 remain pending for full text. |
| DQ | Table | silver_dq_audit check_name, status, failed_count, details | Completeness, freshness, range, duplicates, referential integrity. |
| Method | Text | Period rule: Pre-AI through 2022; Post-AI from 2023, with source-specific ChatGPT timing noted | No YouTube, AJ+, GitHub, or LinkedIn in the pipeline. |

**Talk track.** If a number is not in `data/metrics_verified.csv` with a citation, it does not appear on this report.

## PBIP assembly notes

1. Create a Power BI Project that references the Direct Lake model.
2. Set `WORKSPACE_ID` and `GOLD_LAKEHOUSE_ID` from `config/fabric.env.example`.
3. Import `theme_observatory.json`.
4. Build the four pages above.
5. Add a report tooltip with `Citation Visible`.
6. Endorse the semantic model in Purview only after Page 4 DQ checks pass.
