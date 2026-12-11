package com.talentpilot.focus;

import android.accessibilityservice.AccessibilityService;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.text.TextUtils;
import android.view.accessibility.AccessibilityEvent;
import java.time.Instant;
import java.util.Set;

/**
 * Watches which app comes to the front (window-state events only; it never reads screen content) and shows the block
 * screen over apps that aren't allowed during a prep window. The student turns this on in Android Settings → Accessibility
 * and can turn it off there at any time; the server is told, and it shows in their history.
 */
public class FocusService extends AccessibilityService {
    private static final long TICK_MS = 30_000;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private Set<String> essentials;
    private Set<String> overlays;
    private Store store;
    private String foreground;
    private String lastBlocked;
    private long lastBlockAt;
    private boolean syncing;

    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            check(foreground); // a window may start while a blocked app is already open
            maybeSync();
            handler.postDelayed(this, TICK_MS);
        }
    };

    @Override
    protected void onServiceConnected() {
        super.onServiceConnected();
        store = new Store(this);
        essentials = Essentials.packages(this);
        overlays = Essentials.overlays(this);
        handler.removeCallbacks(tick);
        handler.post(tick);
        Sync.async(this, null); // tell the server blocking is on
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent e) {
        if (e.getEventType() != AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED || e.getPackageName() == null) return;
        String pkg = e.getPackageName().toString();
        if (overlays != null && overlays.contains(pkg)) return; // keep tracking the app underneath
        foreground = pkg;
        check(pkg);
    }

    private void check(String pkg) {
        if (store == null || pkg == null) return;
        Rules.Plan plan = store.plan();
        if (!Rules.shouldBlock(plan, store.completedDate(), store.emergencyUntil(), Instant.now(), pkg, essentials)) return;
        long now = System.currentTimeMillis();
        if (pkg.equals(lastBlocked) && now - lastBlockAt < 1500) return; // one block screen per launch
        lastBlocked = pkg;
        lastBlockAt = now;
        Intent i = new Intent(this, BlockActivity.class).putExtra(BlockActivity.EXTRA_PACKAGE, pkg)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_EXCLUDE_FROM_RECENTS);
        startActivity(i);
    }

    /** Every 2 minutes while locked (to notice finished prep quickly), otherwise every 15. */
    private void maybeSync() {
        if (store == null || !store.paired() || syncing) return;
        boolean locked = Rules.locked(store.plan(), store.completedDate(), store.emergencyUntil(), Instant.now());
        long every = locked ? 2 * 60_000L : 15 * 60_000L;
        if (System.currentTimeMillis() - store.lastSync() < every && store.pending().length() == 0) return;
        syncing = true;
        Sync.async(this, err -> syncing = false);
    }

    @Override
    public void onInterrupt() {}

    @Override
    public void onDestroy() {
        handler.removeCallbacks(tick);
        super.onDestroy();
    }

    /** Is this service switched on in Android's accessibility settings? */
    static boolean isEnabled(Context c) {
        String on = Settings.Secure.getString(c.getContentResolver(), Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES);
        if (TextUtils.isEmpty(on)) return false;
        ComponentName me = new ComponentName(c, FocusService.class);
        TextUtils.SimpleStringSplitter split = new TextUtils.SimpleStringSplitter(':');
        split.setString(on);
        for (String s : split) {
            ComponentName cn = ComponentName.unflattenFromString(s);
            if (me.equals(cn)) return true;
        }
        return false;
    }
}
