# Volunteer form: setup

`join.html` (volunteer interest) and `correct.html` (suggest a correction) post to a **private Google Sheet** through a small
Google Apps Script (`Code.gs`). No personal data is stored in this repository or on the website.
This folder is not uploaded to the site.

## One-time setup (about 5 minutes, needs the organiser's Google account)

1. In Google Drive, create a new Google Sheet, e.g. *Gokhale.com volunteers*. Keep it private
   (share it only with the organising team).
2. In the sheet: **Extensions → Apps Script**. Delete the sample code, paste in all of `Code.gs`, and save.
3. In the function menu at the top (next to Run and Debug), pick **`setup`** and click **Run**. It creates both tabs, Responses and Corrections. Google asks for permission
   (the script edits this sheet and emails you a notice per submission); allow it. A *Responses*
   tab with headers appears.
4. **Deploy → New deployment →** type *Web app*.
   - Execute as: **Me**
   - Who has access: **Anyone** (this lets the public form post to it; it does *not* let anyone read the sheet)
   - Click **Deploy** and copy the *Web app URL* (it ends in `/exec`).
5. In `join.html`, paste that URL into `const ENDPOINT = '';` and publish the site.

Until step 5 the form checks the fields and then offers the email link instead.

## Later

- After editing `Code.gs`, use **Deploy → Manage deployments → Edit → New version** so the URL stays the same.
- Set `NOTIFY = false` in `Code.gs` to stop the email per submission.
- The *Status* and *Notes* columns are for the team (New, Contacted, Onboarded, …).
- To delete someone's details on request, delete their row.

## Corrections and acknowledgements (added Dec 2026)

`Code.gs` now also takes `correct.html` submissions into a **Corrections** tab, and emails each person a short
acknowledgement from your account (reply-to is you). To switch it on after updating the code:

1. In the sheet: **Extensions → Apps Script**, replace all the code with the new `Code.gs`, save.
2. Pick `setup` and **Run** (creates the Corrections tab). Allow the permission prompt if it appears.
3. **Deploy → Manage deployments →** the pencil on the existing deployment → Version: **New version** → **Deploy**.
   The URL stays the same, so the site needs no change.

The acknowledgement repeats nothing the person typed except their first name, goes only to the address they
entered, and at most once per 6 hours per address and form. Set `ACK = false` to turn it off.
Free Gmail accounts can send about 100 emails a day from Apps Script.

Links to `correct.html` carry context: `?g=48&p=<person id>&n=<name>` from a tree, or `?page=families/48/` from a static page.

## Feedback form (added Dec 2026)

`feedback.html` posts to the same web app with `form=feedback`, into a new **Feedback** tab, and sends a short thank-you
acknowledgement. To switch it on, repeat the three steps above: paste the new `Code.gs`, Run `setup` (creates the Feedback tab),
and deploy a **New version** of the existing deployment. The URL stays the same.
