package com.talentpilot.focus;

import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * The lock decision. Pure Java (no Android APIs) so it is unit-tested on the JVM.
 *
 * <p>The phone keeps its own copy of the schedule, so blocking keeps working offline. Whether today's prep is done comes
 * from the TalentPilot server; when the phone can't reach it, prep counts as not done and the emergency unlock is the
 * way out.
 */
public final class Rules {
    private Rules() {}

    /** Older names that browsers and some servers still use; java.time may not know every alias on every device. */
    private static final Map<String, String> LEGACY = new HashMap<>();
    static {
        LEGACY.put("Asia/Calcutta", "Asia/Kolkata");
        LEGACY.put("Asia/Katmandu", "Asia/Kathmandu");
        LEGACY.put("Asia/Saigon", "Asia/Ho_Chi_Minh");
        LEGACY.put("Asia/Rangoon", "Asia/Yangon");
        LEGACY.put("Europe/Kiev", "Europe/Kyiv");
    }

    /** A prep window: days 0 (Monday) .. 6 (Sunday), minutes from midnight; end is exclusive and may be 1440. */
    public static final class Window {
        public final Set<Integer> days;
        public final int start;
        public final int end;

        public Window(Set<Integer> days, int start, int end) {
            this.days = Collections.unmodifiableSet(new HashSet<>(days));
            this.start = start;
            this.end = end;
        }

        /** "HH:MM" (or "24:00") to minutes; -1 when malformed. */
        public static int minutes(String hhmm) {
            if (hhmm == null || !hhmm.matches("\\d{2}:\\d{2}")) return -1;
            int h = Integer.parseInt(hhmm.substring(0, 2));
            int m = Integer.parseInt(hhmm.substring(3));
            if (m > 59 || h > 24 || (h == 24 && m != 0)) return -1;
            return h * 60 + m;
        }
    }

    public static final class Plan {
        public final boolean enabled;
        public final String timezone;
        public final List<Window> windows;
        public final Set<String> allowedPackages;
        public final int emergencyMinutes;

        public Plan(boolean enabled, String timezone, List<Window> windows, Set<String> allowedPackages, int emergencyMinutes) {
            this.enabled = enabled;
            this.timezone = timezone;
            this.windows = windows;
            this.allowedPackages = allowedPackages;
            this.emergencyMinutes = emergencyMinutes;
        }

        public static Plan off() {
            return new Plan(false, "UTC", Collections.<Window>emptyList(), Collections.<String>emptySet(), 15);
        }
    }

    public static ZoneId zone(String name) {
        String n = LEGACY.containsKey(name) ? LEGACY.get(name) : name;
        try {
            return ZoneId.of(n);
        } catch (RuntimeException e) {
            return ZoneId.of("UTC");
        }
    }

    public static ZonedDateTime local(Plan p, Instant now) {
        return now.atZone(zone(p.timezone));
    }

    /** The plan's calendar date at `now`, as the server reports it in status.date (YYYY-MM-DD). */
    public static String localDate(Plan p, Instant now) {
        return local(p, now).toLocalDate().toString();
    }

    /** The window covering `now`, or null. */
    public static Window activeWindow(Plan p, Instant now) {
        ZonedDateTime t = local(p, now);
        int day = t.getDayOfWeek().getValue() - 1; // Monday = 0
        int m = t.getHour() * 60 + t.getMinute();
        for (Window w : p.windows) {
            if (w.days.contains(day) && w.start <= m && m < w.end) return w;
        }
        return null;
    }

    /** End of the current window as an Instant, or null when outside one. */
    public static Instant activeWindowEnd(Plan p, Instant now) {
        Window w = activeWindow(p, now);
        if (w == null) return null;
        LocalDate d = local(p, now).toLocalDate();
        return d.atStartOfDay(zone(p.timezone)).plusMinutes(w.end).toInstant();
    }

    /**
     * Should other apps be blocked right now?
     *
     * @param completedDate  the date (plan time zone) on which the server last said all of the day's prep was done, or null
     * @param emergencyUntil epoch millis until which an emergency unlock is running (0 = none)
     */
    public static boolean locked(Plan p, String completedDate, long emergencyUntil, Instant now) {
        if (!p.enabled) return false;
        if (now.toEpochMilli() < emergencyUntil) return false;
        if (activeWindow(p, now) == null) return false;
        return completedDate == null || !completedDate.equals(localDate(p, now));
    }

    /** Should opening `pkg` show the block screen? Essentials (calls, home, settings, keyboard, this app) are never blocked. */
    public static boolean shouldBlock(Plan p, String completedDate, long emergencyUntil, Instant now, String pkg, Set<String> essentials) {
        if (pkg == null || pkg.isEmpty()) return false;
        if (essentials.contains(pkg) || p.allowedPackages.contains(pkg)) return false;
        return locked(p, completedDate, emergencyUntil, now);
    }
}
