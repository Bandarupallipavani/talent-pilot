"""Explainable candidate <-> requirement matching, used for both student job matches and agency
candidate ranking. All sub-scores are 0..100 and every number is accompanied by a reason."""
from dataclasses import dataclass, field

import numpy as np

from app.services import eligibility
from app.services import skills_taxonomy as tax
from app.services.text import DEGREE_LEVELS, FUNCTION_LABELS, functions_compatible

WEIGHTS = {"skills": 0.45, "experience": 0.20, "education": 0.15, "semantic": 0.10, "preference": 0.10}
# When a posting lists no recognizable skills, education/experience/preference defaults would otherwise dominate
# (a Recruiter role would look like a 95% fit for a developer). Similarity carries the weight instead.
WEIGHTS_NO_SKILLS = {"experience": 0.20, "education": 0.15, "semantic": 0.55, "preference": 0.10}
# Cosine -> 0..100 calibration for BAAI/bge-small-en-v1.5 (measured on live postings vs. a developer profile:
# unrelated roles such as sales/legal/recruiting land at 0.54-0.69, relevant engineering roles at 0.70-0.78).
# Re-calibrate if EMBEDDING_MODEL changes.
SEMANTIC_FLOOR, SEMANTIC_SPAN = 0.60, 0.20
# Below this similarity a posting with no recognizable skills is treated as unrelated to the profile.
UNRELATED_SEMANTIC = 40.0
# Minimum years implied by seniority words in a title when the posting states no number.
INFERRED_MIN_YEARS = {"mid": 2.0, "senior": 4.0, "lead": 6.0}


@dataclass
class CandidateFacts:
    skills: set[str]
    degree_level: str | None
    fields: list[str]
    experience_months: int
    internship_months: int = 0
    certifications: list[str] = field(default_factory=list)
    location: str | None = None
    embedding: list[float] | None = None
    preferences: dict = field(default_factory=dict)
    # Job-function families the candidate targets (text.candidate_functions); empty = unknown.
    functions: set[str] = field(default_factory=set)
    # CGPA, percentages, backlogs, graduation year, branch, gap (services.eligibility.effective_academics).
    academics: dict = field(default_factory=dict)


@dataclass
class RequirementFacts:
    title: str
    required_skills: list[str]
    preferred_skills: list[str]
    min_degree: str | None = None
    fields: list[str] = field(default_factory=list)
    equivalent_experience_ok: bool = False
    min_years: float | None = None
    max_years: float | None = None
    certifications: list[str] = field(default_factory=list)
    location: str | None = None
    work_mode: str | None = None
    employment_type: str | None = None
    embedding: list[float] | None = None
    # When True (agency/HR requirements), every required skill is mandatory.
    strict_required: bool = False
    # Seniority implied by the title (text.seniority_from_title): fresher | junior | senior | lead | None
    seniority: str | None = None
    # Job-function family of the role (text.job_function), e.g. engineering | recruiting | sales
    function: str | None = None
    # Academic cut-offs from the posting (services.eligibility.parse_criteria); empty = none stated.
    academic: dict = field(default_factory=dict)


def cosine(a, b) -> float | None:
    if a is None or b is None:
        return None
    va, vb = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    na, nb = np.linalg.norm(va), np.linalg.norm(vb)
    if na == 0 or nb == 0:
        return None
    return float(va @ vb / (na * nb))


def score_skills(c: CandidateFacts, r: RequirementFacts) -> tuple[float | None, dict]:
    have = c.skills
    matched, related, missing_req, missing_pref = [], [], [], []
    total = credit = 0.0
    for s in r.required_skills:
        total += 1.0
        if s in have:
            credit += 1.0
            matched.append(s)
        elif tax.RELATED.get(s, set()) & have:
            credit += 0.4
            related.append({"required": s, "have": sorted(tax.RELATED[s] & have)})
            missing_req.append(s)
        else:
            missing_req.append(s)
    for s in r.preferred_skills:
        total += 0.5
        if s in have:
            credit += 0.5
            matched.append(s)
        elif tax.RELATED.get(s, set()) & have:
            credit += 0.2
            missing_pref.append(s)
        else:
            missing_pref.append(s)
    if total == 0:
        return None, {"matched": [], "related": [], "missing_required": [], "missing_preferred": []}
    req_cov = (len([s for s in r.required_skills if s in have]) / len(r.required_skills)) if r.required_skills else 1.0
    return round(100 * credit / total, 1), {"matched": matched, "related": related, "missing_required": missing_req,
                                            "missing_preferred": missing_pref, "required_coverage": round(req_cov, 3)}


def score_education(c: CandidateFacts, r: RequirementFacts) -> tuple[float, str, bool]:
    """Returns (score, reason, is_hard_gap)."""
    if not r.min_degree:
        return 100.0, "No specific degree requirement stated.", False
    need = DEGREE_LEVELS.get(r.min_degree, 0)
    have = DEGREE_LEVELS.get(c.degree_level or "none", 0)
    field_ok = (not r.fields) or any(f in r.fields for f in c.fields) or not c.fields
    if have >= need:
        if field_ok:
            return 100.0, f"Meets the {r.min_degree} degree requirement.", False
        return 75.0, f"Has a {c.degree_level} degree, but in a different field than requested ({', '.join(r.fields)}).", False
    if r.equivalent_experience_ok:
        return 55.0, f"Below the {r.min_degree} requirement, but the posting accepts equivalent experience.", False
    if c.degree_level is None:
        return 40.0, f"Requires a {r.min_degree} degree; no degree detected in the profile.", True
    return 25.0, f"Requires a {r.min_degree} degree; candidate's highest is {c.degree_level}.", True


def score_experience(c: CandidateFacts, r: RequirementFacts) -> tuple[float, str, bool]:
    years = (c.experience_months - c.internship_months + 0.5 * c.internship_months) / 12
    min_years, inferred = r.min_years, False
    if min_years is None and r.seniority in INFERRED_MIN_YEARS:
        min_years, inferred = INFERRED_MIN_YEARS[r.seniority], True
    if min_years is None:
        return 100.0, "No minimum experience stated.", False
    if min_years <= 0.5:
        return 100.0, "Open to freshers / entry level.", False
    basis = f"~{min_years:g}+ yrs (inferred from the {r.seniority}-level job title; the posting states no number)" if inferred \
        else f"{min_years:g}+ yrs required"
    if years >= min_years:
        if r.max_years is not None and years > r.max_years + 3:
            return 80.0, f"{years:.1f} yrs exceeds the {r.max_years:g}-yr upper range (may be over-qualified).", False
        return 100.0, f"{years:.1f} yrs meets {basis}.", False
    ratio = years / min_years
    hard = (min_years - years) > 1.0
    return round(max(0.0, ratio) * 100, 1), f"{years:.1f} yrs vs {basis}.", hard


def score_preferences(c: CandidateFacts, r: RequirementFacts) -> tuple[float, list[str]]:
    p = c.preferences or {}
    notes, score, checks = [], 0.0, 0
    modes = p.get("work_modes") or []
    if modes and r.work_mode:
        checks += 1
        if r.work_mode in modes:
            score += 1
        else:
            notes.append(f"Work mode is {r.work_mode}; you prefer {', '.join(modes)}.")
    locs = [loc.lower() for loc in p.get("locations") or []]
    if locs and r.location:
        checks += 1
        if r.work_mode == "remote" or any(loc in r.location.lower() for loc in locs):
            score += 1
        else:
            notes.append(f"Location {r.location} is outside your preferred locations.")
    types = p.get("employment_types") or []
    if types and r.employment_type:
        checks += 1
        if r.employment_type in types:
            score += 1
        else:
            notes.append(f"Employment type is {r.employment_type.replace('_', ' ')}.")
    return (100.0 if checks == 0 else round(100 * score / checks, 1)), notes


def match(c: CandidateFacts, r: RequirementFacts) -> dict:
    skills_score, sk = score_skills(c, r)
    edu_score, edu_reason, edu_hard = score_education(c, r)
    exp_score, exp_reason, exp_hard = score_experience(c, r)
    pref_score, pref_notes = score_preferences(c, r)
    sim = cosine(c.embedding, r.embedding)
    semantic = None if sim is None else round(max(0.0, min(1.0, (sim - SEMANTIC_FLOOR) / SEMANTIC_SPAN)) * 100, 1)

    parts = {"skills": skills_score, "experience": exp_score, "education": edu_score,
             "semantic": semantic, "preference": pref_score}
    weights = WEIGHTS if skills_score is not None else WEIGHTS_NO_SKILLS
    wsum = sum(weights.get(k, 0) for k, v in parts.items() if v is not None)
    overall = round(sum(weights.get(k, 0) * v for k, v in parts.items() if v is not None) / wsum, 1) if wsum else 0.0
    unverifiable = skills_score is None
    if unverifiable and semantic is None:
        overall = min(overall, 50.0)  # nothing role-specific to compare against

    gaps: list[str] = []
    function_mismatch = not functions_compatible(c.functions, r.function)
    if function_mismatch:
        # Shared keywords (a technical recruiter's posting names Python) must not make an unrelated role rank highly.
        overall = min(overall, 40.0)
        have = ", ".join(sorted(FUNCTION_LABELS.get(f, f) for f in c.functions))
        gaps.append(f"This is a {FUNCTION_LABELS.get(r.function, r.function)} role; your profile points to {have}. "
                    "Add matching target titles in your preferences if you want roles like this.")
    if edu_hard:
        gaps.append(edu_reason)
    if exp_hard:
        gaps.append(exp_reason)
    if r.strict_required:
        missing_mandatory = [s for s in r.required_skills if s not in c.skills]
        if missing_mandatory:
            gaps.append("Missing mandatory skills: " + ", ".join(missing_mandatory))
    elif r.required_skills and sk.get("required_coverage", 1) < 0.5:
        gaps.append(f"Covers only {round(100 * sk['required_coverage'])}% of required skills.")
    missing_certs = []
    if r.strict_required and r.certifications:
        have = " ".join(c.certifications).lower()
        missing_certs = [x for x in r.certifications if x.lower() not in have]
        if missing_certs:
            gaps.append("Missing required certifications: " + ", ".join(missing_certs))
    # Academic cut-offs: a definite miss is a mandatory gap; an unknown (detail not given) is only a note.
    academic_checks = eligibility.evaluate(r.academic, c.academics)
    gaps.extend(eligibility.gap_text(x) for x in academic_checks if x["met"] is False)
    unknown_academic = [x for x in academic_checks if x["met"] is None]
    eligible = not gaps

    unrelated = function_mismatch or (unverifiable and (semantic is None or semantic < UNRELATED_SEMANTIC))
    if not eligible or unrelated:
        rec = "stretch" if overall >= 60 and not r.strict_required and not unrelated else "not_suitable"
    elif overall >= 80 and not unverifiable:
        rec = "strong_match"
    elif overall >= 65:
        rec = "good_match"
    elif overall >= 50:
        rec = "stretch"
    else:
        rec = "not_suitable"

    expl: list[str] = []
    if skills_score is not None:
        expl.append(f"Skills: {len(sk['matched'])} of {len(r.required_skills) + len(r.preferred_skills)} listed skills "
                    f"matched ({skills_score:.0f}%)." + (f" Matched: {', '.join(sk['matched'][:8])}." if sk["matched"] else ""))
        if sk["missing_required"]:
            expl.append("Missing required skills: " + ", ".join(sk["missing_required"][:8]) + ".")
        for rel in sk.get("related", [])[:3]:
            expl.append(f"Transferable: {', '.join(rel['have'])} is related to required {rel['required']}.")
    else:
        expl.append("The posting lists no recognizable skills, so skill fit could not be verified; the score relies mainly on "
                    "profile/description similarity. Read the posting carefully before applying.")
        if unrelated:
            expl.append("This role appears unrelated to your profile.")
    expl.append("Education: " + edu_reason)
    expl.append("Experience: " + exp_reason)
    if semantic is not None:
        expl.append(f"Profile/description similarity: {semantic:.0f}/100.")
    expl.extend(pref_notes)
    if unknown_academic:
        expl.append("Academic criteria we couldn't check: " + "; ".join(f"{x['label']} {x['required']}" for x in unknown_academic)
                    + ". Add your academic details to your profile.")

    return {
        "overall": overall, "skills_score": skills_score if skills_score is not None else 0.0,
        "education_score": edu_score, "experience_score": exp_score, "semantic_score": semantic,
        "preference_score": pref_score, "matched_skills": sk["matched"],
        "missing_required": sk["missing_required"], "missing_preferred": sk["missing_preferred"],
        "mandatory_gaps": gaps, "eligible": eligible, "recommendation": rec, "explanation": expl,
    }


RECOMMENDATION_TEXT = {
    "strong_match": "Strong match — your skills, education and experience align well with this role.",
    "good_match": "Good match — you meet the core requirements; closing the listed skill gaps would strengthen it.",
    "stretch": "Stretch — possible, but there are notable gaps to address before applying.",
    "not_suitable": "Not a good fit right now — essential requirements are not met.",
}
