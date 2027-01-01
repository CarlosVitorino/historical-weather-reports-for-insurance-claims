"""The Belgium pages (weatherevidence.com/be, /be/nl, /be/en): header, footer, landing page, order form, order pages
and the method page.

Same look as the other markets (site.CSS), with a few extras of its own (CSS below, scoped under .be-). Text written
for Belgian claims, around the one rule that decides a storm claim here: the Royal Decree's 100 km/h at the nearest
RMI station. Every function takes the page's language; t(français, Nederlands, English) keeps the three side by side.
Wording rules: never call the report an "attestation" or "officiel", never imply the RMI issues or endorses it; say
what it contains and where each value comes from. "Attestation de l'IRM" appears only where we explain what that
document is, what it costs and how ours differs.
"""
import json
from datetime import date, timedelta
from html import escape

from ... import BRAND, DOMAIN, SUPPORT_EMAIL, adclicks
from ...assets import STATIC, asset
from ...brand import mark_svg
from ...site import NAV_SCRIPT, PIN_ICON, region_menu, region_switch
from . import LANGS, LOWER_KMH, MIN_DATE, NEAR_KM, THRESHOLD_KMH, alt, path, report_lang, tx, words
from . import check as be_check

SAMPLE_MAP = STATIC / "be" / "site-map.json"
LANG_LABEL = {"fr": "Français", "nl": "Nederlands", "en": "English"}
# The RMI's own paid document, as its price list states it (www.meteo.be, "Produits et services", read 24/12/2026).
RMI_PRICE_EUR = 62
# When the price was last read on the RMI's page (it said "valid until 31 December 2026"; no 2027 price yet on
# 27/12/2026). The card names the month it was read, not the validity date, so it doesn't go stale on 1 January.
RMI_PRICE_SEEN, RMI_PRICE_SEEN_NL, RMI_PRICE_SEEN_EN = "décembre 2026", "december 2026", "December 2026"
RMI_PHONE_END = date(2026, 10, 1)

# Small line icons for the 2026 card (24px grid, drawn at 15-18px, colour from the text).
_SVG = ('<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{d}</svg>')
PHONE_OFF = _SVG.format(s=16, d='<path d="M10.7 13.3a16 16 0 0 0 3.4 2.6l1.3-1.3a2 2 0 0 1 2.1-.5c.8.3 1.7.5 2.6.6a2 2 0 0 '
                               '1 1.7 2v3a2 2 0 0 1-2.2 2A19.8 19.8 0 0 1 3.1 5.2 2 2 0 0 1 5.1 3h3a2 2 0 0 1 2 1.7c.1.9.3 '
                               '1.8.6 2.6a2 2 0 0 1-.5 2.1L8.9 10.7"/><path d="M22 2 2 22"/>')
MAIL_ICON = _SVG.format(s=15, d='<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>')
BOLT_ICON = _SVG.format(s=15, d='<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>')
INFO_ICON = _SVG.format(s=14, d='<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>')

# Extras for the Belgian landing page. Tokens only (docs/design-guide.md).
CSS = """
.be-law{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,.85fr);gap:40px;align-items:start}
.be-law blockquote{margin:22px 0 18px;padding:18px 22px;border-left:3px solid var(--amber);background:#fff;
  border-radius:0 var(--r-md) var(--r-md) 0;color:var(--ink);font-size:1.2rem;line-height:1.45;font-weight:500}
.be-law blockquote small{display:block;margin-top:8px;color:var(--faint);font-size:.8rem;font-weight:400}
.be-law-end{margin:0;color:var(--muted)}
.be-news{background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);padding:26px;box-shadow:var(--shadow)}
.be-tag{display:inline-flex;align-items:center;gap:8px;background:#fbeceb;color:var(--red);border-radius:var(--r-pill);
  padding:6px 12px 6px 10px;font:600 .78rem/1 var(--sans);margin:0 0 14px}
.be-news h3{margin:0 0 20px;font-size:1.25rem;line-height:1.25;letter-spacing:-.01em}
.be-duel{display:grid;grid-template-columns:1fr 1fr;grid-template-rows:repeat(4,auto);column-gap:12px;margin:0 0 18px}
.be-tile{display:grid;grid-row:span 4;grid-template-rows:subgrid;row-gap:0;align-content:start;border-radius:var(--r-md);padding:16px;border:1px solid var(--rule);background:var(--paper)}
.be-tile .l{display:block;font:500 .72rem/1.3 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--faint);margin:0 0 10px}
.be-tile b{display:block;font:650 2rem/1 var(--sans);letter-spacing:-.02em;color:var(--muted);white-space:nowrap}
.be-tile small{display:block;margin:4px 0 12px;color:var(--faint);font-size:.8rem}
.be-tile .w{display:flex;align-items:center;align-self:end;gap:6px;color:var(--muted);font-size:.85rem}
.be-tile .w svg{flex:0 0 auto}
.be-tile.us{background:var(--amber-50);border:1.5px solid var(--amber)}
.be-tile.us .l{color:var(--amber-ink)}
.be-tile.us b,.be-tile.us .w{color:var(--ink)}
.be-foot{display:flex;gap:8px;margin:0;color:var(--faint);font-size:.78rem;line-height:1.5}
.be-foot svg{flex:0 0 auto;margin-top:2px}
@media (max-width:640px){.be-news{padding:20px}.be-tile{padding:13px}.be-tile b{font-size:1.6rem}}
.q .vis.be-pic{padding:0;overflow:hidden;background:#fff}
.q .vis.be-pic img{display:block;width:100%;height:100%;object-fit:cover;object-position:center}
.q .vis.be-fit{padding:10px}
.q .vis.be-fit img{object-fit:contain}
.q .vis.be-v{display:flex;align-items:center;background:#fff}
.be-verdict{border-left:4px solid var(--red);background:var(--paper);border-radius:0 var(--r-xs) var(--r-xs) 0;padding:14px 14px 14px 16px}
.be-verdict b{display:block;font-size:1.02rem;line-height:1.3;color:var(--ink);margin:0 0 8px}
.be-verdict span{display:block;font-size:.84rem;line-height:1.45;color:var(--body)}
@media (max-width:960px){.be-law{grid-template-columns:1fr;gap:24px}.q .vis.be-pic{height:auto;aspect-ratio:1.7}
  .q .vis.be-v{height:auto}}
.be-gallery{grid-template-columns:repeat(4,minmax(0,1fr))}
@media (max-width:960px){.be-gallery{grid-template-columns:repeat(2,minmax(0,1fr))}}
.be-langs{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 22px}
.be-langs a{font:500 .85rem/1 var(--sans);padding:8px 12px;border:1px solid var(--rule);border-radius:var(--r-pill);
  text-decoration:none;color:var(--ink);background:#fff}
.be-langs a[aria-current]{background:var(--navy-900);border-color:var(--navy-900);color:#fff}
.lg-none{background:#9aa5b1}
"""


def style() -> str:
    return f"<style>{CSS}</style>"


def sample_pdf(lang: str) -> str:
    return asset(f"be/exemple-{lang}.pdf")


def has_sample() -> bool:
    return SAMPLE_MAP.exists()


def _home(lang: str) -> str:
    return path("home", lang)


# -- header and footer ---------------------------------------------------------------------------------------------
def nav(price: str, lang: str = "fr", here: dict | None = None) -> str:
    """here: this page's address in each language, for the language switch (the home pages if None)."""
    t = tx(lang)
    home = _home(lang)
    links = (f'<a href="{home}#loi"><b>{t("La règle des 100 km/h", "De regel van 100 km/u", "The 100 km/h rule")}</b>'
             f'<small>{t("Ce que dit l&#39;arrêté royal", "Wat het koninklijk besluit zegt", "What the Royal Decree says")}</small></a>'
             f'<a href="{path("method", lang)}"><b>{t("Méthode", "Methode", "Method")}</b>'
             f'<small>{t("Sources, calculs, limites", "Bronnen, berekening, grenzen", "Sources, calculations, limits")}</small></a>'
             f'<a href="{sample_pdf(lang)}" target="_blank" rel="noopener"><b>{t("Exemple de relevé", "Voorbeeldrapport", "Sample report")}</b>'
             f'<small>{t("Gand, tempête Eunice", "Gent, storm Eunice", "Ghent, Storm Eunice")}</small></a>'
             f'<a href="{path("attest", lang)}"><b>{t("Attestation de l’IRM", "Attest van het KMI", "RMI certificate")}</b>'
             f'<small>{t("Prix, demande, alternative", "Prijs, aanvraag, alternatief", "Price, request, alternative")}</small></a>'
             f'<a href="{path("guides", lang)}"><b>{t("Guides", "Gidsen", "Guides")}</b>'
             f'<small>{t("Refus de l&#39;assureur, station la plus proche…", "Weigering, dichtstbijzijnde station…", "Refused claims, nearest station…")}</small></a>'
             f'<a href="{home}#faq"><b>{t("Questions fréquentes", "Veelgestelde vragen", "Common questions")}</b></a>')
    from ...multiday import menu_words
    from ...site import CHEVRON
    several, several_note = menu_words(lang)
    reports = (f'<a href="{path("order", lang)}"><b>{t("Un jour de sinistre", "Eén schadedag", "One day of loss")}</b>'
               f'<small>{t("La rafale face aux 100 km/h, notre relevé standard", "De windstoot tegenover 100 km/u, ons standaardrapport", "The gust against 100 km/h, our standard report")}</small></a>'
               f'<a href="{path("multiday", lang)}"><b>{escape(several)}</b><small>{escape(several_note)}</small></a>')
    desktop = (f'<details class="ndrop"><summary>{t("Relevés", "Rapporten", "Reports")}{CHEVRON}</summary>'
               f'<div class="ndrop-panel">{reports}</div></details>'
               f'<a class="hide-sm" href="{be_check.path(lang)}">{t("Vérifier", "Controleren", "Check")}</a>'
               f'<a class="hide-sm" href="{path("storms", lang)}">{t("Tempêtes", "Stormen", "Storms")}</a>'
               f'<a class="hide-sm" href="{path("warnings", lang)}">{t("Alertes", "Waarschuwingen", "Warnings")}</a>'
               f'<details class="ndrop"><summary>{t("Ressources", "Info", "Resources")}{CHEVRON}</summary>'
               f'<div class="ndrop-panel">{links}</div></details>')
    mobile = (f'<details class="mnav"><summary aria-label="Menu"><span></span><span></span><span></span></summary>'
              f'<div class="mnav-panel">{region_menu("be", lang, here)}'
              f'<p class="mnav-h">{t("Relevé", "Rapport", "Report")}</p>'
              f'<a href="{be_check.path(lang)}">{t("Vérifier gratuitement", "Gratis controleren", "Check for free")}</a>'
              f'<a href="{path("order", lang)}">{t("Commander", "Bestellen", "Order")} · {price}</a>'
              f'<a href="{path("multiday", lang)}">{escape(several)}</a>'
              f'<a href="{sample_pdf(lang)}" target="_blank" rel="noopener">{t("Exemple de relevé", "Voorbeeldrapport", "Sample report")}</a>'
              f'<p class="mnav-h">{t("Ressources", "Info", "Resources")}</p>'
              f'<a href="{home}#loi">{t("La règle des 100 km/h", "De regel van 100 km/u", "The 100 km/h rule")}</a>'
              f'<a href="{path("storms", lang)}">{t("Tempêtes passées", "Voorbije stormen", "Past storms")}</a>'
              f'<a href="{path("warnings", lang)}">{t("Alertes météo", "Weerwaarschuwingen", "Weather warnings")}</a>'
              f'<a href="{path("method", lang)}">{t("Méthode", "Methode", "Method")}</a>'
              f'<a href="{path("attest", lang)}">{t("Attestation de l’IRM", "Attest van het KMI", "RMI certificate")}</a>'
              f'<a href="{path("guides", lang)}">{t("Guides", "Gidsen", "Guides")}</a>'
              f'<a href="{home}#faq">{t("Questions fréquentes", "Veelgestelde vragen", "Common questions")}</a>'
              f'</div></details>{NAV_SCRIPT}')
    return (f'{desktop}<a class="btn btn-amber" href="{path("order", lang)}">{t("Commander", "Bestellen", "Order")}'
            f'<span class="nav-price"> · {price}</span></a>{region_switch("be", lang, here or alt("home"))}{mobile}')


def footer(lang: str = "fr") -> str:
    t = tx(lang)
    from ...site import LOGO
    langs = "".join(f'<a href="{_home(x)}" hreflang="{x}-BE">{LANG_LABEL[x]}</a>' for x in LANGS if x != lang)
    return f"""<footer><div class="wrap"><div><a class="brand" href="{_home(lang)}" style="margin-bottom:14px">{LOGO}<span>{BRAND}</span></a>
<p>{t(f"{BRAND} n'est pas affilié à l'Institut royal météorologique (IRM) ni à aucun organisme public. Les relevés reprennent "
      "ses données ouvertes (CC BY 4.0) ; ce ne sont pas des attestations officielles ni des expertises.",
      f"{BRAND} is niet verbonden aan het Koninklijk Meteorologisch Instituut (KMI) of aan enige overheidsinstantie. De "
      "rapporten nemen zijn open data over (CC BY 4.0); het zijn geen officiële attesten of expertises.",
      f"{BRAND} is not affiliated with the Royal Meteorological Institute (RMI) or any public body. Reports compile its "
      "open data (CC BY 4.0); they are not official attestations or expert opinions.")}</p></div>
<div><p class="links"><a href="{be_check.path(lang)}">{t("Vérification gratuite", "Gratis controle", "Free check")}</a><a href="{path("method", lang)}">{t("Méthode", "Methode", "Method")}</a>
<a href="{path("guides", lang)}">{t("Guides", "Gidsen", "Guides")}</a><a href="{_home(lang)}#faq">{t("Questions", "Vragen", "Questions")}</a><a href="{path("storms", lang)}">{t("Tempêtes", "Stormen", "Storms")}</a><a href="{path("warnings", lang)}">{t("Alertes météo", "Weerwaarschuwingen", "Weather warnings")}</a><a href="{path("order", lang)}">{t("Commander", "Bestellen", "Order")}</a></p>
<p class="links"><a href="{path("terms", lang)}">{t("Conditions de vente", "Verkoopvoorwaarden", "Terms of sale")}</a><a href="{path("privacy", lang)}">{t("Confidentialité", "Privacy", "Privacy")}</a>
<a href="{path("legal", lang)}">{t("Mentions légales", "Wettelijke vermeldingen", "Legal notice")}</a>{langs}</p>
<p>{t("Contact :", "Contact:", "Contact:")} <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
<p>{DOMAIN} · {t("Données météo : IRM, opendata.meteo.be (CC BY 4.0) · Paiement géré par Creem, notre revendeur",
                 "Weergegevens: KMI, opendata.meteo.be (CC BY 4.0) · Betaling via Creem, onze wederverkoper",
                 "Weather data: RMI, opendata.meteo.be (CC BY 4.0) · Payments processed by Creem, our merchant of record")}</p></div></div></footer>"""


# -- landing page --------------------------------------------------------------------------------------------------
def _sample_card(lang: str) -> str:
    t = tx(lang)
    if not SAMPLE_MAP.exists():
        return ""
    d = json.loads(SAMPLE_MAP.read_text())
    facts = "".join(f"<div><dt>{escape(k)}</dt><dd><b>{escape(v)}</b>{escape(n)}</dd></div>"
                    for k, v, n in d["facts"][lang][:2])
    u = "km/u" if lang == "nl" else "km/h"
    return f"""<div class="rp">
<div class="rp-head">{mark_svg(24)}<div><div class="k">{t("Exemple de relevé · page 1", "Voorbeeldrapport · pagina 1", "Sample report · page 1")}</div>
<b>{escape(d["address"])}</b><span>{t("Date du sinistre : 18 février 2022 (tempête Eunice)", "Schadedatum: 18 februari 2022 (storm Eunice)", "Date of loss: 18 February 2022 (Storm Eunice)")}</span></div></div>
<div id="hero-map" data-src="{asset("be/site-map.json")}" data-site-label="{t("Adresse", "Adres", "Address")}" role="img" aria-label="{t("Carte des stations de l'IRM autour de l'adresse", "Kaart van de KMI-stations rond het adres", "Map of the RMI stations around the address")}"></div>
<ul class="mc-legend"><li><i class="lg lg-site"></i>{t("Adresse", "Adres", "Address")}</li><li><i class="lg lg-strong"></i>{t(f"Rafale de {THRESHOLD_KMH} km/h ou plus", f"Windstoot van {THRESHOLD_KMH} km/u of meer", f"Gust of {THRESHOLD_KMH} km/h or more")}</li>
<li><i class="lg lg-weak"></i>{t("Rafale inférieure", "Lagere windstoot", "Lower gust")}</li><li>{t(f"Rafale max en {u} · cercles tous les 10 km", f"Hoogste windstoot in {u} · cirkels om de 10 km", f"Highest gust in {u} · rings every 10 km")}</li></ul>
<dl class="facts">{facts}</dl>
<div class="rp-foot"><span>{t("Vraies mesures de l'IRM, vrai relevé", "Echte KMI-metingen, echt rapport", "Real RMI readings, real report")}</span><a href="{sample_pdf(lang)}" target="_blank" rel="noopener">{t("Ouvrir l'exemple complet", "Volledig voorbeeld openen", "Open the full sample")} →</a></div>
</div>"""


def _verdict_vis(lang: str) -> str:
    """The sample's verdict as page 1 prints it (its headline and first two sentences), in the page's language."""
    if not SAMPLE_MAP.exists():
        return ""
    head, sub = json.loads(SAMPLE_MAP.read_text())["verdict"][lang]
    short = ". ".join(sub.split(". ")[:2]).rstrip(".") + "."
    return (f'<div class="vis be-v"><div class="be-verdict"><b>{escape(head)}</b><span>{escape(short)}</span></div>'
            f'</div>')


def _faq(lang: str, price: str) -> list[tuple[str, str]]:
    t = tx(lang)
    rmi = t("l'IRM", "het KMI", "the RMI")
    return [
        (t("Est-ce une attestation officielle de l'IRM ?", "Is dit een officieel attest van het KMI?",
           "Is this an official RMI attestation?"),
         t(f"Non. Le relevé reprend les données ouvertes publiées par l'IRM, avec la station, la distance et la "
           f"direction de chaque mesure. Il n'est pas délivré par l'IRM et n'est pas une expertise. Si votre assureur "
           f"exige l'attestation de l'IRM, demandez-la à clim_info@meteo.be ({RMI_PRICE_EUR} € HTVA selon la liste de "
           f"prix de l'IRM) ; le relevé vous dit d'avance ce qu'elle montrera.",
           f"Nee. Het rapport neemt de open data van het KMI over, met het station, de afstand en de richting van elke "
           f"meting. Het wordt niet door het KMI afgeleverd en is geen expertise. Eist uw verzekeraar het attest van "
           f"het KMI, vraag het dan aan via clim_info@meteo.be (€ {RMI_PRICE_EUR} excl. btw volgens de prijslijst van "
           f"het KMI); het rapport vertelt u vooraf wat het zal tonen.",
           f"No. The report compiles the open data the RMI publishes, with the station, distance and direction of "
           f"every reading. It is not issued by the RMI and is not an expert opinion. If your insurer requires the "
           f"RMI's own attestation, ask clim_info@meteo.be for it (€{RMI_PRICE_EUR} excl. VAT on the RMI's price "
           f"list); the report tells you beforehand what it will show.")),
        (t("Que dit la loi sur la tempête ?", "Wat zegt de wet over storm?", "What does the law say about storms?"),
         t(f"Pour les « risques simples » (habitations, petits commerces), l'arrêté royal du 24 décembre 1992 fixe le "
           f"minimum de la garantie tempête : une pointe de vent d'au moins {THRESHOLD_KMH} km/h à la station de l'IRM "
           f"la plus proche, ou des dégâts comparables à des constructions voisines. Votre contrat peut être plus "
           f"favorable ; beaucoup d'assureurs interviennent dès {LOWER_KMH} km/h. Le relevé compare les mesures aux deux "
           f"seuils.",
           f"Voor 'eenvoudige risico's' (woningen, kleine handelszaken) legt het koninklijk besluit van 24 december "
           f"1992 het minimum van de stormdekking vast: een windstoot van minstens {THRESHOLD_KMH} km/u in het "
           f"dichtstbijzijnde station van het KMI, of vergelijkbare schade aan gebouwen in de buurt. Uw polis kan "
           f"gunstiger zijn; veel verzekeraars komen al tussen vanaf {LOWER_KMH} km/u. Het rapport legt de metingen "
           f"naast beide drempels.",
           f"For 'simple risks' (homes, small shops), the Royal Decree of 24 December 1992 sets the minimum storm "
           f"cover: a peak gust of at least {THRESHOLD_KMH} km/h at the nearest RMI station, or comparable damage to "
           f"nearby buildings. Your policy may be more generous; many insurers pay from {LOWER_KMH} km/h. The report "
           f"compares the readings with both thresholds.")),
        (t("Quelle est « la station la plus proche » ?", "Wat is 'het dichtstbijzijnde station'?",
           "Which is 'the nearest station'?"),
         t("La station de l'IRM la plus proche de votre adresse qui a publié une rafale ce jour-là. Le relevé la nomme, "
           "avec sa distance et sa direction, et donne aussi toutes les autres stations à moins de "
           f"{NEAR_KM} km, sur une carte : une station voisine plus exposée peut avoir mesuré davantage.",
           "Het KMI-station dat het dichtst bij uw adres ligt en die dag een windstoot publiceerde. Het rapport noemt "
           f"het, met afstand en richting, en geeft ook alle andere stations binnen {NEAR_KM} km op een kaart: een "
           "naburig, meer blootgesteld station kan meer gemeten hebben.",
           "The RMI station closest to your address that published a gust that day. The report names it, with its "
           f"distance and direction, and also maps every other station within {NEAR_KM} km: a more exposed station "
           "nearby may have measured more.")),
        (t("Mon assureur l'acceptera-t-il ?", "Zal mijn verzekeraar het aanvaarden?", "Will my insurer accept it?"),
         t("Vous pouvez le joindre à votre déclaration comme preuve de ce que les stations de l'IRM ont mesuré ; "
           "votre assureur décide de ce qu'il accepte, selon votre contrat. Le relevé donne les mesures de l'IRM aux stations les plus "
           "proches, avec leur source et l'heure de chaque rafale : de quoi appuyer votre déclaration ou contester un "
           "refus. Il ne garantit ni que l'assureur l'accepte comme preuve, ni l'indemnisation. Si votre assureur exige "
           "l'attestation de l'IRM, il faut la demander à l'IRM ; en cas de doute, posez-lui la question avant "
           "d'acheter.",
           "U kunt het bij uw schadeaangifte voegen als bewijs van wat de KMI-stations gemeten hebben; uw "
           "verzekeraar beslist wat hij aanvaardt, volgens uw polis. Het rapport geeft de KMI-metingen van de dichtstbijzijnde "
           "stations, met hun bron en het uur van elke windstoot: om uw aangifte te staven of een weigering te "
           "betwisten. Het garandeert niet dat de verzekeraar het als bewijs aanvaardt, en ook geen vergoeding. Eist uw "
           "verzekeraar het attest van het KMI, dan moet u dat bij het KMI aanvragen; vraag het bij twijfel na voor u "
           "koopt.",
           "You can attach it to your claim as evidence of what the RMI's stations measured; your insurer decides "
           "what it accepts, under your policy. The report gives the RMI's readings at the nearest stations, with "
           "their source and the time of each gust, to support your claim or challenge a refusal. It does not "
           "guarantee that the insurer accepts it as evidence, or a payout. If your insurer requires the RMI's "
           "attestation, you need to ask the RMI for it; if unsure, ask your insurer before you buy.")),
        (t("En quelle langue est le relevé ?", "In welke taal is het rapport?", "Which language is the report in?"),
         t("Vous choisissez : français, néerlandais ou anglais, à la commande. Les chiffres, la carte et les courbes "
           "sont les mêmes.",
           "U kiest bij de bestelling: Nederlands, Frans of Engels. De cijfers, de kaart en de grafieken zijn dezelfde.",
           "You choose when you order: French, Dutch or English. The figures, the map and the charts are the same.")),
        (t("Quelles dates puis-je demander ?", "Welke data kan ik aanvragen?", "Which dates can I order?"),
         t(f"Tout jour terminé depuis {MIN_DATE.year}, jusqu'à hier. Les données des derniers jours sont publiées "
           "avant la validation de l'IRM : le relevé indique les mesures pas encore validées.",
           f"Elke afgelopen dag sinds {MIN_DATE.year}, tot gisteren. De gegevens van de laatste dagen worden "
           "gepubliceerd vóór de validatie door het KMI: het rapport geeft aan welke metingen nog niet gevalideerd zijn.",
           f"Any finished day since {MIN_DATE.year}, up to yesterday. The last days' data is published before the "
           "RMI validates it: the report marks the readings not yet validated.")),
        (t("Et la grêle ou les avertissements de l'IRM ?", "En hagel of de waarschuwingen van het KMI?",
           "What about hail or RMI warnings?"),
         t(f"Les stations de l'IRM ne publient pas d'observation de grêle en données ouvertes, et les avertissements "
           f"passés (codes jaune, orange, rouge) ne sont pas publiés en données ouvertes non plus. Le relevé s'en tient "
           f"donc à ce qui est mesuré : rafales, vent, pluie, température. Il le dit en annexe.",
           f"De KMI-stations publiceren geen hagelwaarnemingen als open data, en de waarschuwingen uit het verleden "
           f"(code geel, oranje, rood) evenmin. Het rapport houdt zich dus aan wat gemeten wordt: windstoten, wind, "
           f"neerslag, temperatuur. Het vermeldt dat in de bijlage.",
           f"The RMI's stations publish no hail observations as open data, and past warnings (yellow, orange, red) "
           f"are not published as open data either. The report sticks to what is measured: gusts, wind, rain, "
           f"temperature. Its annex says so.")),
        (t("Que se passe-t-il si le relevé ne peut pas être produit ?", "Wat als het rapport niet gemaakt kan worden?",
           "What if the report can't be produced?"),
         t(f'Nous sommes prévenus automatiquement et vous livrons le relevé ou vous remboursons. Voir les <a href="{path("terms", "fr")}">conditions de vente</a>.',
           f'We worden automatisch verwittigd en leveren het rapport of betalen u terug. Zie de <a href="{path("terms", "nl")}">verkoopvoorwaarden</a>.',
           f'We are alerted automatically and deliver the report or refund you. See the <a href="{path("terms", "en")}">terms of sale</a>.')),
        (t("Qui encaisse le paiement ?", "Wie int de betaling?", "Who takes the payment?"),
         t(f'Creem (creem.io), notre revendeur. Il encaisse le paiement ({price} TVA comprise), applique la TVA et vous envoie le reçu. Question sur une commande : <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>.',
           f'Creem (creem.io), onze wederverkoper. Creem int de betaling ({price} incl. btw), past de btw toe en stuurt u het ontvangstbewijs. Vraag over een bestelling: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>.',
           f'Creem (creem.io), our reseller. It takes the payment ({price} incl. VAT), handles VAT and sends you the receipt. Questions about an order: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a>.')),
    ]


def landing(price: str, lang: str = "fr") -> str:
    t = tx(lang)
    order = path("order", lang)
    u = "km/u" if lang == "nl" else "km/h"
    hero = f"""<section class="hero"><div class="wrap hero-main">
<div><p class="eyebrow">{t("Relevé météo · toute adresse en Belgique", "Weerrapport · elk adres in België", "Weather report · any address in Belgium")}</p>
<h1>{t("Le vent a-t-il atteint 100 km/h chez vous ?", "Waaide het 100 km/u bij u?", "Did the wind reach 100 km/h at your home?")}</h1>
<p class="lede">{t(f"Vérifiez gratuitement si la station de l'IRM la plus proche a dépassé 100 km/h le jour du sinistre. Le relevé PDF complet (la mesure, la station, la distance, l'heure de la rafale, toutes les stations voisines) est à {price}, en une minute.",
                   f"Controleer gratis of het dichtstbijzijnde KMI-station boven 100 km/u kwam op de dag van de schade. Het volledige pdf-rapport (de meting, het station, de afstand, het uur van de windstoot, alle stations in de buurt) kost {price}, klaar in een minuut.",
                   f"Check for free whether the nearest RMI station passed 100 km/h on the day of the loss. The full PDF report (the reading, the station, the distance, the time of the gust, every nearby station) is {price}, ready in a minute.")}</p>
<div class="hero-check">{be_check.hero(lang, order_href=order)}</div>
<ul class="assure"><li>{t("Flandre, Bruxelles, Wallonie", "Vlaanderen, Brussel, Wallonië", "Flanders, Brussels, Wallonia")}</li><li>{t("En français, néerlandais ou anglais", "In het Nederlands, Frans of Engels", "In French, Dutch or English")}</li><li>{t(f"Toute date depuis {MIN_DATE.year}", f"Elke datum sinds {MIN_DATE.year}", f"Any date since {MIN_DATE.year}")}</li></ul></div>
{_sample_card(lang)}</div>
<div class="hero-strip"><div class="wrap"><span>{t("Construit à partir des données ouvertes de", "Gebouwd op de open data van", "Built from the open data of")}</span><b>{t("IRM · KMI", "KMI · IRM", "RMI · KMI · IRM")}</b>
<b>{t("Adresses : Flandre, Bruxelles, Wallonie", "Adressen: Vlaanderen, Brussel, Wallonië", "Addresses: Flanders, Brussels, Wallonia")}</b></div></div></section>"""

    rmi_price = t(f"{RMI_PRICE_EUR} € HTVA", f"€ {RMI_PRICE_EUR} excl. btw", f"€{RMI_PRICE_EUR} excl. VAT")
    law = f"""<section id="loi"><div class="wrap be-law">
<div><p class="eyebrow">{t("La règle des 100 km/h", "De regel van 100 km/u", "The 100 km/h rule")}</p>
<h2>{t("En Belgique, une tempête se prouve à la station la plus proche.", "In België bewijst u storm aan het dichtstbijzijnde station.", "In Belgium, a storm is proven at the nearest station.")}</h2>
<blockquote>{t(f"«\u00a0… une pointe de vent d'au moins {THRESHOLD_KMH} km/h à la station de l'IRM la plus proche\u00a0…\u00a0»",
                f"„… een windstoot van minstens {THRESHOLD_KMH} km/u in het dichtstbijzijnde station van het KMI\u00a0…”",
                f"“… a peak gust of at least {THRESHOLD_KMH} km/h at the nearest RMI station\u00a0…”")}
<small>{t("Arrêté royal du 24/12/1992, repris dans les contrats d'assurance incendie.", "Koninklijk besluit van 24/12/1992, overgenomen in de brandpolissen.", "Royal Decree of 24/12/1992, as fire policies quote it.")}</small></blockquote>
<p class="be-law-end">{t("Le relevé vous dit en première page si c'est le cas, avec la carte des stations.", "Het rapport zegt u op de eerste pagina of dat zo is, met de kaart van de stations.", "The report tells you on page 1 whether it did, with the station map.")}</p></div>
<aside class="be-news"><p class="be-tag">{PHONE_OFF}{t("Depuis le 1er octobre 2026", "Sinds 1 oktober 2026", "Since 1 October 2026")}</p>
<h3>{t("L'IRM ne donne plus ces chiffres par téléphone.", "Het KMI geeft deze cijfers niet meer telefonisch.", "The RMI no longer gives these figures by phone.")}</h3>
<div class="be-duel"><div class="be-tile"><span class="l">{t("Attestation de l'IRM", "Attest van het KMI", "RMI attestation")}</span><b>{t(f"{RMI_PRICE_EUR} €", f"€ {RMI_PRICE_EUR}", f"€{RMI_PRICE_EUR}")}</b><small>{t("HTVA", "excl. btw", "excl. VAT")}</small><span class="w">{MAIL_ICON}{t("Par e-mail ou courrier", "Per e-mail of post", "By email or post")}</span></div>
<div class="be-tile us"><span class="l">{t("Ce relevé", "Dit rapport", "This report")}</span><b>{price}</b><small>{t("TVA comprise", "incl. btw", "incl. VAT")}</small><span class="w">{BOLT_ICON}{t("PDF en une minute", "Pdf in een minuut", "PDF in a minute")}</span></div></div>
<p class="be-foot">{INFO_ICON}<span>{t(f"Prix affiché sur le site de l'IRM en {RMI_PRICE_SEEN}. Ce relevé n'est pas l'attestation de l'IRM.",
                   f"Prijs vermeld op de website van het KMI in {RMI_PRICE_SEEN_NL}. Dit rapport is niet het attest van het KMI.",
                   f"Price shown on the RMI's website in {RMI_PRICE_SEEN_EN}. This report is not the RMI's attestation.")}</span></p></aside>
</div></section>"""

    pic = lambda name, alt_text: (f'<div class="vis be-pic{" be-fit" if name == "chart" else ""}"><img loading="lazy" src="{asset(f"be/part-{name}-{lang}.webp")}" '  # noqa: E731
                                  f'alt="{escape(alt_text, quote=True)}"></div>')
    what = f"""<section id="contenu" class="alt"><div class="wrap">
<div class="section-head"><p class="eyebrow">{t("Ce que vous obtenez", "Wat u krijgt", "What you get")}</p><h2>{t("Ce qu'un expert regarde, sur la première page.", "Waar een expert naar kijkt, op de eerste pagina.", "What an adjuster looks at, on page 1.")}</h2></div>
<div class="grid3" data-tabs>
<article class="q" data-tab="{t("Réponse", "Antwoord", "Answer")}">{_verdict_vis(lang)}
<h3>{t("La réponse, en une phrase", "Het antwoord, in één zin", "The answer, in one sentence")}</h3><p>{t(
    f"Seuil de {THRESHOLD_KMH} km/h atteint ou non à la station la plus proche, avec la valeur, l'heure, la station, sa distance et sa direction.",
    f"Drempel van {THRESHOLD_KMH} km/u al dan niet bereikt in het dichtstbijzijnde station, met de waarde, het uur, het station, de afstand en de richting.",
    f"Whether {THRESHOLD_KMH} km/h was reached at the nearest station, with the value, the time, the station, its distance and its direction.")}</p></article>
<article class="q" data-tab="{t("Stations", "Stations", "Stations")}">{pic("map", t("La carte des stations", "De kaart van de stations", "The station map"))}
<h3>{t("Toutes les stations voisines", "Alle stations in de buurt", "Every nearby station")}</h3><p>{t(
    "Chaque station de l'IRM autour de l'adresse, sa rafale maximale en rouge ou en bleu, et des cercles tous les 10 km.",
    "Elk KMI-station rond het adres, zijn hoogste windstoot in rood of blauw, en cirkels om de 10 km.",
    "Every RMI station around the address, its highest gust in red or blue, and rings every 10 km.")}</p></article>
<article class="q" data-tab="{t("Journée", "De dag", "The day")}">{pic("chart", t("La journée heure par heure", "De dag uur per uur", "The day hour by hour"))}
<h3>{t("La journée heure par heure", "De dag uur per uur", "The day hour by hour")}</h3><p>{t(
    "Rafales, vent moyen, pluie et température à la station la plus proche, en heure de Bruxelles.",
    "Windstoten, gemiddelde wind, neerslag en temperatuur in het dichtstbijzijnde station, in Brusselse tijd.",
    "Gusts, mean wind, rain and temperature at the nearest station, in Brussels time.")}</p></article>
</div>
<div class="also"><span>{t("Dans chaque relevé :", "In elk rapport:", "In every report:")}</span><span class="t">{t("Veille et lendemain", "Dag ervoor en erna", "Day before and after")}</span>
<span class="t">{t(f"Seuils {THRESHOLD_KMH} et {LOWER_KMH} km/h", f"Drempels {THRESHOLD_KMH} en {LOWER_KMH} km/u", f"{THRESHOLD_KMH} and {LOWER_KMH} km/h thresholds")}</span>
<span class="t">{t("Mesures de 10 minutes publiées", "Gepubliceerde 10-minutenmetingen", "Published 10-minute readings")}</span><span class="t">{t("Validation de l'IRM", "Validatie door het KMI", "RMI validation flags")}</span>
<span class="t">{t("Empreintes des sources", "Vingerafdrukken van de bronnen", "Source fingerprints")}</span></div></div></section>"""

    sample = ""
    if has_sample():
        d = json.loads(SAMPLE_MAP.read_text())
        captions = [t("Verdict, carte, journée", "Besluit, kaart, dag", "Verdict, map, day"),
                    t("Constats et chaque station", "Vaststellingen en elk station", "Findings and every station"),
                    t("Heure par heure", "Uur per uur", "Hour by hour"),
                    t("Mesures publiées et sources", "Gepubliceerde metingen en bronnen", "Published rows and sources")]
        pdf = sample_pdf(lang)
        thumbs = "".join(
            f'<a href="{pdf}#page={i}" target="_blank" rel="noopener"><div class="thumb"><img loading="lazy" '
            f'src="{asset(f"be/exemple-{lang}-p{i}.webp")}" alt="{t("Page", "Pagina", "Page")} {i} : {escape(c, quote=True)}" '
            f'width="935" height="1322"></div><span>{escape(c)}</span>{t("Page", "Pagina", "Page")} {i}</a>'
            for i, c in enumerate(captions[:d.get("pages", 4)], 1))
        others = "".join(f'<a href="{sample_pdf(x)}" target="_blank" rel="noopener" hreflang="{x}"'
                         f'{" aria-current=true" if x == lang else ""}>{LANG_LABEL[x]}</a>' for x in LANGS)
        sample = f"""<section id="exemple"><div class="wrap">
<div class="section-head"><p class="eyebrow">{t("Exemple de relevé", "Voorbeeldrapport", "Sample report")}</p><h2>{t("Lisez un vrai relevé avant d'acheter.", "Lees een echt rapport voor u koopt.", "Read a real report before you buy.")}</h2>
<p class="lede">{t(f"Le relevé complet de {d.get('pages', 4)} pages pour la Veldstraat à Gand, le 18 février 2022 (tempête Eunice), sans retouche.",
                   f"Het volledige rapport van {d.get('pages', 4)} pagina's voor de Veldstraat in Gent, op 18 februari 2022 (storm Eunice), zonder retouche.",
                   f"The full {d.get('pages', 4)}-page report for Veldstraat in Ghent on 18 February 2022 (Storm Eunice), unedited.")}</p></div>
<div class="be-langs" aria-label="{t("Langue de l'exemple", "Taal van het voorbeeld", "Language of the sample")}">{others}</div>
<div class="gallery be-gallery">{thumbs}</div>
<div class="actions-row"><a class="btn btn-navy" href="{pdf}" target="_blank" rel="noopener">{t("Ouvrir l'exemple PDF", "Voorbeeld-pdf openen", "Open the sample PDF")}</a></div>
</div></section>"""

    yes, no = t("Oui", "Ja", "Yes"), t("Non", "Nee", "No")
    rows = [
        (t("Prix", "Prijs", "Price"), t("Gratuit", "Gratis", "Free"), f"<b>{price}</b>", rmi_price),
        (t("Délai", "Termijn", "Turnaround"), t("Immédiat", "Meteen", "Instant"),
         t("Une minute environ", "Ongeveer een minuut", "About a minute"),
         t("Sur demande, par e-mail ou courrier", "Op aanvraag, per e-mail of post", "On request, by email or post")),
        (t("Station la plus proche de l'adresse", "Dichtstbijzijnde station bij het adres", "Nearest station to the address"),
         "no", "yes", "yes"),
        (t("Distance et direction de chaque station", "Afstand en richting van elk station", "Distance and direction of every station"),
         "no", "yes", t("Selon la demande", "Volgens de aanvraag", "Depends on the request")),
        (t("Heure de la rafale, à 10 minutes près", "Uur van de windstoot, op 10 minuten", "Time of the gust, to 10 minutes"),
         t("À calculer", "Zelf berekenen", "To work out"), "yes", t("Selon la demande", "Volgens de aanvraag", "Depends on the request")),
        (t("Carte, journée, veille et lendemain", "Kaart, dag, dag ervoor en erna", "Map, the day, day before and after"),
         "no", "yes", "no"),
        (t("Délivré par l'IRM", "Afgeleverd door het KMI", "Issued by the RMI"), "no", "no", "yes"),
    ]
    raw = t("Données ouvertes brutes", "Ruwe open data", "Raw open data")
    att = t("Attestation de l'IRM", "Attest van het KMI", "RMI attestation")

    def cell(v):
        return {"yes": f'<span class="yes">{yes}</span>', "no": f'<span class="no">{no}</span>'}.get(v, f"<span>{v}</span>")
    body = "".join(f"<tr><td>{a}</td><td data-label='{escape(raw, quote=True)}'>{cell(b)}</td><td class='us' data-label='{BRAND}'>"
                   f"{cell(c)}</td><td data-label='{escape(att, quote=True)}'>{cell(d)}</td></tr>" for a, b, c, d in rows)

    def card(i, title, cls=""):
        items = "".join(f"<li><span class='k'>{r[0]}</span><span class='v'>{cell(r[i])}</span></li>" for r in rows)
        return f"<article class='cmp-card{cls}'><h3>{title}</h3><ul>{items}</ul></article>"
    compare = f"""<section id="compare" class="alt"><div class="wrap">
<div class="section-head"><p class="eyebrow">{t("Comparer", "Vergelijken", "Compare")}</p><h2>{t("Face aux données brutes et à l'attestation.", "Tegenover de ruwe data en het attest.", "Against the raw data and the attestation.")}</h2>
<p class="lede">{t("Les mesures de l'IRM sont ouvertes, mais brutes : des tables de dizaines de milliers de lignes en m/s, en heure UTC, station par station. Le relevé en extrait ce qui compte pour votre adresse et votre date, et le met en page pour un dossier.",
                   "De metingen van het KMI zijn open, maar ruw: tabellen van tienduizenden rijen in m/s, in UTC, station per station. Het rapport haalt eruit wat telt voor uw adres en datum, en zet het klaar voor een dossier.",
                   "The RMI's readings are open, but raw: tables of tens of thousands of rows in m/s, in UTC, station by station. The report pulls out what matters for your address and date, laid out for a claim file.")}</p></div>
<table class="compare"><thead><tr><th></th><th>{raw} (opendata.meteo.be)</th><th class="us">{BRAND}</th><th>{att}</th></tr></thead><tbody>{body}</tbody></table>
<div class="cmp-cards">{card(2, BRAND, " us")}{card(3, att)}{card(1, raw, " cmp-minor")}</div>
</div></section>"""

    how = f"""<section id="how"><div class="wrap">
<div class="section-head"><p class="eyebrow">{t("Comment ça marche", "Hoe het werkt", "How it works")}</p><h2>{t("Commandé en une minute, livré dans la suivante.", "Besteld in een minuut, geleverd in de volgende.", "Ordered in a minute, delivered in another.")}</h2></div>
<ol class="steps">
<li><div><b>{t("Indiquez l'adresse et la date", "Geef het adres en de datum", "Enter the address and the date")}</b><span>{t(
    "Choisissez l'adresse dans les suggestions des services d'adresses régionaux, ou placez un point sur la carte.",
    "Kies het adres uit de suggesties van de gewestelijke adresdiensten, of plaats een punt op de kaart.",
    "Pick the address from the regional address services' suggestions, or place a pin on the map.")}</span></div></li>
<li><div><b>{t("Vérifiez l'emplacement et payez", "Controleer de locatie en betaal", "Check the location and pay")}</b><span>{t(
    "Vous voyez le point exact sur la carte avant de payer. Paiement sécurisé par Creem.",
    "U ziet het exacte punt op de kaart voor u betaalt. Veilige betaling via Creem.",
    "You see the exact spot on the map before paying. Secure checkout by Creem.")}</span></div></li>
<li><div><b>{t("Téléchargez le PDF", "Download de pdf", "Download the PDF")}</b><span>{t(
    "Construit à partir des données de l'IRM pendant que vous patientez, et envoyé par e-mail.",
    "Opgebouwd uit de KMI-gegevens terwijl u wacht, en per e-mail verstuurd.",
    "Built from the RMI's data while you wait, and sent by email.")}</span></div></li></ol></div></section>"""

    faq = "".join(f"<details><summary>{escape(q)}</summary><p>{a}</p></details>" for q, a in _faq(lang, price))
    faq_html = f"""<section class="alt" id="faq"><div class="wrap">
<div class="section-head center"><p class="eyebrow">{t("Questions", "Vragen", "Questions")}</p><h2>{t("Questions fréquentes.", "Veelgestelde vragen.", "Common questions.")}</h2></div>
<div class="faq">{faq}</div></div></section>"""
    cta = f"""<section class="cta cta-check"><div class="wrap"><h2>{t(f"{THRESHOLD_KMH} km/h ou pas ? Vérifiez votre adresse.", f"{THRESHOLD_KMH} km/u of niet? Controleer uw adres.", f"{THRESHOLD_KMH} km/h or not? Check your address.")}</h2>
<p>{t(f"Gratuit. Le relevé complet est à {price}, pour toute adresse en Belgique.", f"Gratis. Het volledige rapport kost {price}, voor elk adres in België.", f"Free. The full report is {price}, for any address in Belgium.")}</p>
{be_check.plain(lang)}</div></section>"""
    return style() + hero + law + what + sample + compare + how + faq_html + cta


# -- order pages ---------------------------------------------------------------------------------------------------
def map_cfg(lang: str) -> str:
    """What static/order.js needs on the Belgian pages (data-cfg): the API, the start view and its words."""
    t = tx(lang)
    cfg = {"api": "/api/be", "start": [50.6, 4.6], "zoom": 7, "t": {
        "map": t("Plan", "Kaart", "Map"), "sat": "Satellite", "view": t("Vue de la carte", "Kaartweergave", "Map view"),
        "finding": t("Recherche de l'adresse du point…", "Adres van het punt zoeken…", "Finding the address at the pin…"),
        "outside": t("Ce point n'est pas en Belgique. Les relevés couvrent la Belgique.",
                     "Dit punt ligt niet in België. De rapporten gaan over België.",
                     "That point isn't in Belgium. Reports cover Belgium."),
        "pinIn": t("Point placé à {a}. Déplacez-le sur le bâtiment si besoin.",
                   "Punt geplaatst in {a}. Versleep het zo nodig naar het gebouw.",
                   "Pin placed in {a}. Drag it onto the building if needed."),
        "pinNone": t("Point placé. Déplacez-le sur le bâtiment si besoin.", "Punt geplaatst. Versleep het zo nodig naar "
                     "het gebouw.", "Pin placed. Drag it onto the building if needed."),
        "pinAt": t("Point sur la carte", "Punt op de kaart", "Map pin at"),
        "looking": t("Recherche de l'adresse…", "Adres zoeken…", "Looking up the address…"),
        "noMatch": t("Pas encore de résultat. Ajoutez le code postal et la commune, choisissez une suggestion ou cliquez "
                     "sur la carte.", "Nog geen resultaat. Voeg de postcode en gemeente toe, kies een suggestie of klik "
                     "op de kaart.", "No match yet. Add the postcode and town, pick a suggestion or click the map."),
        "found": t("Trouvé : ", "Gevonden: ", "Found: "),
        "check": t("Vérifiez que le point est sur le bien. Déplacez-le sur le bâtiment si besoin.",
                   "Controleer of het punt op het pand staat. Versleep het zo nodig naar het gebouw.",
                   "Check the pin is on the property. Drag it onto the building if needed."),
        "down": t("La recherche d'adresse est indisponible. Cliquez sur la carte.",
                  "Adres zoeken is niet beschikbaar. Klik op de kaart.", "Address lookup is unavailable. Click the map instead."),
        "street": t("Rue ou commune : placez le point sur le bâtiment", "Straat of gemeente: plaats het punt op het gebouw",
                    "Street or town: place the pin on the building"),
        "attr": t("Suggestions : Digitaal Vlaanderen, UrbIS, SPW", "Suggesties: Digitaal Vlaanderen, UrbIS, SPW",
                  "Suggestions: Digitaal Vlaanderen, UrbIS, SPW"),
        "drag": t("Déplacez le point sur le bien, ou cliquez sur la carte.", "Versleep het punt naar het pand, of klik op "
                  "de kaart.", "Drag the pin onto the property, or click the map."),
        "noSuggest": t("Suggestions indisponibles. Tapez l'adresse complète avec la commune, ou cliquez sur la carte.",
                       "Suggesties niet beschikbaar. Typ het volledige adres met gemeente, of klik op de kaart.",
                       "Suggestions are unavailable. Type the full address with the town, or click the map."),
        "enter": t("Indiquez l'adresse du bien, ou cliquez sur la carte pour placer un point.",
                   "Geef het adres van het pand, of klik op de kaart om een punt te plaatsen.",
                   "Enter the property address, or click the map to place a pin."),
    }}
    return escape(json.dumps(cfg, ensure_ascii=False), quote=True)


def report_lang_options(selected: str | None, lang: str) -> str:
    sel = selected if selected in LANGS else lang
    return "".join(f'<option value="{x}"{" selected" if x == sel else ""}>{LANG_LABEL[x]}</option>' for x in LANGS)


def order_form(v: dict, error: str = "", ask_coords: bool = False, lang: str = "fr") -> str:
    t = tx(lang)
    g = lambda k: escape(str(v.get(k) or ""), quote=True)  # noqa: E731
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    show_coords = ask_coords or bool(v.get("lat"))
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    return f"""<div class="form-card" id="order" data-cfg="{map_cfg(lang)}">{err}
<form method="post" action="{path("order", lang)}" id="order-form" novalidate>
<label for="address" style="margin-top:0">{t("Adresse du bien", "Adres van het pand", "Property address")}</label>
<div class="ac"><input id="address" name="address" autocomplete="off" value="{g('address')}" role="combobox"
 aria-autocomplete="list" aria-expanded="false" aria-controls="ac-list" placeholder="{t("Commencez à taper l'adresse", "Begin het adres te typen", "Start typing the address")}">
<ul id="ac-list" role="listbox" hidden></ul></div>
<p class="fine" id="addr-hint" aria-live="polite"></p>
<div id="map-wrap" hidden><div class="locate"><span class="fine" style="margin:0">{t("Ou cliquez sur la carte. L'adresse et le point restent synchronisés.", "Of klik op de kaart. Het adres en het punt blijven gelijk.", "Or click the map. The address and the pin stay in sync.")}</span><span class="pinned" id="pinned">{PIN_ICON}<span>{t("Point placé", "Punt geplaatst", "Pin placed")}</span></span></div>
<div id="map"></div><p class="fine" id="map-note" aria-live="polite">{t("Tapez l'adresse ci-dessus ou cliquez sur le bien sur la carte.", "Typ het adres hierboven of klik op het pand op de kaart.", "Type the address above or click the property on the map.")}</p></div>
<div id="coords" class="row2" {"" if show_coords else "hidden"}><label>{t("Latitude", "Breedtegraad", "Latitude")}<input name="lat" id="lat" inputmode="decimal"
 value="{g('lat')}" placeholder="51.05360"></label><label>{t("Longitude", "Lengtegraad", "Longitude")}<input name="lon" id="lon" inputmode="decimal"
 value="{g('lon')}" placeholder="3.72240"></label></div>
<div class="row2"><label>{t("Date du sinistre", "Datum van de schade", "Date of loss")}<input type="date" name="loss_date" required min="{MIN_DATE.isoformat()}"
max="{yesterday}" value="{g('loss_date')}"></label>
<label>{t("Langue du relevé", "Taal van het rapport", "Report language")}<select name="report_lang">{report_lang_options(v.get("report_lang"), lang)}</select></label></div>
<label for="email">{t("E-mail de réception", "E-mail voor het rapport", "Email for the report")}</label><input id="email" type="email" name="email" required autocomplete="email" value="{g('email')}"
placeholder="{t("vous@exemple.be", "u@voorbeeld.be", "you@example.com")}">
<button class="btn btn-amber btn-block" type="submit">{t("Continuer", "Verder", "Continue")}</button>
<p class="fine">{t(f"Toute adresse en Belgique, dates depuis {MIN_DATE.year} jusqu'à hier. Vous verrez l'emplacement exact avant de payer.",
                   f"Elk adres in België, data van {MIN_DATE.year} tot gisteren. U ziet de exacte locatie voor u betaalt.",
                   f"Any address in Belgium, dates from {MIN_DATE.year} to yesterday. You see the exact location before paying.")}</p>
</form></div>"""


def order_page(form: str, price: str, lang: str = "fr") -> str:
    t = tx(lang)
    items = "".join(f"<li>{x}</li>" for x in (
        t(f"Station la plus proche face aux {THRESHOLD_KMH} km/h", f"Dichtstbijzijnde station tegenover {THRESHOLD_KMH} km/u",
          f"Nearest station against {THRESHOLD_KMH} km/h"),
        t("Carte de toutes les stations voisines", "Kaart van alle stations in de buurt", "Map of every nearby station"),
        t("Mesures de 10 minutes de l'IRM", "10-minutenmetingen van het KMI", "The RMI's 10-minute readings"),
        t("PDF en une minute", "Pdf in een minuut", "PDF in about a minute")))
    return f"""<div class="page page-form order-wrap"><ol class="stepper"><li class="on">1 · {t("Adresse et date", "Adres en datum", "Address and date")}</li>
<li>2 · {t("Vérification et paiement", "Controle en betaling", "Check and pay")}</li><li>3 · {t("Téléchargement", "Download", "Download")}</li></ol>
<h1>{t("Où et quand le sinistre a-t-il eu lieu ?", "Waar en wanneer gebeurde de schade?", "Where and when did the loss happen?")}</h1>
<p class="lede">{t(f"Indiquez l'adresse du bien ou placez un point sur la carte, puis la date du sinistre. {price} le relevé, TVA comprise.",
                   f"Geef het adres van het pand of plaats een punt op de kaart, en dan de datum van de schade. {price} per rapport, incl. btw.",
                   f"Enter the property's address in Belgium or place a pin on the map, then the date of loss. {price} per report, incl. VAT.")}</p>
{form}
<ul class="includes">{items}</ul></div>"""


def confirm(o: dict, price: str, back: str, payments_ready: bool, error: str = "", lang: str = "fr",
            action: str = "") -> str:
    t = tx(lang)
    d = date.fromisoformat(o["loss_date"])
    how = (t(f"point sur la carte {o['lat']:.5f}, {o['lon']:.5f}", f"punt op de kaart {o['lat']:.5f}, {o['lon']:.5f}",
             f"map pin {o['lat']:.5f}, {o['lon']:.5f}")
           if o["lat"] is not None else t("adresse trouvée dans les registres d'adresses régionaux",
                                          "adres gevonden in de gewestelijke adresregisters",
                                          "address found in the regional address registers"))
    lat, lon = o.get("site_lat"), o.get("site_lon")
    cmap = (f'<div id="confirm-map" data-lat="{lat}" data-lon="{lon}" data-cfg="{map_cfg(lang)}" role="img" '
            f'aria-label="{t("Carte de l&#39;emplacement du relevé", "Kaart van de locatie van het rapport", "Map of the report location")}"></div>'
            if lat is not None else "")
    unavailable = "" if payments_ready else (
        f'<p class="err">{t("Le paiement n&#39;est pas encore configuré sur ce serveur.", "Betalen is nog niet ingesteld op deze server.", "Payments are not configured on this server yet.")}</p>')
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    rl = report_lang(o.get("report_type"))
    ads = adclicks.consent_box(lang) if lang in ("fr", "en") and any(o.get(k) for k in adclicks.KEYS) else ""
    return f"""<div class="panel">{cmap}<dl>
<dt>{t("Emplacement", "Locatie", "Location")}</dt><dd><b>{escape(o['matched_address'] or o['address'])}</b><br><span class="fine">{escape(o['county'] or '')} · {how}</span></dd>
<dt>{t("Relevé", "Rapport", "Report")}</dt><dd>{t("Rafales, vent, pluie et température de la journée, veille et lendemain ; en", "Windstoten, wind, neerslag en temperatuur van de dag, de dag ervoor en erna; in het", "Gusts, wind, rain and temperature for the day, the day before and after; in")} {LANG_LABEL[rl] if lang == "en" else LANG_LABEL[rl].lower() if lang == "fr" else LANG_LABEL[rl]}</dd>
<dt>{t("Date du sinistre", "Datum van de schade", "Date of loss")}</dt><dd>{d.day:02d}/{d.month:02d}/{d.year}</dd><dt>{t("Envoi à", "Verzonden naar", "Sent to")}</dt><dd>{escape(o['email'])}</dd>
<dt>{t("Prix", "Prijs", "Price")}</dt><dd><b>{price}</b> {t("TVA comprise · un relevé, sans abonnement", "incl. btw · één rapport, geen abonnement", "incl. VAT · one report, no subscription")}</dd></dl>{unavailable}{err}
<form method="post" action="{action}">
<label class="consent"><input type="checkbox" name="consent" value="1" required> {t(
    "Je demande la fourniture immédiate du relevé et je reconnais perdre mon droit de rétractation de 14 jours dès que "
    "le relevé m'est livré (article VI.53, 13°, du Code de droit économique).",
    "Ik vraag om het rapport meteen te leveren en erken dat ik mijn herroepingsrecht van 14 dagen verlies zodra het "
    "rapport geleverd is (artikel VI.53, 13°, van het Wetboek van economisch recht).",
    "I ask for the report to be delivered immediately and I acknowledge that I lose my 14-day right of withdrawal once "
    "it is delivered (article VI.53, 13° of the Belgian Code of Economic Law).")}</label>
{ads}
<div class="actions"><button class="btn btn-amber" type="submit">{t("Commander et payer", "Bestellen en betalen", "Order and pay")} {price}</button>
<a class="btn btn-ghost" href="{escape(back, quote=True)}">{t("Modifier", "Wijzigen", "Edit")}</a></div></form>
<p class="fine">{t("Le relevé est centré sur le point affiché. Si ce n'est pas le bien, choisissez Modifier et placez le point sur le bâtiment.",
                   "Het rapport is gecentreerd op het getoonde punt. Is dat niet het pand, kies dan Wijzigen en plaats het punt op het gebouw.",
                   "The report is centred on the pin shown. If it isn't the property, choose Edit and place the pin on the building.")}</p>
<p class="fine">{t(f'Le paiement est traité par Creem (creem.io), notre revendeur et vendeur officiel (merchant of record), qui émet votre reçu. En payant, vous acceptez nos <a href="{path("terms", "fr")}">conditions de vente</a>. Le relevé est produit et livré immédiatement.',
                   f'De betaling wordt verwerkt door Creem (creem.io), onze wederverkoper en officiële verkoper (merchant of record), die uw ontvangstbewijs opstelt. Door te betalen aanvaardt u onze <a href="{path("terms", "nl")}">verkoopvoorwaarden</a>. Het rapport wordt meteen gemaakt en geleverd.',
                   f'Payment is processed by Creem (creem.io), our reseller and merchant of record, which issues your receipt. By paying you accept our <a href="{path("terms", "en")}">terms of sale</a>. The report is produced and delivered immediately.')}</p></div>"""


def status_text(key: str, lang: str = "fr") -> tuple[str, str]:
    t = words(lang)
    return t(f"p.status.{key}.title"), t(f"p.status.{key}.body")


# -- method page ---------------------------------------------------------------------------------------------------
def method(lang: str, price: str) -> str:
    t = tx(lang)
    rmi_link = '<a href="https://opendata.meteo.be" rel="noopener">opendata.meteo.be</a>'
    cc = '<a href="https://creativecommons.org/licenses/by/4.0/" rel="noopener license">CC BY 4.0</a>'
    return t(f"""
<p class="lede">Comment le relevé est construit, d'où vient chaque chiffre, et ce qu'il ne peut pas dire.</p>
<h2>Les données</h2>
<p>Toutes les mesures viennent de l'Institut royal météorologique (IRM), publiées en données ouvertes sur {rmi_link}
sous licence {cc} :</p>
<ul><li><b>Stations automatiques (AWS)</b>, une quinzaine en Belgique : une valeur toutes les 10 minutes. La rafale est
le vent le plus fort sur 3 secondes pendant ces 10 minutes ; l'heure de la rafale est donc connue à 10 minutes près.
Aussi la pluie, la température, l'humidité et la pression.</li>
<li><b>Stations synoptiques (SYNOP)</b>, une trentaine, souvent sur des aéroports et des bases aériennes : une valeur
par heure, dont la rafale maximale de l'heure, en mètres par seconde entiers.</li></ul>
<p>Quand une station figure dans les deux réseaux, le relevé utilise la série de 10 minutes.</p>
<h2>La station la plus proche</h2>
<p>La distance est calculée entre l'emplacement confirmé avant le paiement et chaque station (grand cercle). « La plus
proche » est la station la plus proche qui a publié une rafale ce jour-là : une station en panne ce jour-là n'est pas
retenue, et le relevé le dit. La direction (N, NE, SE…) est celle de la station vue depuis l'adresse.</p>
<h2>La journée</h2>
<p>La journée du sinistre va de 0 h à 24 h, heure de Bruxelles (23, 24 ou 25 heures aux changements d'heure). Le
relevé donne aussi la veille et le lendemain : une tempête passe souvent minuit, et la date déclarée n'est pas toujours
exacte.</p>
<h2>Les seuils</h2>
<p>Les valeurs sont converties de m/s en km/h (× 3,6) et arrondies à l'unité. Le relevé compare la rafale de la
station la plus proche à {THRESHOLD_KMH} km/h, le seuil de l'arrêté royal du 24 décembre 1992 pour les risques
simples, et à {LOWER_KMH} km/h, d'où interviennent de nombreux assureurs.</p>
<h2>Mesures manquantes et validation</h2>
<ul><li>Une mesure manquante n'est jamais un zéro : le relevé écrit « pas de mesure ».</li>
<li>Si des périodes de 10 minutes manquent, la rafale affichée est un minimum, et le relevé le signale (« au moins »).</li>
<li>L'IRM contrôle ses données après publication. Les rafales pas encore validées sont marquées dans l'annexe.</li></ul>
<h2>Reproductible</h2>
<p>Chaque réponse des services de l'IRM est conservée telle quelle avec sa date de récupération, et la référence du
relevé dépend de ces données : la même référence donne toujours le même fichier. Les empreintes des sources sont
imprimées en annexe.</p>
<h2>Ce que le relevé ne dit pas</h2>
<ul><li>Le vent exact à votre adresse : aucune station n'y est. Le relevé donne les stations voisines, leur distance et
leur direction.</li>
<li>La grêle : les stations de l'IRM ne publient pas d'observation de grêle en données ouvertes.</li>
<li>Les avertissements passés de l'IRM (codes jaune, orange, rouge) : ils ne sont pas publiés en données ouvertes.</li>
<li>Si votre assureur doit vous indemniser : c'est lui qui décide, selon votre contrat.</li></ul>
<p>Le relevé n'est pas une attestation de l'IRM ; {BRAND} n'est pas affilié à l'IRM. Il coûte {price}.</p>""", f"""
<p class="lede">Hoe het rapport gemaakt wordt, waar elk cijfer vandaan komt, en wat het niet kan zeggen.</p>
<h2>De gegevens</h2>
<p>Alle metingen komen van het Koninklijk Meteorologisch Instituut (KMI), gepubliceerd als open data op {rmi_link}
onder licentie {cc}:</p>
<ul><li><b>Automatische stations (AWS)</b>, een vijftiental in België: een waarde om de 10 minuten. De windstoot is de
sterkste wind over 3 seconden in die 10 minuten; het uur van de windstoot is dus op 10 minuten bekend. Ook neerslag,
temperatuur, vochtigheid en luchtdruk.</li>
<li><b>Synoptische stations (SYNOP)</b>, een dertigtal, vaak op luchthavens en vliegbases: een waarde per uur, met de
hoogste windstoot van dat uur, in hele meter per seconde.</li></ul>
<p>Staat een station in beide netwerken, dan gebruikt het rapport de 10-minutenreeks.</p>
<h2>Het dichtstbijzijnde station</h2>
<p>De afstand wordt berekend tussen de locatie die u vóór de betaling bevestigde en elk station (grootcirkel). „Het
dichtstbijzijnde” is het dichtstbijzijnde station dat die dag een windstoot publiceerde: een station dat die dag
uitviel, telt niet mee, en het rapport vermeldt dat. De richting (N, NO, ZO…) is die van het station gezien vanaf het
adres.</p>
<h2>De dag</h2>
<p>De schadedag loopt van 0 tot 24 uur, Brusselse tijd (23, 24 of 25 uur bij de overgang naar zomer- of
wintertijd). Het rapport geeft ook de dag ervoor en erna: een storm loopt vaak over middernacht, en de aangegeven datum
is niet altijd exact.</p>
<h2>De drempels</h2>
<p>De waarden worden omgerekend van m/s naar km/u (× 3,6) en afgerond. Het rapport legt de windstoot van het
dichtstbijzijnde station naast {THRESHOLD_KMH} km/u, de drempel van het koninklijk besluit van 24 december 1992 voor
eenvoudige risico's, en naast {LOWER_KMH} km/u, waar veel verzekeraars al tussenkomen.</p>
<h2>Ontbrekende metingen en validatie</h2>
<ul><li>Een ontbrekende meting is nooit nul: het rapport schrijft „geen meting”.</li>
<li>Ontbreken er 10-minutenperiodes, dan is de getoonde windstoot een minimum, en het rapport zegt dat („minstens”).</li>
<li>Het KMI controleert zijn gegevens na publicatie. Windstoten die nog niet gevalideerd zijn, staan gemarkeerd in de
bijlage.</li></ul>
<h2>Reproduceerbaar</h2>
<p>Elk antwoord van de KMI-diensten wordt ongewijzigd bewaard met de datum van ophalen, en de referentie van het
rapport hangt van die gegevens af: dezelfde referentie geeft altijd hetzelfde bestand. De vingerafdrukken van de
bronnen staan in de bijlage.</p>
<h2>Wat het rapport niet zegt</h2>
<ul><li>De exacte wind op uw adres: daar staat geen station. Het rapport geeft de stations in de buurt, hun afstand en
richting.</li>
<li>Hagel: de KMI-stations publiceren geen hagelwaarnemingen als open data.</li>
<li>De waarschuwingen van het KMI uit het verleden (code geel, oranje, rood): die zijn geen open data.</li>
<li>Of uw verzekeraar moet vergoeden: die beslist, volgens uw polis.</li></ul>
<p>Het rapport is geen attest van het KMI; {BRAND} is niet verbonden aan het KMI. Het kost {price}.</p>""", f"""
<p class="lede">How the report is built, where every figure comes from, and what it cannot say.</p>
<h2>The data</h2>
<p>Every reading comes from the Royal Meteorological Institute of Belgium (RMI), published as open data on {rmi_link}
under the {cc} licence:</p>
<ul><li><b>Automatic weather stations (AWS)</b>, about fifteen in Belgium: one value every 10 minutes. The gust is the
strongest 3-second wind in those 10 minutes, so the time of the gust is known to 10 minutes. Also rain, temperature,
humidity and pressure.</li>
<li><b>Synoptic stations (SYNOP)</b>, about thirty, often at airports and air bases: one value per hour, including the
hour's peak gust, in whole metres per second.</li></ul>
<p>Where a station is in both networks, the report uses the 10-minute series.</p>
<h2>The nearest station</h2>
<p>Distance is measured between the location you confirmed before paying and each station (great circle). "Nearest"
is the nearest station that published a gust that day: a station that was down that day is passed over, and the
report says so. The direction (N, NE, SE…) is that of the station seen from the address.</p>
<h2>The day</h2>
<p>The day of loss runs from midnight to midnight, Brussels time (23, 24 or 25 hours when the clocks change). The
report also gives the day before and the day after: a storm often runs past midnight, and the declared date is not
always exact.</p>
<h2>The thresholds</h2>
<p>Values are converted from m/s to km/h (× 3.6) and rounded. The report compares the nearest station's gust with
{THRESHOLD_KMH} km/h, the threshold of the Royal Decree of 24 December 1992 for simple risks, and with
{LOWER_KMH} km/h, from which many insurers pay.</p>
<h2>Missing readings and validation</h2>
<ul><li>A missing reading is never a zero: the report says "no reading".</li>
<li>If 10-minute periods are missing, the gust shown is a minimum, and the report says so ("at least").</li>
<li>The RMI checks its data after publishing it. Gusts not yet validated are marked in the annex.</li></ul>
<h2>Reproducible</h2>
<p>Every answer from the RMI's services is kept as received, with the time it was retrieved, and the report's
reference depends on that data: the same reference always gives the same file. The sources' fingerprints are printed
in the annex.</p>
<h2>What the report does not say</h2>
<ul><li>The exact wind at your address: no station is there. The report gives the nearby stations, their distance and
direction.</li>
<li>Hail: the RMI's stations publish no hail observations as open data.</li>
<li>The RMI's past warnings (yellow, orange, red): they are not published as open data.</li>
<li>Whether your insurer must pay: the insurer decides, under your policy.</li></ul>
<p>The report is not an RMI attestation; {BRAND} is not affiliated with the RMI. It costs {price}.</p>""")


RMI_WIND_PAGE = {"fr": "https://www.meteo.be/fr/services/produits-et-services/new-page",
                 "nl": "https://www.meteo.be/nl/diensten/producten-en-diensten/maximale-windstoten"}


def attestation(lang: str, price: str) -> str:
    """Guide: the RMI's paid wind attestation, what changed on 1 October 2026, and the three ways to get the gust.
    Facts from the RMI's own page (RMI_WIND_PAGE, read 1 January 2027)."""
    t = tx(lang)
    rmi = f'<a href="{RMI_WIND_PAGE["nl" if lang == "nl" else "fr"]}" rel="noopener" target="_blank">' \
          f'{t("page de l’IRM", "pagina van het KMI", "RMI page (in French)")}</a>'
    od = '<a href="https://opendata.meteo.be" rel="noopener" target="_blank">opendata.meteo.be</a>'
    check, order, method_ = be_check.path(lang), path("order", lang), path("method", lang)
    return t(f"""
<p class="lede">Après une tempête, votre assureur compare la rafale mesurée à la station de l'IRM la plus proche avec
{THRESHOLD_KMH} km/h, le seuil de l'arrêté royal du 24 décembre 1992. L'IRM délivre une attestation payante de cette
mesure : {RMI_PRICE_EUR} € hors TVA, à demander par e-mail. Depuis le 1er octobre 2026, il ne donne plus cette
information gratuitement par téléphone.</p>
<h2>Ce qui a changé le 1er octobre 2026</h2>
<p>Le service « Renseignements météorologiques et climatologiques » de l'IRM n'est plus joignable par téléphone. On ne
peut donc plus appeler pour connaître gratuitement la vitesse maximale du vent à un endroit. L'IRM renvoie vers ses
données ouvertes ou vers son attestation payante (voir la {rmi}).</p>
<h2>Trois façons d'obtenir la rafale</h2>
<ol><li><b>Gratuit, à faire soi-même :</b> les mesures de toutes les stations sont publiées sur {od}. Il faut trouver
les stations proches de l'adresse, télécharger leurs séries, convertir les m/s en km/h et lire la rafale maximale de
la journée.</li>
<li><b>L'attestation de l'IRM :</b> envoyez un e-mail à clim_info@meteo.be (ou un courrier) avec votre nom, votre
adresse et, le cas échéant, votre numéro de TVA. Elle coûte {RMI_PRICE_EUR} € hors TVA. C'est le document officiel,
si votre assureur l'exige.</li>
<li><b>Notre relevé :</b> la rafale de la station de l'IRM la plus proche et de toutes les stations voisines, avec leur
distance, leur direction et l'heure de la rafale, comparée à {THRESHOLD_KMH} et {LOWER_KMH} km/h, pour {price}, en une
minute environ. Ce n'est pas une attestation de l'IRM : c'est une lecture de ses données ouvertes
(<a href="{method_}">méthode</a>).</li></ol>
<h2>Laquelle choisir ?</h2>
<ul><li><b>Vous ne savez pas si le vent a dépassé {THRESHOLD_KMH} km/h :</b> commencez par la
<a href="{check}">vérification gratuite</a>. Elle vous dit si la station la plus proche a dépassé le seuil.</li>
<li><b>Vous voulez un document à joindre à votre déclaration :</b> le <a href="{order}">relevé</a> donne la mesure, la
station, la distance et l'heure, avec la source de chaque chiffre.</li>
<li><b>L'assureur exige l'attestation de l'IRM, ou le dossier va en justice :</b> demandez l'attestation à l'IRM. Le
relevé vous dit d'avance ce qu'elle montrera.</li></ul>
<h2>Ce qu'il faut vérifier dans la mesure</h2>
<ul><li>La <b>rafale</b> (le vent le plus fort sur 3 secondes), pas le vent moyen.</li>
<li>La station et sa <b>distance</b> de votre adresse : c'est la station la plus proche qui compte pour le seuil légal.</li>
<li>La <b>date</b> en heure de Bruxelles, et la veille et le lendemain : une tempête passe souvent minuit.</li>
<li>Votre contrat : beaucoup d'assureurs interviennent dès {LOWER_KMH} km/h, et le seuil légal prévoit aussi le cas de
dégâts comparables à des bâtiments voisins.</li></ul>
<p>{BRAND} n'est pas affilié à l'IRM. Le relevé n'est ni une attestation officielle ni une expertise.</p>""", f"""
<p class="lede">Na een storm legt uw verzekeraar de windstoot van het dichtstbijzijnde KMI-station naast {THRESHOLD_KMH}
km/u, de drempel van het koninklijk besluit van 24 december 1992. Het KMI levert een betalend attest van die meting af:
€ {RMI_PRICE_EUR} excl. btw, aan te vragen per e-mail. Sinds 1 oktober 2026 geeft het die informatie niet meer gratis
via de telefoon.</p>
<h2>Wat veranderde op 1 oktober 2026</h2>
<p>De dienst 'Meteorologische en Klimatologische Inlichtingen' van het KMI is niet meer telefonisch bereikbaar. U kunt
dus niet meer bellen om gratis de maximale windsnelheid op een plaats te kennen. Het KMI verwijst naar zijn open data of
naar zijn betalend attest (zie de {rmi}).</p>
<h2>Drie manieren om de windstoot te krijgen</h2>
<ol><li><b>Gratis, zelf doen:</b> de metingen van alle stations staan op {od}. U zoekt de stations bij het adres,
downloadt hun reeksen, rekent m/s om naar km/u en leest de hoogste windstoot van de dag af.</li>
<li><b>Het attest van het KMI:</b> stuur een e-mail naar clim_info@meteo.be (of een brief) met uw naam, uw adres en,
indien van toepassing, uw btw-nummer. Het kost € {RMI_PRICE_EUR} excl. btw. Dat is het officiële document, als uw
verzekeraar het eist.</li>
<li><b>Ons rapport:</b> de windstoot van het dichtstbijzijnde KMI-station en van alle stations in de buurt, met hun
afstand, richting en het uur van de windstoot, naast {THRESHOLD_KMH} en {LOWER_KMH} km/u, voor {price}, klaar in
ongeveer een minuut. Het is geen attest van het KMI, maar een lezing van zijn open data
(<a href="{method_}">methode</a>).</li></ol>
<h2>Welke kiezen?</h2>
<ul><li><b>U weet niet of de wind boven {THRESHOLD_KMH} km/u kwam:</b> begin met de <a href="{check}">gratis
controle</a>. Die zegt of het dichtstbijzijnde station de drempel haalde.</li>
<li><b>U wilt een document bij uw schadeaangifte:</b> het <a href="{order}">rapport</a> geeft de meting, het station,
de afstand en het uur, met de bron van elk cijfer.</li>
<li><b>De verzekeraar eist het attest van het KMI, of het dossier gaat naar de rechter:</b> vraag het attest aan bij het
KMI. Het rapport vertelt u vooraf wat het zal tonen.</li></ul>
<h2>Wat u in de meting controleert</h2>
<ul><li>De <b>windstoot</b> (de sterkste wind over 3 seconden), niet de gemiddelde wind.</li>
<li>Het station en zijn <b>afstand</b> tot uw adres: voor de wettelijke drempel telt het dichtstbijzijnde station.</li>
<li>De <b>datum</b> in Brusselse tijd, en de dag ervoor en erna: een storm loopt vaak over middernacht.</li>
<li>Uw polis: veel verzekeraars komen al tussen vanaf {LOWER_KMH} km/u, en de wettelijke regel voorziet ook vergelijkbare
schade aan gebouwen in de buurt.</li></ul>
<p>{BRAND} is niet verbonden aan het KMI. Het rapport is geen officieel attest en geen expertise.</p>""", f"""
<p class="lede">After a storm, your insurer compares the gust measured at the nearest RMI station with {THRESHOLD_KMH}
km/h, the threshold in the Royal Decree of 24 December 1992. The RMI issues a paid certificate of that reading:
€{RMI_PRICE_EUR} excluding VAT, requested by email. Since 1 October 2026 it no longer gives this information free by
phone.</p>
<h2>What changed on 1 October 2026</h2>
<p>The RMI's "Meteorological and Climatological Information" service can no longer be reached by phone, so you can no
longer call to get the maximum wind speed at a place for free. The RMI points to its open data or its paid certificate
(see the {rmi}).</p>
<h2>Three ways to get the gust</h2>
<ol><li><b>Free, do it yourself:</b> every station's readings are published on {od}. You find the stations near the
address, download their series, convert m/s to km/h and read the day's highest gust.</li>
<li><b>The RMI's certificate:</b> email clim_info@meteo.be (or write) with your name, your address and, if you have one,
your VAT number. It costs €{RMI_PRICE_EUR} excluding VAT. This is the official document, if your insurer requires it.</li>
<li><b>Our report:</b> the gust at the nearest RMI station and at every nearby station, with their distance, direction
and the time of the gust, against {THRESHOLD_KMH} and {LOWER_KMH} km/h, for {price}, in about a minute. It is not an RMI
certificate but a reading of its open data (<a href="{method_}">method</a>).</li></ol>
<h2>Which one?</h2>
<ul><li><b>You don't know whether the wind passed {THRESHOLD_KMH} km/h:</b> start with the <a href="{check}">free
check</a>. It tells you whether the nearest station passed the threshold.</li>
<li><b>You want a document to attach to your claim:</b> the <a href="{order}">report</a> gives the reading, the station,
the distance and the time, with the source of every figure.</li>
<li><b>The insurer requires the RMI's certificate, or the case goes to court:</b> ask the RMI for it. The report tells
you beforehand what it will show.</li></ul>
<h2>What to check in the reading</h2>
<ul><li>The <b>gust</b> (the strongest wind over 3 seconds), not the average wind.</li>
<li>The station and its <b>distance</b> from your address: the legal threshold uses the nearest station.</li>
<li>The <b>date</b> in Brussels time, and the day before and after: storms often cross midnight.</li>
<li>Your policy: many insurers pay from {LOWER_KMH} km/h, and the legal rule also covers comparable damage to nearby
buildings.</li></ul>
<p>{BRAND} is not affiliated with the RMI. The report is not an official certificate or an expert opinion.</p>""")
