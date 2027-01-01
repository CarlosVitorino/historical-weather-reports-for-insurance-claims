"""The French market: how fulfilment, checkout and email reach the French report."""
import os
from pathlib import Path

from . import EN_PREFIX, PREFIX, report
from ..base import Market
from ...report.sections import METRIC
from . import standard
from .emails import report_email


def gather(order: dict, root: Path):
    return report.gather(order["address"], order["loss_date"], lat=order["lat"], lon=order["lon"], root=root,
                         report_type=order["report_type"])


def setup_check(cfg) -> tuple[list[str], list[str]]:
    """France on sale: its legal pages and storm pages need their own settings."""
    problems, warns = [], []
    if not cfg.legal_host:
        problems.append("LEGAL_HOST must be set for France: /fr/mentions-legales must name the web host, and the "
                        "French legal pages say 'Projet' until it is")
    if not cfg.legal_mediator:
        warns.append("France: LEGAL_MEDIATOR is empty, so /fr/cgv says no consumer mediation is offered. Selling to "
                     "French consumers requires a mediator (Code de la consommation L612-1): join one and set it")
    if os.environ.get("FR_WIND_SYNC", "0").strip() not in ("1", "true", "yes"):
        warns.append("France: FR_WIND_SYNC=0, so /fr/tempetes says its data is loading until `wxreport fr-wind "
                     "sync` has run")
    return problems, warns


MARKET = Market(code="fr", name="France", prefix=PREFIX, currency="EUR", languages=("fr", "en"),
                confirm_base=f"{PREFIX}/commande", status_base=f"{PREFIX}/commandes", gather=gather,
                render=report.build_pdf, report_email=report_email,
                prices_include_tax=True, setup_check=setup_check,
                standard=standard.build, units=METRIC,
                package=__package__, homes=(("fr-FR", PREFIX), ("en-FR", EN_PREFIX)),
                private_paths=(f"{PREFIX}/commande/", f"{PREFIX}/commandes/", f"{PREFIX}/verifier", f"{EN_PREFIX}/check", f"{PREFIX}/alerte/"))
