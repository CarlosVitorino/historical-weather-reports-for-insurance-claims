/* The free check form (wxreport/check.py): address suggestions, the point picked, and the bar that stays at the
   bottom of a phone screen once the check box has scrolled away. Several forms can share a page; each is set up once.
   Suggestions come from the order form's own endpoints (data-api: /api or /api/fr), which are rate limited. */

/* A typed date in the form's order (fr, en-GB: day first; en-US: month first), with a 4- or 2-digit year
   ("14/12/2026", "14.12.26"). Returns a Date, or null when it is not a real day. Shared with the calendar below. */
window.weReadDay = function (text, locale) {
  var m = /^(\d{1,2})\s*[\/.\-\s]\s*(\d{1,2})\s*[\/.\-\s]\s*(\d{2}|\d{4})$/.exec((text || "").trim());
  if (!m) return null;
  var monthFirst = locale === "en-US", a = +m[1], b = +m[2], y = +m[3];
  if (y < 100) y += 2000;
  var day = monthFirst ? b : a, month = monthFirst ? a : b, d = new Date(y, month - 1, day);
  return d.getFullYear() === y && d.getMonth() === month - 1 && d.getDate() === day ? d : null;
};

(function () {
  "use strict";
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function parseIso(s) { var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || ""); return m ? new Date(+m[1], m[2] - 1, +m[3]) : null; }
  function fmt(d, loc) {
    return loc === "en-US" ? pad(d.getMonth() + 1) + "/" + pad(d.getDate()) + "/" + d.getFullYear()
                           : pad(d.getDate()) + "/" + pad(d.getMonth() + 1) + "/" + d.getFullYear();
  }
  /* Why a check can't be sent, said to the visitor (the form used to refuse without a word). */
  var MSG = {
    fr: {
      address: "Entrez l'adresse du sinistre.",
      date: "Choisissez la date du sinistre.",
      format: "Date non reconnue : écrivez-la jj/mm/aaaa, par exemple {ex}.",
      future: "Les relevés d'une journée sont publiés le lendemain : choisissez une date jusqu'au {max}.",
      ahead: "Cette date est dans le futur : choisissez une date jusqu'au {max}.",
      past: "Les relevés commencent le {min} : choisissez une date à partir de ce jour."
    },
    nl: {
      address: "Vul het adres van de schade in.",
      date: "Kies de datum van de schade.",
      format: "Datum niet herkend: schrijf ze als dd/mm/jjjj, bijvoorbeeld {ex}.",
      future: "De metingen van een dag verschijnen de dag erna: kies een datum tot {max}.",
      ahead: "Die datum ligt in de toekomst: kies een datum tot {max}.",
      past: "De metingen beginnen op {min}: kies die dag of later."
    },
    en: {
      address: "Enter the address of the loss.",
      date: "Choose the date of the loss.",
      format: "Date not recognised: type it as {ph}, for example {ex}.",
      future: "A day's records are published the next day: choose a date up to {max}.",
      ahead: "That date is in the future: choose a date up to {max}.",
      past: "Records start on {min}: choose that day or later."
    }
  };

  function setup(form) {
    if (form.dataset.ready) return;
    form.dataset.ready = "1";
    var api = form.getAttribute("data-api") || "/api";
    var input = form.querySelector('input[name="address"]');
    var day = form.querySelector('input[name="date"]');
    var lat = form.querySelector('input[name="lat"]'), lon = form.querySelector('input[name="lon"]');
    var list = form.querySelector(".qc-list");
    var items = [], active = -1, timer = null, seq = 0;
    var id = "qc-list-" + Math.random().toString(36).slice(2, 8);
    list.id = id; input.setAttribute("aria-controls", id);

    function close() { list.hidden = true; input.setAttribute("aria-expanded", "false"); active = -1; }
    function pick(i) {
      var it = items[i]; if (!it) return;
      input.value = it.label; lat.value = it.lat; lon.value = it.lon; close();
      if (!day.value) (form.querySelector(".qc-dtext") || day).focus();
    }
    function show() {
      list.innerHTML = "";
      items.forEach(function (it, i) {
        var li = document.createElement("li");
        li.setAttribute("role", "option"); li.textContent = it.label;
        li.addEventListener("mousedown", function (e) { e.preventDefault(); pick(i); });
        list.appendChild(li);
      });
      list.hidden = !items.length; input.setAttribute("aria-expanded", items.length ? "true" : "false");
    }
    function mark() {
      Array.prototype.forEach.call(list.children, function (li, i) { li.setAttribute("aria-selected", i === active ? "true" : "false"); });
    }
    input.addEventListener("input", function () {
      lat.value = ""; lon.value = "";
      clearTimeout(timer);
      var q = input.value.trim();
      if (q.length < 3) { items = []; show(); return; }
      timer = setTimeout(function () {
        var n = ++seq;
        fetch(api + "/suggest?q=" + encodeURIComponent(q)).then(function (r) { return r.json(); }).then(function (d) {
          if (n !== seq) return;
          items = (d.results || []).slice(0, 6); active = -1; show();
        }).catch(function () {});
      }, 250);
    });
    input.addEventListener("keydown", function (e) {
      if (list.hidden) return;
      if (e.key === "ArrowDown") { active = Math.min(active + 1, items.length - 1); mark(); e.preventDefault(); }
      else if (e.key === "ArrowUp") { active = Math.max(active - 1, 0); mark(); e.preventDefault(); }
      else if (e.key === "Enter" && active >= 0) { pick(active); e.preventDefault(); }
      else if (e.key === "Escape") close();
    });
    input.addEventListener("blur", function () { setTimeout(close, 120); });
    var loc = form.getAttribute("data-locale") || "en-US", words = MSG[loc.split("-")[0]] || MSG.en;
    var err = document.createElement("p");
    err.className = "qc-err"; err.setAttribute("role", "alert"); err.hidden = true;
    form.appendChild(err);                              // a full row under the fields and the button
    function clear() {
      err.hidden = true; delete form.dataset.blocked;
      Array.prototype.forEach.call(form.querySelectorAll("label.qc-bad"), function (l) { l.classList.remove("qc-bad"); });
    }
    function block(e, why, field, vars) {
      e.preventDefault();
      form.dataset.blocked = why;                       // analytics.js sends it as check_blocked
      var text = words[why === "future" && form.hasAttribute("data-today-ok") ? "ahead" : why];
      Object.keys(vars || {}).forEach(function (k) { text = text.replace("{" + k + "}", vars[k]); });
      err.textContent = text; err.hidden = false;
      var lab = field.closest("label"); if (lab) lab.classList.add("qc-bad");
      field.focus();
    }
    form.addEventListener("input", clear);
    form.addEventListener("change", clear);
    form.addEventListener("submit", function (e) {
      clear();
      if (!input.value.trim()) { block(e, "address", input); return; }
      var typed = form.querySelector(".qc-dtext");      // our calendar (below), on a computer
      var field = typed || day;
      var min = parseIso(day.min), max = parseIso(day.max);
      // The picked day: the hidden ISO value, or what was typed when the calendar could not read it.
      var d = parseIso(day.value) || (typed && typed.value.trim() ? window.weReadDay(typed.value, loc) : null);
      if (!d) {
        if (typed && typed.value.trim()) {
          block(e, "format", typed, { ph: typed.placeholder, ex: fmt(max || new Date(), loc) });
        } else {
          block(e, "date", field);
          if (!typed && day.showPicker) try { day.showPicker(); } catch (x) {}
        }
        return;
      }
      if (max && d > max) { block(e, "future", field, { max: fmt(max, loc) }); return; }
      if (min && d < min) { block(e, "past", field, { min: fmt(min, loc) }); return; }
      if (!day.value) day.value = d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
    });
  }
  function sticky() {
    var bar = document.querySelector(".qc-sticky"), box = document.getElementById("qc-box");
    if (!bar || !box || bar.dataset.ready || !("IntersectionObserver" in window)) return;
    bar.dataset.ready = "1";
    // [data-bar-from]: on a storm page the bar waits until the visitor has reached the storm's own card.
    var from = document.querySelector("[data-bar-from]"), reached = !from, seen = false;
    function show() { bar.hidden = seen || !reached; }
    show();
    new IntersectionObserver(function (es) { seen = es[es.length - 1].isIntersecting; show(); }).observe(box);
    if (from) new IntersectionObserver(function (es) {
      var e = es[es.length - 1]; reached = e.isIntersecting || e.boundingClientRect.top < 0; show();
    }).observe(from);
  }
  // A storm day's "Check my address for…" link and phone bar: the page's one form, with that date filled in. Without a
  // form on the page (an alert is on: a button stands there), the link opens the check.
  function checkDay(e) {
    var a = e.target.closest && e.target.closest("a[data-check-day]");
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
    var box = document.getElementById("qc-box"), form = box && box.querySelector("form.qc");
    if (!form) return;
    e.preventDefault();
    var q = new URL(a.href).searchParams, type = form.querySelector('input[name="type"]');
    var day = form.querySelector('input[name="date"]');
    day.value = q.get("date"); day.dispatchEvent(new Event("change", { bubbles: true }));
    if (q.get("type")) {
      if (!type) { type = document.createElement("input"); type.type = "hidden"; type.name = "type"; form.appendChild(type); }
      type.value = q.get("type");
    }
    box.scrollIntoView({ behavior: "smooth", block: "center" });
    setTimeout(function () { form.querySelector('input[name="address"]').focus({ preventScroll: true }); }, 400);
  }
  // The result page's bar: the report button, at the bottom of a phone screen while the one under the preview is out
  // of view (above or below). Hidden while a field has focus: the keyboard is up and the bar would sit on it.
  function resultBar() {
    var bar = document.querySelector(".vr-sticky"), buy = document.querySelector(".vr-buy [data-check-order]");
    if (!bar || !buy || bar.dataset.ready || !("IntersectionObserver" in window)) return;
    bar.dataset.ready = "1";
    var away = false, typing = false, seen = {};
    // The claim card's button (under a yes verdict) counts too: the bar only shows when no report button is in view.
    var buttons = document.querySelectorAll(".vr-claim [data-check-order], .vr-buy [data-check-order]");
    function show() {
      var on = away && !typing;
      bar.hidden = !on;
      document.body.classList.toggle("vr-bar-on", on);
    }
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { seen[e.target.getAttribute("data-where") || "card"] = e.isIntersecting; });
      away = !Object.keys(seen).some(function (k) { return seen[k]; }); show();
    });
    Array.prototype.forEach.call(buttons, function (b) { io.observe(b); });
    document.addEventListener("focusin", function (e) { if (e.target.matches("input,select,textarea")) { typing = true; show(); } });
    document.addEventListener("focusout", function () { typing = false; setTimeout(show, 50); });
  }
  function init() {
    Array.prototype.forEach.call(document.querySelectorAll("form.qc"), setup); sticky(); resultBar();
    // Storm pages swap their storm card when another day is picked (storm-city.js): set up the new card's form.
    if (window.weCheckWatching || !("MutationObserver" in window)) return;
    window.weCheckWatching = true;
    document.addEventListener("click", checkDay);
    new MutationObserver(function () {
      Array.prototype.forEach.call(document.querySelectorAll("form.qc:not([data-ready])"), setup);
      var bars = document.querySelectorAll(".qc-sticky");
      for (var i = 0; i < bars.length - 1; i++) bars[i].remove();   // the old card's bar
      sticky(); resultBar();
    }).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();

/* The result page's answer, when the server still has to read the measurements: the page shows the address and a
   progress state at once, then loads the answer (data-load) in its place. The steps light up one after another
   while waiting; they are honest about the order of the work, not about its exact progress. */
(function () {
  "use strict";
  function load(box) {
    if (box.dataset.started) return;
    box.dataset.started = "1";
    var steps = box.querySelectorAll(".vr-loading li"), i = 0;
    function tick() {
      if (i > 0 && steps[i - 1]) { steps[i - 1].classList.remove("on"); steps[i - 1].classList.add("done"); }
      if (steps[i]) steps[i].classList.add("on");
      if (i < steps.length - 1) i++;
    }
    tick();
    var timer = setInterval(tick, 2500), t0 = Date.now(), done = false;
    // A visitor who leaves while the answer loads: check_left_waiting, with how long they waited (analytics.js
    // buckets it). Sent once, when the page is hidden (the only moment a phone reliably tells).
    document.addEventListener("visibilitychange", function () {
      if (done || document.visibilityState !== "hidden" || !window.weTrack) return;
      done = true;
      weTrack("check_left_waiting", { waited: window.weBucket ? weBucket((Date.now() - t0) / 1000) : "" });
    });
    fetch(box.getAttribute("data-load"), { headers: { "Accept": "text/html" } }).then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.text();
    }).then(function (html) {
      done = true; clearInterval(timer); box.innerHTML = html; box.removeAttribute("aria-busy");
      var buy = box.querySelector("[data-check-order]");
      if (window.weTrack) weTrack("check_result", { level: buy ? buy.getAttribute("data-level") || "none" :
        box.querySelector("form[data-notify]") ? "pending" : "none",
        waited: window.weBucket ? weBucket((Date.now() - t0) / 1000) : "" });
    }).catch(function () {
      done = true;
      if (window.weTrack) weTrack("check_result", { level: "error" });
      clearInterval(timer);
      box.innerHTML = '<p class="err" role="alert"></p>';
      box.querySelector(".err").textContent = box.getAttribute("data-failed") || "";
      box.removeAttribute("aria-busy");
    });
  }
  function init() { Array.prototype.forEach.call(document.querySelectorAll(".vr-body[data-load]"), load); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();

/* The date of loss on a computer: our own calendar instead of the browser's (Chrome's month/year view has no clear
   way back to the days). The visible field takes a typed date in the form's order (data-locale: fr, en-GB = day
   first, en-US = month first); the real input (name=date) becomes hidden and carries the ISO date the server reads.
   Phones and tablets keep their native picker, which works well there. */
(function () {
  "use strict";
  if (!window.matchMedia || !matchMedia("(pointer: fine)").matches) return;
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function iso(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function parseIso(s) { var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || ""); return m ? new Date(+m[1], m[2] - 1, +m[3]) : null; }
  var T = {
    fr: { ph: "jj/mm/aaaa", prev: "Mois précédent", next: "Mois suivant", y: "Hier", ok: "OK", first: 1 },
    nl: { ph: "dd/mm/jjjj", prev: "Vorige maand", next: "Volgende maand", y: "Gisteren", ok: "OK", first: 1 },
    "en-GB": { ph: "dd/mm/yyyy", prev: "Previous month", next: "Next month", y: "Yesterday", ok: "OK", first: 1 },
    "en-US": { ph: "mm/dd/yyyy", prev: "Previous month", next: "Next month", y: "Yesterday", ok: "OK", first: 0 }
  };
  function setup(form) {
    var real = form.querySelector('input[name="date"]');
    if (!real || real.type !== "date" || form.dataset.cal) return;
    form.dataset.cal = "1";
    var loc = form.getAttribute("data-locale") || "en-US", t = T[loc] || T["en-US"], monthFirst = loc === "en-US";
    var min = parseIso(real.min) || new Date(2000, 0, 1), max = parseIso(real.max) || new Date();
    var label = real.closest("label");
    var vis = document.createElement("input");
    vis.type = "text"; vis.className = "qc-dtext"; vis.placeholder = t.ph; vis.autocomplete = "off";
    vis.inputMode = "numeric"; vis.setAttribute("aria-haspopup", "dialog");
    real.parentNode.insertBefore(vis, real);
    real.type = "hidden";
    var fmt = new Intl.DateTimeFormat(loc, { month: "long" });
    var months = []; for (var i = 0; i < 12; i++) months.push(fmt.format(new Date(2020, i, 1)));
    var wfmt = new Intl.DateTimeFormat(loc, { weekday: "short" });
    var cal = document.createElement("div");
    cal.className = "qc-cal"; cal.hidden = true; cal.setAttribute("role", "dialog");
    label.appendChild(cal);
    var view = null;   // first day of the month shown

    function show(d) { vis.value = d ? (monthFirst ? pad(d.getMonth() + 1) + "/" + pad(d.getDate()) : pad(d.getDate()) + "/" +
      pad(d.getMonth() + 1)) + "/" + d.getFullYear() : ""; }
    function set(d) { real.value = d ? iso(d) : ""; show(d); }
    function inRange(d) { return d >= min && d <= max; }
    function render(focusDay) {
      var sel = parseIso(real.value), y = view.getFullYear(), m = view.getMonth();
      var h = '<div class="qc-cal-head"><button type="button" class="qc-cal-nav" data-step="-1" aria-label="' + t.prev +
        '">‹</button><select class="qc-cal-m" aria-label="Month">';
      months.forEach(function (n, i) { h += '<option value="' + i + '"' + (i === m ? " selected" : "") + ">" + n + "</option>"; });
      h += '</select><select class="qc-cal-y" aria-label="Year">';
      for (var yy = max.getFullYear(); yy >= min.getFullYear(); yy--) h += '<option' + (yy === y ? " selected" : "") + ">" + yy + "</option>";
      h += '</select><button type="button" class="qc-cal-nav" data-step="1" aria-label="' + t.next + '">›</button></div><div class="qc-cal-grid">';
      for (var w = 0; w < 7; w++) h += "<span>" + wfmt.format(new Date(2023, 0, 1 + ((w + t.first) % 7))).replace(".", "") + "</span>";
      var lead = (new Date(y, m, 1).getDay() - t.first + 7) % 7, days = new Date(y, m + 1, 0).getDate();
      for (var b = 0; b < lead; b++) h += "<i></i>";
      for (var dd = 1; dd <= days; dd++) {
        var d = new Date(y, m, dd), on = sel && +d === +sel;
        h += '<button type="button" data-d="' + iso(d) + '"' + (inRange(d) ? "" : " disabled") + (on ? ' aria-pressed="true"' : "") +
          ' tabindex="-1">' + dd + "</button>";
      }
      var yest = new Date(max);                       // max is today where the answer can come by email
      if (form.hasAttribute("data-today-ok")) yest.setDate(yest.getDate() - 1);
      h += '</div><div class="qc-cal-foot"><button type="button" class="qc-cal-y1" data-d="' + iso(yest) + '">' + t.y +
        '</button><button type="button" class="qc-cal-ok"' + (sel ? "" : " disabled") + ">" + t.ok + "</button></div>";
      cal.innerHTML = h;
      var target = cal.querySelector('.qc-cal-grid button[data-d="' + (focusDay ? iso(focusDay) : "") + '"]') ||
        cal.querySelector('.qc-cal-grid button[aria-pressed]') || cal.querySelector(".qc-cal-grid button:not([disabled])");
      if (target) target.tabIndex = 0;
      if (focusDay && target) target.focus();
    }
    function open() {
      if (!cal.hidden) return;
      var d = parseIso(real.value) || max;
      view = new Date(d.getFullYear(), d.getMonth(), 1); render(); cal.hidden = false;
    }
    function close() { cal.hidden = true; }
    function move(d) {
      if (d < min) d = new Date(min); if (d > max) d = new Date(max);
      view = new Date(d.getFullYear(), d.getMonth(), 1); render(d);
    }
    vis.addEventListener("focus", open);
    vis.addEventListener("click", open);
    vis.addEventListener("input", function () {
      var d = window.weReadDay(vis.value, loc);   // out of range: the form says why when it is sent
      if (!d || !inRange(d)) { real.value = ""; return; }
      real.value = iso(d); view = new Date(d.getFullYear(), d.getMonth(), 1); if (!cal.hidden) render();
    });
    vis.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") { open(); move(parseIso(real.value) || max); e.preventDefault(); }
      else if (e.key === "Escape") close();
      else if (e.key === "Tab") close();
    });
    vis.addEventListener("blur", function () { var d = parseIso(real.value); if (d) show(d); });
    cal.addEventListener("click", function (e) {
      var tg = e.target;
      if (tg.tagName !== "SELECT" && tg.tagName !== "OPTION") e.preventDefault();   // not the label's own click
      if (tg.dataset && tg.dataset.d && !tg.disabled) {      // pick the day; OK (or a click outside) closes
        var d = parseIso(tg.dataset.d); set(d); view = new Date(d.getFullYear(), d.getMonth(), 1); render(d); return;
      }
      if (tg.classList.contains("qc-cal-ok") && !tg.disabled) {
        close(); var go = form.querySelector('button[type="submit"]'); (go || vis).focus(); return;
      }
      if (tg.dataset && tg.dataset.step) { view = new Date(view.getFullYear(), view.getMonth() + +tg.dataset.step, 1); render(); }
    });
    cal.addEventListener("mousedown", function (e) { if (e.target.tagName !== "SELECT" && e.target.tagName !== "OPTION") e.preventDefault(); });
    cal.addEventListener("change", function (e) {
      var m = +cal.querySelector(".qc-cal-m").value, y = +cal.querySelector(".qc-cal-y").value;
      view = new Date(y, m, 1); render();
    });
    cal.addEventListener("keydown", function (e) {
      var tg = e.target;
      if (e.key === "Escape") { close(); vis.focus(); return; }
      if (!tg.dataset || !tg.dataset.d || !tg.closest(".qc-cal-grid")) return;
      var d = parseIso(tg.dataset.d), step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[e.key];
      if (step) { d.setDate(d.getDate() + step); move(d); e.preventDefault(); }
      else if (e.key === "Enter" || e.key === " ") { set(d); close(); vis.focus(); e.preventDefault(); }
      else if (e.key === "PageUp" || e.key === "PageDown") { d.setMonth(d.getMonth() + (e.key === "PageUp" ? -1 : 1)); move(d); e.preventDefault(); }
    });
    document.addEventListener("mousedown", function (e) { if (!cal.hidden && !label.contains(e.target)) close(); });
    form.addEventListener("focusout", function () { setTimeout(function () { if (!label.contains(document.activeElement)) close(); }, 0); });
    real.addEventListener("change", function () { set(parseIso(real.value)); });   // set from outside (checkDay)
    set(parseIso(real.value));
  }
  function init() { Array.prototype.forEach.call(document.querySelectorAll("form.qc"), setup); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
  if ("MutationObserver" in window) new MutationObserver(init).observe(document.documentElement, { childList: true, subtree: true });
})();

/* Why a visitor doesn't order, and whether they saw the offer (the result page, built in or loaded):
   check_why      one tap on the question under the answer (check.result_page): why: curious | no_damage | price |
                  official | later | other, level: the answer's level. Once a page.
   check_offer    the report button under the answer came into view, once a page (level).
   Both carry fixed words only. */
(function () {
  "use strict";
  var seen = false;
  function watch() {
    if (seen || !("IntersectionObserver" in window)) return;
    var buy = document.querySelector(".vr-buy [data-check-order], .vr-claim [data-check-order]");
    if (!buy) return;
    var io = new IntersectionObserver(function (es) {
      if (seen || !es.some(function (e) { return e.isIntersecting; })) return;
      seen = true; io.disconnect();
      if (window.weTrack) weTrack("check_offer", { level: buy.getAttribute("data-level") || "" });
    });
    io.observe(buy);
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest(".vr-why [data-why]");
    if (!b) return;
    var box = b.closest(".vr-why");
    if (box.dataset.sent) return;
    box.dataset.sent = "1";
    Array.prototype.forEach.call(box.querySelectorAll("[data-why]"), function (x) {
      x.disabled = true; x.setAttribute("aria-pressed", x === b ? "true" : "false");
    });
    var done = box.querySelector(".vr-why-done");
    if (done) done.hidden = false;
    if (window.weTrack) weTrack("check_why", { why: b.getAttribute("data-why"), level: box.getAttribute("data-level") || "" });
  });
  function init() {
    watch();
    var body = document.querySelector(".vr-body[data-load]");
    if (body && "MutationObserver" in window) new MutationObserver(watch).observe(body, { childList: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
