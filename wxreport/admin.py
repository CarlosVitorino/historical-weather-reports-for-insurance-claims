"""The /admin page: who came, how far they got, what sold, and every order's state."""
from datetime import datetime
from html import escape

from . import BRAND
from .config import Settings
from .brand import FAVICON, mark_svg
from .site import FONT_FACES
from .store import FUNNEL, Store

CSS = """
:root{--ink:#1b2430;--muted:#5b6675;--rule:#e1e6ec;--accent:#1f4e79;--bg:#f7f9fb;--bad:#a33a2b;--good:#1e6b3a}
*{box-sizing:border-box}body{font:14px/1.5 Geist,system-ui,-apple-system,Segoe UI,sans-serif;color:var(--ink);
background:var(--bg);margin:0}main{max-width:72rem;margin:0 auto;padding:1.5rem 1rem 4rem}
h1{font-size:1.4rem;margin:0}h2{font-size:1.05rem;margin:2rem 0 .6rem}header{display:flex;flex-wrap:wrap;
gap:1rem;align-items:baseline;justify-content:space-between}nav a{margin-left:.6rem;color:var(--accent)}
nav a.on{font-weight:700;text-decoration:none;color:var(--ink)}
.kpis{display:grid;grid-template-columns:repeat(auto-fill,minmax(10.5rem,1fr));gap:.75rem;margin-top:1rem}
.kpi{background:#fff;border:1px solid var(--rule);border-radius:8px;padding:.8rem 1rem}
.kpi b{display:block;font-size:1.5rem;font-variant-numeric:tabular-nums}.kpi span{color:var(--muted);font-size:.85rem}
.wrap{overflow-x:auto;background:#fff;border:1px solid var(--rule);border-radius:8px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:.45rem .7rem;border-bottom:1px solid var(--rule);vertical-align:top;white-space:nowrap}
th{background:#eef2f6;font-weight:600}td.wrapok{white-space:normal;min-width:14rem}
.bar{height:.5rem;background:var(--accent);border-radius:3px;display:inline-block;vertical-align:middle}
.s-ready{color:var(--good);font-weight:600}.s-failed{color:var(--bad);font-weight:600}.muted{color:var(--muted)}
form.inline{display:inline}button{font:inherit;font-size:.8rem;padding:.15rem .5rem;cursor:pointer}
.dot{display:inline-block;width:.7rem;height:.7rem;border-radius:50%;margin-right:.4rem;vertical-align:-1px}
.c-red{background:#c0392b}.c-yellow{background:#f2a93b}.c-green{background:#1f7a4d}.c-grey{background:#9aa5b1}
.warn{background:#fdf0e6;border:1px solid #f0c9a4;padding:.6rem .9rem;border-radius:6px;margin-top:1rem}
"""


# The colour of the free check's verdict, as the visitor saw it (check.result_page: vr-storm / vr-wind / vr-calm).
COLOURS = [("red", "Red · yes, a storm"), ("yellow", "Yellow · something happened"),
           ("green", "Green · nothing happened"), ("grey", "Grey · no data")]


def _colour(level: str) -> tuple[str, str]:
    base = (level or "").split(" ")[0]
    return COLOURS[{"storm": 0, "wind": 1, "calm": 2}.get(base, 3)]


def _money(cents) -> str:
    return f"${(cents or 0) / 100:,.2f}"


def _revenue(by_currency: dict[str, int]) -> str:
    sym = {"USD": "$", "EUR": "€"}
    return " + ".join(f"{sym.get(c, c + ' ')}{v / 100:,.2f}" for c, v in sorted(by_currency.items())) or ""


def _pct(a, b) -> str:
    return f"{100 * a / b:.0f}%" if b else "—"


def _ts(s: str | None) -> str:
    if not s:
        return ""
    return datetime.fromisoformat(s).strftime("%Y-%m-%d %H:%M")


ALERT_STATUS = {"waiting": "waiting for the data", "sending": "sending", "sent": "sent", "nodata": "sent: no data",
                "failed": "failed", "cancelled": "deleted by the visitor"}


def _alerts(rows: list[dict]) -> str:
    """"Email me when my day is published" (France): each request from sign-up to sale."""
    n = lambda f: sum(1 for r in rows if f(r))  # noqa: E731
    sent = n(lambda r: r["status"] in ("sent", "nodata"))
    opened, ordered = n(lambda r: r["opened_at"]), n(lambda r: r["order"])
    paid = n(lambda r: r["order"] and r["order"]["paid_at"])
    kpis = [("Signed up", len(rows)), ("Waiting", n(lambda r: r["status"] in ("waiting", "sending"))),
            ("Emails sent", sent), ("Clicked the email", f"{opened} ({_pct(opened, sent)})"),
            ("Started an order", ordered), ("Paid", paid), ("Failed", n(lambda r: r["status"] == "failed"))]
    kpi = "".join(f'<div class="kpi"><b>{v}</b><span>{k}</span></div>' for k, v in kpis)
    out = ""
    for r in rows:
        post = lambda what, label: (f'<form class="inline" method="post" action="/admin/alerts/{r["id"]}/{what}">'  # noqa: E731
                                    f'<button>{label}</button></form>')
        act = (post("retry", "Try again") if r["status"] == "failed" else "") + (
            post("delete", "Delete") if r["status"] != "cancelled" else "")
        err = f'<br><span class="muted">{escape(r["error"][:160])}</span>' if r["error"] else ""
        cls = {"sent": "s-ready", "failed": "s-failed"}.get(r["status"], "")
        where = f'{r["lat"]:.4f}, {r["lon"]:.4f} · dép. {r["dep"] or "?"}' if r["lat"] is not None else ""
        o = r["order"]
        order = (f'{"paid" if o["paid_at"] else o["status"]}<br><span class="muted">{o["id"]}</span>' if o else "")
        out += (f'<tr><td>{_ts(r["created_at"])}</td><td class="{cls}">{ALERT_STATUS.get(r["status"], r["status"])}{err}</td>'
                f'<td>{escape(r["email"])}<br><span class="muted">{escape(r["market"])}/{escape(r["lang"])}</span></td>'
                f'<td class="wrapok">{escape(r["address"])}<br><span class="muted">{where}</span></td><td>{r["day"]}'
                f'<br><span class="muted">{escape(r["kind"] or "")}</span></td><td>{r["tries"] or ""}</td>'
                f'<td>{_ts(r["done_at"])}</td><td>{escape(r["level"] or "")}</td><td>{_ts(r["opened_at"])}</td>'
                f'<td>{order}</td><td>{act}</td></tr>')
    out = out or '<tr><td colspan="11" class="muted">No requests yet.</td></tr>'
    return f"""<h2 id="alerts">Email me when my day is published (France)</h2><div class="kpis" style="margin:0 0 .75rem">{kpi}</div>
<div class="wrap"><table><tr><th>Asked (UTC)</th><th>Status</th><th>Email</th><th>Location</th><th>Date of loss</th>
<th>Tries</th><th>Done (UTC)</th><th>Answer sent</th><th>Clicked</th><th>Order</th><th></th></tr>{out}</table></div>
<p class="muted">Sent by the server on its own: it looks every 20 minutes, and Météo-France publishes a day the next morning.
Requests are erased after 90 days. Order: the latest one placed with the same email after asking.</p>"""


def render_admin(cfg: Settings, store: Store, days: int) -> str:
    st = store.stats(days or None)
    c = st["counts"]
    n = lambda k: c.get(k, (0, 0))[0]  # noqa: E731
    label = {1: "last 24 hours", 7: "last 7 days", 30: "last 30 days", 90: "last 90 days", 0: "all time"}[days]
    nav = "".join(f'<a href="/admin?days={d}" class="{"on" if d == days else ""}">{t}</a>'
                  for d, t in ((1, "24h"), (7, "7d"), (30, "30d"), (90, "90d"), (0, "All")))
    warn = []
    if cfg.fake_payments:
        warn.append("ENVIRONMENT=development: creem is skipped and every order is marked paid at checkout")
    elif not cfg.checkout_ready("us"):
        warn.append("creem is not configured (CREEM_API_KEY, CREEM_PRODUCT_ID, CREEM_WEBHOOK_SECRET)")
    if not (cfg.legal_owner and cfg.legal_address):
        warn.append("LEGAL_OWNER or LEGAL_ADDRESS is not set: /terms, /privacy, /refunds and /imprint say Draft, and "
                    "creem's review rejects that")
    if not cfg.email_ready:
        warn.append("Resend is not configured (RESEND_API_KEY, RESEND_FROM): reports are not emailed")
    warn_html = "".join(f'<div class="warn">{escape(w)}</div>' for w in warn)

    kpis = [("Unique visitors", st["visitors"]), ("Page views", n("page_view")),
            ("Addresses checked", n("form_submit")), ("Went to payment", n("checkout_click")),
            ("Paid orders", st["paid_orders"]), ("Revenue", _money(st["revenue_cents"])),
            ("Visitor → paid", _pct(st["paid_orders"], st["visitors"])), ("Downloads", n("download")),
            ("Reports failed", n("report_failed")), ("Refunds", st["refunds"])]
    kpi_html = "".join(f'<div class="kpi"><b>{v}</b><span>{escape(k)}</span></div>' for k, v in kpis)

    # funnel: unique visitors at each step (orders for paid)
    steps = []
    for kind, text in FUNNEL:
        v = c.get(kind, (0, 0))[1] if kind != "paid" else st["paid_orders"]
        steps.append((text, v))
    top = steps[0][1] or 1
    funnel = "".join(
        f"<tr><td>{escape(t)}</td><td>{v}</td><td>{_pct(v, steps[i - 1][1]) if i else ''}</td>"
        f'<td><span class="bar" style="width:{max(2, 240 * v // top)}px"></span></td></tr>'
        for i, (t, v) in enumerate(steps))

    daily = "".join(
        f"<tr><td>{d['day']}</td><td>{d['visitors']}</td><td>{d['views']}</td><td>{d['submits']}</td>"
        f"<td>{d['clicks']}</td><td>{d['paid']}</td><td>{_money(d['revenue_cents'])}</td><td>{d['downloads']}</td></tr>"
        for d in st["daily"]) or '<tr><td colspan="8" class="muted">No activity yet.</td></tr>'
    refs = "".join(f"<tr><td>{escape(str(r['src']))}</td><td>{r['visitors']}</td><td>{r['views']}</td></tr>"
                   for r in st["referrers"]) or '<tr><td colspan="3" class="muted">No visits yet.</td></tr>'
    camps = "".join(
        f"<tr><td>{escape(str(r['src']))}</td><td>{escape(r['campaign'])}</td><td>{escape(r['term'])}</td>"
        f"<td>{r['visitors']}</td><td>{r['orders']}</td><td>{r['paid']}</td>"
        f"<td>{_pct(r['paid'], r['visitors'])}</td><td>{_revenue(r['revenue'])}</td></tr>"
        for r in st["campaigns"]) or '<tr><td colspan="8" class="muted">No tagged visits yet (utm_source).</td></tr>'
    pages = "".join(f"<tr><td>{escape(str(r['path']))}</td><td>{r['visitors']}</td><td>{r['views']}</td></tr>"
                    for r in st["pages"]) or '<tr><td colspan="3" class="muted">No visits yet.</td></tr>'
    checks = "".join(
        f"<tr><td><span class=\"dot c-{_colour(r['level'])[0]}\"></span>{_colour(r['level'])[1]}</td>"
        f"<td>{escape(str(r['market']).upper())}</td><td>{escape(str(r['level']))}</td><td>{r['visitors']}</td>"
        f"<td>{r['opened']} <span class=\"muted\">{_pct(r['opened'], r['visitors'])}</span></td>"
        f"<td>{r['ordered']}</td><td>{r['paid']}</td></tr>"
        for r in sorted(st.get("checks", []), key=lambda r: (COLOURS.index(_colour(r["level"])), r["market"])))
    checks = checks or '<tr><td colspan="7" class="muted">No free checks yet.</td></tr>'
    errs = "".join(f"<tr><td>{escape(str(r['reason']))}</td><td>{r['n']}</td></tr>"
                   for r in st["form_errors"]) or '<tr><td colspan="2" class="muted">None.</td></tr>'

    rows = []
    for o in store.orders(200):
        if o["status"] == "draft":
            continue
        act = ""
        if o["status"] == "failed":
            act = f'<form class="inline" method="post" action="/admin/orders/{o["id"]}/retry"><button>Retry</button></form>'
        if o["status"] == "ready":
            act = (f'<a href="/admin/orders/{o["id"]}/report.pdf">PDF</a> '
                   f'<form class="inline" method="post" action="/admin/orders/{o["id"]}/resend"><button>Re-send email</button></form>')
        err = f'<br><span class="muted">{escape((o["error"] or "").splitlines()[0][:160])}</span>' if o["error"] else ""
        rows.append(
            f"<tr><td>{_ts(o['created_at'])}</td><td class=\"s-{o['status']}\">{o['status']}{err}</td>"
            f"<td class=\"wrapok\">{escape(o['matched_address'] or o['address'])}"
            f"<br><span class=\"muted\">{escape(o['county'] or '')}</span></td><td>{o['loss_date']}{' ' + o['event_time'] if o.get('event_time') else ''}"
            f"<br><span class=\"muted\">{escape(o.get('report_type') or 'property')}</span></td>"
            f"<td>{escape(o['email'])}</td><td>{_money(o['amount_cents']) if o['amount_cents'] else ''}</td>"
            f"<td>{o['report_id'] or ''}</td><td>{o['email_status'] or ''}</td><td>{act}</td></tr>")
    orders = "".join(rows) or '<tr><td colspan="9" class="muted">No orders yet.</td></tr>'
    by_status = ", ".join(f"{k}: {v}" for k, v in sorted(st["orders_by_status"].items()) if k != "draft") or "none"

    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Admin · {BRAND}</title><link rel="icon" href="{FAVICON}"><style>{FONT_FACES}{CSS}</style></head><body><main>
<header><h1 style="display:flex;align-items:center;gap:10px">{mark_svg(26)}Sales and traffic <span class="muted" style="font-weight:400">· {label}</span></h1><nav>{nav}</nav></header>
{warn_html}<div class="kpis">{kpi_html}</div>
<h2>Funnel (unique visitors per step)</h2><div class="wrap"><table><tr><th>Step</th><th>Visitors</th>
<th>From previous</th><th></th></tr>{funnel}</table></div>
<h2>By day (UTC)</h2><div class="wrap"><table><tr><th>Day</th><th>Visitors</th><th>Views</th><th>Address checked</th>
<th>To payment</th><th>Paid</th><th>Revenue</th><th>Downloads</th></tr>{daily}</table></div>
<h2>Where visitors came from</h2><div class="wrap"><table><tr><th>Source (utm_source or referrer)</th><th>Visitors</th>
<th>Views</th></tr>{refs}</table></div>
<h2>Campaigns (first tagged visit, utm_*)</h2><div class="wrap"><table><tr><th>Source</th><th>Campaign</th>
<th>Term</th><th>Visitors</th><th>Orders</th><th>Paid</th><th>Visitor → paid</th><th>Revenue</th></tr>{camps}</table></div>
<p class="muted">Cost per sale = the campaign's spend in Google Ads ÷ Paid. Paid comes from creem's signed webhook.</p>
<h2>Pages viewed</h2><div class="wrap"><table><tr><th>Page</th><th>Visitors</th><th>Views</th></tr>{pages}</table></div>
<h2>Free checks by answer</h2><div class="wrap"><table><tr><th>What the visitor saw</th><th>Market</th><th>Level</th>
<th>Visitors</th><th>Opened the order form</th><th>Ordered</th><th>Paid</th></tr>{checks}</table></div>
<p class="muted">Why people stop (the one-tap question under the answer) and who left while it loaded are in Umami:
events check_why and check_left_waiting.</p>
<h2>Why order forms were rejected</h2><div class="wrap"><table><tr><th>Reason</th><th>Count</th></tr>{errs}</table></div>
{_alerts(store.alerts(days or None))}
<h2 id="orders">Orders <span class="muted" style="font-weight:400;font-size:.9rem">({escape(by_status)})</span></h2>
<div class="wrap"><table><tr><th>Created (UTC)</th><th>Status</th><th>Location</th><th>Loss date</th><th>Email</th>
<th>Paid</th><th>Report ID</th><th>Email</th><th></th></tr>{orders}</table></div>
<p class="muted">Visitors are counted by an anonymous first-party cookie; no IP addresses are stored.</p>
{NO_STATS}
</main></body></html>"""


# The owner's own visits, left out of both counts: Umami's tracker sends nothing when localStorage has
# umami.disabled, and log_view() skips a browser with the nostats cookie. Per browser and device; works on any
# network, because it is this browser that is marked, not an address.
NO_STATS = """<h2 id="this-browser">This browser</h2><div class="kpi" style="max-width:34rem">
<p style="margin:0 0 .6rem">Your own visits shouldn't count. Switch this browser off once on each device you use (laptop,
phone): it is then left out of Umami and of the numbers above.</p>
<p style="margin:0 0 .8rem"><b id="ns-state" style="font-size:1rem;display:inline">…</b></p>
<button type="button" id="ns-off">Don't count this browser</button>
<button type="button" id="ns-on">Count it again</button></div>
<script>
(function () {
  var state = document.getElementById("ns-state");
  function show() {
    var off = localStorage.getItem("umami.disabled") === "1" && /(?:^|; )nostats=1/.test(document.cookie);
    state.textContent = off ? "This browser is not counted." : "This browser is counted.";
    state.style.color = off ? "var(--good)" : "var(--muted)";
  }
  document.getElementById("ns-off").onclick = function () {
    localStorage.setItem("umami.disabled", "1");
    document.cookie = "nostats=1; path=/; max-age=" + 5 * 365 * 86400 + "; samesite=lax";
    show();
  };
  document.getElementById("ns-on").onclick = function () {
    localStorage.removeItem("umami.disabled");
    document.cookie = "nostats=; path=/; max-age=0; samesite=lax";
    show();
  };
  show();
})();
</script>"""
