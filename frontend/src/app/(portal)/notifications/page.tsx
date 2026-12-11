"use client";

import { CheckCheck } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, EmptyState, PageHeader, Pagination, Panel, Query, Tabs } from "@/components/ui";
import { api, type Paged } from "@/lib/api";
import { fmtDate, humanize, timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

export default function NotificationsPage() {
  const router = useRouter();
  const [tab, setTab] = useState<"all" | "unread">("all");
  const [page, setPage] = useState(1);
  const q = useApi<Paged<any>>("/notifications", { page, size: 30, unread_only: tab === "unread" || undefined });
  const inv = ["/notifications", "/notifications/unread-count"];
  const readAll = useAction(() => api.post("/notifications/read-all"), { invalidate: inv, success: "All marked as read." });
  const toggle = useAction((n: any) => api.post(`/notifications/${n.id}/${n.read_at ? "unread" : "read"}`), { invalidate: inv });

  return (
    <>
      <PageHeader title="Notifications" description="Everything the agents told you about, newest first." actions={<Button icon={<CheckCheck className="size-4" />} loading={readAll.isPending} onClick={() => readAll.mutate()}>Mark all read</Button>} />
      <Tabs value={tab} onChange={(t) => { setTab(t); setPage(1); }} tabs={[{ id: "all", label: "All" }, { id: "unread", label: "Unread" }]} />
      <Panel flush>
        <Query q={q} empty={(d) => !d.items.length && <EmptyState title={tab === "unread" ? "You're all caught up" : "No notifications yet"} />}>
          {(d) => (
            <>
              <ul className="divide-y divide-line">
                {d.items.map((n) => (
                  <li key={n.id} className={`flex items-start gap-3 px-4 py-3 ${n.read_at ? "" : "bg-accent-soft/30"}`}>
                    <span className={`mt-1.5 size-2 shrink-0 rounded-full ${n.read_at ? "bg-transparent" : n.priority === "high" ? "bg-warn" : "bg-accent"}`} aria-hidden />
                    <button
                      type="button"
                      className="min-w-0 flex-1 text-left"
                      onClick={() => {
                        if (!n.read_at) toggle.mutate(n);
                        if (n.data?.link) router.push(n.data.link);
                      }}
                    >
                      <div className="flex flex-wrap items-baseline gap-x-2">
                        <span className={`text-sm ${n.read_at ? "text-ink-2" : "font-medium text-ink"}`}>{n.title}</span>
                        <span className="text-xs text-ink-3">{humanize(n.kind)}</span>
                      </div>
                      {n.body && <p className="mt-0.5 line-clamp-2 text-sm text-ink-3">{n.body}</p>}
                    </button>
                    <div className="flex shrink-0 flex-col items-end gap-1">
                      <span className="text-xs text-ink-3" title={fmtDate(n.created_at, true)}>{timeAgo(n.created_at)}</span>
                      <button type="button" className="text-xs text-ink-3 hover:text-ink" onClick={() => toggle.mutate(n)}>{n.read_at ? "Mark unread" : "Mark read"}</button>
                    </div>
                  </li>
                ))}
              </ul>
              <div className="border-t border-line"><Pagination page={d.page} pages={d.pages} total={d.total} onPage={setPage} /></div>
            </>
          )}
        </Query>
      </Panel>
    </>
  );
}
