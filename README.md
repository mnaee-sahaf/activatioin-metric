# Activation metric from Jibble DB replica

Computes activation buckets (count of time-tracking events in the first 30 days after start) and 3‑month retention per bucket, then prints a table like:

| activation_bucket | total_users | retained_users_3m | retention_rate |
|-------------------|-------------|-------------------|----------------|
| 0                 | 1200        | 24                | 0.0200 (2%)    |
| 1                 | 850         | 68                | 0.0800 (8%)    |
| 2-3               | 600         | 90                | 0.1500 (15%)   |
| ...               | ...         | ...               | ...            |

Logic is aligned with [PostHog’s activation metrics approach](https://posthog.com/product-engineers/activation-metrics): cohort = users who started in a lookback window; start = first `TimeEntry` (or `LocationEntries`) date; activation = count of events in the first 30 days; retention = any event in the 3–4 month window after start.

## Setup

1. **Python 3.10+** and a virtualenv:

   ```bash
   cd activation_metric
   python3 -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Environment**: copy `.env.example` to `.env` and set your Jibble **time-tracking** DB replica URL:

   ```bash
   cp .env.example .env
   # Edit .env and set:
   # JIBBLE_DB_URL=postgresql://user:password@vm-host:5432/time-tracking
   ```

   You can also set `DATABASE_URL` instead of `JIBBLE_DB_URL`. The script only needs the **time-tracking** database (tables `TimeEntry`, `LocationEntries`).

## Run

From the project root (with venv activated):

```bash
python main.py
```

Optional: write the result table to CSV:

```bash
python main.py --csv output.csv
```

## Configuration (env)

| Variable | Default | Description |
|----------|---------|-------------|
| `JIBBLE_DB_URL` or `DATABASE_URL` | (required) | PostgreSQL connection string for the time-tracking DB |
| `LOOKBACK_MONTHS` | 6 | Cohort = users whose first event is in the last N months |
| `LOOKBACK_END_DATE` | (today) | Optional `YYYY-MM-DD`; if set, lookback window ends on this date |
| `ACTIVATION_WINDOW_DAYS` | 30 | Count events in the first N days after start |
| `RETENTION_START_DAYS` | 90 | Start of retention window (days after start) |
| `RETENTION_END_DAYS` | 120 | End of retention window (days after start) |
| `ACTIVATION_EVENT_SOURCE` | TimeEntry | Table for events: `TimeEntry` or `LocationEntries` |

## Interpreting the table

- **activation_bucket**: Number of activation events (e.g. time entries) in the first 30 days after the user’s first event: `0`, `1`, `2-3`, `4-7`, `8-14`, `15+`.
- **total_users**: Number of users in that bucket.
- **retained_users_3m**: Users in that bucket who had at least one event between 90 and 120 days after their start date.
- **retention_rate**: `retained_users_3m / total_users` (decimal and percentage).

Higher retention in higher buckets suggests that more early activity is associated with staying active; you can use this to choose and improve an activation metric (e.g. “users who log at least N time entries in the first 30 days”).
