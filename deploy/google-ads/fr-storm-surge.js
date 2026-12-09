/**
 * Weather Evidence: FR storm-surge campaign steering (Google Ads Script).
 *
 * Paste into Google Ads → Tools → Bulk actions → Scripts, authorise, run once with DRY_RUN = true and read the log,
 * then set DRY_RUN = false and schedule it Hourly. Setup notes: deploy/google-ads/README.md.
 *
 * Every run it reads https://weatherevidence.com/api/fr/ads-targets.json (where a storm hit France in the last
 * 42 days: towns with 100 km/h gusts or hail, départements under orange/red vigilance) and makes the campaign match:
 *   - storms in the window  → the campaign targets exactly those places and is enabled;
 *   - no storm in the window → the campaign is paused.
 * It never touches budgets, bids, keywords, ads or any other campaign.
 */
var CONFIG = {
  URL: 'https://weatherevidence.com/api/fr/ads-targets.json?key=PUT_ADS_TARGETS_KEY_HERE',
  CAMPAIGN: 'FR storm surge',     // exact campaign name
  DRY_RUN: true,                  // true: only log what would change
  NOTIFY: '',                     // email for "campaign switched on/off" messages; '' = none
  MIN_RADIUS_KM: 5,
  MAX_RADIUS_KM: 60
};

function main() {
  var data = fetchTargets();
  if (!data) return;                                     // feed unreachable: leave everything as it is
  var campaign = findCampaign();
  if (!campaign) return;

  if (!data.active) {
    if (campaign.isEnabled()) {
      act('pause: no storm since ' + data.since, function () { campaign.pause(); });
      notify('FR storm surge paused', 'No storm in France since ' + data.since + '. The campaign is paused.');
    } else {
      Logger.log('No storm since %s; campaign already paused.', data.since);
    }
    return;
  }
  if (!data.towns_ready && data.departements.length === 0) {
    Logger.log('Storm towns still being worked out on the server; trying again next run.');
    return;
  }

  var wanted = desiredTargets(data);
  var current = currentTargets(campaign);
  var add = Object.keys(wanted).filter(function (k) { return !current[k]; });
  var remove = Object.keys(current).filter(function (k) { return !wanted[k]; });
  Logger.log('%s target(s) wanted (%s départements, %s towns); add %s, remove %s. Storms: %s',
             Object.keys(wanted).length, data.departements.length, data.towns.length, add.length, remove.length,
             (data.storms || []).join(', ') || '—');

  // Add first, then remove: an enabled campaign must never be left with no location (= all of the world).
  add.forEach(function (k) {
    var t = wanted[k];
    act('add ' + t.label, function () {
      var op = t.locationId ? campaign.addLocation(t.locationId)
                            : campaign.addProximity(t.lat, t.lon, t.radius, 'KILOMETERS');
      if (op && op.isSuccessful && !op.isSuccessful()) Logger.log('  failed: %s', op.getErrors().join('; '));
    });
  });
  remove.forEach(function (k) { act('remove ' + k, function () { current[k].remove(); }); });

  if (!campaign.isEnabled()) {
    act('enable', function () { campaign.enable(); });
    notify('FR storm surge switched on',
           'Storm(s): ' + ((data.storms || []).join(', ') || 'unnamed') + '\n' +
           data.departements.map(function (d) { return d.name + ' (' + d.dep + '): vigilance ' + d.vigilance + ', ' + d.day; }).join('\n') +
           '\n' + data.towns.slice(0, 30).map(function (t) { return t.name + ': ' + (t.gust_kmh ? t.gust_kmh + ' km/h' : 'grêle') + ', ' + t.day; }).join('\n'));
  }
}

function fetchTargets() {
  try {
    var r = UrlFetchApp.fetch(CONFIG.URL, {muteHttpExceptions: true});
    if (r.getResponseCode() !== 200) {
      Logger.log('Feed returned HTTP %s; nothing changed.', r.getResponseCode());
      return null;
    }
    return JSON.parse(r.getContentText());
  } catch (e) {
    Logger.log('Feed unreachable (%s); nothing changed.', e);
    return null;
  }
}

function findCampaign() {
  var it = AdsApp.campaigns().withCondition("campaign.name = '" + CONFIG.CAMPAIGN.replace(/'/g, "\\'") + "'").get();
  if (!it.hasNext()) {
    Logger.log('Campaign "%s" not found.', CONFIG.CAMPAIGN);
    return null;
  }
  return it.next();
}

/** key → {label, locationId | lat/lon/radius}. Départements by Google location id when the name matches. */
function desiredTargets(data) {
  var ids = departmentIds();
  var out = {};
  data.departements.forEach(function (d) {
    var id = ids[norm(d.name)];
    if (id) {
      out['loc:' + id] = {label: d.name + ' (département ' + d.dep + ')', locationId: id};
    } else {
      Logger.log('No Google location named "%s": using a %s km circle around the préfecture.', d.name, d.radius_km);
      out[proxKey(d.lat, d.lon, d.radius_km)] = circle(d, d.name + ' (circle)');
    }
  });
  data.towns.forEach(function (t) {
    var k = proxKey(t.lat, t.lon, t.radius_km);
    if (!out[k]) out[k] = circle(t, t.name + ' ' + (t.gust_kmh ? t.gust_kmh + ' km/h' : 'grêle'));
  });
  return out;
}

function circle(p, label) {
  var r = Math.max(CONFIG.MIN_RADIUS_KM, Math.min(CONFIG.MAX_RADIUS_KM, p.radius_km));
  return {label: label, lat: p.lat, lon: p.lon, radius: r};
}

function proxKey(lat, lon, r) {
  r = Math.max(CONFIG.MIN_RADIUS_KM, Math.min(CONFIG.MAX_RADIUS_KM, r));
  return 'prox:' + lat.toFixed(3) + ',' + lon.toFixed(3) + ',' + Math.round(r);
}

/** key → the targeted location or proximity entity (both have remove()). */
function currentTargets(campaign) {
  var out = {};
  var locs = campaign.targeting().targetedLocations().get();
  while (locs.hasNext()) {
    var l = locs.next();
    out['loc:' + l.getId()] = l;
  }
  var prox = campaign.targeting().targetedProximities().get();
  while (prox.hasNext()) {
    var p = prox.next();
    var km = p.getRadiusUnits() === 'MILES' ? p.getRadius() * 1.609344 : p.getRadius();
    out[proxKey(p.getLatitude(), p.getLongitude(), km)] = p;
  }
  return out;
}

/** Normalised French département name → Google geo target id (looked up once per run). */
function departmentIds() {
  var out = {};
  try {
    var rows = AdsApp.search(
      "SELECT geo_target_constant.id, geo_target_constant.name FROM geo_target_constant " +
      "WHERE geo_target_constant.country_code = 'FR' AND geo_target_constant.target_type = 'Department' " +
      "AND geo_target_constant.status = 'ENABLED'");
    while (rows.hasNext()) {
      var g = rows.next().geoTargetConstant;
      out[norm(g.name)] = Number(g.id);
    }
  } catch (e) {
    Logger.log('Département lookup failed (%s): circles will be used.', e);
  }
  return out;
}

function norm(s) {
  return String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '');
}

function act(what, fn) {
  Logger.log((CONFIG.DRY_RUN ? '[dry run] ' : '') + what);
  if (!CONFIG.DRY_RUN) fn();
}

function notify(subject, body) {
  if (CONFIG.NOTIFY && !CONFIG.DRY_RUN) MailApp.sendEmail(CONFIG.NOTIFY, '[Weather Evidence] ' + subject, body);
}
