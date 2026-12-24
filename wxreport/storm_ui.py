"""Page parts both markets' storm pages use: the stat tiles, the filter icon, the table page size."""
from html import escape


def tiles(items: list[tuple[str, str, str]]) -> str:
    cells = "".join(f"<div><dt>{escape(k)}</dt><dd><b>{escape(v)}</b><span>{escape(sub)}</span></dd></div>"
                    for k, v, sub in items)
    return f'<dl class="sr-tiles">{cells}</dl>'


FILTER_ICON = ('<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M7 12h10M10 18h4" '
               'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>')


PAGE_SIZE = 50
