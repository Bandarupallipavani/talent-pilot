"""Conversion between CandidateProfile ORM rows and the plain profile dict used by the engines."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    CandidateProfile,
    Certification,
    Education,
    Experience,
    Project,
    Student,
    StudentSkill,
)
from app.services import embeddings
from app.services.resume_parser import assess_completeness
from app.services import skills_taxonomy as tax
from app.services.text import candidate_functions, fields_of_study


def profile_to_dict(p: CandidateProfile | None) -> dict:
    if p is None:
        return {}
    return {
        "full_name": p.full_name, "email": p.email, "phone": p.phone, "location": p.location, "links": p.links or {},
        "headline": p.headline, "summary": p.summary, "highest_degree": p.highest_degree,
        "total_experience_months": p.total_experience_months, "preferred_titles": p.preferred_titles or [],
        "career_interests": p.career_interests or [], "soft_skills": p.soft_skills or [],
        "missing_sections": p.missing_sections or [], "completeness": p.completeness,
        "skills": [{"skill": s.skill, "category": s.category, "evidence": s.evidence, "source": s.source}
                   for s in p.skills],
        "education": [{"institution": e.institution, "degree": e.degree, "degree_level": e.degree_level,
                       "field": e.field, "start_year": e.start_year, "end_year": e.end_year, "grade": e.grade}
                      for e in p.education],
        "experience": [{"company": e.company, "title": e.title, "kind": e.kind,
                        "start": e.start.isoformat() if e.start else None, "end": e.end.isoformat() if e.end else None,
                        "is_current": e.is_current, "months": e.months, "bullets": e.bullets or []}
                       for e in sorted(p.experiences, key=lambda x: x.start or date.min, reverse=True)],
        "projects": [{"name": x.name, "description": x.description, "technologies": x.technologies or [], "url": x.url}
                     for x in p.projects],
        "certifications": [{"name": c.name, "issuer": c.issuer, "year": c.year} for c in p.certifications],
        "extraction_method": p.extraction_method,
    }


async def get_profile(db: AsyncSession, student_id) -> CandidateProfile | None:
    return (await db.execute(select(CandidateProfile).where(CandidateProfile.student_id == student_id))).scalar_one_or_none()


async def upsert_profile(db: AsyncSession, student: Student, data: dict, *, resume_id=None, method: str = "rules",
                         keep_user_skills: bool = True) -> CandidateProfile:
    prof = await get_profile(db, student.id)
    user_skills: list[StudentSkill] = []
    if prof is None:
        # Keep the new profile pending (no flush) until its collections are assigned: touching an unloaded
        # collection on a flushed row would trigger an implicit lazy load, which async sessions forbid.
        prof = CandidateProfile(student_id=student.id, education=[], skills=[], certifications=[], projects=[], experiences=[])
        db.add(prof)
    else:
        # Explicitly (re)load the collections we replace below, so orphan deletion never needs a lazy load.
        await db.refresh(prof, ["skills", "education", "certifications", "projects", "experiences"])
        if keep_user_skills:
            user_skills = [s for s in prof.skills if s.source == "user"]
    for k in ("full_name", "email", "phone", "location", "headline", "summary", "highest_degree"):
        setattr(prof, k, data.get(k))
    prof.links = data.get("links") or {}
    prof.total_experience_months = int(data.get("total_experience_months") or 0)
    prof.preferred_titles = data.get("preferred_titles") or []
    prof.career_interests = data.get("career_interests") or []
    prof.soft_skills = data.get("soft_skills") or []
    prof.extraction_method = method
    if resume_id:
        prof.source_resume_id = resume_id
    prof.education = [Education(**{k: e.get(k) for k in ("institution", "degree", "degree_level", "field",
                                                          "start_year", "end_year", "grade")})
                      for e in data.get("education", [])]
    seen = set()
    skills = []
    for s in data.get("skills", []):
        if s["skill"] in seen:
            continue
        seen.add(s["skill"])
        skills.append(StudentSkill(skill=s["skill"], category=s.get("category", "technical"),
                                   evidence=s.get("evidence", []), source="resume"))
    for us in user_skills:
        if us.skill not in seen:
            skills.append(StudentSkill(skill=us.skill, category=us.category, evidence=us.evidence, source="user"))
    prof.skills = skills
    prof.certifications = [Certification(name=c["name"], issuer=c.get("issuer"), year=c.get("year"))
                           for c in data.get("certifications", [])]
    prof.projects = [Project(name=x["name"], description=x.get("description"), technologies=x.get("technologies", []),
                             url=x.get("url")) for x in data.get("projects", [])]
    prof.experiences = [Experience(company=e.get("company"), title=e.get("title"), kind=e.get("kind", "job"),
                                   start=date.fromisoformat(e["start"]) if e.get("start") else None,
                                   end=date.fromisoformat(e["end"]) if e.get("end") else None,
                                   is_current=bool(e.get("is_current")), months=int(e.get("months") or 0),
                                   bullets=e.get("bullets", [])) for e in data.get("experience", [])]
    full = profile_to_dict(prof) | {"skills": data.get("skills", []), "education": data.get("education", []),
                                    "experience": data.get("experience", []), "projects": data.get("projects", []),
                                    "certifications": data.get("certifications", [])}
    prof.missing_sections, prof.completeness = assess_completeness(full)
    vec = await embeddings.embed([embeddings.profile_text(full)])
    prof.embedding = vec[0] if vec else None
    await db.flush()
    return prof


def candidate_facts(prof_dict: dict, preferences: dict | None = None, embedding=None, academics: dict | None = None):
    from app.services.eligibility import effective_academics
    from app.services.matching import CandidateFacts

    fields = []
    for e in prof_dict.get("education", []):
        fields += fields_of_study(f"{e.get('degree') or ''} {e.get('field') or ''}")
    intern = sum(e.get("months") or 0 for e in prof_dict.get("experience", []) if e.get("kind") == "internship")
    return CandidateFacts(
        skills={s["skill"] for s in prof_dict.get("skills", [])}, degree_level=prof_dict.get("highest_degree"),
        fields=sorted(set(fields)), experience_months=prof_dict.get("total_experience_months") or 0,
        internship_months=min(intern, prof_dict.get("total_experience_months") or 0),
        certifications=[c["name"] for c in prof_dict.get("certifications", [])],
        location=prof_dict.get("location"), embedding=embedding, preferences=preferences or {},
        academics=effective_academics(academics, prof_dict),
        functions=candidate_functions(
            [*((preferences or {}).get("titles") or []), *prof_dict.get("preferred_titles", []),
             *(e.get("title") for e in prof_dict.get("experience", []) if e.get("kind") != "internship")],
            [s.get("category") or tax.category(s["skill"]) for s in prof_dict.get("skills", [])]),
    )
