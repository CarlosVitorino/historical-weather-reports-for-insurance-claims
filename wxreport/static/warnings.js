/* The /warnings page: a map and a list of the official warnings in force (Europe: MeteoAlarm, US: NWS).
   Data: /api/warnings.json (refreshed by the server every 15 minutes). Base maps: static/warnings/*.json.
   State lives in the address (?tab=us&r=CA,OR&h=wind&min=3&when=tomorrow&mode=list) so a filtered view can be shared. */
(function () {
  "use strict";
  var FILTER_ICON = '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M7 12h10M10 18h4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
  var CHEV = '<svg class="wn-chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';
  var root = document.getElementById("wn");
  if (!root) return;
  var T = JSON.parse(root.getAttribute("data-i18n"));
  var LANG = root.getAttribute("data-lang");
  var LOCALE = LANG === "fr" ? "fr-FR" : "en-US";
  var HZ_ORDER = ["wind", "rain", "storm", "snow", "cold", "heat", "flood", "coastal", "fog", "fire", "other"];
  var ICON = {
    wind: '<path d="M3 8h10a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h7"/>',
    rain: '<path d="M7 14a5 5 0 1 1 9.6-2A3.5 3.5 0 0 1 17 19H7a3 3 0 0 1 0-5"/><path d="M8 21l1-2M12 21l1-2M16 21l1-2"/>',
    storm: '<path d="M6 14a5 5 0 1 1 9.6-2A3.5 3.5 0 0 1 16 19"/><path d="M12 13l-3 5h4l-2 4"/>',
    snow: '<path d="M12 2v20M3.3 7l17.4 10M3.3 17L20.7 7M9 4l3 2 3-2M9 20l3-2 3 2"/>',
    cold: '<path d="M10 4a2 2 0 1 1 4 0v10a4 4 0 1 1-4 0z"/><circle cx="12" cy="17" r="1.5"/>',
    heat: '<circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2"/>',
    flood: '<path d="M2 16c2 0 2-1.5 4-1.5S8 16 10 16s2-1.5 4-1.5 2 1.5 4 1.5 2-1.5 4-1.5M2 20c2 0 2-1.5 4-1.5S8 20 10 20s2-1.5 4-1.5 2 1.5 4 1.5 2-1.5 4-1.5M5 12V7l7-4 7 4v5"/>',
    coastal: '<path d="M2 12c3 0 3-4 7-4 3 0 4 3 2 4-1.5.8 3 2 5 0s3-1 6 0M2 18c2 0 2-1.5 4-1.5S8 18 10 18s2-1.5 4-1.5 2 1.5 4 1.5 2-1.5 4-1.5"/>',
    fog: '<path d="M4 8h16M2 12h20M4 16h16M7 20h10"/>',
    fire: '<path d="M12 3c1 4 5 5 5 10a5 5 0 0 1-10 0c0-3 2-4 2-6 1 1 2 2 3 1-1-2 0-4 0-5z"/>',
    other: '<circle cx="12" cy="12" r="8"/><path d="M12 8v5M12 16v.5"/>'
  };
  function ic(h) { return '<svg class="wn-ic" viewBox="0 0 24 24" aria-hidden="true">' + (ICON[h] || ICON.other) + "</svg>"; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]; }); }
  function lvlName(tab, l) { return T.levels[tab][l]; }

  var WHENS = ["now", "today", "tomorrow", "3d", "5d", "past"];

  // -- state, kept in the address --------------------------------------------------------------------------------
  var q = new URLSearchParams(location.search);
  var st = {
    tab: q.get("tab") === "us" || q.get("tab") === "eu" ? q.get("tab") : root.getAttribute("data-tab"),
    when: WHENS.indexOf(q.get("when")) >= 0 ? q.get("when") : (q.get("view") === "ended" ? "past" : "today"),
    regions: new Set((q.get("r") || "").split(",").filter(Boolean)),
    haz: new Set((q.get("h") || "").split(",").filter(Boolean)),
    min: [2, 3, 4].indexOf(+q.get("min")) >= 0 ? +q.get("min") : 2,
    mode: q.get("mode") === "list" ? "list" : "map",
    search: "", shown: 48, sheet: false
  };
  function saveState() {
    var p = new URLSearchParams();
    if (st.tab !== root.getAttribute("data-tab")) p.set("tab", st.tab);
    if (st.when !== "today") p.set("when", st.when);
    if (st.mode === "list") p.set("mode", "list");
    if (st.regions.size) p.set("r", Array.from(st.regions).join(","));
    if (st.haz.size) p.set("h", Array.from(st.haz).join(","));
    if (st.min !== 2) p.set("min", st.min);
    var s = p.toString();
    history.replaceState(null, "", location.pathname + (s ? "?" + s : ""));
  }

  var DATA = null, MAPS = {};
  // A time window, in the reader's own days: a warning counts when it is in force at any moment of it.
  function dayStart(n) { var d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() + n); return d.getTime(); }
  function inWindow(r, w) {
    var now = Date.now(), a = r.onset ? Date.parse(r.onset) : now, b = r.ends ? Date.parse(r.ends) : Infinity;
    var win = {now: [now, now + 1], today: [now, dayStart(1)], tomorrow: [dayStart(1), dayStart(2)],
               "3d": [now, dayStart(3)], "5d": [now, dayStart(5)]}[w];
    return a < win[1] && b > win[0];
  }
  function rowsFor(tab, w) {
    if (!DATA) return [];
    return w === "past" ? DATA[tab].ended : DATA[tab].active.filter(function (r) { return inWindow(r, w); });
  }
  function rows() { return rowsFor(st.tab, st.when); }
  function filtered(ignoreRegions) {
    return rows().filter(function (r) {
      return r.level >= st.min && (!st.haz.size || st.haz.has(r.haz)) && (ignoreRegions || !st.regions.size || st.regions.has(r.region));
    });
  }
  function regionName(tab, code) {
    return (T.regions[tab] && T.regions[tab][code]) || code;
  }

  // -- times: the reader's own time zone -------------------------------------------------------------------------
  var fmtDay = new Intl.DateTimeFormat(LOCALE, {weekday: "short", day: "numeric", month: "short"});
  var fmtTime = new Intl.DateTimeFormat(LOCALE, {hour: "2-digit", minute: "2-digit"});
  var fmtTz = new Intl.DateTimeFormat(LOCALE, {timeZoneName: "short"});
  function when(s) {
    if (!s) return "";
    var d = new Date(s);
    return fmtDay.format(d) + " " + fmtTime.format(d);
  }
  function tzName() {
    var p = fmtTz.formatToParts(new Date()).filter(function (x) { return x.type === "timeZoneName"; })[0];
    return p ? p.value : "";
  }
  function localDate(s) {
    var d = new Date(s);
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }

  // -- report link: only on warnings that have ended, only where a report exists -----------------------------------
  function reportLink(r) {
    if (st.when !== "past") return "";
    var url = r.tab === "us" ? T.order.us : (r.region === "FR" ? T.order.fr : "");
    if (!url) return "";
    return '<a class="wn-rep" href="' + url + "?loss_date=" + localDate(r.onset || r.ends) + '">' + esc(T.report) + " →</a>";
  }

  // -- map ---------------------------------------------------------------------------------------------------------
  function mapSvg(list) {
    var m = MAPS[st.tab];
    if (!m) return '<div class="wn-maploading">' + esc(T.loading) + "</div>";
    var max = {}, n = {};
    list.forEach(function (r) { max[r.region] = Math.max(max[r.region] || 0, r.level); n[r.region] = (n[r.region] || 0) + 1; });
    var sel = st.regions;
    if (st.tab === "eu") {
      return '<svg viewBox="0 0 ' + m.w + " " + m.h + '" role="img" aria-label="' + esc(T.mapLabel.eu) + '"><rect class="wn-sea" width="' + m.w + '" height="' + m.h + '"/>' +
        m.countries.map(function (c) {
          if (!c.code) return '<path class="wn-land wn-out" d="' + c.d + '"/>';
          return '<path class="wn-land k' + (max[c.code] || 0) + (sel.has(c.code) ? " sel" : "") + (sel.size && !sel.has(c.code) ? " dim" : "") +
            '" d="' + c.d + '" data-c="' + c.code + '" data-n="' + (n[c.code] || 0) + '" data-l="' + (max[c.code] || 0) + '"/>';
        }).join("") + "</svg>";
    }
    var zl = {}, zev = {};
    list.forEach(function (r) {
      r.zones.forEach(function (z) {
        if (!(z in zl) || zl[z] < r.level) zl[z] = r.level;
        (zev[z] = zev[z] || {})[r.title] = 1;
      });
    });
    var zones = Object.keys(zl).filter(function (z) { return DATA.zones[z]; }).sort(function (a, b) { return zl[a] - zl[b]; });
    return '<svg viewBox="0 0 ' + m.w + " " + m.h + '" role="img" aria-label="' + esc(T.mapLabel.us) + '">' +
      m.states.map(function (s) {
        return '<path class="wn-land' + (sel.has(s.code) ? " sel" : "") + '" d="' + s.d + '" data-c="' + s.code + '" data-n="' + (n[s.code] || 0) + '" data-l="' + (max[s.code] || 0) + '"/>';
      }).join("") +
      '<g class="wn-zones' + (sel.size ? " has-sel" : "") + '">' + zones.map(function (z) {
        var s = z.slice(0, 2);
        return '<path class="wn-zone k' + zl[z] + (sel.size && !sel.has(s) ? " dim" : "") + '" d="' + DATA.zones[z] + '" data-c="' + s + '" data-z="' + z +
          '" data-n="1" data-l="' + zl[z] + '" data-ev="' + esc(Object.keys(zev[z]).join(", ")) + '"/>';
      }).join("") + "</g>" +
      '<path class="wn-borders" d="' + m.borders + '"/>' +
      m.states.filter(function (s) { return sel.has(s.code); }).map(function (s) { return '<path class="wn-selline" d="' + s.d + '"/>'; }).join("") + "</svg>";
  }

  // -- sidebar ---------------------------------------------------------------------------------------------------
  function radio(name, value, on, label, extra) {
    return '<label class="wn-opt"><input type="radio" name="wn-' + name + '" data-' + name + '="' + value + '"' + (on ? " checked" : "") + ">" +
      (extra || "") + "<span>" + label + "</span></label>";
  }
  function whenGrid() {
    var n = {};
    WHENS.forEach(function (w) { n[w] = rowsFor(st.tab, w).length; });
    // Only offer the longer windows when the services have issued anything that far ahead.
    var shown = WHENS.filter(function (w) { return w !== "5d" || n["5d"] > n["3d"] || st.when === "5d"; });
    return '<div class="wn-when" role="radiogroup">' + shown.map(function (w) {
      return '<button type="button" role="radio" aria-checked="' + (st.when === w) + '" class="' + (st.when === w ? "on" : "") + '" data-when="' + w + '"' +
        (!n[w] && st.when !== w ? " disabled" : "") + ">" + esc(T.whens[w]) + "<small>" + n[w] + "</small></button>";
    }).join("") + "</div>";
  }
  function sidebar(all) {
    var hc = {}, counts = {}, max = {};
    all.forEach(function (r) {
      hc[r.haz] = (hc[r.haz] || 0) + 1;
      counts[r.region] = (counts[r.region] || 0) + 1;
      max[r.region] = Math.max(max[r.region] || 0, r.level);
    });
    var codes = Object.keys(T.regions[st.tab]).filter(function (c) { return counts[c] || st.regions.has(c); }).sort(function (a, b) {
      return (counts[b] || 0) - (counts[a] || 0) || regionName(st.tab, a).localeCompare(regionName(st.tab, b), LOCALE);
    });
    var s = st.search.toLowerCase();
    var regionOpts = codes.filter(function (c) { return !s || regionName(st.tab, c).toLowerCase().indexOf(s) >= 0 || c.toLowerCase() === s; }).map(function (c) {
      return '<label class="wn-opt"><input type="checkbox" data-pick="' + c + '"' + (st.regions.has(c) ? " checked" : "") + ">" +
        '<i class="wn-lv k' + (max[c] || 0) + '"></i><span>' + esc(regionName(st.tab, c)) + '</span><span class="n">' + (counts[c] || 0) + "</span></label>";
    }).join("");
    var active = st.haz.size + st.regions.size + (st.min !== 2 ? 1 : 0);
    return '<aside class="wn-side' + (st.sheet ? " open" : "") + '" aria-label="' + esc(T.filters) + '">' +
      '<div class="wn-sideh"><b>' + esc(T.filters) + '</b><button type="button" class="wn-close" data-sheet="0" aria-label="' + esc(T.close) + '">×</button></div>' +
      '<h4>' + esc(T.show) + "</h4>" +
      '<div class="wn-seg"><button type="button" class="' + (st.mode === "map" ? "on" : "") + '" data-mode="map">' + esc(T.mode.map) + '</button><button type="button" class="' + (st.mode === "list" ? "on" : "") + '" data-mode="list">' + esc(T.mode.list) + "</button></div>" +
      '<h4>' + esc(T.when) + "</h4>" + whenGrid() +
      '<h4>' + esc(T.hazard) + "</h4>" +
      HZ_ORDER.filter(function (h) { return hc[h] || st.haz.has(h); }).map(function (h) {
        return '<label class="wn-opt"><input type="checkbox" data-h="' + h + '"' + (st.haz.has(h) ? " checked" : "") + ">" + ic(h) + "<span>" + esc(T.hazards[h]) + '</span><span class="n">' + (hc[h] || 0) + "</span></label>";
      }).join("") +
      '<h4>' + esc(T.level) + "</h4>" +
      [2, 3, 4].map(function (l) { return radio("min", l, st.min === l, esc(lvlName(st.tab, l)) + (l < 4 ? " " + esc(T.andUp) : ""), '<i class="wn-lv k' + l + '"></i>'); }).join("") +
      '<h4>' + esc(T.pick.title[st.tab]) + (st.regions.size ? ' <button type="button" class="wn-link" data-pclear>' + esc(T.pick.clear) + "</button>" : "") + "</h4>" +
      (codes.length > 8 ? '<input type="search" class="wn-psearch" placeholder="' + esc(T.pick.search[st.tab]) + '" value="' + esc(st.search) + '" data-psearch>' : "") +
      '<div class="wn-regions">' + (regionOpts || '<p class="wn-empty">' + esc(T.none) + "</p>") + "</div>" +
      '<div class="wn-sidef"><button type="button" class="btn btn-navy" data-sheet="0">' + esc(T.seeResults.replace("{n}", filtered(false).length)) + "</button></div>" +
      "</aside>" +
      '<div class="wn-mbar"><button type="button" class="btn btn-navy wn-filterbtn" data-sheet="1">' + FILTER_ICON + esc(T.filters) + (active ? ' <span class="wn-badge">' + active + "</span>" : "") + "</button>" +
      '<div class="wn-seg"><button type="button" class="' + (st.mode === "map" ? "on" : "") + '" data-mode="map">' + esc(T.mode.map) + '</button><button type="button" class="' + (st.mode === "list" ? "on" : "") + '" data-mode="list">' + esc(T.mode.list) + "</button></div></div>";
  }

  // -- list: grouped by state or country, one line per warning, the official text one tap away --------------------
  var fmtShort = new Intl.DateTimeFormat(LOCALE, {weekday: "short", hour: "2-digit", minute: "2-digit"});
  function short(s) { return s ? fmtShort.format(new Date(s)) : ""; }
  function timing(r) {
    var now = Date.now(), a = r.onset ? Date.parse(r.onset) : now;
    if (st.when === "past") return esc(T.ended) + " " + short(r.ends);
    if (a > now) return esc(T.starts) + " " + short(r.onset);
    return r.ends ? esc(T.until) + " " + short(r.ends) : "";
  }
  // The services issue one warning per district: the same warning over twelve districts becomes one line.
  function merge(list) {
    var by = {}, out = [];
    list.forEach(function (r) {
      var k = [r.region, r.title, r.level, r.onset, r.ends].join("|");
      if (!by[k]) { by[k] = {r: r, areas: []}; out.push(by[k]); }
      r.area.split("; ").forEach(function (a) {
        if (r.tab === "us") a = a.replace(new RegExp(", " + r.region + "$"), "");   // "Baker, FL" in the Florida group
        if (a && by[k].areas.indexOf(a) < 0) by[k].areas.push(a);
      });
    });
    return out;
  }
  function row(m) {
    var r = m.r, areas = m.areas.join(", ");
    var host = (r.url.match(/^https?:\/\/(?:www\.)?([^\/]+)/) || [])[1] || "";
    return '<details class="wn-row"><summary><i class="wn-bar k' + r.level + '" title="' + esc(lvlName(r.tab, r.level)) + '"></i>' + ic(r.haz) +
      '<div class="wn-rt"><b>' + esc(r.title) + "</b><span>" + esc(areas) + "</span></div>" +
      '<div class="wn-tm">' + timing(r) + "</div>" + CHEV + "</summary>" +
      '<div class="wn-det">' + (m.areas.length > 3 ? '<p class="wn-areas">' + esc(areas) + "</p>" : "") + (r.text ? "<p>" + esc(r.text) + "</p>" : "") +
      '<p class="wn-by"><span class="wn-pill k' + r.level + '">' + esc(lvlName(r.tab, r.level)) + "</span> " + when(r.onset) + " → " + when(r.ends) + " · " + esc(r.sender) + "</p>" +
      '<div class="wn-acts">' + (r.url ? '<a href="' + esc(r.url) + '" target="_blank" rel="noopener nofollow">' + esc(T.official) + " · " + esc(host) + " ↗</a>" : "") + reportLink(r) + "</div></div></details>";
  }
  function listHtml(list) {
    if (!list.length) return '<div class="wn-list"><p class="wn-more">' + esc(st.when === "past" ? T.emptyEnded : T.empty) + "</p></div>";
    var groups = {}, order = [];
    list.forEach(function (r) { if (!groups[r.region]) { groups[r.region] = []; order.push(r.region); } groups[r.region].push(r); });
    order.sort(function (a, b) {
      var ma = Math.max.apply(null, groups[a].map(function (r) { return r.level; })), mb = Math.max.apply(null, groups[b].map(function (r) { return r.level; }));
      return mb - ma || groups[b].length - groups[a].length;
    });
    var out = "", left = st.shown, total = 0;
    order.forEach(function (c) {
      var g = merge(groups[c].slice().sort(function (a, b) { return b.level - a.level || String(a.onset).localeCompare(String(b.onset)); }));
      total += g.length;
      if (left <= 0) return;
      out += '<div class="wn-grp">' + esc(regionName(st.tab, c)) + '<span class="n">' + esc(T.count.replace("{n}", groups[c].length)) + "</span></div>" +
        g.slice(0, left).map(row).join("");
      left -= g.length;
    });
    var more = total > st.shown ? '<div class="wn-more"><button type="button" class="wn-chip" data-more>' + esc(T.more.replace("{n}", total - st.shown)) + "</button></div>" : "";
    return '<div class="wn-list">' + out + more + "</div>";
  }

  // -- page ---------------------------------------------------------------------------------------------------------
  var body = root.querySelector(".wn-body");
  var lastKey = "";
  function render() {
    if (!DATA) return;
    var key = [st.tab, st.when, Array.from(st.regions).join(), Array.from(st.haz).join(), st.min].join("|");
    if (key !== lastKey) { st.shown = 48; lastKey = key; }
    var all = rows();
    var base = filtered(true);
    var list = filtered(false);
    root.querySelectorAll("[data-tab]").forEach(function (b) { b.classList.toggle("on", b.getAttribute("data-tab") === st.tab); b.setAttribute("aria-selected", b.getAttribute("data-tab") === st.tab); });
    var stale = st.tab === "us" ? DATA.us.ok === false : Object.keys(DATA.eu.countries || {}).filter(function (k) { return DATA.eu.countries[k] !== "ok"; });
    var staleNote = (stale === true || (stale.length && stale.length > 0))
      ? '<p class="wn-stale">' + esc(stale === true ? T.stale.us : T.stale.eu.replace("{list}", stale.map(function (c) { return regionName("eu", c); }).join(", "))) + "</p>" : "";

    var head = (st.regions.size ? Array.from(st.regions).map(function (c) { return regionName(st.tab, c); }).join(", ") : T.pick.all[st.tab]) + " · " + T.count.replace("{n}", list.length);
    var main;
    if (st.mode === "map") {
      main = '<div class="wn-map"><div class="wn-mapin">' + mapSvg(base) + '<div class="wn-tip" hidden></div>' +
        '<div class="wn-hint">' + esc(T.hint[st.tab]) + "</div></div>" +
        '<div class="wn-legend">' + [2, 3, 4].map(function (l) { return '<span><i class="wn-lv k' + l + '"></i>' + esc(lvlName(st.tab, l)) + "</span>"; }).join("") +
        '<button type="button" class="wn-link" data-mode="list">' + esc(T.seeList.replace("{n}", list.length)) + " →</button></div></div>";
    } else {
      main = listHtml(list);
    }
    body.innerHTML = '<div class="wn-layout">' + sidebar(all) + '<div class="wn-main">' +
      '<div class="wn-mainh"><b>' + esc(head) + "</b><span>" + esc(T.times.replace("{tz}", tzName())) + "</span></div>" + staleNote +
      (st.when === "past" ? '<p class="wn-endnote">' + esc(T.endNote[st.tab]) + "</p>" : "") + main + "</div></div>";
    bind();
    saveState();
  }

  function bind() {
    function on(sel, ev, fn) { body.querySelectorAll(sel).forEach(function (el) { el[ev] = function (e) { fn(el, e); }; }); }
    on("[data-more]", "onclick", function () { st.shown += 48; render(); });
    on("[data-mode]", "onclick", function (b) { st.mode = b.getAttribute("data-mode"); render(); window.scrollTo({top: root.offsetTop - 70, behavior: "smooth"}); });
    on("[data-when]", "onclick", function (b) { st.when = b.getAttribute("data-when"); render(); });
    on("[data-min]", "onchange", function (b) { st.min = +b.getAttribute("data-min"); render(); });
    on("[data-h]", "onchange", function (b) { var h = b.getAttribute("data-h"); b.checked ? st.haz.add(h) : st.haz.delete(h); render(); });
    on("[data-pick]", "onchange", function (b) { var k = b.getAttribute("data-pick"); b.checked ? st.regions.add(k) : st.regions.delete(k); render(); });
    on("[data-pclear]", "onclick", function () { st.regions.clear(); render(); });
    on("[data-sheet]", "onclick", function (b) { st.sheet = b.getAttribute("data-sheet") === "1"; document.body.style.overflow = st.sheet ? "hidden" : ""; render(); });
    var ps = body.querySelector("[data-psearch]");
    if (ps) ps.oninput = function () { st.search = ps.value; var pos = ps.selectionStart; render(); var n = body.querySelector("[data-psearch]"); n.focus(); n.setSelectionRange(pos, pos); };
    var box = body.querySelector(".wn-mapin"), tip = body.querySelector(".wn-tip");
    if (!box) return;
    box.querySelectorAll("[data-c]").forEach(function (p) {
      p.onmousemove = function (e) {
        var r = box.getBoundingClientRect(), l = +p.getAttribute("data-l"), n = +p.getAttribute("data-n");
        var z = p.getAttribute("data-z"), name = regionName(st.tab, p.getAttribute("data-c"));
        tip.innerHTML = "<b>" + esc(name) + "</b>" + (z ? esc(p.getAttribute("data-ev")) : (n ? esc(T.count.replace("{n}", n)) + (l ? " · " + esc(T.highest) + " " + esc(lvlName(st.tab, l)) : "") : esc(T.noneHere)));
        tip.hidden = false;
        tip.style.left = Math.min(e.clientX - r.left + 14, r.width - 230) + "px";
        tip.style.top = (e.clientY - r.top + 14) + "px";
      };
      p.onmouseleave = function () { tip.hidden = true; };
      p.onclick = function () { var c = p.getAttribute("data-c"); st.regions.has(c) ? st.regions.delete(c) : st.regions.add(c); render(); };
    });
  }

  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && st.sheet) { st.sheet = false; document.body.style.overflow = ""; render(); } });
  root.querySelectorAll("[data-tab]").forEach(function (b) {
    b.onclick = function () { if (st.tab === b.getAttribute("data-tab")) return; st.tab = b.getAttribute("data-tab"); st.regions.clear(); st.haz.clear(); st.min = 2; st.search = ""; render(); };
  });

  function getJSON(url) { return fetch(url, {credentials: "same-origin"}).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  getJSON(root.getAttribute("data-src")).then(function (d) {
    DATA = d;
    render();
  }).catch(function () { body.innerHTML = '<p class="wn-stale">' + esc(T.failed) + "</p>"; });
  getJSON(root.getAttribute("data-map-eu")).then(function (m) { MAPS.eu = m; render(); });
  getJSON(root.getAttribute("data-map-us")).then(function (m) { MAPS.us = m; render(); });
})();
