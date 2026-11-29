/**
 * Receiver for the volunteer form on gokhale.com/join.html.
 *
 * Lives inside a private Google Sheet (Extensions > Apps Script) and appends one row per
 * submission. Nothing personal is stored in the website's repository. See README.md here.
 *
 * Safeguards:
 *  - only the fields listed in FIELDS are kept, each trimmed to a maximum length
 *  - a hidden "website" field and a minimum fill time catch most bots
 *  - values starting with = + - @ are prefixed with ' so they can never run as formulas
 *  - a per-email cool-down and a daily cap limit flooding
 *  - the sheet itself stays private: the web app can only append rows, never read them
 */

const SHEET_NAME = 'Responses';
const NOTIFY = true;          // email the sheet owner on each new submission
const DAILY_CAP = 200;        // stop accepting after this many submissions in a day
const MIN_SECONDS = 4;        // a person cannot fill the form faster than this

// [form field, column header, max length, required]
const FIELDS = [
  ['name', 'Name', 120, true],
  ['email', 'Email', 160, true],
  ['phone', 'Phone', 30, true],
  ['city', 'City', 80, true],
  ['region', 'State / country', 80, true],
  ['address', 'Postal address', 400, false],
  ['language', 'Preferred language', 40, false],
  ['roles', 'How they can help', 400, false],
  ['role_other', 'Other help', 200, false],
  ['hours', 'Hours per week', 60, true],
  ['commitment', 'For how long', 60, false],
  ['skills', 'Skills and experience', 1500, false],
  ['link', 'Profile link', 300, false],
  ['connection', 'Gokhale connection', 80, false],
  ['gharane', 'घराणे', 80, false],
  ['ancestry', 'Village / ancestor', 300, false],
  ['materials', 'Has book or papers', 80, false],
  ['contact_pref', 'Contact by', 30, false],
  ['whatsapp', 'WhatsApp consent', 5, false],
  ['credit', 'OK to list name', 5, false],
  ['referral', 'Heard via', 200, false],
  ['message', 'Message', 2000, false],
  ['consent', 'Privacy consent', 5, true],
  ['page_lang', 'Browser language', 40, false],
];
const HEADERS = ['Received'].concat(FIELDS.map(f => f[1])).concat(['Status', 'Notes']);

/** Run once from the editor to create the Responses tab with its header row. */
function setup() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName(SHEET_NAME) || ss.insertSheet(SHEET_NAME);
  if (sh.getLastRow() === 0) {
    sh.appendRow(HEADERS);
    sh.setFrozenRows(1);
    sh.getRange(1, 1, 1, HEADERS.length).setFontWeight('bold');
  }
}

function doGet() {
  return json({ ok: true, service: 'gokhale.com join form' });
}

function doPost(e) {
  const p = (e && e.parameter) || {};
  // Bots: the hidden field is filled, or the form was sent impossibly fast. Pretend success.
  if (p.website || Number(p.elapsed || 0) < MIN_SECONDS) return json({ ok: true });

  const row = [new Date()];
  for (const [key, , max, required] of FIELDS) {
    const v = clean(p[key], max);
    if (required && !v) return json({ ok: false, error: 'missing ' + key });
    row.push(v);
  }
  const email = String(p.email || '').trim().toLowerCase();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return json({ ok: false, error: 'bad email' });
  if (!clean(p.roles, 400) && !clean(p.role_other, 200)) return json({ ok: false, error: 'missing roles' });
  row.push('New', '');

  const cache = CacheService.getScriptCache();
  const day = 'n' + Utilities.formatDate(new Date(), 'Asia/Kolkata', 'yyyyMMdd');
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const count = Number(cache.get(day) || 0);
    if (count >= DAILY_CAP) return json({ ok: false, error: 'busy' });
    const key = 'e' + Utilities.base64EncodeWebSafe(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, email));
    if (cache.get(key)) return json({ ok: true }); // same person resubmitting within 2 minutes
    const ss = SpreadsheetApp.getActiveSpreadsheet();
    const sh = ss.getSheetByName(SHEET_NAME) || (setup(), ss.getSheetByName(SHEET_NAME));
    sh.appendRow(row);
    cache.put(key, '1', 120);
    cache.put(day, String(count + 1), 21600);
  } finally {
    lock.releaseLock();
  }

  if (NOTIFY) {
    try {
      const owner = Session.getEffectiveUser().getEmail();
      MailApp.sendEmail(owner, 'New volunteer: ' + clean(p.name, 120),
        'Roles: ' + clean(p.roles, 400) + '\nTime: ' + clean(p.hours, 60) + '\nCity: ' + clean(p.city, 80) +
        '\n\nOpen the sheet: ' + SpreadsheetApp.getActiveSpreadsheet().getUrl());
    } catch (err) { /* the row is saved; a failed notice is not fatal */ }
  }
  return json({ ok: true });
}

function clean(v, max) {
  let s = String(v == null ? '' : v).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '').trim().slice(0, max);
  if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; // never let a cell run as a formula
  return s;
}

function json(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
