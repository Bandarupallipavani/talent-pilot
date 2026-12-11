import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useAuth } from "../../lib/auth";
import { api } from "../../lib/api";
import { DIFFICULTIES, loadIndex, loadPatterns, type BankIndex, type ProblemMeta, type TopicGuide } from "../data";
import { PLANS, levelOf, planDays } from "../plans";
import { patternStats, streakOf, today, useProgress } from "../progress";
import ProblemCard from "./ProblemCard";
import Patterns from "./Patterns";
import "../dsa.css";

const PAGE = 20;

export default function DSAPage() {
  const { user } = useAuth();
  const prog = useProgress(user?.id ?? "guest");
  const { progress } = prog;
  const [index, setIndex] = useState<BankIndex | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [params, setParams] = useSearchParams();
  const [topic, setTopic] = useState("All");
  const [diff, setDiff] = useState("All");
  const [status, setStatus] = useState<"all" | "solved" | "unsolved">("all");
  const [q, setQ] = useState("");
  const [page, setPage] = useState(0);
  const [open, setOpen] = useState<string | null>(params.get("p"));
  const [toast, setToast] = useState<string | null>(null);
  const [now, setNow] = useState(Date.now());
  const fileRef = useRef<HTMLInputElement>(null);
  const [view, setView] = useState<"problems" | "patterns">(params.get("view") === "patterns" ? "patterns" : "problems");
  const [guides, setGuides] = useState<TopicGuide[] | null>(null);
  const [picked, setPicked] = useState<{ topic: string; pattern: string } | null>(null);
  const [pattern, setPattern] = useState<{ topic: string; pattern: string } | null>(null);

  useEffect(() => {
    loadIndex().then(setIndex, (e) => setErr(String(e.message ?? e)));
    loadPatterns().then(setGuides);
  }, []);
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 3500);
    return () => clearTimeout(t);
  }, [toast]);

  const all = index?.problems ?? [];
  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    return all.filter(
      (p) =>
        (topic === "All" || p.topic === topic) &&
        (!pattern || (p.topic === pattern.topic && p.subtopic === pattern.pattern)) &&
        (diff === "All" || p.difficulty === diff) &&
        (status === "all" || (status === "solved") === Boolean(progress.solved[p.id])) &&
        (!needle || p.title.toLowerCase().includes(needle) || String(p.n) === needle || p.companies.some((c) => c.toLowerCase().includes(needle))),
    );
  }, [all, topic, diff, status, q, progress.solved, pattern]);
  useEffect(() => setPage(0), [topic, diff, status, q, pattern]);
  const stats = useMemo(() => patternStats(all, progress), [all, progress]);
  const weakPatterns = stats.filter((s) => s.weak).sort((a, b) => b.stuck - a.stuck || b.fails - a.fails);

  const openPattern = (t: string, pat: string) => {
    setPicked({ topic: t, pattern: pat });
    setView("patterns");
    setParams({ view: "patterns" }, { replace: true });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };
  const practisePattern = (t: string, pat: string) => {
    setPattern({ topic: t, pattern: pat });
    setTopic("All");
    setStatus("unsolved");
    setView("problems");
    setParams({}, { replace: true });
  };

  const solvedCount = all.filter((p) => progress.solved[p.id]).length;
  const streak = streakOf(progress.days);
  const pages = Math.max(1, Math.ceil(filtered.length / PAGE));
  const shown = filtered.slice(page * PAGE, page * PAGE + PAGE);
  const focused = open ? all.find((p) => p.id === open) : undefined;
  const plan = progress.plan ? PLANS.find((p) => p.key === progress.plan!.key) : undefined;
  const days = plan ? planDays(plan, all) : [];

  const focus = (id: string) => {
    setOpen(id);
    setParams(id ? { p: id } : {}, { replace: true });
    setTimeout(() => document.getElementById(`p-${id}`)?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
  };
  const toggle = (id: string) => {
    if (open === id) {
      setOpen(null);
      setParams({}, { replace: true });
    } else focus(id);
  };
  const random = () => {
    const level = levelOf(all, progress.solved);
    const pool = all.filter((p) => p.difficulty === level && !progress.solved[p.id]);
    const fallback = all.filter((p) => !progress.solved[p.id]);
    const pick = (pool.length ? pool : fallback)[Math.floor(Math.random() * (pool.length || fallback.length))];
    if (!pick) return setToast("You've solved everything in the bank!");
    setToast(`Your level: ${level}. Picked #${pick.n} ${pick.title}.`);
    focus(pick.id);
  };
  const doExport = () => {
    const blob = new Blob([prog.exportJSON()], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `dsa-progress-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  const doImport = async (f: File | undefined) => {
    if (!f) return;
    try {
      prog.importJSON(await f.text());
      setToast("Progress imported and merged.");
    } catch (e: any) {
      setToast(e.message ?? "Couldn't read that file.");
    }
    if (fileRef.current) fileRef.current.value = "";
  };

  const card = (p: ProblemMeta) => (
    <ProblemCard
      key={p.id}
      meta={p}
      expanded={open === p.id}
      solved={Boolean(progress.solved[p.id])}
      savedCode={progress.code[p.id]}
      onToggle={() => toggle(p.id)}
      onSolved={() => {
        if (!progress.solved[p.id]) setToast(`Solved #${p.n} ${p.title} 🎉`);
        prog.markSolved(p.id);
        // Server copy of "solved today" for TalentPilot focus mode; local progress stays the source for this page.
        api("/me/dsa-solves", { body: { problem_id: p.id, day: today() } }).catch(() => {});
      }}
      onUnsolve={() => prog.unmarkSolved(p.id)}
      onSaveCode={(c) => prog.saveCode(p.id, c)}
      failCount={progress.fails?.[p.id] ?? 0}
      onFailed={() => prog.recordFail(p.id)}
      onOpenPattern={guides?.length ? openPattern : undefined}
    />
  );

  return (
    <div className="dsa">
      <header className="dsa-header">
        <div className="dsa-row between">
          <h1>DSA Practice</h1>
          <span className="dsa-count">
            {solvedCount} / {index?.total ?? "…"} solved
            {streak > 0 && <span className="dsa-streak"> · {streak}-day streak</span>}
          </span>
        </div>
        <div className="dsa-progress" role="progressbar" aria-valuemin={0} aria-valuemax={index?.total ?? 0} aria-valuenow={solvedCount} aria-label="Problems solved">
          <span style={{ width: `${index?.total ? (solvedCount / index.total) * 100 : 0}%` }} />
        </div>
        <div className="dsa-row">
          <button type="button" className="dsa-btn" onClick={random} disabled={!index}>
            Random problem at my level
          </button>
          <select
            className="dsa-select"
            value={plan?.key ?? ""}
            aria-label="7-day interview plan"
            onChange={(e) => prog.setPlan(e.target.value ? { key: e.target.value, startedAt: new Date().toISOString(), dayTimers: {} } : undefined)}
          >
            <option value="">7-day interview plan…</option>
            {PLANS.map((p) => (
              <option key={p.key} value={p.key}>
                {p.title}
              </option>
            ))}
          </select>
          <span className="dsa-spacer" />
          <button type="button" className="dsa-btn ghost sm" onClick={doExport}>
            Export progress
          </button>
          <button type="button" className="dsa-btn ghost sm" onClick={() => fileRef.current?.click()}>
            Import
          </button>
          <input ref={fileRef} type="file" accept="application/json,.json" hidden onChange={(e) => doImport(e.target.files?.[0])} />
        </div>
      </header>

      <div className="dsa-seg dsa-view" role="tablist" aria-label="View">
        {(["problems", "patterns"] as const).map((v) => (
          <button
            key={v}
            type="button"
            role="tab"
            aria-selected={view === v}
            className={view === v ? "active" : ""}
            onClick={() => {
              setView(v);
              setParams(v === "patterns" ? { view: v } : {}, { replace: true });
            }}
          >
            {v === "problems" ? "Problems" : `Patterns${weakPatterns.length ? ` · ${weakPatterns.length} weak` : ""}`}
          </button>
        ))}
      </div>

      {view === "problems" && weakPatterns.length > 0 && (
        <section className="dsa-weak" aria-label="Weak patterns">
          <strong>Weak patterns:</strong>{" "}
          {weakPatterns.slice(0, 5).map((w, i) => (
            <span key={`${w.topic}|${w.pattern}`}>
              {i > 0 && " · "}
              <button type="button" className="dsa-link" onClick={() => openPattern(w.topic, w.pattern)}>
                {w.pattern}
              </button>
              <span className="dsa-muted small"> ({w.topic}, {w.stuck} stuck)</span>
            </span>
          ))}
          <div className="dsa-muted small">Read the pattern guide, then practise its easier problems before retrying the ones you failed.</div>
        </section>
      )}

      {toast && (
        <div className="dsa-toast" role="status">
          {toast}
        </div>
      )}
      {err && <div className="dsa-error">Couldn't load the problem bank: {err}</div>}

      {view === "patterns" && <Patterns guides={guides} stats={stats} selected={picked} onSelect={(t, pat) => setPicked({ topic: t, pattern: pat })} onPractice={practisePattern} />}

      {view === "problems" && plan && (
        <section className="dsa-plan" aria-label="Interview plan">
          <div className="dsa-row between">
            <strong>{plan.title}</strong>
            <button type="button" className="dsa-link" onClick={() => prog.setPlan(undefined)}>
              Close plan
            </button>
          </div>
          <p className="dsa-muted small">
            {plan.blurb} {days.flat().length} problems · {plan.minutesPerDay} min per day.
            {days.flat().length < plan.target ? ` (The bank will fill this up to ~${plan.target} as it grows.)` : ""}
          </p>
          <div className="dsa-days">
            {days.map((list, d) => {
              const started = progress.plan!.dayTimers[d];
              const left = started ? Math.max(0, started + plan.minutesPerDay * 60_000 - now) : null;
              const done = list.filter((p) => progress.solved[p.id]).length;
              return (
                <div key={d} className="dsa-day">
                  <div className="dsa-row between">
                    <span>
                      <strong>Day {d + 1}</strong> <span className="dsa-muted small">{plan.days[d].title}</span>
                    </span>
                    <span className="small">
                      {done}/{list.length}
                    </span>
                  </div>
                  <ol className="dsa-daylist">
                    {list.map((p) => (
                      <li key={p.id}>
                        <button type="button" className={`dsa-link${progress.solved[p.id] ? " done" : ""}`} onClick={() => focus(p.id)}>
                          {progress.solved[p.id] ? "✓ " : ""}
                          {p.title}
                        </button>{" "}
                        <span className="dsa-muted small">{p.difficulty}</span>
                      </li>
                    ))}
                  </ol>
                  {left === null ? (
                    <button type="button" className="dsa-btn sm" onClick={() => prog.setPlan({ ...progress.plan!, dayTimers: { ...progress.plan!.dayTimers, [d]: Date.now() } })}>
                      Start day {d + 1} timer
                    </button>
                  ) : (
                    <span className={`small mono ${left === 0 ? "dsa-err" : ""}`}>{left === 0 ? "Time's up" : `${Math.floor(left / 3_600_000)}:${String(Math.floor((left / 60_000) % 60)).padStart(2, "0")}:${String(Math.floor((left / 1000) % 60)).padStart(2, "0")} left`}</span>
                  )}
                </div>
              );
            })}
          </div>
        </section>
      )}

      {view === "problems" && (
      <>
      <nav className="dsa-pills" aria-label="Topics">
        {["All", ...(index?.topics.filter((t) => t.count > 0).map((t) => t.name) ?? [])].map((t) => (
          <button key={t} type="button" className={`dsa-pill${topic === t ? " active" : ""}`} aria-pressed={topic === t} onClick={() => setTopic(t)}>
            {t}
            {t !== "All" && <span className="dsa-pill-n">{index?.topics.find((x) => x.name === t)?.count}</span>}
          </button>
        ))}
      </nav>
      <div className="dsa-row dsa-filters">
        <div className="dsa-seg" role="group" aria-label="Difficulty">
          {["All", ...DIFFICULTIES].map((d) => (
            <button key={d} type="button" aria-pressed={diff === d} className={diff === d ? "active" : ""} onClick={() => setDiff(d)}>
              {d}
            </button>
          ))}
        </div>
        <select className="dsa-select" value={status} onChange={(e) => setStatus(e.target.value as any)} aria-label="Status">
          <option value="all">All problems</option>
          <option value="unsolved">Unsolved</option>
          <option value="solved">Solved</option>
        </select>
        <input className="dsa-search" type="search" placeholder="Search title, number or company" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search problems" />
      </div>
      {pattern && (
        <div className="dsa-row">
          <span className="dsa-chip">
            Pattern: {pattern.pattern} ({pattern.topic})
            <button type="button" className="dsa-link" aria-label="Clear pattern filter" onClick={() => setPattern(null)}>
              ×
            </button>
          </span>
          <button type="button" className="dsa-link small" onClick={() => openPattern(pattern.topic, pattern.pattern)}>
            Read the guide
          </button>
        </div>
      )}

      {focused && !shown.some((p) => p.id === focused.id) && <div className="dsa-focus">{card(focused)}</div>}

      <div className="dsa-list">
        {!index && !err && <div className="dsa-muted">Loading problems…</div>}
        {index && !filtered.length && <div className="dsa-muted">No problems match these filters.</div>}
        {shown.map(card)}
      </div>

      {pages > 1 && (
        <nav className="dsa-row dsa-pager" aria-label="Pages">
          <button type="button" className="dsa-btn sm" disabled={page === 0} onClick={() => setPage((p) => p - 1)}>
            ← Prev
          </button>
          <span className="small">
            Page {page + 1} of {pages} · {filtered.length} problems
          </span>
          <button type="button" className="dsa-btn sm" disabled={page >= pages - 1} onClick={() => setPage((p) => p + 1)}>
            Next →
          </button>
        </nav>
      )}
      </>
      )}
    </div>
  );
}
