import { Fragment, type ReactNode } from "react";

/**
 * The small markdown subset lessons and pattern guides are written in: paragraphs, "- " bullets, "1. " lists,
 * "### " headings, ``` fenced code, **bold** and `code`. Builds React elements only — never raw HTML.
 */
export function Markdown({ text, className }: { text: string; className?: string }) {
  const blocks: ReactNode[] = [];
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  let i = 0;
  let key = 0;
  while (i < lines.length) {
    const line = lines[i];
    const fence = line.match(/^\s*```(\w*)\s*$/);
    if (fence) {
      const code: string[] = [];
      i++;
      while (i < lines.length && !/^\s*```\s*$/.test(lines[i])) code.push(lines[i++]);
      i++;
      blocks.push(
        <pre key={key++} className="md-code" data-lang={fence[1] || undefined}>
          <code>{code.join("\n")}</code>
        </pre>,
      );
      continue;
    }
    if (!line.trim()) {
      i++;
      continue;
    }
    const h = line.match(/^#{2,4}\s+(.*)$/);
    if (h) {
      blocks.push(<h4 key={key++}>{inline(h[1])}</h4>);
      i++;
      continue;
    }
    if (/^\s*[-*]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) items.push(lines[i++].replace(/^\s*[-*]\s+/, ""));
      blocks.push(
        <ul key={key++}>
          {items.map((it, j) => (
            <li key={j}>{inline(it)}</li>
          ))}
        </ul>,
      );
      continue;
    }
    if (/^\s*\d+[.)]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*\d+[.)]\s+/.test(lines[i])) items.push(lines[i++].replace(/^\s*\d+[.)]\s+/, ""));
      blocks.push(
        <ol key={key++}>
          {items.map((it, j) => (
            <li key={j}>{inline(it)}</li>
          ))}
        </ol>,
      );
      continue;
    }
    const para: string[] = [];
    while (i < lines.length && lines[i].trim() && !/^\s*(```|[-*]\s+|\d+[.)]\s+|#{2,4}\s)/.test(lines[i])) para.push(lines[i++]);
    blocks.push(<p key={key++}>{inline(para.join(" "))}</p>);
  }
  return <div className={`md ${className ?? ""}`}>{blocks}</div>;
}

/** `code` and **bold**, nothing else. */
export function inline(s: string): ReactNode {
  return s.split(/(`[^`\n]+`)/g).map((part, i) => {
    if (part.length > 2 && part.startsWith("`") && part.endsWith("`")) return <code key={i}>{part.slice(1, -1)}</code>;
    return (
      <Fragment key={i}>
        {part.split(/(\*\*[^*]+\*\*)/g).map((b, j) => (b.length > 4 && b.startsWith("**") && b.endsWith("**") ? <strong key={j}>{b.slice(2, -2)}</strong> : <Fragment key={j}>{b}</Fragment>))}
      </Fragment>
    );
  });
}
