import { parse as parseCsv } from "csv-parse/sync";
import ExcelJS from "exceljs";
import { QuestionInputSchema, type QuestionInput } from "./schema";

/**
 * Bulk import for admins: CSV, XLSX or JSON. Flat files use one row per question:
 *   round_key, topic, subtopic, difficulty, qtype, prompt, option_a..option_d (or options), correct_answer,
 *   concept, why, edge_cases, brute_force, optimal, complexity, common_mistakes, follow_ups, phrasing_tip,
 *   key_points, companies, year_asked, role_key, external_id, code_spec (JSON)
 * List cells use "|" as separator. correct_answer for MCQ may be an index (0-3) or a letter (A-D).
 */

export interface ImportRowError {
  row: number;
  errors: string[];
}

const LEVEL_WORDS: Record<string, number> = { basic: 1, easy: 1, intermediate: 2, medium: 2, advanced: 3, hard: 3, company: 4, "company-level": 4, expert: 4 };
const list = (v: unknown): string[] =>
  Array.isArray(v)
    ? v.map(String)
    : String(v ?? "")
        .split("|")
        .map((s) => s.trim())
        .filter(Boolean);

function cell(v: unknown): string {
  if (v == null) return "";
  if (typeof v === "object" && v !== null) {
    const o = v as any;
    if ("richText" in o) return o.richText.map((t: any) => t.text).join("");
    if ("text" in o) return String(o.text);
    if ("result" in o) return String(o.result);
  }
  return String(v).trim();
}

export function normalizeRow(raw: Record<string, unknown>): Record<string, unknown> {
  const r: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(raw)) r[k.trim().toLowerCase().replace(/\s+/g, "_")] = typeof v === "string" ? v.trim() : v;

  const qtype = String(r.qtype ?? r.type ?? "").toLowerCase();
  let options: string[] | null = null;
  if (Array.isArray(r.options)) options = r.options.map(String);
  else if (typeof r.options === "string" && r.options) {
    try {
      options = JSON.parse(r.options);
    } catch {
      options = list(r.options);
    }
  } else {
    const letters = ["a", "b", "c", "d", "e", "f"].map((l) => r[`option_${l}`]).filter((x) => x !== undefined && x !== "");
    if (letters.length) options = letters.map(String);
  }

  let correct = String(r.correct_answer ?? r.answer ?? "").trim();
  if (qtype === "mcq" && /^[A-Fa-f]$/.test(correct)) correct = String(correct.toUpperCase().charCodeAt(0) - 65);
  if (qtype === "mcq" && options && !/^\d+$/.test(correct)) {
    const i = options.findIndex((o) => o.trim().toLowerCase() === correct.toLowerCase());
    if (i >= 0) correct = String(i);
  }

  const diffRaw = String(r.difficulty ?? "").toLowerCase();
  const difficulty = LEVEL_WORDS[diffRaw] ?? Number(diffRaw);

  let code_spec: unknown = r.code_spec;
  if (typeof code_spec === "string") {
    try {
      code_spec = code_spec ? JSON.parse(code_spec) : null;
    } catch {
      code_spec = "__invalid_json__";
    }
  }

  const explanation =
    typeof r.explanation === "object" && r.explanation
      ? r.explanation
      : {
          concept: String(r.concept ?? r.explanation ?? ""),
          why: String(r.why ?? ""),
          edge_cases: list(r.edge_cases),
          brute_force: String(r.brute_force ?? ""),
          optimal: String(r.optimal ?? ""),
          complexity: String(r.complexity ?? ""),
        };

  return {
    external_id: r.external_id ? String(r.external_id) : undefined,
    role_key: r.role_key ? String(r.role_key) : "any",
    round_key: String(r.round_key ?? r.round ?? ""),
    topic: String(r.topic ?? ""),
    subtopic: String(r.subtopic ?? ""),
    difficulty,
    qtype,
    companies: list(r.companies ?? r.company),
    year_asked: r.year_asked ? Number(r.year_asked) : null,
    prompt: String(r.prompt ?? r.question ?? ""),
    options,
    correct_answer: correct,
    explanation,
    common_mistakes: list(r.common_mistakes),
    follow_ups: list(r.follow_ups),
    phrasing_tip: String(r.phrasing_tip ?? ""),
    key_points: list(r.key_points),
    code_spec: code_spec === "" ? null : code_spec,
  };
}

export async function parseUpload(filename: string, buf: Buffer): Promise<Record<string, unknown>[]> {
  const ext = filename.toLowerCase().split(".").pop();
  if (ext === "json") {
    const data = JSON.parse(buf.toString("utf8"));
    return Array.isArray(data) ? data : Array.isArray(data.questions) ? data.questions : [];
  }
  if (ext === "csv") {
    return parseCsv(buf, { columns: true, skip_empty_lines: true, bom: true, relax_column_count: true, trim: true });
  }
  if (ext === "xlsx") {
    const wb = new ExcelJS.Workbook();
    await wb.xlsx.load(buf as any);
    const ws = wb.worksheets[0];
    if (!ws) return [];
    const headers: string[] = [];
    ws.getRow(1).eachCell({ includeEmpty: true }, (c, i) => (headers[i] = cell(c.value)));
    const rows: Record<string, unknown>[] = [];
    ws.eachRow((row, n) => {
      if (n === 1) return;
      const o: Record<string, unknown> = {};
      row.eachCell({ includeEmpty: true }, (c, i) => {
        if (headers[i]) o[headers[i]] = cell(c.value);
      });
      if (Object.values(o).some((v) => v !== "")) rows.push(o);
    });
    return rows;
  }
  throw new Error("Unsupported file type. Upload .csv, .xlsx or .json");
}

export function validateRows(rows: Record<string, unknown>[]): { valid: { row: number; data: QuestionInput }[]; errors: ImportRowError[] } {
  const valid: { row: number; data: QuestionInput }[] = [];
  const errors: ImportRowError[] = [];
  rows.forEach((raw, i) => {
    const r = QuestionInputSchema.safeParse(normalizeRow(raw));
    if (r.success) valid.push({ row: i + 2, data: r.data });
    else errors.push({ row: i + 2, errors: r.error.issues.map((x) => `${x.path.join(".") || "row"}: ${x.message}`) });
  });
  return { valid, errors };
}
