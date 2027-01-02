"""What is happening now on the US storm pages: the NWS alerts in force for the city (already collected by wxwarnings,
every US_REFRESH) and the last storm reported near it. The block itself: wxreport/nowblock.py."""
import csv
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from ... import warnings_page
from ...geo import distance_mi
from ...components import WORDS
from ...components.now import Past, Place, Warn, card, fresh, merge, when
from .check import US_PATH, us_form
from .storms import HAIL_MIN_IN, WIND_MIN_MPH, City

ZONES_CSV = Path(__file__).resolve().parents[2] / "data" / "us_city_zones.csv"     # scripts/make_us_city_zones.py
STORMY = ("storm", "wind")      # alerts a storm report follows
SAFETY = '<a href="https://www.weather.gov/safety/" rel="noopener">weather.gov/safety</a>'

# What to do, from weather.gov/safety (read 2027-01-01).
ADVICE = {
    "tornado": ("Go to a basement or an inside room on the lowest floor", "Stay away from windows",
                "Leave a mobile home or a shed for a sturdy building", "Take your pets if time allows"),
    "storm": ("Go inside a sturdy building", "Stay away from windows", "Do not shelter under a tree"),
    "wind": ("Stay inside and close all windows", "Keep away from trees and power lines", "Treat a fallen power line as live"),
    "flood": ("Get to higher ground if your area floods", "Never walk or drive through flood water",
              "Keep out of a flooded basement", "If told to evacuate, leave at once"),
    "snow": ("Travel only if you must, and slow down", "In the car: blankets, water and food", "Never run a generator indoors")}
ADVICE["rain"] = ADVICE["coastal"] = ADVICE["flood"]


@lru_cache(maxsize=1)
def city_zones() -> dict[str, set[str]]:
    with ZONES_CSV.open() as f:
        return {r["geoid"]: {z for z in (r["county"], r["zone"]) if z} for r in csv.DictReader(f)}


def _inside(lat: float, lon: float, ring: list) -> bool:
    hit = False
    for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
        if (a > lat) != (c > lat) and lon < (d - b) * (lat - a) / (c - a) + b:
            hit = not hit
    return hit


def covers(r: dict, city: City) -> bool:
    """Is the alert for this city? Its county or forecast zone is named and, when the NWS drew the alert's outline
    (tornado, thunderstorm, flash flood), the outline holds the city or comes within its radius."""
    if not set(r["zones"]) & city_zones().get(city.geoid, set()):
        return False
    ring = r.get("shape")
    if not ring or _inside(city.lat, city.lon, ring):
        return True
    steps = [i / 20 for i in range(20)]     # points along each side: a side can cross the radius with both ends outside
    return any(distance_mi(city.lat, city.lon, a + (c - a) * k, b + (d - b) * k) <= city.radius_mi
               for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]) for k in steps)


def _warn(r: dict, now: datetime) -> Warn:
    facts = []
    if r.get("gust"):
        facts.append(("Expected gusts", f"up to {r['gust']} mph"))
    if r.get("hail"):
        facts.append(("Expected hail", f"up to {r['hail']} in"))
    advice = ADVICE.get("tornado" if "Tornado" in r["title"] else r["haz"], ())
    # A Watch says it may come, not that it is here: never the title over a Warning, and no "take shelter now".
    return Warn(r["title"], r["haz"], min(r["level"], 2) if r["title"].endswith("Watch") else r["level"], r["title"], r["title"], when(r["onset"]) or now, when(r["ends"]), r["text"], r["url"],
                tuple(facts), advice)


def _storm(d: dict) -> tuple[str, tuple]:
    """A storm day in the block's words: its title and facts."""
    facts = []
    hail, wind = (d["max_hail"] or 0) >= HAIL_MIN_IN, (d["max_wind"] or 0) >= WIND_MIN_MPH
    if hail:
        facts.append(("Largest hail", f"{d['max_hail']:.2f} in"))
    if wind:
        facts.append(("Strongest wind", f"{d['max_wind']:.0f} mph"))
    if d["n_tornado"]:
        facts.append(("Tornado reports", str(d["n_tornado"])))
    title = "Tornado" if d["n_tornado"] else "Hail storm" if hail else "Wind storm"
    return title, tuple(facts[:2]) or (("Storm reports", str(d["n"])),)


def now_card(state: dict, price: str, now: datetime, city: City, days: list[dict], state_page: bool = False,
             picked: date | None = None, asked: bool = False) -> str:
    """The block for a city, or for its whole state (state_page; city and days: the one hit last)."""
    tz = ZoneInfo(city.tz)
    today = now.astimezone(tz).date()
    us = state.get("us") or {}
    checked = fresh(us.get("checked"), now)

    def here(rows):
        return [r for r in rows if r["region"] == city.state and (state_page or covers(r, city))]

    def clock(x: datetime) -> str:
        p = x.astimezone(tz)
        return f"{p.hour % 12 or 12}:{p:%M} {'AM' if p.hour < 12 else 'PM'} {p:%Z}"
    active = here(us.get("active", [])) if checked else []
    more = ""
    if state_page:
        active = sorted(merge(active, lambda r: (r["title"],), now), key=lambda r: (-r["level"], r["onset"] or ""))[:5]
        more = (f'<p class="st-more"><a href="{warnings_page.region_path("en", "us", city.state)}">Every warning in '
                f'{city.state_name}, by area</a></p>') if active else ""

    past = None
    last = days[0] if days else None
    over = next((r for r in sorted(here(us.get("ended", [])), key=lambda r: r["ends"], reverse=True)
                 if r["title"].endswith("Warning") and r["haz"] in STORMY), None) if checked and not state_page else None
    over_day = when(over["ends"]).astimezone(tz).date() if over else None
    if over and (today - over_day).days <= 1 and (not last or over_day > last["day"]):
        facts = [(f[0].replace("Expected", "Warned"), f[1]) for f in _warn(over, now).facts]
        past = Past(over["title"], over_day, tuple(facts), WORDS("en")("now.over", b=clock(when(over["ends"]))), over_day < today)
    elif last:
        title, facts = _storm(last)
        past = Past(f"{title} near {city.name}", last["day"], facts, "", last["day"] < today)

    def hook(d: date | None, ready: bool):
        photos = "Take photos before you repair, and tell your insurer promptly. "
        text = (photos + "The weather report for that day at your address is ready." if d and ready else
                photos + "The weather report for today at your address will be ready tomorrow." if d else
                "See whether hail, wind or a storm reached your address, on any date.")
        return text, US_PATH + (f"?date={d.isoformat()}" if d and d < today else ""), f"Free check. PDF report: {price}."

    return card(Place(
        "en", city.tz, (f"Parts of {city.state_name}" if active else city.state_name) if state_page else city.label, clock, lambda d: f"{d:%B} {d.day}", "Full text from the National Weather Service",
        warnings_page.region_path("en", "us", city.state), "National Weather Service, checked {t}", "Read the official alert", hook, us_form,
        official=("weather.gov", f"https://forecast.weather.gov/MapClick.php?lat={city.lat:.4f}&lon={city.lon:.4f}"),
        advise=not state_page, advice_src=f"Based on {SAFETY}", more=more, checked=checked, warns=[_warn(r, now) for r in active], past=past,
        picked=picked, asked=asked), now)
