"""Job Description intelligence (rule-based). Splits a JD into requirement/preferred/responsibility
sections and extracts skills, education, experience, certifications, eligibility and ATS keywords."""
import re
from collections import Counter

from app.services import skills_taxonomy as tax
from app.services.eligibility import parse_criteria as parse_academic_criteria
from app.services.text import (
    DEGREE_LEVELS,
    STOPWORDS,
    degree_level,
    experience_range,
    fields_of_study,
    seniority_from_title,
)

# Bump when the analysis output changes; stored jobs with an older version are re-analyzed in the background.
ANALYZER_VERSION = 3  # 3: academic eligibility criteria (CGPA, %, backlogs, batch, branch, gap)

REQ_HEADS = r"(requirements?|qualifications?|minimum qualifications|basic qualifications|what you('ll)? need|" \
            r"must[\s-]haves?|you have|who you are|what we('re| are) looking for|skills required|required skills|" \
            r"what you bring|about you|eligibility( criteria)?|desired profile|candidate profile|key skills|requirement)"
PREF_HEADS = r"(nice[\s-]to[\s-]haves?|preferred( qualifications| skills)?|bonus( points)?|good[\s-]to[\s-]haves?|" \
             r"pluses|it'?s a plus|additional qualifications|extra credit|desirable)"
RESP_HEADS = r"(responsibilities|what you('ll)? do|your role|the role|key responsibilities|duties|in this role|" \
             r"what you will be doing|day[\s-]to[\s-]day|job description|role overview|your impact)"
OTHER_HEADS = r"(about (us|the company|the team)|benefits|perks|why join|compensation|our (culture|values)|" \
              r"equal opportunity|eeo|how to apply|salary|pay range|what we offer)"

ELIG_RE = re.compile(r"(eligib|work authori[sz]ation|visa|sponsorship|batch|graduat(ing|ion) (year|in)|passed out|"
                     r"cgpa|gpa|backlog|relocat|citizen|security clearance|notice period|immediate joiner|"
                     r"must be (based|located)|willing to)", re.I)
# Words that make a bigram meaningless as an ATS keyword (education boilerplate, HR/legal boilerplate, filler).
GENERIC = {
    "degree", "degrees", "equivalent", "foreign", "related", "field", "fields", "years", "year", "experience",
    "experienced", "including", "ability", "abilities", "strong", "excellent", "good", "great", "work", "working",
    "team", "teams", "plus", "preferred", "required", "requirements", "requirement", "qualification", "qualifications",
    "knowledge", "understanding", "candidate", "candidates", "role", "roles", "job", "company", "opportunity", "equal",
    "employer", "employment", "benefits", "salary", "compensation", "base", "range", "applicants", "applicant", "apply",
    "status", "regard", "without", "race", "color", "religion", "gender", "sexual", "orientation", "national", "origin",
    "disability", "veteran", "protected", "law", "laws", "applicable", "position", "new", "help", "make", "skills",
    "skill", "level", "etc", "using", "use", "one", "least", "minimum", "bachelor", "bachelors", "master", "masters",
    "science", "computer", "engineering", "information", "technology", "technical", "relevant", "similar", "like",
    "well", "also", "across", "within", "based", "per", "may", "must", "able", "time", "full", "part", "day", "days",
    "location", "remote", "hybrid", "office", "offices", "world", "people", "customers", "customer", "us", "join",
    "next", "generation", "deep", "expertise", "talent", "recruitment", "commissions", "globally", "early", "mission",
}
PREF_INLINE = re.compile(r"\b(nice to have|preferred|is a plus|a plus|bonus|good to have|desirable|ideally|"
                         r"familiarity with|exposure to)\b", re.I)


def _classify_lines(text: str) -> dict[str, list[str]]:
    buckets: dict[str, list[str]] = {"required": [], "preferred": [], "responsibilities": [], "other": [], "general": []}
    current = "general"
    for raw in text.splitlines():
        line = raw.strip(" \t•-*·")
        if not line:
            continue
        short = len(line) < 70
        low = line.lower().rstrip(":")
        if short and re.fullmatch(rf".{{0,25}}{PREF_HEADS}.{{0,25}}", low):
            current = "preferred"
            continue
        if short and re.fullmatch(rf".{{0,25}}{REQ_HEADS}.{{0,25}}", low):
            current = "required"
            continue
        if short and re.fullmatch(rf".{{0,25}}{RESP_HEADS}.{{0,25}}", low):
            current = "responsibilities"
            continue
        if short and re.fullmatch(rf".{{0,25}}{OTHER_HEADS}.{{0,25}}", low):
            current = "other"
            continue
        buckets[current].append(line)
    return buckets


def analyze_job(title: str, description: str) -> dict:
    b = _classify_lines(description)
    has_sections = bool(b["required"] or b["preferred"])

    required: Counter = Counter()
    preferred: Counter = Counter()
    # Narrow the taxonomy once for this posting; every line below is part of this text, so results are unchanged.
    cands = tax.candidates("\n".join(ln for lines in b.values() for ln in lines))

    def add(lines: list[str], target: Counter, inline_pref: bool = True):
        for ln in lines:
            found = tax.extract_skills(ln, skill_list_context=False, cands=cands)
            dest = preferred if (inline_pref and PREF_INLINE.search(ln)) else target
            for s, n in found.items():
                dest[s] += n

    add(b["required"], required)
    add(b["preferred"], preferred, inline_pref=False)
    if has_sections:
        # Skills only mentioned in responsibilities/general text count as preferred context.
        add(b["responsibilities"] + b["general"], preferred)
    else:
        # Unstructured JD: skills in the title or mentioned 2+ times are treated as required.
        allc: Counter = Counter()
        add(b["responsibilities"] + b["general"] + b["required"], allc)
        title_sk = tax.extract_skills(title)
        for s, n in allc.items():
            (required if (s in title_sk or n >= 2) else preferred)[s] += n
    for s in tax.extract_skills(title):
        required[s] += 2
    for s in list(preferred):
        if s in required:
            required[s] += preferred.pop(s)

    req_text = "\n".join(b["required"] or b["general"])
    edu_levels = [degree_level(ln) for ln in (b["required"] + b["general"] + b["preferred"]) if degree_level(ln)]
    edu_levels = [lv for lv in edu_levels if lv not in ("high_school",)]
    min_level = min(edu_levels, key=lambda lv: DEGREE_LEVELS[lv]) if edu_levels else None
    equivalent_ok = bool(re.search(r"(or equivalent|equivalent (practical )?experience|or related experience)", description, re.I))
    edu_text = next((ln for ln in b["required"] + b["general"] if degree_level(ln)), None)
    fields = fields_of_study(edu_text or "") if edu_text else []

    exp_min, exp_max = experience_range("\n".join(b["required"] + b["general"]) or description)
    if exp_min is None:
        exp_min, exp_max = experience_range(description)
    level = seniority_from_title(title)
    if exp_min is None and level == "fresher":
        exp_min, exp_max = 0.0, 1.0

    certs = [ln[:300] for ln in b["required"] + b["preferred"] + b["general"] if re.search(r"certif", ln, re.I)][:8]
    elig = [ln[:300] for ln in b["required"] + b["general"] + b["other"] if ELIG_RE.search(ln)][:10]
    resp = [ln[:400] for ln in b["responsibilities"]][:20]

    keywords = ats_keywords(title, description, required, preferred)
    return {
        "required_skills": [s for s, _ in required.most_common()],
        "preferred_skills": [s for s, _ in preferred.most_common()],
        "skill_mentions": {**preferred, **required},
        "education": {"min_level": min_level, "fields": fields, "equivalent_experience_ok": equivalent_ok,
                      "text": edu_text},
        "experience": {"min_years": exp_min, "max_years": exp_max},
        "experience_level": _level(exp_min, level),
        "responsibilities": resp,
        "certifications": certs,
        "eligibility": elig,
        "academic_criteria": parse_academic_criteria(description),
        "keywords": keywords,
        "structured": has_sections,
        "requirement_text_chars": len(req_text),
    }


def _level(exp_min: float | None, title_level: str | None) -> str | None:
    if title_level == "fresher":
        return "fresher"
    if exp_min is None:
        return title_level
    if exp_min < 1:
        return "fresher"
    if exp_min < 3:
        return "junior"
    if exp_min < 6:
        return "mid"
    return "senior" if title_level != "lead" else "lead"


def ats_keywords(title: str, description: str, required: Counter, preferred: Counter, limit: int = 30) -> list[dict]:
    """Rank ATS keywords: canonical skills (weighted by importance) + salient multi-word phrases from the JD."""
    out: list[dict] = []
    for s, n in required.most_common():
        out.append({"term": s, "weight": 3 + min(n, 3), "kind": "skill", "importance": "required"})
    for s, n in preferred.most_common():
        out.append({"term": s, "weight": 1 + min(n, 2), "kind": "skill", "importance": "preferred"})
    # Salient bigrams that are not skills (e.g. "code review", "unit tests", "distributed systems"). Pairs are only formed
    # inside one clause (never across punctuation/line breaks) and generic posting vocabulary is excluded, so we never
    # emit junk like "degree foreign" or "science computer" as an ATS keyword.
    bigrams: Counter = Counter()
    for seg in re.split(r"[\n.,;:!?()\[\]/|•·–—]+", description.lower()):
        words = re.findall(r"[a-z][a-z+#]{2,}", seg)
        for a, b in zip(words, words[1:], strict=False):
            if a in STOPWORDS or b in STOPWORDS or a in GENERIC or b in GENERIC:
                continue
            bigrams[f"{a} {b}"] += 1
    known = {k["term"].lower() for k in out}
    for phrase, n in bigrams.most_common(40):
        if n < 2 or phrase in known or tax.canonical(phrase):
            continue
        out.append({"term": phrase, "weight": 1, "kind": "phrase", "importance": "context"})
        if len(out) >= limit:
            break
    return out[:limit]
