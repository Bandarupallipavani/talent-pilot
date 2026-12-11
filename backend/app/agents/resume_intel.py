"""Agent 1 — Resume Intelligence."""
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentSpec, RunContext, action, llm_allowed, register
from app.agents.profile_io import upsert_profile
from app.models import Resume, Student
from app.services import documents, llm, storage
from app.services import skills_taxonomy as tax
from app.services.events import notify, usage
from app.services.resume_parser import parse_resume

SPEC = register(AgentSpec(
    key="resume_intelligence", name="Resume Intelligence Agent",
    description="Scans and parses PDF/DOCX resumes into structured candidate profiles with evidence for every skill.",
    tools=["malware_scan", "pdf_docx_text_extraction", "section_parser", "skill_taxonomy", "llm_enrichment",
           "local_embeddings"],
    permissions=["resume:own:read", "profile:own:write"],
))

ENRICH_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "description": "Candidate's own summary text if present, else empty"},
        "preferred_titles": {"type": "array", "items": {"type": "string"}},
        "career_interests": {"type": "array", "items": {"type": "string"}},
        "soft_skills": {"type": "array", "items": {"type": "string"}},
        "additional_skills": {"type": "array", "items": {
            "type": "object", "properties": {"skill": {"type": "string"}, "quote": {"type": "string"}}}},
    },
}


@action("resume_intelligence", "process_resume")
async def process_resume(ctx: RunContext, resume_id) -> dict:
    db: AsyncSession = ctx.db
    resume = await db.get(Resume, resume_id)
    if resume is None:
        raise ValueError("resume not found")
    student = await db.get(Student, resume.student_id)
    data = storage.get(resume.storage_key)

    resume.status = "scanning"
    result = documents.scan(data, resume.mime_type)
    resume.scan_result = f"{result.engine}: {result.detail}"
    if not result.clean:
        resume.status = "rejected"
        resume.error = "File failed the security scan and was not processed."
        storage.delete(resume.storage_key)
        await notify(db, student.user_id, "resume", "Resume rejected by security scan", result.detail, priority="high")
        return {"status": "rejected", "reason": result.detail}
    try:
        text = documents.extract_text(data, resume.mime_type)
    except documents.RejectedFile as e:
        resume.status = "failed"
        resume.error = str(e)
        await notify(db, student.user_id, "resume", "We couldn't read your resume", str(e), priority="high")
        return {"status": "failed", "reason": str(e)}

    parsed = parse_resume(text)
    method = "rules"
    if await llm_allowed(db, SPEC.key):
        try:
            res = await llm.structured(
                "You extract facts from resumes. Only report items that literally appear in the resume. For each "
                "additional skill, include the exact quote from the resume that shows it.",
                "Extract summary, preferred job titles, career interests, soft skills and any technical skills "
                "missing from this list: " + ", ".join(s["skill"] for s in parsed["skills"]) + "\n\n"
                + llm.wrap_untrusted("resume", text),
                ENRICH_SCHEMA, effort="low")
            ctx.used_llm(res)
            method = "hybrid"
            d = res.data
            low = text.lower()
            for item in d.get("additional_skills", [])[:30]:
                # Accept only skills whose quote really occurs in the resume (anti-hallucination check).
                if item.get("quote") and item["quote"].lower()[:80] in low:
                    name = tax.normalize_skill(item["skill"])
                    if name not in {s["skill"] for s in parsed["skills"]}:
                        parsed["skills"].append({"skill": name, "category": tax.category(name), "evidence": ["llm_quote"]})
            if not parsed.get("summary") and d.get("summary") and d["summary"].lower()[:60] in low:
                parsed["summary"] = d["summary"]
            parsed["preferred_titles"] = list(dict.fromkeys(parsed["preferred_titles"] + d.get("preferred_titles", [])))[:8]
            parsed["career_interests"] = list(dict.fromkeys(parsed["career_interests"] + d.get("career_interests", [])))[:10]
            parsed["soft_skills"] = sorted(set(parsed["soft_skills"]) | {s for s in d.get("soft_skills", []) if s.lower() in low})
            await usage(db, "llm", org_id=ctx.org_id, user_id=ctx.user_id, agent=SPEC.key,
                        input_tokens=res.input_tokens, output_tokens=res.output_tokens)
        except llm.LLMUnavailable:
            method = "rules"

    resume.parsed_text = text
    resume.sections = {"found": parsed.get("sections_found", [])}
    resume.status = "parsed"
    prof = await upsert_profile(db, student, parsed, resume_id=resume.id, method=method)
    await usage(db, "resume_parse", org_id=ctx.org_id, user_id=ctx.user_id, agent=SPEC.key)
    await notify(db, student.user_id, "resume", "Resume analyzed",
                 f"Found {len(parsed['skills'])} skills, {len(parsed['education'])} education entries, "
                 f"{len(parsed['projects'])} projects. Profile completeness: {prof.completeness}%.",
                 data={"resume_id": str(resume.id), "link": "/student/resumes"})
    return {"status": "parsed", "skills": len(parsed["skills"]), "completeness": prof.completeness, "method": method}
