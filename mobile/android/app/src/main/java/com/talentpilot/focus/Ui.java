package com.talentpilot.focus;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.graphics.Typeface;
import android.text.InputType;
import android.util.TypedValue;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import java.time.Instant;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import org.json.JSONArray;
import org.json.JSONObject;

/** Small helpers for building plain-View screens in code (no layout XML, no AndroidX). */
final class Ui {
    private Ui() {}

    static int dp(Context c, int v) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, c.getResources().getDisplayMetrics());
    }

    static LinearLayout column(Activity a) {
        LinearLayout l = new LinearLayout(a);
        l.setOrientation(LinearLayout.VERTICAL);
        int p = dp(a, 20);
        l.setPadding(p, p, p, p);
        ScrollView sv = new ScrollView(a);
        sv.setFillViewport(true);
        sv.addView(l, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        a.setContentView(sv);
        return l;
    }

    static TextView title(LinearLayout parent, String s) {
        TextView t = text(parent, s, 22);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }

    static TextView heading(LinearLayout parent, String s) {
        TextView t = text(parent, s, 16);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        ((LinearLayout.LayoutParams) t.getLayoutParams()).topMargin = dp(parent.getContext(), 20);
        return t;
    }

    static TextView text(LinearLayout parent, String s, int sp) {
        TextView t = new TextView(parent.getContext());
        t.setText(s);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = dp(parent.getContext(), 6);
        parent.addView(t, lp);
        return t;
    }

    static TextView muted(LinearLayout parent, String s) {
        TextView t = text(parent, s, 13);
        t.setAlpha(0.7f);
        return t;
    }

    static Button button(LinearLayout parent, String label, View.OnClickListener onClick) {
        Button b = new Button(parent.getContext());
        b.setText(label);
        b.setAllCaps(false);
        b.setOnClickListener(onClick);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.topMargin = dp(parent.getContext(), 8);
        parent.addView(b, lp);
        return b;
    }

    static EditText input(LinearLayout parent, String hint, int type) {
        EditText e = new EditText(parent.getContext());
        e.setHint(hint);
        e.setInputType(type);
        e.setSingleLine(true);
        parent.addView(e, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        return e;
    }

    static void toast(Context c, String s) {
        Toast.makeText(c, s, Toast.LENGTH_LONG).show();
    }

    static String time(Instant t) {
        return DateTimeFormatter.ofPattern("HH:mm").withZone(ZoneId.systemDefault()).format(t);
    }

    /** Today's requirements from the last server status, one line each: "✓ Solve 2 DSA problems — 2 of 2 solved". */
    static void statusItems(LinearLayout parent, JSONObject status) {
        JSONArray items = status == null ? null : status.optJSONArray("items");
        if (items == null || items.length() == 0) {
            muted(parent, "No progress from TalentPilot yet. Connect to the internet and tap “Check again”.");
            return;
        }
        for (int i = 0; i < items.length(); i++) {
            JSONObject it = items.optJSONObject(i);
            if (it == null) continue;
            text(parent, (it.optBoolean("done") ? "✓ " : "○ ") + it.optString("label"), 15);
            muted(parent, "    " + it.optString("detail"));
        }
    }

    /** Emergency unlock: always available, needs a short reason, logged in TalentPilot. Calls onUnlocked after it starts. */
    static void emergencyDialog(Activity a, Runnable onUnlocked) {
        Store s = new Store(a);
        int minutes = s.plan().emergencyMinutes;
        LinearLayout box = new LinearLayout(a);
        box.setOrientation(LinearLayout.VERTICAL);
        int p = dp(a, 20);
        box.setPadding(p, dp(a, 8), p, 0);
        muted(box, "Opens all apps for " + minutes + " minutes. Your reason is saved in your TalentPilot focus history.");
        EditText reason = input(box, "Reason (e.g. call from placement cell)", InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        reason.setSingleLine(false);
        AlertDialog d = new AlertDialog.Builder(a)
                .setTitle("Emergency unlock")
                .setView(box)
                .setNegativeButton("Cancel", null)
                .setPositiveButton("Unlock for " + minutes + " min", null)
                .create();
        d.setOnShowListener(x -> d.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
            String r = reason.getText().toString().trim();
            if (r.length() < 3) {
                reason.setError("Write a few words about why");
                return;
            }
            if (r.length() > 500) r = r.substring(0, 500);
            s.startEmergency(minutes, r);
            Sync.async(a, null);
            d.dismiss();
            toast(a, "Unlocked for " + minutes + " minutes.");
            if (onUnlocked != null) onUnlocked.run();
        }));
        d.show();
    }
}
