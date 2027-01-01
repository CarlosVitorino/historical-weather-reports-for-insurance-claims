/* Storm pages: find a town by name, postcode or position, and open its page (/api/fr/communes).
   "Autour de moi" asks the browser for the position only when pressed, and sends it rounded to about 1 km. */
(function () {
  "use strict";
  var form = document.querySelector("form[data-town-search]");
  if (!form || !window.fetch) return;
  var input = form.querySelector("input"), list = form.querySelector("ul"), near = form.querySelector(".st-near");
  var msg = form.querySelector(".st-msg"), items = [], active = -1, timer = null, seq = 0;
  var base = "/api/fr/communes?lang=" + form.dataset.lang + "&dep=" + encodeURIComponent(form.dataset.dep || "");

  function track(via) { if (window.weTrack) window.weTrack("town_search", { via: via }); }
  function say(key) { msg.textContent = key ? msg.getAttribute("data-" + key) : ""; msg.hidden = !key; }
  function close() { list.hidden = true; active = -1; input.setAttribute("aria-expanded", "false"); }
  function go(i, via) { if (items[i]) { track(via); location.href = items[i].url; } }
  function mark() {
    Array.prototype.forEach.call(list.children, function (li, i) { li.setAttribute("aria-selected", i === active ? "true" : "false"); });
  }
  function show() {
    list.textContent = "";
    items.forEach(function (it, i) {
      var li = document.createElement("li");
      li.setAttribute("role", "option"); li.textContent = it.label;
      li.addEventListener("mousedown", function (e) { e.preventDefault(); go(i, "name"); });
      list.appendChild(li);
    });
    list.hidden = !items.length; input.setAttribute("aria-expanded", items.length ? "true" : "false"); active = -1;
  }
  function look(q) {
    var n = ++seq;
    return fetch(base + "&q=" + encodeURIComponent(q)).then(function (r) { return r.json(); }).then(function (d) {
      if (n !== seq) return false;
      items = d.results || []; return true;
    });
  }
  input.addEventListener("input", function () {
    say(""); clearTimeout(timer);
    var q = input.value.trim();
    if (q.length < 2) { seq++; items = []; show(); return; }
    timer = setTimeout(function () { look(q).then(function (ok) { if (ok) show(); }).catch(function () {}); }, 180);
  });
  input.addEventListener("keydown", function (e) {
    if (list.hidden) return;
    if (e.key === "ArrowDown") { active = Math.min(active + 1, items.length - 1); mark(); e.preventDefault(); }
    else if (e.key === "ArrowUp") { active = Math.max(active - 1, 0); mark(); e.preventDefault(); }
    else if (e.key === "Escape") close();
  });
  input.addEventListener("blur", function () { setTimeout(close, 150); });
  form.addEventListener("submit", function (e) {          // Enter: the marked suggestion, else the first one
    e.preventDefault();
    var q = input.value.trim(), pick = Math.max(active, 0);
    clearTimeout(timer);
    if (!q) { input.focus(); return; }
    if (active >= 0) { go(active, "name"); return; }
    look(q).then(function (ok) { if (!ok) return; if (items.length) go(pick, "name"); else say("none"); })
      .catch(function () { form.submit(); });
  });

  if (!navigator.geolocation || !window.isSecureContext) return;
  near.hidden = false;
  near.addEventListener("click", function () {
    say(""); near.disabled = true;
    navigator.geolocation.getCurrentPosition(function (p) {
      fetch(base + "&lat=" + p.coords.latitude.toFixed(2) + "&lon=" + p.coords.longitude.toFixed(2))
        .then(function (r) { return r.json(); })
        .then(function (d) { items = d.results || []; near.disabled = false; if (items.length) go(0, "near"); else say("far"); })
        .catch(function () { near.disabled = false; say("far"); });
    }, function () { near.disabled = false; say("far"); }, { maximumAge: 600000, timeout: 10000 });
  });
})();
