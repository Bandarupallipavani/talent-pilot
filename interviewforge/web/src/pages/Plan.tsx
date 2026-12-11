import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { t, useLang } from "../lib/i18n";
import type { PlanDay, PlanTask } from "../lib/types";
import { ErrorBox, Field, Loading, fmtDate, toast, useAsync } from "../components/ui";

const TYPE_LABEL: Record<PlanTask["type"], string> = { learn: "Study", practice: "Practice", round: "Assessed round", review: "Spaced review", mock: "Full mock", revision: "Revision" };

export default function Plan() {
  useLang();
  const { goal, refreshGoals } = useAuth();
  const nav = useNavigate();
  const plan = useAsync(() => (goal ? api<{ days: PlanDay[]; today: PlanDay | null; dailyMinutes: number; examDate: string | null; replanned: any }>(`/goals/${goal.id}/plan`) : Promise.resolve(null)), [goal?.id]);
  const [showPast, setShowPast] = useState(false);
  const [edit, setEdit] = useState(false);
  const [hours, setHours] = useState(goal?.daily_hours ?? 2);
  const [exam, setExam] = useState(goal?.exam_date ?? "");
  const [err, setErr] = useState<unknown>(null);

  if (!goal) return <Navigate to="/onboarding" replace />;
  if (plan.loading && !plan.data) return <Loading />;
  if (plan.error) return <ErrorBox error={plan.error} retry={plan.reload} />;
  if (!plan.data?.days.length)
    return (
      <div className="card empty-state">
        <p>Your plan is created right after the diagnostic test.</p>
        <button className="btn primary" onClick={() => nav("/app")}>
          {t("take_diagnostic")}
        </button>
      </div>
    );

  const today = new Date().toISOString().slice(0, 10);
  const days = plan.data.days;
  const past = days.filter((d) => d.date < today);
  const upcoming = days.filter((d) => d.date >= today);
  const total = days.flatMap((d) => d.tasks).length;
  const done = days.flatMap((d) => d.tasks).filter((x) => x.done).length;

  const toggle = async (d: PlanDay, task: PlanTask) => {
    const next = !task.done;
    plan.setData((p) => p && { ...p, days: p.days.map((x) => (x.day_index === d.day_index ? { ...x, tasks: x.tasks.map((y) => (y.id === task.id ? { ...y, done: next } : y)) } : x)) });
    try {
      await api(`/goals/${goal.id}/plan/${d.day_index}/tasks/${task.id}`, { method: "PATCH", body: { done: next } });
    } catch (e) {
      setErr(e);
      plan.reload();
    }
  };

  const startTask = async (task: PlanTask) => {
    if (!task.round_key) return nav("/rounds");
    try {
      const body =
        task.type === "round"
          ? { kind: "round", roundKey: task.round_key, level: task.level }
          : task.type === "mock"
            ? { kind: "final_mock", level: task.level }
            : { kind: "practice", roundKey: task.round_key, level: task.level ?? goal.placed_level };
      const r = await api("/sessions", { body: { goalId: goal.id, ...body } });
      nav(`/session/${r.session.id}`);
    } catch (e) {
      setErr(e);
    }
  };

  const saveSettings = async () => {
    try {
      await api(`/goals/${goal.id}`, { method: "PATCH", body: { daily_hours: hours, exam_date: exam || null } });
      await refreshGoals();
      await plan.reload();
      setEdit(false);
      toast("Plan rebuilt for your new schedule.");
    } catch (e) {
      setErr(e);
    }
  };

  const DayCard = ({ d }: { d: PlanDay }) => (
    <div className={`day${d.date === today ? " today" : ""} ${d.date < today ? d.status : ""}`}>
      <div className="row between">
        <strong>
          {d.date === today ? `${t("today")} · ` : ""}
          {fmtDate(d.date)}
        </strong>
        <span className="tiny faint">
          Day {d.day_index + 1} · {d.tasks.reduce((s, x) => s + x.minutes, 0)} min
          {d.date < today && d.status !== "done" ? ` · ${d.status}${d.moved ? ` (${d.moved} moved forward)` : ""}` : ""}
        </span>
      </div>
      {d.tasks.map((task) => (
        <div className={`task${task.done ? " done" : ""}`} key={task.id}>
          <input type="checkbox" checked={task.done} onChange={() => toggle(d, task)} aria-label={`Mark "${task.title}" as done`} />
          <div style={{ flex: 1 }}>
            <div className="title">{task.title}</div>
            <div className="tiny faint">
              {TYPE_LABEL[task.type]} · {task.minutes} min
            </div>
          </div>
          {!task.done && (task.type === "practice" || task.type === "round" || task.type === "mock" || task.type === "revision") && d.date <= today && (
            <button className="btn sm" onClick={() => startTask(task)}>
              {t("start")}
            </button>
          )}
        </div>
      ))}
    </div>
  );

  return (
    <div className="stack lg">
      <div className="page-head">
        <div>
          <h1>{t("plan")}</h1>
          <p className="muted">
            {plan.data.dailyMinutes / 60} h/day · {upcoming.length} days left{plan.data.examDate ? ` · exam on ${fmtDate(plan.data.examDate)}` : ""} · {done}/{total} tasks done
          </p>
        </div>
        <button className="btn" onClick={() => setEdit(!edit)}>
          Change schedule
        </button>
      </div>
      <ErrorBox error={err} />
      {edit && (
        <div className="card stack">
          <div className="grid cols-2">
            <Field label="Hours per day">
              <select value={hours} onChange={(e) => setHours(Number(e.target.value))}>
                {[1, 2, 3, 4, 5, 6].map((h) => (
                  <option key={h} value={h}>
                    {h} hour{h > 1 ? "s" : ""}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Exam / interview date">
              <input type="date" min={today} value={exam} onChange={(e) => setExam(e.target.value)} />
            </Field>
          </div>
          <div className="row">
            <button className="btn primary" onClick={saveSettings}>
              Rebuild plan
            </button>
            <span className="small faint">Completed work is kept in your progress; the schedule from today is recalculated.</span>
          </div>
        </div>
      )}
      {plan.data.replanned?.changed && <div className="callout warn small">We re-planned after {plan.data.replanned.missedDays} missed day(s): unfinished tasks now start today.</div>}

      <div className="stack">
        {upcoming.slice(0, 14).map((d) => (
          <DayCard d={d} key={d.day_index} />
        ))}
        {upcoming.length > 14 && <p className="small faint">+ {upcoming.length - 14} more days planned.</p>}
      </div>
      {past.length > 0 && (
        <div>
          <button className="btn ghost sm" onClick={() => setShowPast(!showPast)}>
            {showPast ? "Hide" : "Show"} past days ({past.length})
          </button>
          {showPast && (
            <div className="stack" style={{ marginTop: 10 }}>
              {past
                .slice()
                .reverse()
                .map((d) => (
                  <DayCard d={d} key={d.day_index} />
                ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
