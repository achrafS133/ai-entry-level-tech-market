from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CONTRACT = json.loads((DATA / "schema_contract.json").read_text(encoding="utf-8"))
SOURCE_PATH = DATA / "sources_17.csv"
METRIC_PATH = DATA / "metrics_verified.csv"

SOURCE_ID_RE = re.compile(CONTRACT["bronze"]["files"]["sources_17.csv"]["source_id_pattern"])
FORBIDDEN = tuple(CONTRACT["forbidden_source_tokens"])


def load_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_source_registry_has_exactly_seventeen_rows() -> None:
    rows = load_csv(SOURCE_PATH)
    required = CONTRACT["bronze"]["files"]["sources_17.csv"]["required_columns"]
    assert [row["source_id"] for row in rows] == [f"SRC{i:02d}" for i in range(1, 18)]
    for row in rows:
        for col in required:
            assert row.get(col), f"{row.get('source_id')} missing {col}"
        assert SOURCE_ID_RE.match(row["source_id"])
        assert row["url"].startswith("https://")
        assert row["extract_status"] in CONTRACT["allowed_extract_status"]


def test_no_forbidden_pipeline_sources() -> None:
    blob = SOURCE_PATH.read_text(encoding="utf-8").lower()
    for token in FORBIDDEN:
        assert token not in blob, f"forbidden token in source registry: {token}"


def test_metric_contract_and_citations() -> None:
    sources = {row["source_id"] for row in load_csv(SOURCE_PATH)}
    metrics = load_csv(METRIC_PATH)
    required = CONTRACT["bronze"]["files"]["metrics_verified.csv"]["required_columns"]
    ids = []
    for row in metrics:
        for col in required:
            assert str(row.get(col, "")).strip(), f"{row.get('metric_id')} missing {col}"
        ids.append(row["metric_id"])
        if row["source_id"] == "PLACEHOLDER":
            assert row["record_status"] == "PLACEHOLDER_EXAMPLE"
            continue
        assert row["source_id"] in sources
        assert row["period_tag"] in CONTRACT["allowed_period_tags"]
        year = int(row["year"])
        assert 1970 <= year <= 2026
        assert row["extract_status"] in CONTRACT["allowed_extract_status"]
        assert row["record_status"] in CONTRACT["allowed_record_status"]
        float(row["value"])
    assert len(ids) == len(set(ids))


def test_pending_sources_are_not_guessed() -> None:
    pending = {
        row["source_id"]
        for row in load_csv(SOURCE_PATH)
        if row["extract_status"] == "PENDING_MANUAL_EXTRACT"
    }
    assert "SRC16" in pending
    for row in load_csv(METRIC_PATH):
        if row["source_id"] not in pending:
            continue
        assert row["record_status"] == "VERIFIED_PUBLIC_LEDE"
        assert row["extract_status"] == "PENDING_MANUAL_EXTRACT"


def test_placeholder_is_explicit() -> None:
    placeholders = [
        row for row in load_csv(METRIC_PATH) if row["record_status"] == "PLACEHOLDER_EXAMPLE"
    ]
    assert placeholders, "pipeline demo row should remain labeled PLACEHOLDER_EXAMPLE"
    for row in placeholders:
        assert "PLACEHOLDER_EXAMPLE" in row["source_citation"]


def test_tmdl_parameters_are_not_hardcoded_guids() -> None:
    tmdl = (ROOT / "semantic_model" / "sm_ai_labor_directlake.tmdl").read_text(encoding="utf-8")
    assert "<WORKSPACE_ID>" in tmdl
    assert "<GOLD_LAKEHOUSE_ID>" in tmdl
    assert "directLake" in tmdl
    guid = re.compile(
        r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
    )
    leftover = [m for m in guid.findall(tmdl) if m not in {"a1b2c3d4-obs-directlake-query"}]
    assert leftover == []


def test_dim_source_tmdl_includes_page4_fields() -> None:
    tmdl = (ROOT / "semantic_model" / "sm_ai_labor_directlake.tmdl").read_text(encoding="utf-8")
    for col in ("verified_url", "publication_date", "access_notes"):
        assert f"column {col}" in tmdl


def test_dax_measures_are_unit_safe() -> None:
    dax = (ROOT / "semantic_model" / "dax_measures.dax").read_text(encoding="utf-8")
    assert "HASONEVALUE( fact_labor_market_metrics[unit] )" in dax
    assert "AI Exposed Junior Employment Signal" not in dax
    assert "BOK Youth Employment Change (Persons)" in dax
    assert "Census Top-Decile Initial Employment (pp)" in dax
    assert "Dallas Fed Exposed-Major Employment (pp)" in dax


def test_readme_is_clean_utf8_without_null_bytes() -> None:
    raw = (ROOT / "README.md").read_bytes()
    assert b"\x00" not in raw
    raw.decode("utf-8")
