"""One page per claim type (/fr/releves/<slug>), like the US report pages (report_pages.py): what the report shows
for that claim, a real sample of it (scripts/fr_sample.py → static/fr/art.json "kinds"), who orders it and its limits.

Written for French claims, not translated from the US pages. Same wording rules as site.py: never "certificat" or
"officiel" for our report, never imply Météo-France issues or endorses it.
"""
import json
from dataclasses import dataclass
from datetime import date
from html import escape
from pathlib import Path

from ..brand import mark_svg
from ..site import asset
from . import PREFIX, THRESHOLDS_KMH

UPDATED = date(2026, 12, 8)
ART = Path(__file__).resolve().parent.parent / "static" / "fr" / "art.json"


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
BY_PATH = {r.path: r for r in RELEVES}
# The header's Relevés menu: the full report (the landing page) first, then one page per claim type.
MENU = [("Relevé complet", PREFIX, "Toutes les mesures du jour, pour tout sinistre"),
        *((r.name, r.path, r.menu) for r in RELEVES)]


def _art(kind: str) -> dict | None:
    if not ART.exists():
        return None
    return json.loads(ART.read_text()).get("kinds", {}).get(kind)


def _sample_card(a: dict) -> str:
    facts = "".join(f"<div><dt>{escape(k)}</dt><dd><b>{escape(v)}</b>{escape(n)}</dd></div>" for k, v, n in a["facts"])
    return f"""<div class="rp rp-auto"><div class="rp-head">{mark_svg(24)}<div><div class="k">Exemple de relevé · {a["pages"]} pages</div>
<b>{escape(a["place"])}</b><span>{escape(a["date"])}</span></div></div>
<figure class="rp-chart">{a["chart"]}<figcaption class="vis-cap">{escape(a["caption"])}</figcaption></figure>
<dl class="facts">{facts}</dl>
<div class="rp-foot"><span>Vraies mesures, vrai relevé</span><a href="{asset(a["pdf"])}" target="_blank" rel="noopener">Ouvrir
l'exemple complet →</a></div></div>"""


def _start(kind: str, label: str) -> str:
    return f'<a class="btn btn-amber" href="{PREFIX}/commande?type={kind}">{label}</a>'


def body(r: Releve, price: str, cards: str, credits: str) -> str:
    a = _art(r.kind)
    pdf = asset(a["pdf"]) if a else ""
    shows = "".join(f"<li>{escape(x)}</li>" for x in r.shows)
    who = "".join(f"<li><h3>{escape(x)}</h3><p>{escape(y)}</p></li>" for x, y in r.who)
    limits = "".join(f"<li>{escape(x)}</li>" for x in r.limits)
    faq = "".join(f"<details><summary>{escape(q)}</summary><p>{escape(x)}</p></details>" for q, x in r.faq)
    sample_btn = (f'<a class="btn btn-ghost-dark" href="{pdf}" target="_blank" rel="noopener">Voir un exemple</a>'
                  if a else "")
    pages = (f"""<div class="rs-pages"><a href="{pdf}#page=2" target="_blank" rel="noopener"><img loading="lazy" width="935"
height="1210" src="{asset(f"fr/exemple-{r.kind}-p2.webp")}" alt="Page 2 de l'exemple"></a>
<a href="{pdf}" target="_blank" rel="noopener"><img loading="lazy" width="935" height="1210"
src="{asset(f"fr/exemple-{r.kind}-p1.webp")}" alt="Page 1 de l'exemple"></a></div>""" if a else "")
    return f"""<section class="hero rh"><div class="wrap rh-main"><div>
<nav class="crumbs" aria-label="Fil d'Ariane"><a href="{PREFIX}">Accueil</a> / {escape(r.name)}</nav>
<p class="eyebrow">Relevé {escape(r.name.lower())}</p><h1>{escape(r.h1)}</h1><p class="lede">{escape(r.lede)}</p>
<div class="cta-row">{_start(r.kind, f"Obtenir ce relevé — {price}")}{sample_btn}</div>
<ul class="assure"><li>Toute adresse en France métropolitaine</li><li>PDF en une minute environ</li><li>Sans abonnement</li></ul>
<p class="rh-up">Mis à jour le {UPDATED.day} décembre {UPDATED.year}</p></div>
{_sample_card(a) if a else ""}</div></section>
<section class="rs"><div class="wrap rs-two"><div><p class="eyebrow">Ce qu'il montre</p><h2>{escape(r.shows_title)}</h2>
<ul class="rc-list">{shows}</ul><p class="rs-more">La première page commence par ces mesures ; le relevé contient
aussi toutes les autres (vent, pluie, orage, gel, brouillard, vigilances), comme le <a href="{PREFIX}">relevé
complet</a>.</p></div>{pages}</div></section>
<section class="rs alt"><div class="wrap"><div class="section-head"><p class="eyebrow">Pour qui</p>
<h2>Qui commande ce relevé, et pourquoi.</h2></div><ul class="rs-who">{who}</ul></div></section>
<section class="rs"><div class="wrap rs-lim"><div><p class="eyebrow">Ce qu'il ne montre pas</p><h2>{escape(r.limits_title)}</h2>
<p class="lede">Un relevé de données publiques a ses limites. Les voici avant l'achat.</p></div>
<ul class="rs-limits">{limits}</ul></div></section>
<section class="rs alt"><div class="wrap"><div class="section-head"><p class="eyebrow">Comment ça marche</p>
<h2>Commandé en une minute, livré dans la suivante.</h2></div><ol class="steps">
<li><div><b>Indiquez le lieu et la date</b><span>Choisissez l'adresse dans les suggestions, ou placez un point sur la
carte.</span></div></li><li><div><b>Vérifiez l'emplacement et payez</b><span>Vous voyez le point exact sur la carte
avant de payer {price}. Paiement sécurisé par Creem.</span></div></li><li><div><b>Téléchargez le PDF</b><span>Construit
à partir des données Météo-France pendant que vous patientez, et envoyé par e-mail.</span></div></li></ol></div></section>
<section class="rs"><div class="wrap"><div class="section-head center"><p class="eyebrow">Questions</p>
<h2>Questions fréquentes.</h2></div><div class="faq">{faq}</div>
<p class="rs-more">Pour aller plus loin : <a href="{PREFIX}/guides/{r.guide}">le guide</a>.</p></div></section>
<section class="rs alt"><div class="wrap"><div class="section-head"><p class="eyebrow">Autres relevés</p>
<h2>Pour un autre sinistre.</h2></div><div class="rt-grid rt-three">{cards}</div>{credits}</div></section>
<section class="cta"><div class="wrap"><h2>{escape(r.name)} : le temps qu'il faisait chez vous ce jour-là.</h2>
<p>{price} le PDF, à partir des données publiques de Météo-France.</p>{_start(r.kind, "Commencer")}</div></section>"""
