"""Run activation metric: cohort, activation buckets, 3-month retention, print table."""

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor

# Add project root for imports
sys.path.insert(0, str(Path(__file__).resolve().parent))

import config
import queries
from bucketing import BUCKET_ORDER, activation_count_to_bucket


def get_lookback_dates() -> tuple[date, date]:
    """Compute lookback_start and lookback_end from config."""
    if config.LOOKBACK_END_DATE:
        end = date.fromisoformat(config.LOOKBACK_END_DATE.strip())
    else:
        end = date.today()
    start = end - timedelta(days=config.LOOKBACK_MONTHS * 30)  # approximate months
    return start, end


def run_query(conn, sql: str, params: dict) -> pd.DataFrame:
    """Execute SQL with params and return a pandas DataFrame."""
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    return pd.DataFrame(rows)


def build_result_df(raw: pd.DataFrame) -> pd.DataFrame:
    """Add activation_bucket, then aggregate by bucket."""
    raw = raw.copy()
    raw["activation_bucket"] = raw["activation_count"].map(activation_count_to_bucket)
    agg = (
        raw.groupby("activation_bucket", as_index=False)
        .agg(
            total_users=("person_id", "count"),
            retained_users_3m=("retained_3m", "sum"),
        )
    )
    agg["retention_rate"] = agg["retained_users_3m"] / agg["total_users"].replace(0, 1)
    # Sort by bucket order
    order_idx = {b: i for i, b in enumerate(BUCKET_ORDER)}
    agg["_order"] = agg["activation_bucket"].map(order_idx)
    agg = agg.sort_values("_order").drop(columns=["_order"])
    return agg


def format_retention_rate(rate: float) -> str:
    """Format as '0.0200 (2%)'."""
    pct = round(rate * 100)
    return f"{rate:.4f} ({pct}%)"


def main() -> int:
    parser = argparse.ArgumentParser(description="Activation metric: buckets vs 3-month retention")
    parser.add_argument(
        "--csv",
        type=Path,
        default=None,
        help="Optional path to write CSV output",
    )
    args = parser.parse_args()

    lookback_start, lookback_end = get_lookback_dates()
    params = {
        "lookback_start": lookback_start,
        "lookback_end": lookback_end,
        "window_days": config.ACTIVATION_WINDOW_DAYS,
        "ret_start": config.RETENTION_START_DAYS,
        "ret_end": config.RETENTION_END_DAYS,
    }

    if not config.JIBBLE_DB_URL:
        print(
            "Set JIBBLE_DB_URL or DATABASE_URL (e.g. postgresql://user:password@host:5432/time-tracking)",
            file=sys.stderr,
        )
        return 1

    sql = queries.full_activation_and_retention_sql(config.ACTIVATION_EVENT_SOURCE)

    try:
        conn = psycopg2.connect(config.JIBBLE_DB_URL)
    except Exception as e:
        print("Database connection failed:", e, file=sys.stderr)
        return 1

    try:
        df_raw = run_query(conn, sql, params)
    finally:
        conn.close()

    if df_raw.empty:
        print("No cohort users in the lookback window.", file=sys.stderr)
        return 0

    result = build_result_df(df_raw)
    result["retention_rate"] = result["retention_rate"].apply(format_retention_rate)

    print(result.to_string(index=False))

    if args.csv is not None:
        out_path = args.csv
        result.to_csv(out_path, index=False)
        print(f"Wrote {out_path}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
