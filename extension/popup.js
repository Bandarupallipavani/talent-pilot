const $ = (id) => document.getElementById(id);
const call = (msg) => new Promise((res) => chrome.runtime.sendMessage(msg, (r) => res(r || { ok: false, error: chrome.runtime.lastError?.message })));

function say(text, err = false) {
  $("msg").textContent = text || "";
  $("msg").className = err ? "err" : "";
}

async function ensureHostPermission(apiBase) {
  const u = new URL(apiBase);
  if (u.hostname === "localhost" || u.hostname === "127.0.0.1") return true; // declared in the manifest
  return chrome.permissions.request({ origins: [`${u.origin}/*`] });
}

async function render() {
  const st = await call({ type: "status" });
  const s = st.ok ? st.data : { paired: false };
  $("pair").hidden = s.paired;
  $("main").hidden = !s.paired;
  if (!s.paired) {
    $("apiBase").value = s.apiBase || "http://localhost:3491";
    return;
  }
  $("who").textContent = s.user ? `${s.user.full_name} (${s.user.email})` : "TalentPilot";
  const list = await call({ type: "listReady" });
  const ul = $("apps");
  ul.textContent = "";
  if (!list.ok) { say(list.error, true); if (/pair it again|connect the extension/i.test(list.error)) render(); return; }
  if (!list.data.length) {
    const li = document.createElement("li");
    li.innerHTML = '<span class="muted">Nothing to submit. Approve an application in TalentPilot first.</span>';
    ul.appendChild(li);
  }
  for (const a of list.data) {
    const li = document.createElement("li");
    const t = document.createElement("div");
    t.className = "t";
    t.innerHTML = "<b></b><span></span>";
    t.querySelector("b").textContent = a.title;
    t.querySelector("span").textContent = a.company + (a.ats ? ` · ${a.ats}` : "");
    const b = document.createElement("button");
    b.textContent = "Open & fill";
    b.disabled = !a.apply_url;
    b.onclick = async () => {
      const r = await call({ type: "openAndFill", appId: a.id, url: a.apply_url });
      if (!r.ok) say(r.error, true); else window.close();
    };
    li.append(t, b);
    ul.appendChild(li);
  }
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  const onForm = tab && /^https?:/.test(tab.url || "") && list.data.length > 0;
  $("thisTab").hidden = !onForm;
  if (onForm) {
    $("tabApp").textContent = "";
    for (const a of list.data) $("tabApp").add(new Option(`${a.title} — ${a.company}`, a.id));
    $("fillTab").onclick = async () => {
      const r = await call({ type: "fillTab", appId: $("tabApp").value, tabId: tab.id });
      if (!r.ok) say(r.error, true); else window.close();
    };
  }
}

$("connect").onclick = async () => {
  const apiBase = ($("apiBase").value || "http://localhost:3491").trim();
  const code = $("code").value.trim();
  if (!code) return say("Enter the pairing code from TalentPilot.", true);
  try {
    if (!(await ensureHostPermission(apiBase))) return say("The extension needs permission to reach your TalentPilot address.", true);
  } catch { return say("That address doesn't look right.", true); }
  $("connect").disabled = true;
  const r = await call({ type: "pair", apiBase, code });
  $("connect").disabled = false;
  if (!r.ok) return say(r.error, true);
  say("Connected.");
  render();
};

$("disconnect").onclick = async () => {
  await call({ type: "unpair" });
  say("Disconnected. Revoke it in TalentPilot → Settings too if you no longer use this browser.");
  render();
};

render();
