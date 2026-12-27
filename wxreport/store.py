"""Orders and the event log, in one SQLite file. Small, durable, and easy to inspect by hand."""
import json
import secrets
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    token TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    visitor TEXT,
    email TEXT NOT NULL,
    address TEXT NOT NULL,
    loss_date TEXT NOT NULL,
    lat REAL,
    lon REAL,
    matched_address TEXT,
    county TEXT,
    status TEXT NOT NULL,          -- draft | checkout | paid | generating | ready | failed | refunded
    checkout_id TEXT,
    creem_order_id TEXT,
    amount_cents INTEGER,
    currency TEXT,
    paid_at TEXT,
    report_id TEXT,
    pdf_path TEXT,
    ready_at TEXT,
    email_status TEXT,             -- sent | failed | skipped
    error TEXT
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    kind TEXT NOT NULL,            -- page_view | form_submit | form_error | checkout_click | paid | report_ready |
                                   -- report_failed | email_sent | email_failed | download | refund | webhook
    visitor TEXT,
    order_id TEXT,
    detail TEXT
);
CREATE INDEX IF NOT EXISTS events_ts ON events(ts);
CREATE INDEX IF NOT EXISTS events_kind ON events(kind);
CREATE TABLE IF NOT EXISTS webhook_events (id TEXT PRIMARY KEY, received_at TEXT NOT NULL);
"""

FUNNEL = [("page_view", "Visited the site"), ("order_view", "Opened the order page"),
          ("form_submit", "Address and date accepted"),
          ("checkout_click", "Went to payment"), ("paid", "Paid"), ("download", "Downloaded the report")]


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._lock = threading.Lock()
        with self._conn() as c:
            c.executescript(SCHEMA)
            cols = {r[1] for r in c.execute("PRAGMA table_info(orders)")}
            # added after v1: where the report is centred; the kind of report and, for some kinds, the time asked about;
            # the language of the buyer's pages and email (France: fr or en; the report itself stays French)
            # Google Ads click ids from the visit that led to the order, and the buyer's yes/no to reporting the sale
            # to Google Ads (wxreport/adclicks.py)
            # the market the order was placed in (wxreport/markets: "us", "fr"); orders from before the column get it
            # from their report type, which was how the market used to be told apart
            # the last day of a multi-day report (wxreport/multiday; loss_date is then its first day)
            for col in ("site_lat REAL", "site_lon REAL", "report_type TEXT", "event_time TEXT", "lang TEXT",
                        "gclid TEXT", "gbraid TEXT", "wbraid TEXT", "click_at TEXT", "ads_consent INTEGER",
                        "market TEXT", "end_date TEXT"):
                if col.split()[0] not in cols:
                    c.execute(f"ALTER TABLE orders ADD COLUMN {col}")
            c.execute("UPDATE orders SET market = CASE WHEN report_type LIKE 'fr-%' THEN 'fr' ELSE 'us' END "
                      "WHERE market IS NULL")

    @contextmanager
    def _conn(self):
        with self._lock:
            c = sqlite3.connect(self.path)
            c.row_factory = sqlite3.Row
            try:
                yield c
                c.commit()
            finally:
                c.close()

    # -- events ----------------------------------------------------------------------------
    def log(self, kind: str, visitor: str | None = None, order_id: str | None = None, **detail) -> None:
        with self._conn() as c:
            c.execute("INSERT INTO events (ts, kind, visitor, order_id, detail) VALUES (?,?,?,?,?)",
                      (now(), kind, visitor, order_id, json.dumps(detail, sort_keys=True) if detail else None))

    def seen_webhook(self, event_id: str) -> bool:
        """Record a webhook event ID; True if it was already processed (creem may retry deliveries)."""
        with self._conn() as c:
            try:
                c.execute("INSERT INTO webhook_events (id, received_at) VALUES (?,?)", (event_id, now()))
                return False
            except sqlite3.IntegrityError:
                return True

    # -- orders ----------------------------------------------------------------------------
    def create_order(self, market: str, **fields) -> dict:
        """A draft order in a market (wxreport/markets); fields are columns of orders."""
        oid = "ord_" + secrets.token_hex(8)
        row = {"id": oid, "token": secrets.token_urlsafe(24), "created_at": now(), "updated_at": now(),
               "status": "draft", "market": market, **fields}
        with self._conn() as c:
            c.execute(f"INSERT INTO orders ({','.join(row)}) VALUES ({','.join('?' * len(row))})", list(row.values()))
        return row

    def get(self, oid: str) -> dict | None:
        with self._conn() as c:
            r = c.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
        return dict(r) if r else None

    def update(self, oid: str, **fields) -> None:
        fields["updated_at"] = now()
        with self._conn() as c:
            c.execute(f"UPDATE orders SET {','.join(f'{k}=?' for k in fields)} WHERE id=?", [*fields.values(), oid])

    def delete(self, oid: str) -> None:
        with self._conn() as c:
            c.execute("DELETE FROM orders WHERE id=? AND status='draft'", (oid,))

    def transition(self, oid: str, from_states: tuple, to: str, **fields) -> bool:
        """Atomic status change; False if the order wasn't in one of from_states (keeps webhooks idempotent)."""
        fields = {"status": to, "updated_at": now(), **fields}
        with self._conn() as c:
            cur = c.execute(f"UPDATE orders SET {','.join(f'{k}=?' for k in fields)} "
                            f"WHERE id=? AND status IN ({','.join('?' * len(from_states))})",
                            [*fields.values(), oid, *from_states])
            return cur.rowcount == 1

    def orders(self, limit: int = 100, status: str | None = None) -> list[dict]:
        q, args = "SELECT * FROM orders", []
        if status:
            q += " WHERE status=?"
            args.append(status)
        q += " ORDER BY created_at DESC LIMIT ?"
        with self._conn() as c:
            return [dict(r) for r in c.execute(q, [*args, limit]).fetchall()]

    def by_creem_order(self, creem_order_id: str) -> dict | None:
        """Refund and dispute webhooks don't always carry our request_id; creem's order id identifies the sale."""
        with self._conn() as c:
            r = c.execute("SELECT * FROM orders WHERE creem_order_id=?", (creem_order_id,)).fetchone()
        return dict(r) if r else None

    def stale_drafts(self, older_than_hours: int) -> list[str]:
        """Drafts nobody took to payment. Orders that reached checkout are kept: creem may still confirm them."""
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=older_than_hours)).replace(microsecond=0).isoformat()
        with self._conn() as c:
            return [r[0] for r in c.execute("SELECT id FROM orders WHERE status='draft' AND created_at<?", (cutoff,))]

    def backup(self, target: Path) -> None:
        """A consistent copy of the live database (SQLite online backup), safe while the app is writing."""
        with self._lock:
            src, dst = sqlite3.connect(self.path), sqlite3.connect(target)
            try:
                src.backup(dst)
            finally:
                dst.close()
                src.close()

    def pending_work(self) -> list[str]:
        with self._conn() as c:
            return [r[0] for r in c.execute("SELECT id FROM orders WHERE status IN ('paid','generating')")]

    # -- Google Ads click ids (wxreport/adclicks.py) -----------------------------------------
    def latest_click(self, visitor: str | None, days: int) -> dict:
        """The visitor's most recent ad click in the last `days` days, as order fields; {} if none."""
        if not visitor:
            return {}
        since = (datetime.now(timezone.utc) - timedelta(days=days)).replace(microsecond=0).isoformat()
        with self._conn() as c:
            r = c.execute("SELECT ts, detail FROM events WHERE kind='ad_click' AND visitor=? AND ts>=? "
                          "ORDER BY id DESC LIMIT 1", (visitor, since)).fetchone()
        if not r:
            return {}
        ids = json.loads(r["detail"] or "{}")
        return {k: ids.get(k) for k in ("gclid", "gbraid", "wbraid")} | {"click_at": r["ts"]}

    def ads_conversions(self, days: int) -> list[dict]:
        """Paid, not refunded, the buyer said yes, and a click id is kept: what goes back to Google Ads."""
        since = (datetime.now(timezone.utc) - timedelta(days=days)).replace(microsecond=0).isoformat()
        with self._conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT id, gclid, gbraid, wbraid, paid_at, amount_cents, currency FROM orders "
                "WHERE ads_consent=1 AND paid_at>=? AND status!='refunded' "
                "AND COALESCE(gclid, gbraid, wbraid) IS NOT NULL ORDER BY paid_at", (since,))]

    def forget_clicks(self, days: int) -> int:
        """Drop click ids older than Google's import window: they can no longer be used, so they are not kept."""
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).replace(microsecond=0).isoformat()
        with self._conn() as c:
            n = c.execute("DELETE FROM events WHERE kind='ad_click' AND ts<?", (cutoff,)).rowcount
            n += c.execute("UPDATE orders SET gclid=NULL, gbraid=NULL, wbraid=NULL WHERE click_at<? "
                           "AND COALESCE(gclid, gbraid, wbraid) IS NOT NULL", (cutoff,)).rowcount
        return n

    # -- stats -----------------------------------------------------------------------------
    def stats(self, days: int | None) -> dict:
        since = (datetime.now(timezone.utc) - timedelta(days=days)).replace(microsecond=0).isoformat() \
            if days else "0000"
        with self._conn() as c:
            counts = {r["kind"]: (r["n"], r["v"]) for r in c.execute(
                "SELECT kind, COUNT(*) n, COUNT(DISTINCT visitor) v FROM events WHERE ts>=? GROUP BY kind", (since,))}
            visitors = c.execute("SELECT COUNT(DISTINCT visitor) FROM events WHERE ts>=? AND kind='page_view'",
                                 (since,)).fetchone()[0]
            rev = c.execute("SELECT COUNT(*), COALESCE(SUM(amount_cents),0) FROM orders WHERE paid_at>=? AND "
                            "status!='refunded'", (since,)).fetchone()
            refunds = c.execute("SELECT COUNT(*) FROM orders WHERE status='refunded' AND updated_at>=?",
                                (since,)).fetchone()[0]
            daily = [dict(r) for r in c.execute(
                """SELECT substr(ts,1,10) day,
                          COUNT(DISTINCT CASE WHEN kind='page_view' THEN visitor END) visitors,
                          SUM(kind='page_view') views, SUM(kind='form_submit') submits,
                          SUM(kind='checkout_click') clicks, SUM(kind='paid') paid, SUM(kind='download') downloads
                   FROM events WHERE ts>=? GROUP BY day ORDER BY day DESC LIMIT 60""", (since,))]
            revenue_by_day = {r[0]: r[1] for r in c.execute(
                "SELECT substr(paid_at,1,10), SUM(amount_cents) FROM orders WHERE paid_at>=? AND status!='refunded' "
                "GROUP BY 1", (since,))}
            errors = [dict(r) for r in c.execute(
                "SELECT json_extract(detail,'$.reason') reason, COUNT(*) n FROM events WHERE ts>=? AND "
                "kind='form_error' GROUP BY 1 ORDER BY n DESC", (since,))]
            referrers = [dict(r) for r in c.execute(
                """SELECT COALESCE(json_extract(detail,'$.utm_source'), json_extract(detail,'$.referrer'), '(direct)') src,
                          COUNT(*) views, COUNT(DISTINCT visitor) visitors
                   FROM events WHERE ts>=? AND kind='page_view' GROUP BY 1 ORDER BY visitors DESC LIMIT 15""",
                (since,))]
            landing = [dict(r) for r in c.execute(
                """SELECT COALESCE(json_extract(detail,'$.path'), '/') path, COUNT(*) views,
                          COUNT(DISTINCT visitor) visitors
                   FROM events WHERE ts>=? AND kind='page_view' GROUP BY 1 ORDER BY visitors DESC LIMIT 20""",
                (since,))]
            # Paid campaigns: each visitor counts once, under the first tagged page they landed on (first touch);
            # their orders follow them. Ads carry utm_* tags (Google Ads final URL suffix), never click ids.
            campaigns = [dict(r) for r in c.execute(
                """WITH ft AS (
                       SELECT visitor, json_extract(detail,'$.utm_source') src,
                              COALESCE(json_extract(detail,'$.utm_campaign'), '') campaign,
                              COALESCE(json_extract(detail,'$.utm_term'), '') term, MIN(id)
                       FROM events WHERE ts>=? AND kind IN ('page_view','order_view') AND visitor IS NOT NULL
                             AND json_extract(detail,'$.utm_source') IS NOT NULL GROUP BY visitor)
                   SELECT ft.src, ft.campaign, ft.term, COUNT(DISTINCT ft.visitor) visitors, COUNT(o.id) orders,
                          COALESCE(SUM(o.paid_at IS NOT NULL AND o.status!='refunded'), 0) paid,
                          group_concat(CASE WHEN o.paid_at IS NOT NULL AND o.status!='refunded'
                                            THEN o.currency || ':' || o.amount_cents END) amounts
                   FROM ft LEFT JOIN orders o ON o.visitor = ft.visitor
                   GROUP BY 1, 2, 3 ORDER BY paid DESC, visitors DESC LIMIT 40""", (since,))]
            for r in campaigns:
                by_cur: dict[str, int] = {}
                for a in (r.pop("amounts") or "").split(","):
                    if ":" in a:
                        cur, cents = a.split(":", 1)
                        by_cur[cur or "USD"] = by_cur.get(cur or "USD", 0) + int(cents or 0)
                r["revenue"] = by_cur
            by_status = {r[0]: r[1] for r in c.execute(
                "SELECT status, COUNT(*) FROM orders WHERE created_at>=? GROUP BY 1", (since,))}
        for d in daily:
            d["revenue_cents"] = revenue_by_day.get(d["day"], 0)
        return {"counts": counts, "visitors": visitors, "paid_orders": rev[0], "revenue_cents": rev[1],
                "refunds": refunds, "daily": daily, "form_errors": errors, "referrers": referrers, "pages": landing,
                "orders_by_status": by_status, "campaigns": campaigns}
