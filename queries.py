"""SQL queries for activation metric.

Uses time-tracking DB only. Table/column names match EF Core (quoted identifiers).
Time is timestamp with time zone; we use date truncation in UTC for consistency.
"""

from datetime import date

# Column for time: "Time" in both TimeEntry and LocationEntries
TIME_COL = '"Time"'


def _event_table_and_person(source: str) -> tuple[str, str]:
    if source == "LocationEntries":
        return '"LocationEntries"', '"PersonId"'
    return '"TimeEntry"', '"PersonId"'


def full_activation_and_retention_sql(event_source: str) -> str:
    """Single query: cohort + activation counts + retention flags. Uses CTEs. Params: lookback_start, lookback_end, window_days, ret_start, ret_end."""
    table, person_col = _event_table_and_person(event_source)
    return f"""
WITH first_event AS (
    SELECT
        {person_col} AS person_id,
        MIN(({TIME_COL} AT TIME ZONE 'UTC')::date) AS start_date
    FROM {table}
    GROUP BY {person_col}
),
cohort AS (
    SELECT
        fe.person_id,
        fe.start_date
    FROM first_event fe
    WHERE fe.start_date >= %(lookback_start)s
      AND fe.start_date <= %(lookback_end)s
),
activation AS (
    SELECT
        c.person_id,
        c.start_date,
        COUNT(ev."Id")::int AS activation_count
    FROM cohort c
    LEFT JOIN {table} ev
        ON ev.{person_col} = c.person_id
        AND ev.{TIME_COL} > (c.start_date::timestamp AT TIME ZONE 'UTC')
        AND ev.{TIME_COL} <= (c.start_date + %(window_days)s)::timestamp AT TIME ZONE 'UTC'
    GROUP BY c.person_id, c.start_date
),
retention AS (
    SELECT
        c.person_id,
        c.start_date,
        CASE WHEN EXISTS (
            SELECT 1
            FROM {table} ev
            WHERE ev.{person_col} = c.person_id
              AND ev.{TIME_COL} >= (c.start_date + %(ret_start)s)::timestamp AT TIME ZONE 'UTC'
              AND ev.{TIME_COL} < (c.start_date + %(ret_end)s)::timestamp AT TIME ZONE 'UTC'
        ) THEN 1 ELSE 0 END AS retained_3m
    FROM cohort c
)
SELECT
    c.person_id,
    c.start_date,
    a.activation_count,
    r.retained_3m
FROM cohort c
JOIN activation a ON c.person_id = a.person_id AND c.start_date = a.start_date
JOIN retention r ON c.person_id = r.person_id AND c.start_date = r.start_date
"""
