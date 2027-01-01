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
  var LOCALE = T.locale || (LANG === "fr" ? "fr-FR" : "en-US");
  var MARKET = root.getAttribute("data-market") || "";   // "be" on the Belgian site's page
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
  function cnt(n) { return (n === 1 ? T.countOne : T.count).replace("{n}", n); }
  function lvlName(tab, l) { return T.levels[tab][l]; }

  // When, in two tabs. Coming: one day at a time (today, tomorrow, then each later day the services have issued
  // warnings for) or all of them together. Ended: the warnings that ended on one of the last days (e0 is today,
  // e1 yesterday...) or all of the last 3 days together ("past").
  var WHENS = ["today", "tomorrow", "d2", "d3", "d4", "d5", "d6", "all", "past", "e0", "e1", "e2", "e3"];
  function isPast(w) { return w === "past" || /^e\d$/.test(w); }
  var OLD_WHEN = {now: "today", next: "all", "3d": "all", "5d": "all"};
  var REGION = root.getAttribute("data-region") || "";

  // -- state, kept in the address --------------------------------------------------------------------------------
  var q = new URLSearchParams(location.search);
  // Time zone: the browser's own unless the reader picked another (kept in the address and in this browser).
  var BROWSER_TZ = (function () { try { return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC"; } catch (e) { return "UTC"; } })();
  function validTz(z) { if (!z) return ""; try { new Intl.DateTimeFormat("en-US", {timeZone: z}); return z; } catch (e) { return ""; } }
  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); if (v) localStorage.setItem(k, v); else localStorage.removeItem(k); } catch (e) { return null; } }
  var st = {
    tab: q.get("tab") === "us" || q.get("tab") === "eu" ? q.get("tab") : root.getAttribute("data-tab"),
    when: WHENS.indexOf(q.get("when")) >= 0 ? q.get("when") : (OLD_WHEN[q.get("when")] || (q.get("view") === "ended" ? "past" : "today")),
    haz: new Set((q.get("h") || "").split(",").filter(Boolean)),
    min: [2, 3, 4].indexOf(+q.get("min")) >= 0 ? +q.get("min") : 2,
    mode: REGION || q.get("mode") === "list" ? "list" : "map",
    shown: 48, sheet: false, area: "",
    tz: validTz(q.get("tz")) || validTz(store("wn-tz")) || BROWSER_TZ
  };
  function saveState() {
    var p = new URLSearchParams();
    if (st.tab !== root.getAttribute("data-tab") && !REGION) p.set("tab", st.tab);
    if (st.when !== "today") p.set("when", st.when);
    if (st.mode === "list" && !REGION) p.set("mode", "list");
    if (st.haz.size) p.set("h", Array.from(st.haz).join(","));
    if (st.min !== 2) p.set("min", st.min);
    if (st.tz !== BROWSER_TZ) p.set("tz", st.tz);
    var s = p.toString();
    history.replaceState(null, "", location.pathname + (s ? "?" + s : ""));
  }

  var DATA = null, MAPS = {};
  // A time window, in the reader's own days: a warning counts when it is in force at any moment of it.
  // Midnight starting the day n days from today, in the chosen time zone.
  function tzParts(t) {
    var o = {};
    fmtParts.formatToParts(new Date(t)).forEach(function (x) { o[x.type] = +x.value; });
    return o;
  }
  function tzOffset(t) { var o = tzParts(t); return Date.UTC(o.year, o.month - 1, o.day, o.hour % 24, o.minute, o.second) - Math.floor(t / 1000) * 1000; }
  function dayStart(n) {
    var o = tzParts(Date.now()), wall = Date.UTC(o.year, o.month - 1, o.day + n), t = wall - tzOffset(wall);
    return wall - tzOffset(t);
  }
  function inWindow(r, w) {
    var now = Date.now(), a = r.onset ? Date.parse(r.onset) : now, b = r.ends ? Date.parse(r.ends) : Infinity;
    var n = w === "today" ? 0 : w === "tomorrow" ? 1 : /^d\d$/.test(w) ? +w[1] : -1;
    var win = n === 0 ? [now, dayStart(1)] : n > 0 ? [dayStart(n), dayStart(n + 1)] : [now, Infinity];
    return a < win[1] && b > win[0];
  }
  function endedOn(r, w) {
    if (w === "past") return true;
    var e = r.ends ? Date.parse(r.ends) : 0, n = -w[1];
    return e >= dayStart(n) && e < dayStart(n + 1);
  }
  function rowsFor(tab, w) {
    if (!DATA) return [];
    return (isPast(w) ? DATA[tab].ended.filter(function (r) { return endedOn(r, w); }) : DATA[tab].active.filter(function (r) { return inWindow(r, w); }))
      .filter(function (r) { return !REGION || r.region === REGION; });
  }
  function rows() { return rowsFor(st.tab, st.when); }
  function filtered(ignoreArea) {
    return rows().filter(function (r) {
      return r.level >= st.min && (!st.haz.size || st.haz.has(r.haz)) && (ignoreArea || !st.area || r.zones.indexOf(st.area) >= 0 || r.id === st.area);
    });
  }
  // A state's or country's own page, keeping the reader's filters.
  function filterQuery() {
    var p = new URLSearchParams();
    if (st.when !== "today") p.set("when", st.when);
    if (st.haz.size) p.set("h", Array.from(st.haz).join(","));
    if (st.min !== 2) p.set("min", st.min);
    if (st.tz !== BROWSER_TZ) p.set("tz", st.tz);
    var s = p.toString();
    return s ? "?" + s : "";
  }
  function regionHref(tab, code) { return T.paths[tab][code] + filterQuery(); }
  function homeHref() {
    var q = filterQuery(), tabQ = st.tab !== (LANG === "fr" ? "eu" : "us") ? "tab=" + st.tab : "";
    return T.home + (q ? q + (tabQ ? "&" + tabQ : "") : (tabQ ? "?" + tabQ : ""));
  }
  function regionName(tab, code) {
    return (T.regions[tab] && T.regions[tab][code]) || code;
  }

  // -- times: in the chosen time zone ----------------------------------------------------------------------------
  var fmtDay, fmtTime, fmtTz, fmtParts, fmtWDay, fmtWeekdayShort, fmtDayNum, fmtShort;
  function makeFormats() {
    function f(o) { o.timeZone = st.tz; return new Intl.DateTimeFormat(LOCALE, o); }
    fmtDay = f({weekday: "short", day: "numeric", month: "short"});
    fmtTime = f({hour: "2-digit", minute: "2-digit"});
    fmtTz = f({timeZoneName: "short"});
    fmtParts = new Intl.DateTimeFormat("en-US", {timeZone: st.tz, hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric", minute: "numeric", second: "numeric"});
    fmtWDay = f({weekday: "short", day: "numeric", month: "short"});
    fmtWeekdayShort = f({weekday: "short"});
    fmtDayNum = f({day: "numeric"});
    fmtShort = f({weekday: "short", hour: "2-digit", minute: "2-digit"});
  }
  makeFormats();
  function when(s) {
    if (!s) return "";
    var d = new Date(s);
    return fmtDay.format(d) + " " + fmtTime.format(d);
  }
  function tzName(z) {
    var f = z ? new Intl.DateTimeFormat(LOCALE, {timeZone: z, timeZoneName: "short"}) : fmtTz;
    var p = f.formatToParts(new Date()).filter(function (x) { return x.type === "timeZoneName"; })[0];
    return p ? p.value : "";
  }
  function localDate(s) {
    var o = tzParts(Date.parse(s));
    return o.year + "-" + String(o.month).padStart(2, "0") + "-" + String(o.day).padStart(2, "0");
  }
  // The picker: the reader's own zone first, then UTC and the main US and European zones.
  var TZ_GROUPS = [
    ["us", ["America/New_York", "America/Chicago", "America/Denver", "America/Phoenix", "America/Los_Angeles", "America/Anchorage", "Pacific/Honolulu", "America/Puerto_Rico"]],
    ["eu", ["Atlantic/Azores", "Europe/Lisbon", "Europe/London", "Europe/Paris", "Europe/Berlin", "Europe/Madrid", "Europe/Rome", "Europe/Warsaw", "Europe/Helsinki", "Europe/Athens", "Europe/Bucharest", "Europe/Istanbul", "Asia/Jerusalem"]]
  ];
  function tzLabel(z) { return z === "UTC" ? "UTC" : z.split("/").pop().replace(/_/g, " ") + " (" + tzName(z) + ")"; }
  function tzPicker() {
    function opt(z, label) { return '<option value="' + esc(z) + '"' + (z === st.tz ? " selected" : "") + ">" + esc(label || tzLabel(z)) + "</option>"; }
    var known = ["UTC"].concat(TZ_GROUPS[0][1], TZ_GROUPS[1][1]);
    var html = opt(BROWSER_TZ, T.tzMine.replace("{tz}", tzLabel(BROWSER_TZ)));
    if (known.indexOf(st.tz) < 0 && st.tz !== BROWSER_TZ) html += opt(st.tz);
    html += (BROWSER_TZ === "UTC" ? "" : opt("UTC")) + TZ_GROUPS.map(function (g) {
      return '<optgroup label="' + esc(T.tzGroups[g[0]]) + '">' + g[1].filter(function (z) { return z !== BROWSER_TZ; }).map(function (z) { return opt(z); }).join("") + "</optgroup>";
    }).join("");
    return '<label class="wn-tz">' + esc(T.timesIn) + ' <span class="wn-tzsel"><select data-tz aria-label="' + esc(T.tzPick) + '">' + html + "</select>" + esc(tzName()) + "</span></label>";
  }

  // -- report link: only on warnings that have ended, only where a report exists -----------------------------------
  function reportLink(r) {
    if (!isPast(st.when)) return "";
    var url = r.tab === "us" ? T.order.us : (r.region === "FR" ? T.order.fr : (r.region === "BE" ? T.order.be : ""));
    if (!url) return "";
    return '<a class="wn-rep" href="' + url + "?loss_date=" + localDate(r.onset || r.ends) + '">' + esc(T.report) + " →</a>";
  }

  // -- map ---------------------------------------------------------------------------------------------------------
  function mapSvg(list) {
    var m = MAPS[st.tab];
    if (!m) return '<div class="wn-maploading">' + esc(T.loading) + "</div>";
    var max = {}, n = {};
    list.forEach(function (r) { max[r.region] = Math.max(max[r.region] || 0, r.level); n[r.region] = (n[r.region] || 0) + 1; });
    var sel = new Set();
    if (st.tab === "eu") {
      return '<svg viewBox="0 0 ' + m.w + " " + m.h + '" role="img" aria-label="' + esc(T.mapLabel.eu) + '"><rect class="wn-sea" width="' + m.w + '" height="' + m.h + '"/>' +
        m.countries.map(function (c) {
          if (!c.code) return '<path class="wn-land wn-out" d="' + c.d + '"/>';
          var path = '<path class="wn-land k' + (max[c.code] || 0) + '" d="' + c.d + '" data-c="' + c.code + '" data-n="' + (n[c.code] || 0) + '" data-l="' + (max[c.code] || 0) + '"/>';
          return T.paths.eu[c.code] ? '<a href="' + esc(regionHref("eu", c.code)) + '" aria-label="' + esc(regionName("eu", c.code)) + '">' + path + "</a>" : path;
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
        return '<a href="' + esc(regionHref("us", s.code)) + '" aria-label="' + esc(regionName("us", s.code)) + '"><path class="wn-land" d="' + s.d + '" data-c="' + s.code + '" data-n="' + (n[s.code] || 0) + '" data-l="' + (max[s.code] || 0) + '"/></a>';
      }).join("") +
      '<g class="wn-zones' + (sel.size ? " has-sel" : "") + '">' + zones.map(function (z) {
        var s = z.slice(0, 2);
        return '<path class="wn-zone k' + zl[z] + (sel.size && !sel.has(s) ? " dim" : "") + '" d="' + DATA.zones[z] + '" data-c="' + s + '" data-z="' + z +
          '" data-n="1" data-l="' + zl[z] + '" data-ev="' + esc(Object.keys(zev[z]).join(", ")) + '"/>';
      }).join("") + "</g>" +
      '<path class="wn-borders" d="' + m.borders + '"/>' +
      m.states.filter(function (s) { return sel.has(s.code); }).map(function (s) { return '<path class="wn-selline" d="' + s.d + '"/>'; }).join("") + "</svg>";
  }

  // -- a European country's own map: its MeteoAlarm warning areas, coloured by the highest warning in each --------
  var AREA_MAP = root.getAttribute("data-map-area"), areaMap = null;
  function countryMap(list) {
    if (!areaMap) return "";
    var lv = {}, ev = {}, polys = [];
    var names = {}, byName = {};
    areaMap.areas.forEach(function (a) { names[a.c] = a.n; if (a.n) byName[a.n.toLowerCase()] = a.c; });
    list.forEach(function (r) {
      // Rows saved before the areas were recorded: find the area by its name.
      var zones = r.zones && r.zones.length ? r.zones : (byName[String(r.area).toLowerCase()] ? [byName[String(r.area).toLowerCase()]] : []);
      zones.forEach(function (z) { lv[z] = Math.max(lv[z] || 0, r.level); (ev[z] = ev[z] || {})[r.title] = 1; });
      if (r.poly) polys.push(r);
    });
    var svg = '<svg viewBox="0 0 ' + areaMap.w + " " + areaMap.h + '" role="img" aria-label="' + esc(T.areaMapLabel) + '">' +
      areaMap.areas.filter(function (a) { return !a.sea || lv[a.c]; }).sort(function (a, b) { return (a.sea ? 0 : 1) - (b.sea ? 0 : 1); }).map(function (a) {
        if (a.outline) return '<path class="wn-land wn-base" d="' + a.d + '"/>';
        return '<path class="wn-land wn-area k' + (lv[a.c] || 0) + (st.area === a.c ? " sel" : "") + (st.area && st.area !== a.c ? " dim" : "") + '" d="' + a.d +
          '" data-a="' + a.c + '" data-name="' + esc(a.n) + '" data-ev="' + esc(Object.keys(ev[a.c] || {}).join(", ")) + '"/>';
      }).join("") +
      polys.sort(function (a, b) { return a.level - b.level; }).map(function (r) {
        return '<path class="wn-zone k' + r.level + (st.area && st.area !== r.id ? " dim" : "") + '" d="' + r.poly + '" data-a="' + esc(r.id) + '" data-name="' + esc(r.area) + '" data-ev="' + esc(r.title) + '"/>';
      }).join("") + "</svg>";
    var chip = st.area ? '<span class="wn-areachip">' + esc(names[st.area] || (list.filter(function (r) { return r.id === st.area; })[0] || {}).area || "") +
      ' <button type="button" class="wn-link" data-area="">' + esc(T.allAreas) + "</button></span>" : '<span class="wn-hint2">' + esc(T.areaHint) + "</span>";
    return '<div class="wn-map wn-cmap"><div class="wn-mapin">' + svg + '<div class="wn-tip" hidden></div></div>' +
      '<div class="wn-legend">' + [2, 3, 4].map(function (l) { return '<span><i class="wn-lv k' + l + '"></i>' + esc(lvlName(st.tab, l)) + "</span>"; }).join("") + chip + "</div></div>";
  }

  // -- sidebar ---------------------------------------------------------------------------------------------------
  // Two tabs, Coming and Ended, over one strip of day cards that ends with an "All" card.
  function dayCell(w, d, n, extra) {
    var day = new Date(dayStart(d));
    return '<button type="button" class="' + (st.when === w ? "on" : "") + (n ? "" : " zero") + (d === 0 ? " today" : "") + (extra || "") + '" data-when="' + w + '" title="' + esc(fmtWDay.format(day)) + '">' +
      "<small>" + esc(fmtWeekdayShort.format(day).replace(".", "")) + "</small><b>" + fmtDayNum.format(day) + "</b></button>";
  }
  function allCell(w, days, extra) {
    return '<button type="button" class="wn-dall' + (st.when === w ? " on" : "") + (extra || "") + '" data-when="' + w + '" title="' + esc(w === "past" ? T.whens.past : T.whens.all) + '">' +
      "<small>" + esc(T.allShort) + "</small><b>" + esc(T.nDays.replace("{n}", days)) + "</b></button>";
  }
  function whenGrid() {
    var past = isPast(st.when), cells = "", k = 0;
    if (past) {
      var first = rowsFor(st.tab, "e3").length ? 3 : 2;
      for (var e = first; e >= 0; e--) { cells += dayCell("e" + e, -e, rowsFor(st.tab, "e" + e).length, " past"); k++; }
      cells += allCell("past", 3, " past");
    } else {
      var last = 1;
      [2, 3, 4, 5, 6].forEach(function (d) { if (rowsFor(st.tab, "d" + d).length) last = d; });
      for (var d = 0; d <= last; d++) { var w = d === 0 ? "today" : d === 1 ? "tomorrow" : "d" + d; cells += dayCell(w, d, rowsFor(st.tab, w).length); k++; }
      cells += allCell("all", last + 1);
    }
    return '<div class="wn-wtabs" role="tablist"><button type="button" role="tab" aria-selected="' + !past + '" class="' + (past ? "" : "on") + '" data-when="today">' + esc(T.coming) + "</button>" +
      '<button type="button" role="tab" aria-selected="' + past + '" class="' + (past ? "on" : "") + '" data-when="past">' + esc(T.whens.ended) + "</button></div>" +
      '<div class="wn-days" style="grid-template-columns:repeat(' + k + ',1fr) 1.15fr">' + cells + "</div>";
  }
  function sidebar(all) {
    var hc = {}, counts = {}, max = {};
    all.forEach(function (r) {
      hc[r.haz] = (hc[r.haz] || 0) + 1;
      counts[r.region] = (counts[r.region] || 0) + 1;
      max[r.region] = Math.max(max[r.region] || 0, r.level);
    });
    var active = st.haz.size + (st.min !== 2 ? 1 : 0) + (st.when !== "today" ? 1 : 0);
    var seg = '<div class="wn-seg"><button type="button" class="' + (st.mode === "map" ? "on" : "") + '" data-mode="map">' + esc(T.mode.map) + '</button><button type="button" class="' + (st.mode === "list" ? "on" : "") + '" data-mode="list">' + esc(T.mode.list) + "</button></div>";
    return '<aside class="wn-side' + (st.sheet ? " open" : "") + '" aria-label="' + esc(T.filters) + '">' +
      '<div class="wn-sideh"><b>' + esc(T.filters) + '</b><button type="button" class="wn-close" data-sheet="0" aria-label="' + esc(T.close) + '">×</button></div>' +
      (REGION ? "" : '<h4>' + esc(T.show) + "</h4>" + seg) +
      '<h4>' + esc(T.when) + "</h4>" + whenGrid() +
      '<h4>' + esc(T.hazard) + "</h4>" +
      '<div class="wn-hz">' + HZ_ORDER.filter(function (h) { return hc[h] || st.haz.has(h); }).map(function (h) {
        return '<label class="wn-opt' + (st.haz.has(h) ? " on" : "") + '" title="' + esc(T.hazards[h]) + '"><input type="checkbox" data-h="' + h + '"' + (st.haz.has(h) ? " checked" : "") + ">" + ic(h) + "<span>" + esc(T.hazards[h]) + '</span><span class="n">' + (hc[h] || 0) + "</span></label>";
      }).join("") + "</div>" +
      '<h4>' + esc(T.level) + "</h4>" +
      '<div class="wn-seg wn-lvseg">' + [2, 3, 4].map(function (l) {
        return '<button type="button" class="' + (st.min === l ? "on" : "") + '" data-min="' + l + '" title="' + esc(lvlName(st.tab, l) + (l < 4 ? " " + T.andUp : "")) + '"><i class="wn-lv k' + l + '"></i>' + esc(T.lvShort[st.tab][l]) + "</button>";
      }).join("") + "</div>" +
      '<div class="wn-sidef"><button type="button" class="btn btn-navy" data-sheet="0">' + esc(T.seeResults.replace("{n}", filtered(false).length)) + "</button></div>" +
      "</aside>" +
      '<div class="wn-mbar">' + (REGION && !MARKET ? '<a class="wn-back" href="' + esc(homeHref()) + '">← ' + esc(T.back[st.tab]) + "</a>" : "") + '<button type="button" class="btn btn-navy wn-filterbtn" data-sheet="1">' + FILTER_ICON + esc(T.filters) + (active ? ' <span class="wn-badge">' + active + "</span>" : "") + "</button>" +
      (REGION ? "" : seg) + "</div>";
  }

  // -- list: grouped by state or country, one line per warning, the official text one tap away --------------------
  function short(s) { return s ? fmtShort.format(new Date(s)) : ""; }
  function timing(r) {
    var now = Date.now(), a = r.onset ? Date.parse(r.onset) : now;
    if (isPast(st.when)) return esc(T.ended) + " " + short(r.ends);
    if (a > now) return esc(T.starts) + " " + short(r.onset);
    return r.ends ? esc(T.until) + " " + short(r.ends) : "";
  }
  // The services issue one warning per district: the same warning over twelve districts becomes one line.
  function merge(list) {
    var by = {}, out = [];
    list.map(localised).forEach(function (r) {
      var k = [r.region, r.title, r.level, r.onset, r.ends].join("|");
      if (!by[k]) { by[k] = {r: r, areas: []}; out.push(by[k]); }
      r.area.split("; ").forEach(function (a) {
        if (r.tab === "us") a = a.replace(new RegExp(", " + r.region + "$"), "");   // "Baker, FL" in the Florida group
        if (a && by[k].areas.indexOf(a) < 0) by[k].areas.push(a);
      });
    });
    return out;
  }
  // On the Belgian site, the issuer's own French or Dutch text and page, and a title in the page's language.
  function localised(r) {
    if (!MARKET || LANG === "en") return r;
    var l = (r.loc || {})[LANG] || {};
    return Object.assign({}, r, {title: lvlName(r.tab, r.level) + " · " + (T.hazards[r.haz] || r.title),
                                 text: l.text || r.text, url: l.url || r.url, area: l.area || r.area});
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
    if (!list.length) return '<div class="wn-list"><p class="wn-more">' + esc(isPast(st.when) ? T.emptyEnded : T.empty) + "</p></div>";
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
      out += (REGION ? "" : '<div class="wn-grp"><a href="' + esc(regionHref(st.tab, c)) + '">' + esc(regionName(st.tab, c)) + " →</a>" +
        '<span class="n">' + esc(cnt(groups[c].length)) + "</span></div>") +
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
    var key = [st.tab, st.when, Array.from(st.haz).join(), st.min].join("|");
    if (key !== lastKey) { st.shown = 48; lastKey = key; }
    if (st.area && !filtered(true).some(function (r) { return r.zones.indexOf(st.area) >= 0 || r.id === st.area; })) st.area = "";
    var all = rows();
    var base = filtered(true);
    var list = filtered(false);
    root.querySelectorAll("[data-tab]").forEach(function (b) { b.classList.toggle("on", b.getAttribute("data-tab") === st.tab); b.setAttribute("aria-selected", b.getAttribute("data-tab") === st.tab); });
    var stale = st.tab === "us" ? DATA.us.ok === false : Object.keys(DATA.eu.countries || {}).filter(function (k) { return DATA.eu.countries[k] !== "ok"; });
    var staleNote = (stale === true || (stale.length && stale.length > 0))
      ? '<p class="wn-stale">' + esc(stale === true ? T.stale.us : T.stale.eu.replace("{list}", stale.map(function (c) { return regionName("eu", c); }).join(", "))) + "</p>" : "";

    var head = (REGION ? "" : T.pick.all[st.tab] + " · ") + cnt(list.length);
    var main;
    if (st.mode === "map") {
      main = '<div class="wn-map"><div class="wn-mapin">' + mapSvg(base) + '<div class="wn-tip" hidden></div>' +
        '<div class="wn-hint">' + esc(T.hint[st.tab]) + "</div></div>" +
        '<div class="wn-legend">' + [2, 3, 4].map(function (l) { return '<span><i class="wn-lv k' + l + '"></i>' + esc(lvlName(st.tab, l)) + "</span>"; }).join("") +
        '<button type="button" class="wn-link" data-mode="list">' + esc(T.seeList.replace("{n}", list.length)) + " →</button></div></div>";
    } else {
      main = (REGION && st.tab === "eu" ? countryMap(filtered(true)) : "") + listHtml(list);
    }
    body.innerHTML = '<div class="wn-layout">' + sidebar(all) + '<div class="wn-main">' +
      '<div class="wn-mainh">' + (REGION && !MARKET ? '<a class="wn-back" href="' + esc(homeHref()) + '">← ' + esc(T.back[st.tab]) + "</a>" : "") + "<b>" + esc(head) + "</b>" + tzPicker() + "</div>" + staleNote +
      (isPast(st.when) ? '<p class="wn-endnote">' + esc((MARKET && T.endNote[MARKET]) || T.endNote[st.tab]) + "</p>" : "") + main + "</div></div>";
    bind();
    fitSide();
    saveState();
  }

  // On a desktop map view, spread the filter sections so the sidebar ends where the map card ends.
  var WIDE = window.matchMedia("(min-width: 961px)");
  function fitSide() {
    var side = body.querySelector(".wn-side"), map = body.querySelector(".wn-map");
    if (!side) return;
    side.style.removeProperty("--sg"); side.style.removeProperty("--hp");
    if (!map || !WIDE.matches) return;
    var gaps = side.querySelectorAll("h4").length - 1, rows = side.querySelectorAll(".wn-hz .wn-opt").length;
    var room = map.getBoundingClientRect().bottom - side.getBoundingClientRect().top - side.scrollHeight;
    if (gaps < 1 || Math.abs(room) < 3) return;
    // Section gaps take the room first (up to 40px each), then the hazard rows grow (up to 5px more padding).
    var sg = Math.max(8, Math.min(14 + room / gaps, 40));
    side.style.setProperty("--sg", sg + "px");
    var left = room - (sg - 14) * gaps;
    if (left > 2 && rows) side.style.setProperty("--hp", 4 + Math.min(left / rows / 2, 5) + "px");
  }
  var fitT;
  window.addEventListener("resize", function () { clearTimeout(fitT); fitT = setTimeout(fitSide, 80); });

  function bind() {
    function on(sel, ev, fn) { body.querySelectorAll(sel).forEach(function (el) { el[ev] = function (e) { fn(el, e); }; }); }
    on("[data-more]", "onclick", function () { st.shown += 48; render(); });
    on("[data-mode]", "onclick", function (b) { st.mode = b.getAttribute("data-mode"); render(); window.scrollTo({top: root.offsetTop - 70, behavior: "smooth"}); });
    on("[data-when]", "onclick", function (b) { st.when = b.getAttribute("data-when"); render(); });
    on("[data-tz]", "onchange", function (b) { st.tz = validTz(b.value) || BROWSER_TZ; store("wn-tz", st.tz === BROWSER_TZ ? "" : st.tz); makeFormats(); render(); });
    on("[data-min]", "onclick", function (b) { st.min = +b.getAttribute("data-min"); render(); });
    on("[data-h]", "onchange", function (b) { var h = b.getAttribute("data-h"); b.checked ? st.haz.add(h) : st.haz.delete(h); render(); });
    on("[data-sheet]", "onclick", function (b) { st.sheet = b.getAttribute("data-sheet") === "1"; document.body.style.overflow = st.sheet ? "hidden" : ""; render(); });
    var box = body.querySelector(".wn-mapin"), tip = body.querySelector(".wn-tip");
    if (!box) return;
    on("[data-area]", "onclick", function (b) { st.area = b.getAttribute("data-area"); render(); });
    box.querySelectorAll("[data-a]").forEach(function (p) {
      p.onmousemove = function (e) {
        var r = box.getBoundingClientRect(), evs = p.getAttribute("data-ev");
        tip.innerHTML = "<b>" + esc(p.getAttribute("data-name")) + "</b>" + esc(evs || T.noneHere);
        tip.hidden = false;
        tip.style.left = Math.min(e.clientX - r.left + 14, r.width - 230) + "px";
        tip.style.top = (e.clientY - r.top + 14) + "px";
      };
      p.onmouseleave = function () { tip.hidden = true; };
      p.onclick = function () { if (!p.getAttribute("data-ev")) return; var a = p.getAttribute("data-a"); st.area = st.area === a ? "" : a; render(); };
    });
    box.querySelectorAll("[data-c]").forEach(function (p) {
      p.onmousemove = function (e) {
        var r = box.getBoundingClientRect(), l = +p.getAttribute("data-l"), n = +p.getAttribute("data-n");
        var z = p.getAttribute("data-z"), name = regionName(st.tab, p.getAttribute("data-c"));
        tip.innerHTML = "<b>" + esc(name) + "</b>" + (z ? esc(p.getAttribute("data-ev")) : (n ? esc(cnt(n)) + (l ? " · " + esc(T.highest) + " " + esc(lvlName(st.tab, l)) : "") : esc(T.noneHere)));
        tip.hidden = false;
        tip.style.left = Math.min(e.clientX - r.left + 14, r.width - 230) + "px";
        tip.style.top = (e.clientY - r.top + 14) + "px";
      };
      p.onmouseleave = function () { tip.hidden = true; };
      p.onclick = function () { var c = p.getAttribute("data-c"); if (T.paths[st.tab][c]) location.href = regionHref(st.tab, c); };
    });
  }

  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && st.sheet) { st.sheet = false; document.body.style.overflow = ""; render(); } });
  root.querySelectorAll("[data-tab]").forEach(function (b) {
    b.onclick = function () { if (st.tab === b.getAttribute("data-tab")) return; st.tab = b.getAttribute("data-tab"); st.haz.clear(); st.min = 2; render(); };
  });

  function getJSON(url) { return fetch(url, {credentials: "same-origin"}).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  getJSON(root.getAttribute("data-src")).then(function (d) {
    DATA = d;
    render();
  }).catch(function () { body.innerHTML = '<p class="wn-stale">' + esc(T.failed) + "</p>"; });
  getJSON(root.getAttribute("data-map-eu")).then(function (m) { MAPS.eu = m; render(); });
  getJSON(root.getAttribute("data-map-us")).then(function (m) { MAPS.us = m; render(); });
  if (AREA_MAP) getJSON(AREA_MAP).then(function (m) { areaMap = m; render(); });
})();
