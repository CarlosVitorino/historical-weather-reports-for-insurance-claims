/**
 * Weather Evidence: paid orders → Google Ads "Purchase" conversions (Google Ads Script, offline click import).
 *
 * Paste into Google Ads → Tools → Bulk actions → Scripts, authorise, run once with DRY_RUN = true, then open
 * Tools → Bulk actions → Uploads and check the preview has no errors. Then set DRY_RUN = false and schedule it
 * Hourly. Setup notes: deploy/google-ads/README.md.
 *
 * Every run it reads https://weatherevidence.com/api/ads-conversions.json: paid, not refunded orders of the last
 * DAYS days whose buyer came from an ad AND ticked "tell Google Ads this purchase came from its ad". Each becomes one
 * row: click id, conversion name, time, value, currency, and the consent ("Ad User Data" granted, "Ad
 * Personalization" denied). Google counts a click id + name + time once, so re-sending the last days is harmless.
 * No Google tag, no cookies, no developer token. Google never receives the email, address or order.
 */
var CONFIG = {
  URL: 'https://weatherevidence.com/api/ads-conversions.json?days=3&key=PUT_ADS_TARGETS_KEY_HERE',
  DRY_RUN: true,                  // true: upload.preview() only; false: upload.apply()
  NOTIFY: ''                      // email when a run fails to read the server; '' = none
};

function main() {
  var data = fetchConversions();
  if (!data) return;
  var tz = AdsApp.currentAccount().getTimeZone();
  var rows = data.conversions.filter(function (c) { return c.gclid; });
  var braidOnly = data.conversions.length - rows.length;
  if (braidOnly) Logger.log('%s sale(s) have only a gbraid/wbraid (iPhone); this file import needs a gclid.', braidOnly);
  if (!rows.length) {
    Logger.log('Nothing to upload.');
    return;
  }
  var upload = AdsApp.bulkUploads().newCsvUpload(
    ['Google Click ID', 'Conversion Name', 'Conversion Time', 'Conversion Value', 'Conversion Currency',
     'Ad User Data', 'Ad Personalization'],
    {moneyInMicros: false, timeZone: tz});
  upload.forOfflineConversions();
  upload.setFileName('weatherevidence purchases ' + Utilities.formatDate(new Date(), tz, 'yyyy-MM-dd HH:mm'));
  rows.forEach(function (c) {
    // the server gives UTC; written in the account's time zone, which the upload is told to use
    var when = new Date(c.conversion_time_utc.replace(' ', 'T') + 'Z');
    upload.append({
      'Google Click ID': c.gclid,
      'Conversion Name': c.conversion_name,
      'Conversion Time': Utilities.formatDate(when, tz, 'yyyy-MM-dd HH:mm:ss'),
      'Conversion Value': c.value,
      'Conversion Currency': c.currency,
      'Ad User Data': c.ad_user_data,
      'Ad Personalization': c.ad_personalization
    });
  });
  if (CONFIG.DRY_RUN) {
    upload.preview();
    Logger.log('Previewed %s conversion(s). Check Tools → Bulk actions → Uploads.', rows.length);
  } else {
    upload.apply();
    Logger.log('Uploaded %s conversion(s).', rows.length);
  }
}

function fetchConversions() {
  try {
    var r = UrlFetchApp.fetch(CONFIG.URL, {muteHttpExceptions: true});
    if (r.getResponseCode() !== 200) throw new Error('HTTP ' + r.getResponseCode());
    return JSON.parse(r.getContentText());
  } catch (e) {
    Logger.log('Could not read %s: %s', CONFIG.URL.replace(/key=[^&]*/, 'key=…'), e);
    if (CONFIG.NOTIFY && !CONFIG.DRY_RUN) {
      MailApp.sendEmail(CONFIG.NOTIFY, '[Weather Evidence] purchase upload failed', String(e));
    }
    return null;
  }
}
