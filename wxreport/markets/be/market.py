"""The Belgian market: how fulfilment, checkout and email reach the Belgian report."""
from pathlib import Path

from . import HOMES, HREFLANG, LANGS, PATHS, PREFIX, report, standard
from ..base import Market
from ...report.sections import METRIC
from .emails import report_email


def gather(order: dict, root: Path):
    return report.gather(order["address"], order["loss_date"], lat=order["lat"], lon=order["lon"], root=root,
                         report_type_value=order["report_type"])


def setup_check(cfg) -> tuple[list[str], list[str]]:
    """Belgium on sale: its legal notice must name the web host, and consumer mediation should be named."""
    problems, warns = [], []
    if not cfg.legal_host:
        problems.append("LEGAL_HOST must be set for Belgium: /be/mentions-legales must name the web host, and the "
                        "Belgian legal pages say they are drafts until it is")
    if not cfg.legal_mediator:
        warns.append("Belgium: LEGAL_MEDIATOR is empty, so /be/conditions points buyers to the federal Consumer "
                     "Mediation Service (the residual body). Join a sector mediator if one applies, and set it")
    return problems, warns


MARKET = Market(code="be", name="Belgium", prefix=PREFIX, currency="EUR", languages=LANGS,
                confirm_base=f"{PREFIX}/commande", status_base=f"{PREFIX}/commandes", gather=gather,
                render=report.build_pdf, report_email=report_email,
                prices_include_tax=True, setup_check=setup_check,
                standard=standard.build, units=METRIC,
                package=__package__, homes=tuple((HREFLANG[lang], HOMES[lang]) for lang in LANGS),
                private_paths=(f"{PREFIX}/commande/", f"{PREFIX}/commandes/",
                               *(PATHS["check"][lang] for lang in LANGS)))
