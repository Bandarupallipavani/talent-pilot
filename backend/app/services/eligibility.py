"""Academic eligibility: the CGPA / percentage / backlog / batch / branch / gap cut-offs that Indian campus and fresher
hiring uses, parsed from the job text and checked against the student's academic details.

Parsing is rule-based and conservative: a criterion is only extracted from a sentence that talks about academics or
eligibility, and every criterion keeps the sentence it came from so the student can check it. Evaluation returns
True (meets), False (doesn't meet) or None (can't tell: the student hasn't given that detail, or a CGPA/percentage
conversion makes it too close to call). Only a definite False makes a job "not eligible".
"""
import re

VERSION = 1
# Common conversion used by many Indian universities (and CBSE): percentage ≈ CGPA × 9.5. Varies by university.
CGPA_TO_PCT = 9.5
LEVELS = {"10th": "10th", "12th": "12th / diploma", "ug": "graduation"}

_ACADEMIC = re.compile(
    r"(cgpa|cpi|gpa|sgpa|percent|%|marks|aggregate|10th|12th|\bssc\b|\bhsc\b|\bx\b|\bxii\b|matric|intermediate|\bpuc\b|diploma|"
    r"graduat|\bug\b|\bpg\b|b\.?\s?tech|b\.?\s?e\b|m\.?\s?tech|\bmca\b|\bbca\b|degree|backlog|arrear|batch|pass(ed)?[- ]?out|"
    r"year of passing|\byop\b|branch|stream|discipline|eligib|education(al)? gap|academic)", re.I)
_LEVEL_RES = {
    "10th": re.compile(r"(10th|\bssc\b|\bx\b(?!\w)|class 10|matric|secondary school)", re.I),
    "12th": re.compile(r"(12th|\bhsc\b|\bxii\b|class 12|intermediate|\bpuc\b|higher secondary|diploma)", re.I),
    "ug": re.compile(r"(graduat|\bug\b|degree|b\.?\s?tech|b\.?\s?e\b|\bbca\b|b\.?\s?sc|aggregate|engineering|\bmca\b|post[- ]?graduat|\bpg\b)", re.I),
}
_ALL_LEVELS = re.compile(r"(throughout|all (academics|semesters|levels)|in all|each (level|of)|every (level|stage)|across (all|academics)|"
                         r"10th,? 12th,? (and|&) (graduation|ug|degree|b\.?\s?tech))", re.I)

# Canonical branch -> (case-sensitive abbreviations, case-insensitive names)
BRANCHES: dict[str, tuple[list[str], list[str]]] = {
    "cse": (["CSE", "CS", "CSc"], ["computer science", "computer engineering", "computer sci"]),
    "it": (["IT", "ISE"], ["information technology", "information science"]),
    "ece": (["ECE", "E&C", "EC", "ENTC", "E&TC", "ETC"], ["electronics and communication", "electronics & communication", "electronics and telecommunication", "electronics & telecommunication"]),
    "eee": (["EEE", "EE"], ["electrical and electronics", "electrical & electronics", "electrical engineering"]),
    "eie": (["EIE", "E&I"], ["electronics and instrumentation", "instrumentation"]),
    "aiml": (["AIML", "AI&ML", "AI/ML", "AIDS", "AI&DS"], ["artificial intelligence", "machine learning", "data science"]),
    "mech": (["ME", "MECH"], ["mechanical"]),
    "civil": ([], ["civil"]),
    "chem": ([], ["chemical"]),
    "mca": (["MCA"], ["computer applications"]),
    "bca": (["BCA"], []),
}
BRANCH_LABELS = {"cse": "Computer Science", "it": "Information Technology", "ece": "Electronics & Communication",
                 "eee": "Electrical & Electronics", "eie": "Electronics & Instrumentation", "aiml": "AI / ML / Data Science",
                 "mech": "Mechanical", "civil": "Civil", "chem": "Chemical", "mca": "MCA", "bca": "BCA"}
CIRCUIT = ["cse", "it", "ece", "eee", "eie", "aiml"]
_ANY_BRANCH = re.compile(r"(all|any) (branches|branch|streams?|disciplines?|specializations?)|irrespective of (branch|stream)", re.I)
_BRANCH_CONTEXT = re.compile(r"(branch|stream|discipline|speciali[sz]|b\.?\s?e\b|b\.?\s?tech|m\.?\s?tech|\bmca\b|\bbca\b|degree in|eligible|graduates? (in|of|from))", re.I)

_NUM = r"(\d{1,2}(?:\.\d{1,2})?)"


def _sentences(text: str) -> list[str]:
    parts = re.split(r"\n+|(?<=[.;])\s+(?=[A-Z0-9•\-*])", text or "")
    return [re.sub(r"\s+", " ", p).strip(" •*-\t") for p in parts if p and p.strip()]


def branches_in(s: str) -> set[str]:
    found: set[str] = set()
    if re.search(r"circuit (branches|streams|disciplines)", s, re.I):
        found.update(CIRCUIT)
    for key, (abbrs, names) in BRANCHES.items():
        if any(re.search(rf"(?<![A-Za-z]){re.escape(a)}(?![A-Za-z])", s) for a in abbrs) or any(n in s.lower() for n in names):
            found.add(key)
    return found


def parse_criteria(text: str) -> dict:
    crit: dict = {"cgpa_min": None, "pct": {}, "cgpa_or_pct": False, "max_active_backlogs": None, "max_backlog_history": None,
                  "years": [], "branches": [], "max_gap_years": None, "evidence": {}}
    for s in _sentences(text)[:400]:
        if len(s) > 400 or not _ACADEMIC.search(s):
            continue
        low = s.lower()
        # CGPA
        m = re.search(rf"{_NUM}\s*(?:/\s*10\s*)?(?:\+|and above|or above|or more)?\s*(?:cgpa|cpi|gpa|sgpa)", low) or \
            re.search(rf"(?:cgpa|cpi|gpa|sgpa)\s*(?:of\s*)?(?:at\s*least|atleast|minimum|min\.?|above|>=|≥|greater than|of|:|-)?\s*(?:of\s*)?{_NUM}", low)
        if m:
            v = float(m.group(1))
            if 4 < v <= 10 and crit["cgpa_min"] is None:
                crit["cgpa_min"] = v
                crit["evidence"]["cgpa"] = s
        # Percentages tied to academic levels
        pcts = [float(x) for x in re.findall(r"(\d{2}(?:\.\d+)?)\s*%", s) if 40 <= float(x) <= 100]
        if pcts and re.search(r"(percent|%|marks|aggregate|throughout|10th|12th|graduat|degree)", low) and not re.search(r"(remote|travel|hike|increment|bonus|variable)", low):
            levels = [lv for lv, rx in _LEVEL_RES.items() if rx.search(s)]
            if _ALL_LEVELS.search(s) or not levels:
                levels = ["10th", "12th", "ug"]
            v = min(pcts)
            for lv in levels:
                if lv not in crit["pct"]:
                    crit["pct"][lv] = v
            crit["evidence"]["pct"] = s
            if crit["cgpa_min"] and re.search(r"\bor\b", low) and re.search(r"cgpa|cpi|gpa", low):
                crit["cgpa_or_pct"] = True
        # Backlogs (Indian usage: "backlog" / "arrear" = a failed paper not yet cleared)
        if re.search(r"backlog|arrear", low):
            if re.search(r"no (history of|past) (backlogs?|arrears?)|no backlogs? (history|at any (point|time)|ever)|zero backlogs? (history|throughout)|"
                         r"(no|without) (any )?(backlog|arrear) history|history of (backlogs?|arrears?) (is )?not (allowed|accepted|permitted)", low):
                crit["max_backlog_history"] = 0
                crit["max_active_backlogs"] = 0
            m = re.search(r"(?:max(?:imum)?\.?|not more than|up ?to|upto|at most|<=|≤)\s*(\d)\s*(?:active |current |standing )?(?:backlogs?|arrears?)", low)
            if m:
                crit["max_active_backlogs"] = int(m.group(1))
            elif re.search(r"(no|zero|nil|without any) (active |current |standing |live |pending |outstanding )?(backlogs?|arrears?)|"
                           r"(backlogs?|arrears?) (are |is )?not (allowed|accepted|permitted)|should not have (any )?(active )?(backlogs?|arrears?)", low):
                crit["max_active_backlogs"] = 0 if crit["max_active_backlogs"] is None else crit["max_active_backlogs"]
            crit["evidence"]["backlogs"] = s
        # Batch / year of passing
        if re.search(r"batch|pass(ed|ing)?[- ]?out|year of passing|\byop\b|graduat(ing|ion) (year|in)|graduates? of|graduating|passing year|class of", low):
            years: set[int] = set()
            for a, b in re.findall(r"(20[1-3]\d)\s*(?:-|–|to)\s*(20[1-3]\d)", s):
                if 0 <= int(b) - int(a) <= 6:
                    years.update(range(int(a), int(b) + 1))
            years.update(int(y) for y in re.findall(r"\b(20[1-3]\d)\b", s))
            if years and not crit["years"]:
                crit["years"] = sorted(years)
                crit["evidence"]["years"] = s
        # Branches
        if not crit["branches"] and _BRANCH_CONTEXT.search(s) and not _ANY_BRANCH.search(s):
            found = branches_in(s)
            # "ME" or "EE" alone is too ambiguous (M.E. the degree); need another branch in the same sentence.
            if found and not (found <= {"mech", "eee"} and not re.search(r"mechanical|electrical", low)):
                crit["branches"] = sorted(found)
                crit["evidence"]["branches"] = s
        # Education gap
        if re.search(r"gap", low) and re.search(r"education|academic|year|study|studies", low):
            m = re.search(r"gap\D{0,30}(?:not more than|max(?:imum)?|up ?to|upto|<=|≤|of)\s*(\d)\s*(?:year|yr)", low) or \
                re.search(r"(\d)\s*(?:year|yr)s?\s*(?:of\s*)?(?:education(?:al)?|academic)?\s*gap\s*(?:is\s*)?(?:allowed|permitted|acceptable)", low)
            if m:
                crit["max_gap_years"] = float(m.group(1))
                crit["evidence"]["gap"] = s
            elif re.search(r"no (education(al)?|academic|year|study) gaps?|without (any )?gap|gap (is |are )?not (allowed|permitted)|continuous education", low):
                crit["max_gap_years"] = 0.0
                crit["evidence"]["gap"] = s
    return crit


def has_criteria(c: dict | None) -> bool:
    return bool(c) and any([c.get("cgpa_min"), c.get("pct"), c.get("max_active_backlogs") is not None,
                            c.get("max_backlog_history") is not None, c.get("years"), c.get("branches"),
                            c.get("max_gap_years") is not None])


# ------------------------------------------------------------------ student side
def _grade(grade: str | None) -> tuple[float | None, float | None]:
    """'8.2', '8.2/10', '8.2 CGPA' -> (8.2, None); '82%' / '82 percent' -> (None, 82)."""
    if not grade:
        return None, None
    g = grade.lower()
    m = re.search(r"(\d{1,3}(?:\.\d+)?)", g)
    if not m:
        return None, None
    v = float(m.group(1))
    if "%" in g or "percent" in g or v > 10:
        return (None, v) if v <= 100 else (None, None)
    if re.search(r"/\s*4(\.0)?\b", g):
        return None, None  # 4-point GPA: not comparable with Indian 10-point cut-offs
    return v, None


def effective_academics(saved: dict | None, prof: dict | None) -> dict:
    """The student's saved academic details, with gaps filled from the parsed resume (marked as such)."""
    a = {k: v for k, v in (saved or {}).items() if v not in (None, "")}
    from_resume: list[str] = []
    edus = sorted((prof or {}).get("education", []), key=lambda e: (e.get("end_year") or 0), reverse=True)
    ug = next((e for e in edus if (e.get("degree_level") or "") in ("bachelor", "master", "phd")), edus[0] if edus else None)
    if ug:
        if "graduation_year" not in a and ug.get("end_year"):
            a["graduation_year"] = ug["end_year"]
            from_resume.append("graduation_year")
        if "branch" not in a:
            found = branches_in(f"{ug.get('degree') or ''} {ug.get('field') or ''}")
            if len(found) == 1:
                a["branch"] = found.pop()
                from_resume.append("branch")
        cg, pc = _grade(ug.get("grade"))
        if "cgpa" not in a and cg is not None:
            a["cgpa"] = cg
            from_resume.append("cgpa")
        if "ug_percentage" not in a and pc is not None:
            a["ug_percentage"] = pc
            from_resume.append("ug_percentage")
    a["from_resume"] = from_resume
    return a


def _fmt(v: float) -> str:
    return f"{v:g}"


def evaluate(crit: dict | None, acad: dict | None) -> list[dict]:
    """One row per criterion: {key, label, required, yours, met, note, evidence}."""
    if not has_criteria(crit):
        return []
    a = acad or {}
    ev = crit.get("evidence", {})
    out: list[dict] = []

    def add(key, label, required, yours, met, note="", evidence_key=None):
        out.append({"key": key, "label": label, "required": required, "yours": yours, "met": met, "note": note,
                    "evidence": ev.get(evidence_key or key, "")})

    cgpa, ug_pct = a.get("cgpa"), a.get("ug_percentage")
    if crit.get("cgpa_min"):
        need = crit["cgpa_min"]
        either_pct = crit["pct"].get("ug") if crit.get("cgpa_or_pct") else None
        if cgpa is not None:
            met = cgpa >= need or (either_pct is not None and ug_pct is not None and ug_pct >= either_pct)
            add("cgpa", "CGPA", f"{_fmt(need)}+" + (f" (or {_fmt(either_pct)}%)" if either_pct else ""), _fmt(cgpa), met)
        elif ug_pct is not None:
            est = ug_pct / CGPA_TO_PCT
            met = None if abs(est - need) < 0.3 else est >= need
            add("cgpa", "CGPA", f"{_fmt(need)}+", f"≈{est:.1f} (from {_fmt(ug_pct)}%)", met,
                "Estimated with percentage ÷ 9.5; your university's conversion may differ." + (" Too close to call." if met is None else ""))
        else:
            add("cgpa", "CGPA", f"{_fmt(need)}+", None, None, "Add your CGPA to check.")
    for lv, need in (crit.get("pct") or {}).items():
        if lv == "ug" and crit.get("cgpa_min") and crit.get("cgpa_or_pct"):
            continue  # already covered by the CGPA-or-percentage row
        key = {"10th": "percentage_10", "12th": "percentage_12", "ug": "ug_percentage"}[lv]
        yours = a.get(key)
        label = f"{LEVELS[lv].capitalize()} marks"
        if yours is not None:
            add(key, label, f"{_fmt(need)}%+", f"{_fmt(yours)}%", yours >= need, evidence_key="pct")
        elif lv == "ug" and cgpa is not None:
            est = cgpa * CGPA_TO_PCT
            met = None if abs(est - need) < 3 else est >= need
            add(key, label, f"{_fmt(need)}%+", f"≈{est:.0f}% (from CGPA {_fmt(cgpa)})", met,
                "Estimated with CGPA × 9.5; your university's conversion may differ." + (" Too close to call." if met is None else ""), "pct")
        else:
            add(key, label, f"{_fmt(need)}%+", None, None, f"Add your {LEVELS[lv]} percentage to check.", "pct")
    if crit.get("max_active_backlogs") is not None:
        need, yours = crit["max_active_backlogs"], a.get("active_backlogs")
        add("active_backlogs", "Active backlogs", "None allowed" if need == 0 else f"At most {need}", None if yours is None else str(yours),
            None if yours is None else yours <= need, "" if yours is not None else "Add your active backlogs to check.", "backlogs")
    if crit.get("max_backlog_history") is not None:
        need, yours = crit["max_backlog_history"], a.get("backlog_history")
        add("backlog_history", "Backlog history", "No backlogs ever" if need == 0 else f"At most {need}", None if yours is None else str(yours),
            None if yours is None else yours <= need, "" if yours is not None else "Add how many backlogs you've ever had to check.", "backlogs")
    if crit.get("years"):
        yrs, yours = crit["years"], a.get("graduation_year")
        add("graduation_year", "Passing-out batch", ", ".join(str(y) for y in yrs), None if yours is None else str(yours),
            None if yours is None else int(yours) in yrs, "" if yours is not None else "Add your graduation year to check.", "years")
    if crit.get("branches"):
        brs, yours = crit["branches"], a.get("branch")
        add("branch", "Branch", ", ".join(BRANCH_LABELS.get(b, b) for b in brs), BRANCH_LABELS.get(yours, yours) if yours else None,
            None if not yours else yours in brs, "" if yours else "Add your branch to check.", "branches")
    if crit.get("max_gap_years") is not None:
        need, yours = crit["max_gap_years"], a.get("gap_years")
        add("gap_years", "Education gap", "No gap" if need == 0 else f"At most {_fmt(need)} year(s)", None if yours is None else f"{_fmt(yours)} year(s)",
            None if yours is None else yours <= need, "" if yours is not None else "Add any gap in your education to check.", "gap")
    from_resume = set(a.get("from_resume") or [])
    for r in out:
        if r["key"] in from_resume and r["yours"] is not None:
            r["note"] = (r["note"] + " " if r["note"] else "") + "Taken from your resume; confirm it in your academic details."
    return out


def summarize(checks: list[dict]) -> dict:
    if not checks:
        return {"status": "no_criteria", "failed": [], "unknown": []}
    failed = [c for c in checks if c["met"] is False]
    unknown = [c for c in checks if c["met"] is None]
    status = "not_eligible" if failed else ("needs_info" if unknown else "eligible")
    return {"status": status, "failed": [c["key"] for c in failed], "unknown": [c["key"] for c in unknown]}


def gap_text(c: dict) -> str:
    return f"{c['label']}: needs {c['required']}, you have {c['yours']}."
