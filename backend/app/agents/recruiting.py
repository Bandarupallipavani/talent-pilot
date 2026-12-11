"""Agent 7 — AI Candidate Matching; Agent 8 — HR Communication."""
import re
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentSpec, RunContext, action, register
from app.agents.profile_io import candidate_facts, profile_to_dict
from app.models import (
    CandidateProfile,
    CandidateShortlist,
    Company,
    EmailDraft,
    HiringRequirement,
    HRContact,
    Student,
    StudentConsent,
    User,
)
from app.services import embeddings
from app.services import skills_taxonomy as tax
from app.services.jd_analyzer import analyze_job
from app.services.matching import RequirementFacts, match
from app.services.text import job_function, seniority_from_title

MATCHING = register(AgentSpec(
    key="candidate_matching", name="AI Candidate Matching Agent",
    description="Extracts structured hiring requirements and ranks the agency's student database with transparent "
                "scores. Candidates missing any mandatory requirement are never marked eligible.",
    tools=["requirement_extractor", "explainable_matcher", "local_embeddings", "ranking"],
    permissions=["students:agency:read", "shortlist:agency:write"],
))
HR = register(AgentSpec(
    key="hr_communication", name="HR Communication Agent",
    description="Drafts personalized outreach and follow-ups to HR contacts with candidate profiles. Sends only "
                "after agency approval AND each included student's consent to share with that employer.",
    tools=["email_templates", "candidate_profile_builder", "consent_checker", "smtp_or_gmail_send", "response_tracking"],
    permissions=["hr:agency", "email:org:send"],
    human_approval=["send_email", "share_candidate_profile"],
))


def extract_requirement(title: str, text: str) -> dict:
    a = analyze_job(title, text)
    locs = re.findall(r"\b(Hyderabad|Bengaluru|Bangalore|Chennai|Pune|Mumbai|Delhi|NCR|Noida|Gurugram|Gurgaon|Kolkata|"
                      r"Ahmedabad|Kochi|Coimbatore|Remote)\b", text, re.I)
    openings = re.search(r"(\d{1,3})\s*(openings|positions|vacancies|candidates|hires|nos?\.?)\b", text, re.I)
    salary = re.search(r"((?:₹|rs\.?|inr|\$|usd)\s?[\d,.]+\s*(?:-|–|to)\s*(?:₹|rs\.?|inr|\$)?\s?[\d,.]+\s*(?:lpa|lakhs?|k|per annum|pa)?|"
                       r"[\d.]+\s*(?:-|–|to)\s*[\d.]+\s*lpa)", text, re.I)
    mode = "remote" if re.search(r"\bremote\b", text, re.I) else ("hybrid" if re.search(r"\bhybrid\b", text, re.I) else None)
    return {
        "required_skills": a["required_skills"], "preferred_skills": a["preferred_skills"],
        "min_degree": a["education"]["min_level"], "fields_of_study": a["education"]["fields"],
        "min_experience_years": a["experience"]["min_years"], "max_experience_years": a["experience"]["max_years"],
        "certifications": a["certifications"], "locations": sorted({loc.title() for loc in locs}),
        "work_mode": mode, "openings": int(openings.group(1)) if openings else 1,
        "salary_text": salary.group(0) if salary else None, "other_criteria": a["eligibility"],
    }


def requirement_facts(r: HiringRequirement, emb=None) -> RequirementFacts:
    return RequirementFacts(
        title=r.title, required_skills=[tax.normalize_skill(s) for s in r.required_skills],
        preferred_skills=[tax.normalize_skill(s) for s in r.preferred_skills], min_degree=r.min_degree,
        fields=r.fields_of_study or [], min_years=r.min_experience_years, max_years=r.max_experience_years,
        certifications=r.certifications or [], location=", ".join(r.locations or []) or None, work_mode=r.work_mode,
        embedding=emb, strict_required=True, seniority=seniority_from_title(r.title), function=job_function(r.title),
    )


@action("candidate_matching", "match_requirement")
async def match_requirement(ctx: RunContext, requirement_id, agency_org_id) -> dict:
    db: AsyncSession = ctx.db
    req = await db.get(HiringRequirement, requirement_id)
    if req is None or (req.org_id != agency_org_id and req.shared_with_org_id != agency_org_id):
        raise PermissionError("requirement not accessible")
    emb = await embeddings.embed([embeddings.job_text(req.title, req.raw_text or " ".join(req.required_skills))])
    rf = requirement_facts(req, emb[0] if emb else None)
    students = (await db.execute(select(Student).where(Student.agency_org_id == agency_org_id,
                                                       Student.placement_status != "placed"))).scalars().all()
    results = []
    for st in students:
        prof = (await db.execute(select(CandidateProfile).where(CandidateProfile.student_id == st.id))).scalar_one_or_none()
        if prof is None:
            continue
        pd = profile_to_dict(prof)
        cf = candidate_facts(pd, {}, prof.embedding)
        locs = [loc.lower() for loc in req.locations or []]
        m = match(cf, rf)
        if locs and req.work_mode != "remote" and "remote" not in locs:
            pref_locs = [loc.lower() for loc in (st.preferences or {}).get("locations", [])] + [(st.location or prof.location or "").lower()]
            if not any(loc and any(loc in x or x in loc for x in locs) for loc in pref_locs):
                m["explanation"].append(f"Location: requirement is {', '.join(req.locations)}; candidate is based in "
                                        f"{st.location or prof.location or 'unknown'} (check willingness to relocate).")
        results.append((st, m))
    results.sort(key=lambda x: (not x[1]["eligible"], -x[1]["overall"]))
    now = datetime.now(UTC)
    for rank, (st, m) in enumerate(results, start=1):
        vals = dict(score=m["overall"], eligible=m["eligible"], mandatory_gaps=m["mandatory_gaps"], rank=rank,
                    explanation=m["explanation"],
                    breakdown={k: m[k] for k in ("skills_score", "education_score", "experience_score", "semantic_score",
                                                 "matched_skills", "missing_required", "missing_preferred", "recommendation")})
        stmt = pg_insert(CandidateShortlist).values(requirement_id=req.id, student_id=st.id, org_id=agency_org_id,
                                                    status="matched", created_at=now, updated_at=now, **vals)
        stmt = stmt.on_conflict_do_update(index_elements=["requirement_id", "student_id"], set_={**vals, "updated_at": now})
        await db.execute(stmt)
    await db.flush()
    return {"ranked": len(results), "eligible": sum(1 for _, m in results if m["eligible"])}


async def consent_granted(db: AsyncSession, student_id, agency_org_id, requirement_id=None, company_id=None) -> StudentConsent | None:
    q = select(StudentConsent).where(StudentConsent.student_id == student_id, StudentConsent.grantee_org_id == agency_org_id,
                                     StudentConsent.scope == "share_with_employer", StudentConsent.status == "granted")
    rows = (await db.execute(q)).scalars().all()
    now = datetime.now(UTC)
    for c in rows:
        if c.expires_at and c.expires_at < now:
            continue
        if (requirement_id and c.requirement_id == requirement_id) or (company_id and c.company_id == company_id):
            return c
    return None


def candidate_brief(pd: dict, sl: CandidateShortlist) -> str:
    """Profile summary shared with employers. Contact details are intentionally excluded (the agency mediates)."""
    deg = next((e for e in pd.get("education", []) if e.get("degree")), {})
    yrs = (pd.get("total_experience_months") or 0) / 12
    lines = [f"Candidate: {pd.get('full_name') or 'Candidate'}",
             f"Education: {deg.get('degree') or pd.get('highest_degree') or 'n/a'}" + (f", {deg.get('institution')}" if deg.get("institution") else "")
             + (f" ({deg.get('end_year')})" if deg.get("end_year") else ""),
             f"Experience: {yrs:.1f} years" + (" (incl. internships)" if any(e.get('kind') == 'internship' for e in pd.get('experience', [])) else ""),
             f"Matching skills: {', '.join(sl.breakdown.get('matched_skills', [])[:10]) or 'n/a'}",
             f"Match score: {sl.score:.0f}% (requirements met: {'yes' if sl.eligible else 'no'})"]
    if pd.get("projects"):
        lines.append("Key project: " + pd["projects"][0]["name"])
    return "\n".join(lines)


@action("hr_communication", "draft_outreach")
async def draft_outreach(ctx: RunContext, requirement_id, shortlist_ids: list, agency_org_id, sender_name: str) -> dict:
    db = ctx.db
    req = await db.get(HiringRequirement, requirement_id)
    if req is None or req.org_id != agency_org_id and req.shared_with_org_id != agency_org_id:
        raise PermissionError("requirement not accessible")
    contact = await db.get(HRContact, req.hr_contact_id) if req.hr_contact_id else None
    if contact is None or contact.org_id != agency_org_id:
        raise ValueError("Attach an HR contact (from your agency's contacts) to this requirement first")
    if contact.status == "do_not_contact":
        raise ValueError(f"{contact.name} is marked do-not-contact; outreach is blocked")
    company = await db.get(Company, req.company_id) if req.company_id else None
    sls = (await db.execute(select(CandidateShortlist).where(CandidateShortlist.id.in_(shortlist_ids),
                                                             CandidateShortlist.org_id == agency_org_id))).scalars().all()
    blocked, briefs, student_ids = [], [], []
    for sl in sls:
        if not sl.eligible:
            blocked.append({"shortlist_id": str(sl.id), "reason": "Does not meet mandatory requirements"})
            continue
        if not await consent_granted(db, sl.student_id, agency_org_id, req.id, req.company_id):
            blocked.append({"shortlist_id": str(sl.id), "reason": "Student consent to share with this employer not granted"})
            continue
        prof = (await db.execute(select(CandidateProfile).where(CandidateProfile.student_id == sl.student_id))).scalar_one()
        briefs.append(candidate_brief(profile_to_dict(prof), sl))
        student_ids.append(str(sl.student_id))
    if not briefs:
        return {"draft_id": None, "blocked": blocked}
    first = contact.name.split()[0] if contact.name else "there"
    body = (f"Hi {first},\n\nThank you for sharing the {req.title} requirement"
            + (f" at {company.name}" if company else "") + f". Based on the criteria, we have shortlisted "
            f"{len(briefs)} candidate{'s' if len(briefs) > 1 else ''} who meet the mandatory requirements:\n\n"
            + "\n\n".join(f"{i + 1}.\n{b}" for i, b in enumerate(briefs))
            + "\n\nEach candidate has consented to their profile being shared with you for this role. Detailed resumes "
              "are available on request, and we can coordinate interviews at your convenience.\n\n"
              f"Best regards,\n{sender_name}")
    d = EmailDraft(org_id=agency_org_id, created_by=ctx.user_id, kind="hr_outreach", to_addr=contact.email,
                   subject=f"Candidates for {req.title}" + (f" — {company.name}" if company else ""), body=body,
                   requirement_id=req.id, hr_contact_id=contact.id, student_ids=student_ids, status="pending_approval")
    db.add(d)
    await db.flush()
    return {"draft_id": str(d.id), "candidates": len(briefs), "blocked": blocked}


@action("hr_communication", "draft_follow_up")
async def draft_follow_up(ctx: RunContext, requirement_id, agency_org_id, sender_name: str) -> dict:
    db = ctx.db
    req = await db.get(HiringRequirement, requirement_id)
    if req is None or req.org_id != agency_org_id:
        raise PermissionError("requirement not accessible")
    contact = await db.get(HRContact, req.hr_contact_id) if req.hr_contact_id else None
    if not contact or contact.org_id != agency_org_id:
        raise ValueError("No HR contact on this requirement")
    if contact.status == "do_not_contact":
        raise ValueError(f"{contact.name} is marked do-not-contact; follow-up is blocked")
    d = EmailDraft(org_id=agency_org_id, created_by=ctx.user_id, kind="hr_follow_up", to_addr=contact.email,
                   subject=f"Following up: candidates for {req.title}",
                   body=(f"Hi {contact.name.split()[0]},\n\nI wanted to follow up on the candidates we shared for the "
                         f"{req.title} role. Could you let us know if any profiles are of interest, or if you'd like to "
                         f"schedule interviews? Happy to share more details.\n\nBest regards,\n{sender_name}"),
                   requirement_id=req.id, hr_contact_id=contact.id, status="pending_approval")
    db.add(d)
    await db.flush()
    return {"draft_id": str(d.id)}


async def student_user(db: AsyncSession, student_id) -> User:
    st = await db.get(Student, student_id)
    return await db.get(User, st.user_id)
