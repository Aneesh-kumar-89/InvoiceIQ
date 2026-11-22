from datetime import datetime, timezone


def as_utc(dt: datetime) -> datetime:
    """Normalize to timezone-aware UTC. SQLite returns naive datetimes (stored as UTC); PostgreSQL
    timestamptz returns aware ones. Naive values are assumed to already be UTC."""
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def is_expired(expires_at, now: datetime = None) -> bool:
    if expires_at is None:
        return True
    return as_utc(expires_at) < (as_utc(now) if now else datetime.now(timezone.utc))
