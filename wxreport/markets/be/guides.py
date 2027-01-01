"""Belgian guides, in French, Dutch and English: the storm questions people ask before and after a claim.

Each guide is a role of PATHS (its address in each language) and a function returning its body. The hub (role
"guides") lists them with the RMI attestation guide (site.attestation). Facts stay within what the site can back:
the Royal Decree's 100 km/h at the nearest station, the 80 km/h many policies use, the RMI's open data.
"""
from html import escape

from ... import BRAND
from . import LOWER_KMH, NEAR_KM, THRESHOLD_KMH, path, tx
from . import check as be_check


def _links(lang: str) -> dict:
    return {"check": be_check.path(lang), "order": path("order", lang), "method": path("method", lang),
            "storms": path("storms", lang), "attest": path("attest", lang), "station": path("g_station", lang),
            "refused": path("g_refused", lang), "rule": path("g_storm100", lang)}


# -- the 100 km/h rule -----------------------------------------------------------------------------------------------
def storm100(lang: str, price: str, stations: list[dict] | None = None) -> str:
    u = _links(lang)
    return tx(lang)(f"""
<p class="lede">En Belgique, la garantie tempête de l'assurance incendie d'une habitation suit l'arrêté royal du 24
décembre 1992 sur les risques simples. Sa règle tient en une ligne : il y a tempête quand la station de l'Institut royal
météorologique (IRM) la plus proche a mesuré une rafale d'au moins {THRESHOLD_KMH} km/h.</p>
<h2>Ce que dit la règle</h2>
<ul><li><b>Une rafale</b>, pas le vent moyen : le vent le plus fort sur quelques secondes.</li>
<li><b>À la station de l'IRM la plus proche</b> du bien, pas au centre de la commune ni à l'aéroport le plus connu.</li>
<li><b>Au moins {THRESHOLD_KMH} km/h</b> le jour du sinistre.</li></ul>
<p>C'est un minimum légal : votre contrat peut être plus favorable. Beaucoup de contrats interviennent dès
{LOWER_KMH} km/h, et certains prévoient aussi le cas de dégâts semblables à d'autres bâtiments du voisinage. Relisez
les conditions de la garantie tempête de votre contrat.</p>
<h2>Comment savoir si le seuil a été atteint</h2>
<ol><li>Trouvez la <a href="{u['station']}">station de l'IRM la plus proche</a> de l'adresse.</li>
<li>Lisez sa plus forte rafale le jour du sinistre, en heure de Bruxelles, et regardez aussi la veille et le lendemain :
une tempête passe souvent minuit.</li>
<li>Comparez-la à {THRESHOLD_KMH} km/h, puis au seuil de votre contrat.</li></ol>
<p>La <a href="{u['check']}">vérification gratuite</a> fait ces trois étapes pour une adresse et une date. Le
<a href="{u['order']}">relevé PDF</a> ({price}) donne la station, sa distance, l'heure de la rafale et toutes les stations
à moins de {NEAR_KM} km, avec la source de chaque chiffre. Les <a href="{u['storms']}">pages tempêtes</a> montrent chaque
jour depuis 2004 où une station a atteint {THRESHOLD_KMH} km/h.</p>
<h2>Si la station la plus proche est restée sous {THRESHOLD_KMH} km/h</h2>
<p>Le seuil légal n'est pas atteint, mais tout n'est pas dit : votre contrat peut prévoir {LOWER_KMH} km/h ou d'autres cas,
et une station voisine a pu mesurer plus. Voir <a href="{u['refused']}">que faire si l'assureur refuse</a>.</p>
<p>{BRAND} n'est pas affilié à l'IRM ni à un assureur. Ce guide ne remplace pas la lecture de votre contrat.</p>""", f"""
<p class="lede">In België volgt de stormdekking van de brandverzekering van een woning het koninklijk besluit van 24
december 1992 over de eenvoudige risico's. De regel past op één regel: er is storm als het station van het Koninklijk
Meteorologisch Instituut (KMI) het dichtst bij het pand een windstoot van minstens {THRESHOLD_KMH} km/u mat.</p>
<h2>Wat de regel zegt</h2>
<ul><li><b>Een windstoot</b>, niet de gemiddelde wind: de sterkste wind over enkele seconden.</li>
<li><b>Aan het dichtstbijzijnde KMI-station</b> bij het pand, niet in het centrum van de gemeente of op de bekendste
luchthaven.</li>
<li><b>Minstens {THRESHOLD_KMH} km/u</b> op de dag van de schade.</li></ul>
<p>Dat is een wettelijk minimum: uw polis kan gunstiger zijn. Veel polissen komen al tussen vanaf {LOWER_KMH} km/u, en
sommige voorzien ook vergelijkbare schade aan andere gebouwen in de buurt. Lees de voorwaarden van de stormdekking in uw
polis.</p>
<h2>Hoe weet u of de drempel gehaald werd</h2>
<ol><li>Zoek het <a href="{u['station']}">dichtstbijzijnde KMI-station</a> bij het adres.</li>
<li>Lees de hoogste windstoot op de dag van de schade, in Brusselse tijd, en kijk ook naar de dag ervoor en erna: een
storm loopt vaak over middernacht.</li>
<li>Vergelijk met {THRESHOLD_KMH} km/u, en daarna met de drempel van uw polis.</li></ol>
<p>De <a href="{u['check']}">gratis controle</a> doet die drie stappen voor een adres en een datum. Het
<a href="{u['order']}">pdf-rapport</a> ({price}) geeft het station, de afstand, het uur van de windstoot en alle stations
binnen {NEAR_KM} km, met de bron van elk cijfer. De <a href="{u['storms']}">stormpagina's</a> tonen elke dag sinds 2004
waarop een station {THRESHOLD_KMH} km/u haalde.</p>
<h2>Als het dichtstbijzijnde station onder {THRESHOLD_KMH} km/u bleef</h2>
<p>De wettelijke drempel is niet gehaald, maar daarmee is niet alles gezegd: uw polis kan {LOWER_KMH} km/u of andere gevallen
voorzien, en een station in de buurt kan meer gemeten hebben. Zie <a href="{u['refused']}">wat te doen als de verzekeraar
weigert</a>.</p>
<p>{BRAND} is niet verbonden aan het KMI of aan een verzekeraar. Deze gids vervangt het lezen van uw polis niet.</p>""", f"""
<p class="lede">In Belgium, the storm cover of a home's fire insurance follows the Royal Decree of 24 December 1992 on
simple risks. Its rule fits in one line: there is a storm when the Royal Meteorological Institute (RMI) station nearest
the property measured a gust of at least {THRESHOLD_KMH} km/h.</p>
<h2>What the rule says</h2>
<ul><li><b>A gust</b>, not the average wind: the strongest wind over a few seconds.</li>
<li><b>At the RMI station nearest</b> the property, not in the town centre or at the best-known airport.</li>
<li><b>At least {THRESHOLD_KMH} km/h</b> on the day of the loss.</li></ul>
<p>This is a legal minimum: your policy may be more generous. Many policies pay from {LOWER_KMH} km/h, and some also
cover comparable damage to other buildings nearby. Read the storm cover conditions of your policy.</p>
<h2>How to know whether the threshold was reached</h2>
<ol><li>Find the <a href="{u['station']}">RMI station nearest</a> the address.</li>
<li>Read its highest gust on the day of the loss, in Brussels time, and look at the day before and after too: storms
often cross midnight.</li>
<li>Compare it with {THRESHOLD_KMH} km/h, then with your policy's threshold.</li></ol>
<p>The <a href="{u['check']}">free check</a> does these three steps for an address and a date. The
<a href="{u['order']}">PDF report</a> ({price}) gives the station, its distance, the time of the gust and every station
within {NEAR_KM} km, with the source of each figure. The <a href="{u['storms']}">storm pages</a> show every day since 2004
on which a station reached {THRESHOLD_KMH} km/h.</p>
<h2>If the nearest station stayed below {THRESHOLD_KMH} km/h</h2>
<p>The legal threshold is not met, but that is not the end of it: your policy may use {LOWER_KMH} km/h or other cases, and
a nearby station may have measured more. See <a href="{u['refused']}">what to do if the insurer refuses</a>.</p>
<p>{BRAND} is not affiliated with the RMI or any insurer. This guide does not replace reading your policy.</p>""")


# -- refused claim ---------------------------------------------------------------------------------------------------
def refused(lang: str, price: str, stations: list[dict] | None = None) -> str:
    u = _links(lang)
    return tx(lang)(f"""
<p class="lede">Votre assureur refuse d'intervenir pour des dégâts de tempête parce que le vent n'aurait pas été assez
fort ? Le refus porte presque toujours sur un chiffre : la rafale mesurée à une station de l'IRM. Voici comment le
vérifier, dans l'ordre.</p>
<h2>1. Demandez le motif par écrit</h2>
<p>Demandez quelle station, quelle date et quelle valeur l'assureur a retenues, et quel seuil il applique : les
{THRESHOLD_KMH} km/h de l'arrêté royal, ou le seuil de votre contrat (souvent {LOWER_KMH} km/h).</p>
<h2>2. Vérifiez la station</h2>
<p>La règle légale vise la station de l'IRM la plus proche du bien. Vérifiez qu'il s'agit bien d'elle, et non d'une
station plus lointaine ou d'une autre source (<a href="{u['station']}">trouver la station la plus proche</a>).</p>
<h2>3. Vérifiez la date et l'heure</h2>
<p>Une tempête passe souvent minuit : la plus forte rafale peut tomber la veille ou le lendemain de la date déclarée.
Les heures de l'IRM sont publiées en UTC ; en Belgique, il faut ajouter une heure en hiver et deux en été.</p>
<h2>4. Vérifiez le chiffre</h2>
<p>La <a href="{u['check']}">vérification gratuite</a> vous dit si la station la plus proche a dépassé le seuil. Le
<a href="{u['order']}">relevé</a> ({price}) donne la rafale de chaque station à moins de {NEAR_KM} km, avec son heure,
sa distance et la source de chaque chiffre, à joindre à votre réponse. Si l'assureur exige un document de l'IRM,
demandez l'<a href="{u['attest']}">attestation de l'IRM</a>.</p>
<h2>5. Répondez, puis faites-vous aider</h2>
<ul><li>Écrivez au service des plaintes de votre assureur avec les chiffres, la station et la date.</li>
<li>Si la réponse ne vous satisfait pas, vous pouvez vous adresser gratuitement à l'Ombudsman des Assurances.</li>
<li>Pour des dégâts importants, un expert que vous choisissez peut défendre votre dossier face à l'expert de l'assureur.</li></ul>
<p>{BRAND} n'est pas affilié à l'IRM ni à un assureur et ne donne pas de conseil juridique. L'assureur décide selon votre
contrat.</p>""", f"""
<p class="lede">Uw verzekeraar weigert tussen te komen voor stormschade omdat de wind niet sterk genoeg zou zijn geweest?
De weigering draait bijna altijd om één cijfer: de windstoot gemeten aan een KMI-station. Zo controleert u het, in deze
volgorde.</p>
<h2>1. Vraag de reden schriftelijk</h2>
<p>Vraag welk station, welke datum en welke waarde de verzekeraar gebruikte, en welke drempel hij toepast: de
{THRESHOLD_KMH} km/u van het koninklijk besluit, of de drempel van uw polis (vaak {LOWER_KMH} km/u).</p>
<h2>2. Controleer het station</h2>
<p>De wettelijke regel kijkt naar het KMI-station het dichtst bij het pand. Controleer dat het om dat station gaat, en
niet om een verder station of een andere bron (<a href="{u['station']}">het dichtstbijzijnde station vinden</a>).</p>
<h2>3. Controleer de datum en het uur</h2>
<p>Een storm loopt vaak over middernacht: de hoogste windstoot kan op de dag voor of na de aangegeven datum vallen. De
uren van het KMI staan in UTC; in België telt u er in de winter één uur bij, in de zomer twee.</p>
<h2>4. Controleer het cijfer</h2>
<p>De <a href="{u['check']}">gratis controle</a> zegt of het dichtstbijzijnde station de drempel haalde. Het
<a href="{u['order']}">rapport</a> ({price}) geeft de windstoot van elk station binnen {NEAR_KM} km, met uur, afstand en de
bron van elk cijfer, om bij uw antwoord te voegen. Eist de verzekeraar een document van het KMI, vraag dan het
<a href="{u['attest']}">attest van het KMI</a>.</p>
<h2>5. Antwoord, en laat u helpen</h2>
<ul><li>Schrijf naar de klachtendienst van uw verzekeraar met de cijfers, het station en de datum.</li>
<li>Bent u niet tevreden met het antwoord, dan kunt u gratis terecht bij de Ombudsman van de Verzekeringen.</li>
<li>Bij grote schade kan een expert die u zelf kiest uw dossier verdedigen tegenover de expert van de verzekeraar.</li></ul>
<p>{BRAND} is niet verbonden aan het KMI of aan een verzekeraar en geeft geen juridisch advies. De verzekeraar beslist
volgens uw polis.</p>""", f"""
<p class="lede">Your insurer refuses to pay for storm damage because the wind was supposedly not strong enough? The
refusal almost always rests on one figure: the gust measured at an RMI station. Here is how to check it, in order.</p>
<h2>1. Ask for the reason in writing</h2>
<p>Ask which station, which date and which value the insurer used, and which threshold it applies: the Royal Decree's
{THRESHOLD_KMH} km/h, or your policy's (often {LOWER_KMH} km/h).</p>
<h2>2. Check the station</h2>
<p>The legal rule looks at the RMI station nearest the property. Check that this is the one used, not a station further
away or another source (<a href="{u['station']}">find the nearest station</a>).</p>
<h2>3. Check the date and time</h2>
<p>Storms often cross midnight: the highest gust can fall on the day before or after the date you reported. The RMI
publishes times in UTC; in Belgium, add one hour in winter and two in summer.</p>
<h2>4. Check the figure</h2>
<p>The <a href="{u['check']}">free check</a> tells you whether the nearest station passed the threshold. The
<a href="{u['order']}">report</a> ({price}) gives the gust at every station within {NEAR_KM} km, with its time, distance and
the source of each figure, to attach to your reply. If the insurer requires a document from the RMI, ask for the
<a href="{u['attest']}">RMI certificate</a>.</p>
<h2>5. Reply, then get help</h2>
<ul><li>Write to your insurer's complaints department with the figures, the station and the date.</li>
<li>If the answer does not satisfy you, you can turn to the Insurance Ombudsman (Ombudsman des Assurances /
Ombudsman van de Verzekeringen) free of charge.</li>
<li>For major damage, an expert you choose can argue your file against the insurer's expert.</li></ul>
<p>{BRAND} is not affiliated with the RMI or any insurer and does not give legal advice. The insurer decides under your
policy.</p>""")


# -- the nearest station ---------------------------------------------------------------------------------------------
def station(lang: str, price: str, stations: list[dict] | None = None) -> str:
    t, u = tx(lang), _links(lang)
    table = ""
    if stations:
        rows = "".join(
            f'<tr><td>{escape(s["name"])}</td><td>{t("automatique, 10 min", "automatisch, 10 min", "automatic, 10 min") if s["net"] == "aws" else t("synoptique, horaire", "synoptisch, per uur", "synoptic, hourly")}</td>'
            f'<td>{"" if s.get("alt") is None else f"{s["alt"]:.0f} m"}</td></tr>'
            for s in sorted(stations, key=lambda s: s["name"]))
        table = (f'<h2>{t("Les stations de l&#39;IRM qui mesurent le vent", "De KMI-stations die de wind meten", "The RMI stations that measure wind")} ({len(stations)})</h2>'
                 f'<table class="ctable"><thead><tr><th>Station</th><th>{t("Réseau", "Netwerk", "Network")}</th>'
                 f'<th>{t("Altitude", "Hoogte", "Altitude")}</th></tr></thead><tbody>{rows}</tbody></table>')
    return t(f"""
<p class="lede">Pour la garantie tempête, c'est la station de l'IRM la plus proche du bien qui compte. La Belgique en
compte une trentaine qui mesurent le vent : les plus proches d'une adresse sont souvent à 10 à 25 km, parfois plus en
Ardenne.</p>
<h2>Deux réseaux</h2>
<ul><li><b>Les stations automatiques</b> publient toutes les 10 minutes la plus forte rafale de 3 secondes : l'heure de la
rafale est connue à 10 minutes près.</li>
<li><b>Les stations synoptiques</b>, souvent sur des aéroports et des bases aériennes, publient une pointe de vent par
heure.</li></ul>
<h2>Trouver la vôtre</h2>
<p>La <a href="{u['check']}">vérification gratuite</a> trouve la station la plus proche de votre adresse et vous dit si elle
a atteint {THRESHOLD_KMH} km/h à la date choisie. Le <a href="{u['order']}">relevé</a> ({price}) donne sa distance exacte,
sa direction et toutes les stations à moins de {NEAR_KM} km, sur une carte. Une station peut manquer un jour (panne,
maintenance) : la plus proche est alors la suivante qui a mesuré.</p>
{table}
<p>Source : IRM, données ouvertes (CC BY 4.0). {BRAND} n'est pas affilié à l'IRM.</p>""", f"""
<p class="lede">Voor de stormdekking telt het KMI-station het dichtst bij het pand. België telt er een dertigtal die de
wind meten: de dichtstbijzijnde liggen vaak op 10 tot 25 km van een adres, in de Ardennen soms verder.</p>
<h2>Twee netwerken</h2>
<ul><li><b>De automatische stations</b> publiceren elke 10 minuten de sterkste windstoot van 3 seconden: het uur van de
windstoot is op 10 minuten na bekend.</li>
<li><b>De synoptische stations</b>, vaak op luchthavens en vliegbases, publiceren één windpiek per uur.</li></ul>
<h2>Het uwe vinden</h2>
<p>De <a href="{u['check']}">gratis controle</a> vindt het station het dichtst bij uw adres en zegt of het op de gekozen
datum {THRESHOLD_KMH} km/u haalde. Het <a href="{u['order']}">rapport</a> ({price}) geeft de exacte afstand, de richting en
alle stations binnen {NEAR_KM} km, op een kaart. Een station kan een dag ontbreken (defect, onderhoud): het
dichtstbijzijnde is dan het volgende dat mat.</p>
{table}
<p>Bron: KMI, open data (CC BY 4.0). {BRAND} is niet verbonden aan het KMI.</p>""", f"""
<p class="lede">For storm cover, the RMI station nearest the property is the one that counts. Belgium has about thirty
that measure wind: the nearest to an address is often 10 to 25 km away, sometimes more in the Ardennes.</p>
<h2>Two networks</h2>
<ul><li><b>The automatic stations</b> publish the strongest 3-second gust every 10 minutes, so the time of the gust is
known to the 10 minutes.</li>
<li><b>The synoptic stations</b>, often at airports and air bases, publish one peak per hour.</li></ul>
<h2>Finding yours</h2>
<p>The <a href="{u['check']}">free check</a> finds the station nearest your address and tells you whether it reached
{THRESHOLD_KMH} km/h on the date you pick. The <a href="{u['order']}">report</a> ({price}) gives its exact distance, its
direction and every station within {NEAR_KM} km, on a map. A station can miss a day (fault, maintenance): the nearest is
then the next one that measured.</p>
{table}
<p>Source: RMI open data (CC BY 4.0). {BRAND} is not affiliated with the RMI.</p>""")


# role → (body, eyebrow, h1 (fr, nl, en), title (fr, nl, en), description (fr, nl, en))
GUIDES = {
    "g_storm100": (storm100,
                   ("Tempête et assurance : la règle des 100 km/h", "Storm en verzekering: de regel van 100 km/u",
                    "Storm and insurance in Belgium: the 100 km/h rule"),
                   ("Garantie tempête en Belgique : la règle des 100 km/h expliquée",
                    "Stormdekking in België: de regel van 100 km/u uitgelegd",
                    "Storm cover in Belgium: the 100 km/h rule explained"),
                   ("L'arrêté royal de 1992 : une rafale de 100 km/h à la station de l'IRM la plus proche. Ce que dit la "
                    "règle, comment vérifier le seuil, et si la station est restée en dessous.",
                    "Het koninklijk besluit van 1992: een windstoot van 100 km/u aan het dichtstbijzijnde KMI-station. "
                    "Wat de regel zegt, hoe u de drempel controleert, en als het station eronder bleef.",
                    "The 1992 Royal Decree: a 100 km/h gust at the nearest RMI station. What the rule says, how to check "
                    "the threshold, and what if the station stayed below.")),
    "g_refused": (refused,
                  ("Sinistre tempête refusé : que faire ?", "Stormschade geweigerd: wat nu?",
                   "Storm claim refused in Belgium: what to do"),
                  ("Assurance tempête refusée : vérifier la station, la date et la rafale",
                   "Stormschade geweigerd door de verzekeraar: station, datum en windstoot controleren",
                   "Storm claim refused: check the station, the date and the gust"),
                  ("L'assureur dit que le vent n'a pas atteint 100 km/h ? Cinq vérifications, dans l'ordre : le motif, la "
                   "station, la date, le chiffre, puis le recours.",
                   "De verzekeraar zegt dat de wind geen 100 km/u haalde? Vijf controles, in volgorde: de reden, het "
                   "station, de datum, het cijfer, en dan de klacht.",
                   "The insurer says the wind did not reach 100 km/h? Five checks, in order: the reason, the station, the "
                   "date, the figure, then the appeal.")),
    "g_station": (station,
                  ("La station de l'IRM la plus proche", "Het dichtstbijzijnde KMI-station", "The nearest RMI station"),
                  ("Station météo de l'IRM la plus proche de chez vous : liste et comment la trouver",
                   "Dichtstbijzijnde weerstation van het KMI: lijst en hoe u het vindt",
                   "Nearest RMI weather station in Belgium: list and how to find yours"),
                  ("Les stations de l'IRM qui mesurent le vent, leurs deux réseaux, et comment trouver la plus proche de "
                   "votre adresse pour la garantie tempête.",
                   "De KMI-stations die de wind meten, hun twee netwerken, en hoe u het dichtstbijzijnde bij uw adres "
                   "vindt voor de stormdekking.",
                   "The RMI stations that measure wind, their two networks, and how to find the one nearest your "
                   "address for storm cover.")),
}


def hub(lang: str) -> str:
    """The guides' index: the attestation guide (site.attestation) and GUIDES."""
    t = tx(lang)
    items = [(path("attest", lang), t("Attestation de l'IRM après une tempête", "Attest van het KMI na een storm",
                                      "The RMI's storm certificate"),
              t("Son prix, comment la demander, et les alternatives depuis la fin du service téléphonique.",
                "De prijs, hoe u het aanvraagt, en de alternatieven sinds het einde van de telefoondienst.",
                "Its price, how to request it, and the alternatives since the phone service ended."))]
    items += [(path(role, lang), g[1][("fr", "nl", "en").index(lang)], g[3][("fr", "nl", "en").index(lang)])
              for role, g in GUIDES.items()]
    items.append((path("storms", lang), t("Les tempêtes depuis 2004", "De stormen sinds 2004", "Storms since 2004"),
                  t(f"Chaque jour où une station de l'IRM a atteint {THRESHOLD_KMH} km/h, par commune.",
                    f"Elke dag waarop een KMI-station {THRESHOLD_KMH} km/u haalde, per gemeente.",
                    f"Every day an RMI station reached {THRESHOLD_KMH} km/h, by town.")))
    cards = "".join(f'<li><a href="{p}"><b>{escape(h)}</b><span>{escape(d)}</span></a></li>' for p, h, d in items)
    return (f'<p class="lede">{t("Ce qu&#39;il faut savoir avant et après une déclaration de sinistre tempête en Belgique.", "Wat u moet weten voor en na een stormschadeaangifte in België.", "What to know before and after a storm claim in Belgium.")}</p>'
            f'<ul class="glist">{cards}</ul>')
