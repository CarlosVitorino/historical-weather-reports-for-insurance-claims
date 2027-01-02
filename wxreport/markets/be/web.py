"""Routes for the Belgian site (/be in French, /be/nl in Dutch, /be/en in English), registered by web.create_app.

Public: the three home pages, the order form, the free check, the method page and the legal pages, each in the three
languages (PATHS in __init__.py). Private (noindex): /be/commande/<id>/<token> (confirm + pay) and
/be/commandes/<id>/<token> (status), in the order's language (?lang= switches it).
API for the forms: /api/be/suggest, /api/be/geocode, /api/be/reverse (the regional address services, proxied).
"""
import os
import shutil
from datetime import date, datetime, timedelta, timezone
from html import escape
from urllib.parse import urlencode

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from ... import BRAND, check, orders, seo, site, warnings_page
from ...fulfil import order_dir
from ...markets import home_alternates
from ...orders import EMAIL
from ...snapshot import ORDER_TIMEOUT, Snapshot, SourceUnavailable
from ...components.now import utcnow
from ...timewin import local_day
from . import (HREFLANG, LANGS, MIN_DATE, PATHS, TZ, alt, geocode, lang_of, legal, path, price_text, report_type,
               report_lang, tx)
from . import check as be_check, guides, live as be_live, site as be_site, storm_pages, storms
from .market import MARKET

UPDATED = date(2026, 12, 24)
LOCALE = {"fr": "fr_BE", "nl": "nl_BE", "en": "en_BE"}
PUBLIC_ROLES = ("home", "order", "check", "method", "attest", "guides", "g_storm100", "g_refused", "g_station", "terms",
                "privacy", "legal")


def alternates(base: str, role: str) -> list[tuple[str, str]]:
    """hreflang between the three languages of one page (the home pages: between every market's homes)."""
    if role == "home":
        return home_alternates(base)
    return [(HREFLANG[lang], f"{base}{PATHS[role][lang]}") for lang in LANGS]


def crumbs(trail: list[tuple[str, str]], lang: str) -> str:
    links = " / ".join(f'<a href="{p}">{escape(n)}</a>' for n, p in trail[:-1])
    label = tx(lang)("Fil d'Ariane", "Kruimelpad", "Breadcrumb")
    return f'<nav class="crumbs" aria-label="{label}">{links} / {escape(trail[-1][0])}</nav>'


def register(app: FastAPI, ctx) -> None:
    cfg, store, log_view = ctx.cfg, ctx.store, ctx.log_view
    base = cfg.base_url
    cents = cfg.price_cents("be")
    prices = {lang: price_text(cents, lang) for lang in LANGS}
    check_root = cfg.data_dir / "be_check"

    warnings = ctx.warnings
    storm_store = storms.StormStore(cfg.data_dir)
    if cfg.storm_sync and os.environ.get("BE_STORM_SYNC", "1").strip() not in ("0", "false", "no"):
        ctx.on_startup.append(lambda: storms.start(storm_store))   # RMI storm days: full history once, then daily

    def storm_days():
        """The storm days, or none until the whole history has been read once (partial totals would be false)."""
        return storm_store.storm_days() if storm_store.ready else []

    def storm_entries():
        """The storm index, the town pages with a storm day and the indexed storm days, in the three languages."""
        days = storm_days()
        if not days:
            return [], {}
        today, latest = date.today(), days[0].day
        roles = [(lambda lang: storm_pages.section(lang), latest)]
        roles += [((lambda lang, tw=tw: storm_pages.town_path(tw, lang)), tds[0].day.day)
                  for tw in storms.TOWNS if (tds := storms.town_days(tw, days))]
        roles += [((lambda lang, d=d: storm_pages.day_path(d.day, lang)), d.day)
                  for d in days if storm_pages.indexable(d, today)]
        entries, alts = [], {}
        for fn, lastmod in roles:
            links = [(HREFLANG[lang], f"{base}{fn(lang)}") for lang in LANGS]
            for lang in LANGS:
                entries.append((fn(lang), lastmod))
                alts[fn(lang)] = links
        return entries, alts

    def sitemap_part():
        entries = [(PATHS[role][lang], UPDATED) for role in PUBLIC_ROLES if role != "check" for lang in LANGS]
        if warnings is not None:
            changed = warnings.state.get("changed") or warnings.state.get("updated")
            day = date.fromisoformat(changed[:10]) if changed else datetime.now(timezone.utc).date()
            entries += [(PATHS["warnings"][lang], day) for lang in LANGS]
        entries += [(f"/static/be/exemple-{lang}.pdf", UPDATED) for lang in LANGS if be_site.has_sample()]
        alts = {PATHS[role][lang]: alternates(base, role) for role in PUBLIC_ROLES if role != "check" for lang in LANGS}
        if warnings is not None:
            alts.update({PATHS["warnings"][lang]: alternates(base, "warnings") for lang in LANGS})
        more, more_alts = storm_entries()
        return entries + more, alts | more_alts
    ctx.sitemap.append(sitemap_part)

    def page(title, body, lang, url="", index=False, jsonld=None, description="", map_assets=False, refresh=None,
             alternates_=None, here=None):
        t = tx(lang)
        return HTMLResponse(site.layout(
            title, body, refresh, lang=lang, locale=LOCALE[lang], url=url, index=index, jsonld=jsonld,
            map_assets=map_assets, alternates=alternates_, home=path("home", lang),
            og_image=f"/static/be/exemple-{lang}-p1.webp",
            description=description or t(
                "Rafales mesurées par l'IRM à la station la plus proche de votre adresse, le jour du sinistre : le "
                f"relevé pour votre assurance, {prices['fr']}.",
                "Windstoten gemeten door het KMI in het station het dichtst bij uw adres, op de dag van de schade: het "
                f"rapport voor uw verzekering, {prices['nl']}.",
                "Gusts measured by the RMI at the station nearest your address, on the day of the loss: the report for "
                f"your insurance claim, {prices['en']}."),
            nav=be_site.nav(prices[lang], lang, here), footer=be_site.footer(lang)))

    def inner(title, heading, body, lang, eyebrow="", refresh=None, map_assets=False, here=None):
        eb = f'<p class="eyebrow">{escape(eyebrow)}</p>' if eyebrow else ""
        return page(title, site.inner(f"{eb}<h1>{escape(heading)}</h1>{body}"), lang, refresh=refresh,
                    map_assets=map_assets, here=here)

    def with_query(request: Request, role: str) -> dict:
        q = f"?{request.url.query}" if request.url.query else ""
        return {lang: PATHS[role][lang] + q for lang in LANGS}

    # -- home ---------------------------------------------------------------------------------------------------
    def home_page(lang: str):
        t = tx(lang)
        title = t(f"Rafale de 100 km/h à votre adresse ? Relevé météo IRM pour l'assurance — {prices['fr']}",
                  f"Windstoot van 100 km/u op uw adres? KMI-weerrapport voor de verzekering — {prices['nl']}",
                  f"Was it 100 km/h at your address? RMI weather report for Belgian insurance claims — {prices['en']}")
        desc = t("La station de l'IRM la plus proche a-t-elle mesuré 100 km/h le jour du sinistre ? Vérifiez gratuitement, "
                 f"puis obtenez le relevé PDF : station, distance, heure de la rafale, carte. {prices['fr']}, en une minute.",
                 "Mat het dichtstbijzijnde KMI-station 100 km/u op de dag van de schade? Controleer gratis en krijg het "
                 f"pdf-rapport: station, afstand, uur van de windstoot, kaart. {prices['nl']}, in een minuut.",
                 "Did the nearest RMI station measure 100 km/h on the day of the loss? Check for free, then get the PDF "
                 f"report: station, distance, time of the gust, map. {prices['en']}, in a minute.")
        product = {"@context": "https://schema.org", "@type": "Product", "name": t(
            "Relevé météo à l'adresse (Belgique)", "Weerrapport voor het adres (België)", "Weather report for an address "
            "(Belgium)"), "brand": {"@type": "Brand", "name": BRAND},
            "image": f"{base}/static/be/exemple-{lang}-p1.webp",
            "description": t("Relevé météo PDF pour une adresse en Belgique à une date : rafales mesurées par l'IRM à la "
                             "station la plus proche, face au seuil de 100 km/h de la garantie tempête, avec la distance "
                             "et la direction de chaque station.",
                             "Pdf-weerrapport voor een adres in België op een datum: windstoten gemeten door het KMI in "
                             "het dichtstbijzijnde station, tegenover de drempel van 100 km/u van de stormdekking, met "
                             "de afstand en richting van elk station.",
                             "PDF weather report for one address in Belgium on one date: gusts measured by the RMI at "
                             "the nearest station, against the 100 km/h threshold of storm cover, with each station's "
                             "distance and direction."),
            "offers": {"@type": "Offer", "price": f"{cents / 100:.2f}", "priceCurrency": "EUR",
                       "availability": "https://schema.org/InStock", "url": f"{base}{path('order', lang)}",
                       "areaServed": "BE", "seller": {"@id": f"{base}/#org"},
                       **seo.delivery_and_returns(base, "BE", "EUR", path("terms", lang))}}

        def view(request: Request):
            log_view(request)
            return page(title, be_site.landing(prices[lang], lang), lang, url=f"{base}{path('home', lang)}", index=True,
                        map_assets=True, description=desc, alternates_=alternates(base, "home"),
                        jsonld=[seo.organization(base), product])
        return view

    for lang in LANGS:
        app.add_api_route(path("home", lang), home_page(lang), methods=["GET"], response_class=HTMLResponse)

    # -- order form ---------------------------------------------------------------------------------------------
    def order_view(lang: str):
        t = tx(lang)

        def view(request: Request):
            log_view(request, "order_view")
            prefill = {k: request.query_params.get(k) for k in ("address", "loss_date", "email", "lat", "lon",
                                                                 "report_lang")}
            return page(t("Commander un relevé météo à l'adresse — Belgique", "Een weerrapport bestellen — België",
                          "Order a weather report for an address in Belgium") + f" — {BRAND}",
                        be_site.order_page(be_site.order_form(prefill, lang=lang), prices[lang], lang), lang,
                        url=f"{base}{path('order', lang)}", index=True, map_assets=True,
                        here=with_query(request, "order"), alternates_=alternates(base, "order"),
                        description=t(f"Indiquez l'adresse du bien en Belgique et la date du sinistre. Vérifiez "
                                      f"l'emplacement avant de payer {prices['fr']} ; le PDF est prêt en une minute.",
                                      f"Geef het adres van het pand in België en de datum van de schade. Controleer de "
                                      f"locatie voor u {prices['nl']} betaalt; de pdf is klaar in een minuut.",
                                      f"Enter the property's address in Belgium and the date of loss. Check the "
                                      f"location before paying {prices['en']}; the PDF is ready in a minute."))
        return view

    def order_post(lang: str):
        def view(request: Request, address: str = Form(""), loss_date: str = Form(""), email: str = Form(""),
                 lat: str = Form(None), lon: str = Form(None), report_lang: str = Form("")):
            return place_order(request, address, loss_date, email, lat, lon, report_lang, lang)
        return view

    for lang in LANGS:
        app.add_api_route(path("order", lang), order_view(lang), methods=["GET"], response_class=HTMLResponse)
        app.add_api_route(path("order", lang), order_post(lang), methods=["POST"], response_class=HTMLResponse)

    def place_order(request, address, loss_date, email, lat, lon, rlang, lang):
        t = tx(lang)
        rlang = rlang if rlang in LANGS else lang
        v = {"address": address.strip(), "loss_date": loss_date, "email": email.strip(), "lat": lat, "lon": lon,
             "report_lang": rlang}
        created: list[str] = []

        def fail(reason: str, msg: str, ask_coords: bool = False):
            for oid in created:
                store.delete(oid)
                shutil.rmtree(order_dir(cfg, oid), ignore_errors=True)
            store.log("form_error", request.state.vid, reason=reason, market="be")
            return page(t("Vérifiez vos informations", "Controleer uw gegevens", "Check your details"),
                        be_site.order_page(be_site.order_form(v, msg, ask_coords, lang), prices[lang], lang), lang,
                        map_assets=True)

        if not EMAIL.match(v["email"]):
            return fail("bad_email", t("Indiquez une adresse e-mail valide : le relevé y est envoyé.",
                                       "Geef een geldig e-mailadres: het rapport wordt ernaartoe gestuurd.",
                                       "Enter a valid email address: the report is sent there."))
        try:
            day = date.fromisoformat(loss_date)
        except ValueError:
            return fail("bad_date", t("Indiquez la date du sinistre.", "Geef de datum van de schade.",
                                      "Enter the date of loss."))
        if day < MIN_DATE:
            return fail("date_too_old", t(f"Les relevés couvrent les dates à partir de {MIN_DATE.year}.",
                                          f"De rapporten gaan over data vanaf {MIN_DATE.year}.",
                                          f"Reports cover dates from {MIN_DATE.year}."))
        try:
            flat = float(lat) if lat not in (None, "") else None
            flon = float(lon) if lon not in (None, "") else None
        except ValueError:
            return fail("bad_coords", t("La latitude et la longitude doivent être des nombres, ex. 51.05360 et 3.72240.",
                                        "Breedte- en lengtegraad moeten getallen zijn, bv. 51.05360 en 3.72240.",
                                        "Latitude and longitude must be numbers, e.g. 51.05360 and 3.72240."), True)
        if (flat is None) != (flon is None):
            return fail("bad_coords", t("Indiquez la latitude et la longitude, ou aucune des deux.",
                                        "Geef breedte- en lengtegraad, of geen van beide.",
                                        "Enter both latitude and longitude, or neither."), True)
        if not v["address"]:
            if flat is None:
                return fail("no_address", t("Indiquez l'adresse du bien, ou placez un point sur la carte.",
                                            "Geef het adres van het pand, of plaats een punt op de kaart.",
                                            "Enter the property address, or place a pin on the map."))
            v["address"] = t("Point sur la carte", "Punt op de kaart", "Map pin") + f" {flat:.5f}, {flon:.5f}"
        if local_day(day, TZ).end_utc > datetime.now(timezone.utc):
            return fail("date_not_over", t("Cette date n'est pas encore terminée. Les relevés portent sur des jours "
                                           "passés.", "Die dag is nog niet voorbij. De rapporten gaan over voorbije "
                                           "dagen.", "That day isn't over yet. Reports cover past days."))
        rt = report_type(rlang)
        o = store.create_order(market="be", visitor=request.state.vid, email=v["email"], address=v["address"],
                               loss_date=day.isoformat(), lat=flat, lon=flon, report_type=rt, event_time=None,
                               lang=lang)
        created.append(o["id"])
        req = {"address": v["address"], "date": day.isoformat(), "lat": flat, "lon": flon, "report_type": rt,
               "event_time": None}
        snap = Snapshot.open(req, root=order_dir(cfg, o["id"]) / "snapshots")
        try:
            loc = geocode.locate(snap, v["address"], flat, flon, timeout=ORDER_TIMEOUT)
        except geocode.AddressNotFound:
            return fail("address_not_found", t(
                "Adresse introuvable en Belgique. Choisissez une suggestion, ajoutez le code postal et la commune, ou "
                "placez un point sur la carte.",
                "Adres niet gevonden in België. Kies een suggestie, voeg de postcode en gemeente toe, of plaats een "
                "punt op de kaart.",
                "Address not found in Belgium. Pick a suggestion, add the postcode and town, or place a pin on the "
                "map."), True)
        except SourceUnavailable:
            return fail("geocoder_down", t(
                "Le service d'adresses n'a pas répondu. Réessayez dans une minute, ou placez un point sur la carte.",
                "De adresdienst antwoordde niet. Probeer het over een minuut opnieuw, of plaats een punt op de kaart.",
                "The address service didn't answer. Try again in a minute, or place a pin on the map."), True)
        store.update(o["id"], lat=loc.lat if flat is not None else None, lon=loc.lon if flon is not None else None,
                     matched_address=loc.matched_address or v["address"], county=loc.commune or None,
                     site_lat=loc.lat, site_lon=loc.lon)
        store.log("form_submit", request.state.vid, o["id"], method=loc.method, market="be")
        return RedirectResponse(MARKET.confirm_path(o["id"], o["token"]), status_code=303)

    # -- free check ---------------------------------------------------------------------------------------------
    def check_view(request: Request, lang: str, partial: bool = False):
        t = tx(lang)
        if not partial:
            log_view(request, "check_view")
        q = request.query_params
        address = " ".join((q.get("address") or "").split())[:200]
        date_ = q.get("date") or ""
        yesterday = date.today() - timedelta(days=1)
        title = t("Vérification gratuite : vent à votre adresse en Belgique", "Gratis controle: wind op uw adres in "
                  "België", "Free check: wind at your address in Belgium") + f" — {BRAND}"
        here = with_query(request, "check")
        url = f"{base}{be_check.path(lang)}"

        def ask(error: str = "", reason: str = ""):
            if reason:
                store.log("check_error", request.state.vid, reason=reason, market="be")
            try:
                d0 = date.fromisoformat(date_)
            except ValueError:
                d0 = None
            body = check.ask_page(
                t("Le vent a-t-il atteint 100 km/h chez vous ?", "Waaide het 100 km/u bij u?",
                  "Did the wind reach 100 km/h at your address?"),
                t("Entrez l'adresse et la date : on vous dit gratuitement si la station de l'IRM la plus proche a "
                  f"dépassé 100 km/h. La mesure, la station et sa distance sont dans le relevé à {prices['fr']}.",
                  "Geef het adres en de datum: we zeggen u gratis of het dichtstbijzijnde KMI-station boven 100 km/u "
                  f"kwam. De meting, het station en de afstand staan in het rapport van {prices['nl']}.",
                  "Enter the address and the date: we tell you for free whether the nearest RMI station passed "
                  f"100 km/h. The reading, the station and its distance are in the {prices['en']} report."),
                be_check.plain(lang, address, d0), error, t("Vérification gratuite", "Gratis controle", "Free check"))
            return page(title, body, lang, here=here, url=url)

        if not address and not date_:
            return ask()
        try:
            day = date.fromisoformat(date_)
        except ValueError:
            return ask(t("Indiquez la date du sinistre.", "Geef de datum van de schade.", "Enter the date of the loss."),
                       "bad_date")
        if day > yesterday:
            return ask(t("Choisissez une date passée : la vérification porte sur des journées terminées.",
                         "Kies een datum in het verleden: de controle gaat over voorbije dagen.",
                         "Pick a past date: the check covers days that are over."), "future_date")
        if day < MIN_DATE:
            return ask(t(f"Les relevés couvrent les dates depuis {MIN_DATE.year}.",
                         f"De rapporten gaan over data sinds {MIN_DATE.year}.",
                         f"Reports cover dates from {MIN_DATE.year}."), "date_too_old")
        try:
            lat, lon = float(q.get("lat") or ""), float(q.get("lon") or "")
        except ValueError:
            lat = lon = None
        label = address
        if lat is None or lon is None or not geocode.in_belgium(lat, lon):
            hit = geocode.find(address)
            if hit is None:
                return ask(t("Adresse introuvable. Choisissez-la dans les suggestions, ou ajoutez le code postal et la "
                             "commune.", "Adres niet gevonden. Kies het uit de suggesties, of voeg de postcode en "
                             "gemeente toe.", "We couldn't find that address. Pick it from the suggestions, or add the "
                             "postcode and town."), "address_not_found")
            lat, lon, label = hit["lat"], hit["lon"], hit["label"] or address
        P = be_check.page(lang, prices[lang], day)

        def answer(address_or_none):
            sds = be_check.read(check_root, lat, lon, day)
            r = be_check.result(sds, lat, lon, day, label, lang)
            store.log("check", request.state.vid, market="be", level=r.level)
            oq = {"address": label, "loss_date": day.isoformat(), "lat": f"{lat:.6f}", "lon": f"{lon:.6f}",
                  "report_lang": lang, "from": "check"}
            return check.result_page(address_or_none, r, P, f"{path('order', lang)}?{urlencode(oq)}",
                                     be_check.plain(lang, label, day), label=label)

        if partial:
            return HTMLResponse(answer(None), headers={"X-Robots-Tag": "noindex, nofollow"})
        pq = {"address": label, "date": day.isoformat(), "lat": f"{lat:.6f}", "lon": f"{lon:.6f}"}
        body = check.loading_page(
            label, P, be_check.part_path(lang) + "?" + urlencode(pq),
            t("Lecture des mesures de l'IRM…", "KMI-metingen lezen…", "Reading the RMI's measurements…"),
            [t("Recherche des stations autour de votre adresse", "Stations rond uw adres zoeken",
               "Finding the stations around your address"),
             t("Lecture des mesures de 10 minutes et horaires de l'IRM", "10-minuten- en uurmetingen van het KMI lezen",
               "Reading the RMI's 10-minute and hourly readings"),
             t("Veille, jour et lendemain", "Dag ervoor, dag zelf en dag erna", "The day before, the day and the day "
               "after")],
            t("La lecture des mesures a échoué. Réessayez dans quelques minutes.",
              "Het lezen van de metingen is mislukt. Probeer het over enkele minuten opnieuw.",
              "Reading the measurements failed. Please try again in a few minutes."))
        return page(title, body, lang, here=here, url=url)

    def check_route(lang: str, partial: bool):
        def view(request: Request):
            return check_view(request, lang, partial)
        return view

    for lang in LANGS:
        app.add_api_route(be_check.path(lang), check_route(lang, False), methods=["GET"], response_class=HTMLResponse)
        app.add_api_route(be_check.part_path(lang), check_route(lang, True), methods=["GET"],
                          response_class=HTMLResponse)

    # -- weather warnings (MeteoAlarm, from the RMI): side information, docs/warnings.md ------------------------
    def warnings_route(lang: str):
        t = tx(lang)
        records = {"fr": ("Ce que les stations de l'IRM ont mesuré chez vous :", path("check", "fr"), "vérifier gratuitement"),
                   "nl": ("Wat de KMI-stations bij u hebben gemeten:", path("check", "nl"), "gratis controleren"),
                   "en": ("What the RMI's stations measured at your address:", path("check", "en"), "check for free")}

        def view(request: Request):
            log_view(request)
            return page(t("Alertes météo en Belgique : vent, orages, pluie — IRM", "Weerwaarschuwingen in België: "
                          "wind, onweer, regen — KMI", "Weather warnings in Belgium: wind, storms, rain — RMI")
                        + f" — {BRAND}",
                        warnings_page.page(warnings.state, lang, market="be", records=records), lang,
                        url=f"{base}{path('warnings', lang)}", index=True, here=alt("warnings"),
                        alternates_=alternates(base, "warnings"),
                        description=t("Les alertes météo officielles de l'IRM en cours et à venir, province par "
                                      "province : vent, orages, pluie, neige et verglas, d'après MeteoAlarm.",
                                      "De officiële weerwaarschuwingen van het KMI, nu en binnenkort, per provincie: "
                                      "wind, onweer, regen, sneeuw en ijzel, via MeteoAlarm.",
                                      "The RMI's official weather warnings in force and coming up, province by "
                                      "province: wind, thunderstorms, rain, snow and ice, from MeteoAlarm."))

        def beyond(request: Request, seg: str, slug: str = ""):
            """Europe and the US, then one country or state, on the Belgian site."""
            region = warnings_page.region_from_path(lang, seg, slug) if slug else None
            tab = region[0] if region else warnings_page.tab_from_path(lang, seg)
            if not tab or (slug and not region):
                raise HTTPException(404)

            def address(lg: str) -> str:
                return warnings_page.region_path(lg, *region, "be") if region else warnings_page.hub_path(lg, tab, "be")
            if address(lang) == path("warnings", lang):      # Belgium has the site's own warnings page
                return RedirectResponse(address(lang), status_code=301)
            log_view(request)
            name = warnings_page.region_name(*region, lang) if region else \
                t("Europe", "Europa", "Europe") if tab == "eu" else t("États-Unis", "Verenigde Staten", "United States")
            return page(t(f"Alertes météo en cours : {name}", f"Weerwaarschuwingen nu: {name}", f"Weather warnings now: {name}")
                        + f" — {BRAND}",
                        warnings_page.page(warnings.state, lang, region, tab, "be", records), lang,
                        url=f"{base}{address(lang)}", index=False, here={lg: address(lg) for lg in LANGS},
                        alternates_=[(HREFLANG[lg], f"{base}{address(lg)}") for lg in LANGS],
                        description=t(f"Les alertes météo officielles en cours et à venir : {name}.",
                                      f"De officiële weerwaarschuwingen, nu en binnenkort: {name}.",
                                      f"Official weather warnings in force and coming up: {name}."))
        return view, beyond

    if warnings is not None:
        for lang in LANGS:
            view, beyond = warnings_route(lang)
            for p, fn in ((path("warnings", lang), view), (path("warnings", lang) + "/{seg}", beyond),
                          (path("warnings", lang) + "/{seg}/{slug}", beyond)):
                app.add_api_route(p, fn, methods=["GET"], response_class=HTMLResponse)

    def article_ld(h1: str, description: str, page_path: str, trail: list[tuple[str, str]], lang: str) -> list[dict]:
        """An article and its breadcrumbs, as the French and US guides have."""
        return [{"@context": "https://schema.org", "@type": "Article", "headline": h1, "description": description,
                 "url": f"{base}{page_path}", "inLanguage": HREFLANG[lang], "dateModified": UPDATED.isoformat(),
                 "image": f"{base}/static/be/exemple-{lang}-p1.webp",
                 "author": {"@type": "Organization", "name": BRAND, "url": f"{base}/"},
                 "publisher": {"@type": "Organization", "name": BRAND, "url": f"{base}/"}},
                seo.breadcrumbs(base, trail)]

    # -- storm pages (storms.py, storm_pages.py) ----------------------------------------------------------------
    def storm_index(lang: str):
        def view(request: Request):
            log_view(request)
            days = storm_days()
            title, description, body = storm_pages.index_page(
                days, prices[lang], lang, be_live.now_card(warnings.state, days, lang, prices[lang], utcnow()))
            return page(f"{title} — {BRAND}", body, lang, url=f"{base}{storm_pages.section(lang)}", index=bool(days),
                        map_assets=True, description=description, here=alt("storms"),
                        alternates_=alternates(base, "storms"))
        return view

    def storm_key(lang: str):
        def view(request: Request, key: str):
            days = storm_days()
            try:
                d = date.fromisoformat(key)
            except ValueError:
                d = None
            if d:
                day = next((x for x in days if x.day == d), None)
                if not day:
                    raise HTTPException(404)
                log_view(request)
                title, description, body = storm_pages.day_page(day, prices[lang], lang)
                here = {x: storm_pages.day_path(d, x) for x in LANGS}
                return page(f"{title} — {BRAND}", body, lang, url=f"{base}{here[lang]}", map_assets=True,
                            index=storm_pages.indexable(day, date.today()), description=description, here=here,
                            alternates_=[(HREFLANG[x], f"{base}{p}") for x, p in here.items()])
            town = storms.town_by_slug(key, lang)
            if not town:
                raise HTTPException(404)
            log_view(request)
            jour = request.query_params.get("jour")
            now = be_live.now_card(warnings.state, days, lang, prices[lang], utcnow(), town, storms.town_days(town, days), jour)
            title, description, body, any_days = storm_pages.town_page(town, days, prices[lang], lang, jour,
                                                                       loading=not storm_store.ready, now=now)
            here = {x: storm_pages.town_path(town, x) for x in LANGS}
            return page(f"{title} — {BRAND}", body, lang, url=f"{base}{here[lang]}", map_assets=True,
                        index=any_days and not jour, description=description,
                        here={x: p + (f"?jour={jour}" if jour else "") for x, p in here.items()},
                        alternates_=[(HREFLANG[x], f"{base}{p}") for x, p in here.items()])
        return view

    for lang in LANGS:
        app.add_api_route(storm_pages.section(lang), storm_index(lang), methods=["GET"], response_class=HTMLResponse)
        app.add_api_route(storm_pages.section(lang) + "/{key}", storm_key(lang), methods=["GET"],
                          response_class=HTMLResponse)

    # -- method and legal pages ---------------------------------------------------------------------------------
    def text_page(role: str, lang: str, eyebrow: str, h1: str, body: str, title: str, description: str):
        t = tx(lang)

        def view(request: Request):
            log_view(request)
            html = (f'<article class="page page-text article">'
                    f'{crumbs([(t("Accueil", "Home", "Home"), path("home", lang)), (h1, path(role, lang))], lang)}'
                    f'<p class="eyebrow">{escape(eyebrow)}</p><h1>{escape(h1)}</h1>{body}</article>')
            trail = [(t("Accueil", "Home", "Home"), path("home", lang)), (h1, path(role, lang))]
            return page(title, html, lang, url=f"{base}{path(role, lang)}", index=True, description=description,
                        alternates_=alternates(base, role), here=alt(role),
                        jsonld=article_ld(h1, description, path(role, lang), trail, lang))
        return view

    for lang in LANGS:
        t = tx(lang)
        h1 = t("Comment le relevé est construit", "Hoe het rapport gemaakt wordt", "How the report is built")
        app.add_api_route(path("method", lang), text_page(
            "method", lang, t("Méthode", "Methode", "Method"), h1, be_site.method(lang, prices[lang]),
            f"{h1} — {BRAND}", t("Les données de l'IRM utilisées, la station la plus proche, les seuils de 100 et "
                                 "80 km/h, les mesures manquantes et ce que le relevé ne peut pas dire.",
                                 "De gebruikte KMI-gegevens, het dichtstbijzijnde station, de drempels van 100 en "
                                 "80 km/u, ontbrekende metingen en wat het rapport niet kan zeggen.",
                                 "The RMI data used, the nearest station, the 100 and 80 km/h thresholds, missing "
                                 "readings and what the report cannot say.")),
            methods=["GET"], response_class=HTMLResponse)
        h1 = t("Attestation de l'IRM après une tempête : prix et comment l'obtenir",
               "Attest van het KMI na een storm: prijs en hoe u het krijgt",
               "The RMI's storm certificate: price and how to get one")
        app.add_api_route(path("attest", lang), text_page(
            "attest", lang, "Guide", h1, be_site.attestation(lang, prices[lang]),
            t("Attestation IRM tempête : prix, demande et alternative — ", "Attest KMI storm: prijs, aanvraag en "
              "alternatief — ", "RMI storm certificate in Belgium: price, request and alternative — ") + BRAND,
            t("L'IRM ne donne plus la rafale gratuitement par téléphone depuis le 1er octobre 2026. Trois façons "
              "d'obtenir la rafale à la station la plus proche : données ouvertes, attestation à 62 € HTVA, relevé.",
              "Het KMI geeft de windstoot sinds 1 oktober 2026 niet meer gratis telefonisch. Drie manieren om de "
              "windstoot aan het dichtstbijzijnde station te krijgen: open data, attest van € 62 excl. btw, rapport.",
              "Since 1 October 2026 the RMI no longer gives the gust free by phone. Three ways to get the gust at the "
              "nearest station: open data, a €62 (excl. VAT) certificate, or a report.")),
            methods=["GET"], response_class=HTMLResponse)

    def guide_view(role: str, lang: str):
        t = tx(lang)
        body_fn, h1s, titles, descs = guides.GUIDES[role]
        i = LANGS.index(lang)

        def view(request: Request):
            log_view(request)
            h1 = h1s[i]
            trail = [(t("Accueil", "Home", "Home"), path("home", lang)), (t("Guides", "Gidsen", "Guides"), path("guides", lang)),
                     (h1, path(role, lang))]
            body = body_fn(lang, prices[lang], list(storm_store.stations().values()))
            html = (f'<article class="page page-text article">{crumbs(trail, lang)}'
                    f'<p class="eyebrow">{t("Guide", "Gids", "Guide")}</p><h1>{escape(h1)}</h1>{body}'
                    f'{storm_pages.cta(lang, prices[lang])}</article>')
            return page(f"{titles[i]} — {BRAND}", html, lang, url=f"{base}{path(role, lang)}", index=True,
                        description=descs[i], alternates_=alternates(base, role), here=alt(role),
                        jsonld=article_ld(h1, descs[i], path(role, lang), trail, lang))
        return view

    for lang in LANGS:
        t = tx(lang)
        h1 = t("Guides : tempête et assurance en Belgique", "Gidsen: storm en verzekering in België",
               "Guides: storms and insurance in Belgium")
        app.add_api_route(path("guides", lang), text_page(
            "guides", lang, t("Guides", "Gidsen", "Guides"), h1, guides.hub(lang), f"{h1} — {BRAND}",
            t("La règle des 100 km/h, l'attestation de l'IRM, la station la plus proche et que faire si l'assureur "
              "refuse.", "De regel van 100 km/u, het attest van het KMI, het dichtstbijzijnde station en wat te doen "
              "als de verzekeraar weigert.", "The 100 km/h rule, the RMI certificate, the nearest station and what to "
              "do if the insurer refuses.")), methods=["GET"], response_class=HTMLResponse)
        for role in guides.GUIDES:
            app.add_api_route(path(role, lang), guide_view(role, lang), methods=["GET"], response_class=HTMLResponse)

    def legal_view(page_path: str):
        fn, lang = legal.PAGES[page_path]

        def view(request: Request):
            lp = fn(cfg, lang)
            return text_page(legal.role_of(page_path), lang, lp.eyebrow, lp.h1, lp.body, lp.title,
                             lp.description)(request)
        return view

    for page_path in legal.PAGES:
        app.add_api_route(page_path, legal_view(page_path), methods=["GET"], response_class=HTMLResponse)

    # -- order flow (shared steps, Belgian pages) ---------------------------------------------------------------
    def order_lang(o: dict, request: Request | None = None) -> str:
        asked = request.query_params.get("lang") if request else None
        if asked in LANGS and asked != (o.get("lang") or "fr"):
            store.update(o["id"], lang=asked)
            o["lang"] = asked
        return lang_of(o.get("lang"))

    def back_link(o: dict) -> str:
        q = {k: o[k] for k in ("address", "loss_date", "email") if o[k]} | {"report_lang": report_lang(o["report_type"])}
        if o["lat"] is not None:
            q |= {"lat": o["lat"], "lon": o["lon"]}
        return f"{path('order', lang_of(o.get('lang')))}?" + urlencode(q)

    def private_alt(p: str) -> dict:
        return {lang: f"{p}?lang={lang}" for lang in LANGS}

    def confirm_page(request: Request, o: dict, error: str = "") -> HTMLResponse:
        oid, token = o["id"], o["token"]
        ready = cfg.checkout_ready("be") or cfg.fake_payments
        lang = order_lang(o, request)
        t = tx(lang)
        heading = t("Vérifiez votre commande", "Controleer uw bestelling", "Check your order")
        return inner(heading, heading,
                     be_site.confirm(o, prices[lang], back_link(o), ready, error, lang,
                                     action=f"{MARKET.confirm_path(oid, token)}/paiement")
                     + site.checkout_beacon(oid, "be"),
                     lang, eyebrow=t("Étape 2 sur 3", "Stap 2 van 3", "Step 2 of 3"), map_assets=True,
                     here=private_alt(MARKET.confirm_path(oid, token)))

    def consent_error(o: dict) -> str:
        return tx(lang_of(o.get("lang")))(
            "Pour recevoir le relevé immédiatement, cochez la case : la fourniture immédiate met fin au droit de "
            "rétractation.", "Vink het vakje aan om het rapport meteen te krijgen: de onmiddellijke levering beëindigt "
            "het herroepingsrecht.", "To receive the report now, tick the box: immediate delivery ends the right of "
            "withdrawal.")

    def payment_unavailable(request: Request, o: dict) -> HTMLResponse:
        lang = lang_of(o.get("lang"))
        t = tx(lang)
        return inner(t("Paiement indisponible", "Betalen niet beschikbaar", "Payment unavailable"),
                     t("Le paiement est momentanément indisponible", "Betalen is momenteel niet mogelijk",
                       "Payment is unavailable right now"),
                     '<div class="panel"><p class="err">'
                     + t("La page de paiement n'a pas pu s'ouvrir. Rien n'a été débité. Réessayez dans une minute.",
                         "De betaalpagina kon niet openen. Er werd niets aangerekend. Probeer het over een minuut "
                         "opnieuw.", "The payment page couldn't open. Nothing was charged. Try again in a minute.")
                     + f'</p><div class="actions"><a class="btn btn-navy" href="{MARKET.confirm_path(o["id"], o["token"])}">'
                     + t("Réessayer", "Opnieuw proberen", "Try again") + '</a></div></div>', lang)

    def status_page(request: Request, o: dict, state: str, paid: str) -> HTMLResponse:
        oid, token = o["id"], o["token"]
        lang = order_lang(o, request)
        t = tx(lang)
        d = o["loss_date"]
        where = (f'<p class="lede" style="margin:-6px 0 22px">{escape(o["matched_address"] or o["address"])} · '
                 f'{d[8:10]}/{d[5:7]}/{d[:4]}</p>')

        def show(title, kind, head, text, refresh=None):
            return inner(title, t("Votre relevé météo", "Uw weerrapport", "Your weather report"),
                         where + f'<div class="panel">{site.status_block(kind, head, text)}</div>{paid}', lang,
                         refresh=refresh, eyebrow=t("Étape 3 sur 3", "Stap 3 van 3", "Step 3 of 3"),
                         here=private_alt(MARKET.status_path(oid, token)))

        email = escape(o["email"])
        if state in ("wait_pay", "building"):
            h, x = be_site.status_text(state, lang)
            return show(h, "wait", h, x.format(email=email), refresh=5)
        if state == "ready":
            sent = {"sent": t(f" Une copie a été envoyée à {email}.", f" Een kopie werd verstuurd naar {email}.",
                              f" A copy was sent to {email}."),
                    None: t(f" Nous envoyons une copie à {email}.", f" We sturen een kopie naar {email}.",
                            f" We are sending a copy to {email}.")}.get(o["email_status"], "")
            ready = t("Votre relevé est prêt", "Uw rapport is klaar", "Your report is ready")
            return show(ready, "ok", ready,
                        f'<p>{t("Référence", "Referentie", "Reference")} <span class="rid">{o["report_id"]}</span></p>'
                        f'<div class="actions"><a class="btn btn-amber" href="/orders/{oid}/{token}/report.pdf">'
                        f'{t("Télécharger le PDF", "Pdf downloaden", "Download the PDF")}</a></div>'
                        f'<p class="fine">{t("Ajoutez cette page à vos favoris pour le retélécharger.", "Bewaar deze pagina bij uw favorieten om het opnieuw te downloaden.", "Bookmark this page to download it again.")}{sent}</p>')
        h, x = be_site.status_text(state, lang)
        return show(h, "bad", h, x.format(email=email))

    orders.register(app, ctx, MARKET, orders.OrderPages(
        confirm=confirm_page, status=status_page, unavailable=payment_unavailable, checkout_path="paiement",
        consent_error=consent_error, consent_event=("consent_be", "VI.53 13° waiver accepted")))

    # -- address API ----------------------------------------------------------------------------------------------
    @app.get("/api/be/suggest")
    def api_be_suggest(q: str = ""):
        results, ok = geocode.suggest(q)
        return {"results": results, "ok": ok}

    @app.get("/api/be/geocode")
    def api_be_geocode(q: str = ""):
        hit = geocode.find(q)
        return {"ok": hit is not None, **(hit or {})}

    @app.get("/api/be/reverse")
    def api_be_reverse(lat: float, lon: float):
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise HTTPException(400)
        return geocode.reverse(lat, lon)
