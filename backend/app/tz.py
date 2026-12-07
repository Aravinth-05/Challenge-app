from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def ist_today():
    """Current date in IST — the day boundary for all poll/streak logic."""
    return datetime.now(IST).date()
