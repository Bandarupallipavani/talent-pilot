"""Render a structured resume document to ATS-friendly single-column PDF and DOCX."""
import io
from datetime import date
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer


def _fmt_date(d: str | None) -> str:
    if not d:
        return ""
    try:
        return date.fromisoformat(d).strftime("%b %Y")
    except ValueError:
        return d


def _period(e: dict) -> str:
    start = _fmt_date(e.get("start"))
    end = "Present" if e.get("is_current") else _fmt_date(e.get("end"))
    return f"{start} – {end}" if start else end


def _contact_line(doc: dict) -> str:
    c = doc.get("contact", {})
    links = c.get("links") or {}
    parts = [c.get("email"), c.get("phone"), c.get("location"), links.get("linkedin"), links.get("github"),
             links.get("portfolio")]
    return "  |  ".join(p.replace("https://", "") for p in parts if p)


def render_pdf(doc: dict) -> bytes:
    buf = io.BytesIO()
    pdf = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm,
                            bottomMargin=14 * mm, title=f"{doc.get('name', '')} - Resume", author=doc.get("name", ""))
    ss = getSampleStyleSheet()
    name = ParagraphStyle("name", parent=ss["Title"], fontSize=18, leading=22, spaceAfter=2, alignment=TA_CENTER)
    contact = ParagraphStyle("contact", parent=ss["Normal"], fontSize=9, alignment=TA_CENTER, textColor=colors.HexColor("#333333"))
    h = ParagraphStyle("h", parent=ss["Heading2"], fontSize=11, leading=14, spaceBefore=8, spaceAfter=2,
                       textColor=colors.HexColor("#1f3a5f"))
    body = ParagraphStyle("body", parent=ss["Normal"], fontSize=9.5, leading=12.5)
    sub = ParagraphStyle("sub", parent=body, fontName="Helvetica-Bold")
    e = escape
    story = [Paragraph(e(doc.get("name") or "Resume"), name)]
    if doc.get("headline"):
        story.append(Paragraph(e(doc["headline"]), contact))
    story.append(Paragraph(e(_contact_line(doc)), contact))

    def section(title: str):
        story.append(Paragraph(title.upper(), h))
        story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#1f3a5f"), spaceAfter=3))

    def bullets(items: list[str]):
        if items:
            story.append(ListFlowable([ListItem(Paragraph(e(b), body), leftIndent=10) for b in items],
                                      bulletType="bullet", start="•", leftIndent=10, bulletFontSize=8))

    if doc.get("summary"):
        section("Summary")
        story.append(Paragraph(e(doc["summary"]), body))
    if doc.get("skills"):
        section("Skills")
        for g in doc["skills"]:
            story.append(Paragraph(f"<b>{e(g['label'])}:</b> {e(', '.join(g['items']))}", body))
    if doc.get("experience"):
        section("Experience")
        for x in doc["experience"]:
            head = " — ".join(p for p in [x.get("title"), x.get("company")] if p)
            story.append(Paragraph(f"{e(head)} <font color='#555555'>({e(_period(x))})</font>", sub))
            bullets(x.get("bullets") or [])
            story.append(Spacer(1, 3))
    if doc.get("projects"):
        section("Projects")
        for p in doc["projects"]:
            story.append(Paragraph(e(p.get("name") or ""), sub))
            if p.get("description"):
                bullets([p["description"]])
            if p.get("technologies"):
                story.append(Paragraph(f"<i>Technologies:</i> {e(', '.join(p['technologies']))}", body))
            story.append(Spacer(1, 3))
    if doc.get("education"):
        section("Education")
        for ed in doc["education"]:
            line = ", ".join(str(ed[k]) for k in ("degree", "institution") if ed.get(k))
            yrs = "–".join(str(ed[k]) for k in ("start_year", "end_year") if ed.get(k))
            extra = f" | {ed['grade']}" if ed.get("grade") else ""
            story.append(Paragraph(f"{e(line)} <font color='#555555'>{e(yrs)}{e(extra)}</font>", body))
    if doc.get("certifications"):
        section("Certifications")
        bullets([" — ".join(str(c[k]) for k in ("name", "issuer", "year") if c.get(k)) for c in doc["certifications"]])
    pdf.build(story)
    return buf.getvalue()


def render_docx(doc: dict) -> bytes:
    d = Document()
    style = d.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    t = d.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run(doc.get("name") or "Resume")
    r.bold = True
    r.font.size = Pt(18)
    if doc.get("headline"):
        p = d.add_paragraph(doc["headline"])
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = d.add_paragraph(_contact_line(doc))
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def section(title: str):
        hp = d.add_paragraph()
        hr = hp.add_run(title.upper())
        hr.bold = True
        hr.font.size = Pt(11.5)
        hr.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)

    if doc.get("summary"):
        section("Summary")
        d.add_paragraph(doc["summary"])
    if doc.get("skills"):
        section("Skills")
        for g in doc["skills"]:
            p = d.add_paragraph()
            p.add_run(f"{g['label']}: ").bold = True
            p.add_run(", ".join(g["items"]))
    if doc.get("experience"):
        section("Experience")
        for x in doc["experience"]:
            p = d.add_paragraph()
            p.add_run(" — ".join(v for v in [x.get("title"), x.get("company")] if v)).bold = True
            p.add_run(f"  ({_period(x)})")
            for b in x.get("bullets") or []:
                d.add_paragraph(b, style="List Bullet")
    if doc.get("projects"):
        section("Projects")
        for pr in doc["projects"]:
            d.add_paragraph().add_run(pr.get("name") or "").bold = True
            if pr.get("description"):
                d.add_paragraph(pr["description"], style="List Bullet")
            if pr.get("technologies"):
                p = d.add_paragraph()
                p.add_run("Technologies: ").italic = True
                p.add_run(", ".join(pr["technologies"]))
    if doc.get("education"):
        section("Education")
        for ed in doc["education"]:
            line = ", ".join(str(ed[k]) for k in ("degree", "institution") if ed.get(k))
            yrs = "–".join(str(ed[k]) for k in ("start_year", "end_year") if ed.get(k))
            d.add_paragraph(f"{line}  {yrs}" + (f" | {ed['grade']}" if ed.get("grade") else ""))
    if doc.get("certifications"):
        section("Certifications")
        for c in doc["certifications"]:
            d.add_paragraph(" — ".join(str(c[k]) for k in ("name", "issuer", "year") if c.get(k)), style="List Bullet")
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def render_letter_pdf(text: str, *, title: str, author: str) -> bytes:
    """Plain, single-column PDF for a cover letter (for forms that only accept a cover-letter file)."""
    buf = io.BytesIO()
    pdf = SimpleDocTemplate(buf, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=22 * mm,
                            bottomMargin=22 * mm, title=title, author=author)
    body = ParagraphStyle("letter", parent=getSampleStyleSheet()["Normal"], fontSize=10.5, leading=15, spaceAfter=9)
    story = [Paragraph(escape(p).replace("\n", "<br/>"), body) for p in text.split("\n\n") if p.strip()]
    pdf.build(story or [Paragraph("", body)])
    return buf.getvalue()
