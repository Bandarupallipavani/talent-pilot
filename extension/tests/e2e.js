// End-to-end: real Chromium with the TalentPilot extension loaded, the real TalentPilot dev stack, and local replicas of
// Greenhouse and Lever forms. Usage (dev stack running on :3491):  node e2e.js
const { chromium } = require("playwright");
const { execFile } = require("child_process");
const { promisify } = require("util");
const fs = require("fs");
const os = require("os");
const path = require("path");
const assert = require("assert");

const EXT = path.resolve(__dirname, "..");
const BACKEND = path.resolve(__dirname, "../../backend");
const APP = process.env.TP_URL || "http://localhost:3491";
const SHOTS = process.env.SHOTS_DIR || path.join(os.tmpdir(), "tp-e2e");
fs.mkdirSync(SHOTS, { recursive: true });

const results = [];
async function waitPanel(page, text, timeout = 20000) {
  try {
    await page.waitForFunction((t) => document.getElementById("talentpilot-apply-panel")?.shadowRoot?.textContent.includes(t), text, { timeout });
  } catch (e) {
    const now = await page.evaluate(() => document.getElementById("talentpilot-apply-panel")?.shadowRoot?.textContent || "(no panel)").catch(() => "(page gone)");
    throw new Error(`panel never showed "${text}" at ${page.url()} — panel: ${now.replace(/\s+/g, " ").slice(0, 400)}`);
  }
}
const check = (name, cond, detail = "") => { results.push({ name, ok: !!cond, detail }); console.log(`${cond ? "PASS" : "FAIL"}  ${name}${detail ? " — " + detail : ""}`); };

(async () => {
  const { server, submissions } = require("./fixture-server");
  await new Promise((r) => (server.listening ? r() : server.once("listening", r)));

  // Async so the in-process fixture server keeps answering while the setup script reads the forms.
  const { stdout } = await promisify(execFile)(path.join(BACKEND, ".venv/bin/python"), [path.join(__dirname, "setup_e2e.py")], { cwd: BACKEND, encoding: "utf8", timeout: 300000 });
  const setup = JSON.parse(stdout.trim().split("\n").pop());
  const gh = setup.apps.greenhouse, lv = setup.apps.lever;
  check("agent never answers legal/eligibility questions", ["question_104", "question_105", "question_106"].every((k) => gh.planned[k].answer === "" && gh.planned[k].source === "needs_you"));
  check("agent leaves voluntary questions blank", gh.planned.question_103.answer === "" && gh.planned.question_103.source === "optional");
  check("agent drafts the motivation answer from the profile", gh.planned.question_102.source === "drafted" && gh.planned.question_102.answer.length > 40);
  check("agent leaves salary expectations to the student (Lever)", lv.planned["cards[abc-1][field0]"].source === "needs_you");

  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), "tp-ext-profile-"));
  const ctx = await chromium.launchPersistentContext(userDataDir, {
    channel: "chromium", headless: true, viewport: { width: 1280, height: 900 },
    args: [`--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
  });
  try {
    let [sw] = ctx.serviceWorkers();
    if (!sw) sw = await ctx.waitForEvent("serviceworker");
    const extId = sw.url().split("/")[2];
    check("extension loaded", !!extId, extId);

    // --- Unpaired: a form page is left alone.
    const idle = await ctx.newPage();
    await idle.goto("http://127.0.0.1:3599/gh/acme/jobs/1");
    await idle.waitForTimeout(2500);
    check("does nothing on a form it wasn't asked to fill", (await idle.inputValue("#first_name")) === "" && !(await idle.$("#talentpilot-apply-panel")));
    await idle.close();

    // --- Pair through the popup with the code from Settings.
    const popup = await ctx.newPage();
    await popup.goto(`chrome-extension://${extId}/popup.html`);
    await popup.fill("#apiBase", APP);
    await popup.fill("#code", setup.pairing_code);
    await popup.click("#connect");
    await popup.waitForSelector("#main:not([hidden])", { timeout: 15000 });
    await popup.waitForSelector("#apps li button", { timeout: 15000 });
    const listed = await popup.$$eval("#apps li b", (els) => els.map((e) => e.textContent));
    check("popup lists approved applications", listed.includes("Backend Engineer") && listed.includes("Data Engineer"), listed.join(", "));
    await popup.screenshot({ path: path.join(SHOTS, "01-popup.png") });

    // --- TalentPilot sees the extension.
    const tp = await ctx.newPage();
    await tp.goto(APP + "/login");
    await tp.waitForTimeout(1500);
    check("TalentPilot detects the paired extension", (await tp.evaluate(() => document.documentElement.dataset.tpExtension)) === "paired");
    await tp.close();

    // --- Greenhouse: the student signs in to TalentPilot and clicks "Open & autofill" on the approved application.
    const web = await ctx.newPage();
    await web.goto(APP + "/login");
    await web.getByLabel("Email").fill(setup.student_email);
    await web.getByLabel("Password").fill(setup.student_password);
    await web.getByRole("button", { name: "Sign in" }).click();
    await web.waitForURL(/\/student/, { timeout: 20000 });
    await web.goto(`${APP}/student/applications/${gh.id}`);
    const autofill = web.getByRole("button", { name: "Open & autofill" });
    await autofill.waitFor({ timeout: 20000 });
    check("application page shows the employer's form questions", await web.getByText("The employer's application form").isVisible());
    await web.screenshot({ path: path.join(SHOTS, "00-talentpilot-approved.png"), fullPage: true });
    const [page] = await Promise.all([ctx.waitForEvent("page"), autofill.click()]);
    await waitPanel(page, "TalentPilot filled");
    const v = async (sel) => page.inputValue(sel);
    check("fills name, email, phone", (await v("#first_name")) === gh.planned.first_name.answer && (await v("#last_name")) === gh.planned.last_name.answer && (await v("#email")) === gh.planned.email.answer && (await v("#phone")) === "+91 90000 12345",
      `${await v("#first_name")} ${await v("#last_name")} <${await v("#email")}> ${await v("#phone")}`);
    check("fills LinkedIn from the profile", (await v("#question_101")) === "https://www.linkedin.com/in/asha-rao-e2e");
    check("fills the drafted motivation answer", (await v("#question_102")).length > 40);
    const resume = await page.$eval("#resume", (el) => el.files.length ? `${el.files[0].name}:${el.files[0].type}:${el.files[0].size}` : "");
    check("attaches the tailored resume PDF", /_Resume\.pdf:application\/pdf:\d{3,}/.test(resume), resume);
    check("selects the student's answer in dropdowns", (await v('input[name="question_104"]')) === "Yes" && (await v('input[name="question_105"]')) === "No");
    check("fills the student's own text answer", (await v("#question_106")) === "Hyderabad, India");
    check("leaves voluntary questions alone", (await v('input[name="question_103"]')) === "" && (await page.inputValue("#gender")) === "");
    const panelText = await page.evaluate(() => document.getElementById("talentpilot-apply-panel").shadowRoot.textContent);
    check("tells the student about the CAPTCHA", /CAPTCHA/.test(panelText));
    check("never submits on its own", submissions.length === 0 && page.url().endsWith("/gh/acme/jobs/1"));
    await page.screenshot({ path: path.join(SHOTS, "02-greenhouse-filled.png"), fullPage: true });

    // The student reviews and clicks Submit.
    await page.click("button[type=submit]");
    await page.waitForTimeout(800);
    const formErr = await page.$eval("#errors", (e) => e.textContent).catch(() => "");
    if (formErr) console.log("form validation:", formErr);
    await waitPanel(page, "Application submitted");
    const ghSub = submissions.find((s) => s.form === "greenhouse");
    check("employer received the filled form", ghSub && ghSub.data.first_name === gh.planned.first_name.answer && /Resume\.pdf:\d+/.test(ghSub.data.resume || "") && ghSub.data.question_104 === "Yes");
    await page.screenshot({ path: path.join(SHOTS, "03-greenhouse-confirmed.png") });

    // --- Lever: started from the popup's "Open & fill".
    await popup.reload();
    await popup.waitForSelector("#apps li button");
    const remaining = await popup.$$eval("#apps li b", (els) => els.map((e) => e.textContent));
    check("submitted application leaves the ready list", !remaining.includes("Backend Engineer") && remaining.includes("Data Engineer"), remaining.join(", "));
    const [lpage] = await Promise.all([ctx.waitForEvent("page"), popup.click("#apps li button")]);
    await waitPanel(lpage, "TalentPilot filled");
    const lv1 = async (sel) => lpage.inputValue(sel);
    check("Lever: fills standard fields", (await lv1('[name="name"]')) === lv.planned.name.answer && (await lv1('[name="location"]')) === "Hyderabad, India" && (await lv1('[name="urls[LinkedIn]"]')).includes("linkedin"));
    check("Lever: cover letter in additional information", (await lv1('[name="comments"]')).includes("Dear Hiring Team"));
    check("Lever: student's card answers", (await lv1('[name="cards[abc-1][field0]"]')) === "6 LPA" && (await lpage.isChecked('input[name="cards[abc-1][field1]"][value="Immediate"]')));
    const lres = await lpage.$eval('input[name="resume"]', (el) => el.files.length ? el.files[0].name : "");
    check("Lever: resume attached", /_Resume\.pdf$/.test(lres), lres);
    check("Lever: not submitted by the extension", !submissions.some((s) => s.form === "lever"));
    await lpage.screenshot({ path: path.join(SHOTS, "04-lever-filled.png"), fullPage: true });
    await lpage.click("#btn-submit");
    await lpage.waitForURL(/\/thanks$/);
    await waitPanel(lpage, "Application submitted");
    check("Lever: confirmation page recorded", true);

    // --- TalentPilot shows both as applied, recorded from the employer's confirmation pages.
    const hdr = { Authorization: `Bearer ${setup.student_token}` };
    for (const [kind, a] of Object.entries(setup.apps)) {
      const d = await (await fetch(`${APP}/api/student/applications/${a.id}`, { headers: hdr })).json();
      check(`${kind}: TalentPilot marks it applied`, d.status === "applied" && d.submission_method === "extension_assisted" && /confirmation page/.test(d.confirmation_ref || ""),
        `${d.status} · ${d.submission_method} · ${d.confirmation_ref}`);
    }
  } finally {
    await ctx.close();
    server.close();
  }
  const failed = results.filter((r) => !r.ok);
  console.log(`\n${results.length - failed.length}/${results.length} checks passed. Screenshots: ${SHOTS}`);
  process.exit(failed.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
