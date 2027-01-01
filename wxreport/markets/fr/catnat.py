"""Arrêtés de catastrophe naturelle for a commune, from Géorisques (Ministère de la Transition écologique).

GET https://georisques.gouv.fr/api/v1/gaspar/catnat?code_insee=33063&page_size=100 →
{"data": [{"code_national_catnat", "date_debut_evt", "date_fin_evt", "date_publication_arrete",
           "date_publication_jo", "libelle_risque_jo", "code_insee", "libelle_commune"}, ...]}

Wind ("tempête") is covered by the home policy's own storm guarantee and is normally NOT a catastrophe naturelle;
floods, mudslides and similar are. The report lists recognitions whose event period includes the date, as context.
"""
from dataclasses import dataclass
from datetime import date, datetime

from ...snapshot import Snapshot, SourceUnavailable

URL = "https://georisques.gouv.fr/api/v1/gaspar/catnat"
ATTRIBUTION = "Géorisques, base GASPAR (arrêtés de catastrophe naturelle) — Licence Ouverte / Etalab 2.0"


@dataclass(frozen=True)
class Arrete:
    code: str
    risk: str
    start: date | None
    end: date | None
    arrete: date | None
    jo: date | None


def _d(s) -> date | None:
    if not s:
        return None
    s = str(s)[:10]
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def collect(snap: Snapshot, citycode: str | None, day: date, margin_days: int = 3) -> tuple[list[Arrete], str | None]:
    """Recognitions for the commune whose event period touches day ± margin_days. (list, note)."""
    if not citycode:
        return [], "Commune inconnue : la base des catastrophes naturelles n'a pas été consultée."
    try:
        data = snap.fetch_json("georisques_catnat", URL, {"code_insee": citycode, "page": 1, "page_size": 100})
    except SourceUnavailable:
        return [], "Géorisques indisponible au moment de la production du relevé : arrêtés non consultés."
    out = []
    for x in data.get("data") or []:
        a = Arrete(str(x.get("code_national_catnat") or ""), str(x.get("libelle_risque_jo") or ""),
                   _d(x.get("date_debut_evt")), _d(x.get("date_fin_evt")), _d(x.get("date_publication_arrete")),
                   _d(x.get("date_publication_jo")))
        if a.start is None:
            continue
        end = a.end or a.start
        if (a.start - day).days <= margin_days and (day - end).days <= margin_days:
            out.append(a)
    total = data.get("results")
    note = None if out else (f"Aucun arrêté de catastrophe naturelle pour cette commune autour de cette date "
                             f"({'aucune reconnaissance' if not total else (str(total) + (' reconnaissance' if total == 1 else ' reconnaissances'))} au total pour la commune).")
    return sorted(out, key=lambda a: (a.start, a.code)), note
