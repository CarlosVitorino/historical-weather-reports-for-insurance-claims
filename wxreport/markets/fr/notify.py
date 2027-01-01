"""« Prévenez-moi » : one email when Météo-France has published the day a visitor asked about.

A day's measurements come out the next morning, which is after most people look: on the day of the storm. The free check
then offers to write to them (form()). The request is a row of `alerts` in app.db (store.py), and its life is:

    waiting → sending → sent       the day is out: the free verdict and a link to it were emailed
                      → nodata     four days later there is still no station with that day: the email says so
                      → waiting    the email could not be sent: tried again next round, MAX_TRIES times, then failed
            → cancelled            the visitor asked us to delete it: the email and the address are erased

send_due() runs after every round of the storm sync (wind.start), so nobody has to start it. /admin#alerts shows every
request. One request is one email: it is not a newsletter, and the address is not used for anything else. Finished
requests are erased after 90 days (housekeeping.ALERT_DAYS), as the privacy page says.
"""
import logging
from datetime import date, datetime, timedelta
from html import escape
from urllib.parse import urlencode

from ... import mailer
from ...mailer import esc
from ...snapshot import SourceUnavailable
from . import EN_PREFIX, PREFIX, checkdata, link, tr
from . import check as fr_check
from .wind import PARIS

log = logging.getLogger("wxreport.markets.fr.notify")
DAYS_BACK = 3            # a day this recent can still be missing from the files; older ones are never offered
GIVE_UP_DAYS = 4
MAX_TRIES = 5
MAX_WAITING = 5          # open requests per email address
SIGNUP = {"fr": f"{PREFIX}/verifier/prevenir", "en": f"{EN_PREFIX}/check/notify"}
LINK = f"{PREFIX}/alerte"


def today() -> date:
    return datetime.now(PARIS).date()


def offered(day: date) -> bool:
    return 0 <= (today() - day).days <= DAYS_BACK


def day_text(day: date, lang: str) -> str:
    return fr_check.day_long(day, lang)


def when_text(day: date, lang: str) -> str:
    """When the day should be out: the morning after it, Paris time."""
    t = tr(lang)
    if day >= today():
        return t("demain matin, en général vers 8 ou 9 h", "tomorrow morning, usually around 8 or 9 am")
    return t("dans la journée, en général vers 8 ou 9 h", "later today, usually around 8 or 9 am")


def form(lang: str, place: dict, error: str = "", email: str = "") -> str:
    """The email field under "not published yet". place: address, date, lat, lon, dep, type."""
    t = tr(lang)
    hidden = "".join(f'<input type="hidden" name="{k}" value="{escape(str(v), quote=True)}">'
                     for k, v in place.items() if v not in (None, ""))
    err = f'<p class="err" role="alert">{escape(error)}</p>' if error else ""
    day = day_text(date.fromisoformat(place["date"]), lang)
    return f"""<section class="qcbox qc-page na" aria-labelledby="na-h"><b id="na-h">{t("Recevoir la réponse par e-mail", "Get the answer by email")}</b>
<p>{t(f"Dès que Météo-France publie les mesures du {day}, nous vérifions votre adresse et nous vous écrivons le résultat, gratuitement.",
      f"As soon as Météo-France publishes the measurements for {day}, we check your address and email you the result, free.")}</p>{err}
<form class="na-form" method="post" action="{SIGNUP["en" if lang == "en" else "fr"]}" data-notify>{hidden}
<label>{t("Votre e-mail", "Your email")}<input type="email" name="email" required autocomplete="email" inputmode="email"
 value="{escape(email, quote=True)}" placeholder="{t("vous@exemple.fr", "you@example.com")}"></label>
<label class="na-hp" aria-hidden="true">Site<input name="website" tabindex="-1" autocomplete="off"></label>
<button class="btn btn-amber" type="submit">{t("Me prévenir", "Email me")}</button></form>
<p class="fine">{t(f'Un seul e-mail, pour cette adresse et cette date. Pas de newsletter. <a href="{PREFIX}/confidentialite">Confidentialité</a>',
                   f'One email, for this address and date. No newsletter. <a href="{EN_PREFIX}/privacy">Privacy</a>')}</p></section>"""


def town_form(lang: str, town, day: date) -> str:
    """The email field on a storm page: the gusts near this town (storms.Commune), once that day is published."""
    t = tr(lang)
    place = {"address": town.label, "date": day.isoformat(), "lat": f"{town.lat:.6f}", "lon": f"{town.lon:.6f}",
             "dep": town.dep, "type": "tempete"}
    hidden = "".join(f'<input type="hidden" name="{k}" value="{escape(v, quote=True)}">' for k, v in place.items())
    return f"""<form class="na-form" method="post" action="{SIGNUP["en" if lang == "en" else "fr"]}" data-town-notify>{hidden}
<label><span class="sr-vh">{t("Votre e-mail", "Your email")}</span><input type="email" name="email" required autocomplete="email" inputmode="email"
 placeholder="{t("Votre e-mail", "Your email")}"></label>
<label class="na-hp" aria-hidden="true">Site<input name="website" tabindex="-1" autocomplete="off"></label>
<button class="btn btn-amber" type="submit">{t("Recevoir le résultat", "Email me the result")}</button></form>
<p class="fine">{t(f'Un seul e-mail, gratuit. Pas de newsletter. <a href="{PREFIX}/confidentialite">Confidentialité</a>',
                   f'One email, free. No newsletter. <a href="{EN_PREFIX}/privacy">Privacy</a>')}</p>"""


def town_of(a: dict):
    """The town whose storm page the request was made on, or None for a street address."""
    from . import places
    return places.labelled(a["address"], a["lat"], a["lon"])


def done_page(lang: str, a: dict) -> str:
    """After signing up: what will happen and when."""
    t = tr(lang)
    day = date.fromisoformat(a["day"])
    return f"""<div class="panel"><p><b>{escape(a["address"])}</b><br>{escape(day_text(day, lang))}</p>
<p>{t(f"Nous écrirons à <b>{escape(a['email'])}</b> dès que les mesures sont publiées : {when_text(day, lang)}.",
      f"We will write to <b>{escape(a['email'])}</b> as soon as the measurements are out: {when_text(day, lang)}.")}</p>
<p>{t("En attendant : photographiez les dégâts, et déclarez-les à votre assureur dans le délai de votre contrat "
      "(au moins 5 jours ouvrés). Vous pourrez joindre le relevé ensuite.",
      "Meanwhile: take photos of the damage, and report it to your insurer within your policy's deadline (at least 5 "
      "working days). You can send the report afterwards.")}</p>
<p class="fine"><a href="{LINK}/{a["token"]}/stop">{t("Annuler et supprimer mon e-mail", "Cancel and delete my email")}</a></p></div>"""


def target(a: dict) -> str:
    """The free check the email's button opens. Campaign tags tell /admin and Umami that it came from this email."""
    town = town_of(a)
    if town:       # asked on the town's storm page: back to it, on that day
        return link(town.path, a["lang"]) + "?" + urlencode({"jour": a["day"], "utm_source": "alerte", "utm_medium": "email"})
    q = {"address": a["address"], "date": a["day"], "lat": f"{a['lat']:.6f}", "lon": f"{a['lon']:.6f}",
         "dep": a["dep"] or "", "type": a["kind"] or "", "utm_source": "alerte", "utm_medium": "email"}
    return fr_check.path(a["lang"]) + "?" + urlencode({k: v for k, v in q.items() if v})


def message(a: dict, base: str, r=None) -> dict:
    """The email. r: the free check's answer, None when no measurement ever came."""
    lang = a["lang"]
    t = tr(lang)
    day = day_text(date.fromisoformat(a["day"]), lang)
    link, stop = f"{base}{LINK}/{a['token']}", f"{base}{LINK}/{a['token']}/stop"
    if r is None:
        subject = t(f"Pas de mesure Météo-France pour le {day}", f"No Météo-France measurement for {day}")
        head = t("Aucune station proche n'a publié de mesure pour cette date.",
                 "No nearby station has published a measurement for that date.")
        more = t("Une station a pu être à l'arrêt ce jour-là. Vous pouvez essayer la veille ou le lendemain.",
                 "A station may have been down that day. You can try the day before or after.")
        button = t("Vérifier une autre date", "Check another date")
    else:
        subject = t(f"Votre adresse, le {day} : les mesures sont publiées", f"Your address on {day}: the measurements are out")
        head = r.title
        more = " ".join(x for x in (r.text, r.claim) if x)
        button = t("Voir le résultat", "See the result")
        town = town_of(a)
        if town:
            subject = t(f"{town.name}, le {day} : les rafales sont publiées", f"{town.name}, {day}: the gusts are out")
            button = t("Voir les rafales mesurées", "See the gusts measured")
    why = t("Vous recevez cet e-mail parce que vous l'avez demandé sur weatherevidence.com. C'est le seul que nous "
            "enverrons pour cette demande.", "You get this email because you asked for it on weatherevidence.com. It is "
            "the only one we send for this request.")
    src = t("D'après les données publiques de Météo-France. Ce n'est pas un certificat délivré par Météo-France.",
            "From Météo-France's public data. This is not a certificate issued by Météo-France.")
    drop = t("Supprimer mon e-mail et cette adresse", "Delete my email and this address")
    html = f"""<p><b>{esc(a['address'])}</b><br>{esc(day)}</p>
<p style="font-size:17px"><b>{esc(head)}</b></p>{f"<p>{esc(more)}</p>" if more else ""}
<p><a href="{link}" style="display:inline-block;background:#f2a33a;color:#0b1a2e;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:600">{button}</a></p>
<p style="color:#5b6675;font-size:13px">{src}</p>
<p style="color:#5b6675;font-size:13px">{why} <a href="{stop}">{drop}</a>.</p>"""
    text = f"{a['address']}\n{day}\n\n{head}\n{more}\n\n{button}: {link}\n\n{src}\n\n{why}\n{drop}: {stop}\n"
    return {"to": [a["email"]], "subject": subject, "html": html, "text": text}


def send_one(cfg, store, db, a: dict) -> str:
    """Answer one request if its day is out. Returns its status afterwards."""
    day = date.fromisoformat(a["day"])
    age = (today() - day).days
    if age < 1:
        return "waiting"
    try:
        sds = checkdata.stations(a["lat"], a["lon"], a["dep"], day)
    except SourceUnavailable:
        sds = None
    if (sds is None or not checkdata.complete(sds, day)) and age < GIVE_UP_DAYS:
        return "waiting"
    r = fr_check.result(db, a["lat"], a["lon"], day, a["address"], a["dep"], a["kind"] or "", a["lang"],
                        today=today(), sds=sds) if sds else None
    if r is not None and r.level == "none":
        r = None
    if not store.claim_alert(a["id"]):     # another thread has it, or it was cancelled meanwhile
        return "sending"
    ok, info = mailer.send_notice(cfg, message(a, cfg.base_url, r), key=f"alert-{a['id']}")
    tries = a["tries"] + 1
    status = ("sent" if r else "nodata") if ok else "failed" if tries >= MAX_TRIES else "waiting"
    store.finish_alert(a["id"], status, tries=tries, level=r.level if r else "none", error=None if ok else info[:300])
    store.log("alert_email_sent" if ok else "alert_email_failed", a["visitor"], market="fr", level=r.level if r else "none")
    return status


def send_due(cfg, store, db) -> int:
    """Every waiting request whose day is over. One that fails is logged and never stops the others."""
    sent = 0
    for a in store.due_alerts((today() - timedelta(days=1)).isoformat()):
        try:
            sent += send_one(cfg, store, db, a) in ("sent", "nodata")
        except Exception:  # noqa: BLE001
            log.exception("alert %s failed", a["id"])
    if sent:
        log.info("alerts: %d emails sent", sent)
    return sent


