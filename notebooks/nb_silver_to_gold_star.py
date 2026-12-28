"""
Silver -> Gold star schema for Direct Lake.

Gold tables:
  dim_source, dim_date, dim_geography, dim_role_skill, fact_labor_market_metrics

V-Order is enabled for Direct Lake read performance.
Placeholder rows never enter the fact table.
"""

from __future__ import annotations

import hashlib
import os
from typing import Iterable


def stable_key(*parts: object) -> str:
    raw = "|".join("" if p is None else str(p).strip() for p in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def date_key_from_year(year: int | str) -> int:
    return int(year) * 10000 + 101


def build_dim_source(source_rows: list[dict]) -> list[dict]:
    dim = []
    for row in source_rows:
        source_id = str(row["source_id"])
        dim.append(
            {
                "source_key": stable_key("source", source_id),
                "source_id": source_id,
                "family": row.get("family"),
                "publisher": row.get("publisher"),
                "title": row.get("title"),
                "url": row.get("url"),
                "verified_url": row.get("verified_url"),
                "publication_date": row.get("publication_date"),
                "extract_status": row.get("extract_status"),
                "geography": row.get("geography"),
                "access_notes": row.get("access_notes"),
            }
        )
    return dim


def build_dim_date(metric_rows: list[dict]) -> list[dict]:
    years = sorted({int(row["year"]) for row in metric_rows})
    dim = []
    for year in years:
        period = "Pre-AI" if year <= 2022 else "Post-AI"
        dim.append(
            {
                "date_key": date_key_from_year(year),
                "year": year,
                "period_tag_calendar": period,
                "chatgpt_cutoff_note": "Calendar period uses 2022 as the last Pre-AI year.",
            }
        )
    return dim


def build_dim_geography(metric_rows: list[dict], source_rows: list[dict]) -> list[dict]:
    regions = {str(row.get("region") or "Unknown") for row in metric_rows}
    regions.update(str(row.get("geography") or "Unknown") for row in source_rows)
    dim = []
    for region in sorted(regions):
        dim.append(
            {
                "geography_key": stable_key("geo", region),
                "region": region,
            }
        )
    return dim


def build_dim_role_skill(metric_rows: list[dict]) -> list[dict]:
    roles = sorted({str(row.get("role_or_skill") or "unspecified") for row in metric_rows})
    dim = []
    for role in roles:
        dim.append(
            {
                "role_skill_key": stable_key("role", role),
                "role_or_skill": role,
            }
        )
    return dim


def build_fact_labor_market_metrics(
    metric_rows: list[dict],
    dim_source: list[dict],
    dim_date: list[dict],
    dim_geography: list[dict],
    dim_role_skill: list[dict],
) -> list[dict]:
    source_map = {row["source_id"]: row["source_key"] for row in dim_source}
    date_map = {row["year"]: row["date_key"] for row in dim_date}
    geo_map = {row["region"]: row["geography_key"] for row in dim_geography}
    role_map = {row["role_or_skill"]: row["role_skill_key"] for row in dim_role_skill}

    facts = []
    for row in metric_rows:
        year = int(row["year"])
        region = str(row.get("region") or "Unknown")
        role = str(row.get("role_or_skill") or "unspecified")
        facts.append(
            {
                "metric_key": stable_key("metric", row["metric_id"]),
                "metric_id": row["metric_id"],
                "source_key": source_map[str(row["source_id"])],
                "date_key": date_map[year],
                "geography_key": geo_map[region],
                "role_skill_key": role_map[role],
                "metric_name": row["metric_name"],
                "period_tag": row["period_tag"],
                "value": float(row["value"]),
                "unit": row["unit"],
                "source_citation": row["source_citation"],
                "record_status": row.get("record_status", "VERIFIED"),
            }
        )
    return facts


def star_schema_integrity(
    facts: list[dict],
    dim_source: Iterable[dict],
    dim_date: Iterable[dict],
    dim_geography: Iterable[dict],
    dim_role_skill: Iterable[dict],
) -> list[str]:
    source_keys = {row["source_key"] for row in dim_source}
    date_keys = {row["date_key"] for row in dim_date}
    geo_keys = {row["geography_key"] for row in dim_geography}
    role_keys = {row["role_skill_key"] for row in dim_role_skill}
    failures = []
    for fact in facts:
        if fact["source_key"] not in source_keys:
            failures.append(f"{fact['metric_id']} missing dim_source")
        if fact["date_key"] not in date_keys:
            failures.append(f"{fact['metric_id']} missing dim_date")
        if fact["geography_key"] not in geo_keys:
            failures.append(f"{fact['metric_id']} missing dim_geography")
        if fact["role_skill_key"] not in role_keys:
            failures.append(f"{fact['metric_id']} missing dim_role_skill")
        if fact.get("record_status") == "PLACEHOLDER_EXAMPLE":
            failures.append(f"{fact['metric_id']} placeholder leaked into Gold")
    return failures


def build_gold_star(source_rows: list[dict], metric_rows: list[dict]) -> dict:
    dim_source = build_dim_source(source_rows)
    dim_date = build_dim_date(metric_rows)
    dim_geography = build_dim_geography(metric_rows, source_rows)
    dim_role_skill = build_dim_role_skill(metric_rows)
    facts = build_fact_labor_market_metrics(
        metric_rows, dim_source, dim_date, dim_geography, dim_role_skill
    )
    return {
        "dim_source": dim_source,
        "dim_date": dim_date,
        "dim_geography": dim_geography,
        "dim_role_skill": dim_role_skill,
        "fact_labor_market_metrics": facts,
        "integrity_failures": star_schema_integrity(
            facts, dim_source, dim_date, dim_geography, dim_role_skill
        ),
    }


def _fabric_runtime_enabled() -> bool:
    return os.environ.get("FABRIC_RUNTIME", "").lower() in {"1", "true", "yes"} or bool(
        os.environ.get("SPARK_HOME")
    )


def run_fabric_silver_to_gold() -> None:
    from pyspark.sql import SparkSession

    spark = SparkSession.builder.getOrCreate()
    spark.conf.set("spark.sql.parquet.vorder.default", "true")
    spark.conf.set("spark.sql.parquet.vorder.enabled", "true")

    silver_sources = [row.asDict() for row in spark.table("silver_sources").collect()]
    silver_metrics = [row.asDict() for row in spark.table("silver_metrics").collect()]
    gold = build_gold_star(silver_sources, silver_metrics)
    if gold["integrity_failures"]:
        raise RuntimeError(gold["integrity_failures"])

    table_props = {
        "delta.parquet.vorder.enabled": "true",
        "directLakeCompatible": "true",
    }
    for name in [
        "dim_source",
        "dim_date",
        "dim_geography",
        "dim_role_skill",
        "fact_labor_market_metrics",
    ]:
        df = spark.createDataFrame(gold[name])
        writer = df.write.format("delta").mode("overwrite")
        for key, value in table_props.items():
            writer = writer.option(key, value)
        writer.saveAsTable(name)
        spark.sql(
            f"ALTER TABLE {name} SET TBLPROPERTIES ("
            f"'delta.parquet.vorder.enabled'='true')"
        )


if __name__ == "__main__" and _fabric_runtime_enabled():
    run_fabric_silver_to_gold()
