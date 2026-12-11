import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { sectionId, type LessonPage, type LessonSection } from "../lib/learn";
import { Markdown } from "../components/Markdown";
import { ErrorBox, Loading, useAsync } from "../components/ui";

/** One topic's lesson. Weak sections (from the student's own answers) are flagged and listed first in the contents. */
export default function Lesson() {
  const { slug = "" } = useParams();
  const { hash } = useLocation();
  const { goal } = useAuth();
  const nav = useNavigate();
  const d = useAsync(() => api<LessonPage>(`/learn/${encodeURIComponent(slug)}`), [slug]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);

  useEffect(() => {
    if (!d.data || !hash) return;
    const el = document.getElementById(hash.slice(1));
    if (el) setTimeout(() => el.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
  }, [d.data, hash]);

  if (d.loading && !d.data) return <Loading />;
  if (d.error) return <ErrorBox error={d.error} retry={d.reload} />;
  const L = d.data!;
  const weak = L.sections.filter((s) => s.weak);

  const practise = async () => {
    if (!goal || !L.subject) return;
    setBusy(true);
    setErr(null);
    try {
      const r = await api("/sessions", { body: { goalId: goal.id, kind: "subject", subjectKey: L.subject.key } });
      nav(`/session/${r.session.id}`);
    } catch (e) {
      setErr(e);
      setBusy(false);
    }
  };

  return (
    <div className="stack lg lesson">
      <div className="page-head">
        <div>
          <Link to="/learn" className="small">
            ← All lessons
          </Link>
          <h1 style={{ marginTop: 4 }}>{L.title}</h1>
          <p className="muted">{L.summary}</p>
        </div>
        {L.subject && goal && (
          <button className="btn primary" onClick={practise} disabled={busy}>
            {busy ? "Starting…" : `Practise: ${L.subject.label} test`}
          </button>
        )}
      </div>
      <ErrorBox error={err} />

      {weak.length > 0 && (
        <div className="callout bad small">
          From your answers, revise <strong>{weak.map((s) => s.subtopic).join(", ")}</strong> first. Those sections are marked below.
        </div>
      )}

      <nav className="card lesson-toc" aria-label="Sections">
        <strong className="small">Sections</strong>
        <ol>
          {L.sections.map((s) => (
            <li key={s.subtopic}>
              <a href={`#${sectionId(s.subtopic)}`} onClick={(e) => (e.preventDefault(), nav({ hash: sectionId(s.subtopic) }, { replace: true }))}>
                {s.subtopic}
              </a>
              {s.weak && <span className="chip learn-weak-chip">Weak</span>}
              {!s.weak && s.accuracy != null && <span className="small muted"> {Math.round(s.accuracy * 100)}%</span>}
            </li>
          ))}
        </ol>
      </nav>

      {L.sections.map((s) => (
        <Section key={s.subtopic} s={s} focused={hash === `#${sectionId(s.subtopic)}`} />
      ))}
    </div>
  );
}

function Section({ s, focused }: { s: LessonSection; focused: boolean }) {
  return (
    <section id={sectionId(s.subtopic)} className={`card stack lesson-section${s.weak ? " weak" : ""}${focused ? " focused" : ""}`}>
      <div className="card-head">
        <h2 style={{ margin: 0 }}>{s.subtopic}</h2>
        {s.accuracy != null && (
          <span className={`small learn-acc${s.weak ? " bad" : ""}`}>
            You: {Math.round(s.accuracy * 100)}% of {s.answers}
          </span>
        )}
      </div>
      <p className="muted" style={{ margin: 0 }}>
        {s.summary}
      </p>
      <Markdown text={s.body} />
      {s.example && (
        <div className="lesson-example">
          <strong className="small">Worked example</strong>
          <Markdown text={s.example} />
        </div>
      )}
      <div className="lesson-cols">
        <div>
          <strong className="small">Remember</strong>
          <ul className="tight">
            {s.key_points.map((k, i) => (
              <li key={i}>
                <Markdown text={k} className="inline" />
              </li>
            ))}
          </ul>
        </div>
        <div>
          <strong className="small">Common mistakes</strong>
          <ul className="tight">
            {s.mistakes.map((k, i) => (
              <li key={i}>
                <Markdown text={k} className="inline" />
              </li>
            ))}
          </ul>
        </div>
      </div>
      {s.interview_tips?.length ? (
        <div className="callout small">
          <strong>In an interview:</strong>
          <ul className="tight" style={{ margin: "4px 0 0" }}>
            {s.interview_tips.map((k, i) => (
              <li key={i}>
                <Markdown text={k} className="inline" />
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </section>
  );
}
