"""The multi-day report for Belgian addresses (wxreport/multiday): RMI / KMI / IRM station data (CC BY 4.0), day by
day. The RMI publishes no warnings archive under an open licence, so the report has no warnings section."""
from datetime import date, timedelta
from pathlib import Path

from fastapi.responses import HTMLResponse

from ... import site
from ...multiday import TYPE
from ...multiday.days import daily
from ...multiday.model import Period, StationDays
from ...multiday.spec import AddressNotFound as MDNotFound, AddressServiceDown, Located, Spec
from ...report.model import Hour, Place, SourceNote
from ...report.sections import METRIC
from ...snapshot import ORDER_TIMEOUT, Snapshot, SourceUnavailable, report_id
from ...timewin import LocalDay, local_day
from . import HREFLANG, ID_PREFIX, LANGS, MIN_DATE, PATHS, TZ, geocode, path, price_text, rmi
from . import site as be_site

RENDER_VERSION = "be-md-1"     # bump whenever the multi-day report's content or layout changes (part of the ID)
PAGE = PATHS["multiday"]
CHUNK_DAYS = 8                 # RMI WFS requests: about 8 days of 10-minute rows each, so no response gets too large
LOCALE = {"fr": "fr_BE", "nl": "nl_BE", "en": "en_BE"}
SOURCES = [
    ("RMI / KMI / IRM, automatic weather stations (10 minutes)", "rmi_aws_10min",
     "https://opendata.meteo.be/geonetwork/srv/eng/catalog.search#/metadata/RMI_DATASET_AWS_10MIN"),
    ("RMI / KMI / IRM, synoptic stations (hourly)", "rmi_synop_data",
     "https://opendata.meteo.be/geonetwork/srv/eng/catalog.search#/metadata/RMI_DATASET_SYNOP"),
]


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
    return Located(loc.lat, loc.lon, loc.matched_address or address, loc.commune or "", TZ, loc.method)


def collect(snap: Snapshot, lat: float, lon: float, start, end) -> tuple[list[rmi.StationDay], list[str]]:
    """rmi.collect over a long period: the same stations, their rows read in chunks of CHUNK_DAYS days, each chunk its
    own snapshot entry. Never raises; a failed chunk leaves its days empty and is named in the notes."""
    notes: list[str] = []
    try:
        aws_st = snap.fetch_json(f"{rmi.NAME}_aws_station", *rmi._wfs("aws_station", "aws"))
        syn_st = snap.fetch_json(f"{rmi.NAME}_synop_station", *rmi._wfs("synop_station", "synop"))
    except (SourceUnavailable, ValueError) as e:
        return [], [f"RMI stations: {e}"]
    stations = rmi.nearest(rmi.parse_stations(aws_st, syn_st, start), lat, lon)
    days = {s.code: rmi.StationDay(s) for s in stations}
    failed: dict[str, int] = {}
    a, i = start, 0
    while a < end:
        b = min(a + timedelta(days=CHUNK_DAYS), end)
        window = f"timestamp DURING {rmi._iso(a)}/{rmi._iso(b)}"
        for net, parse, fields, layer in (("aws", rmi.parse_aws, rmi.AWS_FIELDS, "aws_10min"),
                                          ("synop", rmi.parse_synop, rmi.SYNOP_FIELDS, "synop_data")):
            codes = [s.code for s in stations if s.network == net]
            if not codes:
                continue
            try:
                data = snap.fetch_json(f"{rmi.NAME}_{layer}_{i}", *rmi._wfs(
                    layer, net, f"code IN ({','.join(codes)}) AND {window}", fields))
            except (SourceUnavailable, ValueError) as e:
                notes.append(f"RMI {layer} {a:%Y-%m-%d}: {e}")
                for c in codes:
                    failed[c] = failed.get(c, 0) + 1
                continue
            for code, rows in parse(data).items():
                if code in days:
                    days[code].obs += rows
        a, i = b, i + 1
    for d in days.values():
        d.obs = sorted({o.t: o for o in d.obs}.values(), key=lambda o: o.t)
        if not d.obs:
            d.status = "unavailable" if d.station.code in failed else "no_data"
    return [days[s.code] for s in stations], notes


def gather(order: dict, root: Path) -> Period:
    start, end = date.fromisoformat(order["loss_date"]), date.fromisoformat(order["end_date"])
    snap = Snapshot.open(request_of(order["address"], start.isoformat(), end.isoformat(), order["lat"], order["lon"]),
                         root=root)
    loc = geocode.locate(snap, order["address"], order["lat"], order["lon"])
    first, last = local_day(start, TZ), local_day(end, TZ)
    window = LocalDay(start, TZ, first.start_utc, last.end_utc)
    dates = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    found, notes = collect(snap, loc.lat, loc.lon, window.start_utc, window.end_utc)
    stations = []
    for sd in found:
        st = sd.station
        rows = sd.within(window.start_utc, window.end_utc)
        # Gusts and temperatures from every row (AWS: 10-minute values); rain from the hourly sums, so an hour
        # with too few 10-minute amounts counts as missing rather than as a smaller total.
        hours = [Hour(o.t, temp_c=o.temp_c, wind_ms=o.wind_ms, gust_ms=o.gust_ms) for o in rows]
        hourly = sd.hourly(window.start_utc, window.end_utc) if st.network == "aws" else []

        def precip(d, hourly=hourly, aws=st.network == "aws"):
            if not aws:
                return None, False
            day = local_day(d, TZ)
            amounts = [o.precip_mm for o in hourly if day.start_utc < o.t <= day.end_utc and o.precip_mm is not None]
            if not amounts:
                return None, False
            return round(sum(amounts), 1), len(amounts) < day.hours
        stations.append(StationDays(st.code, st.name, st.lat, st.lon, st.distance_km, st.bearing,
                                    network=f"RMI {st.network.upper()}", status=sd.status,
                                    days=daily(hours, dates, TZ, precip)))
    snap.freeze()
    rid = report_id(start.isoformat(), snap, RENDER_VERSION, prefix=f"{ID_PREFIX}M")
    sources = []
    for name, prefix, url in SOURCES:
        entries = [v for k, v in snap.sources.items() if k.startswith(prefix)]
        ok = bool(entries) and all(v.get("status") == "ok" for v in entries)
        sources.append(SourceNote(name, rmi.LICENCE, url, "ok" if ok else "unavailable"))
    return Period("be", rid, start, end, Place(loc.input_address, loc.matched_address, loc.lat, loc.lon, TZ),
                  stations, [], sources, notes)


def shell(cfg, lang: str, title: str, body: str, *, url: str = "", index: bool = False, description: str = "",
          map_assets: bool = False, refresh: int | None = None, alt: dict | None = None, jsonld: list | None = None):
    price = price_text(cfg.price_cents("be"), lang)
    alternates = [(HREFLANG[x], f"{cfg.base_url}{PAGE[x]}") for x in LANGS] if index else None
    return HTMLResponse(site.layout(title, body, refresh, lang=lang, locale=LOCALE[lang], url=url, index=index,
                                    jsonld=jsonld, map_assets=map_assets, alternates=alternates, home=path("home", lang),
                                    og_image=f"/static/be/exemple-{lang}-p1.webp", description=description,
                                    nav=be_site.nav(price, lang, alt), footer=be_site.footer(lang)))


CONSENT = {
    "fr": "Je demande la fourniture immédiate du relevé et je reconnais perdre mon droit de rétractation de 14 jours "
          "dès que le relevé m'est livré (article VI.53, 13°, du Code de droit économique).",
    "nl": "Ik vraag om het rapport meteen te leveren en erken dat ik mijn herroepingsrecht van 14 dagen verlies zodra "
          "het rapport geleverd is (artikel VI.53, 13°, van het Wetboek van economisch recht).",
    "en": "I ask for the report to be delivered immediately and I acknowledge that I lose my 14-day right of "
          "withdrawal once it is delivered (article VI.53, 13° of the Belgian Code of Economic Law).",
}
CONSENT_ERROR = {
    "fr": "Pour recevoir le relevé immédiatement, cochez la case : la fourniture immédiate met fin au droit de "
          "rétractation.",
    "nl": "Vink het vakje aan om het rapport meteen te krijgen: onmiddellijke levering beëindigt het herroepingsrecht.",
    "en": "To receive the report now, tick the box: immediate delivery ends the right of withdrawal.",
}

USES = {
    "fr": (
        ("Retard de chantier", "Entrepreneurs, maîtres d'ouvrage",
         "Comptez les jours de pluie, de gel ou de vent qu'un entrepreneur invoque, ou vérifiez-les, jour par jour aux "
         "stations de l'IRM les plus proches."),
        ("Tempêtes en série", "Assurés, experts, courtiers",
         "Quand les tempêtes se suivent, comme Dudley, Eunice puis Franklin en février 2022, voyez la rafale la plus "
         "forte de chaque jour face au seuil de 100 km/h."),
        ("Humidité, infiltration", "Propriétaires, locataires, syndics",
         "Après une période pluvieuse, voyez la pluie de chaque jour, pas seulement celle du jour où l'infiltration a "
         "été découverte."),
        ("Date du sinistre incertaine", "Assurés, experts",
         "Parcourez les semaines autour de la découverte des dégâts pour retrouver le jour du sinistre."),
    ),
    "nl": (
        ("Vertraging op de werf", "Aannemers, bouwheren",
         "Tel de dagen regen, vorst of wind die een aannemer inroept, of controleer ze, dag per dag aan de dichtstbijzijnde "
         "KMI-stations."),
        ("Stormen na elkaar", "Verzekerden, experts, makelaars",
         "Als stormen elkaar opvolgen, zoals Dudley, Eunice en Franklin in februari 2022, ziet u de sterkste windstoot "
         "van elke dag naast de drempel van 100 km/u."),
        ("Vocht, insijpeling", "Eigenaars, huurders, syndici",
         "Na een natte periode ziet u de neerslag van elke dag, niet alleen van de dag waarop de insijpeling ontdekt "
         "werd."),
        ("Onzekere schadedatum", "Verzekerden, experts",
         "Bekijk de weken rond de ontdekking van de schade om de dag van het schadegeval terug te vinden."),
    ),
    "en": (
        ("Building site delays", "Contractors, project owners",
         "Count the days of rain, frost or wind a contractor claims, or check them, day by day at the nearest RMI "
         "stations."),
        ("Storms one after another", "Policyholders, loss adjusters, brokers",
         "When storms follow each other, as Dudley, Eunice and Franklin did in February 2022, see each day's strongest "
         "gust against the 100 km/h threshold."),
        ("Damp, water coming in", "Owners, tenants, building managers",
         "After a wet spell, see the rain of every day, not only the day the water was found."),
        ("Unsure of the date of loss", "Policyholders, loss adjusters",
         "Read the weeks around the day the damage was found to work out the day it happened."),
    ),
}

OTHERS = {
    "fr": (
        ("Les données ouvertes de l'IRM", "Gratuit, votre temps",
         "Des tableaux bruts par station : à vous de trouver la bonne station et de compter les jours."),
        ("Une attestation de l'IRM", "62 € HTVA",
         "Le document officiel de l'Institut, sur demande, pour une date et un lieu."),
        ("Les certificats privés", "À partir de 29 €",
         "Des attestations en ligne, en général pour un seul jour."),
    ),
    "nl": (
        ("De open data van het KMI", "Gratis, uw tijd",
         "Ruwe tabellen per station: u zoekt zelf het juiste station en telt zelf de dagen."),
        ("Een attest van het KMI", "62 € excl. btw",
         "Het officiële document van het Instituut, op aanvraag, voor één datum en één plaats."),
        ("Private attesten", "Vanaf 29 €",
         "Attesten online, meestal voor één dag."),
    ),
    "en": (
        ("The RMI's open data", "Free, your time",
         "Raw tables station by station: you find the right station and count the days yourself."),
        ("An RMI certificate", "€62 excl. VAT",
         "The Institute's official document, on request, for one date and one place."),
        ("Private certificates", "From €29",
         "Online certificates, usually for a single day."),
    ),
}

STORY = {"fr": "Les tempêtes Dudley, Eunice et Franklin à Gand", "nl": "De stormen Dudley, Eunice en Franklin in Gent",
         "en": "Storms Dudley, Eunice and Franklin in Ghent"}

SPEC = Spec(market="be", langs=LANGS, paths=PAGE, min_date=MIN_DATE, units=METRIC, locate=locate, gather=gather,
            shell=shell, price_text=price_text, report_langs=LANGS, warnings=False, eu=True, consent=CONSENT,
            consent_error=CONSENT_ERROR, consent_event=("consent_be", "VI.53 13° waiver accepted"),
            terms=dict(PATHS["terms"]), checkout_path="paiement", map_cfg=be_site.map_cfg,
            single=dict(PATHS["home"]), single_price=lambda cfg, lang: price_text(cfg.price_cents("be"), lang),
            sources="RMI / KMI / IRM open data, CC BY 4.0", lat_ph="51.05360", lon_ph="3.72240", uses=USES,
            others=OTHERS, story=STORY, source_names="IRM · KMI")
