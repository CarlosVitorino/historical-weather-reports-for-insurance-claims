"""Search-facing pages (guides, method, legal) as data, shared by every market; each market writes its own in
markets/<code>/content.py. Wording rules (docs/reports/Competitor SEO and ads positioning.md): never call the report
certified, official, a government report, court-admissible or proof; say what it shows and where each number comes from.
"""
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Page:
    path: str
    title: str          # <title>: the query first, brand last
    h1: str
    eyebrow: str
    description: str    # meta description, ~150 characters
    updated: date
    body: str
    guide: bool = False
    recent_storms: bool = False   # show the latest storms from Storm Reports under the body
    parent: tuple[str, str] | None = None   # (name, path) of the section above it, for the breadcrumb


def _a(href: str, text: str) -> str:
    return f'<a href="{href}" rel="noopener" target="_blank">{text}</a>'

