"use client";

import { Copy, PlugZap, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Badge, Button, EmptyState, Notice, Panel, Query, Table, Td, Th } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

/** "paired" | "installed" | null — set on <html data-tp-extension> by the extension's content script. */
export function useExtensionPresence() {
  const [state, setState] = useState<string | null>(null);
  useEffect(() => {
    const read = () => setState(document.documentElement.dataset.tpExtension ?? null);
    read();
    const t = setInterval(read, 1500);
    return () => clearInterval(t);
  }, []);
  return state;
}

export function ExtensionSettings() {
  const conns = useApi<any[]>("/extension/connections");
  const presence = useExtensionPresence();
  const [code, setCode] = useState<{ code: string; until: number } | null>(null);
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!code) return;
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [code]);
  const create = useAction(() => api.post<{ code: string; expires_in: number }>("/extension/pairing-code"), {
    onSuccess: (r: any) => { setCode({ code: r.code, until: Date.now() + r.expires_in * 1000 }); setNow(Date.now()); },
  });
  const revoke = useAction((id: string) => api.del(`/extension/connections/${id}`), { invalidate: ["/extension/connections"], success: "Disconnected." });
  const [origin, setOrigin] = useState("");
  useEffect(() => setOrigin(window.location.origin), []);
  const left = code ? Math.max(0, Math.round((code.until - now) / 1000)) : 0;

  return (
    <div className="space-y-6">
      <Panel title="TalentPilot Apply Assistant" description="A Chrome extension that fills employer application forms with the answers you approved here.">
        <div className="space-y-3 text-sm text-ink-2">
          <ol className="list-decimal space-y-1 pl-5">
            <li>Approve an application in TalentPilot. The agent reads the employer&apos;s real form and prepares answers; questions only you can answer are left for you.</li>
            <li>Click <b>Open &amp; autofill</b> on the application. The extension opens the employer&apos;s page, fills the fields and attaches your tailored resume.</li>
            <li>Check every field, complete any CAPTCHA and click <b>Submit</b> yourself. When the employer&apos;s confirmation page loads, the application is marked as applied.</li>
          </ol>
          <p className="text-xs text-ink-3">The extension never clicks Submit and never answers voluntary or legal questions (work authorisation, sponsorship, salary, demographics). It works on Greenhouse and Lever forms, and fills basic contact fields elsewhere.</p>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs text-ink-3">In this browser:</span>
            {presence === "paired" ? <Badge tone="ok">Installed and connected</Badge> : presence === "installed" ? <Badge tone="warn">Installed, not connected</Badge> : <Badge>Not detected</Badge>}
          </div>
        </div>
      </Panel>

      <Panel title="Connect the extension" description="Pairing codes work once and expire after 10 minutes.">
        {code && left > 0 ? (
          <div className="flex flex-wrap items-center gap-3">
            <span className="num rounded-md border border-line bg-surface-2 px-3 py-1.5 text-lg tracking-widest text-ink" aria-label="Pairing code">{code.code}</span>
            <Button size="sm" icon={<Copy className="size-4" />} onClick={() => navigator.clipboard.writeText(code.code).then(() => toast.success("Copied."))}>Copy</Button>
            <span className="num text-xs text-ink-3">expires in {Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}</span>
          </div>
        ) : (
          <Button variant="primary" icon={<PlugZap className="size-4" />} loading={create.isPending} onClick={() => create.mutate(undefined)}>Create pairing code</Button>
        )}
        <p className="mt-3 text-xs text-ink-3">Click the extension&apos;s icon in Chrome, enter this TalentPilot address{origin ? ` (${origin})` : ""} and the code.</p>
        {presence === null && (
          <div className="mt-3">
            <Notice tone="info" title="Installing the extension (developer build)">
              Open <span className="num">chrome://extensions</span>, turn on <b>Developer mode</b>, click <b>Load unpacked</b> and choose the <span className="num">extension/</span> folder of the TalentPilot repository.
            </Notice>
          </div>
        )}
      </Panel>

      <Panel title="Connected browsers" flush>
        <Query q={conns} empty={(d) => !d.length && <EmptyState title="No connected browsers" />}>
          {(d) => (
            <Table>
              <thead><tr><Th>Name</Th><Th>Connected</Th><Th>Last used</Th><Th>Expires</Th><Th /></tr></thead>
              <tbody>{d.map((x) => (
                <tr key={x.id}>
                  <Td>{x.label}</Td>
                  <Td className="text-ink-3">{fmtDate(x.created_at)}</Td>
                  <Td className="text-ink-3">{x.last_used_at ? timeAgo(x.last_used_at) : "never"}</Td>
                  <Td className="text-ink-3">{x.expired ? <Badge tone="warn">Expired</Badge> : fmtDate(x.expires_at)}</Td>
                  <Td className="text-right"><Button size="sm" variant="ghost" icon={<Trash2 className="size-4" />} loading={revoke.isPending} onClick={() => revoke.mutate(x.id)}>Disconnect</Button></Td>
                </tr>
              ))}</tbody>
            </Table>
          )}
        </Query>
      </Panel>
    </div>
  );
}
