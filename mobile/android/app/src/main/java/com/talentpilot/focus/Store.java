package com.talentpilot.focus;

import android.content.Context;
import android.content.SharedPreferences;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** App-private storage: server address, device token, last known rules/status, emergency unlock, queued events. */
final class Store {
    private static final String NAME = "focus";
    private final SharedPreferences sp;

    Store(Context c) {
        sp = c.getApplicationContext().getSharedPreferences(NAME, Context.MODE_PRIVATE);
    }

    String server() { return sp.getString("server", ""); }
    String token() { return sp.getString("token", ""); }
    boolean paired() { return !token().isEmpty() && !server().isEmpty(); }
    String studentName() { return sp.getString("student", ""); }

    void pair(String server, String token, String student) {
        sp.edit().putString("server", server).putString("token", token).putString("student", student).remove("error").apply();
    }

    /** Forget the token and everything learned from the server (the queue of unsent events is kept until re-paired). */
    void unpair(String reason) {
        sp.edit().remove("token").remove("plan").remove("status").remove("completed").putString("error", reason).apply();
    }

    String error() { return sp.getString("error", ""); }
    void setError(String e) { sp.edit().putString("error", e == null ? "" : e).apply(); }

    long lastSync() { return sp.getLong("last_sync", 0); }

    JSONObject planJson() { return obj(sp.getString("plan", null)); }
    JSONObject statusJson() { return obj(sp.getString("status", null)); }
    String completedDate() { return sp.getString("completed", null); }

    void saveSync(JSONObject plan, JSONObject status) {
        SharedPreferences.Editor e = sp.edit().putString("plan", plan.toString()).putString("status", status.toString())
                .putLong("last_sync", System.currentTimeMillis()).remove("error");
        if (status.optBoolean("complete", false)) e.putString("completed", status.optString("date"));
        e.apply();
    }

    /** The rules as last received from the server. Never synced yet = off (nothing is blocked before pairing). */
    Rules.Plan plan() {
        JSONObject p = planJson();
        if (p == null || !p.optBoolean("saved", false)) return Rules.Plan.off();
        List<Rules.Window> windows = new ArrayList<>();
        JSONArray ws = p.optJSONArray("windows");
        for (int i = 0; ws != null && i < ws.length(); i++) {
            JSONObject w = ws.optJSONObject(i);
            if (w == null) continue;
            Set<Integer> days = new HashSet<>();
            JSONArray d = w.optJSONArray("days");
            for (int j = 0; d != null && j < d.length(); j++) days.add(d.optInt(j));
            int s = Rules.Window.minutes(w.optString("start")), en = Rules.Window.minutes(w.optString("end"));
            if (s >= 0 && en > s) windows.add(new Rules.Window(days, s, en));
        }
        Set<String> allowed = new HashSet<>();
        JSONArray apps = p.optJSONArray("allowed_apps");
        for (int i = 0; apps != null && i < apps.length(); i++) {
            JSONObject a = apps.optJSONObject(i);
            if (a != null) allowed.add(a.optString("package"));
        }
        return new Rules.Plan(p.optBoolean("enabled", false), p.optString("timezone", "UTC"), windows, allowed, p.optInt("emergency_minutes", 15));
    }

    long emergencyUntil() { return sp.getLong("emergency_until", 0); }

    /** Start an emergency unlock now and queue its log entry for the server. Works offline. */
    void startEmergency(int minutes, String reason) {
        long now = System.currentTimeMillis();
        JSONArray q = pending();
        try {
            q.put(new JSONObject().put("client_id", "evt_" + UUID.randomUUID().toString().replace("-", ""))
                    .put("kind", "emergency_unlock").put("reason", reason).put("minutes", minutes)
                    .put("occurred_at", Instant.ofEpochMilli(now).toString()));
        } catch (JSONException ignored) {
            // put() only throws for non-finite numbers
        }
        sp.edit().putLong("emergency_until", now + minutes * 60_000L).putString("pending", q.toString()).apply();
    }

    JSONArray pending() {
        try {
            return new JSONArray(sp.getString("pending", "[]"));
        } catch (JSONException e) {
            return new JSONArray();
        }
    }

    /** Drop the events the server confirmed. */
    void ack(JSONArray accepted) {
        Set<String> ok = new HashSet<>();
        for (int i = 0; accepted != null && i < accepted.length(); i++) ok.add(accepted.optString(i));
        JSONArray q = pending(), keep = new JSONArray();
        for (int i = 0; i < q.length(); i++) {
            JSONObject e = q.optJSONObject(i);
            if (e != null && !ok.contains(e.optString("client_id"))) keep.put(e);
        }
        sp.edit().putString("pending", keep.toString()).apply();
    }

    private static JSONObject obj(String s) {
        if (s == null) return null;
        try {
            return new JSONObject(s);
        } catch (JSONException e) {
            return null;
        }
    }
}
