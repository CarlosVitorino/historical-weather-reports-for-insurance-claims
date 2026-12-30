/* Phone base (docs/mobile-guide.md): the behaviour half of the shared phone components. Every block works without
   this file (stacked, all shown); with it, phones get tabs, a compare switch, "show all", a picture-strip counter
   and the action bar. The elements it adds are hidden above 640px by the CSS, so desktop is unchanged. */
(function () {
  "use strict";
  var lang = (document.documentElement.lang || "en").slice(0, 2);
  var T = {
    en: { all: "Show all {n}", more: "Show {n} more" },
    fr: { all: "Tout afficher ({n})", more: "Afficher {n} de plus" },
    nl: { all: "Alle {n} tonen", more: "Nog {n} tonen" }
  }[lang] || { all: "Show all {n}", more: "Show {n} more" };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  function seg(labels, onPick, first) {
    var bar = document.createElement("div");
    bar.className = "m-seg";
    bar.setAttribute("role", "tablist");
    labels.forEach(function (label, i) {
      var b = document.createElement("button");
      b.type = "button";
      b.setAttribute("role", "tab");
      b.textContent = label;
      b.setAttribute("aria-selected", String(i === (first || 0)));
      b.addEventListener("click", function () {
        $$("button", bar).forEach(function (x) { x.setAttribute("aria-selected", String(x === b)); });
        onPick(i);
      });
      bar.appendChild(b);
    });
    return bar;
  }

  /* Tabs: [data-tabs] holds 2 to 4 panels; each panel's label is its data-tab, else its h3. */
  $$("[data-tabs]").forEach(function (box) {
    var panels = Array.prototype.slice.call(box.children);
    if (panels.length < 2 || panels.length > 4) return;
    var labels = panels.map(function (p) {
      var h = p.querySelector("h3");
      return p.getAttribute("data-tab") || (h ? h.textContent : "");
    });
    function pick(i) { panels.forEach(function (p, k) { p.classList.toggle("m-on", k === i); }); }
    box.parentNode.insertBefore(seg(labels, pick), box);
    box.classList.add("m-tabs");
    pick(0);
  });

  /* Compare: first column, our column (.us) and one other, chosen with a switch above the table. */
  $$("table.compare").forEach(function (tbl) {
    var head = tbl.tHead && tbl.tHead.rows[0];
    if (!head) return;
    var others = [];
    Array.prototype.forEach.call(head.cells, function (c, i) { if (i > 0 && !c.classList.contains("us")) others.push(i); });
    if (others.length < 2) return;
    var labels = others.map(function (i) { return head.cells[i].textContent.replace(/\s*\(.*?\)\s*/g, " ").trim(); });
    function pick(k) {
      Array.prototype.forEach.call(tbl.rows, function (row) {
        others.forEach(function (i, j) { if (row.cells[i]) row.cells[i].classList.toggle("m-off", j !== k); });
      });
    }
    tbl.parentNode.insertBefore(seg(labels, pick), tbl);
    pick(0);
  });

  /* Show all: a list shows its first n items (data-more="n"; .faq lists show 4). */
  $$(".faq,[data-more]").forEach(function (list) {
    var n = parseInt(list.getAttribute("data-more") || "4", 10);
    var items = Array.prototype.slice.call(list.children).filter(function (x) { return x.tagName !== "SCRIPT"; });
    if (items.length <= n + 1) return;
    items.slice(n).forEach(function (x) { x.classList.add("m-hide"); });
    var b = document.createElement("button");
    b.type = "button";
    b.className = "m-showall";
    b.textContent = T.all.replace("{n}", items.length);
    b.addEventListener("click", function () {
      items.forEach(function (x) { x.classList.remove("m-hide"); });
      b.remove();
    });
    list.parentNode.insertBefore(b, list.nextSibling);
  });

  /* Picture strip: "2 / 5" and arrows under the one sideways scroller. */
  $$(".gallery,.md-pages").forEach(function (strip) {
    var n = strip.children.length;
    if (n < 2) return;
    var bar = document.createElement("div");
    bar.className = "m-count";
    bar.innerHTML = '<b></b><span><button type="button" aria-label="‹">‹</button><button type="button" aria-label="›">›</button></span>';
    var out = bar.querySelector("b");
    function step() { var c = strip.children[0]; return c.offsetWidth + 12; }
    function upd() { out.textContent = Math.min(n, Math.round(strip.scrollLeft / step()) + 1) + " / " + n; }
    $$("button", bar).forEach(function (b, i) {
      b.addEventListener("click", function () { strip.scrollBy({ left: (i ? 1 : -1) * step(), behavior: "smooth" }); });
    });
    strip.addEventListener("scroll", upd, { passive: true });
    strip.parentNode.insertBefore(bar, strip.nextSibling);
    upd();
  });

  /* Step form: [data-step-form] shows its first field and .step-next; the button opens .step-rest. Phones only:
     above 640px the CSS shows every field and hides the button. */
  $$("[data-step-form]").forEach(function (card) {
    var next = card.querySelector(".step-next");
    if (!next) return;
    next.addEventListener("click", function () {
      var first = card.querySelector("input:not([type=hidden])");
      if (first && !first.value.trim()) { first.focus(); first.reportValidity && first.setCustomValidity(""); return; }
      card.removeAttribute("data-step-form");
      window.dispatchEvent(new Event("resize"));   // the map was hidden: Leaflet measures it again
      var rest = card.querySelector(".step-rest");
      if (rest) rest.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  /* The hero's check form: a button in the closing band and the action bar both lead back to it. */
  var form = document.querySelector(".hero .qc");
  if (!form) return;
  document.documentElement.classList.add("m-hero-form");
  var btn = form.querySelector(".btn");
  var input = form.querySelector("input[name=address]");
  function goForm(e) {
    if (e) e.preventDefault();
    form.scrollIntoView({ behavior: "smooth", block: "center" });
    setTimeout(function () { if (input) input.focus({ preventScroll: true }); }, 450);
  }
  $$(".cta-check").forEach(function (band) {
    var j = document.createElement("button");
    j.type = "button";
    j.className = "btn btn-amber m-jump";
    j.textContent = btn ? btn.textContent : "";
    j.addEventListener("click", goForm);
    var w = band.querySelector(".wrap") || band;
    w.appendChild(j);
  });
  if (document.querySelector(".qc-sticky,.vr-sticky")) return;
  var note = document.querySelector(".hero .qc-under span");
  var bar = document.createElement("div");
  bar.className = "m-bar";
  bar.setAttribute("data-off", "");
  bar.innerHTML = "<div><b></b></div>";
  bar.querySelector("b").textContent = note ? note.textContent.replace(/[.!]$/, "") : "";
  var go = document.createElement("a");
  go.className = "btn btn-amber";
  go.href = "#";
  go.textContent = btn ? btn.textContent : "";
  go.addEventListener("click", goForm);
  bar.appendChild(go);
  document.body.appendChild(bar);
  var formGone = false, endIn = false;
  function show() {
    var typing = document.activeElement && /INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName);
    if (formGone && !endIn && !typing) bar.removeAttribute("data-off"); else bar.setAttribute("data-off", "");
  }
  if (!("IntersectionObserver" in window)) return;
  var formObs = new IntersectionObserver(function (es) {
    es.forEach(function (e) { formGone = !e.isIntersecting && e.boundingClientRect.top < 0; });
    show();
  });
  formObs.observe(form);
  var endObs = new IntersectionObserver(function (es) {
    endIn = es.some(function (e) { return e.isIntersecting; });
    show();
  });
  $$(".cta-check, footer").forEach(function (x) { endObs.observe(x); });
  document.addEventListener("focusin", show);
  document.addEventListener("focusout", function () { setTimeout(show, 50); });
})();
