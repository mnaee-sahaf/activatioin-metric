"""Configuration for activation metric script.

Reads from environment variables. Use .env or export JIBBLE_DB_URL, etc.
"""

import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()

# Database (required when running queries)
JIBBLE_DB_URL = os.getenv("JIBBLE_DB_URL") or os.getenv("DATABASE_URL")

# Cohort: users whose first TimeEntry is within this lookback from "now" (or from LOOKBACK_END_DATE if set)
LOOKBACK_MONTHS = int(os.getenv("LOOKBACK_MONTHS", "6"))
LOOKBACK_END_DATE = os.getenv("LOOKBACK_END_DATE")  # optional: YYYY-MM-DD; if set, lookback is [end - N months, end]

# Activation: count events in first N days after start
ACTIVATION_WINDOW_DAYS = int(os.getenv("ACTIVATION_WINDOW_DAYS", "30"))

# Retention: activity in [start + RETENTION_START_DAYS, start + RETENTION_END_DAYS)
RETENTION_START_DAYS = int(os.getenv("RETENTION_START_DAYS", "90"))
RETENTION_END_DAYS = int(os.getenv("RETENTION_END_DAYS", "120"))

# Event source: "TimeEntry" or "LocationEntries"
ACTIVATION_EVENT_SOURCE = os.getenv("ACTIVATION_EVENT_SOURCE", "TimeEntry").strip()
if ACTIVATION_EVENT_SOURCE not in ("TimeEntry", "LocationEntries"):
    ACTIVATION_EVENT_SOURCE = "TimeEntry"
