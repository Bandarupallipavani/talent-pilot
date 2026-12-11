import { Markdown } from "../../components/Markdown";
import type { PatternGuide, TopicGuide } from "../data";
import type { PatternStat } from "../progress";

interface Props {
  guides: TopicGuide[] | null;
  stats: PatternStat[];
  selected: { topic: string; pattern: string } | null;
  onSelect: (topic: string, pattern: string) => void;
  onPractice: (topic: string, pattern: string) => void;
}

const statOf = (stats: PatternStat[], topic: string, pattern: string) => stats.find((s) => s.topic === topic && s.pattern === pattern);

/** The pattern library: every topic's patterns, the student's weak ones flagged, and the guide for the selected one. */
export default function Patterns({ guides, stats, selected, onSelect, onPractice }: Props) {
  if (!guides) return <div className="dsa-muted">Loading pattern guides…</div>;
  if (!guides.length) return <div className="dsa-muted">Pattern guides are being written. Check back soon.</div>;
  const topic = selected ? guides.find((g) => g.topic === selected.topic) : undefined;
  const guide = topic?.patterns.find((p) => p.name === selected?.pattern);

  return (
    <div className="dsa-patterns">
      <nav className="dsa-pattern-list" aria-label="Patterns">
        {guides.map((g) => (
          <div key={g.topic} className="dsa-pattern-group">
            <strong className="small">{g.topic}</strong>
            <ul>
              {g.patterns.map((p) => {
                const st = statOf(stats, g.topic, p.name);
                const active = selected?.topic === g.topic && selected.pattern === p.name;
                return (
                  <li key={p.name}>
                    <button type="button" className={`dsa-pattern-link${active ? " active" : ""}${st?.weak ? " weak" : ""}`} aria-current={active || undefined} onClick={() => onSelect(g.topic, p.name)}>
                      <span>{p.name}</span>
                      <span className="dsa-muted small">
                        {st?.weak ? "weak · " : ""}
                        {st ? `${st.solved}/${st.total}` : ""}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>
      <article className="dsa-pattern-body">
        {guide && topic ? (
          <Guide topic={topic.topic} g={guide} st={statOf(stats, topic.topic, guide.name)} onPractice={() => onPractice(topic.topic, guide.name)} />
        ) : (
          <div className="dsa-muted">
            <p>Pick a pattern to read how it works, when to reach for it, a template you can adapt, and the bugs people usually make.</p>
            <p>Patterns you keep failing are marked <strong>weak</strong>; start with those.</p>
          </div>
        )}
      </article>
    </div>
  );
}

function Guide({ topic, g, st, onPractice }: { topic: string; g: PatternGuide; st?: PatternStat; onPractice: () => void }) {
  return (
    <div className="dsa-guide">
      <div className="dsa-row between">
        <div>
          <div className="dsa-muted small">{topic}</div>
          <h2>{g.name}</h2>
        </div>
        <button type="button" className="dsa-btn" onClick={onPractice}>
          Practise {st ? `${st.total - st.solved} unsolved` : "problems"}
        </button>
      </div>
      {st?.weak && (
        <div className="dsa-stuck">
          You've failed {st.stuck} problem{st.stuck === 1 ? "" : "s"} in this pattern. Read the idea and the template, then retry an easier one first.
        </div>
      )}
      <Markdown text={g.idea} />
      <h3>When to use it</h3>
      <ul>
        {g.when_to_use.map((x, i) => (
          <li key={i}>
            <Markdown text={x} className="inline" />
          </li>
        ))}
      </ul>
      <h3>Template</h3>
      <pre className="dsa-code">{g.template}</pre>
      <p className="small">
        <strong>Complexity.</strong> {g.complexity}
      </p>
      <h3>Worked example</h3>
      <Markdown text={g.example} />
      <h3>Pitfalls</h3>
      <ul>
        {g.pitfalls.map((x, i) => (
          <li key={i}>
            <Markdown text={x} className="inline" />
          </li>
        ))}
      </ul>
    </div>
  );
}
