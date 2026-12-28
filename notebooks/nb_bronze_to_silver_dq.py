"""
Bronze -> Silver with data quality for the AI & Entry-Level Tech Market Observatory.

Fabric usage:
  1. Land data/sources_17.csv and data/metrics_verified.csv in OneLake
     Files/bronze/sources/.
  2. Attach this notebook to the Bronze/Silver lakehouse.
  3. Run all cells. Silver tables and silver_dq_audit are written as Delta.

Local unit tests import the pure functions below and do not require Spark.
"""

from __future__ import annotations

import hashlib
import os
from datetime import datetime, timezone
from typing import Iterable

PERIOD_TAGS = {"Pre-AI", "Post-AI"}
PLACEHOLDER_STATUS = "PLACEHOLDER_EXAMPLE"
PENDING_STATUS = "PENDING_MANUAL_EXTRACT"
ALLOWED_SOURCE_IDS = {f"SRC{i:02d}" for i in range(1, 18)}
FORBIDDEN_TOKENS = ("youtube", "aj+", "ajplus", "github.com", "linkedin.com")

SOURCE_REQUIRED = [
    "source_id",
    "family",
    "publisher",
    "title",
    "url",
    "publication_date",
    "geography",
    "extract_status",
]
METRIC_REQUIRED = [
    "metric_id",
    "source_id",
    "metric_name",
    "period_tag",
    "year",
    "region",
    "value",
    "unit",
    "source_citation",
]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def normalize_period_tag(raw: str | None) -> str | None:
    if raw is None:
        return None
    text = str(raw).strip()
    compact = text.lower().replace("_", "-").replace(" ", "")
    mapping = {
        "pre-ai": "Pre-AI",
        "preai": "Pre-AI",
        "post-ai": "Post-AI",
        "postai": "Post-AI",
    }
    return mapping.get(compact)


def is_placeholder_row(row: dict) -> bool:
    status = str(row.get("record_status") or row.get("extract_status") or "")
    citation = str(row.get("source_citation") or "")
    source_id = str(row.get("source_id") or "")
    return (
        status == PLACEHOLDER_STATUS
        or source_id == "PLACEHOLDER"
        or "PLACEHOLDER_EXAMPLE" in citation
    )


def contains_forbidden_token(*values: object) -> bool:
    blob = " ".join("" if v is None else str(v) for v in values).lower()
    return any(token in blob for token in FORBIDDEN_TOKENS)


def missing_columns(columns: Iterable[str], required: Iterable[str]) -> list[str]:
    present = set(columns)
    return [col for col in required if col not in present]


def completeness_failures(rows: list[dict], required: Iterable[str]) -> list[str]:
    failures: list[str] = []
    for idx, row in enumerate(rows):
        for col in required:
            value = row.get(col)
            if value is None or str(value).strip() == "":
                failures.append(f"row={idx} missing {col}")
    return failures


def duplicate_keys(rows: list[dict], key: str) -> list[str]:
    seen: dict[str, int] = {}
    for row in rows:
        value = str(row.get(key) or "")
        seen[value] = seen.get(value, 0) + 1
    return [k for k, n in seen.items() if k and n > 1]


def range_failures(metric_rows: list[dict]) -> list[str]:
    failures: list[str] = []
    percent_units = {
        "percent",
        "percentage_points",
        "percent_per_year",
        "percentage_points_per_year",
    }
    for row in metric_rows:
        if is_placeholder_row(row):
            continue
        try:
            year = int(row["year"])
        except (TypeError, ValueError, KeyError):
            failures.append(f"{row.get('metric_id')}: invalid year")
            continue
        if year < 1970 or year > 2026:
            failures.append(f"{row.get('metric_id')}: year {year} out of range")
        unit = str(row.get("unit") or "")
        try:
            value = float(row["value"])
        except (TypeError, ValueError, KeyError):
            failures.append(f"{row.get('metric_id')}: invalid value")
            continue
        if unit in percent_units and abs(value) > 200:
            failures.append(f"{row.get('metric_id')}: percent-like value {value} out of range")
        period = normalize_period_tag(row.get("period_tag"))
        if period not in PERIOD_TAGS:
            failures.append(f"{row.get('metric_id')}: invalid period_tag")
        source_id = str(row.get("source_id") or "")
        if source_id not in ALLOWED_SOURCE_IDS:
            failures.append(f"{row.get('metric_id')}: source_id {source_id} not in SRC01-SRC17")
    return failures


def pending_source_guess_failures(
    source_rows: list[dict], metric_rows: list[dict]
) -> list[str]:
    pending = {
        str(row["source_id"])
        for row in source_rows
        if str(row.get("extract_status")) == PENDING_STATUS
    }
    failures: list[str] = []
    for row in metric_rows:
        source_id = str(row.get("source_id") or "")
        if source_id not in pending:
            continue
        record_status = str(row.get("record_status") or "")
        citation = str(row.get("source_citation") or "")
        if record_status != "VERIFIED_PUBLIC_LEDE" and "public" not in citation.lower():
            failures.append(
                f"{row.get('metric_id')}: pending source {source_id} has a non-public metric"
            )
    return failures


def freshness_failures(source_rows: list[dict], as_of_year: int = 2026) -> list[str]:
    failures: list[str] = []
    for row in source_rows:
        raw = str(row.get("publication_date") or "")
        year_token = raw[:4]
        if not year_token.isdigit():
            failures.append(f"{row.get('source_id')}: publication_date not parseable")
            continue
        year = int(year_token)
        if year > as_of_year:
            failures.append(f"{row.get('source_id')}: publication_date in the future")
    return failures


def audit_record(
    check_name: str,
    table_name: str,
    failures: list[str],
    checked_at: str | None = None,
) -> dict:
    status = "PASS" if not failures else "FAIL"
    payload = f"{check_name}|{table_name}|{status}|{len(failures)}"
    audit_id = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
    return {
        "audit_id": audit_id,
        "check_name": check_name,
        "table_name": table_name,
        "status": status,
        "failed_count": len(failures),
        "checked_at": checked_at or utc_now_iso(),
        "details": "; ".join(failures[:25]),
    }


def run_silver_dq(source_rows: list[dict], metric_rows: list[dict]) -> dict:
    checked_at = utc_now_iso()
    source_missing = missing_columns(source_rows[0].keys() if source_rows else [], SOURCE_REQUIRED)
    metric_missing = missing_columns(metric_rows[0].keys() if metric_rows else [], METRIC_REQUIRED)

    placeholder_count = sum(1 for row in metric_rows if is_placeholder_row(row))
    verified_metrics = [row for row in metric_rows if not is_placeholder_row(row)]
    normalized_metrics = []
    for row in verified_metrics:
        item = dict(row)
        item["period_tag"] = normalize_period_tag(row.get("period_tag"))
        normalized_metrics.append(item)

    audits = [
        audit_record(
            "schema_enforcement",
            "bronze_sources",
            [f"missing column {c}" for c in source_missing],
            checked_at,
        ),
        audit_record(
            "schema_enforcement",
            "bronze_metrics",
            [f"missing column {c}" for c in metric_missing],
            checked_at,
        ),
        audit_record(
            "deduplication",
            "silver_sources",
            [f"duplicate source_id {k}" for k in duplicate_keys(source_rows, "source_id")],
            checked_at,
        ),
        audit_record(
            "deduplication",
            "silver_metrics",
            [f"duplicate metric_id {k}" for k in duplicate_keys(metric_rows, "metric_id")],
            checked_at,
        ),
        audit_record(
            "completeness",
            "silver_sources",
            completeness_failures(source_rows, SOURCE_REQUIRED),
            checked_at,
        ),
        audit_record(
            "completeness",
            "silver_metrics",
            completeness_failures(verified_metrics, METRIC_REQUIRED),
            checked_at,
        ),
        audit_record(
            "range_checks",
            "silver_metrics",
            range_failures(normalized_metrics),
            checked_at,
        ),
        audit_record("freshness", "silver_sources", freshness_failures(source_rows), checked_at),
        audit_record(
            "pending_source_no_guessed_metrics",
            "silver_metrics",
            pending_source_guess_failures(source_rows, verified_metrics),
            checked_at,
        ),
        audit_record(
            "forbidden_sources",
            "silver_sources",
            [
                f"{row.get('source_id')} contains a forbidden token"
                for row in source_rows
                if contains_forbidden_token(row.get("publisher"), row.get("title"), row.get("url"))
            ],
            checked_at,
        ),
        {
            **audit_record(
                "placeholder_exclusion",
                "silver_metrics",
                [],
                checked_at,
            ),
            "details": f"excluded {placeholder_count} PLACEHOLDER_EXAMPLE row(s)",
        },
    ]
    source_ids = {str(row.get("source_id")) for row in source_rows}
    ref_failures = [
        f"{row.get('metric_id')} references unknown source {row.get('source_id')}"
        for row in verified_metrics
        if str(row.get("source_id")) not in source_ids
    ]
    audits.append(
        audit_record("referential_integrity", "silver_metrics", ref_failures, checked_at)
    )
    return {
        "silver_metrics": normalized_metrics,
        "silver_sources": source_rows,
        "silver_dq_audit": audits,
        "placeholder_rows_excluded": placeholder_count,
    }


def _fabric_runtime_enabled() -> bool:
    return os.environ.get("FABRIC_RUNTIME", "").lower() in {"1", "true", "yes"} or bool(
        os.environ.get("SPARK_HOME")
    )


def run_fabric_bronze_to_silver() -> None:
    from pyspark.sql import SparkSession
    from pyspark.sql import functions as F

    spark = SparkSession.builder.getOrCreate()
    bronze_path = os.environ.get("ONELAKE_BRONZE_PATH", "Files/bronze/sources")

    raw_sources = spark.read.option("header", True).csv(f"{bronze_path}/sources_17.csv")
    raw_metrics = spark.read.option("header", True).csv(f"{bronze_path}/metrics_verified.csv")

    # Audit raw Bronze inputs before deduplication/filtering so forbidden sources,
    # duplicate keys, or invalid IDs are surfaced in silver_dq_audit instead of hidden.
    raw_source_rows = [row.asDict() for row in raw_sources.collect()]
    raw_metric_rows = [row.asDict() for row in raw_metrics.collect()]
    dq = run_silver_dq(raw_source_rows, raw_metric_rows)
    audit_df = spark.createDataFrame(dq["silver_dq_audit"])
    audit_df.write.format("delta").mode("overwrite").saveAsTable("silver_dq_audit")

    failed = [row for row in dq["silver_dq_audit"] if row["status"] == "FAIL"]
    if failed:
        raise RuntimeError(f"Silver DQ failed: {failed}")

    sources = raw_sources.dropDuplicates(["source_id"])
    metrics = raw_metrics.dropDuplicates(["metric_id"])

    period_norm = F.udf(lambda x: normalize_period_tag(x))
    metrics = metrics.withColumn("period_tag", period_norm(F.col("period_tag")))
    metrics = metrics.withColumn("year", F.col("year").cast("int"))
    metrics = metrics.withColumn("value", F.col("value").cast("double"))

    placeholder_flag = (
        (F.col("record_status") == PLACEHOLDER_STATUS)
        | (F.col("source_id") == "PLACEHOLDER")
        | (F.col("source_citation").contains("PLACEHOLDER_EXAMPLE"))
    )
    silver_metrics = metrics.filter(~placeholder_flag)
    silver_sources = sources.filter(F.col("source_id").isin(sorted(ALLOWED_SOURCE_IDS)))

    silver_sources.write.format("delta").mode("overwrite").saveAsTable("silver_sources")
    silver_metrics.write.format("delta").mode("overwrite").saveAsTable("silver_metrics")


if __name__ == "__main__" and _fabric_runtime_enabled():
    run_fabric_bronze_to_silver()
