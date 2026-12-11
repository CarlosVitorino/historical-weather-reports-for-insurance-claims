/* The free check form (wxreport/check.py): address suggestions, the point picked, and the bar that stays at the
   bottom of a phone screen once the check box has scrolled away. Several forms can share a page; each is set up once.
   Suggestions come from the order form's own endpoints (data-api: /api or /api/fr), which are rate limited. */
(function () {
  "use strict";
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
      if (!day.value) day.focus();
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
    form.addEventListener("submit", function (e) {
      if (!input.value.trim()) { e.preventDefault(); input.focus(); return; }
      if (!day.value) { e.preventDefault(); day.focus(); if (day.showPicker) try { day.showPicker(); } catch (x) {} }
    });
  }
  function sticky() {
    var bar = document.querySelector(".qc-sticky"), box = document.getElementById("qc-box");
    if (!bar || !box || bar.dataset.ready || !("IntersectionObserver" in window)) return;
    bar.dataset.ready = "1";
    new IntersectionObserver(function (es) { bar.hidden = es[0].isIntersecting; }).observe(box);
    bar.querySelector("a").addEventListener("click", function (e) {
      e.preventDefault(); box.scrollIntoView({ behavior: "smooth", block: "center" });
      var f = box.querySelector('input[name="address"]'); if (f) setTimeout(function () { f.focus(); }, 350);
    });
  }
  function init() {
    Array.prototype.forEach.call(document.querySelectorAll("form.qc"), setup); sticky();
    // Storm pages swap their storm card when another day is picked (storm-city.js): set up the new card's form.
    if (window.weCheckWatching || !("MutationObserver" in window)) return;
    window.weCheckWatching = true;
    new MutationObserver(function () {
      Array.prototype.forEach.call(document.querySelectorAll("form.qc:not([data-ready])"), setup);
      var bars = document.querySelectorAll(".qc-sticky");
      for (var i = 0; i < bars.length - 1; i++) bars[i].remove();   // the old card's bar
      sticky();
    }).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
