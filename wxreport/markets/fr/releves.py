"""One page per claim type (/fr/releves/<slug>), like the US report pages (report_pages.py): what the report shows
for that claim, a real sample of it (scripts/fr_sample.py → static/fr/art.json "kinds"), who orders it and its limits.

Written for French claims, not translated from the US pages. Same wording rules as site.py: never "certificat" or
"officiel" for our report, never imply Météo-France issues or endorses it.
"""
import json
from dataclasses import dataclass
from datetime import date
from html import escape

from ...brand import mark_svg
from ...site import asset
from . import EN_PREFIX, MULTIDAY_PATHS, PREFIX, THRESHOLDS_KMH, home, link, order_path, tr
from . import check as fr_check
from ...assets import STATIC

UPDATED = date(2026, 12, 8)
ART = STATIC / "fr" / "art.json"


@dataclass(frozen=True)
class Releve:
    kind: str                    # claim type (KINDS), passed to the order form
    slug: str                    # /fr/releves/<slug>
    name: str                    # menu and card title
    menu: str                    # a few words under the name in the menu
    title: str
    h1: str
    description: str
    lede: str
    shows_title: str
    shows: list[str]
    who: list[tuple[str, str]]
    limits_title: str
    limits: list[str]
    faq: list[tuple[str, str]]
    guide: str                   # the guide's slug under /fr/guides

    @property
    def path(self) -> str:
        return f"{PREFIX}/releves/{self.slug}"


RELEVES = [
    Releve(
        "tempete", "tempete", "Tempête, coup de vent", "Toiture, arbre, clôture : la rafale et le seuil de 100 km/h",
        "Relevé tempête : rafale maximale à votre adresse et seuil de 100 km/h — Weather Evidence",
        "Relevé tempête pour votre assurance",
        "La rafale maximale mesurée par chaque station Météo-France autour de votre adresse le jour de la tempête, "
        "son heure, sa distance et sa direction, et le seuil de 100 km/h des contrats. PDF.",
        f"Votre contrat couvre la tempête à partir de {THRESHOLDS_KMH[0]} km/h ? Le relevé donne la rafale maximale de "
        "chaque station proche, son heure, sa distance et sa direction depuis votre adresse, et compte les stations "
        "qui ont atteint le seuil.",
        "Le vent, station par station.",
        [f"La rafale maximale de la station la plus proche, son heure, et si elle atteint {THRESHOLDS_KMH[0]} km/h "
         f"ou {THRESHOLDS_KMH[1]} km/h",
         "Chaque station dans un rayon de 50 km, de la plus proche à la plus éloignée, avec distance et direction",
         "Les rafales heure par heure, la veille et le lendemain, pour une tempête qui passe minuit",
         "La vigilance vent violent en vigueur dans le département, avec ses heures",
         "Une carte des stations autour de l'adresse"],
        [("Propriétaires et locataires", "Joindre la rafale mesurée à la déclaration de sinistre tempête."),
         ("Assurés en désaccord", "Vérifier la station et la valeur qu'a retenues l'assureur pour refuser."),
         ("Syndics et gestionnaires", "Dater les dégâts d'une toiture ou d'un arbre sur une copropriété."),
         ("Artisans couvreurs", "Joindre le relevé au devis après un coup de vent.")],
        "Une mesure à la station, pas sur votre toit.",
        ["Le vent n'est mesuré qu'aux stations : la rafale chez vous a pu être plus forte ou plus faible.",
         "Seules certaines stations mesurent les rafales ; la plus proche peut être à 10 ou 20 km à la campagne.",
         "Une station peut cesser de transmettre pendant la tempête : le relevé le signale, il ne le comble pas.",
         "Le relevé n'est pas une expertise et ne garantit pas l'indemnisation : l'assureur décide selon le contrat."],
        [("Mon assureur parle de 100 km/h : à quelle station ?",
          "Le plus souvent la station Météo-France la plus proche qui mesure les rafales. Le relevé les liste toutes "
          "à moins de 50 km, et dit combien ont atteint 100 km/h et 80 km/h."),
         ("Et si la tempête n'est pas reconnue en catastrophe naturelle ?",
          "La tempête relève de la garantie tempête de votre contrat, pas du régime catastrophe naturelle. Le relevé "
          "liste tout de même les arrêtés pour votre commune.")],
        "tempete-100-km-h-assurance"),
    Releve(
        "grele", "grele-orage", "Grêle, orage", "Voiture, toiture, véranda : grêle et orages observés",
        "Relevé grêle et orage à votre adresse, pour l'assurance — Weather Evidence",
        "Relevé grêle et orage pour votre assurance",
        "La grêle et les orages observés par les stations Météo-France autour de votre adresse, la vigilance orages, "
        "les rafales et la pluie intense heure par heure. PDF.",
        "La grêle a abîmé votre voiture ou votre toiture ? Le relevé dit si les stations principales proches ont "
        "observé de la grêle ou un orage ce jour-là, la veille ou le lendemain, avec les rafales et la pluie tombée "
        "sur votre adresse heure par heure.",
        "Ce qu'ont observé les stations ce jour-là.",
        ["La grêle, le grésil, l'orage et les éclairs observés par chaque station principale proche, la veille, le "
         "jour et le lendemain",
         "Les heures de l'orage, notées heure par heure aux stations, et la chute de température qui l'accompagne",
         "La pluie à votre adresse heure par heure (maille de 1 km) et l'heure la plus pluvieuse",
         "Les rafales maximales des stations proches, avec heure, distance et direction",
         "La vigilance orages en vigueur dans le département (archive depuis novembre 2022)"],
        [("Automobilistes", "Dater un épisode de grêle sur un véhicule garé dehors."),
         ("Débosseleurs", "Joindre la météo du jour au dossier du client."),
         ("Propriétaires", "Appuyer une déclaration pour une toiture, un velux ou des panneaux solaires."),
         ("Acheteurs d'occasion", "Vérifier s'il a grêlé là où une voiture était garée. Le relevé ne parle que du "
                                  "lieu, jamais du véhicule.")],
        "La grêle tombe en couloirs étroits.",
        ["Seules les stations principales notent la grêle : une station peut ne pas l'avoir vue alors qu'elle est "
         "tombée à quelques kilomètres.",
         "Les stations ne mesurent pas la taille des grêlons.",
         "Les données de foudre détaillées (impacts) sont commerciales : le relevé ne les contient pas.",
         "Le relevé n'est pas une expertise et ne garantit pas l'indemnisation."],
        [("Le relevé prouve-t-il qu'il a grêlé chez moi ?",
          "Il dit ce que les stations proches ont observé, avec leur distance. Si aucune n'a noté de grêle, cela ne "
          "prouve pas qu'il n'a pas grêlé chez vous : le relevé le dit aussi."),
         ("Quelle date indiquer ?",
          "Celle du sinistre. Le relevé couvre aussi la veille et le lendemain, pour un orage du soir ou de la nuit.")],
        "grele-assurance-preuve"),
    Releve(
        "eau", "pluie-inondation", "Fortes pluies, inondation", "Dégât des eaux, sous-sol inondé : la pluie à l'adresse",
        "Relevé pluie et inondation : la pluie tombée à votre adresse heure par heure — Weather Evidence",
        "Relevé pluie et inondation pour votre assurance",
        "La pluie tombée sur votre adresse même heure par heure (maille de 1 km), les pluviomètres proches, la "
        "vigilance pluie-inondation et crues et les arrêtés de catastrophe naturelle de la commune. PDF.",
        "Infiltration, sous-sol inondé, coulée de boue ? Le relevé donne la pluie tombée sur votre adresse même, heure "
        "par heure, d'après la réanalyse radar et pluviomètres de Météo-France, avec les pluviomètres proches et les "
        "arrêtés de catastrophe naturelle.",
        "La pluie à votre adresse, heure par heure.",
        ["La pluie à l'adresse heure par heure sur une maille de 1 km (réanalyse COMEPHORE de Météo-France)",
         "L'heure la plus pluvieuse et le cumul de la journée, et le maximum dans les 5 km autour",
         "Les cumuls quotidiens de chaque pluviomètre à moins de 30 km",
         "La vigilance pluie-inondation et crues (archive depuis novembre 2022)",
         "Les arrêtés de catastrophe naturelle de la commune autour de la date"],
        [("Assurés", "Joindre la pluie tombée à une déclaration de dégât des eaux ou d'inondation."),
         ("Copropriétés et syndics", "Dater une infiltration par une terrasse ou une toiture."),
         ("Commerces", "Appuyer une perte d'exploitation après un orage."),
         ("Communes et associations", "Préparer une demande de reconnaissance de catastrophe naturelle.")],
        "Une estimation fine, mais publiée avec retard.",
        ["La réanalyse COMEPHORE est publiée un à deux mois après chaque mois : pour une date récente, le relevé "
         "donne les pluviomètres proches et le dit.",
         "La pluie n'explique pas à elle seule une inondation : les crues et le ruissellement dépendent du terrain.",
         "La reconnaissance de catastrophe naturelle dépend d'un arrêté, pas du relevé.",
         "Le relevé n'est pas une expertise et ne garantit pas l'indemnisation."],
        [("Comment connaître la pluie à mon adresse sans pluviomètre ?",
          "Météo-France combine radar et pluviomètres pour estimer la pluie sur chaque carré de 1 km de côté. Le "
          "relevé lit le carré de votre adresse, heure par heure."),
         ("Y a-t-il eu un arrêté de catastrophe naturelle ?",
          "Le relevé liste les arrêtés publiés pour votre commune autour de la date (base GASPAR, Géorisques).")],
        "pluie-degat-des-eaux-inondation"),
    Releve(
        "gel", "gel-canalisations", "Gel, canalisations gelées", "Canalisation, compteur, chaudière : 8 jours de températures",
        "Relevé gel : températures heure par heure avant le sinistre — Weather Evidence",
        "Relevé gel et canalisations gelées pour votre assurance",
        "Les températures heure par heure sur les huit jours jusqu'au sinistre au thermomètre le plus proche, les "
        "heures à 0 °C ou moins, la plus longue période de gel et la neige. PDF court.",
        "Une canalisation ou un compteur a gelé ? Le relevé montre les températures heure par heure sur la semaine "
        "qui précède, le nombre d'heures à 0 °C ou moins, et la plus longue période de gel sans interruption.",
        "Huit jours de températures, heure par heure.",
        ["La température la plus basse et son heure, au thermomètre Météo-France le plus proche",
         "Les heures à 0 °C ou moins et à -5 °C ou moins sur huit jours, et la plus longue période de gel",
         "Un graphique des huit jours, heures de gel en bleu",
         "Les minimums quotidiens des stations proches, la neige au sol et le verglas observés",
         "La vigilance grand froid ou neige-verglas (archive depuis novembre 2022)"],
        [("Propriétaires", "Joindre les températures à une déclaration de gel de canalisation."),
         ("Résidences secondaires", "Dater le gel dans un logement inoccupé."),
         ("Plombiers et chauffagistes", "Joindre le relevé à la facture de réparation."),
         ("Gestionnaires de biens", "Établir la période de froid pour un logement loué.")],
        "La température dehors, pas dans vos murs.",
        ["Le relevé donne la température de l'air à la station, pas celle d'une canalisation ou d'une pièce.",
         "Un thermomètre peut être en altitude ou à quelques kilomètres : sa distance et son altitude sont indiquées.",
         "Les contrats demandent souvent d'avoir chauffé ou vidangé : le relevé ne peut pas le montrer.",
         "Le relevé n'est pas une expertise et ne garantit pas l'indemnisation."],
        [("Pourquoi huit jours ?",
          "Une canalisation gèle après plusieurs heures ou jours de froid. Le relevé couvre la semaine avant la date "
          "et la date elle-même, pour montrer la durée du gel."),
         ("Quelle date indiquer ?",
          "Le jour où vous avez constaté la fuite ou le gel. Le relevé remonte de sept jours.")],
        "gel-canalisations-assurance"),
    Releve(
        "route", "accident-route", "Accident de la route", "Verglas, brouillard, pluie : la météo à l'heure de l'accident",
        "Relevé météo d'un accident de la route : verglas, brouillard, pluie — Weather Evidence",
        "Relevé météo pour un accident de la route",
        "La visibilité, la température de l'air et de la chaussée, le verglas et le brouillard observés, la pluie et le "
        "vent heure par heure au lieu de l'accident. PDF court.",
        "Verglas, brouillard, chaussée mouillée ? Placez le lieu de l'accident sur la carte : le relevé donne la "
        "visibilité, la température de l'air et de la chaussée, la pluie et le vent heure par heure aux stations "
        "proches.",
        "Les conditions de route, heure par heure.",
        ["La visibilité la plus basse et les heures sous 1 km, à la station la plus proche qui la mesure",
         "La température de l'air et, là où elle est mesurée, celle de la chaussée",
         "Le verglas, le brouillard et la neige observés par les stations principales",
         "La pluie au lieu de l'accident heure par heure et les rafales",
         "Un graphique de la journée : visibilité, pluie, températures"],
        [("Conducteurs", "Joindre la météo au constat amiable ou à la déclaration."),
         ("Motards et cyclistes", "Dater une chute sur une chaussée glissante."),
         ("Gestionnaires de flotte", "Documenter les conditions d'un sinistre de véhicule."),
         ("Avocats des victimes", "Rassembler les mesures publiques d'un jour donné.")],
        "La route à la station, pas au virage.",
        ["Peu de stations mesurent la température de la chaussée ; le relevé dit laquelle et à quelle distance.",
         "Le verglas et le brouillard peuvent être très locaux : un creux ou un pont gèle avant la station.",
         "Le relevé ne dit rien des responsabilités dans l'accident.",
         "Le relevé n'est pas une expertise et ne garantit pas l'indemnisation."],
        [("Comment indiquer un lieu sans adresse ?",
          "Sur le formulaire, placez un point sur la carte : le relevé utilise ces coordonnées."),
         ("L'heure de l'accident apparaît-elle ?",
          "Le relevé couvre la journée heure par heure, en heure de Paris : vous lisez la ligne de l'heure de "
          "l'accident.")],
        "accident-verglas-brouillard-meteo"),
]
# The same pages in English (/fr/en/reports/<slug>), for English speakers with a French address. The report they buy
# is the same French PDF.
EN = {
    "tempete": dict(
        slug="storm", name="Storm, high wind", menu="Roof, tree, fence: the gust and the 100 km/h threshold",
        title="Storm report: the highest gust at your address in France and the 100 km/h threshold — Weather Evidence",
        h1="Storm report for your insurance claim in France",
        description="The highest gust measured by each Météo-France station around your address on the day of the "
                    "storm, its time, distance and direction, and the 100 km/h threshold of French policies. PDF.",
        lede=f"Your French home policy covers storms from {THRESHOLDS_KMH[0]} km/h? The report gives the highest gust at "
             "each nearby station, its time, its distance and direction from your address, and counts the stations "
             "that reached the threshold.",
        shows_title="The wind, station by station.",
        shows=[f"The highest gust at the nearest station, its time, and whether it reached {THRESHOLDS_KMH[0]} km/h or "
               f"{THRESHOLDS_KMH[1]} km/h",
               "Every station within 50 km, nearest first, with distance and direction",
               "Gusts hour by hour, the day before and the day after, for a storm that crosses midnight",
               "The violent-wind warning in force in the département, with its hours",
               "A map of the stations around the address"],
        who=[("Homeowners and tenants", "Attach the measured gust to a storm claim."),
             ("Policyholders in a dispute", "Check the station and the value the insurer used to refuse."),
             ("Second-home owners", "Find out what hit the house while you were away."),
             ("Roofers", "Attach the report to a quote after a gale.")],
        limits_title="A reading at the station, not on your roof.",
        limits=["Wind is only measured at stations: the gust at your home may have been stronger or weaker.",
                "Only some stations measure gusts; the nearest one can be 10 or 20 km away in the countryside.",
                "A station can stop transmitting during a storm: the report says so, it doesn't fill the gap.",
                "The report is not an expert opinion and doesn't guarantee a payout: the insurer decides under the "
                "policy."],
        faq=[("My insurer mentions 100 km/h: at which station?",
              "Usually the nearest Météo-France station that measures gusts. The report lists every one within 50 km "
              "and says how many reached 100 km/h and 80 km/h."),
             ("What if the storm isn't declared a natural disaster?",
              "Storm damage falls under your policy's storm cover (garantie tempête), not the natural disaster scheme. "
              "The report still lists the decrees for your commune.")]),
    "grele": dict(
        slug="hail", name="Hail, thunderstorm", menu="Car, roof, conservatory: hail and storms observed",
        title="Hail and thunderstorm report for an address in France — Weather Evidence",
        h1="Hail and thunderstorm report for your claim in France",
        description="Hail and thunderstorms observed by Météo-France stations around your address, the thunderstorm "
                    "warning, gusts and heavy rain hour by hour. PDF.",
        lede="Hail damaged your car or your roof? The report says whether the main stations nearby observed hail or a "
             "thunderstorm that day, the day before or after, with the gusts and the rain that fell on your address "
             "hour by hour.",
        shows_title="What the stations observed that day.",
        shows=["Hail, small hail, thunderstorms and lightning observed by each main station nearby, the day before, "
               "the day and the day after",
               "The hours of the storm, noted hour by hour at the stations, and the drop in temperature that comes with it",
               "Rain at your address hour by hour (1 km grid) and the wettest hour",
               "The highest gusts at nearby stations, with time, distance and direction",
               "The thunderstorm warning in force in the département (archive from November 2022)"],
        who=[("Drivers", "Date a hailstorm on a car parked outside."),
             ("Dent repairers", "Add the day's weather to the customer's claim file."),
             ("Homeowners", "Support a claim for a roof, skylight or solar panels."),
             ("Used-car buyers", "Check whether hail fell where a car was kept. The report is about the place, never "
                                 "the vehicle.")],
        limits_title="Hail falls in narrow strips.",
        limits=["Only the main stations record hail: a station may miss hail that fell a few kilometres away.",
                "Stations don't measure hailstone size.",
                "Detailed lightning data (strikes) is commercial: the report doesn't include it.",
                "The report is not an expert opinion and doesn't guarantee a payout."],
        faq=[("Does the report prove it hailed at my home?",
              "It says what nearby stations observed, with their distance. If none recorded hail, that doesn't prove "
              "it didn't hail at your home: the report says so too."),
             ("Which date should I give?",
              "The date of the loss. The report also covers the day before and after, for an evening or night "
              "storm.")]),
    "eau": dict(
        slug="rain-flooding", name="Heavy rain, flooding", menu="Water damage, flooded basement: rain at the address",
        title="Rain and flood report: the rain that fell on your address in France — Weather Evidence",
        h1="Rain and flood report for your claim in France",
        description="The rain that fell on your address itself, hour by hour (1 km grid), the nearby rain gauges, the "
                    "rain-flood warnings and the natural disaster decrees for your commune. PDF.",
        lede="A leak, a flooded basement, a mudslide? The report gives the rain that fell on your address itself, hour "
             "by hour, from Météo-France's radar and rain-gauge reanalysis, with the nearby gauges and the natural "
             "disaster decrees.",
        shows_title="Rain at your address, hour by hour.",
        shows=["Rain at the address hour by hour on a 1 km grid (Météo-France COMEPHORE reanalysis)",
               "The wettest hour and the day's total, and the highest within 5 km",
               "Daily totals of every rain gauge within 30 km",
               "Rain-flood and river-flood warnings (archive from November 2022)",
               "Natural disaster decrees (arrêtés de catastrophe naturelle) for the commune around the date"],
        who=[("Policyholders", "Attach the rainfall to a water damage or flood claim."),
             ("Co-owners and managing agents", "Date a leak through a terrace or roof."),
             ("Shops", "Support a business-interruption claim after a storm."),
             ("Second-home owners", "Find out what happened while the house was empty.")],
        limits_title="A fine estimate, published late.",
        limits=["The COMEPHORE reanalysis is published one to two months after each month: for a recent date the "
                "report uses the nearby gauges and says so.",
                "Rain alone doesn't explain a flood: rivers and runoff depend on the ground.",
                "Natural disaster status depends on a decree, not on the report.",
                "The report is not an expert opinion and doesn't guarantee a payout."],
        faq=[("How can you know the rain at my address without a gauge?",
              "Météo-France combines radar and rain gauges to estimate the rain on every 1 km square. The report reads "
              "your address's square, hour by hour."),
             ("Was there a natural disaster decree?",
              "The report lists the decrees published for your commune around the date (GASPAR database, "
              "Géorisques).")]),
    "gel": dict(
        slug="frost-frozen-pipes", name="Frost, frozen pipes", menu="Pipe, water meter, boiler: 8 days of temperatures",
        title="Frost report: hour-by-hour temperatures before the loss, France — Weather Evidence",
        h1="Frost and frozen pipes report for your claim in France",
        description="Hour-by-hour temperatures over the eight days to the loss at the nearest thermometer, the hours "
                    "at or below 0 °C, the longest frost spell and snow. Short PDF.",
        lede="A pipe or water meter froze? The report shows the hour-by-hour temperatures over the week before, the "
             "number of hours at or below 0 °C, and the longest unbroken frost spell.",
        shows_title="Eight days of temperatures, hour by hour.",
        shows=["The lowest temperature and its time, at the nearest Météo-France thermometer",
               "Hours at or below 0 °C and -5 °C over eight days, and the longest frost spell",
               "A chart of the eight days, frost hours in blue",
               "Daily lows at nearby stations, snow depth and ice observed",
               "The extreme-cold or snow-ice warning (archive from November 2022)"],
        who=[("Homeowners", "Attach the temperatures to a frozen pipe claim."),
             ("Second-home owners", "Date the frost in an empty house."),
             ("Plumbers and heating engineers", "Attach the report to the repair invoice."),
             ("Letting agents", "Establish the cold spell for a rented home.")],
        limits_title="The temperature outside, not inside your walls.",
        limits=["The report gives the air temperature at the station, not inside a pipe or a room.",
                "A thermometer can be higher up or a few kilometres away: its distance and altitude are shown.",
                "Policies often require heating or draining: the report can't show that.",
                "The report is not an expert opinion and doesn't guarantee a payout."],
        faq=[("Why eight days?",
              "A pipe freezes after hours or days of cold. The report covers the week before the date and the date "
              "itself, to show how long the frost lasted."),
             ("Which date should I give?",
              "The day you found the leak or the frost. The report goes back seven days.")]),
    "route": dict(
        slug="road-accident", name="Road accident", menu="Ice, fog, rain: the weather at the time of the accident",
        title="Weather report for a road accident in France: ice, fog, rain — Weather Evidence",
        h1="Weather report for a road accident in France",
        description="Visibility, air and road surface temperature, ice and fog observed, rain and wind hour by hour "
                    "at the place of the accident. Short PDF.",
        lede="Black ice, fog, a wet road? Place the accident on the map: the report gives the visibility, the air and "
             "road surface temperature, the rain and the wind hour by hour at nearby stations.",
        shows_title="Road conditions, hour by hour.",
        shows=["The lowest visibility and the hours under 1 km, at the nearest station that measures it",
               "Air temperature and, where it is measured, road surface temperature",
               "Ice, fog and snow observed by the main stations",
               "Rain at the accident site hour by hour, and gusts",
               "A chart of the day: visibility, rain, temperatures"],
        who=[("Drivers", "Attach the weather to the accident report (constat amiable) or the claim."),
             ("Motorcyclists and cyclists", "Date a fall on a slippery road."),
             ("Fleet managers", "Record the conditions of a vehicle claim."),
             ("Lawyers", "Gather the public measurements for a given day.")],
        limits_title="The road at the station, not at the bend.",
        limits=["Few stations measure the road surface temperature; the report says which one and how far.",
                "Ice and fog can be very local: a dip or a bridge freezes before the station does.",
                "The report says nothing about who was at fault.",
                "The report is not an expert opinion and doesn't guarantee a payout."],
        faq=[("How do I give a place without an address?",
              "On the order form, place a pin on the map: the report uses those coordinates."),
             ("Does the time of the accident appear?",
              "The report covers the day hour by hour, in Paris time: read the row for the hour of the "
              "accident.")]),
}


def _en(r: "Releve", field: str):
    return EN[r.kind][field]


def url(r: "Releve", lang: str = "fr") -> str:
    return f"{EN_PREFIX}/reports/{EN[r.kind]['slug']}" if lang == "en" else r.path


Releve.url = url
BY_PATH = {r.path: r for r in RELEVES}
BY_PATH_EN = {url(r, "en"): r for r in RELEVES}
# The header's Relevés menu: the full report (the landing page) first, then one page per claim type.
MENU = [("Relevé complet", PREFIX, "Toutes les mesures du jour, pour tout sinistre"),
        *((r.name, r.path, r.menu) for r in RELEVES)]


def menu(lang: str = "fr") -> list[tuple[str, str, str]]:
    from ...multiday import menu_words
    several = (menu_words(lang)[0], MULTIDAY_PATHS[lang], menu_words(lang)[1])
    if lang != "en":
        return [*MENU, several]
    return [("Full report", EN_PREFIX, "Every measurement of the day, for any claim"),
            *((_en(r, "name"), url(r, "en"), _en(r, "menu")) for r in RELEVES), several]


INDEX = {"fr": f"{PREFIX}/releves", "en": f"{EN_PREFIX}/reports"}    # the overview of every report


def alternates(r: "Releve") -> dict:
    return {"fr": r.path, "en": url(r, "en")}


def _art(kind: str) -> dict | None:
    if not ART.exists():
        return None
    return json.loads(ART.read_text()).get("kinds", {}).get(kind)


def _sample_card(a: dict, lang: str) -> str:
    t = tr(lang)
    en = lang == "en" and "chart_en" in a
    facts = "".join(f"<div><dt>{escape(k)}</dt><dd><b>{escape(v)}</b>{escape(n)}</dd></div>" for k, v, n in a["facts"])
    return f"""<div class="rp rp-auto"><div class="rp-head">{mark_svg(24)}<div><div class="k">{t("Exemple de relevé", "Sample report")} · {a["pages"]} pages</div>
<b>{escape(a["place"])}</b><span>{escape(a["date_en"] if en else a["date"])}</span></div></div>
<figure class="rp-chart">{a["chart_en"] if en else a["chart"]}<figcaption class="vis-cap">{escape(a["caption_en"] if en else a["caption"])}</figcaption></figure>
{'<p class="rp-note">Page 1 of the report, in French:</p>' if lang == "en" else ""}<dl class="facts">{facts}</dl>
<div class="rp-foot"><span>{t("Vraies mesures, vrai relevé", "Real measurements, real report")}</span><a href="{asset(a["pdf"])}" target="_blank" rel="noopener">{t("Ouvrir l'exemple complet", "Open the full sample")} →</a></div></div>"""


def _start(kind: str, label: str, lang: str) -> str:
    return f'<a class="btn btn-amber" href="{order_path(lang)}?type={kind}">{label}</a>'


def _hero_action(r: "Releve", price: str, sample_btn: str, pdf: str, lang: str) -> str:
    """The free check first (fr/check.py), the report after it; a kind outside CHECK_KINDS keeps the order button."""
    t = tr(lang)
    if r.kind in fr_check.CHECK_KINDS:
        return (f'<div class="hero-check">{fr_check.hero(lang, r.kind, sample_href=pdf or f"{home(lang)}#exemple",
                                                          order_href=f"{order_path(lang)}?type={r.kind}")}</div>')
    return f'<div class="cta-row">{_start(r.kind, t("Obtenir ce relevé", "Get this report") + f" — {price}", lang)}{sample_btn}</div>'


def _end_action(r: "Releve", lang: str) -> str:
    t = tr(lang)
    if r.kind in fr_check.CHECK_KINDS:
        return fr_check.check_form(fr_check.path(lang), fr_check.words(lang), fr_check.api(lang), kind=r.kind,
                                   variant="plain")
    return _start(r.kind, t("Commencer", "Get started"), lang)


def body(r: Releve, price: str, cards: str, credits: str, lang: str = "fr") -> str:
    t = tr(lang)
    f = (lambda k: _en(r, k)) if lang == "en" else (lambda k: getattr(r, k))
    a = _art(r.kind)
    pdf = asset(a["pdf"]) if a else ""
    shows = "".join(f"<li>{escape(x)}</li>" for x in f("shows"))
    who = "".join(f"<li><h3>{escape(x)}</h3><p>{escape(y)}</p></li>" for x, y in f("who"))
    limits = "".join(f"<li>{escape(x)}</li>" for x in f("limits"))
    faq = "".join(f"<details><summary>{escape(q)}</summary><p>{escape(x)}</p></details>" for q, x in f("faq"))
    sample_btn = (f'<a class="btn btn-ghost-dark" href="{pdf}" target="_blank" rel="noopener">'
                  f'{t("Voir un exemple", "View a sample")}</a>' if a else "")
    pages = (f"""<div class="rs-pages"><a href="{pdf}#page=2" target="_blank" rel="noopener"><img loading="lazy" width="935"
height="1210" src="{asset(f"fr/exemple-{r.kind}-p2.webp")}" alt="{t("Page 2 de l'exemple", "Page 2 of the sample")}"></a>
<a href="{pdf}" target="_blank" rel="noopener"><img loading="lazy" width="935" height="1210"
src="{asset(f"fr/exemple-{r.kind}-p1.webp")}" alt="{t("Page 1 de l'exemple", "Page 1 of the sample")}"></a></div>""" if a else "")
    name = f("name")
    eyebrow = t(f"Relevé {name.lower()}", f"{name} report")
    return f"""<section class="hero rh"><div class="wrap rh-main"><div>
<nav class="crumbs" aria-label="{t("Fil d'Ariane", "Breadcrumb")}"><a href="{home(lang)}">{t("Accueil", "Home")}</a> / {escape(name)}</nav>
<p class="eyebrow">{escape(eyebrow)}</p><h1>{escape(f("h1"))}</h1><p class="lede">{escape(f("lede"))}</p>
{_hero_action(r, price, sample_btn, pdf, lang)}
<ul class="assure"><li>{t("Toute la France métropolitaine", "All of mainland France")}</li><li>{t("PDF en une minute", "PDF in a minute")}</li><li>{t("Sans abonnement", "No subscription")}</li></ul>
<p class="rh-up">{t(f"Mis à jour le {UPDATED.day} décembre {UPDATED.year}", f"Updated {UPDATED.day} December {UPDATED.year}")}</p></div>
{_sample_card(a, lang) if a else ""}</div></section>
<section class="rs"><div class="wrap rs-two"><div><p class="eyebrow">{t("Ce qu'il montre", "What it shows")}</p><h2>{escape(f("shows_title"))}</h2>
<ul class="rc-list">{shows}</ul><p class="rs-more">{t(
    f'La première page commence par ces mesures ; le relevé contient aussi toutes les autres (vent, pluie, orage, gel, brouillard, vigilances), comme le <a href="{home(lang)}">relevé complet</a>.',
    f'Page 1 starts with these measurements; the report also holds all the others (wind, rain, thunderstorms, frost, fog, warnings), like the <a href="{home(lang)}">full report</a>. The report is in French, for your French insurer.')}</p></div>{pages}</div></section>
<section class="rs alt"><div class="wrap"><div class="section-head"><p class="eyebrow">{t("Pour qui", "Who it's for")}</p>
<h2>{t("Qui commande ce relevé, et pourquoi.", "Who orders this report, and why.")}</h2></div><ul class="rs-who">{who}</ul></div></section>
<section class="rs"><div class="wrap rs-lim"><div><p class="eyebrow">{t("Ce qu'il ne montre pas", "What it doesn't show")}</p><h2>{escape(f("limits_title"))}</h2>
<p class="lede">{t("Un relevé de données publiques a ses limites. Les voici avant l'achat.", "A compilation of public data has limits. Here they are before you buy.")}</p></div>
<ul class="rs-limits">{limits}</ul></div></section>
<section class="rs alt"><div class="wrap"><div class="section-head"><p class="eyebrow">{t("Comment ça marche", "How it works")}</p>
<h2>{t("Commandé en une minute, livré dans la suivante.", "Ordered in a minute, delivered in another.")}</h2></div><ol class="steps">
<li><div><b>{t("Indiquez le lieu et la date", "Enter the place and the date")}</b><span>{t("Choisissez l'adresse dans les suggestions, ou placez un point sur la carte.", "Pick the address from the suggestions, or place a pin on the map.")}</span></div></li>
<li><div><b>{t("Vérifiez l'emplacement et payez", "Check the location and pay")}</b><span>{t(f"Vous voyez le point exact sur la carte avant de payer {price}. Paiement sécurisé par Creem.", f"You see the exact spot on the map before paying {price}. Secure checkout by Creem.")}</span></div></li>
<li><div><b>{t("Téléchargez le PDF", "Download the PDF")}</b><span>{t("Construit à partir des données Météo-France pendant que vous patientez, et envoyé par e-mail.", "Built from Météo-France data while you wait, and sent by email.")}</span></div></li></ol></div></section>
<section class="rs"><div class="wrap"><div class="section-head center"><p class="eyebrow">Questions</p>
<h2>{t("Questions fréquentes.", "Common questions.")}</h2></div><div class="faq">{faq}</div>
<p class="rs-more">{t("Pour aller plus loin :", "To go further:")} <a href="{link(PREFIX + "/guides/" + r.guide, lang)}">{t("le guide", "the guide")}</a>.</p></div></section>
<section class="rs alt"><div class="wrap"><div class="section-head"><p class="eyebrow">{t("Autres relevés", "Other reports")}</p>
<h2>{t("Pour un autre sinistre.", "For another claim.")}</h2></div><div class="rt-grid rt-three rt-compact">{cards}</div>{credits}</div></section>
<section class="cta cta-check"><div class="wrap"><h2>{escape(name)}{t(" : le temps qu'il faisait chez vous ce jour-là.", ": the weather at your home that day.")}</h2>
<p>{t(f"{price} le PDF, à partir des données publiques de Météo-France.", f"{price} per PDF, from Météo-France public data.")}</p>{_end_action(r, lang)}</div></section>"""
