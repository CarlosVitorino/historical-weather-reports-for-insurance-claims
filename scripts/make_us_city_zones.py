"""Each storm-page city's NWS zones (county, public forecast zone), from api.weather.gov/points → wxreport/data/us_city_zones.csv.

Used to show a city the warnings issued for it (markets/us/live.py). Run again when a city is added or the NWS redraws
its zones:  .venv/bin/python scripts/make_us_city_zones.py"""
import csv
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wxreport.markets.us.storms import CITIES  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "wxreport/data/us_city_zones.csv"


def one(c, west=0.0):
    for wait in (1, 4, 10):
        try:
            r = requests.get(f"https://api.weather.gov/points/{c.lat:.4f},{c.lon - west:.4f}", timeout=30,
                             headers={"User-Agent": "storm-pages zone list", "Accept": "application/geo+json"})
            if r.ok:
                p = r.json()["properties"]
                if not p.get("county") and west < 0.1:       # a centre just off the coast (Miami Beach): look inland
                    return one(c, west + 0.02)
                return c.geoid, *((p.get(k) or "").rsplit("/", 1)[-1] for k in ("county", "forecastZone"))
        except (requests.RequestException, ValueError, KeyError):
            pass
        time.sleep(wait)
    return c.geoid, "", ""


if __name__ == "__main__":
    with ThreadPoolExecutor(8) as pool:
        rows = sorted(pool.map(one, CITIES.values()))
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(("geoid", "county", "zone"))
        w.writerows(rows)
    print(len(rows), "cities,", sum(1 for r in rows if not r[1]), "without a zone")
