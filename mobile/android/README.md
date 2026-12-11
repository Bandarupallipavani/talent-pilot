# TalentPilot Focus (Android)

TalentPilot Focus is a companion app for TalentPilot's **Focus mode**. During the prep hours a student chooses, the phone pauses every app except the two or three the student allows. Once that day's prep is done in TalentPilot's practice area, the phone unlocks for the rest of the day.

The student sets all of the rules. An **emergency unlock** is always available: it asks for a reason and lasts as long as the student chose (5–60 minutes). Each unlock is logged in the student's own Focus mode history. Agencies and employers can't see any of this.

## How it works

| Piece | Where | What it does |
|---|---|---|
| Rules and history | TalentPilot web, **Focus mode** (`/student/focus`) | Prep windows (days and times), what unlocks the phone (today's study-plan tasks, N DSA problems, N practice minutes), emergency-unlock length, pairing codes, connected phones, event history |
| Progress | InterviewForge `GET /api/internal/focus-progress` | TalentPilot asks with a 60-second signed token (shared `FORGE_SSO_SECRET`) for the plan tasks, DSA problems solved and practice time of the student's linked practice account today |
| Blocking | This app, `FocusService` (an Accessibility service) | Sees which app comes to the front. During a window, if prep isn't done and the app isn't allowed or essential, it shows `BlockActivity` on top of it |
| Prep on the phone | `PracticeActivity` | Opens the TalentPilot practice area inside this app, so prep is always reachable without allowing a browser. Only pages on the paired TalentPilot server load there |

The phone keeps a copy of the rules, so blocking keeps working offline. The server alone decides whether today's prep is done. If the phone can't reach it, prep counts as not done, and the emergency unlock still works offline (its log entry is sent later).

These apps are never blocked: the phone dialer and emergency calling, the home screen, Android Settings, keyboards, the system UI and this app.

### What the app sees and sends

- **Sees:** the package name of the app in front (window-state events only). The config sets `canRetrieveWindowContent="false"`, so it can't read screen content, text, notifications or keystrokes.
- **Sends to TalentPilot:** whether blocking is switched on, the app version, emergency unlocks with the student's reason, and the list of allowed apps the student picks.
- **Never sends:** which apps the student opens, and how often.

If the student switches blocking off in Android settings, the next check-in reports it, and the web page shows "Blocking switched off" in the history. If the phone stops checking in, the web page shows **Not checking in**.

## Build and run (developer)

You need Android Studio (Ladybug or newer), Android SDK 35 and JDK 17+. The project has no third-party dependencies, only JUnit for tests.

1. In Android Studio, choose **Open** and pick `mobile/android/`. Android Studio supplies Gradle. There's no wrapper in the repo yet; to add one, run `gradle wrapper` with Gradle 8.9+.
2. Run the **app** configuration on an emulator or a phone (Android 8.0 / API 26 or newer).
3. In TalentPilot, open **Focus mode**, set your rules and click **Create pairing code**.
4. In the app, enter the TalentPilot address and the code.
   - Emulator with the local dev stack: `http://10.0.2.2:3491`
   - Real phone on the same Wi-Fi: `http://<your PC's LAN IP>:3491`. The dev servers must listen on that interface.
   - Only debug builds allow `http`; release builds need HTTPS. See `src/debug/res/xml/network_security_config.xml`.
5. Tap **Switch on blocking** and read the disclosure. In **Settings → Accessibility → TalentPilot Focus**, switch it on.
6. Tap **Choose allowed apps**.

Unit tests for the lock rules (time windows, time zones, emergency expiry, allowed and essential apps):

```
./gradlew :app:testDebugUnitTest    # or run RulesTest from Android Studio
```

## Status and limits (be aware before relying on it)

- **The app has not been built or run on a device yet.** The development machine has no Android SDK.
  - `Rules.java` and `RulesTest.java` were compiled and run with plain `javac`/`java` (5/5 pass).
  - The other classes passed a syntax check only. They haven't been compiled against `android.jar`.
  - Expect the first Android Studio build to need small fixes. Then test on a device: blocking, the block screen, emergency unlock, offline behaviour, reboot, and switching blocking off.
- **Self-commitment, not parental control.** A determined student can switch blocking off in Settings or uninstall the app. That's deliberate: the student is in charge. Switching blocking off is visible in their own history.
- **Google Play.** Using an Accessibility service for something other than helping users with disabilities needs Play's prominent disclosure and an Accessibility API declaration form. `isAccessibilityTool="false"` is set, and the in-app disclosure exists. Play review isn't guaranteed. Other options: sideloading or an MDM build, or rebuilding on `UsageStatsManager` plus an overlay window.
- **Some phone makers** (Xiaomi, Oppo, Vivo and others) stop background services aggressively. Students may need to exempt the app from battery optimisation.
- **iPhone** isn't covered. Blocking apps on iOS needs Apple's Screen Time API (`FamilyControls` entitlement), which Apple grants per app.
- Windows can't cross midnight. Use two windows, for example 22:00–24:00 and 00:00–01:00.
