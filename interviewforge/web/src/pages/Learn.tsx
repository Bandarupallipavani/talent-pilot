import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { t, useLang } from "../lib/i18n";
import { lessonHref, type LearnIndex, type LearnTopic } from "../lib/learn";
import { ErrorBox, Loading, useAsync } from "../components/ui";

const pct = (x: number | null) => (x == null ? null : Math.round(x * 100));

/** Every lesson, with the student's weak topics and subtopics first. */
export default function Learn() {
  useLang();
  const d = useAsync(() => api<LearnIndex>("/learn"), []);
  const [filter, setFilter] = useState("All");
  if (d.loading && !d.data) return <Loading />;
  if (d.error) return <ErrorBox error={d.error} retry={d.reload} />;
  const data = d.data!;
  const groups = [...new Set(data.topics.map((x) => x.group))];
  const weakTopics = data.topics.filter((x) => x.weak);
  const shown = data.topics.filter((x) => filter === "All" || (filter === "Weak" ? x.weak : x.group === filter));

  return (
    <div className="stack lg">
      <div className="page-head">
        <div>
          <h1>{t("learn")}</h1>
          <p className="muted">Short lessons for every subject, split by subtopic. We track the questions you get wrong and point you to the exact section to revise.</p>
        </div>
      </div>

      {data.weak_subtopics.length > 0 ? (
        <section className="card stack">
          <div className="card-head">
            <h3>Revise these first</h3>
            <span className="small muted">
              Under {Math.round(data.thresholds.score * 100)}% across your last {data.thresholds.min_answers}+ answers
            </span>
          </div>
          <ul className="learn-weak">
            {data.weak_subtopics.map((w) => (
              <li key={`${w.slug}|${w.subtopic}`}>
                <Link to={lessonHref(w.slug, w.section)}>
                  <strong>{w.section ?? w.subtopic}</strong>
                  <span className="muted"> · {w.topic}</span>
                </Link>
                <span className="small learn-acc bad">
                  {Math.round(w.accuracy * 100)}% of {w.answers}
                </span>
              </li>
            ))}
          </ul>
        </section>
      ) : (
        <div className="callout small">Once you've answered a few questions in subject tests or rounds, the subtopics you're weakest in show up here.</div>
      )}

      <div className="seg seg-links" role="tablist" aria-label="Lesson groups" style={{ alignSelf: "flex-start" }}>
        {["All", ...(weakTopics.length ? ["Weak"] : []), ...groups].map((g) => (
          <button key={g} role="tab" aria-selected={filter === g} className={filter === g ? "active" : ""} onClick={() => setFilter(g)}>
            {g === "Weak" ? `Weak (${weakTopics.length})` : g}
          </button>
        ))}
      </div>

      {!data.topics.length && <div className="empty-state">Lessons are being written. Check back soon.</div>}
      <div className="subject-grid">
        {shown.map((x) => (
          <TopicCard key={x.slug} x={x} />
        ))}
      </div>
    </div>
  );
}

function TopicCard({ x }: { x: LearnTopic }) {
  const acc = pct(x.accuracy);
  return (
    <Link to={lessonHref(x.slug)} className={`card subject-card learn-card${x.weak ? " weak" : ""}`}>
      <div className="row" style={{ justifyContent: "space-between", alignItems: "baseline" }}>
        <strong>{x.title}</strong>
        {x.weak && <span className="chip learn-weak-chip">Weak</span>}
      </div>
      <span className="small muted">{x.sections.length} sections · {x.group}</span>
      {acc != null ? (
        <>
          <div className="meter thin" aria-label={`${acc}% correct`}>
            <span style={{ width: `${acc}%`, background: x.weak ? "var(--bad)" : undefined }} />
          </div>
          <span className="small muted">
            {acc}% correct over {x.answers} answer{x.answers === 1 ? "" : "s"}
          </span>
        </>
      ) : (
        <span className="small muted">Not practised yet</span>
      )}
    </Link>
  );
}
