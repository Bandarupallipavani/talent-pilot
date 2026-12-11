// TalentPilot Apply Assistant — content script.
// Runs on employer application pages. When this tab was opened for an approved TalentPilot application, it fills the
// fields with the answers the student approved, attaches the tailored resume, highlights what still needs the student,
// and then stops. It never clicks Submit and never touches CAPTCHAs; the student does both.
(() => {
  if (window.__talentpilotLoaded) return;
  window.__talentpilotLoaded = true;

  const FRAG = /[#&]tp-apply=([0-9a-f-]{36})/i;
  const send = (msg) => new Promise((res) => chrome.runtime.sendMessage(msg, (r) => res(r || { ok: false, error: chrome.runtime.lastError?.message })));
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const norm = (s) => String(s || "").replace(/\s+/g, " ").replace(/[*:]\s*$/, "").trim().toLowerCase();

  // Let the TalentPilot web app know the extension is installed (only on its own origin).
  chrome.storage.local.get(["apiBase", "token"]).then(({ apiBase = "http://localhost:3491", token }) => {
    try {
      if (new URL(apiBase).origin === location.origin) document.documentElement.dataset.tpExtension = token ? "paired" : "installed";
    } catch { /* bad apiBase */ }
  });

  // ------------------------------------------------------------------ page detection
  const formRoot = () =>
    document.querySelector("#application-form, form#application_form, form[action*='applications'], form.application-form") ||
    (document.querySelector("#first_name, [data-qa='name-input'], input[name='name'][required]")?.closest("form") ?? null);

  const hasCaptcha = () =>
    !!document.querySelector(".g-recaptcha, .h-captcha, iframe[src*='recaptcha'], iframe[src*='hcaptcha'], [data-sitekey], #grecaptcha, .grecaptcha-badge");

  function isConfirmation() {
    if (formRoot() && document.querySelector("#first_name, [data-qa='name-input']")) return false;
    const path = location.pathname.toLowerCase();
    const text = norm(document.body?.innerText).slice(0, 4000);
    const said = /thank you for (applying|your application|your interest)|application (has been )?(received|submitted)|we('ve| have) received your application/.test(text);
    // Text alone is enough once the form is gone; the service worker also requires that this tab filled the form first.
    return said || (/\/(confirmation|thanks|thank-you)\b/.test(path) && /thank/.test(text));
  }

  // ------------------------------------------------------------------ setting values like a person would
  function setNative(el, value) {
    const proto = el instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype
      : el instanceof HTMLSelectElement ? HTMLSelectElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, "value").set.call(el, value);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
  }

  function safeClick(el) {
    // Never press anything that could submit the form.
    if (!el || el.matches("button, [type=submit], [type=image]") || el.closest("button[type=submit]")) return false;
    el.click();
    return true;
  }

  function labelFor(el) {
    if (el.id) {
      const l = document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
      if (l) return l.innerText;
    }
    return el.closest("label")?.innerText || el.getAttribute("aria-label") || el.placeholder || "";
  }

  function byKey(key) {
    if (!key) return [];
    const byId = document.getElementById(key);
    if (byId) return [byId];
    return [...document.querySelectorAll(`[name="${CSS.escape(key)}"]`)].filter((e) => e.type !== "hidden");
  }

  function byQuestion(question) {
    const q = norm(question);
    if (!q) return [];
    for (const l of document.querySelectorAll("label, legend, .application-label, .text")) {
      if (norm(l.innerText) !== q) continue;
      const target = l.htmlFor ? document.getElementById(l.htmlFor) : null;
      if (target) return [target];
      const scope = l.closest(".field, .application-question, fieldset, li, .field-wrapper, div") || l.parentElement;
      const els = [...scope.querySelectorAll("input:not([type=hidden]), textarea, select")];
      if (els.length) return els;
    }
    return [];
  }

  const isCombo = (el) => el.matches("input.select__input, input[role='combobox'][aria-autocomplete]");

  async function setCombo(input, answer) {
    input.focus();
    const control = input.closest("[class*='control']") || input.parentElement;
    control.dispatchEvent(new MouseEvent("mousedown", { bubbles: true }));
    setNative(input, answer);
    for (let i = 0; i < 10; i++) {
      await sleep(80);
      const lb = document.getElementById(input.getAttribute("aria-controls") || "") || document.querySelector("[role='listbox']");
      const opt = [...(lb || document).querySelectorAll("[role='option']")].find((o) => norm(o.innerText) === norm(answer));
      if (opt) { opt.click(); await sleep(50); return true; }
    }
    input.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    return false;
  }

  function setChoice(els, answer) {
    const wanted = String(answer).split(/\s*[,;]\s*/).map(norm).filter(Boolean);
    let hit = 0;
    for (const el of els.filter((e) => e.type === "radio" || e.type === "checkbox")) {
      const label = norm(el.value) || norm(labelFor(el));
      const match = wanted.includes(norm(el.value)) || wanted.includes(norm(labelFor(el))) || wanted.includes(label);
      if (match) { if (!el.checked) safeClick(el); hit++; }
    }
    return hit > 0;
  }

  function setSelect(el, answer) {
    const opt = [...el.options].find((o) => norm(o.text) === norm(answer) || norm(o.value) === norm(answer));
    if (!opt) return false;
    setNative(el, opt.value);
    return true;
  }

  function setFile(input, f) {
    const bytes = Uint8Array.from(atob(f.base64), (c) => c.charCodeAt(0));
    const dt = new DataTransfer();
    dt.items.add(new File([bytes], f.filename, { type: f.mime }));
    input.files = dt.files;
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
    return input.files.length === 1;
  }

  // ------------------------------------------------------------------ highlight + panel
  const marked = new Set();
  function mark(el, kind) {
    if (!el) return;
    const target = el.type === "file" ? (el.closest(".field-wrapper, .application-question, li, div") || el) : (el.closest("[class*='control']") || el);
    target.style.outline = kind === "ok" ? "2px solid #0f766e" : "2px solid #d97706";
    target.style.outlineOffset = "2px";
    marked.add(target);
  }

  let panelHost = null;
  function panel(html) {
    if (window.top !== window && !formRoot()) return;
    if (!panelHost) {
      panelHost = document.createElement("div");
      panelHost.id = "talentpilot-apply-panel";
      panelHost.attachShadow({ mode: "open" });
      document.documentElement.appendChild(panelHost);
    }
    panelHost.shadowRoot.innerHTML = `
      <style>
        .p{position:fixed;right:16px;bottom:16px;z-index:2147483647;width:340px;max-height:70vh;overflow:auto;background:#fbfaf7;color:#1c1917;
           border:1px solid #d6d3d1;border-left:4px solid #0f766e;border-radius:8px;box-shadow:0 8px 28px rgba(0,0,0,.18);
           font:13px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;padding:12px 14px}
        h3{margin:0 0 6px;font-size:13px;font-weight:600;color:#0f766e}
        ul{margin:6px 0;padding-left:18px} li{margin:2px 0} .warn{color:#b45309} .muted{color:#57534e;font-size:12px}
        .row{display:flex;gap:8px;margin-top:10px} button{font:inherit;border:1px solid #d6d3d1;background:#fff;border-radius:6px;padding:4px 10px;cursor:pointer}
      </style>
      <div class="p" role="status" aria-live="polite">${html}
        <div class="row"><button id="again">Fill again</button><button id="close">Close</button></div>
      </div>`;
    panelHost.shadowRoot.getElementById("close").onclick = () => panelHost.remove();
    panelHost.shadowRoot.getElementById("again").onclick = () => { panelHost.shadowRoot.innerHTML = ""; run(true); };
  }
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ------------------------------------------------------------------ fill
  const GENERIC = [
    [/first.?name|given.?name|fname/, "first_name"], [/last.?name|family.?name|surname|lname/, "last_name"],
    [/^(full.?)?name$|your name|full name/, "full_name"], [/e-?mail/, "email"], [/phone|mobile/, "phone"],
    [/linkedin/, "linkedin"], [/github/, "github"], [/portfolio|personal.?(site|website)/, "portfolio"],
  ];

  async function fill(appId) {
    const res = await send({ type: "getPackage", appId });
    if (!res.ok) { panel(`<h3>TalentPilot</h3><div class="warn">${esc(res.error)}</div>`); return; }
    const pkg = res.data;
    const filesByKind = Object.fromEntries((pkg.files || []).map((f) => [f.kind, f]));
    let filled = 0;
    const needs = [], kept = [];
    const handled = new Set();

    for (const f of pkg.fields || []) {
      let els = byKey(f.key);
      if (!els.length) els = byQuestion(f.question);
      if (!els.length) { if (f.required && !String(f.answer || "").trim()) needs.push(f.question); continue; }
      els.forEach((e) => handled.add(e));
      const el = els[0];
      if (f.type === "file" || el.type === "file") {
        const file = /cover/i.test(f.key || f.question) ? filesByKind.cover_letter : filesByKind.resume;
        if (file && el.type === "file" && setFile(el, file)) { filled++; mark(el, "ok"); } else if (f.required) { needs.push(f.question); mark(el, "warn"); }
        continue;
      }
      const answer = String(f.answer || "").trim();
      if (!answer) { if (f.required || f.source === "needs_you") { needs.push(f.question); mark(el, "warn"); } continue; }
      let ok = false;
      if (el.type === "radio" || el.type === "checkbox") ok = setChoice(els, answer);
      else if (el instanceof HTMLSelectElement) ok = setSelect(el, answer);
      else if (isCombo(el)) ok = await setCombo(el, answer);
      else if (el.value && norm(el.value) !== norm(answer)) { kept.push(f.question); continue; } // keep what the student typed
      else { setNative(el, answer); el.dispatchEvent(new Event("blur", { bubbles: true })); ok = true; }
      if (ok) { filled++; mark(el, "ok"); } else { needs.push(f.question); mark(el, "warn"); }
    }

    // Basic identity fields on forms TalentPilot couldn't read ahead of time.
    const root = formRoot() || document;
    for (const el of root.querySelectorAll("input[type=text], input[type=email], input[type=tel], input[type=url], input:not([type])")) {
      if (handled.has(el) || el.value || el.disabled || el.readOnly || isCombo(el) || el.offsetParent === null) continue;
      const d = norm([el.name, el.id, el.getAttribute("autocomplete"), labelFor(el)].join(" "));
      const hit = GENERIC.find(([re]) => re.test(d));
      const val = hit && pkg.profile?.[hit[1]];
      if (val) { setNative(el, val); filled++; mark(el, "ok"); }
    }
    if (!(pkg.fields || []).some((f) => f.type === "file")) {
      const fileInput = [...root.querySelectorAll("input[type=file]")].find((e) => /resume|cv/i.test(e.name + e.id + labelFor(e)) && !e.files?.length);
      if (fileInput && filesByKind.resume && setFile(fileInput, filesByKind.resume)) { filled++; mark(fileInput, "ok"); }
    }

    const captcha = hasCaptcha();
    const first = [...marked].find((m) => m.style.outlineColor === "rgb(217, 119, 6)");
    if (first) first.scrollIntoView({ block: "center", behavior: "smooth" });
    panel(`<h3>TalentPilot filled ${filled} field${filled === 1 ? "" : "s"}</h3>
      <div>${esc(pkg.job.title)} · ${esc(pkg.job.company)}</div>
      ${needs.length ? `<div class="warn" style="margin-top:8px">Still needs you (outlined in amber):</div><ul>${needs.map((q) => `<li>${esc(q)}</li>`).join("")}</ul>` : ""}
      ${kept.length ? `<div class="muted">Kept what you'd already typed in: ${kept.map(esc).join(", ")}</div>` : ""}
      ${captcha ? `<div class="warn" style="margin-top:6px">This form has a CAPTCHA — complete it yourself.</div>` : ""}
      <div class="muted" style="margin-top:8px">Check every field, then click <b>Submit</b> yourself. TalentPilot never submits for you. Demographic and other voluntary questions are left for you.</div>`);
    await send({ type: "report", appId, event: { type: "filled", url: location.href, filled, needs_attention: needs, captcha } });
    watchForConfirmation(appId);
  }

  let watching = false;
  function watchForConfirmation(appId) {
    if (watching) return;
    watching = true;
    let lastHref = location.href;
    const tick = async () => {
      if (isConfirmation()) {
        const r = await send({ type: "report", appId, event: { type: "submitted", url: location.href } });
        if (r.ok && !r.data?.ignored) panel(`<h3>Application submitted</h3><div>The employer's confirmation page loaded. TalentPilot marked this application as applied.</div>`);
        else if (!r.ok) panel(`<h3>TalentPilot</h3><div class="warn">Couldn't record the submission: ${esc(r.error)}. Mark it as submitted in TalentPilot.</div>`);
        return;
      }
      if (location.href !== lastHref) lastHref = location.href;
      setTimeout(tick, 1500);
    };
    setTimeout(tick, 1500);
  }

  // ------------------------------------------------------------------ start
  let running = false;
  async function run(force = false) {
    if (running) return;
    running = true;
    try {
      const m = location.hash.match(FRAG);
      let b = null;
      if (m) {
        await send({ type: "bindTab", appId: m[1] });
        history.replaceState(null, "", location.href.replace(/[#&]tp-apply=[^&]*/i, ""));
      }
      const who = await send({ type: "whoAmI" });
      b = who.ok ? who.data : null;
      if (!b) return;
      if (b.filled && !force) {
        if (isConfirmation() && !b.submitted) watchForConfirmation(b.appId);
        else if (formRoot()) watchForConfirmation(b.appId);
        return;
      }
      if (!formRoot()) {
        if (window.top === window && !isConfirmation())
          panel(`<h3>TalentPilot</h3><div>Open the application form on this page (for example, click <b>Apply</b>) and TalentPilot will fill it.</div>`);
        return;
      }
      await fill(b.appId);
    } finally {
      running = false;
    }
  }

  chrome.runtime.onMessage.addListener((msg) => { if (msg?.type === "startFill") run(true); });

  // Forms rendered by JavaScript may appear after load, and some ATS change the URL without a page load.
  let href = location.href, tries = 0;
  run();
  const t = setInterval(async () => {
    tries++;
    if (location.href !== href) { href = location.href; run(); return; }
    // Keep looking for a late-rendered form for a while, but only in tabs TalentPilot opened for an application.
    if (tries <= 30 && !running) {
      const who = await send({ type: "whoAmI" });
      if (who.ok && who.data && !who.data.filled && formRoot()) run();
      else if (!who.ok || !who.data) { if (tries > 5) clearInterval(t); }
    }
    if (tries > 600) clearInterval(t);
  }, 1000);
})();
