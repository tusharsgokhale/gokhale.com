# Volunteer form: setup

`join.html` is the "Join the team" form. Answers go to a **private Google Sheet** through a small
Google Apps Script (`Code.gs`). No personal data is stored in this repository or on the website.
This folder is not uploaded to the site.

## One-time setup (about 5 minutes, needs the organiser's Google account)

1. In Google Drive, create a new Google Sheet, e.g. *Gokhale.com volunteers*. Keep it private
   (share it only with the organising team).
2. In the sheet: **Extensions → Apps Script**. Delete the sample code, paste in all of `Code.gs`, and save.
3. In the function menu at the top, pick `setup` and click **Run**. Google asks for permission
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
