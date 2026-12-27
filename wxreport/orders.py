"""The order steps every market shares: confirm and pay → creem (or a fake payment in development) → status page.

A market creates the draft order from its own form (its address service, its fields), then hands over to these
steps. It says what each step shows (OrderPages); the steps themselves, the payment and the order's states are the
same everywhere. The download (/orders/<id>/<token>/report.pdf) and the creem webhook are in web.py.
"""
import re
from collections.abc import Callable
from dataclasses import dataclass

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import RedirectResponse, Response

from . import adclicks, payments, site
from .markets import Market, of as market_of
from .multiday import product_of
from .store import now

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# What the buyer sees, by order status: waiting for payment, building, ready, refunded, or failed (paid, no report)
STATES = {"draft": "wait_pay", "checkout": "wait_pay", "paid": "building", "generating": "building", "ready": "ready",
          "refunded": "refunded"}
PAID = ("paid", "generating", "ready", "failed")


def state(order: dict) -> str:
    return STATES.get(order["status"], "failed")


@dataclass(frozen=True)
class OrderPages:
    """What a market shows on the shared order steps."""
    confirm: Callable[[Request, dict, str], Response]          # (request, order, error) → the confirm-and-pay page
    status: Callable[[Request, dict, str, str], Response]      # (request, order, state, purchase beacon) → status page
    unavailable: Callable[[Request, dict], Response]           # the payment page could not be opened
    checkout_path: str = "checkout"                            # the pay button posts to <confirm page>/<checkout_path>
    # A box the buyer must tick before paying (France: the waiver of the right of withdrawal, L221-28 13°):
    # order → the error shown when it isn't ticked, and the event logged when it is.
    consent_error: Callable[[dict], str] | None = None
    consent_event: tuple[str, str] = ("", "")


# Another product sold in a market, with its own confirm and status pages on the same order steps: market code →
# (order → its pages, or None for the market's own). The multi-day report registers here (wxreport/multiday/web.py).
VARIANTS: dict[str, list[Callable[[dict], "OrderPages | None"]]] = {}


def add_variant(market: str, pick: Callable[[dict], "OrderPages | None"]) -> None:
    VARIANTS.setdefault(market, []).append(pick)


def register(app: FastAPI, ctx, market: Market, own: OrderPages) -> None:
    cfg, store, fulfiller = ctx.cfg, ctx.store, ctx.fulfiller

    def pages_for(o: dict) -> OrderPages:
        for pick in VARIANTS.get(market.code, []):
            if (p := pick(o)) is not None:
                return p
        return own

    def mine(o: dict, path) -> RedirectResponse | None:
        """An order from another market is sent to its own market's page."""
        other = market_of(o)
        return None if other is market else RedirectResponse(path(other), status_code=303)

    @app.get(market.confirm_base + "/{oid}/{token}")
    def confirm(request: Request, oid: str, token: str):
        o = ctx.order_or_404(oid, token)
        if away := mine(o, lambda m: m.confirm_path(oid, token)):
            return away
        if o["status"] not in ("draft", "checkout"):
            return RedirectResponse(market.status_path(oid, token), status_code=303)
        return pages_for(o).confirm(request, o, "")

    @app.post(market.confirm_base + "/{oid}/{token}/" + own.checkout_path)
    def checkout(request: Request, oid: str, token: str, consent: str = Form(""), ads_ok: str = Form("")):
        o = ctx.order_or_404(oid, token)
        pages = pages_for(o)
        product = product_of(o)
        if away := mine(o, lambda m: m.confirm_path(oid, token)):
            return away
        if o["status"] not in ("draft", "checkout"):
            return RedirectResponse(market.status_path(oid, token), status_code=303)
        if pages.consent_error:
            if consent != "1":
                return pages.confirm(request, o, pages.consent_error(o))
            kind, text = pages.consent_event
            store.log(kind, request.state.vid, oid, text=text)
        adclicks.record_consent(store, o, ads_ok == "1", request.state.vid)
        store.log("checkout_click", request.state.vid, oid, market=market.code)
        if cfg.fake_payments:
            price = cfg.price_cents(market.code, product)
            if store.transition(oid, ("draft", "checkout"), "paid", paid_at=now(), amount_cents=price,
                                currency=market.currency, creem_order_id="fake"):
                store.log("paid", o["visitor"], oid, amount_cents=price, fake=True)
                fulfiller.submit(oid)
            return RedirectResponse(market.status_path(oid, token), status_code=303)
        if not cfg.checkout_ready(market.code, product):
            raise HTTPException(503, "Payments are not configured.")
        try:
            co = payments.create_checkout(cfg, o)
        except payments.PaymentError as e:
            store.log("checkout_error", request.state.vid, oid, error=str(e)[:300])
            return pages.unavailable(request, o)
        store.update(oid, status="checkout", checkout_id=co.get("id"))
        return RedirectResponse(co["checkout_url"], status_code=303)

    @app.get(market.status_base + "/{oid}/{token}")
    def status(request: Request, oid: str, token: str):
        o = ctx.order_or_404(oid, token)
        if away := mine(o, lambda m: m.status_path(oid, token)):
            return away
        beacon = (site.purchase_beacon(oid, o["amount_cents"] or cfg.price_cents(market.code, product_of(o)),
                                       o["currency"] or market.currency, market.code)
                  if o["status"] in PAID else "")
        return pages_for(o).status(request, o, state(o), beacon)
