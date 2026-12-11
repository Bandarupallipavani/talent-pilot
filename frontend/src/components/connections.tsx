"use client";

import Link from "next/link";
import { Badge, Button, Panel, Query } from "@/components/ui";
import { api } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

/** Settings → Connected accounts: what is linked, what it's used for, and a way to remove it. */
export function ConnectedAccounts() {
  const q = useApi<any>("/connections");
  const off = useAction((p: string) => api.del(`/connections/${p}`), { invalidate: ["/connections", "/learning"], success: "Disconnected. The stored token and any data read from it were deleted." });
  const rows = [
    { key: "linkedin", name: "LinkedIn", use: "Confirms your LinkedIn identity on the Referrals page. LinkedIn doesn't let apps read connections or send messages.", page: "/student/referrals" },
    { key: "github", name: "GitHub", use: "Read-only access to your public repositories, used to tailor the Learning page. Never added to your resume.", page: "/student/learning" },
  ];
  return (
    <Panel title="Connected accounts" description="Each one is optional and can be removed at any time.">
      <Query q={q}>
        {(d) => (
          <ul className="divide-y divide-line">
            {rows.map((r) => {
              const a = d[r.key]?.account;
              return (
                <li key={r.key} className="flex flex-wrap items-center gap-3 py-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 font-medium text-ink">{r.name}
                      {a ? <Badge tone={a.verified ? "ok" : "warn"}>{a.verified ? "Connected" : "Linked by username (unverified)"}</Badge> : <Badge>Not connected</Badge>}
                      {!d[r.key]?.configured && !a && <span className="text-xs font-normal text-ink-3">Sign-in not configured on this server</span>}
                    </div>
                    <p className="text-sm text-ink-3">{r.use}</p>
                    {a && <p className="text-xs text-ink-3">{a.display_name || a.username}{a.connected_at ? ` · since ${timeAgo(a.connected_at)}` : ""}</p>}
                  </div>
                  {a ? <Button size="sm" variant="ghost" loading={off.isPending && off.variables === r.key} onClick={() => off.mutate(r.key)}>Disconnect</Button>
                    : <Link href={r.page}><Button size="sm">Set up</Button></Link>}
                </li>
              );
            })}
          </ul>
        )}
      </Query>
    </Panel>
  );
}
