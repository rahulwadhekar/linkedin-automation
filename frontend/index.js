// ═══════════════════════════════════════════════════════
//  LeadPilot Dev Console — index.js
// ═══════════════════════════════════════════════════════

// ── STATE ──
let TOKEN = localStorage.getItem("lp_token") || "";
let leadsCache = [];

// ── INIT ──
document.addEventListener("DOMContentLoaded", () => {
  // Inject toast element
  const toast = document.createElement("div");
  toast.id = "toast";
  document.body.appendChild(toast);

  // Restore token display
  if (TOKEN) {
    document.getElementById("token-display").value = TOKEN;
    setBadge("auth-badge", "ok", "OK");
  }

  // Sidebar nav
  document.querySelectorAll(".nav-links li").forEach((li) => {
    li.addEventListener("click", () => {
      document.querySelectorAll(".nav-links li").forEach((x) => x.classList.remove("active"));
      document.querySelectorAll(".page").forEach((p) => p.classList.remove("active"));
      li.classList.add("active");
      const pageId = "page-" + li.dataset.page;
      document.getElementById(pageId)?.classList.add("active");
    });
  });

  pingServer();
});

// ═══════════════════════════════════════════════════════
//  UTILITIES
// ═══════════════════════════════════════════════════════

function baseURL() {
  return (document.getElementById("base-url")?.value || "http://localhost:8000").replace(/\/$/, "");
}

function log(msg) {
  document.getElementById("log-text").textContent = msg;
}

function showToast(msg, type = "ok") {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.className = `show toast-${type}`;
  clearTimeout(t._timer);
  t._timer = setTimeout(() => { t.className = ""; }, 3200);
}

function setBadge(id, type, label) {
  const el = document.getElementById(id);
  if (!el) return;
  el.className = `badge badge-${type}`;
  el.textContent = label;
}

function authHeaders() {
  return {
    "Content-Type": "application/json",
    ...(TOKEN ? { "Authorization": `Bearer ${TOKEN}` } : {})
  };
}

async function apiFetch(path, opts = {}) {
  const url = baseURL() + path;
  log(`→ ${opts.method || "GET"} ${path}`);
  try {
    const res = await fetch(url, {
      headers: authHeaders(),
      ...opts,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const msg = data?.detail || JSON.stringify(data) || res.statusText;
      throw new Error(msg);
    }
    return data;
  } catch (err) {
    log(`✗ ${err.message}`);
    showToast(err.message, "err");
    throw err;
  }
}

// ═══════════════════════════════════════════════════════
//  PAGE: AUTH
// ═══════════════════════════════════════════════════════

async function pingServer() {
  const url = baseURL() + "/api/auth/me";
  log("Pinging server...");
  try {
    const res = await fetch(url, { headers: authHeaders() });
    if (res.status === 401 || res.ok) {
      setBadge("api-status", "ok", "UP");
      log("Server is up.");
      showToast("Server reachable", "ok");
    } else {
      throw new Error(`HTTP ${res.status}`);
    }
  } catch {
    setBadge("api-status", "err", "DOWN");
    log("Server unreachable. Check BASE URL.");
    showToast("Cannot reach server", "err");
  }
}

async function doLogin() {
  const email = document.getElementById("login-email").value.trim();
  const pass = document.getElementById("login-pass").value.trim();
  if (!email || !pass) return showToast("Fill email and password", "warn");

  try {
    // FastAPI default token endpoint uses form data
    const res = await fetch(baseURL() + "/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ username: email, password: pass }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data?.detail || "Login failed");

    TOKEN = data.access_token;
    localStorage.setItem("lp_token", TOKEN);
    document.getElementById("token-display").value = TOKEN;
    setBadge("auth-badge", "ok", "OK");
    log("Logged in ✓");
    showToast("Logged in!", "ok");
  } catch (err) {
    // Also try JSON body login
    try {
      const data = await apiFetch("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password: pass }),
      });
      TOKEN = data.access_token;
      localStorage.setItem("lp_token", TOKEN);
      document.getElementById("token-display").value = TOKEN;
      setBadge("auth-badge", "ok", "OK");
      log("Logged in ✓");
      showToast("Logged in!", "ok");
    } catch {
      setBadge("auth-badge", "err", "FAIL");
    }
  }
}

async function doRegister() {
  const email = document.getElementById("reg-email").value.trim();
  const pass = document.getElementById("reg-pass").value.trim();
  if (!email || !pass) return showToast("Fill registration fields", "warn");
  try {
    await apiFetch("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password: pass }),
    });
    showToast("Registered! Now login.", "ok");
    log("Registration success");
    document.getElementById("login-email").value = email;
    document.getElementById("login-pass").value = pass;
  } catch {}
}

// ═══════════════════════════════════════════════════════
//  PAGE: ACCOUNT
// ═══════════════════════════════════════════════════════

/**
 * Create LinkedIn account record + immediately trigger
 * Playwright-based browser login on the server side.
 *
 * Backend flow expected:
 *   POST /api/linkedin/accounts   → creates account, returns { id }
 *   POST /api/linkedin/connect-account  → triggers playwright with account_id
 *
 * NOTE: The server opens a real browser window on the server machine.
 * The user must complete LinkedIn login there, then come back and
 * press "Refresh" on the accounts table to see status update.
 */
async function createAccountAndConnect() {
  if (!TOKEN) return showToast("Login first", "warn");

  const email = document.getElementById("acc-email").value.trim();
  const dailyLimit = parseInt(document.getElementById("acc-daily-limit").value) || 10;

  if (!email) return showToast("Enter LinkedIn email", "warn");

  log("Creating account...");

  try {
    // Step 1: Create account
    const account = await apiFetch("/api/linkedin/accounts", {
      method: "POST",
      body: JSON.stringify({ email, daily_limit: dailyLimit }),
    });

    const accountId = account.id;
    log(`Account created: id=${accountId}. Triggering login...`);
    showToast(`Account #${accountId} created. Opening browser...`, "ok");

    // Step 2: Trigger playwright login (session saved automatically on server)
    await apiFetch("/api/linkedin/connect-account", {
      method: "POST",
      body: JSON.stringify({ account_id: accountId }),
    });

    showToast("Browser opened on server — complete login there!", "warn");
    log("⏳ Awaiting manual login in server browser...");

    await loadAccounts();
  } catch {}
}

async function uploadSession() {
  if (!TOKEN) return showToast("Login first", "warn");

  const accountId = document.getElementById("manual-acc-id").value;
  const rawJson = document.getElementById("manual-session-json").value.trim();

  if (!accountId) return showToast("Enter account_id", "warn");
  if (!rawJson) return showToast("Paste session JSON", "warn");

  let sessionJson;
  try {
    sessionJson = JSON.parse(rawJson);
  } catch {
    return showToast("Invalid JSON", "err");
  }

  try {
    await apiFetch("/api/linkedin/upload-session", {
      method: "POST",
      body: JSON.stringify({ account_id: parseInt(accountId), session_json: sessionJson }),
    });
    showToast("Session uploaded!", "ok");
    log("Session uploaded for account " + accountId);
    document.getElementById("manual-session-json").value = "";
  } catch {}
}

async function loadAccounts() {
  if (!TOKEN) return showToast("Login first", "warn");
  log("Loading accounts...");
  try {
    const accounts = await apiFetch("/api/linkedin/accounts");
    renderAccountsTable(accounts);
  } catch {}
}

function renderAccountsTable(accounts) {
  const wrap = document.getElementById("accounts-table");

  if (!Array.isArray(accounts) || accounts.length === 0) {
    wrap.innerHTML = `<div class="mono-block" style="color:var(--text-muted)">No accounts found.</div>`;
    return;
  }

  const rows = accounts.map((a) => {
    const status = a.status === "active"
      ? `<span class="pill pill-sent">active</span>`
      : `<span class="pill pill-default">${a.status}</span>`;
    const used = `${a.daily_used ?? 0} / ${a.daily_limit ?? "?"}`;
    const last = a.last_used_at ? new Date(a.last_used_at).toLocaleString() : "—";
    return `<tr>
      <td>${a.id}</td>
      <td>${a.email || "—"}</td>
      <td>${status}</td>
      <td>${used}</td>
      <td>${last}</td>
    </tr>`;
  }).join("");

  wrap.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>ID</th><th>Email</th><th>Status</th><th>Used Today</th><th>Last Used</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>`;
}

// ═══════════════════════════════════════════════════════
//  PAGE: SCRAPE
// ═══════════════════════════════════════════════════════

async function enqueueScrape() {
  if (!TOKEN) return showToast("Login first", "warn");
  const filterUrl = document.getElementById("filter-url").value.trim();
  if (!filterUrl) return showToast("Enter LinkedIn search URL", "warn");

  try {
    await apiFetch("/api/leads/linkedin-fetch", {
      method: "POST",
      body: JSON.stringify({ filter_url: filterUrl }),
    });
    showToast("Scrape job queued ✓", "ok");
    log("Scrape job added to Redis queue");
  } catch {}
}

async function enqueueProcess() {
  if (!TOKEN) return showToast("Login first", "warn");
  try {
    await apiFetch("/api/leads/process-my-leads", { method: "POST" });
    showToast("Process leads job queued ✓", "ok");
    log("Process leads job queued");
  } catch {}
}

async function enqueueEngage() {
  if (!TOKEN) return showToast("Login first", "warn");
  try {
    await apiFetch("/api/engagement/engage-posts", { method: "POST" });
    showToast("Engage posts job queued ✓", "ok");
    log("Engage posts job queued");
  } catch {}
}

async function enqueueDM() {
  if (!TOKEN) return showToast("Login first", "warn");
  try {
    await apiFetch("/api/engagement/send-dm", { method: "POST" });
    showToast("Send DM job queued ✓", "ok");
    log("DM job queued");
  } catch {}
}

async function checkQueue() {
  // Redis queue depth isn't exposed via your API yet — show placeholder
  const el = document.getElementById("queue-info");
  el.textContent = "Queue depth check not yet implemented in API.\nAdd GET /api/queue/status to expose Redis LLEN.";
  log("Queue status: no endpoint available yet");
}

// ═══════════════════════════════════════════════════════
//  PAGE: LEADS
// ═══════════════════════════════════════════════════════

async function loadLeads() {
  if (!TOKEN) return showToast("Login first", "warn");
  log("Fetching leads...");
  try {
    const data = await apiFetch("/api/leads/");
    leadsCache = Array.isArray(data) ? data : (data.leads || []);
    renderLeads(leadsCache);
    log(`Loaded ${leadsCache.length} leads`);
  } catch {}
}

function filterLeads() {
  const q = document.getElementById("lead-filter").value.toLowerCase();
  const filtered = leadsCache.filter((l) =>
    (l.status || "").toLowerCase().includes(q) ||
    (l.linkedin_url || "").toLowerCase().includes(q) ||
    (l.name || "").toLowerCase().includes(q)
  );
  renderLeads(filtered);
}

function pillForStatus(s) {
  const map = {
    new: "pill-new",
    connection_sent: "pill-sent",
    sent: "pill-sent",
    withdrawn: "pill-withdrawn",
  };
  return `<span class="pill ${map[s] || "pill-default"}">${s}</span>`;
}

function renderLeads(leads) {
  const wrap = document.getElementById("leads-table-wrap");

  if (!leads.length) {
    wrap.innerHTML = `<div class="mono-block" style="color:var(--text-muted)">No leads found.</div>`;
    return;
  }

  const rows = leads.map((l) => `
    <tr>
      <td>${l.id}</td>
      <td class="url-cell" title="${l.linkedin_url}">
        <a href="${l.linkedin_url}" target="_blank" style="color:var(--accent);text-decoration:none">${l.linkedin_url}</a>
      </td>
      <td>${l.name || "—"}</td>
      <td>${l.title || "—"}</td>
      <td>${l.company || "—"}</td>
      <td>${pillForStatus(l.connection_status || l.status || "—")}</td>
      <td>${l.created_at ? new Date(l.created_at).toLocaleDateString() : "—"}</td>
    </tr>`).join("");

  wrap.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>ID</th><th>LinkedIn URL</th><th>Name</th><th>Title</th><th>Company</th><th>Status</th><th>Added</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
    <div style="margin-top:10px;color:var(--text-muted);font-size:11px">${leads.length} leads shown</div>`;
}
