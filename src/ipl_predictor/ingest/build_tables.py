"""Parse every match in the Cricsheet zip and save two Parquet tables.

Parquet is a compact column-based file format. Polars and DuckDB read it very fast.
"""

import json
import zipfile
import polars as pl
from pathlib import Path

from ipl_predictor.ingest.parse import parse_match

PROJECT_ROOT = Path(__file__).resolve().parents[3]
ZIP_PATH = PROJECT_ROOT / "data" / "raw" / "ipl_json.zip"
OUT_DIR = PROJECT_ROOT / "data" / "processed"  # git-ignored like the rest of data/


def build_tables(zip_path: Path = ZIP_PATH, out_dir: Path = OUT_DIR):
    match_rows, delivery_rows = [], []
    with zipfile.ZipFile(zip_path) as archive:
        for name in sorted(archive.namelist()):
            if not name.endswith(".json"):
                continue  # skip anything that is not a match file
            match_id = Path(name).stem  # "1082591.json" -> "1082591"
            with archive.open(name) as fh:
                match_row, deliveries = parse_match(match_id, json.load(fh))
            match_rows.append(match_row)
            delivery_rows.extend(deliveries)

    # infer_schema_length=None makes Polars scan every row to pick column types,
    # so a column that is empty in the first rows is still typed correctly.
    matches = pl.DataFrame(match_rows, infer_schema_length=None).sort("date", "match_id")
    deliveries = pl.DataFrame(delivery_rows, infer_schema_length=None)

    out_dir.mkdir(parents=True, exist_ok=True)
    matches.write_parquet(out_dir / "matches.parquet")
    deliveries.write_parquet(out_dir / "deliveries.parquet")
    return matches, deliveries


def check_run_margins(matches: pl.DataFrame, deliveries: pl.DataFrame) -> pl.DataFrame:
    """Data-quality check: when a team batting first wins 'by N runs', the two innings
    totals must differ by exactly N. Rain-affected matches use other rules, so we skip them.
    Returns the matches that fail the check (ideally none)."""

    totals = (
        deliveries.filter(~pl.col("is_super_over"))
        .group_by("match_id", "innings")
        .agg(pl.col("runs_total").sum().alias("total"))
    )
    first = totals.filter(pl.col("innings") == 1).select("match_id", first_total="total")
    second = totals.filter(pl.col("innings") == 2).select("match_id", second_total="total")
    checked = (
        matches.filter(pl.col("by_runs").is_not_null() & pl.col("method").is_null())
        .join(first, on="match_id")
        .join(second, on="match_id")
        .with_columns((pl.col("first_total") - pl.col("second_total")).alias("margin"))
    )
    return checked.filter(pl.col("margin") != pl.col("by_runs"))


if __name__ == "__main__":
    matches, deliveries = build_tables()
    print("Matches:", matches.shape, "| Deliveries:", deliveries.shape)
    print(deliveries.head(3))
    bad = check_run_margins(matches, deliveries)
    print("Matches failing the run-margin check:", bad.height)
    if bad.height:
        print(bad.select("match_id", "date", "by_runs", "margin"))