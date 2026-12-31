/* Analytics (Umami, cookieless, self-hosted). Loads before the tracker, so weScrub exists when it starts.

   weScrub runs on every payload before it leaves: only query keys that describe what was asked of a public page are
   kept (filters, a storm day, campaign tags). /order can be opened prefilled with an address and an email; those never
   leave the browser. An outside referrer keeps only its site.

   Events are fixed words, never anything a visitor typed. The funnel, in order (each carries market: us | fr | be):
     check_submit   the free check form is sent (passed check.js's checks)   where: hero | storm_card | storm_page | guide | page | result
     check_blocked  the free check form was refused, with the reason shown   why: address | date | format | future | past
     check_result   a free check answer is shown     level: storm | wind | calm | none | error   (here or check.js)
     check_order    the report button on a free check result   level: storm | wind | calm | none, where: card | bar
     order_cta      a link to the order page        where: header | menu | hero | storm_card | storm_page | guide | page
     order_submit   the order form is sent           (pressed, not succeeded)
     order_confirm  the confirm-and-pay page is shown, once per order   (site.checkout_beacon, sent as /order/confirm)
     checkout_start Pay is pressed                    (pressed, not paid)
     purchase       a payment confirmed, once per order: revenue, currency (USD | EUR), market (us | fr)
                    (site.purchase_beacon, on the order status page; sent with the address /orders/paid)
   Order pages hold the order's id and key in their address: weScrub replaces it, whatever the market.
   Not part of the funnel:
     sample_report  the sample PDF is opened         where: nav | menu | page
     storm_day      another storm day on a city page via: chip | list | pager | latest   (storm-city.js)
     storm_filter   the Storm Reports filters        (storm-filters.js)

   A browser the owner switched off in /admin (localStorage umami.disabled) sends nothing: the tracker checks it. */
(function () {
  "use strict";
  var KEEP = /^(q|state|period|kind|sort|page|day|loss_date|type|utm_[a-z]+)$/;

  window.weScrub = function (_type, payload) {
    try {
      var url = new URL(payload.url, location.origin);
      var kept = new URLSearchParams();
      url.searchParams.forEach(function (v, k) { if (KEEP.test(k)) kept.append(k, v); });
      url.search = kept.toString();
      // Order pages hold the order token in their address. They send events only, never a page view: the confirm
      // page as /order/confirm (order_confirm, checkout_start), the status page as /orders/paid (purchase).
      if (/^\/(order|fr\/commande|be\/commande)\//.test(url.pathname)) { url.pathname = "/order/confirm"; url.search = ""; }
      else if (/^\/(orders|fr\/commandes|be\/commandes)\//.test(url.pathname)) { url.pathname = "/orders/paid"; url.search = ""; }
      payload.url = url.origin + url.pathname + url.search;
    } catch (e) {
      return false;
    }
    if (payload.referrer && !payload.referrer.startsWith("/")) {
      try { payload.referrer = new URL(payload.referrer).origin; } catch (e) { payload.referrer = ""; }
    } else if (payload.referrer) {
      payload.referrer = payload.referrer.split(/[?#]/)[0];
    }
    return payload;
  };

  // Which site the visitor is on: the French one lives under /fr, the Belgian one under /be.
  function market() {
    var m = /^\/(fr|be)(\/|$)/.exec(location.pathname);
    return m ? m[1] : "us";
  }

  window.weTrack = function (name, data) {
    data = data || {};
    if (!data.market) data.market = market();
    if (window.umami && typeof window.umami.track === "function") window.umami.track(name, data);
  };
  var ORDER_PAGES = /^\/(order|fr\/commande|fr\/en\/order|be\/commande|be\/nl\/bestellen|be\/en\/order)$/;

  function where(el) {
    if (el.closest(".mnav-panel")) return "menu";
    if (el.closest(".vr-again")) return "result";
    if (el.closest("header.top")) return "header";
    if (el.closest(".hero")) return "hero";
    if (el.closest(".sr-panel")) return "storm_card";
    if (el.closest(".sr-wrap")) return "storm_page";
    if (el.closest(".article")) return "guide";
    return "page";
  }

  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a) return;
    var path = a.pathname || "";
    if (a.hasAttribute("data-check-order")) {
      weTrack("check_order", { level: a.getAttribute("data-level") || "", where: a.getAttribute("data-where") || "card" });
      return;
    }
    if (ORDER_PAGES.test(path)) weTrack("order_cta", { where: where(a) });
    else if (/sample-report\.pdf$/.test(path)) weTrack("sample_report", { where: where(a) === "header" ? "nav" : where(a) === "menu" ? "menu" : "page" });
  }, true);

  // A free check answer built into the page (its data was on disk): check.js reports the ones it loads itself.
  document.addEventListener("DOMContentLoaded", function () {   // after the deferred tracker has run
    var buy = document.querySelector("[data-check-order]");
    if (buy && !document.querySelector(".vr-body[data-load]"))
      weTrack("check_result", { level: buy.getAttribute("data-level") || "none" });
  });

  document.addEventListener("submit", function (e) {
    if (e.target && e.target.id === "order-form") weTrack("order_submit");
  }, true);
  // The free check: listened to after check.js (bubbling, on the document), so a form it refused is told apart.
  document.addEventListener("submit", function (e) {
    var f = e.target;
    if (!f || !f.classList || !f.classList.contains("qc")) return;
    if (e.defaultPrevented) weTrack("check_blocked", { why: f.dataset.blocked || "other", where: where(f) });
    else weTrack("check_submit", { where: where(f) });
  });
})();
