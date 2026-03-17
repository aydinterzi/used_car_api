"""Rate limiting by plan."""

from datetime import datetime, timedelta
from collections import defaultdict
from fastapi import HTTPException, status

# Plan limits: (per_day, per_month). None = unlimited
PLAN_LIMITS = {
    "free": (100, None),
    "basic": (None, 5000),
    "pro": (None, 20000),
    "enterprise": (None, None),
}

# In-memory usage (for MVP). Replace with Redis for production.
_usage: dict[str, list[datetime]] = defaultdict(list)


def _get_usage_for_period(key_id: str, days: int) -> int:
    """Count requests in last N days."""
    cutoff = datetime.utcnow() - timedelta(days=days)
    return sum(1 for t in _usage[key_id] if t > cutoff)


def _get_usage_today(key_id: str) -> int:
    """Count requests today."""
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    return sum(1 for t in _usage[key_id] if t > today_start)


def record_request(key_id: str) -> None:
    """Record an API request."""
    _usage[key_id].append(datetime.utcnow())
    # Clean old entries (keep last 35 days)
    cutoff = datetime.utcnow() - timedelta(days=35)
    _usage[key_id] = [t for t in _usage[key_id] if t > cutoff]


def check_rate_limit(key_id: str, plan: str) -> None:
    """Raise if over limit."""
    day_limit, month_limit = PLAN_LIMITS.get(plan, (100, None))
    used_today = _get_usage_today(key_id)
    used_month = _get_usage_for_period(key_id, 30)

    if day_limit is not None and used_today >= day_limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily limit exceeded ({day_limit} requests/day). Upgrade for more.",
        )
    if month_limit is not None and used_month >= month_limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Monthly limit exceeded ({month_limit} requests/month). Upgrade for more.",
        )


def get_usage_stats(key_id: str, plan: str) -> dict:
    """Get usage stats for /usage endpoint."""
    day_limit, month_limit = PLAN_LIMITS.get(plan, (100, None))
    used_today = _get_usage_today(key_id)
    used_month = _get_usage_for_period(key_id, 30)
    return {
        "plan": plan,
        "used_today": used_today,
        "used_month": used_month,
        "limit_today": day_limit,
        "limit_month": month_limit,
        "remaining_today": (day_limit - used_today) if day_limit else None,
        "remaining_month": (month_limit - used_month) if month_limit else None,
    }
