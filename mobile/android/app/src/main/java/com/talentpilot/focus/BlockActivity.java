package com.talentpilot.focus;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.widget.LinearLayout;
import java.time.Instant;
import org.json.JSONObject;

/** Shown over an app that isn't allowed during a prep window. Back goes to the home screen, not to the blocked app. */
public class BlockActivity extends Activity {
    static final String EXTRA_PACKAGE = "pkg";

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        render();
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        render();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (!stillLocked()) finish();
    }

    private boolean stillLocked() {
        Store s = new Store(this);
        return Rules.locked(s.plan(), s.completedDate(), s.emergencyUntil(), Instant.now());
    }

    private void render() {
        Store s = new Store(this);
        LinearLayout l = Ui.column(this);
        Ui.title(l, "Prep time");
        String app = label(getIntent().getStringExtra(EXTRA_PACKAGE));
        Instant end = Rules.activeWindowEnd(s.plan(), Instant.now());
        Ui.text(l, (app == null ? "This app" : app) + " is paused until today's prep is done"
                + (end != null ? " or the prep window ends at " + Ui.time(end) : "") + ".", 16);

        Ui.heading(l, "Today");
        JSONObject status = s.statusJson();
        Ui.statusItems(l, status);
        if (s.lastSync() > 0) Ui.muted(l, "Checked at " + Ui.time(Instant.ofEpochMilli(s.lastSync())));

        Ui.button(l, "Do today's prep", v -> startActivity(new Intent(this, PracticeActivity.class)));
        Ui.button(l, "Check again", v -> {
            v.setEnabled(false);
            Sync.async(this, err -> {
                v.setEnabled(true);
                if (err != null) Ui.toast(this, err);
                if (!stillLocked()) {
                    Ui.toast(this, "Prep done. Apps are open for the rest of the day.");
                    finish();
                } else {
                    render();
                }
            });
        });
        Ui.button(l, "Go to home screen", v -> goHome());
        Ui.button(l, "Emergency unlock", v -> Ui.emergencyDialog(this, this::finish));
        Ui.muted(l, "Calls, the home screen and Settings always work. You chose these rules in TalentPilot → Focus mode.");
    }

    private String label(String pkg) {
        if (pkg == null) return null;
        try {
            PackageManager pm = getPackageManager();
            ApplicationInfo ai = pm.getApplicationInfo(pkg, 0);
            return pm.getApplicationLabel(ai).toString();
        } catch (PackageManager.NameNotFoundException e) {
            return null;
        }
    }

    private void goHome() {
        startActivity(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        finish();
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        goHome();
    }
}
