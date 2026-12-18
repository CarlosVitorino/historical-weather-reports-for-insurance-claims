// Country maps for the European country pages of /warnings, written to wxreport/static/warnings/eu/<ISO>.json,
// plus wxreport/static/warnings/eu-aliases.json. Run once when MeteoAlarm publishes new geocodes (outputs are committed):
//   cd scripts/warning-maps && npm install && node build-eu-areas.mjs
//
// Shapes: MeteoAlarm's own geocode file (the EMMA_ID warning areas every member service warns on) and its alias
// list (NUTS2/NUTS3/WARNCELLID/CISORP/FIPS codes some services send instead), from the MeteoAlarm documents
// repository: https://gitlab.com/meteoalarm-pm-group/documents. Countries with no EMMA areas (their services send
// polygons instead) get their outline from world-atlas (Natural Earth, public domain) and the polygons are drawn
// by the server (wxreport/wxwarnings.py, eu_area_path) with the same transform, saved here as "tf".
//
// Projection: Mercator done by hand to planar coordinates, then fitted with geoIdentity, so ring winding never
// matters (MeteoAlarm's rings are not in d3's spherical winding). Far islands are moved into insets.
import fs from 'fs';
import {geoIdentity, geoPath} from 'd3-geo';
import {feature} from 'topojson-client';

const DOCS = 'https://gitlab.com/api/v4/projects/72863924/repository/files/';
const GEOCODES = 'MeteoAlarm_Geocodes_2026_11_13.json', ALIASES = 'MeteoAlarm_Geocodes-Aliases_2026_11_13.csv';
const OUT = '../../wxreport/static/warnings/';
const W = 640, H = 560, PAD = 8, TOL = 1.2;

// The countries of wxreport/wxwarnings.py COUNTRIES (ISO codes).
const ISO = ['AT','BE','BA','BG','HR','CY','CZ','DK','EE','FI','FR','DE','GR','HU','IS','IE','IL','IT','LV','LT','LU',
             'MT','MD','ME','NL','NO','PL','PT','MK','RO','RS','SK','SI','ES','SE','CH','GB'];
const WORLD = {'Iceland':'IS','Norway':'NO','Sweden':'SE','Finland':'FI','Ireland':'IE','United Kingdom':'GB','Denmark':'DK',
  'Estonia':'EE','Belgium':'BE','Netherlands':'NL','Germany':'DE','Poland':'PL','Latvia':'LV','France':'FR','Luxembourg':'LU',
  'Czechia':'CZ','Slovakia':'SK','Lithuania':'LT','Portugal':'PT','Spain':'ES','Switzerland':'CH','Austria':'AT',
  'Hungary':'HU','Romania':'RO','Moldova':'MD','Italy':'IT','Slovenia':'SI','Croatia':'HR','Serbia':'RS','Bulgaria':'BG',
  'Malta':'MT','Bosnia and Herz.':'BA','Montenegro':'ME','Macedonia':'MK','North Macedonia':'MK','Greece':'GR',
  'Cyprus':'CY','Israel':'IL'};
// Islands far from the mainland, moved next to it (planar shift in degrees of longitude / Mercator latitude):
// [test on the area's centre lon/lat, dx, dy].
const INSETS = {
  ES: [[(lon, lat) => lon < -12, 7.5, 6.5]],                        // Canary Islands
  PT: [[(lon, lat) => lon < -20, 13, -3], [(lon, lat) => lat < 34, 5.5, 2.5]],   // Azores, Madeira
};
const DROP = {FR: (lon, lat) => lon < -10 || lon > 40, DK: (lon, lat) => lon < 4, NO: (lon, lat) => lat > 73};

const merc = ([lon, lat]) => [lon, (180 / Math.PI) * Math.log(Math.tan(Math.PI / 4 + (Math.max(-85, Math.min(85, lat)) * Math.PI) / 360))];
const rings = g => g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [];
function centre(g) {
  let sx = 0, sy = 0, n = 0;
  for (const p of rings(g)) for (const [lon, lat] of p[0]) { sx += lon; sy += lat; n++; }
  return n ? [sx / n, sy / n] : [0, 0];
}
function planar(g, shift) {
  const [dx, dy] = shift || [0, 0];
  return {type: 'MultiPolygon', coordinates: rings(g).map(p => p.map(r => r.map(c => { const [x, y] = merc(c); return [x + dx, y + dy]; })))};
}
const thin = (proj, tol) => ({stream: s => { let lx, ly, first; return proj.stream({
  point(x, y) { if (first || Math.hypot(x - lx, y - ly) >= tol) { s.point(Math.round(x * 10) / 10, Math.round(y * 10) / 10); lx = x; ly = y; first = false; } },
  lineStart() { first = true; s.lineStart(); }, lineEnd() { s.lineEnd(); },
  polygonStart() { s.polygonStart(); }, polygonEnd() { s.polygonEnd(); }, sphere() {} }); }});

async function get(name) {
  const cache = `/tmp/${name}`;
  if (!fs.existsSync(cache)) {
    const r = await fetch(DOCS + encodeURIComponent(name) + '/raw?ref=master');
    if (!r.ok) throw new Error(`${name}: ${r.status}`);
    fs.writeFileSync(cache, Buffer.from(await r.arrayBuffer()));
  }
  return fs.readFileSync(cache, 'utf8');
}

const geo = JSON.parse(await get(GEOCODES)).features;
const aliasCsv = (await get(ALIASES)).trim().split('\n').slice(1).map(l => l.split(','));
const aliases = {};
for (const [code, alias, type] of aliasCsv) (aliases[`${type.trim()}:${alias.trim()}`] ||= []).push(code.trim());
fs.mkdirSync(OUT + 'eu', {recursive: true});
fs.writeFileSync(OUT + 'eu-aliases.json', JSON.stringify(aliases));

const world = JSON.parse(fs.readFileSync('node_modules/world-atlas/countries-50m.json'));
const outlines = {};
for (const f of feature(world, world.objects.countries).features) if (WORLD[f.properties.name]) outlines[WORLD[f.properties.name]] = f.geometry;

const sizes = [];
for (const iso of ISO) {
  const drop = DROP[iso] || (() => false);
  let areas = geo.filter(f => f.properties.country === iso && f.geometry)
    .map(f => ({code: f.properties.code, name: f.properties.name, g: f.geometry, c: centre(f.geometry)}))
    .filter(a => !drop(...a.c));
  const sea = a => a.code.length === 5 && a.code[2] === '8' && iso !== 'AT';
  const fromWorld = !areas.some(a => !sea(a));
  if (fromWorld && outlines[iso]) {   // the outline without its far islands (Svalbard...)
    const g = {type: 'MultiPolygon', coordinates: rings(outlines[iso]).filter(poly => !drop(...poly[0][0]))};
    areas = [{code: '', name: '', g, c: [0, 0], outline: true}];
  } else if (fromWorld) areas = [];
  if (!areas.length) { console.log(iso, 'no shapes'); continue; }
  const insets = (INSETS[iso] || []).filter(([, dx, dy]) => dx || dy);
  const shiftOf = c => { const i = insets.find(([test]) => test(...c)); return i ? [i[1], i[2]] : null; };
  for (const a of areas) a.p = planar(a.g, shiftOf(a.c));
  const land = areas.filter(a => !sea(a));
  const proj = geoIdentity().reflectY(true).fitExtent([[PAD, PAD], [W - PAD, H - PAD]], {type: 'GeometryCollection', geometries: land.map(a => a.p)});
  // Keep the map as tall as its content: trim the unused height.
  const b = geoPath(proj).bounds({type: 'GeometryCollection', geometries: land.map(a => a.p)});
  const h = Math.ceil(b[1][1] + PAD), w = W;
  const path = geoPath(thin(proj, TOL));
  const out = areas.map(a => ({c: a.code, n: a.name, d: path(a.p), ...(sea(a) ? {sea: 1} : {}), ...(a.outline ? {outline: 1} : {})}))
    .filter(a => a.d);
  const [k] = [proj.scale()], [tx, ty] = proj.translate();
  fs.writeFileSync(OUT + `eu/${iso}.json`, JSON.stringify({w, h, tf: {k, tx, ty, insets: insets.map(([test, dx, dy]) => [test.toString(), dx, dy])}, areas: out}));
  sizes.push(`${iso} ${out.length} ${(fs.statSync(OUT + `eu/${iso}.json`).size / 1024).toFixed(0)}KB${fromWorld ? ' (outline)' : ''}`);
}
console.log(sizes.join('\n'));
