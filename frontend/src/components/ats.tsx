"use client";

import { Download } from "lucide-react";
import { Badge, Button, Notice } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate } from "@/lib/format";

const ROWS: [string, string][] = [["overall", "Overall"], ["keywords", "Keywords"], ["skills", "Skills"], ["experience", "Experience"], ["education", "Education"], ["formatting", "Formatting"]];

export function AtsDisclaimer({ text }: { text?: string }) {
  return <p className="text-xs text-ink-3">{text ?? "ATS scores are estimates based on common screening practices; they cannot guarantee the result of any employer's proprietary ATS."}</p>;
}

/** Before/after ATS estimate with the keyword evidence. Unsupported keywords are listed, never added. */
export function AtsReport({ a, disclaimer }: { a: any; disclaimer?: string }) {
  const before = a.before || {};
  const after = a.after && Object.keys(a.after).length ? a.after : null;
  const kr = a.keyword_report || {};
  const matched = kr.matched_after ?? kr.matched ?? before.matched_keywords ?? [];
  const unsupported = kr.missing_unsupported ?? [];
  const missing = (kr.missing_supported_after ?? kr.missing ?? before.missing_keywords ?? []).filter((x: string) => !unsupported.includes(x));
  return (
    <div className="space-y-4">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-xs text-ink-3"><th className="py-1 text-left font-normal">Estimate</th><th className="py-1 text-right font-normal">Current</th>{after && <th className="py-1 text-right font-normal">Tailored</th>}</tr>
        </thead>
        <tbody>
          {ROWS.filter(([k]) => before[k] != null).map(([k, label]) => (
            <tr key={k} className={k === "overall" ? "border-b border-line font-semibold text-ink" : "text-ink-2"}>
              <td className="py-1">{label}</td>
              <td className="num py-1 text-right">{Math.round(before[k])}</td>
              {after && <td className={`num py-1 text-right ${after[k] > before[k] ? "text-ok" : ""}`}>{Math.round(after[k])}</td>}
            </tr>
          ))}
        </tbody>
      </table>
      <div>
        <div className="mb-1 text-xs font-medium text-ink-2">Keywords your resume covers</div>
        <div className="flex flex-wrap gap-1">{matched.length ? matched.map((k: string) => <Badge key={k} tone="ok">{k}</Badge>) : <span className="text-xs text-ink-3">—</span>}</div>
      </div>
      {missing.length > 0 && (
        <div>
          <div className="mb-1 text-xs font-medium text-ink-2">Missing, but you could add them truthfully</div>
          <div className="flex flex-wrap gap-1">{missing.map((k: string) => <Badge key={k} tone="warn">{k}</Badge>)}</div>
        </div>
      )}
      {unsupported.length > 0 && (
        <div>
          <div className="mb-1 text-xs font-medium text-ink-2">Not added — your resume doesn&apos;t show these</div>
          <div className="flex flex-wrap gap-1">{unsupported.map((k: string) => <Badge key={k} tone="bad">{k}</Badge>)}</div>
          <p className="mt-1 text-xs text-ink-3">We never add skills you can&apos;t substantiate. If you genuinely have one, add evidence (a project or role) to your resume, or add it to your profile yourself.</p>
        </div>
      )}
      {before.formatting_issues?.length > 0 && (
        <div>
          <div className="mb-1 text-xs font-medium text-ink-2">Formatting notes</div>
          <ul className="list-disc space-y-0.5 pl-4 text-xs text-ink-3">{before.formatting_issues.map((x: string | { check?: string; message: string }, i: number) => <li key={i}>{typeof x === "string" ? x : x.message}</li>)}</ul>
        </div>
      )}
      {a.suggestions?.length > 0 && (
        <div>
          <div className="mb-1 text-xs font-medium text-ink-2">Suggestions</div>
          <ul className="list-disc space-y-0.5 pl-4 text-xs text-ink-2">{a.suggestions.map((x: string, i: number) => <li key={i}>{x}</li>)}</ul>
        </div>
      )}
      <AtsDisclaimer text={disclaimer} />
    </div>
  );
}

export function VersionDownloads({ v }: { v: any }) {
  const dl = (fmt: "pdf" | "docx") => api.download(`/student/versions/${v.id}/download`, { fmt }, `resume.${fmt}`);
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line py-2 last:border-0">
      <div className="min-w-0">
        <div className="truncate text-sm font-medium text-ink">{v.title} <span className="num text-ink-3">v{v.version_no}</span></div>
        <div className="text-xs text-ink-3">
          {fmtDate(v.created_at, true)} · ATS estimate <span className="num">{Math.round(v.ats_before ?? 0)}</span> → <span className="num">{Math.round(v.ats_after ?? 0)}</span>
        </div>
      </div>
      <div className="flex gap-1">
        <Button size="sm" icon={<Download className="size-3.5" />} onClick={() => dl("pdf")}>PDF</Button>
        <Button size="sm" icon={<Download className="size-3.5" />} onClick={() => dl("docx")}>DOCX</Button>
      </div>
    </div>
  );
}

export function ChangeLog({ changes }: { changes?: string[] }) {
  if (!changes?.length) return null;
  return (
    <Notice tone="info" title="What the ATS agent changed">
      <ul className="mt-1 list-disc space-y-0.5 pl-4 text-xs">{changes.map((c, i) => <li key={i}>{c}</li>)}</ul>
    </Notice>
  );
}
