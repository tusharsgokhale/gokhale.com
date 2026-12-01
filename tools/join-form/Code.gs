/**
 * Receiver for the forms on gokhale.com: join.html (volunteer interest), correct.html (suggested corrections)
 * and feedback.html (general feedback).
 *
 * Lives inside a private Google Sheet (Extensions > Apps Script) and appends one row per
 * submission, to the Responses, Corrections or Feedback tab. Nothing personal is stored in the website's repository. See README.md here.
 *
 * Safeguards:
 *  - only the fields listed in FORMS are kept, each trimmed to a maximum length
 *  - a hidden "website" field and a minimum fill time catch most bots
 *  - values starting with = + - @ are prefixed with ' so they can never run as formulas
 *  - a per-email cool-down and a daily cap limit flooding
 *  - acknowledgements go only to the address typed, at most once per 6 hours, and repeat nothing typed but a first name
 *  - the sheet itself stays private: the web app can only append rows, never read them
 */

const NOTIFY = true;          // email the sheet owner on each new submission
const ACK = true;             // email the person a short acknowledgement
const DAILY_CAP = 200;        // stop accepting after this many submissions in a day
const MIN_SECONDS = 4;        // a person cannot fill a form faster than this
const SITE = 'https://www.gokhale.com/';

// [form field, column header, max length, required]
const FORMS = {
  join: {
    sheet: 'Responses',
    label: 'volunteer interest',
    fields: [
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
    ],
  },
  correction: {
    sheet: 'Corrections',
    label: 'suggested correction',
    fields: [
      ['name', 'Name', 120, true],
      ['email', 'Email', 160, true],
      ['phone', 'Phone', 30, true],
      ['context', 'About (person, family or page)', 600, true],
      ['current', 'Site says now', 1500, false],
      ['suggestion', 'Suggested change', 3000, true],
      ['source', 'How they know / source', 1000, false],
      ['relation', 'Their relation to the person', 200, false],
      ['gharane', 'घराणे', 20, false],
      ['person', 'Person id', 80, false],
      ['page', 'Page', 300, false],
      ['consent', 'Privacy consent', 5, true],
      ['page_lang', 'Browser language', 40, false],
    ],
  },
  feedback: {
    sheet: 'Feedback',
    label: 'feedback',
    fields: [
      ['name', 'Name', 120, true],
      ['email', 'Email', 160, true],
      ['city', 'City and country', 120, false],
      ['useful', 'How useful', 40, false],
      ['liked', 'Liked', 2000, false],
      ['improve', 'Could be better / missing', 3000, false],
      ['interest', 'Interested in', 400, false],
      ['gharane', 'घराणे', 80, false],
      ['message', 'Anything else', 2000, false],
      ['consent', 'Privacy consent', 5, true],
      ['page_lang', 'Browser language', 40, false],
    ],
  },
};

/**
 * Run this once from the editor: choose "setup" in the function menu, then Run.
 * (Helpers end in _ so Apps Script keeps them out of that menu.)
 * Run once from the editor (and again after updating this script) to create the tabs. */
function setup() {
  Object.keys(FORMS).forEach(k => sheetFor_(FORMS[k]));
}

function sheetFor_(f) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName(f.sheet) || ss.insertSheet(f.sheet);
  if (sh.getLastRow() === 0) {
    const h = ['Received'].concat(f.fields.map(x => x[1])).concat(['Status', 'Notes']);
    sh.appendRow(h);
    sh.setFrozenRows(1);
    sh.getRange(1, 1, 1, h.length).setFontWeight('bold');
  }
  return sh;
}

function doGet() {
  return json_({ ok: true, service: 'gokhale.com forms' });
}

function doPost(e) {
  const p = (e && e.parameter) || {};
  const kind = (p.form === 'correction' || p.form === 'feedback') ? p.form : 'join';
  const f = FORMS[kind];
  // Bots: the hidden field is filled, or the form was sent impossibly fast. Pretend success.
  if (p.website || Number(p.elapsed || 0) < MIN_SECONDS) return json_({ ok: true });

  const row = [new Date()];
  for (const [key, , max, required] of f.fields) {
    const v = clean_(p[key], max);
    if (required && !v) return json_({ ok: false, error: 'missing ' + key });
    row.push(v);
  }
  const email = String(p.email || '').trim().toLowerCase();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return json_({ ok: false, error: 'bad email' });
  if (kind === 'join' && !clean_(p.roles, 400) && !clean_(p.role_other, 200)) return json_({ ok: false, error: 'missing roles' });
  row.push('New', '');

  const cache = CacheService.getScriptCache();
  const day = 'n' + Utilities.formatDate(new Date(), 'Asia/Kolkata', 'yyyyMMdd');
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  let ackToday = 0;
  try {
    const count = Number(cache.get(day) || 0);
    if (count >= DAILY_CAP) return json_({ ok: false, error: 'busy' });
    // Same person and same form within 2 minutes: treat as a double click.
    const key = kind[0] + Utilities.base64EncodeWebSafe(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, email));
    if (cache.get(key)) return json_({ ok: true });
    sheetFor_(f).appendRow(row);
    cache.put(key, '1', 120);
    cache.put(day, String(count + 1), 21600);
    // At most one acknowledgement per address per 6 hours, so the form can't be used to flood someone.
    const ackKey = 'a' + key;
    if (!cache.get(ackKey)) { cache.put(ackKey, '1', 21600); ackToday = 1; }
  } finally {
    lock.releaseLock();
  }

  const owner = Session.getEffectiveUser().getEmail();
  if (ACK && ackToday) {
    try { acknowledge_(kind, email, clean_(p.name, 60), owner); } catch (err) { /* row is saved */ }
  }
  if (NOTIFY) {
    try {
      const lines = f.fields.map(([k, h]) => h + ': ' + clean_(p[k], 3000)).filter(l => !/: $/.test(l));
      MailApp.sendEmail(owner, 'New ' + f.label + ': ' + clean_(p.name, 120),
        lines.join('\n') + '\n\nOpen the sheet: ' + SpreadsheetApp.getActiveSpreadsheet().getUrl());
    } catch (err) { /* the row is saved; a failed notice is not fatal */ }
  }
  return json_({ ok: true });
}

/**
 * The acknowledgement deliberately repeats none of what was typed except a short first name,
 * so nobody can use the form to send their own text to someone else's inbox.
 */
function acknowledge_(kind, to, name, owner) {
  const first = String(name).replace(/[^\p{L}\p{M} .'-]/gu, '').trim().split(/\s+/)[0] || '';
  const hi = first ? 'Dear ' + first + ',' : 'Hello,';
  let subject, body;
  if (kind === 'feedback') {
    subject = 'Thank you for your feedback · गोखले कुलवृत्तान्त';
    body = hi + '\n\nThank you for taking the time to share your feedback on the Gokhale Kulavruttanta site. ' +
      'I read every response, and it helps decide what to work on next. If you asked to be kept updated or offered to help, I will be in touch.\n\n' +
      'अभिप्रायाबद्दल मनःपूर्वक धन्यवाद. प्रत्येक अभिप्राय मी वाचतो, आणि पुढचे काम ठरवायला त्याची मदत होते.\n\n';
  } else if (kind === 'correction') {
    subject = 'Thank you for your correction · गोखले कुलवृत्तान्त';
    body = hi + '\n\nThank you for taking the time to suggest a correction to the Gokhale Kulavruttanta site. ' +
      'We have received it and will check it against the book and any sources you mentioned before changing anything. ' +
      'If we have a question, we will write to you.\n\n' +
      'सुधारणा सुचवल्याबद्दल मनःपूर्वक धन्यवाद. आम्ही ती तपासून योग्य तो बदल करू.\n\n';
  } else {
    subject = 'Thank you for your interest · गोखले कुलवृत्तान्त';
    body = hi + '\n\nThank you for your interest in helping with the Gokhale Kulavruttanta. ' +
      'We are forming a small core group slowly and without any rush, so you will not be asked to start straight away. ' +
      'We will be in touch when the time is right.\n\n' +
      'Meanwhile, if you spot a mistake in your family\'s records, you can suggest a correction here: ' + SITE + 'correct.html\n\n' +
      'सहभागी होण्याच्या इच्छेबद्दल धन्यवाद. योग्य वेळी आम्ही संपर्क करू.\n\n';
  }
  body += 'Your details are kept privately and used only for this project. Reply to this email to change or delete them.\n\n' +
    'Gokhale Kulavruttanta · ' + SITE + '\n\n(If you did not fill in this form, please ignore this email.)';
  MailApp.sendEmail({ to: to, subject: subject, body: body, name: 'Gokhale Kulavruttanta', replyTo: owner });
}

function clean_(v, max) {
  let s = String(v == null ? '' : v).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '').trim().slice(0, max);
  if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; // never let a cell run as a formula
  return s;
}

function json_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
