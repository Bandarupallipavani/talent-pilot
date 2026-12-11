"use client";

import { Building2, Clock, MapPin } from "lucide-react";
import Link from "next/link";
import { Badge, ScoreMeter, StatusBadge } from "@/components/ui";
import { humanize, timeAgo } from "@/lib/format";

export function JobMeta({ job }: { job: any }) {
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-3">
      <span className="flex items-center gap-1"><Building2 className="size-3.5" aria-hidden />{job.company_name || "—"}</span>
      {job.location && <span className="flex items-center gap-1"><MapPin className="size-3.5" aria-hidden />{job.location}</span>}
      {job.work_mode && <span>{humanize(job.work_mode)}</span>}
      {job.employment_type && <span>{humanize(job.employment_type)}</span>}
      <span className="flex items-center gap-1"><Clock className="size-3.5" aria-hidden />{timeAgo(job.posted_at || job.first_seen_at)}</span>
    </div>
  );
}

export const REC_LABEL: Record<string, string> = {
  strong_match: "Strong match", good_match: "Good match", stretch: "Stretch", not_suitable: "Not a fit",
};

/** One row in a list of matched jobs: title + meta, the score with its parts, and what's missing. */
export function MatchRow({ m, href }: { m: any; href?: string }) {
  const j = m.job;
  return (
    <li className="grid gap-3 border-b border-line px-4 py-3 last:border-0 hover:bg-surface-2/50 md:grid-cols-[1fr_15rem]">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <Link href={href ?? `/student/jobs/${j.id}`} className="font-medium text-ink hover:text-accent hover:underline">{j.title}</Link>
          <StatusBadge status={m.recommendation} label={REC_LABEL[m.recommendation]} />
          {!m.eligible && <Badge tone="bad">Mandatory gap</Badge>}
          {m.status === "saved" && <Badge tone="accent">Saved</Badge>}
        </div>
        <div className="mt-1"><JobMeta job={j} /></div>
        {(m.mandatory_gaps?.length > 0 || m.missing_required?.length > 0) && (
          <p className="mt-1.5 line-clamp-2 text-xs text-ink-3">
            {m.mandatory_gaps?.[0] ?? `Missing: ${m.missing_required.slice(0, 5).join(", ")}`}
          </p>
        )}
      </div>
      <ScoreMeter m={m} compact />
    </li>
  );
}
