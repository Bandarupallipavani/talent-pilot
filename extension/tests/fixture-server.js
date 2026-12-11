// Local replicas of real employer application forms, for end-to-end tests of the extension.
// Markup mirrors the live Greenhouse (job-boards.greenhouse.io) and Lever (jobs.lever.co) forms: the same element ids,
// field names, react-select style comboboxes, file inputs, CAPTCHA containers and Submit buttons. Nothing here talks to
// a real employer. Submissions are recorded in memory so tests can prove the extension never submits by itself.
const http = require("http");

const submissions = [];
const GH_QUESTIONS = {
  questions: [
    { label: "First Name", required: true, fields: [{ name: "first_name", type: "input_text", values: [] }] },
    { label: "Last Name", required: true, fields: [{ name: "last_name", type: "input_text", values: [] }] },
    { label: "Email", required: true, fields: [{ name: "email", type: "input_text", values: [] }] },
    { label: "Phone", required: true, fields: [{ name: "phone", type: "input_text", values: [] }] },
    { label: "Resume/CV", required: true, fields: [{ name: "resume", type: "input_file", values: [] }, { name: "resume_text", type: "textarea", values: [] }] },
    { label: "LinkedIn Profile", required: false, fields: [{ name: "question_101", type: "input_text", values: [] }] },
    { label: "Why do you want to join Acme?", required: true, fields: [{ name: "question_102", type: "textarea", values: [] }] },
    { label: "Pronouns", required: false, fields: [{ name: "question_103", type: "multi_value_single_select", values: [{ label: "she/her" }, { label: "he/him" }, { label: "they/them" }] }] },
    { label: "Are you authorized to work in the country for which you applied?", required: true, fields: [{ name: "question_104", type: "multi_value_single_select", values: [{ label: "Yes" }, { label: "No" }] }] },
    { label: "Will you now or in the future require visa sponsorship?", required: true, fields: [{ name: "question_105", type: "multi_value_single_select", values: [{ label: "Yes" }, { label: "No" }] }] },
    { label: "From where do you intend to work?", required: true, fields: [{ name: "question_106", type: "input_text", values: [] }] },
  ],
  demographic_questions: [{ label: "Gender" }],
};

const combo = (id, label, required, options) => `
  <div class="field-wrapper"><div class="select"><div class="select__container">
    <label id="${id}-label" for="${id}" class="label select__label">${label}${required ? ' <span aria-hidden="true">*</span>' : ""}</label>
    <div class="select-shell"><div class="select__control" data-combo="${id}">
      <div class="select__value-container"><div class="select__single-value" id="${id}-value"></div>
        <input class="select__input" id="${id}" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="${id}-listbox" autocomplete="off" />
      </div></div>
      <div class="select__menu" id="${id}-listbox" role="listbox" hidden>${options.map((o) => `<div class="select__option" role="option">${o}</div>`).join("")}</div>
      <input ${required ? "required data-required" : ""} tabindex="-1" aria-hidden="true" class="requiredInput" name="${id}" value="" />
    </div>
  </div></div></div>`;

const text = (id, label, required, tag = "input") => `
  <div class="field-wrapper"><label for="${id}" class="label">${label}${required ? " <span>*</span>" : ""}</label>
  ${tag === "textarea" ? `<textarea id="${id}" class="input input__multi-line" aria-label="${label}" ${required ? "data-required" : ""}></textarea>`
    : `<input id="${id}" class="input input__single-line" aria-label="${label}" type="text" ${required ? "data-required" : ""} />`}</div>`;

const GH_PAGE = `<!doctype html><html><head><meta charset="utf-8"><title>Backend Engineer - Acme</title>
<style>.visually-hidden{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)} .field-wrapper{margin:10px 0}
.select__control{border:1px solid #999;min-height:30px;position:relative}.select__menu{border:1px solid #ccc}.select__option{padding:4px;cursor:pointer}</style></head>
<body><h1>Backend Engineer</h1><p>Acme is hiring. Apply below.</p>
<form id="application-form" class="application--form">
  ${text("first_name", "First Name", true)}${text("last_name", "Last Name", true)}${text("email", "Email", true)}${text("phone", "Phone", true)}
  <div class="field-wrapper file-upload"><div class="label">Resume/CV *</div>
    <input id="resume" class="visually-hidden" type="file" accept=".pdf,.doc,.docx,.txt,.rtf" />
    <button type="button" class="btn btn--pill" onclick="document.getElementById('resume').click()">Attach</button>
    <span id="resume-filename"></span></div>
  ${text("question_101", "LinkedIn Profile", false)}${text("question_102", "Why do you want to join Acme?", true, "textarea")}
  ${combo("question_103", "Pronouns", false, ["she/her", "he/him", "they/them"])}
  ${combo("question_104", "Are you authorized to work in the country for which you applied?", true, ["Yes", "No"])}
  ${combo("question_105", "Will you now or in the future require visa sponsorship?", true, ["Yes", "No"])}
  ${text("question_106", "From where do you intend to work?", true)}
  <fieldset><legend>Voluntary self-identification</legend><label>Gender <select id="gender"><option value=""></option><option>Female</option><option>Male</option><option>Decline</option></select></label></fieldset>
  <div class="g-recaptcha" data-sitekey="fixture-site-key">[reCAPTCHA]</div>
  <p id="errors" role="alert"></p>
  <button type="submit" class="btn btn--pill">Submit application</button>
</form>
<script>
  document.getElementById("resume").addEventListener("change", (e) => {
    document.getElementById("resume-filename").textContent = e.target.files[0] ? e.target.files[0].name : "";
  });
  for (const ctl of document.querySelectorAll("[data-combo]")) {
    const id = ctl.dataset.combo, input = document.getElementById(id), menu = document.getElementById(id + "-listbox");
    const hidden = document.querySelector('input[name="' + id + '"]');
    const open = () => { menu.hidden = false; input.setAttribute("aria-expanded", "true"); };
    ctl.addEventListener("mousedown", open);
    input.addEventListener("input", () => { open(); const q = input.value.toLowerCase();
      for (const o of menu.children) o.style.display = o.textContent.toLowerCase().includes(q) ? "" : "none"; });
    input.addEventListener("keydown", (e) => { if (e.key === "Escape") menu.hidden = true; });
    for (const o of menu.children) o.addEventListener("click", () => {
      hidden.value = o.textContent; document.getElementById(id + "-value").textContent = o.textContent;
      input.value = ""; menu.hidden = true; input.setAttribute("aria-expanded", "false"); });
  }
  document.getElementById("application-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const missing = [...document.querySelectorAll("[data-required]")].filter((el) => !el.value.trim()).map((el) => el.id || el.name);
    if (!document.getElementById("resume").files.length) missing.push("resume");
    if (missing.length) { document.getElementById("errors").textContent = "Missing: " + missing.join(", "); return; }
    const data = {};
    for (const el of document.querySelectorAll("#application-form input, #application-form textarea, #application-form select"))
      if (el.type === "file") data[el.id] = el.files[0] ? el.files[0].name + ":" + el.files[0].size : null; else if (el.id || el.name) data[el.id || el.name] = el.value;
    await fetch("/__submit", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ form: "greenhouse", data }) });
    history.pushState(null, "", location.pathname + "/confirmation");
    document.body.innerHTML = "<h1>Thank you for applying.</h1><p>Your application has been received. We will review it and get back to you.</p>";
  });
</script></body></html>`;

const CARD = { text: "About you", fields: [
  { type: "text", text: "What is your Expected CTC?", required: true },
  { type: "multiple-choice", text: "Notice period?", required: true, options: [{ text: "Immediate" }, { text: "30 days" }, { text: "60+ days" }] },
] };
const esc = (s) => s.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");

const LEVER_PAGE = (id) => `<!doctype html><html><head><meta charset="utf-8"><title>Acme - Data Engineer</title></head><body>
<form id="application-form" class="application-form" method="POST" action="/lever/acme/${id}/apply" enctype="multipart/form-data">
  <div class="application-question resume"><div class="application-label">Resume/CV <span class="required">✱</span></div>
    <input class="application-file-input invisible-resume-upload" data-qa="input-resume" id="resume-upload-input" name="resume" tabindex="-1" type="file"></div>
  <div class="application-question"><div class="application-label">Full name</div><input type="text" data-qa="name-input" name="name" required></div>
  <div class="application-question"><div class="application-label">Email</div><input name="email" data-qa="email-input" type="email" required></div>
  <div class="application-question"><div class="application-label">Phone</div><input type="text" data-qa="phone-input" name="phone" required></div>
  <div class="application-question"><div class="application-label">Current location</div><input class="location-input" data-qa="location-input" id="location-input" type="text" name="location"></div>
  <div class="application-question"><div class="application-label">Current company</div><input type="text" data-qa="org-input" name="org"></div>
  <div class="application-question"><div class="application-label">LinkedIn URL</div><input type="text" name="urls[LinkedIn]"></div>
  <div class="application-question"><div class="application-label">Additional information</div><textarea name="comments"></textarea></div>
  <input type="hidden" value="${esc(JSON.stringify(CARD))}" name="cards[abc-1][baseTemplate]">
  <ul><li class="application-question"><div class="text">What is your Expected CTC?</div><input required class="card-field-input" type="text" name="cards[abc-1][field0]" value=""></li>
  <li class="application-question"><div class="text">Notice period?</div>
    ${CARD.fields[1].options.map((o) => `<label><input type="radio" name="cards[abc-1][field1]" value="${o.text}" required> ${o.text}</label>`).join("")}</li></ul>
  <div class="h-captcha" data-sitekey="fixture">[hCaptcha]</div>
  <button type="submit" id="btn-submit" class="template-btn-submit">Submit application</button>
</form>
<script>
  document.getElementById("application-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target), data = {};
    for (const [k, v] of fd.entries()) data[k] = v instanceof File ? (v.name ? v.name + ":" + v.size : null) : v;
    await fetch("/__submit", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ form: "lever", data }) });
    location.href = "/lever/acme/${id}/thanks";
  });
</script></body></html>`;

const server = http.createServer((req, res) => {
  const url = new URL(req.url, "http://x");
  const send = (code, body, type = "text/html; charset=utf-8") => { res.writeHead(code, { "Content-Type": type }); res.end(body); };
  if (req.method === "POST" && url.pathname === "/__submit") {
    let b = ""; req.on("data", (c) => (b += c)); req.on("end", () => { submissions.push(JSON.parse(b)); send(200, "{}", "application/json"); });
    return;
  }
  if (url.pathname === "/__submissions") return send(200, JSON.stringify(submissions), "application/json");
  if (url.pathname === "/gh-api/acme/jobs/1") return send(200, JSON.stringify(GH_QUESTIONS), "application/json");
  if (/^\/gh\/acme\/jobs\/1\/?$/.test(url.pathname)) return send(200, GH_PAGE);
  let m = url.pathname.match(/^\/lever\/acme\/([0-9a-f-]{36})\/apply$/);
  if (m) return send(200, LEVER_PAGE(m[1]));
  m = url.pathname.match(/^\/lever\/acme\/([0-9a-f-]{36})\/thanks$/);
  if (m) return send(200, "<!doctype html><html><body><h2>Application submitted!</h2><p>Thank you for applying to Acme.</p></body></html>");
  send(404, "not found");
});

const port = Number(process.env.FIXTURE_PORT || 3599);
server.listen(port, "127.0.0.1", () => console.log(`fixture server on http://127.0.0.1:${port}`));
module.exports = { server, submissions };
