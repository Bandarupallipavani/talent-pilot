import { useState, type ReactNode } from "react";

/** Shared hover tooltip that follows the pointer (also opened by keyboard focus). */
export function useTip() {
  const [tip, setTip] = useState<{ x: number; y: number; content: ReactNode } | null>(null);
  const bind = (content: ReactNode) => ({
    onMouseMove: (e: React.MouseEvent) => setTip({ x: e.clientX + 12, y: e.clientY + 12, content }),
    onMouseLeave: () => setTip(null),
    onFocus: (e: React.FocusEvent) => {
      const r = (e.target as HTMLElement).getBoundingClientRect();
      setTip({ x: r.left, y: r.bottom + 6, content });
    },
    onBlur: () => setTip(null),
    tabIndex: 0,
  });
  const node = tip ? (
    <div className="tip" style={{ left: Math.min(tip.x, window.innerWidth - 270), top: tip.y }}>
      {tip.content}
    </div>
  ) : null;
  return { bind, node };
}

/** Study minutes per day vs the daily goal (single series → no legend; goal shown as a labelled dashed line). */
export function StudyBars({ days, goal }: { days: { day: string; minutes: number; questions: number }[]; goal: number }) {
  const { bind, node } = useTip();
  const max = Math.max(goal * 1.15, ...days.map((d) => d.minutes), 30);
  return (
    <div>
      <div className="bars" aria-label="Study minutes for the last 14 days">
        <div className="goal-line" style={{ bottom: `${(goal / max) * 100}%` }} aria-hidden="true">
          <span className="tiny faint" style={{ position: "absolute", right: 0, top: -16 }}>
            goal {goal} min
          </span>
        </div>
        {days.map((d) => (
          <div
            key={d.day}
            className={`bar${d.minutes < goal ? " under" : ""}`}
            style={{ height: `${(d.minutes / max) * 100}%` }}
            aria-label={`${d.day}: ${d.minutes} minutes, ${d.questions} questions`}
            {...bind(
              <>
                <strong>{new Date(d.day + "T00:00:00").toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" })}</strong>
                <div>
                  {d.minutes} min · {d.questions} questions
                </div>
                <div>{d.minutes >= goal ? "Goal met" : `${Math.round((d.minutes / goal) * 100)}% of goal`}</div>
              </>,
            )}
          />
        ))}
      </div>
      <div className="bars-x" aria-hidden="true">
        {days.map((d, i) => (
          <span key={d.day}>{i % 2 === days.length % 2 ? new Date(d.day + "T00:00:00").getDate() : ""}</span>
        ))}
      </div>
      {node}
    </div>
  );
}

const seq = (v: number) => (v < 20 ? 0 : v < 40 ? 1 : v < 55 ? 2 : v < 70 ? 3 : v < 85 ? 4 : 5);

/** Topic strength heatmap: one hue, light → dark = weak → strong; value printed on every cell (never colour alone). */
export function Heatmap({ rows }: { rows: { round_key: string; label: string; topics: { topic: string; strength: number | null; attempts: number; due: boolean; importance: number | null }[] }[] }) {
  const { bind, node } = useTip();
  return (
    <div>
      <div className="heat">
        {rows.map((r) => (
          <div className="heat-row" key={r.round_key}>
            <div className="label">{r.label}</div>
            <div className="heat-cells">
              {r.topics.map((tp) => {
                const s = tp.strength;
                const step = s == null ? -1 : seq(s);
                return (
                  <div
                    key={tp.topic}
                    className={`cell${s == null ? " empty" : ` s${step}`}`}
                    style={s == null ? undefined : { background: `var(--seq-${step})` }}
                    aria-label={`${tp.topic}: ${s == null ? "not practised yet" : `${s}% strength over ${tp.attempts} answers`}${tp.due ? ", due for review" : ""}`}
                    {...bind(
                      <>
                        <strong>{tp.topic}</strong>
                        <div>{s == null ? "Not practised yet" : `${s}% strength · ${tp.attempts} answers`}</div>
                        {tp.due && <div>Due for spaced review</div>}
                        {tp.importance != null && <div>JD importance {tp.importance}/5</div>}
                      </>,
                    )}
                  >
                    {tp.due && <span className="due" aria-hidden="true" />}
                    <div style={{ fontWeight: 600, whiteSpace: "nowrap", maxWidth: 140, overflow: "hidden", textOverflow: "ellipsis" }}>{tp.topic}</div>
                    <div>{s == null ? "—" : `${s}%`}</div>
                  </div>
                );
              })}
            </div>
          </div>
        ))}
      </div>
      <div className="legend" style={{ marginTop: 12 }}>
        <span>Weak</span>
        {[0, 1, 2, 3, 4, 5].map((i) => (
          <span key={i} className="sw" style={{ background: `var(--seq-${i})` }} />
        ))}
        <span>Strong</span>
        <span style={{ marginLeft: 12 }} className="row">
          <span style={{ width: 8, height: 8, borderRadius: "50%", background: "var(--ink)", display: "inline-block" }} /> due for review
        </span>
        <span className="row">
          <span className="sw" style={{ background: "var(--surface-2)", border: "1px dashed var(--border)" }} /> not practised
        </span>
      </div>
      {node}
    </div>
  );
}

/** Horizontal bars with a pass-mark tick (one measure, one axis). */
export function ScoreBars({ items }: { items: { label: string; value: number; pass: number; status: string; attempts: number }[] }) {
  const { bind, node } = useTip();
  return (
    <div className="stack" style={{ gap: 9 }}>
      {items.map((it) => (
        <div key={it.label} className="row" style={{ gap: 10, flexWrap: "nowrap" }} {...bind(<><strong>{it.label}</strong><div>Best {Math.round(it.value)}% · pass mark {it.pass}%</div><div>{it.attempts} attempt{it.attempts === 1 ? "" : "s"}</div></>)}>
          <div className="small" style={{ width: 120, flex: "none" }}>
            {it.label}
          </div>
          <div style={{ position: "relative", flex: 1, height: 14, background: "var(--surface-3)", borderRadius: 4 }}>
            <div style={{ width: `${it.value}%`, height: "100%", background: it.value >= it.pass ? "var(--accent)" : "var(--seq-2)", borderRadius: 4 }} />
            <div style={{ position: "absolute", left: `${it.pass}%`, top: -3, bottom: -3, borderLeft: "2px solid var(--ink)" }} aria-hidden="true" />
          </div>
          <div className="small mono" style={{ width: 44, textAlign: "right", flex: "none" }}>
            {it.attempts ? `${Math.round(it.value)}%` : "—"}
          </div>
        </div>
      ))}
      <div className="legend">
        <span className="row">
          <span style={{ borderLeft: "2px solid var(--ink)", height: 12, display: "inline-block" }} /> pass mark
        </span>
        <span className="row">
          <span className="sw" style={{ background: "var(--accent)" }} /> passed
        </span>
        <span className="row">
          <span className="sw" style={{ background: "var(--seq-2)" }} /> below pass mark
        </span>
      </div>
      {node}
    </div>
  );
}
