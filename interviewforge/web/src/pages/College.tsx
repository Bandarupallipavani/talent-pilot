import { useMemo, useState } from "react";
import { api, download } from "../lib/api";
import { ErrorBox, Loading, Meter, useAsync } from "../components/ui";
import { IconDownload } from "../components/icons";
import { readinessStatus } from "./Dashboard";

const LEVELS = ["—", "Basic", "Intermediate", "Advanced", "Company"];

export default function College() {
  const [batch, setBatch] = useState("");
  const [sort, setSort] = useState<"readiness" | "name" | "active">("readiness");
  const d = useAsync(() => api(`/college/overview${batch ? `?batch=${encodeURIComponent(batch)}` : ""}`), [batch]);
  const rows = useMemo(() => {
    const s = [...(d.data?.students ?? [])];
    if (sort === "readiness") s.sort((a, b) => (b.readiness ?? -1) - (a.readiness ?? -1));
    if (sort === "name") s.sort((a, b) => a.name.localeCompare(b.name));
    if (sort === "active") s.sort((a, b) => Date.parse(b.last_active_at) - Date.parse(a.last_active_at));
    return s;
  }, [d.data, sort]);
  if (d.loading && !d.data) return <Loading />;
  if (d.error) return <ErrorBox error={d.error} retry={d.reload} />;
  const { college, summary, batches } = d.data;
  return (
    <div className="stack lg">
      <div className="page-head">
        <div>
          <h1>{college?.name}</h1>
          <p className="muted">
            Students join with code <span className="mono chip">{college?.join_code}</span> in their Settings.
          </p>
        </div>
        <button className="btn" onClick={() => download(`/college/export.csv${batch ? `?batch=${encodeURIComponent(batch)}` : ""}`, "batch-progress.csv")}>
          <IconDownload /> Export CSV
        </button>
      </div>
      <div className="grid cols-4">
        <div className="card stat">
          <span className="label">Students</span>
          <span className="value">{summary.students}</span>
        </div>
        <div className="card stat">
          <span className="label">Onboarded</span>
          <span className="value">{summary.onboarded}</span>
        </div>
        <div className="card stat">
          <span className="label">Active this week</span>
          <span className="value">{summary.active_7d}</span>
        </div>
        <div className="card stat">
          <span className="label">Average readiness</span>
          <span className="value">
            {summary.avg_readiness}
            <small>%</small>
          </span>
        </div>
      </div>
      <div className="card">
        <div className="row between" style={{ marginBottom: 10 }}>
          <div className="row">
            <select value={batch} onChange={(e) => setBatch(e.target.value)} style={{ width: "auto" }} aria-label="Batch">
              <option value="">All batches</option>
              {batches.map((b: string) => (
                <option key={b} value={b}>
                  {b}
                </option>
              ))}
            </select>
            <div className="seg" role="group" aria-label="Sort">
              {(["readiness", "active", "name"] as const).map((s) => (
                <button key={s} aria-pressed={sort === s} onClick={() => setSort(s)}>
                  {s === "readiness" ? "Readiness" : s === "active" ? "Last active" : "Name"}
                </button>
              ))}
            </div>
          </div>
          <span className="small faint">{rows.length} students</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Student</th>
                <th>Batch</th>
                <th>Target</th>
                <th>Level</th>
                <th>Readiness</th>
                <th className="num">Rounds passed</th>
                <th className="num">Study (7d)</th>
                <th>Last active</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((s: any) => (
                <tr key={s.id}>
                  <td>
                    {s.name || "—"}
                    <div className="tiny faint">{s.email}</div>
                  </td>
                  <td className="small">{s.batch ?? "—"}</td>
                  <td className="small">{s.company_name || s.company_type || "Not onboarded"}</td>
                  <td className="small">{LEVELS[s.placed_level ?? 0]}</td>
                  <td style={{ minWidth: 150 }}>
                    {s.goal_id ? (
                      <div className="stack" style={{ gap: 4 }}>
                        <div className="row" style={{ gap: 6, flexWrap: "nowrap" }}>
                          <div style={{ flex: 1 }}>
                            <Meter value={s.readiness ?? 0} label="Readiness" />
                          </div>
                          <span className="mono small">{s.readiness ?? 0}%</span>
                        </div>
                        {readinessStatus(s.readiness ?? 0)}
                      </div>
                    ) : (
                      <span className="faint small">—</span>
                    )}
                  </td>
                  <td className="num mono">{s.rounds_passed ?? 0}</td>
                  <td className="num mono">{Math.round((s.week_seconds ?? 0) / 60)} min</td>
                  <td className="small">{new Date(s.last_active_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
