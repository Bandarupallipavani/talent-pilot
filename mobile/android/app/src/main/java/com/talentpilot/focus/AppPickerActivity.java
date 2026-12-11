package com.talentpilot.focus;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.os.Bundle;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.LinearLayout;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Choose the apps that stay usable during prep windows (up to 5; 2–3 recommended). Saved to TalentPilot. */
public class AppPickerActivity extends Activity {
    private static final int MAX = 5;
    private final Map<String, String> labels = new LinkedHashMap<>();
    private final Set<String> chosen = new HashSet<>();

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        Store s = new Store(this);
        JSONObject pj = s.planJson();
        JSONArray cur = pj == null ? null : pj.optJSONArray("allowed_apps");
        for (int i = 0; cur != null && i < cur.length(); i++) chosen.add(cur.optJSONObject(i).optString("package"));

        PackageManager pm = getPackageManager();
        Set<String> essentials = Essentials.packages(this);
        List<ResolveInfo> apps = pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), 0);
        List<String[]> rows = new ArrayList<>();
        for (ResolveInfo r : apps) {
            String pkg = r.activityInfo.packageName;
            if (essentials.contains(pkg) || labels.containsKey(pkg)) continue;
            String label = r.loadLabel(pm).toString();
            labels.put(pkg, label);
            rows.add(new String[] {label, pkg});
        }
        rows.sort((x, y) -> x[0].compareToIgnoreCase(y[0]));

        LinearLayout l = Ui.column(this);
        Ui.title(l, "Allowed during prep");
        Ui.muted(l, "Pick the two or three you really need. Up to " + MAX + ". Calls, Settings and the home screen always work.");
        Button save = Ui.button(l, "Save", null);
        for (String[] row : rows) {
            CheckBox cb = new CheckBox(this);
            cb.setText(row[0]);
            cb.setChecked(chosen.contains(row[1]));
            cb.setOnCheckedChangeListener((v, checked) -> {
                if (checked && chosen.size() >= MAX) {
                    v.setChecked(false);
                    Ui.toast(this, "Up to " + MAX + " apps. Fewer is better for focus.");
                    return;
                }
                if (checked) chosen.add(row[1]);
                else chosen.remove(row[1]);
            });
            l.addView(cb);
        }
        save.setOnClickListener(v -> save(s, save));
    }

    private void save(Store s, Button btn) {
        JSONArray arr = new JSONArray();
        try {
            for (String pkg : chosen) {
                String label = labels.containsKey(pkg) ? labels.get(pkg) : pkg;
                arr.put(new JSONObject().put("package", pkg).put("label", label));
            }
        } catch (JSONException ignored) {
            // put() only throws for non-finite numbers
        }
        btn.setEnabled(false);
        Sync.IO.execute(() -> {
            String err = null;
            try {
                Api.call(s.server(), "PUT", "/focus/device/allowed-apps", s.token(), new JSONObject().put("apps", arr));
                Sync.run(getApplicationContext());
            } catch (Api.Error e) {
                err = e.getMessage();
            } catch (JSONException e) {
                err = "Couldn't save.";
            }
            final String fe = err;
            runOnUiThread(() -> {
                btn.setEnabled(true);
                if (fe != null) {
                    Ui.toast(this, fe);
                } else {
                    Ui.toast(this, "Saved.");
                    finish();
                }
            });
        });
    }
}
