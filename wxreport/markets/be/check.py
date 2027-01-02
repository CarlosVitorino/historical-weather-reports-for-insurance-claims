"""The free check for Belgium: an address and a date in, a short answer out, then the paid report.

It reads the RMI stations around the address, live, from the same open-data service the report reads (rmi.collect),
and keeps the answer on disk (data/be_check) so a second look at the same place and day is instant. It shows the
headline: did the nearest RMI station reach the 100 km/h of the Royal Decree, and the day in rounded figures
(check.Result). The report keeps what makes it a document: the exact gusts and their times, every station with its
direction, the map, the hour-by-hour curve, the RMI rows as published, the PDF.
"""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from ...check import (MM_EDGES, ROWS, Page, Result, Scale, Words, amount, band, check_href,
                      form as check_form)
from ...snapshot import Snapshot
from ...timewin import local_day
from . import LOWER_KMH, MIN_DATE, NEAR_KM, PATHS, THRESHOLD_KMH, TZ, path as page_path, rmi, tx
from .fmt import Fmt

API = "/api/be"
LOCALES = {"fr": "fr-BE", "nl": "nl-BE", "en": "en-GB"}
WEEKDAYS_SHORT = {"fr": "lun.,mar.,mer.,jeu.,ven.,sam.,dim.", "nl": "ma,di,wo,do,vr,za,zo",
                  "en": "Mon,Tue,Wed,Thu,Fri,Sat,Sun"}


def path(lang: str) -> str:
    return PATHS["check"][lang]


def part_path(lang: str) -> str:
    return path(lang) + tx(lang)("/resultat", "/resultaat", "/result")


def yesterday() -> date:
    return date.today() - timedelta(days=1)


def words(lang: str) -> Words:
    t = tx(lang)
    return Words(t("Adresse du sinistre", "Adres van de schade", "Address of the loss"),
                 t("Rue de la Loi 16, Bruxelles", "Veldstraat 1, Gent", "Rue de la Loi 16, Brussels"),
                 t("Date", "Datum", "Date"), t("Vérifier gratuitement", "Gratis controleren", "Check for free"),
                 t("Gratuit, sans inscription.", "Gratis, zonder registratie.", "Free, no sign-up."),
                 t("Voir un exemple de relevé", "Bekijk een voorbeeldrapport", "View a sample report"),
                 f"{page_path('home', lang)}#exemple",
                 t("ou commander directement", "of meteen bestellen", "or order directly"), LOCALES[lang])


def box_form(lang: str, day: date | None = None, where_: str = "") -> str:
    """The check's form inside a page."""
    return check_form(path(lang), words(lang), API, day=day, variant="box", max_day=yesterday(), min_day=MIN_DATE,
                      address_ph=tx(lang)(f"Votre adresse à {where_}", f"Uw adres in {where_}", f"Your address in {where_}") if where_ else "")


def hero(lang: str, order_href: str = "") -> str:
    return check_form(path(lang), words(lang), API, variant="hero", max_day=yesterday(), min_day=MIN_DATE,
                      order_href=order_href)


def plain(lang: str, address: str = "", day: date | None = None) -> str:
    return check_form(path(lang), words(lang), API, variant="plain", max_day=yesterday(), min_day=MIN_DATE,
                      address=address, day=day)


# -- numbers -------------------------------------------------------------------------------------------------------
def read(root: Path, lat: float, lon: float, day: date, now: datetime | None = None) -> list[rmi.StationDay]:
    """The stations around the point, day before to day after, cached under root. A window that runs into the
    present is keyed by the hour, so it is read again as data arrives; a failed read is retried next time."""
    now = now or datetime.now(timezone.utc)
    start = local_day(day - timedelta(days=1), TZ).start_utc
    end = min(local_day(day + timedelta(days=1), TZ).end_utc, now)
    live = end >= now - timedelta(minutes=1)
    req = {"address": f"check {lat:.3f},{lon:.3f}", "date": day.isoformat(), "lat": round(lat, 3),
           "lon": round(lon, 3), "report_type": "be-check", "event_time": now.strftime("%Y%m%d%H") if live else None}
    snap = Snapshot.open(req, root=root)
    stations, _ = rmi.collect(snap, lat, lon, start, end.replace(second=0, microsecond=0))
    return stations


def kmh(ms: float) -> int:
    return int(round(ms * 3.6))


def summary(sds: list[rmi.StationDay], day: date) -> dict:
    w = local_day(day, TZ)
    s, e = w.start_utc, w.end_utc
    peaks = [(sd, sd.peak_gust(s, e)) for sd in sds]
    peaks = [(sd, p) for sd, p in peaks if p is not None]
    out = {"nearest": None, "nearest_kmh": None, "top": None, "top_kmh": None, "n": 0, "n_storm": 0,
           "rain": None, "rain_st": None, "tmin": None, "tmax": None, "t_st": None, "any": bool(peaks),
           "gust_sts": [sd.station for sd, _ in peaks if sd.station.distance_km <= NEAR_KM * 2]}
    if peaks:
        sd, p = peaks[0]
        out["nearest"], out["nearest_kmh"] = sd.station, kmh(p.gust_ms)
        near = [(sd, p) for sd, p in peaks if sd.station.distance_km <= NEAR_KM] or peaks[:1]
        top_sd, top_p = max(near, key=lambda x: x[1].gust_ms)
        out["top"], out["top_kmh"] = top_sd.station, kmh(top_p.gust_ms)
        out["n"] = len(near)
        out["n_storm"] = sum(1 for _, p in near if kmh(p.gust_ms) >= THRESHOLD_KMH)
    for sd in sds:
        total, _ = sd.precip(s, e)
        if total is not None:
            out["rain"], out["rain_st"] = total, sd.station
            break
    for sd in sds:
        tt = sd.temps(s, e)
        if tt and len(sd.within(s, e)) >= 18:
            out["tmin"], out["tmax"], out["t_st"] = tt[0].temp_c, tt[1].temp_c, sd.station
            out["any"] = True
            break
    out["any"] = out["any"] or out["rain_st"] is not None
    return out


def _rain(v: float) -> str:
    return "0 mm" if v < 0.05 else f"{amount(v, MM_EDGES)} mm"


def _deg(v: float) -> str:
    s = f"{v:.0f}"
    return "0" if s == "-0" else s


def result(sds: list[rmi.StationDay], lat: float, lon: float, day: date, address: str, lang: str,
           today: date | None = None) -> Result:
    t, f = tx(lang), Fmt(lang)
    today = today or date.today()
    if not sds:
        return _none(lang, "down")
    days = [d for d in (day - timedelta(days=1), day, day + timedelta(days=1)) if d < today]
    by_day = {d: summary(sds, d) for d in days}
    s = by_day[day]
    if not s["any"]:
        return _none(lang, "empty")
    u = f.speed_unit

    def strip_value(x: dict) -> str:
        bits = [f"{band(x['nearest_kmh'])} {u}"] if x["nearest_kmh"] is not None else []
        if x["rain"] is not None:
            bits.append(_rain(x["rain"]))
        return " · ".join(bits) or "—"
    strip = [(f"{WEEKDAYS_SHORT[f.lang].split(',')[d.weekday()]} {d.day} {f.t('months_short').split(',')[d.month - 1]}",
              strip_value(x), check_href(path(lang), address, d, lat, lon), d == day)
             for d, x in by_day.items()]
    nst, nk, top, tk = s["nearest"], s["nearest_kmh"], s["top"], s["top_kmh"]
    none = t("pas de mesure", "geen meting", "no reading")
    exact = t("valeur exacte et heure dans le relevé", "exacte waarde en uur in het rapport",
              "exact value and time in the report")
    near = t("à la station la plus proche", "aan het dichtstbijzijnde station", "at the nearest station")
    tiles = [
        (t("Station la plus proche", "Dichtstbijzijnde station", "Nearest station"),
         f"{band(nk)} {u}" if nst else "—", exact if nst else none),
        (t(f"Plus forte rafale à {NEAR_KM} km", f"Hoogste windstoot binnen {NEAR_KM} km",
           f"Strongest gust within {NEAR_KM} km"), f"{band(tk)} {u}" if top else "—", exact if top else none),
        (t("Pluie sur la journée", "Neerslag over de dag", "Rain over the day"),
         _rain(s["rain"]) if s["rain_st"] else "—", near if s["rain_st"] else none),
        (t("Températures", "Temperaturen", "Temperatures"),
         f"{_deg(s['tmin'])} / {_deg(s['tmax'])} °C" if s["t_st"] else "—", near if s["t_st"] else none),
    ]
    # The words are a verdict; the figures are rounded (see check.Result).
    if nst is None:
        level = "calm"
        title = t("Aucune rafale publiée par les stations proches ce jour-là.",
                  "Geen windstoten gepubliceerd door de stations in de buurt die dag.",
                  "No gusts published by the nearby stations that day.")
        lead = ""
    elif nk >= THRESHOLD_KMH:
        level = "storm"
        title = t("Oui : la station de l'IRM la plus proche a mesuré plus de 100 km/h.",
                  "Ja: het dichtstbijzijnde KMI-station mat meer dan 100 km/u.",
                  "Yes: the nearest RMI station measured more than 100 km/h.")
        lead = t("C'est le critère de la tempête dans les contrats incendie belges (arrêté royal du 24 décembre 1992) ; "
                 "votre contrat peut être plus favorable.",
                 "Dat is het stormcriterium van de Belgische brandpolissen (koninklijk besluit van 24 december 1992); "
                 "uw polis kan gunstiger zijn.",
                 "That is the storm test of Belgian fire policies (Royal Decree of 24 December 1992); your policy may "
                 "be more generous.")
    elif tk >= THRESHOLD_KMH:
        level = "wind"
        title = t("Plus de 100 km/h près de chez vous, mais pas à la station la plus proche.",
                  "Meer dan 100 km/u in uw buurt, maar niet aan het dichtstbijzijnde station.",
                  "More than 100 km/h near you, but not at the nearest station.")
        lead = t(f"Beaucoup d'assureurs indemnisent dès {LOWER_KMH} km/h ou sur d'autres preuves : le relevé donne "
                 f"chaque station, avec l'heure de chaque rafale.",
                 f"Veel verzekeraars vergoeden al vanaf {LOWER_KMH} km/u of op ander bewijs: het rapport geeft elk "
                 f"station, met het uur van elke windstoot.",
                 f"Many insurers pay from {LOWER_KMH} km/h or on other evidence: the report gives every station, "
                 f"with the time of each gust.")
    elif nk >= LOWER_KMH or tk >= LOWER_KMH:
        level = "wind"
        title = t("Un coup de vent a été mesuré près de chez vous, sous les 100 km/h.",
                  "Er werd een stevige wind gemeten in uw buurt, onder de 100 km/u.",
                  "Strong wind was measured near you, below 100 km/h.")
        lead = t(f"Beaucoup d'assureurs indemnisent dès {LOWER_KMH} km/h : le relevé compare chaque station aux deux "
                 f"seuils.", f"Veel verzekeraars vergoeden al vanaf {LOWER_KMH} km/u: het rapport legt elk station "
                 f"naast beide drempels.", f"Many insurers pay from {LOWER_KMH} km/h: the report compares every "
                 f"station with both thresholds.")
    else:
        level = "calm"
        title = t("Pas de vent de tempête près de chez vous ce jour-là.",
                  "Geen stormwind in uw buurt die dag.", "No storm-force wind near your address that day.")
        lead = ""
    gusts = s["gust_sts"]
    r = Result(level, title, lead, tiles, strip,
               [(st.name, t(f"à {f.km(st.distance_km)} de l'adresse", f"op {f.km(st.distance_km)} van het adres",
                            f"{f.km(st.distance_km)} from the address"), f"00 {u} · 00:00") for st in gusts[:ROWS]],
               max(len(gusts) - ROWS, 0))
    if nst:
        r.scale = Scale(t("La station la plus proche face aux seuils", "Het dichtstbijzijnde station tegenover de drempels",
                          "The nearest station against the thresholds"), nk, u,
                        [(LOWER_KMH, t("beaucoup d'assureurs", "veel verzekeraars", "many insurers")),
                         (THRESHOLD_KMH, t("minimum légal", "wettelijk minimum", "legal minimum"))])
    if level == "storm":    # what a yes means for a claim (check.Result.claim); Belgian law sets no single deadline
        r.claim = t("Toute assurance incendie habitation couvre la tempête. Déclarez les dégâts à votre assureur dès "
                    "que possible.", "Elke brandverzekering voor uw woning dekt stormschade. Meld de schade zo snel "
                    "mogelijk aan uw verzekeraar.", "Every Belgian home fire policy covers storm damage. Report it to "
                    "your insurer as soon as possible.")
    return r


def _none(lang: str, why: str) -> Result:
    t = tx(lang)
    full = t(f"Le relevé complet lit les données de l'IRM pour toute date depuis {MIN_DATE.year}.",
             f"Het volledige rapport leest de KMI-gegevens voor elke datum sinds {MIN_DATE.year}.",
             f"The full report reads the RMI's data for any date since {MIN_DATE.year}.")
    if why == "down":
        return Result("none", t("L'IRM ne répond pas pour le moment.", "Het KMI antwoordt momenteel niet.",
                                "The RMI isn't answering right now."),
                      t("Réessayez dans quelques minutes. ", "Probeer het over enkele minuten opnieuw. ",
                        "Please try again in a few minutes. ") + full)
    return Result("none", t("Aucune station de l'IRM proche n'a de mesure ce jour-là.",
                            "Geen KMI-station in de buurt heeft een meting voor die dag.",
                            "No nearby RMI station has a reading for that day."), full)


def page(lang: str, price: str, day: date) -> Page:
    t, f = tx(lang), Fmt(lang)
    when = f.date_long(day)
    return Page(
        eyebrow=t("Vérification gratuite", "Gratis controle", "Free check"),
        scope=t(f"{when[:1].upper() + when[1:]} · stations de l'IRM autour de l'adresse",
                f"{when[:1].upper() + when[1:]} · KMI-stations rond het adres",
                f"{when} · RMI stations around the address"),
        list_title=t("Station par station, dans le relevé", "Station per station, in het rapport",
                     "Station by station, in the report"),
        list_sub=t("La rafale exacte de chaque station, son heure et sa direction depuis votre adresse.",
                   "De exacte windstoot van elk station, het uur en de richting vanaf uw adres.",
                   "Each station's exact gust, its time and its direction from your address."),
        buy_kicker=t("Relevé complet · PDF", "Volledig rapport · pdf", "Full report · PDF"),
        buy_title=t("Un document pour appuyer votre déclaration", "Een document om uw schadeaangifte te staven",
                    "A document to support your claim"),
        buy_points=[t("La station la plus proche face aux 100 km/h, avec l'heure de la rafale",
                      "Het dichtstbijzijnde station tegenover de 100 km/u, met het uur van de windstoot",
                      "The nearest station against 100 km/h, with the time of the gust"),
                    t("Chaque station, sa distance et sa direction, sur une carte",
                      "Elk station, zijn afstand en richting, op een kaart",
                      "Every station, its distance and direction, on a map"),
                    t("Les mesures de 10 minutes de l'IRM, telles que publiées",
                      "De 10-minutenmetingen van het KMI, zoals gepubliceerd",
                      "The RMI's 10-minute readings, as published"),
                    t("En français, néerlandais ou anglais, prêt à envoyer",
                      "In het Nederlands, Frans of Engels, klaar om te versturen",
                      "In French, Dutch or English, ready to send")],
        buy_button=t(f"Obtenir le relevé · {price}", f"Rapport bestellen · {price}", f"Get the report · {price}"),
        buy_fine=t("Adresse et date déjà remplies, il ne reste que votre e-mail. Ce résumé gratuit n'est pas une "
                   "attestation.", "Adres en datum zijn al ingevuld, alleen uw e-mail ontbreekt nog. Deze gratis "
                   "samenvatting is geen attest.", "Address and date already filled in: only your email is left. "
                   "This free summary is not an attestation."),
        sample=t("Voir un exemple", "Bekijk een voorbeeld", "View a sample"),
        sample_href=f"{page_path('home', lang)}#exemple",
        again=t("Vérifier une autre adresse ou une autre date", "Een ander adres of een andere datum controleren",
                "Check another address or date"),
        days_label=t("Jours voisins", "Dagen ervoor en erna", "Neighbouring days"),
        doc_title=t("Relevé météo à l'adresse", "Weerrapport voor het adres", "Weather report for the address"),
        doc_tag=t("Aperçu", "Voorbeeld", "Preview"),
        doc_labels=(t("Adresse", "Adres", "Address"), t("Date", "Datum", "Date"), t("Sources", "Bronnen", "Sources")),
        doc_more=t("+ {n} autre{s} station{s} dans le relevé, avec l'heure de chaque rafale",
                   "+ {n} andere station(s) in het rapport, met het uur van elke windstoot",
                   "+ {n} more station{s} in the report, with the time of each gust"),
        doc_aria=t("Aperçu de votre relevé", "Voorbeeld van uw rapport", "Preview of your report"),
        bar_title=t("Votre relevé PDF", "Uw pdf-rapport", "Your PDF report"),
        bar_button=t("L'obtenir", "Bestellen", "Get it"),
        locked_note=t("Les valeurs exactes, avec la station et l'heure de chacune, sont dans le relevé.",
                      "De exacte waarden, met het station en het uur van elke meting, staan in het rapport.",
                      "The exact figures, with the station and the time of each, are in the report."),
        day_check=t("Vérifier ce jour", "Deze dag controleren", "Check this day"),
        claim_title=t("Des dégâts chez vous ce jour-là ?", "Schade bij u thuis die dag?", "Damage at your home that day?"),
        claim_steps=(t("Photographiez les dégâts", "Maak foto's van de schade", "Take photos of the damage"),
                     t("Déclarez-les à votre assureur", "Meld ze bij uw verzekeraar", "Report it to your insurer"),
                     t("Joignez le relevé météo de votre adresse", "Voeg het weerrapport van uw adres toe",
                       "Attach the weather report for your address")),
        claim_note=t("Le relevé établit la météo à votre adresse. Les dégâts et la garantie, c'est votre assureur qui "
                     "en juge.", "Het rapport toont het weer op uw adres. Over de schade en de dekking beslist uw "
                     "verzekeraar.", "The report shows the weather at your address. Your insurer decides on the "
                     "damage and the cover."),
        why_title=t("Vous ne commandez pas le relevé aujourd'hui ? Pour quelle raison ?",
                    "Bestelt u het rapport vandaag niet? Wat is de belangrijkste reden?",
                    "Not ordering the report today? What's the main reason?"),
        why_options=(("curious", t("Simple curiosité", "Gewoon nieuwsgierig", "Just curious")),
                     ("no_damage", t("Pas de dégâts", "Geen schade", "No damage")),
                     ("price", t("Trop cher", "Te duur", "Too expensive")),
                     ("official", t("Il me faut une attestation officielle", "Ik heb een officieel attest nodig",
                                    "I need an official certificate")),
                     ("later", t("Plus tard", "Later misschien", "Maybe later")),
                     ("other", t("Autre chose", "Iets anders", "Something else"))),
        why_thanks=t("Merci, c'est noté.", "Bedankt, dat helpt ons.", "Thank you, that helps."))
