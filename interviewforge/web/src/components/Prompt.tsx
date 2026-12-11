import { Fragment } from "react";

/** Render question text with ```code fences``` and `inline code` — tiny markdown subset, no dependency. */
export function Rich({ text, className }: { text: string; className?: string }) {
  const parts = text.split(/```(?:[a-z]*)\n?([\s\S]*?)```/g);
  return (
    <div className={className} style={{ whiteSpace: "pre-wrap" }}>
      {parts.map((p, i) =>
        i % 2 === 1 ? (
          <pre key={i}>
            <code>{p.replace(/\n$/, "")}</code>
          </pre>
        ) : (
          <Fragment key={i}>{inline(p)}</Fragment>
        ),
      )}
    </div>
  );
}

function inline(s: string) {
  return s.split(/(`[^`\n]+`)/g).map((x, i) => (x.startsWith("`") && x.endsWith("`") && x.length > 2 ? <code key={i}>{x.slice(1, -1)}</code> : <Fragment key={i}>{x}</Fragment>));
}
