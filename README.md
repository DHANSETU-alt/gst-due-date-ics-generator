# GST Due-Date ICS Generator

Generate a GST deadline calendar (`.ics`) for Indian small businesses — GSTR-1,
GSTR-3B, QRMP (IFF, PMT-06, 22nd/24th groups) and GSTR-9/9C — and import it into
Google Calendar, Outlook or Apple Calendar. Free, offline, no sign-up, no data
leaves your machine.

## Quick start
```bash
python3 gst_ics.py --year 2027 --filer monthly --out gst-2027.ics
python3 gst_ics.py --year 2027 --filer qrmp-22 --out gst-2027-qrmp.ics
```

## Dates included (standard due dates)
GSTR-1 monthly 11th · GSTR-3B monthly 20th · QRMP GSTR-1 13th after quarter ·
QRMP GSTR-3B 22nd/24th by state group · IFF 13th (optional) · PMT-06 25th ·
GSTR-9/9C 31 December. Every event reminds you 3 days early.

> **Recheck on the GST portal** (https://www.gst.gov.in/) for extensions before
> relying on any date. General information, not tax advice.

## Prefer no code?
Use the free hosted version — GST deadline calendar, due-date pages and calculators,
no sign-up: https://dhansetuhub.in/gst-deadline-calendar/?utm_source=github&utm_medium=repo&utm_campaign=plan_d_github_gst_ics

## Support
Questions: support@dhansetuhub.in · Security reports: see SECURITY.md

---
This tool is free. If it saved you time, you can
[🍵 Buy me a tea](https://dhansetuhub.in/donate/?utm_source=github&utm_medium=repo&utm_campaign=tea_after_github_gst_ics)
— optional, any amount. The tools stay free either way.

MIT licence.
