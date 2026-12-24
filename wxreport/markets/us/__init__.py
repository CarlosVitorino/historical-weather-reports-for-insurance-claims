"""United States: NWS, GHCNh, NCEI Storm Events and SWDI (the original product, at the site root)."""
from pathlib import Path

from ... import report
from ...reporttypes import DEFAULT
from ..base import Market
from .emails import report_email


def gather(order: dict, root: Path):
    return report.gather(order["address"], order["loss_date"], lat=order["lat"], lon=order["lon"], root=root,
                         report_type=order["report_type"] or DEFAULT, event_time=order["event_time"])


MARKET = Market(code="us", name="United States", prefix="", currency="USD", languages=("en",),
                confirm_base="/order", status_base="/orders", gather=gather, render=report.build_pdf,
                report_email=report_email, primary=True)
