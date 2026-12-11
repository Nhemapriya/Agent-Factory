"""get_current_date: today's date in India Standard Time."""

from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


def get_current_date() -> dict:
    """Return today's date and weekday in India Standard Time (IST).

    Returns:
        A dict with date (YYYY-MM-DD) and weekday.
    """
    now = datetime.now(IST)
    return {"date": now.strftime("%Y-%m-%d"), "weekday": now.strftime("%A"), "timezone": "IST"}
