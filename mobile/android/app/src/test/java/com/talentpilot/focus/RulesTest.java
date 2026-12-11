package com.talentpilot.focus;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import java.time.Instant;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.Set;
import org.junit.Test;

public class RulesTest {
    private static final ZoneId IST = ZoneId.of("Asia/Kolkata");
    private static final Set<String> ESSENTIALS = new HashSet<>(Arrays.asList("com.talentpilot.focus", "com.android.dialer", "com.android.settings"));

    private static Set<Integer> days(Integer... d) {
        return new HashSet<>(Arrays.asList(d));
    }

    private static Rules.Plan plan(boolean enabled, String tz) {
        return new Rules.Plan(enabled, tz, Arrays.asList(
                new Rules.Window(days(0, 1, 2, 3, 4), Rules.Window.minutes("07:00"), Rules.Window.minutes("09:00")),
                new Rules.Window(days(5, 6), Rules.Window.minutes("10:00"), Rules.Window.minutes("24:00"))),
                new HashSet<>(Arrays.asList("com.google.android.apps.messaging", "com.android.chrome")), 15);
    }

    private static Instant ist(int y, int mo, int d, int h, int mi) {
        return ZonedDateTime.of(y, mo, d, h, mi, 0, 0, IST).toInstant();
    }

    @Test
    public void parsesTimes() {
        assertEquals(420, Rules.Window.minutes("07:00"));
        assertEquals(1440, Rules.Window.minutes("24:00"));
        assertEquals(-1, Rules.Window.minutes("24:30"));
        assertEquals(-1, Rules.Window.minutes("7:00"));
        assertEquals(-1, Rules.Window.minutes(null));
    }

    @Test
    public void windowsFollowWeekdayAndPlanTimeZone() {
        Rules.Plan p = plan(true, "Asia/Kolkata");
        // Friday 2026-12-04
        assertTrue(Rules.locked(p, null, 0, ist(2026, 12, 4, 7, 0)));
        assertTrue(Rules.locked(p, null, 0, ist(2026, 12, 4, 8, 59)));
        assertFalse(Rules.locked(p, null, 0, ist(2026, 12, 4, 9, 0))); // end is exclusive
        assertFalse(Rules.locked(p, null, 0, ist(2026, 12, 5, 8, 0))); // Saturday morning: weekend window starts at 10
        assertTrue(Rules.locked(p, null, 0, ist(2026, 12, 5, 23, 59)));
        // 01:30 UTC is 07:00 IST: the plan's zone decides, not the phone's.
        assertTrue(Rules.locked(p, null, 0, Instant.parse("2026-12-04T01:30:00Z")));
        // Legacy alias used by Chrome resolves to the same zone.
        assertTrue(Rules.locked(plan(true, "Asia/Calcutta"), null, 0, Instant.parse("2026-12-04T01:30:00Z")));
        assertEquals(ist(2026, 12, 4, 9, 0), Rules.activeWindowEnd(p, ist(2026, 12, 4, 7, 30)));
        assertEquals(ist(2026, 12, 6, 0, 0), Rules.activeWindowEnd(p, ist(2026, 12, 5, 22, 0)));
        assertNull(Rules.activeWindowEnd(p, ist(2026, 12, 4, 12, 0)));
    }

    @Test
    public void prepDoneUnlocksOnlyThatDay() {
        Rules.Plan p = plan(true, "Asia/Kolkata");
        assertFalse(Rules.locked(p, "2026-12-04", 0, ist(2026, 12, 4, 7, 30)));
        assertTrue(Rules.locked(p, "2026-12-03", 0, ist(2026, 12, 4, 7, 30))); // yesterday's completion doesn't count
    }

    @Test
    public void emergencyUnlockExpires() {
        Rules.Plan p = plan(true, "Asia/Kolkata");
        Instant now = ist(2026, 12, 4, 7, 30);
        long until = now.toEpochMilli() + 15 * 60_000L;
        assertFalse(Rules.locked(p, null, until, now));
        assertFalse(Rules.locked(p, null, until, now.plusSeconds(14 * 60)));
        assertTrue(Rules.locked(p, null, until, now.plusSeconds(15 * 60)));
    }

    @Test
    public void allowedAndEssentialAppsAreNeverBlocked() {
        Rules.Plan p = plan(true, "Asia/Kolkata");
        Instant now = ist(2026, 12, 4, 7, 30);
        assertTrue(Rules.shouldBlock(p, null, 0, now, "com.instagram.android", ESSENTIALS));
        assertFalse(Rules.shouldBlock(p, null, 0, now, "com.android.chrome", ESSENTIALS));
        assertFalse(Rules.shouldBlock(p, null, 0, now, "com.android.dialer", ESSENTIALS));
        assertFalse(Rules.shouldBlock(p, null, 0, now, "com.talentpilot.focus", ESSENTIALS));
        assertFalse(Rules.shouldBlock(p, null, 0, now, null, ESSENTIALS));
        assertFalse(Rules.shouldBlock(plan(false, "Asia/Kolkata"), null, 0, now, "com.instagram.android", ESSENTIALS));
        assertFalse(Rules.shouldBlock(Rules.Plan.off(), null, 0, now, "com.instagram.android", Collections.<String>emptySet()));
        assertFalse(Rules.shouldBlock(p, null, 0, ist(2026, 12, 4, 12, 0), "com.instagram.android", ESSENTIALS));
    }
}
