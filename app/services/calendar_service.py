"""
calendar_service.py
Διαβάζει events από Google Calendar μέσω iCal (χωρίς OAuth).
"""

import requests
import os
from datetime import date, datetime, timedelta
from icalendar import Calendar
import recurring_ical_events


def get_upcoming_events(days_ahead: int = 7) -> list[dict]:
    """
    Επιστρέφει events των επόμενων X ημερών.
    """
    url = os.getenv("GOOGLE_CALENDAR_ICAL", "")
    if not url:
        return []

    try:
        r = requests.get(url, timeout=8)
        r.raise_for_status()
        cal = Calendar.from_ical(r.content)

        today = date.today()
        end   = today + timedelta(days=days_ahead)

        events = recurring_ical_events.of(cal).between(
            datetime(today.year, today.month, today.day, 0, 0),
            datetime(end.year,   end.month,   end.day,   23, 59)
        )

        result = []
        for event in events:
            title = str(event.get("SUMMARY", "No title"))
            location = str(event.get("LOCATION", ""))

            # Start time
            dtstart = event.get("DTSTART").dt
            try:
                if hasattr(dtstart, "hour"):
                    start_date = dtstart.date() if hasattr(dtstart, "date") else dtstart
                    start_time = dtstart.strftime("%H:%M")
                    is_allday  = False
                else:
                    start_date = dtstart
                    start_time = ""
                    is_allday  = True
            except Exception:
                continue

            # Skip past events
            if start_date < today:
                continue

            # Days until event
            days_until = (start_date - today).days

            result.append({
                "title":      title,
                "date":       start_date.isoformat(),
                "time":       start_time,
                "location":   location,
                "is_allday":  is_allday,
                "days_until": days_until,
                "is_today":   days_until == 0,
                "is_tomorrow":days_until == 1,
            })

        # Sort by date
        return sorted(result, key=lambda x: x["date"])

    except Exception as e:
        print(f"Calendar error: {e}")
        return []
