# TalentPilot Apply Assistant (Chrome extension)

The extension fills employer application forms in the student's own Chrome, using the answers the student approved in TalentPilot. It fills the form and attaches the tailored resume, then stops. **The student checks the form, completes any CAPTCHA and clicks Submit.** When the employer's confirmation page loads, TalentPilot marks the application as applied.

## How it fits together

1. **The agent prepares the application.** For Greenhouse and Lever jobs, the Application agent reads the employer's real form and plans an answer for every field.
   - Greenhouse questions come from its public Job Board API; Lever questions come from the public apply page.
   - Facts from the profile are filled in, and free-text answers are drafted.
   - Work authorisation, sponsorship, salary, notice period, previous employment, legal acknowledgements and demographic questions are **never** answered by the agent.
   - TalentPilot won't let the student approve until they have answered the required ones.
2. **The student approves, then clicks Open & autofill.** The application page opens the employer's form with `#tp-apply=<application id>` added to the URL.
3. **The extension fills the form.** It reads that marker and fetches the approved answers and files with its pairing token, then fills:
   - text fields;
   - dropdowns, including React comboboxes;
   - radio buttons and checkboxes;
   - the resume file (and a cover-letter PDF where the form asks for one).

   Fields that still need the student are outlined in amber. A panel lists them and points out any CAPTCHA.
4. **The student submits.** The student reviews the form and clicks the employer's Submit button. When the employer's confirmation page loads in that tab, the extension reports it. The API only accepts a confirmation from the same site as the job's application URL.

On other sites, the extension fills only basic contact fields (name, email, phone and links) and attaches the resume.

## Install (developer build)

1. Open `chrome://extensions` and turn on **Developer mode**.
2. Click **Load unpacked** and choose this `extension/` folder.
3. In TalentPilot, open **Settings → Browser extension → Create pairing code**.
4. Click the extension icon, enter your TalentPilot address (for example `http://localhost:3491`) and the code.

Pairing codes are single-use and expire after 10 minutes. The extension's token works only on `/api/extension/*`, lasts 90 days, and can be revoked in the same Settings tab. For a TalentPilot address other than localhost, the popup asks Chrome for permission to reach it.

## Permissions

- `storage`: holds the TalentPilot address and the pairing token.
- `tabs`: lets the popup open an application in a new tab.
- **Host access:** Greenhouse and Lever form hosts, plus localhost for development. Any other TalentPilot address is requested only when you pair.

## Tests

The end-to-end test runs Chromium with this extension loaded, the real TalentPilot dev stack, and **local replicas** of the Greenhouse and Lever forms. The replicas copy the live forms' field ids and names, comboboxes, file inputs, CAPTCHA blocks and Submit buttons. No real employer receives anything.

```bash
cd extension/tests && npm install
node e2e.js        # needs the API, worker and web app running (scripts/dev.sh start + npm run dev)
```

It checks, among other things, that:

- the agent leaves legal, eligibility and voluntary questions to the student;
- every field type is filled and the resume PDF is attached;
- voluntary questions are left untouched;
- the extension never submits on its own, and the replica form records no submission until the student clicks;
- the employer's confirmation page marks the application as applied in TalentPilot.
