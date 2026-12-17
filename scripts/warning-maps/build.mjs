// Base maps for /warnings, written to wxreport/static/warnings/. Run once (outputs are committed):
//   cd scripts/warning-maps && npm install && node build.mjs
// US: us-atlas states-albers-10m (US Census outlines, public domain), already projected with d3.geoAlbersUsa at
//     scale 1300 into 975 x 610; wxreport/usmap.py projects NWS zones the same way so they line up.
// Europe: world-atlas countries-50m (Natural Earth, public domain) in a conic conformal projection, 900 x 760.
import fs from 'fs';
import {geoConicConformal, geoPath, geoIdentity} from 'd3-geo';
import {feature, mesh} from 'topojson-client';

const OUT = '../../wxreport/static/warnings/';
const read = p => JSON.parse(fs.readFileSync(p));
// Thinning stream: drops points closer than tol px to the last kept one; coordinates rounded to 0.1 px.
const thin = (proj, tol) => ({stream: s => { let lx, ly, first; return proj.stream({
  point(x, y) { if (first || Math.hypot(x - lx, y - ly) >= tol) { s.point(Math.round(x * 10) / 10, Math.round(y * 10) / 10); lx = x; ly = y; first = false; } },
  lineStart() { first = true; s.lineStart(); }, lineEnd() { s.lineEnd(); },
  polygonStart() { s.polygonStart(); }, polygonEnd() { s.polygonEnd(); }, sphere() {} }); }});

const FIPS = {"01":"AL","02":"AK","04":"AZ","05":"AR","06":"CA","08":"CO","09":"CT","10":"DE","11":"DC","12":"FL","13":"GA","15":"HI","16":"ID","17":"IL","18":"IN","19":"IA","20":"KS","21":"KY","22":"LA","23":"ME","24":"MD","25":"MA","26":"MI","27":"MN","28":"MS","29":"MO","30":"MT","31":"NE","32":"NV","33":"NH","34":"NJ","35":"NM","36":"NY","37":"NC","38":"ND","39":"OH","40":"OK","41":"OR","42":"PA","44":"RI","45":"SC","46":"SD","47":"TN","48":"TX","49":"UT","50":"VT","51":"VA","53":"WA","54":"WV","55":"WI","56":"WY"};
const us = read('node_modules/us-atlas/states-albers-10m.json');
const usPath = geoPath(thin(geoIdentity(), 0.6));
fs.writeFileSync(OUT + 'us-states.json', JSON.stringify({w: 975, h: 610,
  states: feature(us, us.objects.states).features.filter(f => FIPS[f.id]).map(f => ({code: FIPS[f.id], name: f.properties.name, d: usPath(f)})),
  borders: usPath(mesh(us, us.objects.states, (a, b) => a !== b))}));

const NAME = {'Iceland':'IS','Norway':'NO','Sweden':'SE','Finland':'FI','Ireland':'IE','United Kingdom':'GB','Denmark':'DK','Estonia':'EE','Belgium':'BE','Netherlands':'NL','Germany':'DE','Poland':'PL','Latvia':'LV','France':'FR','Luxembourg':'LU','Czechia':'CZ','Slovakia':'SK','Lithuania':'LT','Portugal':'PT','Spain':'ES','Switzerland':'CH','Austria':'AT','Hungary':'HU','Romania':'RO','Moldova':'MD','Italy':'IT','Slovenia':'SI','Croatia':'HR','Serbia':'RS','Bulgaria':'BG','Malta':'MT','Bosnia and Herz.':'BA','Montenegro':'ME','Macedonia':'MK','North Macedonia':'MK','Greece':'GR','Cyprus':'CY','Israel':'IL'};
const W = 900, H = 760;
const world = read('node_modules/world-atlas/countries-50m.json');
const proj = geoConicConformal().rotate([-12, 0]).center([0, 52]).parallels([40, 65]).scale(1050).translate([W / 2, H / 2 - 10]).clipExtent([[0, 0], [W, H]]);
const euPath = geoPath(thin(proj, 1.0));
const countries = [];
for (const f of feature(world, world.objects.countries).features) {
  const d = euPath(f); if (!d) continue;
  countries.push({code: NAME[f.properties.name] || '', name: f.properties.name, d});
}
fs.writeFileSync(OUT + 'eu-countries.json', JSON.stringify({w: W, h: H, countries}));
console.log('us', fs.statSync(OUT + 'us-states.json').size, 'eu', fs.statSync(OUT + 'eu-countries.json').size, 'eu coded', countries.filter(c => c.code).length);
