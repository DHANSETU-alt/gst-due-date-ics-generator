#!/usr/bin/env python3
"""Generate a GST due-date calendar (.ics) from dates.json.

Zero runtime dependencies: Python standard library only.
No network access, no analytics, no trackers. Dates are standard due dates;
recheck on the GST portal for extensions. General information, not tax advice.

Examples:
    python3 gst_ics.py --year 2027 --filer monthly --out gst-2027.ics
    python3 gst_ics.py --year 2027 --filer qrmp-22 --out gst-2027-qrmp.ics
    python3 gst_ics.py --year 2027 --filer qrmp-24 --out gst-2027-qrmp24.ics
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

FILER_CHOICES = ("monthly", "qrmp-22", "qrmp-24")
DEFAULT_DATES_PATH = Path(__file__).resolve().parent / "dates.json"
DISCLAIMER = (
    "Recheck on GST portal https://www.gst.gov.in/ for extensions. "
    "General information, not tax advice."
)


def load_dates(path: Path = DEFAULT_DATES_PATH) -> dict:
    """Load the single-source date rules from dates.json."""
    with Path(path).open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict) or "filers" not in data:
        raise ValueError(f"Invalid dates file: {path}")
    return data


def escape_ics_text(text: str) -> str:
    """Escape a text value for an ICS property (RFC 5545)."""
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "\\n")
    )


def build_events(year: int, filer: str, dates: dict | None = None) -> list[dict]:
    """Build the sorted event list for one calendar year and filer type.

    Each event is a dict with: uid, title, date (datetime.date), description.
    UIDs are deterministic: same year/filer/rule/date always gives same UID.
    """
    if filer not in FILER_CHOICES:
        raise ValueError(f"filer must be one of {', '.join(FILER_CHOICES)}")
    if not 2000 <= year <= 2100:
        raise ValueError("year must be between 2000 and 2100")

    data = dates if dates is not None else load_dates()
    disclaimer = data.get("disclaimer", DISCLAIMER)
    try:
        rules = data["filers"][filer]["rules"]
    except (KeyError, TypeError) as exc:
        raise ValueError(f"No date rules found for filer: {filer}") from exc

    events: list[dict] = []
    for rule in rules:
        for month in rule["months"]:
            event_date = date(year, int(month), int(rule["day"]))
            description = f"{rule['description']} {disclaimer}".strip()
            uid = (
                f"{year}-{filer}-{rule['id']}-{event_date.isoformat()}"
                "@gst-due-date-ics-generator"
            )
            events.append(
                {
                    "uid": uid,
                    "title": rule["title"],
                    "date": event_date,
                    "description": description,
                }
            )

    events.sort(key=lambda event: (event["date"], event["uid"]))
    return events


def render_ics(year: int, filer: str, dates: dict | None = None) -> str:
    """Render the full ICS calendar text (CRLF line endings, RFC 5545)."""
    data = dates if dates is not None else load_dates()
    reminder_days = int(data.get("reminder_days_before", 3))
    events = build_events(year, filer, data)

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//DhanSetu//GST Due-Date ICS Generator//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:GST due dates {year} ({filer})",
    ]
    # Deterministic DTSTAMP so identical inputs produce identical files.
    dtstamp = f"{year}0101T000000Z"
    for event in events:
        start = event["date"]
        end = start + timedelta(days=1)
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{event['uid']}",
                f"DTSTAMP:{dtstamp}",
                f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}",
                f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}",
                f"SUMMARY:{escape_ics_text(event['title'])}",
                f"DESCRIPTION:{escape_ics_text(event['description'])}",
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                f"TRIGGER:-P{reminder_days}D",
                f"DESCRIPTION:{escape_ics_text(event['title'])}",
                "END:VALARM",
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a GST due-date .ics calendar (offline, no sign-up)."
    )
    parser.add_argument("--year", type=int, required=True, help="Calendar year, e.g. 2027")
    parser.add_argument(
        "--filer",
        choices=FILER_CHOICES,
        required=True,
        help="Filer type: monthly, qrmp-22 (22nd group) or qrmp-24 (24th group)",
    )
    parser.add_argument("--out", required=True, help="Output .ics file path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        ics_text = render_ics(args.year, args.filer)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    out_path = Path(args.out)
    # newline="" keeps the CRLF endings exactly as rendered.
    with out_path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(ics_text)
    count = ics_text.count("BEGIN:VEVENT")
    print(f"Wrote {count} events to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
