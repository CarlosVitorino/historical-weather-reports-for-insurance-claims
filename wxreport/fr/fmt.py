"""French number, date and time formatting for the report (Paris time, decimal commas)."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

from . import TZ, meteofrance as mf

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
PARIS = ZoneInfo(TZ)


def num(v: float | None, digits: int = 1, missing: str = "—") -> str:
    if v is None:
        return missing
    return f"{v:.{digits}f}".replace(".", ",")


def kmh(ms: float | None) -> int | None:
    return None if ms is None else int(round(ms * 3.6))


def kmh_s(ms: float | None, missing: str = "—") -> str:
    v = kmh(ms)
    return missing if v is None else f"{v} km/h"


def day_fr(d: date, weekday: bool = False) -> str:
    n = "1er" if d.day == 1 else str(d.day)
    s = f"{n} {MOIS[d.month - 1]} {d.year}"
    return f"{JOURS[d.weekday()]} {s}" if weekday else s


def hm(t: datetime | None, end: bool = False) -> str:
    """Paris time, 'HHhMM'. end=True for the end of an hour or a period: midnight is then 24h00."""
    if t is None:
        return "—"
    lt = t.astimezone(PARIS)
    if end and lt.hour == 0 and lt.minute == 0:
        return "24h00"
    return f"{lt.hour:02d}h{lt.minute:02d}"


def offset(t: datetime) -> str:
    o = t.astimezone(PARIS).utcoffset()
    return f"UTC+{int(o.total_seconds() // 3600)}"


def direction(deg: float | None) -> str:
    if deg is None:
        return "—"
    return f"{mf.compass_fr(deg)} ({int(round(deg))}°)"


def station_label(name: str) -> str:
    """A station's name as a reader expects it: Météo-France's file names are upper case and abbreviated
    ("PTE DU RAZ", "ST-SEGAL S A", "LANDIVISIAU_DOUBLE"). The annex keeps the name as published."""
    import re
    s = name.replace("_", " ").title()
    s = re.sub(r"\b(Du|De|Des|La|Le|Les|Sur|En|Aux?)\b", lambda m: m[1].lower(), s)
    s = re.sub(r"^Pte\b\.?", "Pointe", s)
    s = re.sub(r"\bSte([- ])", r"Sainte\1", re.sub(r"\bSt([- ])", r"Saint\1", s))
    s = re.sub(r"\s+(S ?A|Sa|Sapc)$", "", s)
    s = re.sub(r"\s+Double$", " (2e capteur)", s)
    return s[:1].upper() + s[1:]


def plural(n: int, one: str, many: str | None = None) -> str:
    """'1 station', '3 stations': the count with the word in the right number."""
    return f"{n} {one if abs(n) < 2 else (many or one + 's')}"
