import { useState } from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import { api } from "../../lib/api";
import { ErrorBox, Field, Loading, fmtTime, toast, useAsync } from "../../components/ui";
import { StatusMark } from "../../components/icons";
import { Rich } from "../../components/Prompt";

const ROUNDS = ["aptitude", "technical_mcq", "coding", "system_design", "technical_interview", "managerial", "hr"];

export default function Admin() {
  const tabs = [
    ["", "Overview"],
    ["questions", "Question bank"],
    ["review", "AI review queue"],
    ["import", "Bulk upload"],
    ["flags", "Reports"],
    ["feedback", "Feedback"],
    ["colleges", "Colleges"],
    ["generate", "Generate"],
  ];
  return (
    <div className="stack lg">
      <h1>Admin</h1>
      <nav className="seg seg-links" aria-label="Admin sections" style={{ flexWrap: "wrap" }}>
        {tabs.map(([p, l]) => (
          <NavLink key={p} to={`/admin/${p}`} end className={({ isActive }) => (isActive ? "active" : "")}>
            {l}
          </NavLink>
        ))}
      </nav>
      <Routes>
        <Route index element={<Overview />} />
        <Route path="questions" element={<Questions />} />
        <Route path="review" element={<Questions fixedStatus="pending" />} />
        <Route path="import" element={<Import />} />
        <Route path="flags" element={<Flags />} />
        <Route path="feedback" element={<FeedbackList />} />
        <Route path="colleges" element={<Colleges />} />
        <Route path="generate" element={<Generate />} />
      </Routes>
    </div>
  );
}

function Overview() {
  const s = useAsync(() => api("/admin/stats"));
  if (s.loading) return <Loading />;
  if (s.error) return <ErrorBox error={s.error} retry={s.reload} />;
  const d = s.data;
  const byRound: Record<string, Record<string, number>> = {};
  d.questions.forEach((r: any) => {
    byRound[r.round_key] ??= {};
    byRound[r.round_key][r.status] = (byRound[r.round_key][r.status] ?? 0) + r.n;
  });
  return (
    <div className="stack lg">
      <div className="grid cols-4">
        <div className="card stat">
          <span className="label">Users</span>
          <span className="value">{d.users.n}</span>
          <span className="small faint">{d.users.active7} active in 7 days</span>
        </div>
        <div className="card stat">
          <span className="label">Open reports</span>
          <span className="value">{d.flags_open}</span>
        </div>
        <div className="card stat">
          <span className="label">Open feedback</span>
          <span className="value">{d.feedback_open}</span>
        </div>
        <div className="card stat">
          <span className="label">AI today</span>
          <span className="value" style={{ fontSize: "1.3rem", paddingTop: 6 }}>
            {d.ai.configured ? `${d.ai.today.calls} calls` : "Not configured"}
          </span>
          {d.ai.configured && (
            <span className="small faint">
              {((d.ai.today.input_tokens + d.ai.today.output_tokens) / 1000).toFixed(1)}k tokens · {d.ai.today.failures} failures{d.ai.circuitOpen ? " · circuit open" : ""}
            </span>
          )}
        </div>
      </div>
      <div className="grid cols-2">
        <div className="card">
          <h3>Question bank</h3>
          <table>
            <thead>
              <tr>
                <th>Round</th>
                <th className="num">Approved</th>
                <th className="num">Pending</th>
                <th className="num">Flagged</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(byRound).map(([r, v]) => (
                <tr key={r}>
                  <td>{r}</td>
                  <td className="num">{v.approved ?? 0}</td>
                  <td className="num">{v.pending ?? 0}</td>
                  <td className="num">{v.flagged ?? 0}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="card">
          <h3>AI usage by task (7 days)</h3>
          {d.ai.by_task.length ? (
            <table>
              <tbody>
                {d.ai.by_task.map((t: any) => (
                  <tr key={t.task}>
                    <td>{t.task}</td>
                    <td className="num">{t.calls} calls</td>
                    <td className="num">{(t.tokens / 1000).toFixed(1)}k tokens</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p className="muted small">No AI calls recorded.</p>
          )}
        </div>
      </div>
    </div>
  );
}

function Questions({ fixedStatus }: { fixedStatus?: string }) {
  const [f, setF] = useState({ status: fixedStatus ?? "", round_key: "", search: "", source: "", page: 1 });
  const qs = new URLSearchParams(Object.entries(f).filter(([, v]) => v !== "" && v != null) as [string, string][]).toString();
  const list = useAsync(() => api(`/admin/questions?${qs}`), [qs]);
  const [editing, setEditing] = useState<string | "new" | null>(null);
  return (
    <div className="stack">
      <div className="card row">
        {!fixedStatus && (
          <select value={f.status} onChange={(e) => setF({ ...f, status: e.target.value, page: 1 })} style={{ width: "auto" }} aria-label="Status">
            <option value="">Any status</option>
            {["approved", "pending", "flagged", "rejected"].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        )}
        <select value={f.round_key} onChange={(e) => setF({ ...f, round_key: e.target.value, page: 1 })} style={{ width: "auto" }} aria-label="Round">
          <option value="">All rounds</option>
          {ROUNDS.map((r) => (
            <option key={r}>{r}</option>
          ))}
        </select>
        <select value={f.source} onChange={(e) => setF({ ...f, source: e.target.value, page: 1 })} style={{ width: "auto" }} aria-label="Source">
          <option value="">Any source</option>
          {["curated", "ai", "import"].map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
        <input type="search" placeholder="Search text…" value={f.search} onChange={(e) => setF({ ...f, search: e.target.value, page: 1 })} style={{ maxWidth: 260 }} />
        <button className="btn primary sm" onClick={() => setEditing("new")}>
          New question
        </button>
      </div>
      {fixedStatus === "pending" && <div className="callout small">AI-generated questions land here when the validator wasn't fully confident. Approve to add them to the shared bank.</div>}
      <ErrorBox error={list.error} />
      {editing && (
        <QuestionEditor
          id={editing === "new" ? null : editing}
          onClose={() => {
            setEditing(null);
            list.reload();
          }}
        />
      )}
      {list.loading && !list.data ? (
        <Loading />
      ) : (
        <div className="card">
          <div className="small faint" style={{ marginBottom: 8 }}>
            {list.data?.total} questions
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Question</th>
                  <th>Round / topic</th>
                  <th className="num">Lvl</th>
                  <th>Source</th>
                  <th>Status</th>
                  <th className="num">Served</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {list.data?.rows.map((r: any) => (
                  <tr key={r.id}>
                    <td style={{ maxWidth: 420 }}>
                      <div className="small" style={{ overflow: "hidden", textOverflow: "ellipsis", display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical" }}>
                        {r.prompt}
                      </div>
                      {r.open_flags > 0 && <span className="chip">{r.open_flags} open report(s)</span>}
                    </td>
                    <td className="small">
                      {r.round_key}
                      <div className="faint tiny">{r.topic}</div>
                    </td>
                    <td className="num">{r.difficulty}</td>
                    <td className="small">{r.source}</td>
                    <td className="small">{r.status}</td>
                    <td className="num">{r.times_served}</td>
                    <td>
                      <div className="row" style={{ gap: 4, flexWrap: "nowrap" }}>
                        <button className="btn sm" onClick={() => setEditing(r.id)}>
                          Open
                        </button>
                        {r.status !== "approved" && (
                          <button
                            className="btn sm"
                            onClick={async () => {
                              await api(`/admin/questions/${r.id}/status`, { method: "PATCH", body: { status: "approved" } });
                              list.reload();
                            }}
                          >
                            Approve
                          </button>
                        )}
                        {r.status !== "rejected" && (
                          <button
                            className="btn sm ghost"
                            onClick={async () => {
                              await api(`/admin/questions/${r.id}/status`, { method: "PATCH", body: { status: "rejected" } });
                              list.reload();
                            }}
                          >
                            Reject
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="row" style={{ marginTop: 10 }}>
            <button className="btn sm" disabled={f.page <= 1} onClick={() => setF({ ...f, page: f.page - 1 })}>
              Previous
            </button>
            <span className="small">Page {f.page}</span>
            <button className="btn sm" disabled={(list.data?.rows.length ?? 0) < 50} onClick={() => setF({ ...f, page: f.page + 1 })}>
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

const BLANK = {
  role_key: "fullstack",
  round_key: "technical_mcq",
  topic: "",
  subtopic: "",
  difficulty: 1,
  qtype: "mcq",
  companies: [],
  year_asked: null,
  prompt: "",
  options: ["", "", "", ""],
  correct_answer: "0",
  explanation: { concept: "", why: "", edge_cases: [], brute_force: "", optimal: "", complexity: "" },
  common_mistakes: [],
  follow_ups: [],
  phrasing_tip: "",
  key_points: [],
  code_spec: null,
};

function QuestionEditor({ id, onClose }: { id: string | null; onClose: () => void }) {
  const data = useAsync(() => (id ? api(`/admin/questions/${id}`) : Promise.resolve({ question: BLANK, flags: [] })), [id]);
  const [json, setJson] = useState<string | null>(null);
  const [err, setErr] = useState<unknown>(null);
  if (data.loading) return <Loading />;
  const q = data.data.question;
  const editable = Object.fromEntries(Object.keys(BLANK).map((k) => [k, q[k] ?? (BLANK as any)[k]]));
  const text = json ?? JSON.stringify(editable, null, 2);
  const save = async () => {
    setErr(null);
    try {
      const body = JSON.parse(text);
      if (id) {
        const r = await api(`/admin/questions/${id}`, { method: "PUT", body });
        toast(r.possible_duplicate ? "Saved — note: very similar to another question." : "Saved.");
      } else {
        await api(`/admin/questions`, { body });
        toast("Question added.");
      }
      onClose();
    } catch (e) {
      setErr(e instanceof SyntaxError ? new Error("That isn't valid JSON: " + e.message) : e);
    }
  };
  return (
    <div className="card stack">
      <div className="row between">
        <h3 style={{ margin: 0 }}>{id ? "Edit question" : "New question"}</h3>
        <button className="btn sm ghost" onClick={onClose}>
          Close
        </button>
      </div>
      {id && (
        <div className="card flat tight">
          <Rich text={q.prompt} />
          {q.options && (
            <ol type="A" className="tight small">
              {q.options.map((o: string, i: number) => (
                <li key={i} style={{ fontWeight: String(i) === q.correct_answer ? 700 : 400 }}>
                  {o}
                  {String(i) === q.correct_answer ? " ✓" : ""}
                </li>
              ))}
            </ol>
          )}
          {q.validation && (
            <div className="small muted">
              Validator: {q.validation.approved ? "approved" : "not approved"} · confidence {q.validation.confidence} {q.validation.issues?.length ? `· issues: ${q.validation.issues.join("; ")}` : ""}
            </div>
          )}
        </div>
      )}
      {data.data.flags?.length > 0 && (
        <div className="callout warn small">
          <strong>Reports</strong>
          <ul className="tight">
            {data.data.flags.map((f: any) => (
              <li key={f.id}>
                {f.reason}
                {f.details ? `: ${f.details}` : ""} <span className="faint">({f.status})</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      <Field label="Question JSON" hint="MCQ: correct_answer is the 0-based option index. Coding: code_spec needs function_name, signature {javascript, python} and tests [{input:[...], expected, hidden}].">
        <textarea value={text} onChange={(e) => setJson(e.target.value)} style={{ minHeight: 360, fontFamily: "var(--mono)", fontSize: 12.5 }} spellCheck={false} />
      </Field>
      <ErrorBox error={err} />
      {(err as any)?.data?.issues && (
        <ul className="tight small" style={{ color: "var(--bad)" }}>
          {(err as any).data.issues.map((i: any, k: number) => (
            <li key={k}>
              {i.path}: {i.message}
            </li>
          ))}
        </ul>
      )}
      <div className="row">
        <button className="btn primary" onClick={save}>
          Save
        </button>
        {id && (
          <button
            className="btn danger"
            onClick={async () => {
              if (!window.confirm("Delete this question permanently?")) return;
              await api(`/admin/questions/${id}`, { method: "DELETE" });
              onClose();
            }}
          >
            Delete
          </button>
        )}
      </div>
    </div>
  );
}

const TEMPLATE_CSV =
  "round_key,topic,subtopic,difficulty,qtype,prompt,option_a,option_b,option_c,option_d,correct_answer,concept,why,common_mistakes,follow_ups,phrasing_tip,key_points,companies,year_asked\n" +
  'technical_mcq,JavaScript,Hoisting,basic,mcq,"What does console.log(x) print if `var x = 5` is declared after it?",undefined,5,ReferenceError,null,A,"var declarations are hoisted, initialisations are not","The declaration moves up; the assignment stays in place","Confusing var with let (TDZ)","What happens with let?","Say: declarations are hoisted, not initialisations",,service|product,2024\n';

function Import() {
  const [file, setFile] = useState<File | null>(null);
  const [res, setRes] = useState<any>(null);
  const [err, setErr] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const send = async (dry: boolean) => {
    if (!file) return;
    setBusy(true);
    setErr(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      setRes(await api(`/admin/questions/import${dry ? "?dry_run=1" : ""}`, { form: fd }));
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="stack">
      <div className="card stack">
        <p className="small muted" style={{ margin: 0 }}>
          Upload CSV, Excel (.xlsx) or JSON. One row per question. List cells use "|". MCQ answers can be a letter (A–D) or index (0–3). Difficulty accepts 1–4 or basic / intermediate /
          advanced / company. Coding questions need a <code>code_spec</code> JSON column. Every row is validated and checked for near-duplicates.
        </p>
        <div className="row">
          <input type="file" accept=".csv,.xlsx,.json" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          <button
            className="btn sm ghost"
            onClick={() => {
              const url = URL.createObjectURL(new Blob([TEMPLATE_CSV], { type: "text/csv" }));
              Object.assign(document.createElement("a"), { href: url, download: "question-template.csv" }).click();
            }}
          >
            Download CSV template
          </button>
        </div>
        <div className="row">
          <button className="btn" disabled={!file || busy} onClick={() => send(true)}>
            Validate only
          </button>
          <button className="btn primary" disabled={!file || busy} onClick={() => send(false)}>
            {busy ? "Importing…" : "Import"}
          </button>
        </div>
        <ErrorBox error={err} />
      </div>
      {res && (
        <div className="card stack">
          <h3>{res.dry_run ? "Validation result" : "Import result"}</h3>
          <div className="small">
            {res.total} rows · {res.dry_run ? `${res.valid} valid` : `${res.inserted} inserted`} · {res.errors.length} with errors
            {res.duplicates ? ` · ${res.duplicates.length} skipped as duplicates` : ""}
          </div>
          {res.errors.length > 0 && (
            <table>
              <thead>
                <tr>
                  <th className="num">Row</th>
                  <th>Problems</th>
                </tr>
              </thead>
              <tbody>
                {res.errors.slice(0, 100).map((e: any) => (
                  <tr key={e.row}>
                    <td className="num">{e.row}</td>
                    <td className="small">{e.errors.join("; ")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          {res.duplicates?.length > 0 && (
            <div className="small muted">Duplicate rows: {res.duplicates.map((d: any) => `${d.row} (${Math.round(d.similarity * 100)}%)`).join(", ")}</div>
          )}
        </div>
      )}
    </div>
  );
}

function Flags() {
  const [status, setStatus] = useState("open");
  const list = useAsync(() => api(`/admin/flags?status=${status}`), [status]);
  return (
    <div className="stack">
      <div className="seg">
        {["open", "resolved", "dismissed", ""].map((s) => (
          <button key={s} aria-pressed={status === s} onClick={() => setStatus(s)}>
            {s || "all"}
          </button>
        ))}
      </div>
      {list.loading ? (
        <Loading />
      ) : list.data?.flags.length ? (
        list.data.flags.map((f: any) => (
          <div className="card stack" key={f.id}>
            <div className="row between">
              <strong>{f.reason.replace("_", " ")}</strong>
              <span className="tiny faint">
                {f.email ?? "deleted user"} · {fmtTime(f.created_at)}
              </span>
            </div>
            <div className="small">{f.prompt}</div>
            {f.details && <div className="callout small">{f.details}</div>}
            <div className="row small">
              <span className="faint">
                {f.round_key} · {f.topic} · question is {f.question_status}
              </span>
            </div>
            {f.status === "open" && (
              <div className="row">
                <button
                  className="btn sm"
                  onClick={async () => {
                    await api(`/admin/questions/${f.question_id}/status`, { method: "PATCH", body: { status: "flagged" } });
                    await api(`/admin/flags/${f.id}`, { method: "PATCH", body: { status: "resolved", resolution: "question pulled for editing" } });
                    list.reload();
                  }}
                >
                  Pull question for editing
                </button>
                <button
                  className="btn sm ghost"
                  onClick={async () => {
                    await api(`/admin/flags/${f.id}`, { method: "PATCH", body: { status: "dismissed" } });
                    list.reload();
                  }}
                >
                  Dismiss (answer is correct)
                </button>
              </div>
            )}
          </div>
        ))
      ) : (
        <div className="card empty-state">No reports here.</div>
      )}
    </div>
  );
}

function FeedbackList() {
  const list = useAsync(() => api("/admin/feedback"));
  if (list.loading) return <Loading />;
  return (
    <div className="stack">
      {list.data?.feedback.length ? (
        list.data.feedback.map((f: any) => (
          <div className="card stack" key={f.id}>
            <div className="row between">
              <span className="chip">{f.kind}</span>
              <span className="tiny faint">
                {f.email ?? "deleted user"} · {fmtTime(f.created_at)}
              </span>
            </div>
            <div>{f.message}</div>
            <div className="row">
              {f.status === "open" ? <StatusMark kind="warn">Open</StatusMark> : <StatusMark kind="good">Closed</StatusMark>}
              <button
                className="btn sm ghost"
                onClick={async () => {
                  await api(`/admin/feedback/${f.id}`, { method: "PATCH", body: { status: f.status === "open" ? "closed" : "open" } });
                  list.reload();
                }}
              >
                {f.status === "open" ? "Close" : "Reopen"}
              </button>
            </div>
          </div>
        ))
      ) : (
        <div className="card empty-state">No feedback yet.</div>
      )}
    </div>
  );
}

function Colleges() {
  const list = useAsync(() => api("/admin/colleges"));
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [err, setErr] = useState<unknown>(null);
  return (
    <div className="stack">
      <div className="card stack">
        <h3>Add a college</h3>
        <div className="grid cols-2">
          <Field label="College name">
            <input type="text" value={name} onChange={(e) => setName(e.target.value)} />
          </Field>
          <Field label="Placement officer's email (optional)" hint="They must already have an account.">
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          </Field>
        </div>
        <ErrorBox error={err} />
        <div>
          <button
            className="btn primary"
            disabled={name.trim().length < 2}
            onClick={async () => {
              try {
                const r = await api("/admin/colleges", { body: { name, ...(email ? { admin_email: email } : {}) } });
                toast(r.warning ?? `Created. Join code: ${r.college.join_code}`);
                setName("");
                setEmail("");
                list.reload();
              } catch (e) {
                setErr(e);
              }
            }}
          >
            Create
          </button>
        </div>
      </div>
      <div className="card">
        <table>
          <thead>
            <tr>
              <th>College</th>
              <th>Join code</th>
              <th className="num">Students</th>
            </tr>
          </thead>
          <tbody>
            {list.data?.colleges.map((c: any) => (
              <tr key={c.id}>
                <td>{c.name}</td>
                <td className="mono">{c.join_code}</td>
                <td className="num">{c.students}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Generate() {
  const [f, setF] = useState({ round_key: "technical_mcq", topic: "", difficulty: 2, count: 3, company: "", company_type: "" });
  const [res, setRes] = useState<any>(null);
  const [err, setErr] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  return (
    <div className="card stack">
      <p className="small muted" style={{ margin: 0 }}>
        Generate questions with AI. Every item goes through an independent validation pass (and coding questions through the sandbox) before it's saved; low-confidence items land in the
        review queue.
      </p>
      <div className="grid cols-3">
        <Field label="Round">
          <select value={f.round_key} onChange={(e) => setF({ ...f, round_key: e.target.value })}>
            {ROUNDS.map((r) => (
              <option key={r}>{r}</option>
            ))}
          </select>
        </Field>
        <Field label="Topic">
          <input type="text" value={f.topic} onChange={(e) => setF({ ...f, topic: e.target.value })} placeholder="e.g. React" />
        </Field>
        <Field label="Difficulty">
          <select value={f.difficulty} onChange={(e) => setF({ ...f, difficulty: Number(e.target.value) })}>
            {[1, 2, 3, 4].map((d) => (
              <option key={d} value={d}>
                {["", "Basic", "Intermediate", "Advanced", "Company-level"][d]}
              </option>
            ))}
          </select>
        </Field>
        <Field label="How many">
          <input type="number" min={1} max={5} value={f.count} onChange={(e) => setF({ ...f, count: Number(e.target.value) })} />
        </Field>
        <Field label="Company tag (optional)">
          <input type="text" value={f.company} onChange={(e) => setF({ ...f, company: e.target.value })} />
        </Field>
        <Field label="Company style (optional)">
          <select value={f.company_type} onChange={(e) => setF({ ...f, company_type: e.target.value })}>
            <option value="">—</option>
            {["startup", "service", "product", "top-tier"].map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </Field>
      </div>
      <ErrorBox error={err} />
      <div>
        <button
          className="btn primary"
          disabled={busy || !f.topic}
          onClick={async () => {
            setBusy(true);
            setErr(null);
            try {
              setRes(await api("/admin/questions/generate", { body: { ...f, company: f.company || undefined, company_type: f.company_type || undefined } }));
            } catch (e) {
              setErr(e);
            } finally {
              setBusy(false);
            }
          }}
        >
          {busy ? "Generating and validating…" : "Generate"}
        </button>
      </div>
      {res && (
        <div className="callout small">
          {res.approved.length} approved · {res.pending.length} sent to review · {res.rejected} rejected by validation · {res.duplicates} duplicates skipped
        </div>
      )}
    </div>
  );
}
