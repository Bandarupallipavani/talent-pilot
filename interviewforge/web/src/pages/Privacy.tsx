import { Link } from "react-router-dom";

export default function Privacy() {
  return (
    <div className="landing" style={{ maxWidth: 760, paddingTop: 30 }}>
      <Link to="/" className="brand" style={{ padding: "0 0 20px" }}>
        <img src={`${import.meta.env.BASE_URL}icon-192.png`} alt="" /> InterviewForge
      </Link>
      <h1>Privacy &amp; AI-usage disclosure</h1>
      <p className="muted">Plain-language summary of what happens to your data and where AI is involved.</p>

      <div className="card stack" style={{ marginTop: 16 }}>
        <h2>Where AI is used</h2>
        <ul className="tight">
          <li>
            <strong>Interviewers.</strong> In conversational rounds an AI model (Anthropic's Claude) plays the interviewer persona, asks follow-up questions and writes interviewer notes that
            later rounds can read.
          </li>
          <li>
            <strong>Evaluation.</strong> Open-ended answers are scored by AI against a rubric. MCQs are graded by answer key and code by running tests — no AI needed for those.
          </li>
          <li>
            <strong>New questions.</strong> When the curated question bank runs out for a topic, AI writes new questions. A second, independent AI pass checks every question and answer
            before anyone sees it; coding questions must also pass their own tests in a sandbox. Approved questions join the shared bank.
          </li>
          <li>
            <strong>Resumes and job descriptions.</strong> AI extracts skills and requirements to personalise questions and build your plan. Contact details (email, phone, profile links)
            are removed before any text is sent to the AI.
          </li>
          <li>
            <strong>Translation.</strong> Explanations can be translated into your language on request.
          </li>
        </ul>
        <div className="callout warn small">
          AI can make mistakes. Scores are practice indicators, not hiring guarantees. If an answer looks wrong, use <em>Report wrong answer</em> — our team reviews every report, and
          questions with repeated reports are pulled from circulation automatically.
        </div>
        <p className="small muted" style={{ margin: 0 }}>
          If the AI service is unavailable or your daily free AI allowance is used up, the app keeps working with curated questions and rule-based scoring, which is clearly labelled.
        </p>
      </div>

      <div className="card stack" style={{ marginTop: 16 }}>
        <h2>Your data</h2>
        <ul className="tight">
          <li>Resume and job-description text is encrypted at rest (AES-256-GCM). Uploaded files are read in memory and never stored.</li>
          <li>Instructions hidden inside uploaded documents are ignored and stripped.</li>
          <li>Your answers, scores and plan are stored so you can resume where you left off and track progress.</li>
          <li>If you join a college with a code, that college's placement staff can see your progress summary (readiness, rounds passed, study time) — not your answers.</li>
          <li>We don't sell your data or use it for advertising.</li>
          <li>
            <strong>Export or delete:</strong> in <Link to="/settings">Settings</Link> you can download everything we hold about you, delete a resume or job description, or delete your
            account and all associated data permanently.
          </li>
        </ul>
      </div>

      <div className="card stack" style={{ marginTop: 16 }}>
        <h2>Fair use</h2>
        <p className="small muted" style={{ margin: 0 }}>
          The free tier includes a generous daily allowance of questions and AI feedback. Assessed rounds are timed and block copy-paste; switching tabs during an assessed round is
          recorded on your report card.
        </p>
      </div>
    </div>
  );
}
