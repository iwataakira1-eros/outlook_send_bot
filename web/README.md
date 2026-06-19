# Outlook Mail Bot — Web (Microsoft Graph API)

A browser app that sends a batch of emails through your Microsoft account using
the official **Microsoft Graph API**. No keystroke automation, no desktop app —
just sign in, pick your spreadsheet, and send.

```
web/
├── index.html     UI
├── styles.css     styling
├── config.js      ← you edit this (client ID + tenant)
├── app.js         sign-in, XLSX parsing, send loop
└── README.md      this file
```

---

## How it works

1. You sign in with your Microsoft account (MSAL handles OAuth in the browser —
   no password ever touches this app).
2. You load an `.xlsx` with `email`, `subject`, `body` columns.
3. For each row the app calls `POST /me/sendMail` on Microsoft Graph.

Because it uses the real API, there's no Tab-counting, no Outlook-UI fragility,
and it works on any OS in any modern browser.

---

## One-time setup (≈ 5 minutes)

You must register a free app in Microsoft Entra ID so Microsoft trusts this page.

### 1. Register a Single-page application

1. Go to <https://entra.microsoft.com> → **Applications → App registrations →
   New registration**.
2. **Name:** anything (e.g. "Mail Bot").
3. **Supported account types:** choose based on who sends mail:
   - *Accounts in any org directory and personal Microsoft accounts* → use
     authority `common` (default in `config.js`).
   - *Single organization* → use your tenant ID as the authority.
4. **Redirect URI:** platform **Single-page application (SPA)**, value =
   the exact URL you'll open the page at, e.g. `http://localhost:3000`.
5. Click **Register**, then copy the **Application (client) ID**.

### 2. Grant the Mail.Send permission

1. In the app → **API permissions → Add a permission → Microsoft Graph →
   Delegated permissions**.
2. Add **Mail.Send** (and **User.Read** is added by default).
3. (Optional) Click **Grant admin consent** — otherwise each user consents on
   first sign-in.

### 3. Fill in config.js

```js
window.APP_CONFIG = {
  clientId: "your-application-client-id",
  authority: "https://login.microsoftonline.com/common",
  scopes: ["User.Read", "Mail.Send"],
};
```

---

## Run it

The redirect URI you registered **must match** the URL you serve from
(host + port + path). Serve the `web/` folder with any static server:

```bash
# Node (recommended) — serves on http://localhost:3000
npx serve web -l 3000

# or Python
cd web && python3 -m http.server 3000
```

Then open <http://localhost:3000> and:

1. **Sign in with Microsoft** (consent to Mail.Send the first time).
2. **Select XLSX…** and pick your spreadsheet.
3. Adjust **body format** (Text/HTML), **delay between sends**, **Save to Sent**.
4. **Start / Resume** — sends row by row with a live log and progress bar.
   - **Stop** halts; pressing **Start** again **resumes from the row it stopped on**.
   - **Restart** begins again from the first row.

> Tip: deploy `web/` to any static host (GitHub Pages, Netlify, Azure Static Web
> Apps). Just add that public URL as an additional SPA redirect URI in the app
> registration.

---

## Notes & limits

- **Sending limits:** Microsoft 365 enforces send limits (commonly ~30
  messages/minute and up to ~10,000 recipients/day for many plans). Keep a delay
  set; the app automatically honors Graph's `429 Retry-After` throttling.
- **From address:** mail is sent as the signed-in user. To send *as* another
  mailbox you'd need `Mail.Send.Shared` plus send-as rights — not covered here.
- **Privacy:** everything runs client-side in your browser. The spreadsheet is
  never uploaded anywhere except as individual messages to Microsoft Graph.
- **HTML bodies:** set body format to HTML to put markup in the `body` column.
