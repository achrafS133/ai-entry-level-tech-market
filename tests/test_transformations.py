from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "notebooks"))

from nb_bronze_to_silver_dq import (  # noqa: E402
    is_placeholder_row,
    normalize_period_tag,
    run_silver_dq,
)
from nb_silver_to_gold_star import (  # noqa: E402
    build_gold_star,
    date_key_from_year,
    stable_key,
)


def load_csv(name: str) -> list[dict]:
    with (ROOT / "data" / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_period_normalization() -> None:
    assert normalize_period_tag("post ai") == "Post-AI"
    assert normalize_period_tag("PRE_AI") == "Pre-AI"
    assert normalize_period_tag("late-2022") is None


def test_placeholder_detection() -> None:
    assert is_placeholder_row({"record_status": "PLACEHOLDER_EXAMPLE"})
    assert is_placeholder_row({"source_id": "PLACEHOLDER", "source_citation": "x"})
    assert not is_placeholder_row({"record_status": "VERIFIED", "source_id": "SRC01"})


def test_silver_dq_passes_on_verified_extracts() -> None:
    sources = load_csv("sources_17.csv")
    metrics = load_csv("metrics_verified.csv")
    result = run_silver_dq(sources, metrics)
    failed = [row for row in result["silver_dq_audit"] if row["status"] == "FAIL"]
    assert failed == [], failed
    assert result["placeholder_rows_excluded"] >= 1
    assert all(row["period_tag"] in {"Pre-AI", "Post-AI"} for row in result["silver_metrics"])
    assert all(row["source_id"] != "PLACEHOLDER" for row in result["silver_metrics"])


def test_star_schema_keys_and_placeholder_exclusion() -> None:
    sources = load_csv("sources_17.csv")
    metrics = [
        row
        for row in load_csv("metrics_verified.csv")
        if row["record_status"] != "PLACEHOLDER_EXAMPLE"
    ]
    gold = build_gold_star(sources, metrics)
    assert gold["integrity_failures"] == []
    assert {row["source_id"] for row in gold["dim_source"]} == {f"SRC{i:02d}" for i in range(1, 18)}
    assert all(row["date_key"] == date_key_from_year(row["year"]) for row in gold["dim_date"])
    fact_ids = {row["metric_id"] for row in gold["fact_labor_market_metrics"]}
    assert "M100" not in fact_ids
    sample = gold["fact_labor_market_metrics"][0]
    assert sample["source_key"] == stable_key("source", metrics[0]["source_id"])
    assert len(gold["fact_labor_market_metrics"]) == len(metrics)


def test_key_generation_is_stable() -> None:
    assert stable_key("source", "SRC01") == stable_key("source", "SRC01")
    assert stable_key("source", "SRC01") != stable_key("source", "SRC02")
    assert date_key_from_year(2024) == 20240101


def test_dim_source_includes_registry_audit_fields() -> None:
    sources = load_csv("sources_17.csv")
    metrics = [
        row
        for row in load_csv("metrics_verified.csv")
        if row["record_status"] != "PLACEHOLDER_EXAMPLE"
    ]
    gold = build_gold_star(sources, metrics)
    sample = gold["dim_source"][0]
    for field in ("verified_url", "publication_date", "access_notes"):
        assert field in sample


def test_silver_dq_flags_forbidden_and_duplicate_inputs() -> None:
    sources = load_csv("sources_17.csv")
    metrics = load_csv("metrics_verified.csv")
    bad_sources = sources + [
        {**sources[0], "source_id": "SRC01"},
        {
            **sources[0],
            "source_id": "SRC99",
            "publisher": "YouTube Channel",
            "url": "https://youtube.com/example",
        },
    ]
    result = run_silver_dq(bad_sources, metrics)
    audits = {row["check_name"] + ":" + row["table_name"]: row for row in result["silver_dq_audit"]}
    assert audits["deduplication:silver_sources"]["status"] == "FAIL"
    assert audits["forbidden_sources:silver_sources"]["status"] == "FAIL"
    assert "excluded 1 PLACEHOLDER_EXAMPLE row(s)" in (
        audits["placeholder_exclusion:silver_metrics"]["details"]
    )
