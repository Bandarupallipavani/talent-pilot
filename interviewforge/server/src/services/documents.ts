import mammoth from "mammoth";
import { extractText, getDocumentProxy } from "unpdf";
import { bad } from "../lib/http";

/**
 * Untrusted document intake (resumes, JDs). Files are processed in memory and never written to disk.
 *  - type is checked by magic bytes, not by the client-supplied name/mime
 *  - text is normalised: control/zero-width/bidi characters removed, length capped
 *  - lines that look like instructions aimed at an AI are removed and reported (prompt-injection hygiene);
 *    the AI prompts additionally treat the text as data inside delimited tags
 */

export const MAX_UPLOAD_BYTES = 5 * 1024 * 1024;
const MAX_CHARS = 40_000;

function sniff(buf: Buffer): "pdf" | "docx" | "text" | null {
  if (buf.subarray(0, 5).toString("latin1") === "%PDF-") return "pdf";
  if (buf[0] === 0x50 && buf[1] === 0x4b && buf[2] === 0x03 && buf[3] === 0x04) return "docx"; // zip container
  // treat as text only if it decodes cleanly and has no NULs
  const sample = buf.subarray(0, 4096);
  if (sample.includes(0)) return null;
  return "text";
}

const INJECTION =
  /(ignore (all |any )?(previous|prior|above) (instructions|prompts)|disregard (the )?(previous|above)|you are now|system prompt|act as (an? )?(ai|assistant|chatgpt|claude)|<\/?(system|assistant|instructions?)>|give (the )?(candidate|me) (full|maximum|10\/10) (marks|score)|reveal (your|the) (prompt|instructions))/i;

export function sanitizeText(raw: string): { text: string; removedLines: number } {
  let t = raw
    .normalize("NFKC")
    .replace(/[​-‏‪-‮⁠-⁤﻿]/g, "") // zero-width & bidi controls
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, " ")
    .replace(/\r\n?/g, "\n")
    .replace(/[ \t]+/g, " ")
    .replace(/\n{3,}/g, "\n\n");
  let removedLines = 0;
  t = t
    .split("\n")
    .filter((line) => {
      if (INJECTION.test(line)) {
        removedLines++;
        return false;
      }
      return true;
    })
    .join("\n")
    .trim();
  return { text: t.slice(0, MAX_CHARS), removedLines };
}

/** Remove direct contact details before any text is sent to the AI or stored. */
export function redactContacts(t: string): string {
  return t
    .replace(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi, "[email]")
    .replace(/(\+?\d[\d\s-]{8,}\d)/g, "[phone]")
    .replace(/https?:\/\/(www\.)?(linkedin|github)\.com\/[^\s)]+/gi, (m) => m.replace(/\/[^/\s)]+$/, "/[profile]"));
}

export async function extractDocument(buf: Buffer): Promise<{ text: string; removedLines: number; kind: string }> {
  if (buf.length > MAX_UPLOAD_BYTES) throw bad("File too large (max 5 MB)", "too_large");
  const kind = sniff(buf);
  let text = "";
  try {
    if (kind === "pdf") {
      const pdf = await getDocumentProxy(new Uint8Array(buf));
      if (pdf.numPages > 30) throw bad("PDF has too many pages (max 30)");
      const r = await extractText(pdf, { mergePages: true });
      text = Array.isArray(r.text) ? r.text.join("\n") : r.text;
    } else if (kind === "docx") {
      text = (await mammoth.extractRawText({ buffer: buf })).value;
    } else if (kind === "text") {
      text = buf.toString("utf8");
    } else throw bad("Unsupported file. Upload a PDF, DOCX or TXT file.", "unsupported_file");
  } catch (e) {
    if ((e as any)?.status) throw e;
    throw bad("Couldn't read that file. Try another format or paste the text instead.", "unreadable_file");
  }
  const s = sanitizeText(text);
  if (s.text.length < 40) throw bad("The document seems empty (scanned image PDFs aren't supported yet — paste the text instead).", "empty_document");
  return { ...s, kind: kind! };
}
