/* Outlook Mail Bot - Microsoft Graph API web client.
 *
 * Signs in with MSAL, reads an XLSX (email/subject/body columns), and sends
 * each row via POST /me/sendMail. Supports Stop and resume-from-round, mirroring
 * the desktop version.
 */
(function () {
  "use strict";

  const GRAPH_SENDMAIL = "https://graph.microsoft.com/v1.0/me/sendMail";
  const CONFIG = window.APP_CONFIG || {};
  const REQUIRED = ["email", "subject", "body"];

  // --- State ---------------------------------------------------------------
  let pca = null;
  let rows = [];
  let nextRound = 0; // index of the next row to send (0-based)
  let running = false;
  let stopFlag = false;

  // --- DOM ----------------------------------------------------------------
  const $ = (id) => document.getElementById(id);
  const els = {
    signin: $("signin"),
    signout: $("signout"),
    account: $("account"),
    file: $("file"),
    fileinfo: $("fileinfo"),
    bodyformat: $("bodyformat"),
    delay: $("delay"),
    savesent: $("savesent"),
    start: $("start"),
    stop: $("stop"),
    restart: $("restart"),
    bar: $("bar"),
    status: $("status"),
    log: $("log"),
  };

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  function setStatus(text, kind) {
    els.status.textContent = text;
    els.status.style.color =
      kind === "err" ? "var(--err)" : kind === "info" ? "var(--muted)" : "var(--ok)";
  }

  function log(msg, kind) {
    const line = document.createElement("div");
    if (kind) line.className = kind;
    const t = new Date().toLocaleTimeString();
    line.textContent = `[${t}] ${msg}`;
    els.log.appendChild(line);
    els.log.scrollTop = els.log.scrollHeight;
  }

  function setProgress(done, total) {
    const pct = total ? Math.round((done / total) * 100) : 0;
    els.bar.style.width = pct + "%";
  }

  // --- Auth ----------------------------------------------------------------
  async function initMsal() {
    if (!CONFIG.clientId || CONFIG.clientId.includes("PASTE")) {
      setStatus("Set your clientId in config.js before signing in.", "err");
      els.signin.disabled = true;
      return;
    }
    pca = new msal.PublicClientApplication({
      auth: {
        clientId: CONFIG.clientId,
        authority: CONFIG.authority,
        redirectUri: window.location.origin + window.location.pathname,
      },
      cache: { cacheLocation: "localStorage" },
    });
    await pca.initialize();
    const accounts = pca.getAllAccounts();
    if (accounts.length) {
      pca.setActiveAccount(accounts[0]);
      showSignedIn(accounts[0]);
    }
  }

  function showSignedIn(account) {
    els.account.textContent = account.username || account.name || "Signed in";
    els.signin.classList.add("hidden");
    els.signout.classList.remove("hidden");
  }

  function showSignedOut() {
    els.account.textContent = "Not signed in";
    els.signin.classList.remove("hidden");
    els.signout.classList.add("hidden");
  }

  async function signIn() {
    try {
      const result = await pca.loginPopup({ scopes: CONFIG.scopes });
      pca.setActiveAccount(result.account);
      showSignedIn(result.account);
      setStatus("Signed in.", "info");
      log("Signed in as " + result.account.username, "ok");
    } catch (e) {
      setStatus("Sign-in failed: " + e.message, "err");
      log("Sign-in failed: " + e.message, "err");
    }
  }

  async function signOut() {
    const account = pca.getActiveAccount();
    showSignedOut();
    try {
      await pca.logoutPopup({ account });
    } catch (_) {
      /* ignore */
    }
  }

  async function getToken() {
    const account = pca.getActiveAccount();
    if (!account) throw new Error("Not signed in.");
    const req = { scopes: ["Mail.Send"], account };
    try {
      const r = await pca.acquireTokenSilent(req);
      return r.accessToken;
    } catch (_) {
      const r = await pca.acquireTokenPopup(req);
      return r.accessToken;
    }
  }

  // --- Spreadsheet ---------------------------------------------------------
  function parseWorkbook(data, name) {
    const wb = XLSX.read(data, { type: "array" });
    const ws = wb.Sheets[wb.SheetNames[0]];
    const json = XLSX.utils.sheet_to_json(ws, { defval: "" });
    if (!json.length) throw new Error("Sheet has no data rows.");

    // Normalize header keys to lowercase/trimmed.
    const norm = json.map((r) => {
      const o = {};
      for (const k of Object.keys(r)) o[String(k).trim().toLowerCase()] = r[k];
      return o;
    });
    const header = Object.keys(norm[0]);
    const missing = REQUIRED.filter((c) => !header.includes(c));
    if (missing.length) {
      throw new Error(
        "Missing required column(s): " + missing.join(", ") +
        ". Expected: " + REQUIRED.join(", ") + "."
      );
    }
    rows = norm
      .map((r) => ({
        email: String(r.email || "").trim(),
        subject: String(r.subject || ""),
        body: String(r.body || ""),
      }))
      .filter((r) => r.email);
    nextRound = 0;
    setProgress(0, rows.length);
    els.fileinfo.textContent = `${name}  (${rows.length} rows)`;
    setStatus("Loaded " + rows.length + " rows.", "info");
    log("Loaded " + rows.length + " rows from " + name, "info");
  }

  function onFile(ev) {
    const file = ev.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        parseWorkbook(new Uint8Array(reader.result), file.name);
      } catch (e) {
        setStatus(e.message, "err");
        log(e.message, "err");
        rows = [];
        els.fileinfo.textContent = "No file selected";
      }
    };
    reader.readAsArrayBuffer(file);
  }

  // --- Sending -------------------------------------------------------------
  function buildMessage(row, bodyType) {
    const recipients = row.email
      .split(/[;,]/)
      .map((a) => a.trim())
      .filter(Boolean)
      .map((address) => ({ emailAddress: { address } }));
    return {
      subject: row.subject,
      body: { contentType: bodyType, content: row.body },
      toRecipients: recipients,
    };
  }

  async function sendOne(token, row, opts) {
    const resp = await fetch(GRAPH_SENDMAIL, {
      method: "POST",
      headers: {
        Authorization: "Bearer " + token,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message: buildMessage(row, opts.bodyType),
        saveToSentItems: opts.saveSent,
      }),
    });
    if (resp.status === 202) return { ok: true };
    if (resp.status === 429) {
      const retry = parseInt(resp.headers.get("Retry-After") || "5", 10);
      return { ok: false, retryAfter: retry };
    }
    let detail = resp.status + " " + resp.statusText;
    try {
      const j = await resp.json();
      if (j && j.error && j.error.message) detail += " - " + j.error.message;
    } catch (_) {
      /* non-JSON */
    }
    return { ok: false, error: detail };
  }

  async function run() {
    if (running) return;
    if (!pca || !pca.getActiveAccount()) {
      setStatus("Sign in first.", "err");
      return;
    }
    if (!rows.length) {
      setStatus("Select an XLSX file first.", "err");
      return;
    }
    if (nextRound >= rows.length) nextRound = 0;

    const opts = {
      bodyType: els.bodyformat.value === "HTML" ? "HTML" : "Text",
      saveSent: els.savesent.checked,
      delayMs: Math.max(0, parseFloat(els.delay.value || "0")) * 1000,
    };

    running = true;
    stopFlag = false;
    els.start.disabled = true;
    els.stop.disabled = false;
    const total = rows.length;
    const startAt = nextRound;
    setStatus(
      (startAt > 0 ? "Resuming" : "Starting") + " from row " + (startAt + 1) + "...",
      "info"
    );

    for (let i = startAt; i < total; i++) {
      if (stopFlag) break;
      nextRound = i; // remember: a stop here resumes from this row
      const row = rows[i];
      setStatus(`Sending ${i + 1}/${total}: ${row.email}`, "info");

      try {
        const token = await getToken();
        let res = await sendOne(token, row, opts);
        // Honor Graph throttling.
        while (!res.ok && res.retryAfter && !stopFlag) {
          log(`Throttled (429). Waiting ${res.retryAfter}s...`, "info");
          await sleep(res.retryAfter * 1000);
          res = await sendOne(token, row, opts);
        }
        if (res.ok) {
          log(`Sent #${i + 1} -> ${row.email}`, "ok");
          nextRound = i + 1;
        } else {
          log(`FAILED #${i + 1} -> ${row.email}: ${res.error}`, "err");
          nextRound = i + 1; // skip the bad row and continue
        }
      } catch (e) {
        log(`ERROR #${i + 1} -> ${row.email}: ${e.message}`, "err");
        nextRound = i; // token/network problem: retry this row on resume
        break;
      }

      setProgress(nextRound, total);
      if (i < total - 1 && !stopFlag && opts.delayMs) await sleep(opts.delayMs);
    }

    running = false;
    els.start.disabled = false;
    els.stop.disabled = true;

    if (stopFlag) {
      setStatus(`Stopped - will resume from row ${nextRound + 1}.`, "info");
      log(`Stopped at row ${nextRound + 1}.`, "info");
    } else if (nextRound >= total) {
      setProgress(total, total);
      setStatus(`Done - ${total} rows processed.`, "ok");
      log(`Done - ${total} rows processed.`, "ok");
      nextRound = 0;
    } else {
      setStatus(`Paused at row ${nextRound + 1} (see log). Press Start to retry.`, "err");
    }
  }

  function stop() {
    if (running) {
      stopFlag = true;
      setStatus("Stopping...", "info");
    }
  }

  function restart() {
    stopFlag = true;
    nextRound = 0;
    setProgress(0, rows.length);
    // Let any in-flight loop unwind, then start fresh.
    setTimeout(() => {
      if (!running) run();
    }, 300);
  }

  // --- Wire up -------------------------------------------------------------
  els.signin.addEventListener("click", signIn);
  els.signout.addEventListener("click", signOut);
  els.file.addEventListener("change", onFile);
  els.start.addEventListener("click", run);
  els.stop.addEventListener("click", stop);
  els.restart.addEventListener("click", restart);

  initMsal();
})();
