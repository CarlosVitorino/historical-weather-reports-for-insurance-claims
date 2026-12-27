"""The operator's details on every market's legal pages (from LEGAL_* settings), and the pieces those pages share.

Each market writes its own terms, privacy and refund pages: markets/<code>/legal.py.
"""
from html import escape

from . import SUPPORT_EMAIL
from .config import Settings

MAIL = f'<a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>'


def _owner(cfg: Settings) -> str:
    """The legal name, or "" while LEGAL_OWNER is unset: pages leave the line out rather than show a placeholder."""
    return escape(cfg.legal_owner)


def _draft(cfg: Settings) -> str:
    return "" if cfg.legal_owner and cfg.legal_address else '<p class="err">Draft: not yet reviewed.</p>'


def _address(cfg: Settings) -> str:
    """LEGAL_ADDRESS, lines separated by "|": "Musterstr. 1 | 10115 Berlin | Germany"."""
    if not cfg.legal_address:
        return ""
    parts = [x.strip() for x in cfg.legal_address.split("|") if x.strip()]
    return "<br>".join(escape(x) for x in parts)


def _block(*lines: str) -> str:
    """The lines that have a value, one per line (a missing name or address is left out, never a placeholder)."""
    return "<br>".join(x for x in lines if x)


def _run_by(cfg: Settings) -> str:
    """"name, address" on one line, or whichever of the two is set, or ""."""
    return ", ".join(x for x in (_owner(cfg), _address(cfg).replace("<br>", ", ")) if x)

