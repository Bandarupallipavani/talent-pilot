import { Link } from "react-router-dom";

export default function Landing() {
  return (
    <>
      <nav className="landing-nav">
        <span className="brand" style={{ padding: 0 }}>
          <img src={`${import.meta.env.BASE_URL}icon-192.png`} alt="" /> InterviewForge
        </span>
        <div className="row">
          <Link to="/login" className="btn ghost">
            Sign in
          </Link>
          <Link to="/signup" className="btn primary">
            Start free
          </Link>
        </div>
      </nav>
      <div className="landing">
        <section className="hero">
          <span className="chip accent">Free to start · works on any phone</span>
          <h1 style={{ marginTop: 14 }}>From basics to company-ready — with an AI interviewer that actually interviews you.</h1>
          <p className="muted" style={{ fontSize: "1.08rem" }}>
            Take a 15-minute diagnostic, get a day-by-day plan for the hours you have, then clear real interview rounds — aptitude, MCQs, live coding, technical, managerial and HR —
            each with its own interviewer who asks follow-ups and remembers what you said.
          </p>
          <div className="row" style={{ marginTop: 18 }}>
            <Link to="/signup" className="btn primary">
              Create free account
            </Link>
            <Link to="/privacy" className="btn ghost">
              How we use AI and your data
            </Link>
          </div>
        </section>

        <div className="grid cols-3" style={{ marginTop: 20 }}>
          {[
            ["A real multi-round loop", "A strict technical lead, a calm engineering manager and a friendly HR partner. Notes carry between rounds, so later interviewers probe your weak spots."],
            ["Feedback after every answer", "Correct / partial / incorrect, the model answer, the concept and the 'why', common mistakes, brute force vs optimal, and how to phrase it in an interview."],
            ["A plan that adapts", "Your daily checklist is scaled to your hours. Miss a day and the plan re-flows automatically. Weak topics come back more often."],
            ["Real code, really run", "Write JavaScript or Python, run the sample tests, and get graded on hidden tests in a secure sandbox — then defend your complexity."],
            ["Prep for a specific job", "Paste a job description: we extract the skills, rank topics by importance, find your gaps against your resume and simulate that company's process."],
            ["Ready / Needs practice", "Round report cards, a topic heatmap, streaks, readiness per company type and a downloadable PDF report."],
          ].map(([h, p]) => (
            <div className="card feature" key={h}>
              <h3>{h}</h3>
              <p className="muted small" style={{ margin: 0 }}>
                {p}
              </p>
            </div>
          ))}
        </div>

        <div className="grid cols-2" style={{ marginTop: 28 }}>
          <div className="card">
            <h2>How it works</h2>
            <div className="steps">
              <div>Tell us your target role, experience, daily hours and target company type (optionally upload your resume).</div>
              <div>Take the 15-minute diagnostic — we place you at Basic, Intermediate, Advanced or Company-level.</div>
              <div>Follow today's checklist. Clear each round at 80% to unlock the next; failing gives targeted revision and a retake with fresh questions.</div>
              <div>Finish with a full mock hiring loop and a hire / no-hire verdict.</div>
            </div>
          </div>
          <div className="card">
            <h2>Built for real students</h2>
            <ul className="tight muted">
              <li>Generous free daily limits</li>
              <li>Installs like an app; light on data; keeps your answers if your connection drops</li>
              <li>Explanations in English, Hindi, Telugu and more</li>
              <li>Timed, no-copy-paste assessed rounds</li>
              <li>Encrypted resumes and JDs; delete all your data any time</li>
            </ul>
          </div>
        </div>
        <p className="faint small" style={{ marginTop: 30 }}>
          <Link to="/privacy">Privacy &amp; AI-usage disclosure</Link>
        </p>
      </div>
    </>
  );
}
