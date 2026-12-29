"""The multi-day report for French addresses (wxreport/multiday): Météo-France hourly station data and vigilance
bulletins, day by day. Same wording rule as the rest of the French site: never "certificat" or "officiel"."""
import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests
from fastapi.responses import HTMLResponse

from ... import site
from ...multiday import TYPE
from ...multiday.days import daily
from ...multiday.model import Period, StationDays
from ...multiday.spec import AddressNotFound as MDNotFound, AddressServiceDown, Located, Spec
from ...report.model import Hour, Place, SourceNote, Warning
from ...report.sections import METRIC
from ...report.sources import status_in
from ...snapshot import ORDER_TIMEOUT, Snapshot, SourceUnavailable, report_id
from ...timewin import LocalDay, local_day
from . import EN_PREFIX, ID_PREFIX_FR, MIN_DATE, MULTIDAY_PATHS, PREFIX, TZ, home, meteofrance, price_text
from . import geocode, vigilance
from . import site as fr_site
from .departements import near
from .standard import ETALAB

RENDER_VERSION = "fr-md-1"     # bump whenever the multi-day report's content or layout changes (part of the ID)
PATHS = MULTIDAY_PATHS
VIGILANCE = f"{vigilance.NAME}_periode"
SOURCES = [
    ("Météo-France, données climatologiques horaires", meteofrance.PREFIX,
     "https://meteo.data.gouv.fr/datasets/donnees-climatologiques-de-base-horaires"),
    ("Météo-France, vigilance météorologique", VIGILANCE, "https://vigilance.meteofrance.fr"),
]
DESCRIPTION = {"fr": "Relevés météo pour une adresse en France.", "en": "Weather reports for an address in France."}


def request_of(address: str, start: str, end: str, lat, lon) -> dict:
    return {"address": address, "date": start, "lat": lat, "lon": lon, "report_type": TYPE, "event_time": end}


def locate(root: Path, address: str, lat: float | None, lon: float | None) -> Located:
    snap = Snapshot.open(request_of(address, "locate", "", lat, lon), root=root)
    try:
        loc = geocode.locate(snap, address, lat, lon, timeout=ORDER_TIMEOUT)
    except geocode.AddressNotFound as e:
        raise MDNotFound(address) from e
    except SourceUnavailable as e:
        raise AddressServiceDown(str(e)) from e
    return Located(loc.lat, loc.lon, loc.matched_address or address, loc.city or "", TZ, loc.method)


def vigilance_period(snap: Snapshot, dep: str | None, window: LocalDay) -> tuple[list[Warning], str | None, bool]:
    """Vigilance colours yellow and above in force in the département over the whole period (the day before the
    first day too: a bulletin issued then covers it). Returns (warnings, note, read)."""
    first = window.day
    if dep is None:
        return [], "vigilance: no département for this address", False
    if window.end_utc.date() < vigilance.FIRST_DAY:
        return [], "vigilance: the public archive starts on 28 November 2022", False
    entry = snap.sources.get(VIGILANCE)
    if entry is None and not (snap.frozen_at or snap.offline):
        bulletins, urls = [], []
        d = max(first - timedelta(days=1), vigilance.FIRST_DAY)
        last = (window.end_utc - timedelta(seconds=1)).astimezone(window.start_utc.tzinfo).date()
        try:
            while d <= last:
                for base in vigilance._bulletin_dirs(d):
                    url = f"{base}/CDP_CARTE_EXTERNE.json"

                    def fetch(url=url):
                        r = requests.get(url, timeout=60, headers={"User-Agent": meteofrance.USER_AGENT})
                        r.raise_for_status()
                        return r.content
                    raw = meteofrance._retry(fetch)
                    bulletins.append(vigilance._extract(json.loads(raw), dep))
                    urls.append({"url": url, "sha256": hashlib.sha256(raw).hexdigest()})
                d += timedelta(days=1)
        except (requests.RequestException, ValueError, KeyError, SyntaxError) as e:
            snap.record_error(VIGILANCE, f"{meteofrance.BUCKET}/{vigilance.ROOT}", f"{type(e).__name__}: {e}")
        else:
            body = json.dumps({"dep": dep, "bulletins": bulletins}, ensure_ascii=False, sort_keys=True).encode()
            snap.put(VIGILANCE, body, url=f"{meteofrance.BUCKET}/{vigilance.ROOT}",
                     retrieved_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                     params={"departement": dep, "bulletins": urls})
    body = snap.read(VIGILANCE)
    if body is None:
        return [], "vigilance archive unavailable", False
    v = vigilance.in_force(json.loads(body)["bulletins"], dep, window)
    if not v.available:
        return [], "vigilance: no archived bulletin covers the period", False
    return [Warning(f"vigilance {vigilance.COLOURS[s.colour]} {p.name}", "Météo-France", s.start, s.end,
                    level=vigilance.COLOURS[s.colour]) for p in v.phenomena for s in p.spells], None, True


def gather(order: dict, root: Path) -> Period:
    start, end = date.fromisoformat(order["loss_date"]), date.fromisoformat(order["end_date"])
    snap = Snapshot.open(request_of(order["address"], start.isoformat(), end.isoformat(), order["lat"], order["lon"]),
                         root=root)
    loc = geocode.locate(snap, order["address"], order["lat"], order["lon"])
    first, last = local_day(start, TZ), local_day(end, TZ)
    window = LocalDay(start, TZ, first.start_utc, last.end_utc)
    dates = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    deps = near(loc.lat, loc.lon, loc.dep)
    notes: list[str] = []
    try:
        found, mf_notes = meteofrance.collect(snap, loc.lat, loc.lon, deps, window.start_utc, window.end_utc)
        notes += mf_notes
    except SourceUnavailable as e:
        found = []
        notes.append(str(e))
    stations = []
    for sd in found:
        st = sd.station
        hours = []
        for h in sd.within(window.start_utc, window.end_utc):
            if h.gust_at and h.fxi is not None:     # the gust's own minute, when the file gives it
                hours += [Hour(h.t, temp_c=h.temp, wind_ms=h.ff, precip_mm=h.rr1), Hour(h.gust_at, gust_ms=h.fxi)]
            else:
                hours.append(Hour(h.t, temp_c=h.temp, wind_ms=h.ff, gust_ms=h.fxi, precip_mm=h.rr1))
        stations.append(StationDays(st.num, st.name, st.lat, st.lon, st.distance_km, st.bearing,
                                    network="Météo-France", days=daily(sorted(hours, key=lambda h: h.t), dates, TZ)))
    warns, note, read = vigilance_period(snap, loc.dep, window)
    if note:
        notes.append(note)
    snap.freeze()
    rid = report_id(start.isoformat(), snap, RENDER_VERSION, prefix=f"{ID_PREFIX_FR}M")
    sources = [SourceNote(name, ETALAB, url, status_in(snap, prefix) if read or prefix != VIGILANCE else "unavailable",
                          "" if read or prefix != VIGILANCE else (note or ""))
               for name, prefix, url in SOURCES]
    return Period("fr", rid, start, end, Place(loc.input_address, loc.matched_address, loc.lat, loc.lon, TZ),
                  stations, warns, sources, notes)


def shell(cfg, lang: str, title: str, body: str, *, url: str = "", index: bool = False, description: str = "",
          map_assets: bool = False, refresh: int | None = None, alt: dict | None = None, jsonld: list | None = None):
    price = price_text(cfg.price_cents("fr"), lang)
    alternates = [("fr-FR", f"{cfg.base_url}{PATHS['fr']}"), ("en-FR", f"{cfg.base_url}{PATHS['en']}")] \
        if index else None
    return HTMLResponse(site.layout(title, body, refresh, description=description or DESCRIPTION[lang],
                                    map_assets=map_assets, url=url, index=index, jsonld=jsonld, lang=lang,
                                    nav=fr_site.nav(price, lang, alt), footer=fr_site.footer(lang), home=home(lang),
                                    alternates=alternates))


CONSENT = {
    "fr": "Je demande la fourniture immédiate du relevé et je reconnais perdre mon droit de rétractation dès qu'il "
          "m'est livré (article L221-28 13° du Code de la consommation).",
    "en": "I ask for the report to be delivered immediately and I acknowledge that I lose my right of withdrawal once "
          "it is delivered (article L221-28 13° of the French Consumer Code).",
}
CONSENT_ERROR = {
    "fr": "Pour recevoir le relevé immédiatement, cochez la case : la fourniture immédiate met fin au droit de "
          "rétractation.",
    "en": "To receive the report now, tick the box: immediate delivery ends the right of withdrawal.",
}

USES = {
    "fr": (
        ("Retard de chantier pour intempéries", "Entreprises du bâtiment, maîtres d'ouvrage",
         "Le CCAG-Travaux (article 19) prolonge le délai pour les jours d'intempéries au-delà de ceux prévus au marché. "
         "Comptez-les jour par jour aux stations Météo-France les plus proches."),
        ("Maison en construction (CCMI)", "Particuliers face à leur constructeur",
         "Votre constructeur justifie un retard par des intempéries ? Vérifiez chaque jour qu'il annonce avec les "
         "mesures officielles."),
        ("Dégât des eaux, infiltration", "Propriétaires, locataires, syndics",
         "Une fuite ou une infiltration après une période pluvieuse : la pluie de chaque jour de la période, pas "
         "seulement celle du jour de la découverte."),
        ("Tempêtes à répétition", "Assurés, experts, gestionnaires de sinistres",
         "Ciarán puis Domingos en novembre 2023 : quand les coups de vent se suivent, toute la période, avec les "
         "vigilances en vigueur."),
    ),
    "en": (
        ("Building delays caused by bad weather", "Builders, project owners",
         "France's public works terms (CCAG-Travaux, article 19) extend the deadline for bad-weather days beyond those "
         "the contract allows. Count them day by day at the nearest Météo-France stations."),
        ("A house under construction (CCMI)", "Homeowners and their builder",
         "Your builder blames the weather for a delay? Check every day they claim against the official measurements."),
        ("Water damage, leaks", "Owners, tenants, building managers",
         "A leak or water coming in after a wet spell: the rain of every day of the spell, not only the day the damage "
         "was found."),
        ("Storms one after another", "Policyholders, loss adjusters",
         "Ciarán then Domingos in November 2023: when storms follow each other, the whole period, with the weather "
         "warnings in force."),
    ),
}

OTHERS = {
    "fr": (
        ("Les données publiques de Météo-France", "Gratuit, votre temps",
         "Des fichiers bruts par station et par département : à vous de trouver la bonne station et de compter les "
         "jours."),
        ("Les certificats d'intempéries en ligne", "Environ 40 € HT le mois",
         "Un mois de données à la station choisie par le prestataire, livré sous un jour ouvré."),
        ("Une expertise météo", "Sur devis, plusieurs jours",
         "L'avis d'un expert, pour un litige qui va jusqu'au tribunal."),
    ),
    "en": (
        ("Météo-France's public data", "Free, your time",
         "Raw files by station and by département: you find the right station and count the days yourself."),
        ("Online bad-weather certificates", "About €40 excl. VAT a month",
         "One month of data at a station the provider picks, delivered within a business day."),
        ("A weather expert", "On quote, several days",
         "An expert's opinion, for a dispute that goes to court."),
    ),
}

STORY = {"fr": "La tempête Ciarán à Brest, et les semaines pluvieuses autour",
         "en": "Storm Ciarán in Brest, and the wet weeks around it"}

SPEC = Spec(market="fr", langs=("fr", "en"), paths=PATHS, min_date=MIN_DATE, units=METRIC, locate=locate,
            gather=gather, shell=shell, price_text=price_text, report_langs=("fr", "en"), warnings=True, eu=True,
            consent=CONSENT, consent_error=CONSENT_ERROR, consent_event=("consent_fr", "L221-28 13° waiver accepted"),
            terms={"fr": f"{PREFIX}/cgv", "en": f"{EN_PREFIX}/terms"}, checkout_path="paiement",
            single={"fr": PREFIX, "en": EN_PREFIX},
            single_price=lambda cfg, lang: price_text(cfg.price_cents("fr"), lang),
            sources="Météo-France, Licence Ouverte / Etalab 2.0", lat_ph="48.39040", lon_ph="-4.48610", uses=USES,
            others=OTHERS, story=STORY, source_names="Météo-France")

