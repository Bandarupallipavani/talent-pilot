"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import {
  Activity, BookOpen, Check, CodeXml, FileCheck2, GitBranch, Hand,
  Info, LockKeyhole, Mail, Palette, Rss, ShieldCheck,
} from "lucide-react";
import { homeFor } from "@/lib/api";
import { useAuth } from "@/lib/auth";

/* ---------------------------------------------------------------- hooks */

/** Adds `.shown` as elements scroll in. Visibility is CSS-driven, so nothing
 *  can stay invisible if an animation is interrupted. */
function useReveal() {
  useEffect(() => {
    const els = Array.from(document.querySelectorAll<HTMLElement>(".reveal"));
    const io = new IntersectionObserver(
      (entries) => {
        const batch = entries.filter((e) => e.isIntersecting).map((e) => e.target as HTMLElement);
        batch.forEach((el, i) => {
          io.unobserve(el);
          window.setTimeout(() => el.classList.add("shown"), Math.min(i, 6) * 65);
        });
      },
      { threshold: 0.1, rootMargin: "0px 0px -6% 0px" },
    );
    els.forEach((el) => io.observe(el));
    const failsafe = window.setTimeout(() => els.forEach((el) => el.classList.add("shown")), 2500);
    return () => { io.disconnect(); window.clearTimeout(failsafe); };
  }, []);
}

function useCountUp(target: number, run: boolean, ms = 1300) {
  const [n, setN] = useState(0);
  useEffect(() => {
    if (!run) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) { setN(target); return; }
    let raf = 0;
    const t0 = performance.now();
    const step = (now: number) => {
      const p = Math.min(1, (now - t0) / ms);
      setN(Math.round(target * (1 - Math.pow(2, -10 * p))));
      if (p < 1) raf = requestAnimationFrame(step); else setN(target);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [target, run, ms]);
  return n;
}

function useInView<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [seen, setSeen] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setSeen(true); io.disconnect(); } }, { threshold: 0.4 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return { ref, seen };
}

/* ------------------------------------------------------------ primitives */

function Stat({ value, label, suffix = "", accent = false }: { value: number; label: string; suffix?: string; accent?: boolean }) {
  const { ref, seen } = useInView<HTMLDivElement>();
  const n = useCountUp(value, seen);
  return (
    <div ref={ref} className="reveal text-center sm:text-left">
      <p className={`font-display text-3xl font-extrabold tabular-nums ${accent ? "text-accent" : "text-ink"}`}>{n.toLocaleString()}{suffix}</p>
      <p className="mt-1 text-xs text-ink-3">{label}</p>
    </div>
  );
}

/** Card that tilts toward the cursor with a spotlight following it. */
function Tilt({ className = "", children }: { className?: string; children: React.ReactNode }) {
  const ref = useRef<HTMLElement>(null);
  const reduced = useRef(false);
  useEffect(() => { reduced.current = window.matchMedia("(prefers-reduced-motion: reduce)").matches; }, []);
  return (
    <article
      ref={ref}
      onMouseMove={(e) => {
        const el = ref.current;
        if (!el || reduced.current) return;
        const r = el.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height;
        el.style.setProperty("--mx", `${px * 100}%`);
        el.style.setProperty("--my", `${py * 100}%`);
        el.style.transform = `perspective(900px) rotateY(${((px - 0.5) * 7).toFixed(2)}deg) rotateX(${((0.5 - py) * 7).toFixed(2)}deg) translateY(-3px)`;
        el.style.boxShadow = "var(--shadow-lift)";
      }}
      onMouseLeave={() => { const el = ref.current; if (el) { el.style.transform = ""; el.style.boxShadow = ""; } }}
      className={`tilt relative overflow-hidden rounded-2xl border border-line bg-surface p-6 shadow-panel ${className}`}
    >
      <span className="tilt-spot" />
      <div className="relative">{children}</div>
    </article>
  );
}

function Badge({ tone, children }: { tone: "accent" | "ok" | "warn" | "info"; children: React.ReactNode }) {
  const tones = {
    accent: "bg-accent-soft text-accent", ok: "bg-ok-soft text-ok",
    warn: "bg-warn-soft text-warn", info: "bg-info-soft text-info",
  } as const;
  return <span className={`badge-pop mb-4 grid size-10 place-items-center rounded-xl ${tones[tone]}`}>{children}</span>;
}

/* ------------------------------------------------------------- hero demo */

const JOBS = [
  { t: "Backend Engineer, Platform", c: "Elastic", s: 96 },
  { t: "Data Engineer", c: "GitLab", s: 88 },
  { t: "Full-stack Developer", c: "Coinbase", s: 79 },
  { t: "ML Engineer, Ranking", c: "Cred", s: 68 },
  { t: "Associate Product Analyst", c: "Paytm", s: 54 },
];

function HeroDemo() {
  const [tab, setTab] = useState<"match" | "resume" | "approve">("match");
  const [threshold, setThreshold] = useState(78);
  const [bypass, setBypass] = useState(false);
  const pass = JOBS.filter((j) => j.s >= threshold);
  const atsSeen = tab === "resume";
  const ats = useCountUp(92, atsSeen, 900);

  const tabs = [["match", "Match"], ["resume", "Resume"], ["approve", "Approval"]] as const;

  return (
    <div className="overflow-hidden rounded-2xl border border-line bg-surface shadow-[var(--shadow-lift)]">
      <div className="flex items-center gap-2 border-b border-line bg-surface-2 px-4 py-3">
        <span className="size-2.5 rounded-full bg-bad/70" />
        <span className="size-2.5 rounded-full bg-warn/70" />
        <span className="size-2.5 rounded-full bg-ok/70" />
        <span className="ml-2 text-xs font-semibold text-ink-3">Student workspace — live preview</span>
      </div>

      <div role="tablist" aria-label="Preview" className="flex gap-1 border-b border-line px-3 pt-3">
        {tabs.map(([id, label]) => (
          <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)}
            className={`relative rounded-t-lg px-3.5 py-2.5 text-[13px] font-semibold transition-colors ${tab === id ? "text-ink" : "text-ink-3 hover:text-ink-2"}`}>
            {label}
            {tab === id && <span className="absolute inset-x-0 -bottom-px h-0.5 bg-accent" />}
          </button>
        ))}
      </div>

      <div className="p-4">
        {tab === "match" && (
          <div className="panel-in">
            <div className="mb-3 flex items-baseline justify-between">
              <label htmlFor="thr" className="text-[13px] font-semibold text-ink-2">Minimum match score</label>
              <span className="num text-[13px] font-bold text-accent">{threshold}%</span>
            </div>
            <input id="thr" type="range" min={40} max={98} value={threshold}
              onChange={(e) => setThreshold(Number(e.target.value))}
              className="h-1.5 w-full cursor-grab appearance-none rounded-full bg-surface-2 active:cursor-grabbing"
              style={{ accentColor: "var(--accent)" }} />
            <p className="mt-2 text-xs text-ink-3">
              <span className="num font-semibold text-ink-2">{pass.length}</span> of {JOBS.length} tracked roles clear this bar. Drag to filter.
            </p>
            <ul className="mt-4 space-y-2">
              {JOBS.map((j) => {
                const ok = j.s >= threshold;
                return (
                  <li key={j.t} className={`flex items-center justify-between gap-3 rounded-lg border border-line px-3 py-2.5 transition-opacity duration-300 ${ok ? "" : "opacity-35"}`}>
                    <span className="min-w-0">
                      <span className="block truncate text-[13px] font-semibold">{j.t}</span>
                      <span className="block text-[11.5px] text-ink-3">{j.c}</span>
                    </span>
                    <span className={`num shrink-0 rounded-md px-2 py-1 text-xs font-bold ${ok ? "bg-ok-soft text-ok" : "bg-surface-2 text-ink-3"}`}>{j.s}</span>
                  </li>
                );
              })}
            </ul>
          </div>
        )}

        {tab === "resume" && (
          <div className="panel-in">
            <p className="text-[13px] font-semibold text-ink-2">ATS readiness</p>
            <div className="mt-3 h-2 overflow-hidden rounded-full bg-surface-2">
              <div className="bar-fill h-full rounded-full bg-accent" style={{ width: `${ats}%` }} />
            </div>
            <p className="mt-2 text-xs text-ink-3"><span className="num font-bold text-ink">{ats}</span>/100 · 26 skills with evidence</p>
            <div className="mt-4 space-y-2 text-xs">
              <div className="flex items-start gap-2 rounded-lg bg-ok-soft px-3 py-2 text-ok">
                <Check className="mt-0.5 size-3.5 shrink-0" /><span>Reordered 9 bullet points to lead with measurable outcomes.</span>
              </div>
              <div className="flex items-start gap-2 rounded-lg bg-info-soft px-3 py-2 text-info">
                <Info className="mt-0.5 size-3.5 shrink-0" /><span>Kubernetes <strong>not added</strong> — not supported by your resume.</span>
              </div>
            </div>
          </div>
        )}

        {tab === "approve" && (
          <div className="panel-in">
            <div className="flex items-start gap-3 rounded-xl border-l-4 border-l-warn bg-warn-soft p-3.5">
              <Hand className="mt-0.5 size-4 shrink-0 text-warn" />
              <div>
                <p className="text-[13.5px] font-semibold text-ink">Waiting for you</p>
                <p className="mt-0.5 text-xs text-ink-2">Approve the prepared application before anything is submitted.</p>
              </div>
            </div>
            <div className="mt-4 flex items-center justify-between rounded-xl border border-line px-3.5 py-3">
              <div>
                <p className="text-[13px] font-semibold">Send without approval</p>
                <p className="text-[12px] text-ink-3">Try it.</p>
              </div>
              <button type="button" role="switch" aria-checked={bypass} aria-label="Send without approval"
                onClick={() => {
                  setBypass(true);
                  window.setTimeout(() => { setBypass(false); toast("Blocked — every submission needs a human sign-off."); }, 520);
                }}
                className={`relative h-6 w-11 shrink-0 rounded-full transition-colors ${bypass ? "bg-bad" : "bg-line-strong"}`}>
                <span className="absolute left-0.5 top-0.5 size-5 rounded-full bg-surface shadow"
                  style={{ transform: bypass ? "translateX(20px)" : "translateX(0)", transition: "transform .45s var(--spring)" }} />
              </button>
            </div>
            <div className="mt-3 flex gap-2">
              <button type="button" onClick={() => toast.success("Application approved and queued for submission.")}
                className="btn-spring flex-1 rounded-lg bg-accent px-3 py-2.5 text-[13px] font-semibold text-accent-ink hover:bg-accent-hover">Approve</button>
              <button type="button" onClick={() => toast("Held. Nothing was sent.")}
                className="btn-spring rounded-lg border border-line-strong bg-surface px-3 py-2.5 text-[13px] font-semibold hover:bg-surface-2">Hold</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------- bento bits */

const SCORES: [string, number][] = [["Skills", 96], ["Experience", 100], ["Education", 100], ["Similarity", 76]];

function ScoreBars() {
  const { ref, seen } = useInView<HTMLDivElement>();
  return (
    <div ref={ref} className="mt-5 space-y-2.5">
      {SCORES.map(([k, v], i) => (
        <div key={k}>
          <div className="mb-1 flex justify-between text-xs">
            <span className="font-semibold text-ink-2">{k}</span><span className="num font-bold text-ink">{v}</span>
          </div>
          <div className="h-1.5 overflow-hidden rounded-full bg-surface-2">
            <div className="bar-fill h-full rounded-full bg-accent"
              style={{ width: seen ? `${v}%` : "0%", transitionDelay: `${i * 110}ms` }} />
          </div>
        </div>
      ))}
    </div>
  );
}

function LiveCounter() {
  const [n, setN] = useState(7904);
  useEffect(() => {
    const id = window.setInterval(() => setN((v) => v + Math.floor(Math.random() * 3)), 2600);
    return () => window.clearInterval(id);
  }, []);
  return <p className="mt-4 font-display text-4xl font-extrabold tabular-nums text-ok">{n.toLocaleString()}</p>;
}

function ConsentDemo() {
  const [on, setOn] = useState(true);
  return (
    <div className="mt-4 flex items-center justify-between rounded-xl bg-surface-2 px-3.5 py-3">
      <span className={`text-[13px] font-semibold ${on ? "" : "text-bad"}`}>{on ? "Shared with Acme" : "Hidden from Acme"}</span>
      <button type="button" role="switch" aria-checked={on} aria-label="Consent to share with Acme"
        onClick={() => {
          setOn((v) => !v);
          toast(on ? "Consent revoked — hidden from Acme immediately." : "Consent granted — Acme can see this profile.");
        }}
        className={`relative h-6 w-11 shrink-0 rounded-full transition-colors ${on ? "bg-accent" : "bg-line-strong"}`}>
        <span className="absolute left-0.5 top-0.5 size-5 rounded-full bg-surface shadow"
          style={{ transform: on ? "translateX(20px)" : "translateX(0)", transition: "transform .45s var(--spring)" }} />
      </button>
    </div>
  );
}

/* ----------------------------------------------------------- portal tabs */

const PORTALS = [
  { name: "Students", steps: [
      ["Upload a resume once", "26 skills parsed, with the evidence for each claim kept alongside it."],
      ["Matched roles arrive", "From official employer boards, scored and explained component by component."],
      ["You approve, then it sends", "A tailored resume per role — reordered and rephrased, never invented."]],
    stats: [["Roles tracked", 5133], ["Skills parsed", 26]] as [string, number][] },
  { name: "Placement agencies", steps: [
      ["Requirements become shortlists", "Ranked and explainable, with mandatory gaps blocking eligibility."],
      ["Students consent first", "Granted per employer and per role — and revocable at any time."],
      ["Outreach waits for a human", "Every email is drafted by an agent, then held for approval."]],
    stats: [["Candidates ranked", 412], ["Outreach gated", 100]] as [string, number][] },
  { name: "Employers & HR", steps: [
      ["Post roles and requirements", "Share them with the placement agencies you already work with."],
      ["See consented candidates only", "No profile reaches you without the student's explicit permission."],
      ["Structured feedback", "Decisions and interview scheduling recorded against the audit trail."]],
    stats: [["Consented profiles", 88], ["Agency partners", 6]] as [string, number][] },
];

function PortalStat({ label, value }: { label: string; value: number }) {
  const [run, setRun] = useState(false);
  useEffect(() => { setRun(false); const id = window.setTimeout(() => setRun(true), 20); return () => window.clearTimeout(id); }, [value]);
  const n = useCountUp(value, run);
  return (
    <div className="rounded-2xl border border-line bg-bg p-5">
      <p className="font-display text-3xl font-extrabold tabular-nums text-ink">{n.toLocaleString()}</p>
      <p className="mt-1 text-xs text-ink-3">{label}</p>
    </div>
  );
}

function Portals() {
  const [i, setI] = useState(0);
  const wrapRef = useRef<HTMLDivElement>(null);
  const [pill, setPill] = useState({ left: 0, width: 0 });
  useEffect(() => {
    const el = wrapRef.current?.querySelector<HTMLElement>(`[data-i="${i}"]`);
    const w = wrapRef.current;
    if (el && w) { const a = w.getBoundingClientRect(), b = el.getBoundingClientRect(); setPill({ left: b.left - a.left, width: b.width }); }
  }, [i]);
  const p = PORTALS[i];
  return (
    <>
      <div ref={wrapRef} role="tablist" aria-label="Portals" className="reveal relative inline-flex flex-wrap gap-1 rounded-xl border border-line bg-bg p-1.5">
        <span aria-hidden className="pointer-events-none absolute top-1.5 rounded-lg bg-surface shadow-panel"
          style={{ transform: `translateX(${pill.left}px)`, width: pill.width, height: "calc(100% - .75rem)", transition: "transform .55s var(--spring), width .55s var(--spring)" }} />
        {PORTALS.map((x, n) => (
          <button key={x.name} role="tab" aria-selected={i === n} data-i={n} onClick={() => setI(n)}
            className={`relative z-10 rounded-lg px-4 py-2.5 text-[13.5px] font-semibold transition-colors ${i === n ? "" : "text-ink-3"}`}>{x.name}</button>
        ))}
      </div>

      <div className="mt-7 grid gap-6 lg:grid-cols-[1.25fr_1fr]">
        <ol key={`s${i}`} className="panel-in space-y-3">
          {p.steps.map(([h, d], n) => (
            <li key={h} className="flex gap-4 rounded-2xl border border-line bg-bg p-5">
              <span className="num grid size-8 shrink-0 place-items-center rounded-lg bg-accent-soft text-[13px] font-extrabold text-accent">{n + 1}</span>
              <span><span className="block font-display font-bold">{h}</span><span className="mt-1 block text-sm text-ink-2">{d}</span></span>
            </li>
          ))}
        </ol>
        <div key={`t${i}`} className="panel-in grid gap-3 sm:grid-cols-2 lg:grid-cols-1 lg:content-start">
          {p.stats.map(([l, v]) => <PortalStat key={l} label={l} value={v} />)}
        </div>
      </div>
    </>
  );
}

/* ------------------------------------------------------------------ page */

const RULES: [string, string][] = [
  ["Nothing leaves without approval", "Applications, outreach emails and profile sharing each wait for an explicit human decision."],
  ["Evidence, not invention", "Resume optimization reorders and rephrases what you can substantiate. Missing skills are reported, never added."],
  ["Scores show their working", "Every match shows skills, experience, education and similarity separately, and mandatory gaps block eligibility."],
  ["Consent is revocable", "Students grant sharing per employer and role, and can revoke it — which hides them from the employer immediately."],
];

export default function Landing() {
  const { user, loading } = useAuth();
  const router = useRouter();
  useReveal();
  useEffect(() => { if (!loading && user) router.replace(homeFor(user.role)); }, [loading, user, router]);

  return (
    <div>
      {/* hero */}
      <section className="dotgrid relative overflow-hidden px-5 pb-16 pt-10 sm:pt-16">
        <div aria-hidden className="pointer-events-none absolute -top-40 left-1/2 h-[520px] w-[820px] -translate-x-1/2 rounded-full opacity-[.18]"
          style={{ background: "radial-gradient(closest-side,var(--accent),transparent)" }} />
        <div className="relative mx-auto grid max-w-6xl items-center gap-12 lg:grid-cols-[1.08fr_1fr]">
          <div>
            <p className="reveal mb-4 inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1.5 text-xs font-semibold text-accent">
              <span className="relative flex size-1.5">
                <span className="absolute inline-flex size-full animate-ping rounded-full bg-accent opacity-70" />
                <span className="relative inline-flex size-1.5 rounded-full bg-accent" />
              </span>
              Recruitment &amp; career automation
            </p>
            <h1 className="reveal max-w-xl font-display text-[2.6rem] font-extrabold leading-[1.05] tracking-tight sm:text-6xl">
              Placement work, automated — with a person signing off every step that matters.
            </h1>
            <p className="reveal mt-6 max-w-lg text-base text-ink-2">
              Twelve cooperating agents discover jobs, read requirements, rank candidates and draft communication.
              You see <strong className="font-semibold text-ink">why</strong>, and you decide what goes out.
            </p>
            <div className="reveal mt-9 flex flex-wrap items-center gap-3">
              <Link href="/register" className="btn-spring rounded-xl bg-accent px-6 py-3.5 text-[15px] font-semibold text-accent-ink shadow-panel hover:bg-accent-hover">Create a free account</Link>
              <a href="#how" className="btn-spring rounded-xl border border-line-strong bg-surface px-6 py-3.5 text-[15px] font-semibold hover:bg-surface-2">See how it works</a>
            </div>
            <p className="reveal mt-5 flex items-center gap-2 text-[13px] text-ink-3">
              <ShieldCheck className="size-4 text-ok" /> Nothing is submitted, shared or sent without an explicit human decision.
            </p>
          </div>
          <div className="reveal"><HeroDemo /></div>
        </div>
      </section>

      {/* metrics */}
      <section className="border-y border-line bg-surface px-5 py-9">
        <div className="mx-auto grid max-w-6xl grid-cols-2 gap-6 sm:grid-cols-4">
          <Stat value={5133} label="Roles tracked" />
          <Stat value={7904} label="Agent runs completed" />
          <Stat value={12} label="Cooperating agents" />
          <Stat value={100} suffix="%" label="Outbound actions gated" accent />
        </div>
      </section>

      {/* features */}
      <section id="features" className="scroll-mt-24 px-5 py-20">
        <div className="mx-auto max-w-6xl">
          <div className="reveal mb-10 max-w-2xl">
            <p className="mb-2 text-xs font-bold uppercase tracking-[.14em] text-accent">Features</p>
            <h2 className="font-display text-3xl font-extrabold tracking-tight sm:text-4xl">An operations ledger, not a black box.</h2>
            <p className="mt-3 text-ink-2">Every card below is live. Tilt them, toggle them — the same primitives the product is built from.</p>
          </div>

          <div className="grid gap-4 md:grid-cols-6">
            <div className="reveal md:col-span-4">
              <Tilt>
                <Badge tone="accent"><GitBranch className="size-5" /></Badge>
                <h3 className="font-display text-lg font-bold">Scores show their working</h3>
                <p className="mt-1.5 max-w-md text-sm text-ink-2">Every match breaks into four components. Mandatory gaps block eligibility outright — no single opaque number.</p>
                <ScoreBars />
              </Tilt>
            </div>
            <div className="reveal md:col-span-2">
              <Tilt className="h-full">
                <Badge tone="ok"><Activity className="size-5" /></Badge>
                <h3 className="font-display text-lg font-bold">Always working</h3>
                <p className="mt-1.5 text-sm text-ink-2">Agent runs since this instance came up.</p>
                <LiveCounter />
                <p className="mt-1 text-[12px] text-ink-3">ticking live</p>
              </Tilt>
            </div>
            <div className="reveal md:col-span-2">
              <Tilt className="h-full">
                <Badge tone="info"><FileCheck2 className="size-5" /></Badge>
                <h3 className="font-display text-lg font-bold">Evidence, not invention</h3>
                <p className="mt-1.5 text-sm text-ink-2">Optimization reorders and rephrases what you can substantiate. Missing skills get reported, never added.</p>
              </Tilt>
            </div>
            <div className="reveal md:col-span-2">
              <Tilt className="h-full">
                <Badge tone="warn"><LockKeyhole className="size-5" /></Badge>
                <h3 className="font-display text-lg font-bold">Consent is revocable</h3>
                <p className="mt-1.5 text-sm text-ink-2">Granted per employer and role — and withdrawable.</p>
                <ConsentDemo />
              </Tilt>
            </div>
            <div className="reveal md:col-span-2">
              <Tilt className="h-full">
                <Badge tone="accent"><Palette className="size-5" /></Badge>
                <h3 className="font-display text-lg font-bold">Themeable to the token</h3>
                <p className="mt-1.5 text-sm text-ink-2">One accent and a warm neutral ramp drive every surface, in both themes. Use the sun/moon in the header.</p>
              </Tilt>
            </div>
            <div className="reveal md:col-span-4">
              <Tilt>
                <Badge tone="accent"><Rss className="size-5" /></Badge>
                <h3 className="font-display text-lg font-bold">Official boards only</h3>
                <p className="mt-1.5 max-w-md text-sm text-ink-2">Roles come from employers&apos; own posting APIs — not scraped aggregators — so the listing you apply to is the real one.</p>
                <div className="mt-5 flex flex-wrap gap-2">
                  {["Greenhouse", "Lever", "Company boards"].map((x) => (
                    <span key={x} className="chip-spring cursor-default rounded-full border border-line bg-surface-2 px-3 py-1.5 text-xs font-semibold">{x}</span>
                  ))}
                  <span className="chip-spring cursor-default rounded-full border border-line bg-accent-soft px-3 py-1.5 text-xs font-semibold text-accent">+ semantic re-ranking</span>
                </div>
              </Tilt>
            </div>
          </div>
        </div>
      </section>

      {/* how it works */}
      <section id="how" className="scroll-mt-24 border-y border-line bg-surface px-5 py-20">
        <div id="portals" className="mx-auto max-w-6xl scroll-mt-24">
          <div className="reveal mb-9 max-w-2xl">
            <p className="mb-2 text-xs font-bold uppercase tracking-[.14em] text-accent">How it works</p>
            <h2 className="font-display text-3xl font-extrabold tracking-tight sm:text-4xl">Four portals, one audited pipeline.</h2>
          </div>
          <Portals />
        </div>
      </section>

      {/* ground rules */}
      <section id="rules" className="scroll-mt-24 px-5 py-20">
        <div className="mx-auto max-w-6xl">
          <div className="reveal mb-9 max-w-2xl">
            <p className="mb-2 text-xs font-bold uppercase tracking-[.14em] text-accent">Ground rules</p>
            <h2 className="font-display text-3xl font-extrabold tracking-tight sm:text-4xl">The rules the agents follow.</h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            {RULES.map(([h, d]) => (
              <div key={h} className="reveal rounded-2xl border border-line bg-surface p-5">
                <h3 className="font-display font-bold">{h}</h3>
                <p className="mt-1.5 text-sm text-ink-2">{d}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* final CTA */}
      <section className="px-5 pb-20">
        <div className="reveal dotgrid relative mx-auto max-w-6xl overflow-hidden rounded-3xl border border-line bg-surface p-10 text-center shadow-[var(--shadow-lift)] sm:p-16">
          <div aria-hidden className="pointer-events-none absolute -bottom-40 left-1/2 h-[420px] w-[720px] -translate-x-1/2 rounded-full opacity-[.16]"
            style={{ background: "radial-gradient(closest-side,var(--accent),transparent)" }} />
          <div className="relative">
            <h2 className="mx-auto max-w-2xl font-display text-3xl font-extrabold tracking-tight sm:text-[2.6rem] sm:leading-[1.1]">
              Put a human in the loop — without doing the work by hand.
            </h2>
            <p className="mx-auto mt-4 max-w-lg text-ink-2">Agents prepare. People decide. Every action leaves an audit trail.</p>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <Link href="/register" className="btn-spring rounded-xl bg-accent px-7 py-3.5 text-[15px] font-semibold text-accent-ink hover:bg-accent-hover">Create a free account</Link>
              <a href="#features" className="btn-spring rounded-xl border border-line-strong bg-surface px-7 py-3.5 text-[15px] font-semibold hover:bg-surface-2">Explore features</a>
            </div>
            <div className="mt-8 flex justify-center gap-2">
              <a href="#rules" aria-label="Ground rules" className="btn-spring grid size-9 place-items-center rounded-lg border border-line text-ink-2 hover:text-ink"><BookOpen className="size-4" /></a>
              <a href="#features" aria-label="Features" className="btn-spring grid size-9 place-items-center rounded-lg border border-line text-ink-2 hover:text-ink"><CodeXml className="size-4" /></a>
              <a href="/login" aria-label="Sign in" className="btn-spring grid size-9 place-items-center rounded-lg border border-line text-ink-2 hover:text-ink"><Mail className="size-4" /></a>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
