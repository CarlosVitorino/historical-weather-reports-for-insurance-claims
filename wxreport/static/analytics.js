/* Analytics (Umami, cookieless, self-hosted). Loads before the tracker, so weScrub exists when it starts.

   weScrub runs on every payload before it leaves: only query keys that describe what was asked of a public page are
   kept (filters, a storm day, campaign tags). /order can be opened prefilled with an address and an email; those never
   leave the browser. An outside referrer keeps only its site.

   Events are fixed words, never anything a visitor typed. The funnel, in order (each carries market: us | fr | be):
     check_submit   the free check form is sent (passed check.js's checks)   where: hero | storm_card | storm_page | guide | page | result
     check_blocked  the free check form was refused, with the reason shown   why: address | date | format | future | past
     check_result   a free check answer is shown     level: storm | wind | calm | none | pending | error   (here or check.js),
                    waited (when it loaded after the page)
   Every check_* event sent from a result page also carries age: how long ago the checked day was (0-2d | 3-7d |
   8-30d | 31-365d | >1y), from the page's own date, never the date itself.
     check_left_waiting  the visitor left while the answer was loading   waited: <3s | 3-10s | 10-30s | 30-60s | >60s
     check_offer    the report button under the answer came into view    level   (check.js)
     check_why      the one-tap "why not order today?" answer   why: curious | no_damage | price | official | later |
                    other, level   (check.js)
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
     check_notify   "email me when this day is published" is sent, from a check whose day is not out yet (France)
     storm_day      another storm day on a city page via: chip | list | pager | latest   (storm-city.js)
     storm_filter   the Storm Reports filters        (storm-filters.js)

   A browser the owner switched off in /admin (localStorage umami.disabled) sends nothing: the tracker checks it. */
(function () {
  "use strict";
  /* Robots that run the page like a browser (a wave from 31 December 2026: a thousand one-page visits a day, Chinese
     browsers on servers) are not counted until someone moves, taps, types or scrolls. Only automated browsers and
     Chinese-language ones wait for that, since the site has no Chinese pages; a real visitor among them is counted
     from the first touch. The order pages never wait: a payment is always counted. Nothing is ever blocked. */
  var ORDER_KEY = /^\/(orders?|fr\/commandes?|be\/commandes?)\//;
  var human = false, held = false;
  try { human = sessionStorage.getItem("we_human") === "1"; } catch (e) {}
  var suspect = !ORDER_KEY.test(location.pathname) &&
    (navigator.webdriver === true || /^zh\b/i.test(navigator.language || "") || /Headless/i.test(navigator.userAgent));
  function seen(e) {
    if (human || !e.isTrusted) return;
    human = true;
    try { sessionStorage.setItem("we_human", "1"); } catch (x) {}
    if (held && window.umami && typeof window.umami.track === "function") window.umami.track();   // the page view held back
  }
  if (suspect && !human) ["pointermove", "pointerdown", "touchstart", "keydown", "wheel"].forEach(function (n) {
    addEventListener(n, seen, { passive: true, capture: true });
  });

  var KEEP = /^(q|state|period|kind|sort|page|day|loss_date|type|utm_[a-z]+)$/;

  window.weScrub = function (_type, payload) {
    if (suspect && !human) { held = true; return false; }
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

  // Seconds → a fixed bucket, so no exact timing leaves the browser.
  window.weBucket = function (sec) {
    return sec < 3 ? "<3s" : sec < 10 ? "3-10s" : sec < 30 ? "10-30s" : sec < 60 ? "30-60s" : ">60s";
  };
  // How long ago the checked day was, from ?date= on a result page (a bucket, never the date).
  function age() {
    var m = /[?&]date=(\d{4})-(\d{2})-(\d{2})/.exec(location.search);
    if (!m) return "";
    var days = Math.round((Date.now() - Date.UTC(+m[1], m[2] - 1, +m[3])) / 864e5);
    return days <= 2 ? "0-2d" : days <= 7 ? "3-7d" : days <= 30 ? "8-30d" : days <= 365 ? "31-365d" : ">1y";
  }

  window.weTrack = function (name, data) {
    data = data || {};
    if (!data.market) data.market = market();
    if (/^check_/.test(name) && !data.age && age()) data.age = age();
    for (var k in data) if (data[k] === "") delete data[k];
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
    else if (document.querySelector("form[data-notify]")) weTrack("check_result", { level: "pending" });
  });

  document.addEventListener("submit", function (e) {
    if (e.target && e.target.id === "order-form") weTrack("order_submit");
    if (e.target && e.target.hasAttribute && e.target.hasAttribute("data-notify")) weTrack("check_notify");
  }, true);
  // The free check: listened to after check.js (bubbling, on the document), so a form it refused is told apart.
  document.addEventListener("submit", function (e) {
    var f = e.target;
    if (!f || !f.classList || !f.classList.contains("qc")) return;
    if (e.defaultPrevented) weTrack("check_blocked", { why: f.dataset.blocked || "other", where: where(f) });
    else weTrack("check_submit", { where: where(f) });
  });
})();
