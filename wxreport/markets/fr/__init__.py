"""France: Météo-France, COMEPHORE, vigilance and Géorisques (weatherevidence.com/fr, in French and English)."""
from pathlib import Path

from ...fr import PREFIX, report
from ..base import Market
from .emails import report_email


def gather(order: dict, root: Path):
    return report.gather(order["address"], order["loss_date"], lat=order["lat"], lon=order["lon"], root=root,
                         report_type=order["report_type"])


MARKET = Market(code="fr", name="France", prefix=PREFIX, currency="EUR", languages=("fr", "en"),
                confirm_base=f"{PREFIX}/commande", status_base=f"{PREFIX}/commandes", gather=gather,
                render=report.build_pdf, report_email=report_email)
