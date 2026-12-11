// TalentPilot Apply Assistant — service worker.
// Holds the pairing token, talks to the TalentPilot API, and remembers which tab is filling which application.
// It never submits anything to an employer: the content script fills fields and the student clicks Submit.

const DEFAULT_API = "http://localhost:3491";

async function cfg() {
  const { apiBase = DEFAULT_API, token = null, user = null } = await chrome.storage.local.get(["apiBase", "token", "user"]);
  return { apiBase: apiBase.replace(/\/+$/, ""), token, user };
}

async function api(path, opts = {}) {
  const { apiBase, token } = await cfg();
  if (!token) throw new Error("Connect the extension to TalentPilot first (click the extension icon).");
  const r = await fetch(apiBase + path, { ...opts, headers: { ...(opts.headers || {}), Authorization: `Extension ${token}` } });
  if (r.status === 401) {
    await chrome.storage.local.remove(["token", "user"]);
    throw new Error("This extension was disconnected from TalentPilot. Pair it again from Settings → Browser extension.");
  }
  if (!r.ok) {
    let detail = null;
    try { detail = (await r.json()).detail; } catch { /* not JSON */ }
    throw new Error(typeof detail === "string" ? detail : `TalentPilot returned HTTP ${r.status}`);
  }
  return r;
}

function toBase64(buf) {
  const bytes = new Uint8Array(buf);
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

const bindKey = (tabId) => `bind:${tabId}`;

async function bind(tabId, appId) {
  await chrome.storage.session.set({ [bindKey(tabId)]: { appId, filled: false, submitted: false } });
}

async function binding(tabId) {
  return (await chrome.storage.session.get(bindKey(tabId)))[bindKey(tabId)] || null;
}

async function patchBinding(tabId, patch) {
  const b = await binding(tabId);
  if (b) await chrome.storage.session.set({ [bindKey(tabId)]: { ...b, ...patch } });
}

chrome.tabs.onRemoved.addListener((tabId) => chrome.storage.session.remove(bindKey(tabId)));

const handlers = {
  async status() {
    const { apiBase, token, user } = await cfg();
    return { paired: !!token, user, apiBase };
  },

  async pair({ apiBase, code }) {
    const base = (apiBase || DEFAULT_API).replace(/\/+$/, "");
    const r = await fetch(base + "/api/extension/pair", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code, label: `Chrome on ${navigator.platform || "this computer"}` }),
    });
    const body = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(typeof body.detail === "string" ? body.detail : `Pairing failed (HTTP ${r.status})`);
    await chrome.storage.local.set({ apiBase: base, token: body.token, user: body.user });
    return { paired: true, user: body.user };
  },

  async unpair() {
    await chrome.storage.local.remove(["token", "user"]);
    return { paired: false };
  },

  async listReady() {
    return (await api("/api/extension/applications")).json();
  },

  async openAndFill({ appId, url }) {
    const tab = await chrome.tabs.create({ url });
    await bind(tab.id, appId);
    return { tabId: tab.id };
  },

  async fillTab({ appId, tabId }) {
    await bind(tabId, appId);
    await chrome.tabs.sendMessage(tabId, { type: "startFill" }).catch(() => null);
    return { ok: true };
  },

  // ---- from content scripts (sender.tab is the page's tab)
  async bindTab({ appId }, sender) {
    await bind(sender.tab.id, appId);
    return { ok: true };
  },

  async whoAmI(_, sender) {
    return sender.tab ? await binding(sender.tab.id) : null;
  },

  async getPackage({ appId }) {
    const pkg = await (await api(`/api/extension/applications/${appId}/package`)).json();
    const files = [];
    for (const f of pkg.files || []) {
      const r = await api(f.url);
      files.push({ kind: f.kind, filename: f.filename, mime: r.headers.get("content-type") || "application/pdf", base64: toBase64(await r.arrayBuffer()) });
    }
    return { ...pkg, files };
  },

  async report({ appId, event }, sender) {
    const b = sender.tab ? await binding(sender.tab.id) : null;
    if (event.type === "submitted" && (!b || !b.filled || b.submitted)) return { ignored: true };
    const r = await (await api(`/api/extension/applications/${appId}/events`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(event),
    })).json();
    if (sender.tab) await patchBinding(sender.tab.id, event.type === "filled" ? { filled: true } : { submitted: true });
    return r;
  },
};

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  const h = handlers[msg && msg.type];
  if (!h) return false;
  h(msg, sender).then((data) => sendResponse({ ok: true, data }), (e) => sendResponse({ ok: false, error: String(e.message || e) }));
  return true; // async response
});
