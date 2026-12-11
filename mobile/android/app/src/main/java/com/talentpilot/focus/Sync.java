package com.talentpilot.focus;

import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Handler;
import android.os.Looper;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONException;
import org.json.JSONObject;

/** Check-in with the server: report whether blocking is on, upload queued events, receive the rules and today's status. */
final class Sync {
    private Sync() {}

    static final ExecutorService IO = Executors.newSingleThreadExecutor();
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    interface Done {
        /** error is null on success. Runs on the main thread. */
        void done(String error);
    }

    static void async(Context ctx, Done done) {
        final Context app = ctx.getApplicationContext();
        IO.execute(() -> {
            String err = run(app);
            if (done != null) MAIN.post(() -> done.done(err));
        });
    }

    /** Blocking; call from IO. Returns an error message or null. */
    static String run(Context app) {
        Store s = new Store(app);
        if (!s.paired()) return "Not connected";
        try {
            JSONObject body = new JSONObject().put("blocking_active", FocusService.isEnabled(app))
                    .put("app_version", version(app)).put("events", s.pending());
            JSONObject r = Api.call(s.server(), "POST", "/focus/device/sync", s.token(), body);
            s.ack(r.optJSONArray("accepted_events"));
            JSONObject plan = r.optJSONObject("plan"), status = r.optJSONObject("status");
            if (plan != null && status != null) s.saveSync(plan, status);
            return null;
        } catch (Api.Error e) {
            if (e.status == 401) s.unpair(e.getMessage());
            else s.setError(e.getMessage());
            return e.getMessage();
        } catch (JSONException e) {
            return "Unexpected reply from the server.";
        }
    }

    static String version(Context c) {
        try {
            return c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionName;
        } catch (PackageManager.NameNotFoundException e) {
            return "unknown";
        }
    }
}
