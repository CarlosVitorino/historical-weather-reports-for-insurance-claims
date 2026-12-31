/* Order form: address field and map pin, kept in sync both ways. The form still works without this script.

   Address → pin: picking a suggestion, or pausing / pressing Enter / leaving the field after typing a full
   address, looks it up (US Census first) and moves the pin.
   Pin → address: clicking the map or dragging the pin fills the address field with the nearest address
   (or "Map pin in <county>, <state>" when no street address is known).
   The hidden lat/lon fields always hold the pin, which is what the report is built for. */
(function () {
  "use strict";
  /* The France pages (/fr, and in English /fr/en) use the same script: /api/fr endpoints, IGN imagery, and French
     or English text by the page's language. */
  /* A market can instead describe itself on the form or the confirm map (data-cfg, JSON: api, start, zoom and its
     words; pinIn holds "{a}" for the area): Belgium does. */
  var cfgEl = document.querySelector("[data-cfg]");
  var CFG = cfgEl ? JSON.parse(cfgEl.getAttribute("data-cfg")) : null;
  var FR = !CFG && /^\/fr(\/|$)/.test(location.pathname);
  var FR_EN = FR && document.documentElement.lang === "en";
  var API = CFG ? CFG.api : FR ? "/api/fr" : "/api";
  var START = CFG ? CFG.start : FR ? [46.6, 2.4] : [39.8, -98.6], START_ZOOM = CFG ? CFG.zoom : FR ? 5 : 4;
  var T = CFG ? CFG.t : FR_EN ? {
    map: "Map", sat: "Satellite", view: "Map view",
    finding: "Finding the address at the pin…",
    outside: "That point isn't in mainland France. Reports cover mainland France and Corsica.",
    pinIn: function (a) { return "Pin placed" + (a ? " in " + a : "") + ". Drag it onto the building if needed."; },
    pinAt: "Map pin at",
    looking: "Looking up the address…",
    noMatch: "No match yet. Add the postcode and town, pick a suggestion or click the map.",
    found: "Found: ",
    check: "Check the pin is on the property. Drag it onto the building if needed.",
    down: "Address lookup is unavailable. Click the map instead.",
    street: "Street or area: place the pin on the building",
    attr: "Suggestions: Base Adresse Nationale",
    drag: "Drag the pin onto the property, or click the map.",
    noSuggest: "Suggestions are unavailable. Type the full address with the town, or click the map.",
    enter: "Enter the property address, or click the map to place a pin."
  } : FR ? {
    map: "Plan", sat: "Satellite", view: "Vue de la carte",
    finding: "Recherche de l'adresse du point…",
    outside: "Ce point n'est pas en France métropolitaine. Les relevés couvrent la France métropolitaine et la Corse.",
    pinIn: function (a) { return "Point placé" + (a ? " à " + a : "") + ". Déplacez-le sur le bâtiment si besoin."; },
    pinAt: "Point sur la carte",
    looking: "Recherche de l'adresse…",
    noMatch: "Pas encore de résultat. Ajoutez le code postal et la ville, choisissez une suggestion ou cliquez sur la carte.",
    found: "Trouvé : ",
    check: "Vérifiez que le point est sur le bien. Déplacez-le sur le bâtiment si besoin.",
    down: "La recherche d'adresse est indisponible. Cliquez sur la carte.",
    street: "Rue ou lieu : placez le point sur le bâtiment",
    attr: "Suggestions : Base Adresse Nationale",
    drag: "Déplacez le point sur le bien, ou cliquez sur la carte.",
    noSuggest: "Suggestions indisponibles. Tapez l'adresse complète avec la ville, ou cliquez sur la carte.",
    enter: "Indiquez l'adresse du bien, ou cliquez sur la carte pour placer un point."
  } : {
    map: "Map", sat: "Satellite", view: "Map view",
    finding: "Finding the address at the pin…",
    outside: "That point isn't inside a US county. Reports cover US locations only.",
    pinIn: function (a) { return "Pin " + (a ? "in " + a : "placed") + ". Drag it onto the exact building if needed."; },
    pinAt: "Map pin at",
    looking: "Looking up the address…",
    noMatch: "No match yet. Include the city and state (e.g. 5299 DTC Blvd, Greenwood Village, CO), " +
             "pick a suggestion, or click the map.",
    found: "Found: ",
    check: "Check the pin is on the property. Drag it onto the exact building if needed.",
    down: "Address lookup is unavailable. Click the map instead.",
    street: "Street or area: place the pin on the building",
    attr: "Suggestions: © OpenStreetMap contributors",
    drag: "Drag the pin onto the property, or click the map to move it.",
    noSuggest: "Suggestions are unavailable right now. Type the full address with city and state, or click the map.",
    enter: "Enter the property address, or click the map to place a pin."
  };
  if (CFG) {
    var pinTpl = CFG.t.pinIn, pinNone = CFG.t.pinNone;
    T.pinIn = function (a) { return a ? pinTpl.replace("{a}", a) : pinNone; };
  }

  function layers() {
    var street = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19, attribution: "&copy; OpenStreetMap contributors"
    });
    var sat = FR ? L.tileLayer(
      "https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=ORTHOIMAGERY.ORTHOPHOTOS" +
      "&STYLE=normal&TILEMATRIXSET=PM&FORMAT=image/jpeg&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}",
      { maxZoom: 19, attribution: "Imagerie : IGN-F / Géoplateforme" }) : L.tileLayer(
      "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}",
      { maxZoom: 19, maxNativeZoom: 16, attribution: "Imagery: USGS The National Map" });
    var out = {};
    out[T.map] = street;
    if (!CFG) out[T.sat] = sat;              // a configured market shows the street map only
    return out;
  }

  /* Map | Satellite toggle (a plain two-button control, styled by the page). */
  function viewToggle(map, ls) {
    if (Object.keys(ls).length < 2) return;
    var Ctl = L.Control.extend({
      options: { position: "topright" },
      onAdd: function () {
        var box = L.DomUtil.create("div", "mapview");
        box.setAttribute("role", "group"); box.setAttribute("aria-label", T.view);
        Object.keys(ls).forEach(function (name) {
          var b = L.DomUtil.create("button", "", box);
          b.type = "button"; b.textContent = name;
          b.setAttribute("aria-pressed", map.hasLayer(ls[name]) ? "true" : "false");
          L.DomEvent.on(b, "click", function (e) {
            L.DomEvent.stop(e);
            Object.keys(ls).forEach(function (n) { map.removeLayer(ls[n]); });
            map.addLayer(ls[name]);
            Array.prototype.forEach.call(box.children, function (x) {
              x.setAttribute("aria-pressed", x === b ? "true" : "false");
            });
          });
        });
        L.DomEvent.disableClickPropagation(box);
        return box;
      }
    });
    new Ctl().addTo(map);
  }

  function pinIcon() {
    return L.divIcon({ className: "", html: '<div class="pin"></div>', iconSize: [22, 22], iconAnchor: [11, 26] });
  }
  /* Skeleton: the map box shimmers until its first tiles are in (or after 8 s, whatever happens). */
  function loading(el, layer) {
    if (!el) return;
    el.classList.add("map-loading");
    var done = function () { el.classList.remove("map-loading"); };
    layer.once("load", done);
    setTimeout(done, 8000);
  }
  function getJSON(url) { return fetch(url).then(function (r) { return r.json(); }); }

  /* ---------- busy buttons: the next step can take a few seconds (address check, payment page) ---------- */
  var LANG = (document.documentElement.lang || "en").slice(0, 2);
  var BUSY = {
    en: ["Preparing your order…", "Opening secure payment…"],
    fr: ["Préparation de votre commande…", "Ouverture du paiement sécurisé…"],
    nl: ["Uw bestelling wordt voorbereid…", "Beveiligde betaling wordt geopend…"]
  }[LANG] || ["Preparing your order…", "Opening secure payment…"];
  function markBusy(f) {
    var b = f.querySelector("button[type=submit]");
    if (!b || b.disabled) return;
    b.dataset.label = b.textContent;
    b.textContent = f.id === "order-form" ? BUSY[0] : BUSY[1];
    b.disabled = true;
    b.setAttribute("aria-busy", "true");
  }
  /* A submit that a form's own handler holds back (the order form resolving a typed address) marks itself busy
     when it really sends. Only POST forms: the free check (GET) has its own loading view. */
  document.addEventListener("submit", function (e) {
    var f = e.target;
    if (!e.defaultPrevented && (f.getAttribute("method") || "").toLowerCase() === "post") markBusy(f);
  });
  window.addEventListener("pageshow", function (e) {   // back from the payment page: the button works again
    if (!e.persisted) return;
    Array.prototype.forEach.call(document.querySelectorAll("button[aria-busy=true]"), function (b) {
      b.textContent = b.dataset.label || b.textContent;
      b.disabled = false;
      b.removeAttribute("aria-busy");
    });
  });

  /* ---------- confirm page: show where the report will be centred ---------- */
  var cm = document.getElementById("confirm-map");
  if (cm && window.L) {
    var c = [parseFloat(cm.dataset.lat), parseFloat(cm.dataset.lon)];
    var cls = layers();
    loading(cm, cls[T.map]);
    var m0 = L.map(cm, { scrollWheelZoom: false, layers: [cls[T.map]] }).setView(c, 17);
    viewToggle(m0, cls);
    L.marker(c, { icon: pinIcon(), interactive: false }).addTo(m0);
  }

  /* ---------- order form ---------- */
  var form = document.getElementById("order-form");
  if (!form || !window.L) return;               // no map library: keep the plain fields
  var input = document.getElementById("address");
  var list = document.getElementById("ac-list");
  var hint = document.getElementById("addr-hint");
  var lat = document.getElementById("lat"), lon = document.getElementById("lon");
  var wrap = document.getElementById("map-wrap");
  var note = document.getElementById("map-note");
  var pinned = document.getElementById("pinned");
  var map, marker, items = [], active = -1, suggestTimer = null, geoTimer = null, seq = 0, geoSeq = 0;
  var synced = false;                            // does the pin match the text in the address field?

  document.getElementById("coords").hidden = true;   // the map replaces the raw latitude/longitude fields
  wrap.hidden = false;

  var ls = layers();
  loading(document.getElementById("map"), ls[T.map]);
  map = L.map("map", { layers: [ls[T.map]], scrollWheelZoom: false }).setView(START, START_ZOOM);
  viewToggle(map, ls);
  map.on("click", function (e) { movePin(e.latlng, true); });

  function say(el, text, kind) { el.textContent = text || ""; el.className = "fine" + (kind ? " " + kind : ""); }

  /* pin → hidden fields (and optionally → address text) */
  function movePin(ll, fromMap, zoom) {
    if (!marker) {
      marker = L.marker(ll, { draggable: true, icon: pinIcon(), autoPan: true }).addTo(map);
      marker.on("dragend", function () { movePin(marker.getLatLng(), true); });
    } else {
      marker.setLatLng(ll);
    }
    if (zoom) map.setView(ll, zoom); else if (!map.getBounds().contains(ll)) map.panTo(ll);
    lat.value = ll.lat.toFixed(6); lon.value = ll.lng.toFixed(6);
    pinned.classList.add("on");
    if (fromMap) fillFromPin(ll);
  }
  function fillFromPin(ll) {
    var mine = ++geoSeq;
    say(note, T.finding);
    getJSON(API + "/reverse?lat=" + ll.lat.toFixed(6) + "&lon=" + ll.lng.toFixed(6)).then(function (d) {
      if (mine !== geoSeq) return;
      input.value = d.label;
      synced = true; say(hint, "");
      var inside = CFG ? d.inside : FR ? d.in_fr : d.in_us;
      var area = CFG || FR ? d.area : (d.county ? d.county + ", " + d.state : "");
      if (d.ok && !inside) say(note, T.outside, "warn");
      else say(note, T.pinIn(area));
    }).catch(function () {
      if (mine !== geoSeq) return;
      input.value = T.pinAt + " " + ll.lat.toFixed(5) + ", " + ll.lng.toFixed(5);
      synced = true; say(note, T.pinIn(""));
    });
  }

  /* address text → pin */
  function locateText(thenSubmit) {
    var q = input.value.trim();
    if (q.length < 6) return Promise.resolve(false);
    var mine = ++geoSeq;
    say(hint, T.looking);
    return getJSON(API + "/geocode?q=" + encodeURIComponent(q)).then(function (d) {
      if (mine !== geoSeq) return false;
      if (!d.ok) {
        say(hint, T.noMatch, "warn");
        return false;
      }
      synced = true;
      say(hint, T.found + d.label, "ok");
      movePin(L.latLng(d.lat, d.lon), false, 18);
      say(note, T.check);
      return true;
    }).catch(function () { if (mine === geoSeq) say(hint, T.down, "warn"); return false; });
  }

  /* suggestions */
  function close() { list.hidden = true; input.setAttribute("aria-expanded", "false"); active = -1; }
  function render() {
    list.innerHTML = "";
    items.forEach(function (it, i) {
      var li = document.createElement("li");
      li.id = "ac-" + i; li.setAttribute("role", "option");
      li.textContent = it.label;
      if (!it.exact) {
        var sm = document.createElement("small"); sm.textContent = T.street;
        li.appendChild(sm);
      }
      li.addEventListener("mousedown", function (e) { e.preventDefault(); choose(i); });
      list.appendChild(li);
    });
    var attr = document.createElement("li");
    attr.className = "attr"; attr.textContent = T.attr;
    list.appendChild(attr);
    list.hidden = items.length === 0;
    input.setAttribute("aria-expanded", items.length ? "true" : "false");
  }
  function highlight(i) {
    active = i;
    Array.prototype.forEach.call(list.querySelectorAll("[role=option]"), function (li, j) {
      li.setAttribute("aria-selected", j === i ? "true" : "false");
    });
    input.setAttribute("aria-activedescendant", i >= 0 ? "ac-" + i : "");
  }
  function choose(i) {
    var it = items[i];
    ++geoSeq;
    input.value = it.label;
    close();
    synced = true;
    say(hint, "");
    movePin(L.latLng(it.lat, it.lon), false, it.exact ? 18 : 16);
    say(note, it.exact ? T.check : T.drag);
  }

  input.addEventListener("input", function () {
    synced = false;
    clearTimeout(suggestTimer); clearTimeout(geoTimer);
    var q = input.value.trim();
    if (q.length < 3) { items = []; close(); say(hint, ""); return; }
    suggestTimer = setTimeout(function () {
      var mine = ++seq;
      getJSON(API + "/suggest?q=" + encodeURIComponent(q)).then(function (d) {
        if (mine !== seq) return;
        items = d.results || []; render(); highlight(-1);
        if (d.ok === false) say(hint, T.noSuggest, "warn");
      }).catch(function () { items = []; close(); });
    }, 200);
    // Once typing pauses on something address-like, move the pin to it.
    if (/\d/.test(q) && q.length >= 10) geoTimer = setTimeout(function () { if (!synced) locateText(); }, 1100);
  });
  input.addEventListener("keydown", function (e) {
    if (e.key === "ArrowDown" && items.length) { e.preventDefault(); highlight(Math.min(active + 1, items.length - 1)); }
    else if (e.key === "ArrowUp" && items.length) { e.preventDefault(); highlight(Math.max(active - 1, 0)); }
    else if (e.key === "Escape") { close(); }
    else if (e.key === "Enter") {
      e.preventDefault();
      if (!list.hidden && active >= 0) choose(active);
      else { close(); clearTimeout(geoTimer); locateText(); }
    }
  });
  input.addEventListener("blur", function () {
    setTimeout(close, 120);
    clearTimeout(geoTimer);
    if (!synced && input.value.trim().length >= 6) setTimeout(function () { if (!synced) locateText(); }, 150);
  });

  /* On submit the pin must match the address: resolve the text first if it changed since the last pin. */
  form.addEventListener("submit", function (e) {
    if (synced && lat.value) return;
    e.preventDefault();
    if (!input.value.trim()) {
      say(hint, T.enter, "warn");
      input.focus();
      return;
    }
    locateText().then(function (ok) { if (ok) { markBusy(form); form.submit(); } else input.focus(); });
  });

  if (lat.value && lon.value) {                  // returning with an error: restore the pin
    movePin(L.latLng(parseFloat(lat.value), parseFloat(lon.value)), false, 17);
    synced = true;
  }

  /* The order page (.page-form, the form is the page) opens with the address field focused. Not a form inside a
     longer page (multi-day): iPhone Safari ignores preventScroll and would open the page scrolled down to it. */
  if (!input.value && input.closest(".page-form")) input.focus({ preventScroll: true });
  setTimeout(function () { map.invalidateSize(); }, 100);
})();
