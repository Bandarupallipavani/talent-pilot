import PDFDocument from "pdfkit";
import type { Response } from "express";
import { ROUNDS, type RoundKey } from "../domain/catalog";
import type { dashboard } from "./dashboard";

/** Muted, mostly-monochrome progress report: grey headers, light banding, status as text (not coloured fills). */
const INK = "#1f1f1d";
const MUTED = "#6b6a65";
const RULE = "#d9d8d3";
const BAND = "#f4f4f1";
const ACCENT = "#2f5f8f";

export function renderProgressPdf(res: Response, data: Awaited<ReturnType<typeof dashboard>>, who: { name: string; goal: string }) {
  const doc = new PDFDocument({ size: "A4", margin: 48, info: { Title: "InterviewForge progress report", Author: "InterviewForge" } });
  res.setHeader("Content-Type", "application/pdf");
  res.setHeader("Content-Disposition", `attachment; filename="interviewforge-progress-${new Date().toISOString().slice(0, 10)}.pdf"`);
  doc.pipe(res);
  const W = doc.page.width - 96;

  const h2 = (t: string) => {
    if (doc.y > doc.page.height - 140) doc.addPage();
    doc.moveDown(0.8).fillColor(INK).font("Helvetica-Bold").fontSize(12).text(t);
    doc.moveTo(48, doc.y + 2).lineTo(48 + W, doc.y + 2).strokeColor(RULE).lineWidth(0.7).stroke();
    doc.moveDown(0.5);
  };
  const table = (cols: { label: string; w: number; align?: "left" | "right" }[], rows: string[][]) => {
    const rowH = 18;
    let y = doc.y;
    const drawRow = (cells: string[], header: boolean, band: boolean) => {
      if (y > doc.page.height - 70) {
        doc.addPage();
        y = 48;
      }
      if (header) doc.rect(48, y, W, rowH).fill("#ebebe7");
      else if (band) doc.rect(48, y, W, rowH).fill(BAND);
      let x = 48;
      cells.forEach((c, i) => {
        doc.fillColor(header ? INK : i === 0 ? INK : MUTED).font(header ? "Helvetica-Bold" : "Helvetica").fontSize(9);
        doc.text(c, x + 6, y + 5, { width: cols[i].w - 12, align: cols[i].align ?? "left", lineBreak: false, ellipsis: true });
        x += cols[i].w;
      });
      y += rowH;
    };
    drawRow(cols.map((c) => c.label), true, false);
    rows.forEach((r, i) => drawRow(r, false, i % 2 === 1));
    doc.y = y + 4;
    doc.x = 48;
  };

  doc.fillColor(ACCENT).font("Helvetica-Bold").fontSize(18).text("InterviewForge — Progress report");
  doc.fillColor(MUTED).font("Helvetica").fontSize(10).text(`${who.name || "Student"} · ${who.goal} · generated ${new Date().toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}`);
  doc.moveDown(0.6);

  const t = data.target_readiness;
  doc.fillColor(INK).fontSize(11).font("Helvetica")
    .text(`Placement level: ${data.placed_label ?? "not yet placed"}   ·   Readiness for target (${t?.label ?? "-"}): ${t?.score ?? 0}%   ·   Streak: ${data.study.streak.current} days (best ${data.study.streak.longest})`);
  if (data.jd_readiness) doc.text(`JD readiness — ${data.jd_readiness.company}: ${data.jd_readiness.score}%`);

  h2("Readiness by company type");
  table(
    [{ label: "Company type", w: W * 0.5 }, { label: "Readiness", w: W * 0.25, align: "right" }, { label: "Status", w: W * 0.25 }],
    data.readiness.map((r) => [r.label, `${r.score}%`, r.score >= 80 ? "Ready" : r.score >= 55 ? "Getting close" : "Needs practice"]),
  );

  h2("Round report cards");
  const rows: string[][] = [];
  for (const lvl of data.roadmap) {
    for (const c of lvl.cells) {
      if (!c.attempts) continue;
      rows.push([`${lvl.label} · ${ROUNDS[c.round_key as RoundKey].short}`, `${Math.round(c.best)}%`, String(c.attempts), c.status === "passed" ? "Ready" : "Needs practice"]);
    }
  }
  if (rows.length) table([{ label: "Round", w: W * 0.46 }, { label: "Best", w: W * 0.16, align: "right" }, { label: "Attempts", w: W * 0.16, align: "right" }, { label: "Verdict", w: W * 0.22 }], rows);
  else doc.fillColor(MUTED).fontSize(10).text("No assessed rounds attempted yet.");

  h2("Topic strengths");
  const topicRows = data.heatmap.flatMap((r) => r.topics.filter((x) => x.attempts > 0).map((x) => [x.topic, r.label, `${x.strength}%`, String(x.attempts), x.strength! < 60 ? "Revise" : x.strength! < 80 ? "Practise" : "Strong"]));
  if (topicRows.length)
    table([{ label: "Topic", w: W * 0.34 }, { label: "Round", w: W * 0.2 }, { label: "Strength", w: W * 0.15, align: "right" }, { label: "Answers", w: W * 0.13, align: "right" }, { label: "Next step", w: W * 0.18 }], topicRows.sort((a, b) => parseInt(a[2]) - parseInt(b[2])));
  else doc.fillColor(MUTED).fontSize(10).text("Answer some questions to see topic strengths.");

  h2("Study time — last 14 days");
  const goal = data.study.daily_goal_minutes;
  table(
    [{ label: "Day", w: W * 0.3 }, { label: "Minutes", w: W * 0.2, align: "right" }, { label: "Questions", w: W * 0.2, align: "right" }, { label: `vs goal (${goal} min)`, w: W * 0.3 }],
    data.study.last14.map((d) => [d.day, String(d.minutes), String(d.questions), d.minutes >= goal ? "Met" : d.minutes > 0 ? `${Math.round((d.minutes / goal) * 100)}%` : "—"]),
  );

  doc.moveDown(1).fillColor(MUTED).fontSize(8).text("Scores are produced by automated evaluation (rules and AI). They are practice indicators, not hiring guarantees.", { width: W });
  doc.end();
}
