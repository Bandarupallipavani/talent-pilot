"""Rule-based resume intelligence. Deterministic, explainable, no external calls.

Produces a structured candidate profile dict. Every skill carries evidence (the resume sections it
appears in) so downstream agents can prove a skill is substantiated before using it.
"""
import re
from datetime import date

from app.services import skills_taxonomy as tax
from app.services.text import (
    DATE_RANGE_RE,
    degree_level,
    fields_of_study,
    highest_degree,
    months_between,
    parse_month_year,
)

SECTION_ALIASES: dict[str, list[str]] = {
    "summary": ["summary", "professional summary", "profile", "about me", "objective", "career objective",
                "profile summary", "about", "professional profile"],
    "skills": ["skills", "technical skills", "core skills", "key skills", "skills & tools", "technologies",
               "tech stack", "technical proficiency", "competencies", "core competencies", "skill set", "tools"],
    "experience": ["experience", "work experience", "professional experience", "employment", "employment history",
                   "work history", "internships", "internship", "internship experience", "relevant experience"],
    "education": ["education", "academic background", "academics", "educational qualifications", "qualifications",
                  "academic qualifications", "education & training"],
    "projects": ["projects", "academic projects", "personal projects", "key projects", "project work",
                 "selected projects", "technical projects"],
    "certifications": ["certifications", "certificates", "licenses & certifications", "courses",
                       "certifications & courses", "training", "trainings", "online courses"],
    "achievements": ["achievements", "awards", "honors", "honours", "accomplishments", "awards & achievements"],
    "activities": ["extracurricular activities", "activities", "leadership", "volunteering", "positions of responsibility",
                   "extra-curricular activities"],
    "interests": ["interests", "hobbies", "areas of interest", "career interests"],
    "languages": ["languages", "languages known"],
}
_HEADING_LOOKUP = {a: k for k, v in SECTION_ALIASES.items() for a in v}

BULLET_RE = re.compile("^[•\\-*▪●◦–·»\x7f\uf0b7\uf0a7\uf0d8➢►■✓✔❖]\\s*")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"\+?\(?\d[\d\s().-]{8,16}\d")
URL_RE = re.compile(r"(?:https?://)?(?:www\.)?(linkedin\.com/in/[\w\-%]+|github\.com/[\w\-]+|[\w-]+\.(?:dev|io|me|site|tech|vercel\.app|netlify\.app|github\.io)(?:/[\w\-/]*)?)", re.I)

TITLE_HINTS = ["software engineer", "software developer", "full stack developer", "frontend developer",
               "backend developer", "data scientist", "data analyst", "data engineer", "machine learning engineer",
               "ml engineer", "ai engineer", "devops engineer", "cloud engineer", "web developer", "android developer",
               "ios developer", "mobile developer", "qa engineer", "test engineer", "sdet", "product manager",
               "business analyst", "ui/ux designer", "ux designer", "security analyst", "cybersecurity analyst",
               "embedded engineer", "python developer", "java developer", "react developer", "site reliability engineer",
               "research engineer", "associate software engineer", "graduate engineer trainee", "systems engineer"]

CERT_ISSUERS = ["aws", "amazon web services", "google", "microsoft", "azure", "coursera", "udemy", "nptel", "oracle",
                "cisco", "comptia", "ibm", "meta", "linkedin learning", "edx", "hackerrank", "kaggle", "salesforce",
                "red hat", "pmi", "infosys springboard", "great learning", "simplilearn", "deeplearning.ai", "nasscom",
                "isc2", "ec-council", "hashicorp", "cncf", "databricks", "snowflake", "mongodb", "freecodecamp"]


def _is_heading(line: str) -> str | None:
    s = re.sub(r"[^a-zA-Z&/ \-]", "", line).strip().lower()
    s = re.sub(r"\s+", " ", s)
    if not s or len(s) > 40:
        return None
    if s in _HEADING_LOOKUP:
        return _HEADING_LOOKUP[s]
    return None


def split_sections(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            sections.setdefault(current, []).append("")
            continue
        head = _is_heading(line.rstrip(":"))
        if head:
            current = head
            sections.setdefault(current, [])
            continue
        # Inline headings like "Skills: Python, Java"
        m = re.match(r"^([A-Za-z &/]{3,30}):\s*(.+)$", line)
        if m and _is_heading(m.group(1)) and current not in ("experience", "projects", "skills"):
            sec = _is_heading(m.group(1))
            sections.setdefault(sec, []).append(m.group(2))
            continue
        sections.setdefault(current, []).append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}


def _blocks(section: str) -> list[list[str]]:
    """Split a section into entries: blank lines or lines with a date range start a new block."""
    blocks: list[list[str]] = []
    cur: list[str] = []
    for line in section.splitlines():
        s = line.strip()
        if not s:
            if cur:
                blocks.append(cur)
                cur = []
            continue
        is_bullet = bool(re.match(BULLET_RE.pattern, s))
        starts_entry = (not is_bullet) and bool(DATE_RANGE_RE.search(s)) and cur and any(
            DATE_RANGE_RE.search(x) for x in cur)
        if starts_entry:
            blocks.append(cur)
            cur = []
        cur.append(s)
    if cur:
        blocks.append(cur)
    return blocks


def _strip_bullet(s: str) -> str:
    return re.sub(BULLET_RE.pattern, "", s).strip()


def parse_contact(header: str, full: str) -> dict:
    email = EMAIL_RE.search(full)
    phone = None
    for m in PHONE_RE.finditer(header or full[:600]):
        digits = re.sub(r"\D", "", m.group(0))
        if 10 <= len(digits) <= 13 and not re.fullmatch(r"(19|20)\d{2}\D+(19|20)\d{2}", m.group(0).strip()):
            phone = m.group(0).strip()
            break
    links: dict[str, str] = {}
    for m in URL_RE.finditer(full):
        u = m.group(1)
        if "linkedin" in u.lower():
            links.setdefault("linkedin", "https://" + u)
        elif "github.com" in u.lower():
            links.setdefault("github", "https://" + u)
        elif re.match(r"^[a-z0-9][\w-]{2,}\.", u):  # lowercase host; avoids "B.Tech", "M.Tech"
            links.setdefault("portfolio", "https://" + u)
    name = None
    for line in (header or full).splitlines()[:6]:
        s = line.strip()
        if not s or EMAIL_RE.search(s) or re.search(r"\d{4,}", s) or "|" in s or len(s) > 50:
            continue
        words = s.split()
        if 1 < len(words) <= 5 and all(re.match(r"^[A-Za-z.'\-]+$", w) for w in words):
            name = s.title() if s.isupper() else s
            break
    location = None
    m = re.search(r"\b(Hyderabad|Bengaluru|Bangalore|Chennai|Pune|Mumbai|Delhi|New Delhi|Noida|Gurugram|Gurgaon|Kolkata|"
                  r"Ahmedabad|Kochi|Coimbatore|Visakhapatnam|Vijayawada|Warangal|Jaipur|Indore|Chandigarh|"
                  r"Remote|London|New York|San Francisco|Berlin|Singapore|Dubai|Toronto)\b", header or full[:800])
    if m:
        location = m.group(1)
    return {"full_name": name, "email": email.group(0) if email else None, "phone": phone,
            "location": location, "links": links}


def parse_education(section: str) -> list[dict]:
    out = []
    for block in _blocks(section) if section else []:
        text = " ".join(block)
        level = degree_level(text)
        if not level and not re.search(r"(university|college|institute|school|academy|iit|nit|iiit)", text, re.I):
            continue
        years = [int(y) for y in re.findall(r"\b(19[89]\d|20[0-4]\d)\b", text)]
        inst = None
        degree = None
        inst_re = r"(university|college|institute|school|academy|\biit\b|\bnit\b|\biiit\b|vidyalaya|polytechnic)"
        for line in block:
            parts = [p.strip(" ,|-–") for p in re.split(r"\s{2,}|\||,\s+|\s[-–]\s", _strip_bullet(line))]
            parts = [p for p in parts if p and not re.fullmatch(r"[\d\s\-–/.]+", p)]
            for p in parts:
                if not inst and re.search(inst_re, p, re.I):
                    inst = p[:300]
                elif not degree and degree_level(p):
                    degree = p[:200]
        if not degree:
            degree = next((_strip_bullet(ln)[:200] for ln in block if degree_level(ln)), None)
        grade = None
        gm = re.search(r"(cgpa|gpa|percentage|score|grade)\s*[:\-]?\s*([\d.]+\s*(?:/\s*\d+)?%?)", text, re.I) or \
            re.search(r"\b(\d{1,2}\.\d{1,2})\s*/\s*10\b|\b(\d{2}(?:\.\d+)?)\s*%", text)
        if gm:
            grade = (gm.group(2) if gm.lastindex and gm.lastindex >= 2 and gm.group(2) else gm.group(0)).strip()
        fields = fields_of_study(text)
        out.append({
            "institution": inst, "degree": degree, "degree_level": level,
            "field": fields[0] if fields else None,
            "start_year": min(years) if len(years) > 1 else None,
            "end_year": max(years) if years else None,
            "grade": grade,
        })
    return out


def parse_experience(section: str, default_kind: str = "job") -> list[dict]:
    out = []
    for block in _blocks(section) if section else []:
        header_lines = [ln for ln in block if not re.match(BULLET_RE.pattern, ln)][:3]
        bullets = [_strip_bullet(ln) for ln in block if re.match(BULLET_RE.pattern, ln)]
        if not bullets:
            bullets = [ln for ln in block[len(header_lines):]]
        header = " | ".join(header_lines)
        dr = DATE_RANGE_RE.search(header) or DATE_RANGE_RE.search(" ".join(block))
        start = end = None
        is_current = False
        if dr:
            start = parse_month_year(dr.group(1))
            end_raw = dr.group(2)
            is_current = bool(re.match(r"(present|current|now|till date|ongoing)", end_raw, re.I))
            end = None if is_current else parse_month_year(end_raw)
        clean_header = DATE_RANGE_RE.sub("", header).strip(" |,-–")
        parts = [p.strip(" ,-–@") for p in re.split(r"\s{2,}|\||\s+at\s+|,\s+|\s+[-–]\s+|@", clean_header) if p.strip(" ,-–@")]
        title = company = None
        for p in parts:
            if not title and re.search(r"(intern|engineer|developer|analyst|scientist|manager|designer|consultant|"
                                       r"associate|trainee|lead|architect|specialist|assistant|tester|administrator|"
                                       r"executive|officer|researcher|fellow)", p, re.I):
                title = p[:200]
            elif not company and len(p) > 1 and p != title:
                company = p[:200]
        if not (title or company) and not bullets:
            continue
        if not start and not title:
            continue
        kind = "internship" if re.search(r"\bintern(ship)?\b", f"{title or ''} {header}", re.I) else default_kind
        months = months_between(start, end) if start else 0
        out.append({"company": company, "title": title, "kind": kind,
                    "start": start.isoformat() if start else None, "end": end.isoformat() if end else None,
                    "is_current": is_current, "months": months, "bullets": [b for b in bullets if b][:12]})
    return out


def parse_projects(section: str) -> list[dict]:
    out = []
    if not section:
        return out
    blocks = _blocks(section)
    # If there are no blank-line separators, split on non-bullet lines that look like titles.
    if len(blocks) == 1 and len(blocks[0]) > 3:
        regrouped: list[list[str]] = []
        for ln in blocks[0]:
            if not re.match(BULLET_RE.pattern, ln) and len(ln) < 120 and (not regrouped or len(regrouped[-1]) > 1):
                regrouped.append([ln])
            elif regrouped:
                regrouped[-1].append(ln)
            else:
                regrouped.append([ln])
        blocks = regrouped
    for block in blocks:
        name_line = _strip_bullet(block[0])
        name = re.split(r"\s{2,}|\||\s[-–]\s|:", name_line)[0].strip()[:300]
        desc_lines = [_strip_bullet(b) for b in block[1:]] or [name_line]
        desc = " ".join(desc_lines).strip()
        techs = list(tax.extract_skills(" ".join(block), skill_list_context=False).keys())
        tm = re.search(r"(tech(?:nologies|\s*stack)?|tools|built with|stack)\s*[:\-]\s*(.+)", " ".join(block), re.I)
        if tm:
            techs = sorted(set(techs) | set(tax.extract_skills(tm.group(2), skill_list_context=True).keys()))
        url = URL_RE.search(" ".join(block))
        if len(name) < 2:
            continue
        out.append({"name": name, "description": desc[:2000], "technologies": techs,
                    "url": ("https://" + url.group(1)) if url else None})
    return out[:15]


def parse_certifications(section: str) -> list[dict]:
    out = []
    for line in (section or "").splitlines():
        s = _strip_bullet(line)
        if len(s) < 4:
            continue
        year = re.search(r"\b(20[0-4]\d)\b", s)
        issuer = next((i.title() if i not in ("aws", "ibm", "nptel", "pmi", "cncf") else i.upper()
                       for i in CERT_ISSUERS if re.search(rf"\b{re.escape(i)}\b", s.lower())), None)
        name = re.sub(r"\(?\b20[0-4]\d\b\)?", "", s).strip(" -–|,")
        out.append({"name": name[:300], "issuer": issuer, "year": int(year.group(1)) if year else None})
    return out[:30]


def _summary(sections: dict) -> str | None:
    s = sections.get("summary")
    if s:
        return re.sub(r"\s+", " ", s).strip()[:1500]
    return None


def parse_resume(text: str) -> dict:
    sections = split_sections(text)
    contact = parse_contact(sections.get("header", ""), text)
    education = parse_education(sections.get("education", ""))
    experience = parse_experience(sections.get("experience", ""))
    projects = parse_projects(sections.get("projects", ""))
    certifications = parse_certifications(sections.get("certifications", ""))

    # Skills with evidence. Skill-list sections allow ambiguous aliases (e.g. "Go", "R").
    evidence: dict[str, set[str]] = {}
    for sec_name, body in sections.items():
        in_list = sec_name in ("skills", "languages")
        for skill in tax.extract_skills(body, skill_list_context=in_list):
            evidence.setdefault(skill, set()).add(sec_name)
    for p in projects:
        for t in p["technologies"]:
            evidence.setdefault(t, set()).add("projects")
    skills = [{"skill": s, "category": tax.category(s), "evidence": sorted(ev)} for s, ev in sorted(evidence.items())]

    soft = tax.extract_soft_skills(text)
    low = text.lower()
    preferred_titles = [t.title() for t in TITLE_HINTS if t in low][:6]
    if not preferred_titles:
        preferred_titles = [e["title"] for e in experience if e.get("title")][:3]
    interests_text = sections.get("interests", "") + " " + (sections.get("summary") or "")
    interests = sorted({s for s in tax.extract_skills(interests_text).keys()})[:10]

    total_months = _non_overlapping_months(experience)
    profile = {
        **contact,
        "headline": preferred_titles[0] if preferred_titles else None,
        "summary": _summary(sections),
        "education": education,
        "highest_degree": highest_degree([e["degree_level"] for e in education]),
        "experience": experience,
        "total_experience_months": total_months,
        "projects": projects,
        "certifications": certifications,
        "skills": skills,
        "soft_skills": soft,
        "preferred_titles": preferred_titles,
        "career_interests": interests,
        "sections_found": sorted(k for k in sections if k != "header"),
    }
    profile["missing_sections"], profile["completeness"] = assess_completeness(profile)
    return profile


def _non_overlapping_months(experience: list[dict]) -> int:
    spans = []
    for e in experience:
        if e.get("start"):
            s = date.fromisoformat(e["start"])
            en = date.fromisoformat(e["end"]) if e.get("end") else date.today()
            spans.append((s, en))
    spans.sort()
    total = 0
    cur_s = cur_e = None
    for s, e in spans:
        if cur_e is None or s > cur_e:
            if cur_s:
                total += months_between(cur_s, cur_e)
            cur_s, cur_e = s, e
        else:
            cur_e = max(cur_e, e)
    if cur_s:
        total += months_between(cur_s, cur_e)
    return total


def assess_completeness(p: dict) -> tuple[list[dict], int]:
    checks = [
        ("full_name", bool(p.get("full_name")), "Name could not be detected at the top of the resume.", 8),
        ("email", bool(p.get("email")), "No email address found.", 10),
        ("phone", bool(p.get("phone")), "No phone number found.", 6),
        ("summary", bool(p.get("summary")), "Add a 2–3 line professional summary tailored to your target role.", 10),
        ("skills", len(p.get("skills", [])) >= 5, "List at least 5 technical skills in a dedicated Skills section.", 16),
        ("education", bool(p.get("education")), "Education section not found.", 14),
        ("projects", bool(p.get("projects")), "Add projects with technologies used and measurable outcomes.", 12),
        ("experience", bool(p.get("experience")), "No work experience or internships found (fine for freshers, but internships help).", 10),
        ("links", bool(p.get("links", {}).get("linkedin") or p.get("links", {}).get("github")), "Add LinkedIn and/or GitHub profile links.", 6),
        ("achievements_quantified", _has_metrics(p), "Quantify achievements (%, numbers, users, time saved) in bullets.", 8),
    ]
    missing = [{"field": f, "message": msg} for f, ok, msg, _ in checks if not ok]
    score = sum(w for _, ok, _, w in checks if ok)
    return missing, min(100, score)


def _has_metrics(p: dict) -> bool:
    texts = [b for e in p.get("experience", []) for b in e.get("bullets", [])] + \
            [pr.get("description") or "" for pr in p.get("projects", [])]
    return any(re.search(r"\d+\s*(%|percent|x\b|users|ms\b|seconds|hours|requests|k\b|\+)", t, re.I) for t in texts)
