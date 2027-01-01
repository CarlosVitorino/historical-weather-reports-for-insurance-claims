"""The France method page and guides in English (/fr/en/method, /fr/en/guides/…), for English speakers with a French
address. Same facts and sources as wxreport/markets/fr/content.py, which stays the reference: change both together.

French legal terms (garantie tempête, catastrophe naturelle, Code des assurances) are kept in French beside the
English, since that is what the claimant will read in their policy and their insurer's letters.
"""
from datetime import date

from ...content import Page
from . import EN_PREFIX, MIN_DATE, PREFIX, THRESHOLDS_KMH, link
from . import check as fr_check
from .content import GEORISQUES, MEDIATION, METEO_DATA, UPDATED

T1, T2 = THRESHOLDS_KMH
GUIDES = ("Guides", f"{EN_PREFIX}/guides")
L122_7 = "article L122-7 of the Code des assurances (Insurance Code)"


def cta(price: str, kind: str = "") -> str:
    return fr_check.box("en", price, kind=kind)


def _g(fr_slug: str) -> str:
    return link(f"{PREFIX}/guides/{fr_slug}", "en")


def pages(price: str) -> tuple[list[Page], dict[str, Page]]:
    """price: the English price label (€9.99). Same order as content.pages, so guide i is the twin of guide i."""
    c = cta(price)
    methodology = Page(
        path=link(f"{PREFIX}/methodologie", "en"), title="Method: where the report's measurements come from — Weather Evidence",
        h1="How the report is built", eyebrow="Method", updated=UPDATED,
        description="The sources and method of the weather report for an address in France: Météo-France stations, "
                    "1 km radar rain, observed weather, warnings, distance and direction, quality codes and hashes.",
        body=f"""<p>The report answers one question: <b>what was the weather at this address on that day?</b> It
makes nothing up: every value comes from a named public source, and every station measurement gives its station,
its distance and its direction.</p>
<h2>The sources</h2>
<ul><li><b>Météo-France hourly climate data</b>, published on {METEO_DATA} under the Licence Ouverte (Etalab 2.0).
One line per station per hour: 10-minute mean wind, highest instantaneous gust and its time, direction, rain,
temperature, visibility, road surface temperature, snow depth, and a quality code for each value.</li>
<li><b>Météo-France daily climate data</b>: rain and temperatures from every station, including those that read
only once a day, and the <b>observed weather</b> noted by the main stations: thunderstorm, hail, sleet, snow, black
ice, fog, frost.</li>
<li><b>Météo-France COMEPHORE reanalysis</b>: the rain of every hour on a 1 km grid, worked out from the radars and
adjusted to the rain gauges, since 1997. It is the rain at your address itself; it is published about one to two
months after each month.</li>
<li><b>Météo-France archive of warning bulletins</b> (since 28 November 2022): the colours in force in the
département, hazard by hazard, hour by hour.</li>
<li><b>Base Adresse Nationale</b> (the IGN Géoplateforme) to place the address, or the point you drop on the
map.</li>
<li><b>Géorisques</b> for the town's natural disaster orders (arrêtés de catastrophe naturelle).</li></ul>
<h2>The method</h2>
<ol><li>The address is placed on the map; you check the point before paying.</li>
<li>Every Météo-France station within 50 km is kept, with its distance and direction from the address.</li>
<li>The day is the Paris day, midnight to midnight (23 or 25 hours when the clocks change). The day before and the
day after are added.</li>
<li>Page 1 answers in one sentence for the type of claim (for example: whether the nearest station reached
100 km/h), with the map, the key figures and the day's chart. Page 2 gives the findings that matter for the claim,
each with its station and distance; hazards with nothing notable take one line. The technical appendices give the
hour-by-hour detail, the sources and the Météo-France lines as published. Speeds published in m/s are converted to
km/h (× 3.6). Nothing else is recalculated.</li>
<li>The type of claim chosen when ordering decides what the first two pages put first: every report holds all the
data.</li>
<li>The {T1} and {T2} km/h thresholds, the most common in French policies, are checked station by station.</li>
<li>Every file used is kept with its address, the time it was retrieved and its SHA-256 hash: the same data always
produces the same PDF and the same reference.</li></ol>
<h2>The limits</h2>
<p>No station is exactly at your address: the wind may have been stronger or weaker there. Hail and thunderstorms are
noted only by a few main stations: their absence at the stations does not prove their absence at your home. Detailed
lightning and hail radar data are commercial and are not in the report. Recent data are "raw" until Météo-France
validates them, and the report says so. The report is not a certificate issued by Météo-France, nor an expert
opinion; Weather Evidence is not affiliated with Météo-France. The report itself is in French, for your French
insurer.</p>{c}""")

    certificat = Page(
        path=_g("certificat-intemperie"), guide=True, parent=GUIDES,
        title="Weather certificate (certificat d'intempérie) in France: what it's for, price, how to get one",
        h1="Weather certificate (certificat d'intempérie): what it's for and how to get one", eyebrow="Guide",
        updated=UPDATED,
        description="The French weather certificate states the wind, rain or hail at a place on a date. Who issues "
                    "it, what it costs, and the one-minute alternative.",
        body=f"""<p>After a storm, a French insurer may ask you to prove that the wind reached the threshold in your
policy, often {T1} km/h. The <b>certificat d'intempérie</b> (also called attestation d'intempérie or attestation
météo) is the document that reports a weather station's measurements on a given date.</p>
<h2>Who issues it?</h2>
<p>Météo-France issues paid certificates, ordered online on its services site. Private providers also produce them,
from the same public data. Neither the town hall (mairie) nor the préfecture issues weather certificates.</p>
<h2>How much does it cost?</h2>
<p>Expect about €75 to €80 from Météo-France (€66.50 before VAT), with a delay of a few days; private providers are
usually between €30 and €50. Some policies refund the certificate if the claim is paid: check yours. There is no
free certificate, but the measurements themselves are public and free on {METEO_DATA}.</p>
<h2>What should it contain?</h2>
<ul><li>The measuring station, and its distance from the property.</li>
<li>The date and time of the measurements.</li>
<li>The highest gust (instantaneous wind), not only the mean wind.</li>
<li>For rain: the hourly totals.</li></ul>
<h2>The alternative: our report for the address</h2>
<p>Our report is not a certificate issued by Météo-France. It compiles Météo-France's public data around your
address: the gusts of every station within 50 km with their distance and direction and the {T1} and {T2} km/h
thresholds, rain at the address hour by hour, temperatures, thunderstorms, hail, snow or fog observed, and the day's
warnings, for {price}, in about a minute. It tells you straight away whether the nearby stations measured storm-force
winds, before you order a certificate or contest a refusal.</p>{c}""")

    seuil = Page(
        path=_g("tempete-100-km-h-assurance"), guide=True, parent=GUIDES,
        title=f"Proving the wind to a French insurer after a storm: the {T1} km/h threshold",
        h1=f"Storms and insurance in France: how to prove the wind ({T1} km/h)", eyebrow="Guide",
        updated=date(2027, 1, 1),
        description=f"Why French insurers ask for {T1} km/h winds, which station counts, and how to prove the storm "
                    "at your address.",
        body=f"""<p><b>To prove the wind to a French insurer, attach to your claim the highest gust measured by the
Météo-France stations near you on the day of the loss.</b> Most policies ask for at least {T1} km/h. Two documents give
that measurement:</p>
<table class="ctable"><thead><tr><th></th><th>Météo-France's weather certificate</th><th>Our report for the address</th></tr></thead>
<tbody><tr><td>Issued by</td><td>Météo-France</td><td>Weather Evidence, from Météo-France's public data</td></tr>
<tr><td>Stations</td><td>The one Météo-France selects</td><td>All those within 50 km, with distance and direction</td></tr>
<tr><td>Time</td><td>A few days</td><td>About a minute, from the day after the storm</td></tr>
<tr><td>Price</td><td>About €75 to €80</td><td>{price}</td></tr>
<tr><td>Choose it if</td><td>Your insurer insists on a document issued by Météo-France</td><td>Your insurer asks for proof of
the measurements, or you want to check a refusal</td></tr></tbody></table>
<p>No insurer has to accept either one: ask yours what it expects before you pay.</p>
<h2>What the law says</h2>
<p>Storm cover (garantie tempête) is compulsory in French policies that cover fire ({L122_7}). But it
is the <b>policy</b> that defines what a storm is.</p>
<h2>What most policies say</h2>
<p>Most insurers require winds of at least <b>{T1} km/h</b>, some {T2} km/h, others no figure at all. Many accept a
second proof: damage to several well-built buildings in the neighbourhood, often within a few kilometres. Read your
policy's definition again: that is the one that applies.</p>
<h2>Which measurement counts?</h2>
<p>In practice the insurer looks at the <b>highest gust</b> measured by the nearest Météo-France station. The catch:
that station may be 15 or 20 km away, in an area where the gust was weaker. A gust above {T1} km/h elsewhere in
France proves nothing for your town.</p>
<h2>How to prove it</h2>
<ol><li>Note the date and, if you can, the time of the damage.</li>
<li>Look at the measurements of <b>all</b> the nearby stations, not only the nearest: if several measured more than
{T1} km/h around you, that is an argument.</li>
<li>Gather proof of damage at your neighbours' (dated photos, written statements) if your policy uses that test.</li>
<li>Report the claim within the policy's deadline (at least 5 working days, article L113-2 of the Code des
assurances; insurers sometimes extend it after a major storm).</li></ol>
<p>Our report gives on one page the highest gust of every station within 50 km, its distance and direction, and how
many stations passed {T1} and {T2} km/h.</p>{c}""")

    refus = Page(
        path=_g("refus-assurance-tempete"), guide=True, parent=GUIDES,
        title="Storm claim refused in France: wind too weak, what can you do?",
        h1="Your insurer refused your storm claim: what to do", eyebrow="Guide", updated=UPDATED,
        description=f"Your insurer says the wind didn't reach {T1} km/h? The steps to check the measurements, contest "
                    "and go to the ombudsman.",
        body=f"""<p>The most common reason given: "the wind did not reach {T1} km/h". It almost always rests on the
measurement of <b>one</b> station, sometimes far away.</p>
<h2>1. Ask what the refusal is based on</h2>
<p>Ask in writing for the station used, its distance and the value used, and for the loss adjuster's report.</p>
<h2>2. Check the other stations</h2>
<p>If another, closer station, or several stations around you, measured more than {T1} km/h, the refusal can be
contested. Check the time too: the strongest gust may have been measured the day before or after if the storm passed
midnight.</p>
<h2>3. Use the policy's other test</h2>
<p>Many policies also accept damage to several well-built buildings in the neighbourhood. When the policy provides
for it, that test is enough on its own, even if the station did not measure {T1} km/h.</p>
<h2>4. Contest in writing, then go to the ombudsman</h2>
<p>Send a written complaint to the insurer's complaints department, with your evidence. Without a satisfactory
answer you can refer the matter, free of charge, to {MEDIATION} (the insurance ombudsman). You can also ask for a
second expert assessment. Claims against the insurer are time-barred after two years (article L114-1 of the Code des
assurances).</p>
<p>Our report lists every station within 50 km with its highest gust, its distance and the time: a basis for
checking the measurement your insurer used.</p>{c}""")

    station = Page(
        path=_g("station-meteo-la-plus-proche"), guide=True, parent=GUIDES,
        title="Nearest weather station in France: find the wind and rain of a past day",
        h1="Find the nearest weather station and its readings for a past day", eyebrow="Guide", updated=UPDATED,
        description="Where to find Météo-France stations' hourly measurements for a past date, how to read gusts and "
                    "mean wind, and which station is nearest.",
        body=f"""<p>Météo-France publishes its stations' measurements for free on {METEO_DATA}: one file per
département and per period, one line per station per hour.</p>
<h2>Reading the wind measurements</h2>
<ul><li><b>FF</b>: 10-minute mean wind, in m/s.</li>
<li><b>FXI</b>: the hour's highest instantaneous gust, in m/s, and <b>HXI</b> its time (UTC).</li>
<li>To convert to km/h, multiply by 3.6: 27.8 m/s = 100 km/h.</li>
<li>Times are in UTC: add 1 hour in winter and 2 hours in summer for Paris time.</li></ul>
<h2>The limits</h2>
<p>The files are heavy (millions of lines), not every station measures wind, and recent data are not yet validated.
You also have to work out each station's distance to the address yourself.</p>
<p>Our report does this work for you: every station within 50 km, sorted by distance, with its direction, its gusts
and Paris time.</p>{c}""")

    historique = Page(
        path=_g("historique-meteo-date"), guide=True, parent=GUIDES,
        title="Past weather for a date and a town in France: where to find the records",
        h1="Weather history: what the weather was on a past date in France", eyebrow="Guide", updated=UPDATED,
        description="What was the weather on a given day in your French town? The free public sources, their limits, "
                    "and a report for the address in a minute.",
        body=f"""<p>To find out what the weather was on a past date, there are three public sources.</p>
<ul><li><b>Météo-France data</b> on {METEO_DATA}: hourly and daily measurements from every station, going back
decades.</li>
<li><b>Météo-France warning bulletins</b> (vigilance), which say whether your département was under an orange or red
warning.</li>
<li><b>{GEORISQUES}</b>: each town's natural disaster orders (floods, mudslides…).</li></ul>
<h2>For an insurance claim</h2>
<p>The insurer is interested in one precise measurement: the highest gust near the property on the day of the
damage. A history "for the city" is not always enough: you need to know which station measured what, and how far
away it is.</p>
<p>Our report brings these three sources together for any date since {MIN_DATE.year} and any address in mainland
France: nearby stations' measurements, rain at the address, observed weather, warnings and disaster orders.</p>{c}""")

    grele = Page(
        path=_g("grele-assurance-preuve"), guide=True, parent=GUIDES,
        title="Hail in France: proving the hailstorm for home or car insurance",
        h1="Hail damage: how to prove the storm at your address", eyebrow="Guide", updated=UPDATED,
        description="Roof, conservatory or car damaged by hail: what French insurance covers, what Météo-France "
                    "observes, and how to document the day's storm.",
        body=f"""<p>Hail is covered by the "tempête, grêle, neige" (storm, hail, snow) cover of French home policies
that cover fire ({L122_7}, for roofs). For a car, it is the "événements climatiques" (weather events) or
comprehensive cover of your motor policy, depending on your plan.</p>
<h2>What the insurer looks at</h2>
<p>For hail there is no threshold like the {T1} km/h for wind: the insurer mainly checks that the event did happen
that day, near the property, and that the damage matches. A confirmed thunderstorm, gusts and intense rain at the
same time make the claim consistent.</p>
<h2>What Météo-France publishes for free</h2>
<ul><li>The <b>observed weather</b> noted each day by the main stations: hail, sleet, thunderstorm, lightning. There
are few of them (a handful per département).</li>
<li>The <b>gusts and rain hour by hour</b> of every station, and the <b>rain at your address</b> on a 1 km grid
(radar and rain gauges).</li>
<li>The département's <b>thunderstorm warning</b>, if it was yellow, orange or red.</li></ul>
<p>Hail falls in corridors a few kilometres wide: a neighbouring station may have seen nothing. Detailed lightning and
hail data (radar, strikes) are commercial.</p>
<h2>What to do</h2>
<ol><li>Photograph the damage and the hailstones the same day (with a coin or a ruler for scale).</li>
<li>Report the claim within the policy's deadline: at least 5 working days (article L113-2 of the Code des
assurances).</li>
<li>Attach a record of the day's conditions: observed thunderstorm, gusts, intense rain and warning.</li></ol>{cta(price, "grele")}""")

    gel = Page(
        path=_g("gel-canalisations-assurance"), guide=True, parent=GUIDES,
        title="Frozen pipes, snow, black ice in France: proving the frost for your insurance",
        h1="Frost, snow and frozen pipes: proving the day's temperatures", eyebrow="Guide", updated=UPDATED,
        description="Pipe burst by frost, roof under snow: what French insurance covers, and how to find the "
                    "temperatures hour by hour near your home.",
        body=f"""<p>A pipe that freezes and bursts usually falls under the <b>water damage</b> (dégâts des eaux) cover
or a "gel" (frost) cover of the home policy. The weight of snow on the roof falls under the "tempête, grêle, neige"
cover ({L122_7}).</p>
<h2>The conditions to check in your policy</h2>
<p>Many policies exclude frost if the home was not heated, or if it was empty without the water being turned off and
the pipes drained. Read those clauses again: they are the ones the insurer will apply.</p>
<h2>What Météo-France data show</h2>
<ul><li>The <b>temperature hour by hour</b> at nearby stations, the night's minimum and the number of hours at
0 °C or below.</li>
<li>The minimum of every thermometer within 30 km, including stations that read only once a day.</li>
<li>The <b>snow depth</b>, and the snow, black ice and frost observed by the main stations.</li>
<li>The département's "neige-verglas" (snow and ice) or "grand froid" (extreme cold) <b>warning</b>.</li></ul>
<p>A night at -6 °C after several days of frost explains a burst pipe; a minimum of +3 °C calls for another
explanation. Temperatures are measured in a shelter, 1.5 m above the ground: exposed surfaces can be colder.</p>{cta(price, "gel")}""")

    eau = Page(
        path=_g("pluie-degat-des-eaux-inondation"), guide=True, parent=GUIDES,
        title="Heavy rain, water damage, flooding in France: how much rain fell at your home?",
        h1="Heavy rain and flooding: the rain that fell at your address", eyebrow="Guide", updated=UPDATED,
        description="Leak, water damage, flood or mudslide: which French cover applies, the natural disaster scheme, "
                    "and the rain measured hour by hour at your address.",
        body=f"""<p>After heavy rain, three covers may apply, and the rain that fell that day helps tell which.</p>
<h2>Which cover?</h2>
<ul><li><b>Water damage</b> (dégâts des eaux): leaks, overflows, water coming through the roof depending on the
policy. Water coming through walls or rising damp is often excluded.</li>
<li><b>Storm</b> (tempête): rain that comes in through a roof damaged by the wind falls under storm cover (see
<a href="{_g("fuite-toiture-forte-pluie-assurance")}">roof leak after heavy rain</a>).</li>
<li><b>Natural disaster</b> (catastrophe naturelle): flooding, runoff or mudslides of abnormal intensity, when an
<b>order</b> (arrêté) recognises a natural disaster for the town. You then have 30 days after the order is published
in the Journal officiel to report the claim, if you haven't already; the statutory excess is €380 for homes.</li></ul>
<h2>How much did it rain?</h2>
<p>The nearest rain gauge may be 10 km away, and a thunderstorm can drop 40 mm on one neighbourhood and 5 mm on the
next. Météo-France publishes the <b>COMEPHORE</b> reanalysis: the rain of every hour on a 1 km grid, from the radars
and the rain gauges. It is the best public estimate of the rain that fell at a precise address. It is published about
one to two months after each month; until then, nearby rain gauges give the order of magnitude.</p>
<p>For a natural disaster, the town files the request; orders are published on {GEORISQUES}.</p>
{cta(price, "eau")}""")

    toiture = Page(
        path=_g("fuite-toiture-forte-pluie-assurance"), guide=True, parent=GUIDES,
        title="Roof leak after heavy rain in France: does insurance pay?",
        h1="Roof leak after heavy rain: what insurance covers", eyebrow="Guide", updated=UPDATED,
        description="Roof leaking after a thunderstorm or heavy rain: storm or water damage cover, refusals for lack "
                    "of maintenance, and the wind and rain measured near your home that day.",
        body=f"""<p>The roof leaked during heavy rain. The insurer will first look at <b>why</b> the water got in: the
cause decides the cover, and often the refusal.</p>
<h2>Three situations, three answers</h2>
<ul><li><b>The wind damaged the roof</b> (tiles blown off, ridge torn off, a tree fell), then the rain got in: that
is <b>storm</b> cover (garantie tempête, {L122_7}). It usually covers the roof and the rain damage inside, if the
wind reached the policy's threshold (often {T1} km/h) or several neighbouring buildings were hit.</li>
<li><b>Hail broke through the roof</b> (broken tiles, roof windows, panels): same cover, "tempête, grêle,
neige".</li>
<li><b>The roof leaked without being damaged</b>, in heavy or long rain: that is <b>water damage</b> cover (dégâts
des eaux), if your policy covers water coming through the roof. It then pays for the damage inside, not for
repairing the roof itself.</li></ul>
<h2>The most common reason for refusal: wear</h2>
<p>Porous tiles, loose flashing, blocked gutters: the insurer may find a <b>lack of maintenance</b> (défaut
d'entretien) and refuse. Against that argument the day's weather matters: strong gusts or exceptional rain when the
leak happened show that an outside event caused it. Conversely, if nearby stations measured only moderate wind and
ordinary rain, it is better to know before contesting.</p>
<h2>What to do</h2>
<ol><li>Limit the damage (tarpaulin, buckets, cut the room's electricity) without climbing on the roof in bad
weather.</li>
<li>Photograph the roof from the ground, the fallen tiles and the marks inside, with the date.</li>
<li>Report the claim within the policy's deadline: at least 5 working days (article L113-2 of the Code des
assurances). Tenants, tell the landlord too; in a co-owned building, the managing agent (syndic).</li>
<li>Note the time of the leak, and attach a record of the day's conditions: wind and rain.</li></ol>
<h2>What our report shows, and what it doesn't</h2>
<ul><li>The <b>highest gust</b> of every Météo-France station within 50 km, its time, distance and direction, and
how many passed {T1} km/h.</li>
<li>The <b>rain hour by hour</b> at nearby rain gauges and, once published, <b>at your address</b> on a 1 km grid
(COMEPHORE reanalysis, published one to two months after each month). For a recent date, the report says so and
gives the rain gauges.</li>
<li>Hail and thunderstorms observed by the main stations, and the département's warning.</li></ul>
<p>The report does not say what state your roof was in: that is for the loss adjuster. It says what the weather did
around your home that day.</p>
{cta(price, "eau")}""")

    vigilance = Page(
        path=_g("vigilance-orange-rouge-assurance"), guide=True, parent=GUIDES,
        title="Orange or red weather warning on the day of the loss in France: find it and what it proves",
        h1="Orange or red warning (vigilance): find the one for the day of the loss", eyebrow="Guide",
        updated=UPDATED,
        description="Was your département under an orange or red warning that day? Where to find past Météo-France "
                    "warnings (vigilance), and what they prove for insurance.",
        body=f"""<p>Météo-France's warning map (carte de vigilance) flags each day, département by département, the
dangerous hazards: violent wind, rain and flooding, thunderstorms, river floods, snow and ice, heatwave, extreme
cold, avalanches, waves and coastal flooding. Yellow: be attentive; orange: be very vigilant; red: absolute
vigilance.</p>
<h2>Finding a past day's warning</h2>
<p>Météo-France publishes all its warning bulletins as open data since <b>28 November 2022</b>, with the start and
end times of each colour. Several bulletins follow each other during the day: the colour in force at a given hour is
that of the last bulletin published before it.</p>
<h2>What it proves, and what it doesn't</h2>
<p>A warning is a <b>forecast</b> for a whole département: it does not prove there were {T1} km/h winds or a flood at
your home, and it does not trigger any cover on its own. It does place your claim within an event recognised by
Météo-France, and it usefully backs up the measurements of the nearby stations.</p>{c}""")

    route = Page(
        path=_g("accident-verglas-brouillard-meteo"), guide=True, parent=GUIDES,
        title="Road accident in France: proving black ice, fog or rain at the time of the accident",
        h1="Road accident: the weather at the time and place of the accident", eyebrow="Guide", updated=UPDATED,
        description="Black ice, fog, rain, wind: how to document the weather at the place and time of an accident in "
                    "France, and what it changes for insurance.",
        body=f"""<p>After an accident it helps to document the conditions: visibility, black ice, rain, wind. They are
described in the joint accident report (constat amiable), and dated measurements back them up afterwards.</p>
<h2>What the weather changes, and what it doesn't</h2>
<p>The French Highway Code requires drivers to adapt their speed to the conditions (article R413-17): the weather
generally does not relieve the driver of liability. It does matter for reconstructing what happened, for a dispute
about how the accident unfolded, or for damage caused by something external (a tree blown down by high wind, a
flooded road).</p>
<h2>The useful measurements</h2>
<ul><li><b>Visibility</b> hour by hour at the stations that measure it, and observed fog.</li>
<li><b>Air temperature</b> and, at some stations, <b>road surface temperature</b>, for black ice.</li>
<li><b>Rain</b> hour by hour, at the address itself (1 km grid) and at nearby rain gauges.</li>
<li><b>Gusts</b> and the département's "neige-verglas" (snow and ice) <b>warning</b>.</li></ul>
<p>When ordering, give the place of the accident (address or point on the map) and the date: the report gives the
measurements hour by hour, and you read off the time of the accident.</p>{cta(price, "route")}""")

    guides = [certificat, seuil, refus, toiture, grele, eau, gel, vigilance, route, station, historique]
    return guides, {p.path: p for p in [methodology, *guides]}
