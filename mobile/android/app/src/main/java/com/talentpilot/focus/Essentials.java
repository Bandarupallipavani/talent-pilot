package com.talentpilot.focus;

import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.telecom.TelecomManager;
import android.view.inputmethod.InputMethodInfo;
import android.view.inputmethod.InputMethodManager;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

/** Apps that are never blocked: calls and emergency, home screen, system UI and Settings, keyboards, this app. */
final class Essentials {
    private Essentials() {}

    private static final String[] FIXED = {
        "android", "com.android.systemui", "com.android.settings", "com.android.phone", "com.android.server.telecom",
        "com.android.emergency", "com.google.android.dialer", "com.android.dialer", "com.android.incallui",
        "com.android.permissioncontroller", "com.google.android.permissioncontroller",
        "com.android.packageinstaller", "com.google.android.packageinstaller",
    };

    static Set<String> packages(Context c) {
        Set<String> s = new HashSet<>(Arrays.asList(FIXED));
        s.add(c.getPackageName());
        PackageManager pm = c.getPackageManager();
        for (ResolveInfo r : pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME), 0)) {
            s.add(r.activityInfo.packageName); // launchers
        }
        TelecomManager tm = c.getSystemService(TelecomManager.class);
        if (tm != null && tm.getDefaultDialerPackage() != null) s.add(tm.getDefaultDialerPackage());
        s.addAll(overlays(c));
        return s;
    }

    /** Windows that float over the app underneath (keyboards, notification shade, system dialogs): not an app switch. */
    static Set<String> overlays(Context c) {
        Set<String> s = new HashSet<>(Arrays.asList("android", "com.android.systemui"));
        InputMethodManager imm = c.getSystemService(InputMethodManager.class);
        if (imm != null) {
            for (InputMethodInfo i : imm.getEnabledInputMethodList()) s.add(i.getPackageName());
        }
        return s;
    }
}
