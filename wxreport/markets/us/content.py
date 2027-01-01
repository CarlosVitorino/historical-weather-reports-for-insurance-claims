"""US search-facing content: how the report is made, what "certified" means, and how-to guides.

Each page answers one question people search for, in plain words, and links to the sources it names. Wording rules
(see docs/reports/Competitor SEO and ads positioning.md): never call the report certified, official, a NOAA report,
court-admissible or proof; say what it shows and where each number comes from."""
from datetime import date

from ... import BRAND
from .check import us_box
from .report import MIN_DATE
from .storms import HISTORY_FROM
from ...content import Page, _a


PRICE = "$9.99"

NCEI_STORM_EVENTS = _a("https://www.ncei.noaa.gov/stormevents/", "NCEI Storm Events Database")

SPC_REPORTS = _a("https://www.spc.noaa.gov/climo/reports/", "Storm Prediction Center storm reports")

GHCNH = _a("https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly",
           "Global Historical Climatology Network – hourly (GHCNh)")

CDO = _a("https://www.ncei.noaa.gov/cdo-web/", "Climate Data Online")

IEM_VTEC = _a("https://mesonet.agron.iastate.edu/vtec/search.php", "Iowa Environmental Mesonet warning search")

SWDI = _a("https://www.ncei.noaa.gov/products/severe-weather-data-inventory", "Severe Weather Data Inventory")

NCEI_CERT = _a("https://www.ncei.noaa.gov/services/certification", "NCEI's certification page")

CENSUS = _a("https://geocoding.geo.census.gov/", "US Census Bureau Geocoder")


def _storms(text: str, kind: str = "") -> str:
    """A link to the storm table with all its years: the default view is 30 days, and a date of loss is often older."""
    return f'<a href="/storm-reports?period=all{"&amp;kind=" + kind if kind else ""}">{text}</a>'


CTA = us_box(PRICE)

METHODOLOGY = Page(
    path="/methodology",
    title=f"How the report is built: sources and methods — {BRAND}",
    h1="How the report is built",
    eyebrow="Methodology",
    description="The public NOAA, NWS and Census records behind every report, how distances and warning checks are "
                "worked out, how current each source is, and what the report does not show.",
    updated=date(2026, 11, 6),
    body=f"""
<p class="lede">Every number in the report comes from a public US government record, and the report names the record
it came from. Values are shown as published, never blended or smoothed. Here is what we use and how.</p>

<h2>1. The location</h2>
<p>The address is matched with the {CENSUS}. When it can't be matched, for example a rural or new property, you place
a pin on the map and the report says the location was set by pin. All distances are measured from that one point.</p>

<h2>2. Measured weather at nearby stations</h2>
<p>Wind, gusts, rain and temperature come from NOAA's {GHCNH}, the archive of hourly reports from airport and other
weather stations. The report lists the nearest stations, each with its distance and direction from the property, and
shows every report the station sent that day. It leads with the nearest airport station, because those measure wind
to a common standard, unless another wind-measuring station is much closer.</p>
<p>A station measures the weather where it stands, not at the property. The distance is printed next to every reading so
you can judge how close it is.</p>

<h2>3. Warnings and the warning-area check</h2>
<p>Every National Weather Service watch and warning for the day is taken from the {IEM_VTEC} archive of NWS products
(Iowa State University), with the full bulletin text. For warnings drawn as an area on the map, the report checks
whether the property's point was inside that area, and if not, how far outside it was.</p>

<h2>4. Storm reports</h2>
<p>NWS Local Storm Reports are what spotters, emergency managers, the public and automated stations reported on the
day: hail sizes, measured and estimated gusts, damage, tornadoes. They are preliminary, and the report shows them as
issued, sorted by distance from the property.</p>

<h2>5. NOAA Storm Events</h2>
<p>The {NCEI_STORM_EVENTS} is NOAA's reviewed record of significant weather, including tornado paths. It is
published a few months after each month ends. For recent dates the report says it is not published yet, which is
different from "no event".</p>
<p>These reports and Storm Events are also free to browse by city in our {_storms("Storm Reports")}.</p>

<h2>6. Radar hail and lightning</h2>
<p>Radar hail detections come from NEXRAD radar via NOAA's {SWDI}. They estimate hail aloft from the radar, not hail
measured on the ground. Lightning comes from the same inventory as daily strike counts per grid cell of about
6–7 miles. Individual strike locations are not public, so the report gives counts near the property, not exact
strikes.</p>

<h2>Distances and directions</h2>
<p>Distances are straight-line miles from the property. Directions point from the property to the record, so "4.7 mi
WSW" means the record lies west-southwest of the property. Some records have approximate positions: storm reports are
often placed at the nearest town or road.</p>

<h2>Same inputs, same report</h2>
<p>Every source response is stored exactly as received, with a fingerprint (SHA-256 hash) and the time it was
retrieved. The report ID is derived from those fingerprints, so the same ID always means the same PDF, and anyone can
check the numbers against the original sources listed on the report's last pages.</p>

<h2>What the report does not do</h2>
<ul><li>It does not say whether weather caused damage, or whether a loss is covered.</li>
<li>It is not a certified government record or an expert opinion.
<a href="/certified-weather-records">When you need one of those</a>.</li>
<li>Missing values are shown as missing, never as zero.</li>
<li>It covers US addresses and dates from {MIN_DATE.year} to yesterday. No forecasts.</li></ul>
{CTA}""")

CERTIFIED = Page(
    path="/certified-weather-records",
    title=f"Certified NOAA weather records: how to order one, or a {PRICE} report — {BRAND}",
    h1="Certified weather records: how to get one, and when you don't need it",
    eyebrow="Certified records",
    description=f"Only NOAA's NCEI certifies weather records for court, from about $180 and days to arrive. How to order "
                f"one, and when a {PRICE} address report in a minute is enough for a claim.",
    updated=date(2026, 12, 22),
    body=f"""
<p class="lede">Usually not for a claim, sometimes for a lawsuit. A {BRAND} report is <b>not</b> a certified record. Here
is the difference, so you can pick what your situation needs.</p>

<h2>What "certified" means</h2>
<p>NOAA's National Centers for Environmental Information (NCEI) can certify copies of its own weather records, so they
meet the authentication rules for records used as evidence in court. Only NCEI does this for NOAA data. You order it
from NCEI and pay a fee — about $180 for the first 40 pages, and most orders start higher. A {BRAND} report is
{PRICE} and is not certified. See {NCEI_CERT} for current prices and turnaround.</p>
<p>A certified copy is the raw record, such as a station's observations. It does not interpret the record for your
address or say how far the station was from it.</p>

<h2>How to order a certified record from NCEI</h2>
<ol><li>Find the station or dataset that covers the place and date, for example the nearest airport station's hourly
observations, or the Storm Events entry for the county.</li>
<li>Request a certified copy of those records from NCEI and pay the certification fee. {NCEI_CERT} lists the current
fees, the ordering steps and the turnaround.</li>
<li>NCEI sends the certified copy. Check with your attorney which stations and dates they need first: each record is
certified as it is, with no reading for your address.</li></ol>
<p>Not sure which station is closest, or whether anything was recorded that day? A {BRAND} report lists the named
stations near the address, with their distance, direction and measurements, so you know what to ask NCEI for.</p>

<h2>When you may need one</h2>
<ul><li>A lawsuit, appraisal or hearing where your attorney asks for authenticated records.</li>
<li>A subpoena or court rule that requires certified copies.</li></ul>

<h2>When you may need an expert</h2>
<p>If the cause of damage or the date of loss is disputed and the claim is large, a consulting meteorologist can study
the event and testify. That costs far more and takes longer, and is the right tool when the outcome depends on expert
opinion.</p>

<h2>What an address report is for</h2>
<p>For most claims the question is simpler: what did public records show near this property on this date? The report
answers that in one PDF: measured gusts at named stations, whether the property was inside a warning area, storm
reports and NOAA Storm Events, radar hail and lightning, each with its distance and direction. It is useful for a
claim file, a <a href="/guides/how-insurers-verify-weather-claims">conversation with an adjuster</a>, or as a starting point for an expert, who can trace every number back
to its source.</p>

<table class="ctable"><thead><tr><th></th><th>{BRAND} report</th><th>NCEI certified copy</th>
<th>Consulting meteorologist</th></tr></thead><tbody>
<tr><td>What you get</td><td>Records for one address and date, with distances</td><td>Authenticated raw records</td>
<td>Expert analysis and testimony</td></tr>
<tr><td>Certified for court</td><td>No</td><td>Yes</td><td>Expert's own opinion</td></tr>
<tr><td>Turnaround</td><td>About a minute</td><td>Days or longer</td><td>Days to weeks</td></tr>
<tr><td>Price</td><td>{PRICE}</td><td>NCEI fee</td><td>Quoted per case</td></tr>
</tbody></table>
<p class="fine">Not legal advice. Ask your attorney or adjuster what they need before you order anything.</p>
{CTA}""")

GUIDE_NOAA = Page(
    path="/guides/noaa-weather-data-for-insurance-claim",
    title=f"How to get NOAA weather data for an insurance claim — {BRAND}",
    h1="How to get NOAA weather data for an insurance claim",
    eyebrow="Guide",
    description="Two ways to get it: every record for your address and date of loss in one PDF, or find storm reports, "
                "Storm Events, station wind, warnings and radar hail yourself.",
    updated=date(2026, 11, 6),
    guide=True,
    body=f"""
<p class="lede">There are two ways. Get every record in one PDF, or find each one yourself across
several NOAA and NWS sites, working out distances and time zones as you go.</p>
<p><b>The fast way:</b> <a href="/check">enter your address and date</a> and get storm reports, NOAA Storm Events,
station wind, warnings, radar hail and lightning in one PDF, each with its distance and direction from the property.
{PRICE}, ready in about a minute.</p>
<p><b>Prefer to do it yourself?</b> These records are public and free. Here is where to find each one.</p>

<h2>1. Write down the exact location and date</h2>
<p>Use the property's coordinates, not just the city. Use the local date: a storm at 11 pm local time is already the
next day in UTC, which many NOAA files use. If you're not sure of the date, see
<a href="/guides/date-of-loss-weather">how to check your date of loss</a>.</p>

<h2>2. Check storm reports for the day</h2>
<p>{_storms("Our Storm Reports")} list every storm day near a city since {HISTORY_FROM}: hail, wind and tornado reports
with times and places on a map. Recent reports are marked preliminary until NOAA reviews them. Note how far each report
is from the property.</p>

<h2>3. Search the NOAA Storm Events Database</h2>
<p>The {NCEI_STORM_EVENTS} is NOAA's reviewed record. Search by state, county and date. It includes hail sizes, wind
speeds, damage notes and tornado paths. It appears a few months after the month ends, so a recent storm may not be
there yet.</p>

<h2>4. Get measured wind from the nearest station</h2>
<p>Find the nearest airport weather station and download its hourly observations from NOAA's {CDO} or {GHCNH}. Look
for the gust values during the storm. See <a href="/guides/wind-speed-on-a-specific-date">how to read wind speed for
a specific date</a>.</p>

<h2>5. Check whether the property was under a warning</h2>
<p>The {IEM_VTEC} lets you search warnings by point. It shows severe thunderstorm and tornado warnings whose area
contained that location, with the bulletin text.</p>

<h2>6. Look for radar hail</h2>
<p>NOAA's {SWDI} has NEXRAD hail detections by area and date. They estimate hail aloft, so treat them as supporting
evidence alongside ground reports. If hail is your claim, see <a href="/guides/hail-damage-claim">how to prove hail at your
address</a>.</p>

<h2>7. Put it together with distances</h2>
<p>For each record, write down its distance and direction from the property and the source it came from. An adjuster
will weigh a measured gust 3 miles away differently from a report 20 miles away.</p>
<p class="fine">Need records certified for court? That is a separate NCEI service: see
<a href="/certified-weather-records">certified weather records</a>.</p>
{CTA}""")

GUIDE_DATE = Page(
    path="/guides/date-of-loss-weather",
    title=f"How to check the weather on your date of loss — {BRAND}",
    h1="How to check the weather on your date of loss",
    eyebrow="Guide",
    description="Why the date of loss matters for a weather claim, how to confirm which day the storm hit your "
                "address, and what to do when the damage was found days or weeks later.",
    updated=date(2026, 11, 6),
    guide=True,
    recent_storms=True,
    body=f"""
<p class="lede">The date of loss is the day the storm happened, not the day you found the damage. Insurers check it
against weather records, so it's worth confirming before you file. <a href="/order">A report for your address</a>
shows what the records say for any one day, or you can check it yourself.</p>

<h2>Why the date matters</h2>
<p>A claim is <a href="/guides/how-insurers-verify-weather-claims">checked against the weather</a> on the date you give. If the storm happened on a different day, the records
for your date may show nothing, even though the damage is real. Policy start dates and filing deadlines also depend
on it.</p>

<h2>If you found the damage later</h2>
<ul><li>Note the last day you know the roof or property was fine.</li>
<li>Find your city in {_storms("our Storm Reports")}: every day with large hail, damaging wind or a tornado nearby
since {HISTORY_FROM}, with sizes and a map.</li>
<li>Pick the day with the strongest records closest to the property, and check it in detail.</li></ul>

<h2>Watch for storms around midnight</h2>
<p>Many NOAA files use UTC time. A storm at 8 pm Central is already the next day in UTC. Always convert to local time
before deciding the date. Our report covers the full local day, midnight to midnight, in the property's time zone.</p>

<h2>Check more than one source</h2>
<p>Storm reports can be missing in rural areas, and stations can be miles away. A stronger picture combines <a href="/guides/wind-speed-on-a-specific-date">measured
gusts at nearby stations</a>, warnings that covered the property, ground reports and radar hail. When they agree on one
day, that's your date of loss.</p>

<h2>Comparing two possible dates</h2>
<p>Every storm day in Storm Reports has a button that starts a report for that date. Order one for each date and
compare them side by side. Each costs {PRICE} and shows the same sections, so the
difference is easy to see.</p>
{CTA}""")

GUIDE_WIND = Page(
    path="/guides/wind-speed-on-a-specific-date",
    title=f"How to find the wind speed at an address on a specific date — {BRAND}",
    h1="How to find the wind speed at an address on a specific date",
    eyebrow="Guide",
    description="Wind is measured at weather stations, not at every address. How to find the nearest station, read "
                "gusts versus sustained wind, and judge how close the measurement is.",
    updated=date(2026, 11, 6),
    guide=True,
    recent_storms=True,
    body=f"""
<p class="lede">No one measures the wind at every house. The closest you can get is the nearest weather station that
recorded that day, plus any measured gusts reported nearby. We can find them for you, or you can do it by hand.</p>
<p><b>The fast way:</b> <a href="/check">enter your address and date</a> and get the nearest stations with their distance
and direction, the wind charted through the day and the peak gust, plus warnings and storm reports nearby. {PRICE},
ready in about a minute.</p>
<p><b>Prefer to do it yourself?</b> Station records are public and free. Here is how to find and read them.</p>

<h2>1. Find the nearest stations</h2>
<p>Airport stations (ASOS and AWOS) measure wind to a common standard and report at least every hour, and more often
during storms. NOAA keeps their history in {GHCNH}, which you can browse through {CDO}. Note each station's distance
from the property.</p>

<h2>2. Read gusts, not just wind speed</h2>
<p><b>Sustained wind</b> is the average over about two minutes. <b>Gusts</b> are the short peaks, and they are what
damages roofs and trees. Look for the highest gust in the hours of the storm, and the time it was recorded.</p>

<h2>3. Mind the units and the time</h2>
<p>Station files often use knots or meters per second, and UTC time. 1 knot is 1.15 mph; 1 m/s is 2.24 mph. Convert
times to the property's local time: a late storm can land on the next day in UTC, which is how
<a href="/guides/date-of-loss-weather">a date of loss goes wrong</a>.</p>

<h2>4. Add measured gusts from storm reports</h2>
<p>Storm reports sometimes include gusts measured by other stations or trained spotters, closer to the property.
{_storms("Our Storm Reports", "wind")} show the strongest gust reported near a city on each storm day and mark whether
it was measured or estimated, as does the {NCEI_STORM_EVENTS}.</p>

<h2>5. Judge how close is close enough</h2>
<p>Thunderstorm gusts can vary a lot over a few miles. A station 3 miles away says more than one 20 miles away, which is
<a href="/guides/how-insurers-verify-weather-claims">how adjusters read it too</a>, and a property inside a severe thunderstorm warning area supports a strong gust even where no station measured it.</p>
{CTA}""")

GUIDE_HAIL = Page(
    path="/guides/hail-damage-claim",
    title=f"Did it hail at your address? How to prove hail damage — {BRAND}",
    h1="Did it hail at your address?",
    eyebrow="Guide",
    description="How to prove hail fell at your address on your date of loss, what size hail damages a roof, how to "
                "tell hail from wear, and how to document it for an insurance claim.",
    updated=date(2026, 11, 6),
    guide=True,
    recent_storms=True,
    body=f"""
<p class="lede">A hail claim is decided on two things: whether hail actually fell at your address on your date of
loss, and whether the damage looks like hail and not age. Here is how to prove both, in order.</p>

<h2>1. Prove the storm first</h2>
<p>Before you climb a ladder, establish that hail fell near your property on that date. The records are public: {_storms("the hail days in our Storm Reports", "hail")} list
hail near your city with size and position, the {NCEI_STORM_EVENTS} is NOAA's reviewed record, and radar
hail appears in the {SWDI}. The work is pulling all three and measuring each report's distance and direction from your
address — a report three miles away means more than one twenty miles away.</p>
<p>Not sure which day it was? See <a href="/guides/date-of-loss-weather">how to check your date of loss</a>.</p>
<p><a href="/order">Our report</a> does this step in about a minute: the hail reports near your address on your date of loss, each with its
size, distance and direction, plus ground reports and radar detections side by side. {PRICE}.</p>

<h2>2. Know what size hail damages a roof</h2>
<p>Generally, hail needs to be about 1¼ inches (half-dollar size) to damage heavy composite or wood-shake shingles.
Lightweight shingles can show damage from 1-inch (quarter-size) hail. Hail under about ¾ inch usually only marks
shingles that were already deteriorated.</p>

<h2>3. Check the soft metal first</h2>
<p>Soft metal does not age the way shingles do, so it is the clearest sign hail reached your property. Look for dents
and spatter marks on gutters, downspouts, roof vents, pipe boots, window screens, the AC unit fins, the mailbox and
fence caps. These show the hail's size and which way it came from.</p>

<h2>4. The test square</h2>
<p>Mark a 10 by 10 foot square on each roof slope with chalk and count the hits inside it. A hail hit on a shingle is
a bruise: granules knocked off, the spot soft, the mat underneath sometimes cracked. Hits are random; they do not run
in lines.</p>

<h2>5. Hail, or wear and tear?</h2>
<table class="ctable"><thead><tr><th>What you see</th><th>What it usually is</th></tr></thead><tbody>
<tr><td>Random soft bruises with the granules gone</td><td>Hail</td></tr>
<tr><td>Small pits or bubbles with no bruise</td><td>Blistering</td></tr>
<tr><td>Scuffs or scrapes in a line or pattern</td><td>Foot traffic or mechanical damage</td></tr>
<tr><td>Even granule loss across the whole slope</td><td>Age and wear</td></tr>
</tbody></table>
<p>Claim what is hail. Leave the rest alone — photographing the wear too shows the adjuster you can tell the
difference.</p>

<h2>6. Build the paper trail</h2>
<p>If hail hit your car rather than your roof, see our <a href="/reports/car-hail-damage">hail report for a damaged
car</a>.</p>
<p>Photograph everything before repairs, wide then close, and label each by slope and direction. Keep the claim
number, the date of loss, every call and email with the carrier, and the summary you send the adjuster after the
visit. It helps to know <a href="/guides/how-insurers-verify-weather-claims">how insurers verify a weather claim</a>
and <a href="/guides/weather-report-for-insurance-claim-checklist">what a weather report for a claim should include</a>.</p>

<h2>The one step worth paying for</h2>
<p>Steps 2 to 6 are yours to do with a camera and chalk. Step 1 — proving the storm — is the tedious, technical one:
four NOAA sources, distances and directions, ground reports versus radar. Our report does it in about a minute, in one
PDF you can attach to the claim.</p>
{CTA}""")

GUIDE_LIGHTNING = Page(
    path="/guides/lightning-damage-claim",
    title=f"Lightning strike near your house? How to check — {BRAND}",
    h1="Lightning strike near your house?",
    eyebrow="Guide",
    description="How to tell whether lightning struck near your property on your date of loss, what public data shows, "
                "when a commercial strike report is worth it, and how to document the damage.",
    updated=date(2026, 11, 6),
    guide=True,
    body=f"""
<p class="lede">Lightning claims usually turn on one question: was a strike near your property on your
<a href="/guides/date-of-loss-weather">date of loss</a>.
Detection networks record every cloud-to-ground strike with GPS, and NOAA publishes daily counts. Here is how to check,
from cheapest to most detailed.</p>

<h2>1. Start with the free public data</h2>
<p>NOAA's {SWDI} publishes daily lightning strike counts in grid cells of about 6–7 miles. It will not give you an
exact strike location, but it tells you whether lightning was near your property at all on that date — which is
<a href="/guides/how-insurers-verify-weather-claims">the first thing an adjuster asks</a>. <a href="/order">Our report</a> includes this: lightning counts near your address on your date of loss,
alongside hail, wind and warnings. {PRICE}.</p>

<h2>2. If you need an exact strike location</h2>
<p>Commercial detection networks record individual strikes with GPS coordinates and timestamps. A report from one of
them (for example Vaisala's STRIKEnet, sold through CoreLogic) typically searches a radius around your address for a
given window and costs roughly $95. The public data is a good first step: if it shows no lightning near you, you may
not need to spend the $95.</p>

<h2>3. Document the physical evidence</h2>
<p>Photograph scorched outlets, melted or discolored fixtures, a tripped breaker panel, and damage to outdoor equipment
like the AC compressor. Keep every damaged item until the adjuster has seen it — a fried surge protector or a melted
outlet is physical evidence of the strike.</p>

<h2>4. Get an electrician's report</h2>
<p>A written assessment from a licensed electrician, on their letterhead, connects the electrical damage to the event.
It is the piece adjusters weight most heavily alongside the weather data.</p>

<h2>5. Assemble the proof of loss</h2>
<p>Many policies require a sworn Proof of Loss form that ties each damaged item to the event. Match your inventory and
receipts to the lightning counts and the electrician's report. Submit by the deadline in the demand letter — missing it
can sink a valid claim.</p>

<h2>The cheap first step</h2>
<p>Before you pay for an exact strike report, check the public counts. If lightning was near your address on your date
of loss, our report shows it for {PRICE}; if not, it saves you the cost of a $95 commercial report.</p>
{CTA}""")

GUIDE_INSURER = Page(
    path="/guides/how-insurers-verify-weather-claims",
    title=f"How insurance companies verify weather claims — {BRAND}",
    h1="How insurance companies verify weather claims",
    eyebrow="Guide",
    description="What adjusters check when they verify a weather claim: storm reports, NOAA Storm Events, radar and "
                "warnings, why dates get disputed, and what to attach so the records match your date of loss.",
    updated=date(2026, 11, 6),
    guide=True,
    body=f"""
<p class="lede">When you file a weather claim, the adjuster checks your claimed date of loss against archived records.
Here is what they look at, why dates get disputed, and how to make sure the records match what you say happened. You can also
<a href="/check">check the records for your address</a> before you file.</p>

<h2>1. What they check</h2>
<p>The {SPC_REPORTS} list hail, wind and tornado reports for each day, with times and positions. The
{NCEI_STORM_EVENTS} is NOAA's reviewed record, including tornado paths. NEXRAD radar hail and wind appear in the
{SWDI}, and the {IEM_VTEC} archive shows which warnings covered your address. An adjuster will compare your date of
loss against all of these. {_storms("Our Storm Reports")} show NWS and NOAA storm records near a city, day by day.</p>

<h2>2. Why dates get disputed</h2>
<p>The date of loss is the day the storm happened, not the day you found the damage. NOAA records often use UTC time,
so a storm late in the evening can already be the next day (<a href="/guides/date-of-loss-weather">how to check your date of loss</a>). And "no hail report near you" does not mean "no hail" —
reports are sparse in rural areas, and a report may simply not have been filed.</p>

<h2>3. The distance problem</h2>
<p>A report is only as useful as its distance from your property. An adjuster will weigh a <a href="/guides/wind-speed-on-a-specific-date">measured gust</a> three miles
away very differently from a report twenty miles away. For every record, the distance and direction from your address
matters.</p>

<h2>4. What to attach</h2>
<p>Attach the weather records for your address and date, plus photographs and any repair estimates. The goal is for the
records and your claim to agree: same date, same place, same event. Where they disagree, be ready to explain why — a
different day, a nearby station, or a preliminary report. The <a href="/guides/hail-damage-claim">hail</a> and
<a href="/guides/lightning-damage-claim">lightning</a> guides cover what to photograph and keep.</p>

<h2>See what the adjuster sees</h2>
<p>Our report is the same public records an adjuster checks, organized for one address and date — hail, wind, warnings
and lightning, each with its distance and direction (<a href="/methodology">how it's built</a>). Run it before you file, so you know what the records say before
the insurer does. {PRICE}.</p>
{CTA}""")

GUIDE_COST = Page(
    path="/guides/historical-weather-report-cost",
    title=f"How much does a historical weather report cost? Prices by type and provider (2027) — {BRAND}",
    h1="How much does a historical weather report cost?",
    eyebrow="Guide",
    description="From free to $1,000 and up: what each type of address weather report costs in 2026, what it covers, "
                "and when NOAA's free data is enough.",
    updated=date(2027, 1, 1),
    guide=True,
    body=f"""
<p class="lede">From free, if you read NOAA's raw data yourself, to about $10 for a report on one address, $150 for a
date of loss reviewed by a meteorologist, and $180 or more for certified NOAA records. Two things set the price: whether
the report covers one date or every storm at the address, and whether a person reviews or certifies it.</p>
<p><b>Ours:</b> a {BRAND} report is {PRICE} for one US address and one date from {MIN_DATE.year} to yesterday, ready in
about a minute. <a href="/order">Order it</a>, or <a href="/check">check the address for free</a> first.</p>

<h2>Prices by type of report</h2>
<p>Typical prices in the US in December 2026. They vary by provider and change over time.</p>
<table class="ctable ctable-stack"><thead><tr><th>Type of report</th><th>Typical price</th><th>What you get</th></tr></thead><tbody>
<tr><td>NOAA public data</td><td>Free</td><td>Raw station records and storm reports. You find the stations, convert units and
times, and read them yourself.</td></tr>
<tr><td>Storm history of an address</td><td>$3 to $10</td><td>Every storm at the address over several years, often
estimated from radar rather than measured at a station.</td></tr>
<tr class="ours"><td>One address, one date ({BRAND})</td><td>{PRICE}</td><td>What was measured near the property on your
date since {MIN_DATE.year}: named stations with their distance and direction, the time of each gust, storm reports,
warnings, radar hail and lightning.</td></tr>
<tr><td>Reviewed by a meteorologist</td><td>About $150</td><td>One date of loss, with a meteorologist confirming the
storm details.</td></tr>
<tr><td>NCEI certified copy</td><td>From $180</td><td>Authenticated raw NOAA records for court, up to 40 pages including
shipping. Processing takes 5 to 7 business days. See {NCEI_CERT}.</td></tr>
<tr><td>Consulting meteorologist</td><td>$1,000 and up</td><td>Expert analysis and testimony, quoted per case.</td></tr>
</tbody></table>

<h2>Prices of named providers</h2>
<p>What each provider lists on its own website, checked on January 1, 2027. Prices change: check the provider's page
before you order.</p>
<table class="ctable ctable-stack"><thead><tr><th>Provider and report</th><th>Price</th><th>What it covers</th></tr></thead><tbody>
<tr><td>StormAuditor, Weather Report</td><td>$2.99</td><td>Every storm date at an address since October 2021.</td></tr>
<tr><td>StormIntel (WeatherGuidance), Basic</td><td>$9.95</td><td>Hail and wind history at an address, up to 3
years.</td></tr>
<tr class="ours"><td>{BRAND}</td><td>{PRICE}</td><td>One address and one date from {MIN_DATE.year} to yesterday:
named stations with distance and direction, gusts with their time, storm reports, warnings, radar hail and
lightning.</td></tr>
<tr><td>StormRecord</td><td>$9.99</td><td>One address and one local date: weather summary, hourly records, NWS warnings
and storm events where available.</td></tr>
<tr><td>StormIntel (WeatherGuidance), Forensic</td><td>$29.95</td><td>Up to 3 years of history, with event maps
prepared by hand.</td></tr>
<tr><td>HailTrace, Weather History</td><td>$40</td><td>History of hail, wind, hurricane and tornado events at a
location.</td></tr>
<tr><td>WeatherStrike, Basic</td><td>$49.95</td><td>Hail, wind and tornado reports near a location, over up to 7
years.</td></tr>
<tr><td>HailTrace, Meteorologist Reviewed</td><td>$150</td><td>A meteorologist's reviewed opinion of one storm
event.</td></tr>
<tr><td>HailTrace, Meteorologist Certified</td><td>$1,000</td><td>Detailed analysis of the storm event by a
meteorologist.</td></tr>
</tbody></table>

<h2>One date, or every storm at the address?</h2>
<p>The cheapest reports list every storm at an address over several years, mostly as radar estimates. That helps when
you don't know the date. A claim needs one date of loss, and the question is what was measured near the property that
day. A one-date report
answers that in more detail: the gusts at each named station, the hour they were recorded, the warnings in force.</p>
<p>Not sure of the date? Look up your city in {_storms("Storm Reports")} for free, then
<a href="/guides/date-of-loss-weather">check the date of loss</a>.</p>

<h2>When the free data is enough</h2>
<p>NOAA's station records and storm reports are public. If you have time and know which station to read, you can build
the picture yourself from {CDO} and the {NCEI_STORM_EVENTS}. <a href="/guides/noaa-weather-data-for-insurance-claim">How to read NOAA
weather data</a> walks through it. A paid report saves the search, the unit conversions and the time zones, and puts it
all in one dated PDF with a source for every number.</p>

<h2>When to pay more</h2>
<ul><li><b>A lawsuit or appraisal</b> that asks for authenticated records: order <a href="/certified-weather-records">a
certified copy from NCEI</a>.</li>
<li><b>A disputed cause or date on a large claim:</b> a consulting meteorologist can study the event and testify.</li></ul>

<h2>What to check in any report</h2>
<ul><li>The stations are named, with their distance and direction from the address.</li>
<li>Times are in the property's local time, not only UTC.</li>
<li>Each figure says which record it comes from, so an adjuster can check it.</li>
<li>It says whether the address was inside a warning area.</li>
<li>It covers your date: some reports only go back two or three years.</li></ul>

<h2>Questions</h2>
<p><b>Is there a free historical weather report by address?</b> Our <a href="/check">free check</a> shows the
temperatures, rain and peak gust measured by the nearest stations on a date, and the storm reports near the address. It
isn't a report to send, but it tells you whether one is worth buying.</p>
<p><b>Will an insurer accept a $10 report?</b> The insurer decides. Adjusters check claims against the same NOAA and NWS
records (<a href="/guides/how-insurers-verify-weather-claims">how insurers verify weather claims</a>), so a report that
cites them lets you see what they will see.</p>
<p><b>Is a {PRICE} report certified?</b> No. Only NCEI certifies NOAA records. Ours is not certified and not an expert
opinion.</p>
{CTA}""")

GUIDE_CHECKLIST = Page(
    path="/guides/weather-report-for-insurance-claim-checklist",
    title=f"What should a weather report for an insurance claim include? A checklist — {BRAND}",
    h1="What should a weather report for an insurance claim include?",
    eyebrow="Guide",
    description="Nine things to check before you attach a weather report to a claim: the address, the date in local "
                "time, named stations with their distance, gusts, storm reports, warnings, hail, sources and limits.",
    updated=date(2027, 1, 1),
    guide=True,
    body=f"""
<p class="lede">A weather report for a claim should tie the weather to your address and your date of loss, and let the
adjuster check every number. In practice that means nine things: the exact location, the date in local time, named
stations with their distance and direction, the peak gust and its time, storm reports, warnings, hail, a source for
each figure, and what the report does not show.</p>

<h2>The checklist</h2>
<ol>
<li><b>The address.</b> The street address and the map point used, not just a city or ZIP code. A storm in
your ZIP code is not a storm at your house. Every distance is measured from this point.</li>
<li><b>The date, in local time.</b> Your date of loss from midnight to midnight in the property's time zone,
ideally with the day before and after. NOAA files use UTC, so an evening storm can land on the next day
(<a href="/guides/date-of-loss-weather">how a date of loss goes wrong</a>). Not sure of the date? Look up your city
in {_storms("Storm Reports")}.</li>
<li><b>Named stations.</b> Each station by name, with its distance and direction from the address. A
reading 3 miles away says more than one 20 miles away, and the adjuster will ask which station it was.</li>
<li><b>Gusts and their time.</b> The peak gust, not only the average wind, and the hour it was recorded. Gusts damage roofs and trees (<a href="/guides/wind-speed-on-a-specific-date">gusts versus sustained wind</a>).</li>
<li><b>Storm reports.</b> Hail, wind and tornado reports near the address that day, with size or speed,
distance and direction, and whether each was measured or estimated. These are the first records an adjuster
pulls (<a href="/guides/how-insurers-verify-weather-claims">how insurers verify weather claims</a>).</li>
<li><b>Warnings.</b> Whether the address was inside a severe thunderstorm or tornado warning, and when. A warning over the address supports a severe storm even where no station measured it.</li>
<li><b>Hail.</b> Ground reports of hail and radar hail detections, kept apart. Radar estimates and ground
reports are different evidence (<a href="/guides/hail-damage-claim">proving hail at an address</a>).</li>
<li><b>A source for every number.</b> Each figure names the record it comes from: the station network, the NWS or
NOAA database. An adjuster can check it against the same public records instead of taking it on trust.</li>
<li><b>What it does not show.</b> Missing readings marked as missing, preliminary data marked as preliminary, and
a plain statement that it is not certified or an expert opinion. A report that overstates loses credibility on
the first point the adjuster can disprove.</li></ol>

<h2>Red flags</h2>
<ul><li>Only a city or ZIP code, with no distance from the property.</li>
<li>Only "wind speed" with no gust, or no time of day.</li>
<li>Times in UTC only, or no time zone at all.</li>
<li>Radar estimates presented as measured hail.</li>
<li>No sources, or a claim to be "official", "certified" or "proof". Only NCEI certifies NOAA records
(<a href="/certified-weather-records">what certified means</a>).</li></ul>

<h2>Do you need a meteorologist?</h2>
<p>Not for most claims. The records above are what an adjuster checks. A consulting meteorologist is worth it when the
cause or date of a large loss is disputed, or a lawsuit needs expert testimony. What each option costs is in
<a href="/guides/historical-weather-report-cost">how much a weather report costs</a>.</p>

<h2>How ours compares</h2>
<p>A {BRAND} report covers all nine points for one US address and one date from {MIN_DATE.year} to yesterday, in about
a minute, for {PRICE}. See a <a href="/static/sample-report.pdf">full sample report</a> or
<a href="/methodology">how it's built</a>. It is not certified and not an expert opinion. <a href="/check">Check your
address for free</a> first: it shows whether the nearest stations measured anything worth a report.</p>
{CTA}""")

GUIDES = [GUIDE_NOAA, GUIDE_DATE, GUIDE_WIND, GUIDE_HAIL, GUIDE_LIGHTNING, GUIDE_INSURER, GUIDE_COST, GUIDE_CHECKLIST]

PAGES = {p.path: p for p in [METHODOLOGY, CERTIFIED, *GUIDES]}


# Chosen by hand so that every guide is linked: the case guides are what a reader of the others goes to next.
RELATED = {p.path: related for p, related in [
    (METHODOLOGY, [GUIDE_NOAA, GUIDE_INSURER, CERTIFIED]),
    (CERTIFIED, [GUIDE_COST, GUIDE_INSURER, GUIDE_NOAA]),
    (GUIDE_NOAA, [GUIDE_COST, GUIDE_HAIL, GUIDE_LIGHTNING]),
    (GUIDE_DATE, [GUIDE_HAIL, GUIDE_LIGHTNING, GUIDE_INSURER]),
    (GUIDE_WIND, [GUIDE_HAIL, GUIDE_DATE, GUIDE_NOAA]),
    (GUIDE_HAIL, [GUIDE_DATE, GUIDE_INSURER, GUIDE_WIND]),
    (GUIDE_LIGHTNING, [GUIDE_INSURER, GUIDE_DATE, GUIDE_NOAA]),
    (GUIDE_INSURER, [GUIDE_CHECKLIST, GUIDE_COST, GUIDE_HAIL]),
    (GUIDE_COST, [GUIDE_CHECKLIST, CERTIFIED, GUIDE_INSURER]),
    (GUIDE_CHECKLIST, [GUIDE_INSURER, GUIDE_COST, GUIDE_HAIL])]}
