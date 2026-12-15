"""Check elapsed freshness independently of local calendar date."""
from datetime import datetime, timedelta, timezone


def scan_is_fresh(timestamp, now, max_age=timedelta(hours=24)):
    try:
        scanned_at = datetime.fromisoformat(timestamp)
        if scanned_at.tzinfo is None or now.tzinfo is None:
            return False
        age = now.astimezone(timezone.utc) - scanned_at.astimezone(timezone.utc)
        return timedelta(0) <= age <= max_age
    except (ValueError, TypeError):
        return False
