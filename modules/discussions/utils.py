"""Utility stuffs for the discussions module."""

from datetime import datetime, timezone


def get_current_time() -> datetime:
    """Get the current time in UTC."""

    return datetime.now(timezone.utc)
