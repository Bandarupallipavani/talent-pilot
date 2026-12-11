"""ATS compatibility analysis and truthful resume optimization.

Rules enforced here (and re-checked on any LLM rewrite):
  * Never add a skill, tool, certification, employer, title, date or number the candidate's profile
    does not already contain.
  * Keywords the candidate cannot substantiate are reported as gaps — never inserted.
  * Scores are estimates of keyword/format compatibility, not a prediction of any employer's ATS.
"""
import re

from app.services import skills_taxonomy as tax
from app.services.text import DEGREE_LEVELS

DISCLAIMER = ("ATS compatibility scores are estimates computed by TalentPilot from keyword, skills, education, "
              "experience and formatting checks. Employers use different proprietary ATS software, so these scores "
              "cannot guarantee how any specific employer's system will rank your resume.")

W = {"keywords": 0.35, "skills": 0.25, "experience": 0.15, "education": 0.10, "formatting": 0.15}

ACTION_VERBS = {"built", "developed", "designed", "implemented", "led", "created", "improved", "reduced", "increased",
                "optimized", "automated", "launched", "delivered", "migrated", "architected", "analyzed", "deployed",
                "engineered", "integrated", "managed", "wrote", "tested", "refactored", "scaled", "trained", "researched",
                "collaborated", "coordinated", "mentored", "owned", "established", "streamlined", "configured", "maintained"}


# ---------------------------------------------------------------- document model
def document_from_profile(p: dict) -> dict:
    """Canonical structured resume built only from profile facts."""
    skills = [s["skill"] if isinstance(s, dict) else s for s in p.get("skills", [])]
    return {
        "name": p.get("full_name") or "",
        "contact": {k: p.get(k) for k in ("email", "phone", "location")} | {"links": p.get("links") or {}},
        "headline": p.get("headline") or "",
        "summary": p.get("summary") or "",
        "skills": _group_skills(skills),
        "experience": [
            {"title": e.get("title"), "company": e.get("company"), "start": e.get("start"), "end": e.get("end"),
             "is_current": e.get("is_current"), "kind": e.get("kind"), "bullets": list(e.get("bullets") or [])}
            for e in p.get("experience", [])
        ],
        "projects": [{"name": x.get("name"), "description": x.get("description") or "",
                      "technologies": list(x.get("technologies") or []), "url": x.get("url")}
                     for x in p.get("projects", [])],
        "education": [{k: e.get(k) for k in ("degree", "institution", "field", "start_year", "end_year", "grade")}
                      for e in p.get("education", [])],
        "certifications": [{k: c.get(k) for k in ("name", "issuer", "year")} for c in p.get("certifications", [])],
    }


def _group_skills(skills: list[str], priority: list[str] | None = None) -> list[dict]:
    order = {s: i for i, s in enumerate(priority or [])}
    groups: dict[str, list[str]] = {}
    labels = {"language": "Languages", "frontend": "Frontend", "backend": "Backend & APIs", "database": "Databases",
              "data": "Data", "ml": "AI / ML", "cloud": "Cloud", "devops": "DevOps & Tools", "tools": "DevOps & Tools",
              "testing": "Testing", "mobile": "Mobile", "security": "Security", "design": "Design",
              "business": "Business", "methodology": "Practices", "embedded": "Embedded",
              "fundamentals": "Core CS"}
    for s in skills:
        groups.setdefault(labels.get(tax.category(s), "Other"), []).append(s)
    out = []
    for label, items in groups.items():
        items.sort(key=lambda s: (order.get(s, 10_000), s.lower()))
        out.append({"label": label, "items": items})
    out.sort(key=lambda g: min((order.get(s, 10_000) for s in g["items"]), default=10_000))
    return out


def document_text(doc: dict) -> str:
    lines = [doc.get("name", ""), doc.get("headline", "")]
    c = doc.get("contact", {})
    lines.append(" | ".join(x for x in [c.get("email"), c.get("phone"), c.get("location")] if x))
    lines += ["SUMMARY", doc.get("summary", ""), "SKILLS"]
    for g in doc.get("skills", []):
        lines.append(f"{g['label']}: {', '.join(g['items'])}")
    lines.append("EXPERIENCE")
    for e in doc.get("experience", []):
        lines.append(f"{e.get('title') or ''} {e.get('company') or ''} {e.get('start') or ''} {e.get('end') or ''}")
        lines += [f"• {b}" for b in e.get("bullets", [])]
    lines.append("PROJECTS")
    for pr in doc.get("projects", []):
        lines.append(pr.get("name") or "")
        lines.append(pr.get("description") or "")
        if pr.get("technologies"):
            lines.append("Technologies: " + ", ".join(pr["technologies"]))
    lines.append("EDUCATION")
    for e in doc.get("education", []):
        lines.append(" ".join(str(e.get(k) or "") for k in ("degree", "institution", "end_year", "grade")))
    if doc.get("certifications"):
        lines.append("CERTIFICATIONS")
        lines += [f"{c.get('name')} {c.get('issuer') or ''} {c.get('year') or ''}" for c in doc["certifications"]]
    return "\n".join(x for x in lines if x is not None)


# ---------------------------------------------------------------- scoring
def _term_present(term: str, text_low: str) -> bool:
    canon = tax.canonical(term)
    if canon:
        return canon in tax.extract_skills(text_low, skill_list_context=True)
    return re.search(rf"(?<![a-z]){re.escape(term.lower())}(?![a-z])", text_low) is not None


def formatting_checks(text: str, sections_found: list[str] | None, mime: str | None = None,
                      structured_doc: bool = False) -> tuple[float, list[dict]]:
    issues = []
    words = len(text.split())
    secs = set(sections_found or [])
    checks = [
        ("standard_sections", {"skills", "education"} <= secs or structured_doc,
         "Use standard headings (Summary, Skills, Experience, Projects, Education) so ATS can locate content.", 25),
        ("contact", bool(re.search(r"[\w.+-]+@[\w-]+\.\w+", text)), "Email address not machine-readable.", 15),
        ("length", 250 <= words <= 1100, f"Resume length is {words} words; aim for 300–900 words (1–2 pages).", 15),
        ("bullets", text.count("•") + len(re.findall(r"^\s*[-*]\s", text, re.M)) >= 3 or structured_doc,
         "Use bullet points for experience and project details.", 15),
        ("dates", bool(re.search(r"\b(19|20)\d{2}\b", text)), "Add dates (month/year) to education and experience.", 10),
        ("file_type", mime in (None, "application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
         "Use PDF or DOCX.", 10),
        ("no_tables_graphics", text.count("|") < 25 or structured_doc,
         "Heavy table/column layouts can scramble ATS parsing; prefer a single-column layout.", 10),
    ]
    score = 0
    for key, ok, msg, w in checks:
        if ok:
            score += w
        else:
            issues.append({"check": key, "message": msg})
    return float(score), issues


def score(resume_text: str, profile: dict, jd: dict, *, sections_found: list[str] | None = None,
          mime: str | None = None, structured_doc: bool = False) -> dict:
    low = resume_text.lower()
    kws = jd.get("keywords", [])
    total_w = sum(k["weight"] for k in kws) or 1
    matched, missing = [], []
    got = 0.0
    for k in kws:
        if _term_present(k["term"], low):
            got += k["weight"]
            matched.append(k["term"])
        else:
            missing.append(k)
    keyword_score = round(100 * got / total_w, 1) if kws else 70.0

    in_text = set(tax.extract_skills(low, skill_list_context=True))
    req, pref = jd.get("required_skills", []), jd.get("preferred_skills", [])
    if req or pref:
        sk = (sum(1 for s in req if s in in_text) + 0.5 * sum(1 for s in pref if s in in_text)) / (len(req) + 0.5 * len(pref))
        skills_score = round(100 * sk, 1)
    else:
        skills_score = 70.0

    edu = jd.get("education", {})
    need = DEGREE_LEVELS.get(edu.get("min_level") or "none", 0)
    have = DEGREE_LEVELS.get(profile.get("highest_degree") or "none", 0)
    education_score = 100.0 if have >= need else (60.0 if edu.get("equivalent_experience_ok") else 30.0)

    exp = jd.get("experience", {})
    yrs = (profile.get("total_experience_months") or 0) / 12
    mn = exp.get("min_years")
    experience_score = 100.0 if (mn is None or mn <= 0.5 or yrs >= mn) else round(100 * yrs / mn, 1)

    fmt_score, fmt_issues = formatting_checks(resume_text, sections_found, mime, structured_doc)
    overall = round(W["keywords"] * keyword_score + W["skills"] * skills_score + W["experience"] * experience_score
                    + W["education"] * education_score + W["formatting"] * fmt_score, 1)
    return {"overall": overall, "keywords": keyword_score, "skills": skills_score, "education": education_score,
            "experience": experience_score, "formatting": fmt_score, "formatting_issues": fmt_issues,
            "matched_keywords": matched, "missing_keywords": [m["term"] for m in missing]}


# ---------------------------------------------------------------- optimization
def optimize(profile: dict, jd: dict, job_title: str, company: str | None = None) -> dict:
    """Deterministic, truthful optimization. Returns {document, changes, keyword_report, suggestions}."""
    doc = document_from_profile(profile)
    changes: list[str] = []
    have_skills = {s["skill"] if isinstance(s, dict) else s for s in profile.get("skills", [])}
    jd_skills = list(dict.fromkeys(jd.get("required_skills", []) + jd.get("preferred_skills", [])))
    # Skills evidenced anywhere in the profile (projects, experience, certifications) — safe to list.
    evidenced = set(have_skills)
    for pr in profile.get("projects", []):
        evidenced |= set(pr.get("technologies") or [])
    full_text = document_text(doc).lower()
    for s in tax.extract_skills(full_text, skill_list_context=False):
        evidenced.add(s)

    # 1) Skills: surface evidenced JD skills, order JD-relevant first.
    resume_listed = {s for g in doc["skills"] for s in g["items"]}
    surfaced = [s for s in jd_skills if s in evidenced and s not in resume_listed]
    all_skills = list(dict.fromkeys([*resume_listed, *surfaced]))
    doc["skills"] = _group_skills(all_skills, priority=jd_skills)
    if surfaced:
        changes.append("Added to Skills section (already evidenced in your projects/experience): " + ", ".join(surfaced))
    if any(s in resume_listed for s in jd_skills):
        changes.append("Reordered skills so the ones this job asks for appear first.")

    # 2) Projects & experience: relevance ordering + explicit technology lines.
    def relevance(techs: list[str], text: str) -> int:
        found = set(techs) | set(tax.extract_skills(text))
        return sum(3 if s in jd.get("required_skills", []) else 1 for s in found if s in jd_skills)

    if doc["projects"]:
        before = [p["name"] for p in doc["projects"]]
        doc["projects"].sort(key=lambda p: -relevance(p["technologies"], p["description"]))
        if [p["name"] for p in doc["projects"]] != before:
            changes.append("Reordered projects to lead with the most relevant to this role.")
        for p in doc["projects"]:
            implied = [s for s in tax.extract_skills(p["description"]) if s not in p["technologies"]]
            if implied:
                p["technologies"] = list(dict.fromkeys(p["technologies"] + implied))
        changes.append("Listed technologies explicitly under each project for ATS keyword parsing.")
    for e in doc["experience"]:
        if len(e["bullets"]) > 1:
            ordered = sorted(e["bullets"], key=lambda b: -relevance([], b))
            if ordered != e["bullets"]:
                e["bullets"] = ordered
                changes.append(f"Reordered bullets under {e.get('title') or 'experience'} to surface relevant work first.")

    # 3) Summary: factual, targeted. Uses only profile facts.
    matched = [s for s in jd_skills if s in evidenced][:6]
    deg = next((e for e in profile.get("education", []) if e.get("degree")), None)
    yrs = (profile.get("total_experience_months") or 0) / 12
    exp_phrase = (f"{yrs:.1f}+ years of experience" if yrs >= 1 else
                  ("internship experience" if profile.get("experience") else "hands-on project experience"))
    parts = []
    target = job_title.split("(")[0].strip()
    who = deg["degree"] if deg else "Candidate"
    parts.append(f"{who} with {exp_phrase}, targeting a {target} role.")
    if matched:
        parts.append(f"Skilled in {', '.join(matched[:-1]) + ' and ' + matched[-1] if len(matched) > 1 else matched[0]}.")
    top_proj = doc["projects"][0]["name"] if doc["projects"] else None
    if top_proj:
        parts.append(f"Built projects including {top_proj}.")
    new_summary = " ".join(parts)
    if profile.get("summary"):
        new_summary += " " + profile["summary"].strip()
    doc["summary"] = new_summary[:900]
    doc["headline"] = target if not doc.get("headline") else doc["headline"]
    changes.append("Rewrote the summary to state your target role and your matching skills (facts from your profile only).")

    # 4) Terminology alignment: show JD's alias next to the canonical name when the JD uses a variant.
    jd_raw = jd.get("_raw_text", "").lower()
    for g in doc["skills"]:
        for i, s in enumerate(g["items"]):
            for alias in tax._T.get(s, ("", []))[1]:
                if len(alias) > 2 and re.search(rf"(?<![a-z]){re.escape(alias)}(?![a-z])", jd_raw) and \
                        not re.search(rf"(?<![a-z]){re.escape(s.lower())}(?![a-z])", jd_raw):
                    g["items"][i] = f"{s} ({alias.title() if alias.islower() else alias})"
                    changes.append(f"Aligned terminology: '{s}' also labelled as '{alias}' as used in the posting.")
                    break

    # Keyword report
    missing_supported, missing_unsupported = [], []
    new_low = document_text(doc).lower()
    for k in jd.get("keywords", []):
        if _term_present(k["term"], new_low):
            continue
        if k["kind"] == "skill":
            (missing_supported if k["term"] in evidenced else missing_unsupported).append(k["term"])
        else:
            missing_unsupported.append(k["term"])

    suggestions = []
    for s in missing_unsupported[:10]:
        if tax.canonical(s):
            suggestions.append(f"The posting asks for {s}. If you genuinely have experience with it, add a project or "
                               f"experience bullet that shows how you used it. Otherwise it is a learning gap — we did not add it.")
    weak = [b for e in doc["experience"] for b in e["bullets"] if b.split()[:1] and b.split()[0].lower() not in ACTION_VERBS]
    if weak:
        suggestions.append(f"{len(weak)} experience bullet(s) don't start with an action verb (e.g. 'Built', 'Designed'). "
                           "Consider rephrasing them.")
    if not any(re.search(r"\d", b) for e in doc["experience"] for b in e["bullets"]) and doc["experience"]:
        suggestions.append("Add measurable outcomes (numbers, %, users, time saved) to your experience bullets.")
    return {"document": doc, "changes": list(dict.fromkeys(changes)),
            "keyword_report": {"missing_supported_after": missing_supported, "missing_unsupported": missing_unsupported},
            "suggestions": suggestions}


_NUM = re.compile(r"\d+(?:[.,]\d+)?")


def validate_rewrite(original: str, rewritten: str, allowed_skills: set[str]) -> tuple[bool, str]:
    """Reject LLM rewrites that introduce skills or numbers not present in the original/profile."""
    orig_sk = set(tax.extract_skills(original, skill_list_context=True))
    new_sk = set(tax.extract_skills(rewritten, skill_list_context=False))
    extra = new_sk - orig_sk - allowed_skills
    if extra:
        return False, f"introduced unsupported skills: {sorted(extra)}"
    extra_nums = set(_NUM.findall(rewritten)) - set(_NUM.findall(original))
    if extra_nums:
        return False, f"introduced numbers not in original: {sorted(extra_nums)}"
    if len(rewritten) > max(400, 2.2 * len(original)):
        return False, "rewrite is much longer than original"
    return True, "ok"
