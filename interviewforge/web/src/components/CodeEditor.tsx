import { useMemo, useRef, type KeyboardEvent, type ClipboardEvent } from "react";
import type { RunResult } from "../lib/types";

/**
 * Lightweight code editor (textarea + line numbers): tab/shift-tab indentation, auto-indent on Enter,
 * bracket pairing. Chosen over a full editor bundle to keep the app fast on low-end phones and slow networks.
 */
export function CodeEditor({
  value,
  onChange,
  language,
  onLanguage,
  onRun,
  running,
  blockPaste,
  onPasteBlocked,
}: {
  value: string;
  onChange: (v: string) => void;
  language: "python" | "javascript";
  onLanguage: (l: "python" | "javascript") => void;
  onRun?: () => void;
  running?: boolean;
  blockPaste?: boolean;
  onPasteBlocked?: () => void;
}) {
  const ref = useRef<HTMLTextAreaElement>(null);
  const lines = useMemo(() => Math.max(14, value.split("\n").length), [value]);
  const indent = language === "python" ? "    " : "  ";

  const apply = (next: string, selStart: number, selEnd = selStart) => {
    onChange(next);
    requestAnimationFrame(() => {
      ref.current?.setSelectionRange(selStart, selEnd);
    });
  };

  const onKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    const el = e.currentTarget;
    const { selectionStart: s, selectionEnd: en, value: v } = el;
    if (e.key === "Tab") {
      e.preventDefault();
      const lineStart = v.lastIndexOf("\n", s - 1) + 1;
      if (e.shiftKey) {
        const lead = v.slice(lineStart).match(/^ {1,4}/)?.[0].length ?? 0;
        if (lead) apply(v.slice(0, lineStart) + v.slice(lineStart + lead), Math.max(lineStart, s - lead));
      } else if (s !== en) {
        const block = v.slice(lineStart, en);
        const indented = block.replace(/^/gm, indent);
        apply(v.slice(0, lineStart) + indented + v.slice(en), s + indent.length, en + (indented.length - block.length));
      } else apply(v.slice(0, s) + indent + v.slice(en), s + indent.length);
    } else if (e.key === "Enter") {
      e.preventDefault();
      const lineStart = v.lastIndexOf("\n", s - 1) + 1;
      const line = v.slice(lineStart, s);
      let lead = line.match(/^\s*/)?.[0] ?? "";
      if (/[:{[(]\s*$/.test(line)) lead += indent;
      const closer = v[s];
      if (/[{[(]\s*$/.test(line) && ["}", "]", ")"].includes(closer)) {
        const base = line.match(/^\s*/)?.[0] ?? "";
        apply(v.slice(0, s) + "\n" + lead + "\n" + base + v.slice(en), s + 1 + lead.length);
      } else apply(v.slice(0, s) + "\n" + lead + v.slice(en), s + 1 + lead.length);
    } else if (["(", "[", "{"].includes(e.key) && s === en) {
      const pair = { "(": ")", "[": "]", "{": "}" }[e.key]!;
      e.preventDefault();
      apply(v.slice(0, s) + e.key + pair + v.slice(en), s + 1);
    } else if ([")", "]", "}"].includes(e.key) && v[s] === e.key && s === en) {
      e.preventDefault();
      apply(v, s + 1);
    }
  };

  const guard = (e: ClipboardEvent) => {
    if (!blockPaste) return;
    e.preventDefault();
    onPasteBlocked?.();
  };

  return (
    <div className="editor">
      <div className="editor-bar">
        <div className="seg" role="group" aria-label="Language">
          {(["python", "javascript"] as const).map((l) => (
            <button key={l} type="button" aria-pressed={language === l} onClick={() => onLanguage(l)}>
              {l === "python" ? "Python 3" : "JavaScript"}
            </button>
          ))}
        </div>
        {onRun && (
          <button type="button" className="btn sm" onClick={onRun} disabled={running}>
            {running ? "Running…" : "▶ Run sample tests"}
          </button>
        )}
      </div>
      <div className="editor-body">
        <div className="gutter" aria-hidden="true">
          {Array.from({ length: lines }, (_, i) => i + 1).join("\n")}
        </div>
        <textarea
          ref={ref}
          value={value}
          spellCheck={false}
          autoCapitalize="off"
          autoCorrect="off"
          aria-label="Code editor"
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={onKey}
          onPaste={guard}
          onDrop={(e) => blockPaste && e.preventDefault()}
          rows={lines}
        />
      </div>
    </div>
  );
}

export function TestResults({ run }: { run: RunResult | null }) {
  if (!run) return null;
  if (run.infraError) return <div className="callout warn small">{run.infraError}</div>;
  if (run.compileError)
    return (
      <div className="callout bad small">
        <strong>{run.timedOut ? "Time limit exceeded" : "Your code didn't run"}</strong>
        <pre style={{ margin: "6px 0 0", background: "transparent", padding: 0 }}>{run.compileError}</pre>
      </div>
    );
  return (
    <div className="tests">
      <div className="small" style={{ fontWeight: 600, marginBottom: 4 }}>
        {run.passed}/{run.total} tests passed
      </div>
      {run.results.map((r) => (
        <div className="t" key={r.index}>
          <span aria-label={r.passed ? "passed" : "failed"} className={`status ${r.passed ? "good" : "bad"}`}>
            {r.passed ? "✓" : "✗"}
          </span>
          <div>
            {r.hidden ? (
              <span className="faint">Hidden test #{r.index + 1}</span>
            ) : (
              <span className="mono small">
                input {JSON.stringify(r.input)} → expected {JSON.stringify(r.expected)}
                {!r.passed && !r.error && <> · got {JSON.stringify(r.actual)}</>}
              </span>
            )}
            {r.error && <div className="mono tiny" style={{ color: "var(--bad)" }}>{r.error}</div>}
          </div>
        </div>
      ))}
      {run.stdout && (
        <details className="section">
          <summary>Your printed output</summary>
          <div>
            <pre>{run.stdout}</pre>
          </div>
        </details>
      )}
    </div>
  );
}
