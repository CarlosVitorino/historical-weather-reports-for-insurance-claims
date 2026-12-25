"""United States: NWS, GHCNh, NCEI Storm Events and SWDI (the original product, at the site root)."""

ID_PREFIX = "WE"                           # report IDs: WE-<loss date>-<12 hex>

# Bump whenever report content or layout changes: it is part of the report ID, so one ID is one exact PDF.
RENDER_VERSION = "7"

MULTIDAY_PATH = "/reports/multi-day"        # the multi-day report (multiday.py)
