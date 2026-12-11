package com.talentpilot.focus;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.text.InputType;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import java.time.Instant;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Setup and today's status: pair with TalentPilot, switch on blocking, choose allowed apps, emergency unlock. */
public class MainActivity extends Activity {
    @Override
    protected void onResume() {
        super.onResume();
        render();
        if (new Store(this).paired()) Sync.async(this, err -> render());
    }

    private void render() {
        Store s = new Store(this);
        LinearLayout l = Ui.column(this);
        Ui.title(l, "TalentPilot Focus");
        if (!s.paired()) {
            renderPairing(l, s);
            return;
        }
        Ui.muted(l, "Connected to " + s.server() + (s.studentName().isEmpty() ? "" : " as " + s.studentName()));

        // 1. Blocking permission
        boolean on = FocusService.isEnabled(this);
        Ui.heading(l, on ? "Blocking is on" : "Blocking is off");
        if (!on) {
            Ui.text(l, "To pause other apps during your prep hours, switch on “TalentPilot Focus” in Accessibility settings.", 15);
            Ui.button(l, "Switch on blocking", v -> disclosure());
        } else {
            Ui.muted(l, "You can switch it off any time in Settings → Accessibility. TalentPilot will show that in your focus history.");
        }

        // 2. Today
        Rules.Plan plan = s.plan();
        Instant now = Instant.now();
        boolean locked = Rules.locked(plan, s.completedDate(), s.emergencyUntil(), now);
        Ui.heading(l, "Today");
        if (!plan.enabled) {
            Ui.text(l, "Focus mode is off. Set your prep hours in TalentPilot → Focus mode.", 15);
        } else if (now.toEpochMilli() < s.emergencyUntil()) {
            Ui.text(l, "Emergency unlock until " + Ui.time(Instant.ofEpochMilli(s.emergencyUntil())) + ".", 15);
        } else if (locked) {
            Instant end = Rules.activeWindowEnd(plan, now);
            Ui.text(l, "Prep window now" + (end != null ? " (until " + Ui.time(end) + ")" : "") + ". Other apps are paused until your prep is done.", 15);
        } else if (s.completedDate() != null && s.completedDate().equals(Rules.localDate(plan, now))) {
            Ui.text(l, "Today's prep is done. All apps are open.", 15);
        } else {
            Ui.text(l, "Outside your prep hours.", 15);
        }
        Ui.statusItems(l, s.statusJson());
        if (!s.error().isEmpty()) Ui.muted(l, "Last check failed: " + s.error());
        Ui.button(l, "Do today's prep", v -> startActivity(new Intent(this, PracticeActivity.class)));
        Ui.button(l, "Check again", v -> Sync.async(this, err -> {
            if (err != null) Ui.toast(this, err);
            render();
        }));
        if (locked) Ui.button(l, "Emergency unlock", v -> Ui.emergencyDialog(this, this::render));

        // 3. Allowed apps
        Ui.heading(l, "Allowed during prep");
        JSONObject pj = s.planJson();
        JSONArray apps = pj == null ? null : pj.optJSONArray("allowed_apps");
        if (apps == null || apps.length() == 0) Ui.muted(l, "None yet. Pick two or three you really need (for example Messages and a maps app).");
        for (int i = 0; apps != null && i < apps.length(); i++) Ui.text(l, "• " + apps.optJSONObject(i).optString("label"), 15);
        Ui.button(l, "Choose allowed apps", v -> startActivity(new Intent(this, AppPickerActivity.class)));
        Ui.muted(l, "Always available: calls and emergency calling, home screen, Settings, keyboard, and this app.");

        Ui.heading(l, "This phone");
        Ui.button(l, "Disconnect from TalentPilot", v -> new AlertDialog.Builder(this)
                .setTitle("Disconnect this phone?")
                .setMessage("Blocking stops until you pair again. To remove it completely, also disconnect it in TalentPilot → Focus mode.")
                .setNegativeButton("Cancel", null)
                .setPositiveButton("Disconnect", (d, w) -> {
                    s.unpair("");
                    render();
                }).show());
    }

    private void renderPairing(LinearLayout l, Store s) {
        Ui.text(l, "Keeps your prep hours distraction-free: during the times you choose, only your prep and two or three apps you pick stay open, until today's prep is done.", 15);
        Ui.heading(l, "Connect to TalentPilot");
        Ui.muted(l, "In TalentPilot, open Focus mode and tap “Create pairing code”.");
        EditText server = Ui.input(l, "TalentPilot address, e.g. https://talentpilot.example.com", InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        if (!s.server().isEmpty()) server.setText(s.server());
        EditText code = Ui.input(l, "Pairing code (XXXX-XXXX)", InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
        if (!s.error().isEmpty()) Ui.muted(l, s.error());
        Button go = Ui.button(l, "Connect", null);
        go.setOnClickListener(v -> {
            String base = Api.normaliseServer(server.getText().toString());
            String c = code.getText().toString().trim();
            if (c.length() < 8) {
                code.setError("Enter the 8-character code");
                return;
            }
            go.setEnabled(false);
            Sync.IO.execute(() -> {
                String err = null;
                try {
                    JSONObject r = Api.call(base, "POST", "/focus/device/pair", null,
                            new JSONObject().put("code", c).put("label", (Build.MANUFACTURER + " " + Build.MODEL).trim()));
                    JSONObject st = r.optJSONObject("student");
                    s.pair(base, r.getString("token"), st == null ? "" : st.optString("full_name"));
                    Sync.run(getApplicationContext());
                } catch (Api.Error e) {
                    err = e.getMessage();
                } catch (JSONException e) {
                    err = "Unexpected reply from the server.";
                }
                final String fe = err;
                runOnUiThread(() -> {
                    go.setEnabled(true);
                    if (fe != null) Ui.toast(this, fe);
                    render();
                });
            });
        });
    }

    /** Prominent disclosure before sending the student to Accessibility settings (required for this use of the API). */
    private void disclosure() {
        new AlertDialog.Builder(this)
                .setTitle("How blocking works")
                .setMessage("TalentPilot Focus uses Android's Accessibility service only to see which app you open, so it can pause apps "
                        + "you haven't allowed during your prep hours.\n\nIt doesn't read what's on your screen, what you type, or your "
                        + "messages, and it doesn't send the names of the apps you open anywhere. TalentPilot is told only whether "
                        + "blocking is switched on and about emergency unlocks, with the reason you give.\n\nYou can switch it off "
                        + "any time in Settings → Accessibility.")
                .setNegativeButton("Not now", null)
                .setPositiveButton("Open settings", (d, w) -> startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)))
                .show();
    }
}
