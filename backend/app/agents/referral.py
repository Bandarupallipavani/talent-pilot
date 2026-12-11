"""Referral & networking agent.

Finds people in the student's *own* network (connections they imported from their LinkedIn data export, or added by
hand) who work at a target company, explains why each is a good person to ask, and drafts a referral request that only
states facts from the student's profile. Every message needs the student's approval:
* LinkedIn: the student sends it from their own account (LinkedIn offers apps no messaging API, and automating the
  site is against its terms), then marks it sent;
* email: sent through the approved-email outbox (Gmail if connected with send access, otherwise SMTP).
Sent requests with no update after 7 days get one follow-up suggestion.
"""
import re
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.agents.base import AgentSpec, RunContext, action, register
from app.agents.profile_io import get_profile
from app.core.security import decrypt
from app.models import Job, JobMatch, JobSkill, NetworkContact, ReferralRequest, Student
from app.services import linkedin
from app.services.events import notify

SPEC = register(AgentSpec(
    key="referral",
    name="Referral & networking agent",
    description="Finds people in the student's own network who work at a target company, explains why each is worth "
                "asking, and drafts a truthful referral request. Nothing is sent without the student's approval; LinkedIn "
                "messages are sent by the student. Suggests one follow-up after 7 days without an update.",
    tools=["network_contacts", "company_matcher", "profile_reader", "message_drafter", "email_outbox"],
    permissions=["read:own_network", "read:profile", "read:jobs", "write:referral_drafts", "send:approved_email"],
    human_approval=["send_referral_request"],
))

FOLLOW_UP_AFTER = timedelta(days=7)
ENGINEERING = {"engineer", "engineering", "developer", "sde", "software", "programmer", "architect", "devops", "sre", "qa",
               "test", "frontend", "backend", "fullstack", "full-stack", "full", "stack", "mobile", "android", "ios", "cloud",
               "platform", "infrastructure", "security"}
DATA = {"data", "ml", "machine", "learning", "ai", "scientist", "analyst", "analytics", "bi"}
DESIGN = {"designer", "design", "ux", "ui", "product"}
RECRUITING = {"recruiter", "recruiting", "recruitment", "talent", "acquisition", "hr", "people", "sourcer", "hiring", "human", "resources"}
SENIOR = {"senior", "sr", "lead", "principal", "staff", "manager", "head", "director", "vp", "architect"}


def _tokens(s: str | None) -> set[str]:
    return set(re.findall(r"[a-z][a-z+#.-]*", (s or "").lower()))


def _family(tokens: set[str]) -> str | None:
    for name, words in (("recruiting", RECRUITING), ("data", DATA), ("engineering", ENGINEERING), ("design", DESIGN)):
        if tokens & words:
            return name
    return None


def rank_contact(position: str | None, job_title: str) -> tuple[int, list[str]]:
    """Score how useful a contact at the right company is for a referral, with the reasons shown to the student."""
    pos, job = _tokens(position), _tokens(job_title)
    score, reasons = 1, ["Works at the company"]
    fam, job_fam = _family(pos), _family(job)
    if fam == "recruiting":
        score += 2
        reasons.append("Works in recruiting, so can route a referral to the hiring team")
    elif fam and fam == job_fam:
        score += 3
        reasons.append(f"Works in a similar area ({position})")
    shared = (pos & job) - SENIOR - {"and", "of", "the", "i", "ii", "iii", "intern"}
    if shared and fam != "recruiting":
        score += 1
        reasons.append(f"Title overlaps with the role: {', '.join(sorted(shared)[:3])}")
    if pos & SENIOR:
        score += 1
        reasons.append("Senior enough for a referral to carry weight")
    return score, reasons


def _first(name: str | None) -> str:
    return (name or "").split()[0] if name else ""


def draft_message(*, channel: str, contact_name: str, relationship: str | None, student_name: str, headline: str | None,
                  skills: list[str], job_title: str, company: str, job_url: str | None, student_links: dict | None = None,
                  follow_up: bool = False) -> tuple[str | None, str]:
    """Build a referral request from profile facts only. Returns (subject, body)."""
    hi = f"Hi {_first(contact_name)}," if _first(contact_name) else "Hi,"
    me = _first(student_name) or student_name or ""
    if follow_up:
        body = (f"{hi}\n\nJust following up on my note about the {job_title} role at {company}. I know you're busy, so no "
                f"worries if a referral isn't possible — even a pointer to the right person would help a lot.\n\nThanks again,\n{me}")
        return (f"Re: Referral request: {job_title} at {company}" if channel == "email" else None), body
    link = f" ({job_url})" if job_url else ""
    opener = f"We know each other as {relationship}." if relationship else "We're connected on LinkedIn."
    bg = []
    if headline:
        bg.append(f"A bit about me: {headline.rstrip('.')}")
    if skills:
        bg.append(f"I've worked with {', '.join(skills[:-1]) + ' and ' + skills[-1] if len(skills) > 1 else skills[0]}, which the role asks for")
    background = (". ".join(bg) + ".") if bg else ""
    ask = ("Would you be open to referring me, or pointing me to the right person on the team? I'm happy to send my resume "
           "and a short summary you can forward.")
    sign = me if channel == "linkedin" else "\n".join(x for x in (student_name, (student_links or {}).get("linkedin")) if x)
    body = f"{hi}\n\n{opener} I'm applying for the {job_title} role at {company}{link}. {background}\n\n{ask}\n\nThank you,\n{sign}"
    body = re.sub(r" +\n", "\n", body).replace(". .", ".")
    subject = f"Referral request: {job_title} at {company}" if channel == "email" else None
    return subject, body


async def _job_skills(db, student_id, job: Job, prof_skills: set[str]) -> list[str]:
    m = (await db.execute(select(JobMatch).where(JobMatch.student_id == student_id, JobMatch.job_id == job.id))).scalar_one_or_none()
    names = [x if isinstance(x, str) else x.get("skill") for x in (m.matched_skills if m else [])]
    if not names:
        req = (await db.execute(select(JobSkill.skill).where(JobSkill.job_id == job.id))).scalars().all()
        names = [s for s in req if s.lower() in prof_skills]
    # Only skills the profile actually substantiates.
    return [s for s in names if s and s.lower() in prof_skills][:3]


@action("referral", "suggest_contacts")
async def suggest(ctx: RunContext, *, student_id: uuid.UUID, job_id: uuid.UUID, limit: int = 8) -> dict:
    db = ctx.db
    job = await db.get(Job, job_id)
    if job is None:
        raise ValueError("Job not found")
    key = linkedin.norm_company(job.company_name)
    first_word = key.split()[0] if key else ""
    candidates = (await db.execute(select(NetworkContact).where(
        NetworkContact.student_id == student_id, NetworkContact.do_not_contact.is_(False),
        NetworkContact.company_norm.like(f"{first_word}%")))).scalars().all() if first_word else []
    existing = {r.contact_id: r for r in (await db.execute(select(ReferralRequest).where(
        ReferralRequest.student_id == student_id, ReferralRequest.job_id == job_id))).scalars().all()}
    out = []
    for c in candidates:
        if not linkedin.same_company(c.company, job.company_name):
            continue
        score, reasons = rank_contact(c.position, job.title)
        r = existing.get(c.id)
        out.append({"contact_id": str(c.id), "name": c.full_name, "position": c.position, "company": c.company,
                    "profile_url": c.profile_url, "has_email": bool(c.email_enc), "relationship_note": c.relationship_note,
                    "score": score, "reasons": reasons, "request_id": str(r.id) if r else None, "request_status": r.status if r else None})
    out.sort(key=lambda x: (-x["score"], x["name"]))
    total = (await db.execute(select(NetworkContact.id).where(NetworkContact.student_id == student_id).limit(1))).first()
    return {"job_id": str(job.id), "company": job.company_name, "title": job.title, "suggestions": out[:limit],
            "matches": len(out), "network_imported": total is not None}


@action("referral", "draft_request")
async def draft(ctx: RunContext, *, student_id: uuid.UUID, job_id: uuid.UUID, contact_id: uuid.UUID, channel: str = "linkedin") -> dict:
    db = ctx.db
    st, job, c = await db.get(Student, student_id), await db.get(Job, job_id), await db.get(NetworkContact, contact_id)
    if not job or not c or c.student_id != student_id:
        raise ValueError("Job or contact not found")
    if c.do_not_contact:
        raise ValueError(f"{c.full_name} is marked do-not-contact")
    if channel == "email" and not c.email_enc:
        raise ValueError(f"There's no email address for {c.full_name}; send it on LinkedIn instead")
    prof = await get_profile(db, student_id)
    if prof is not None:
        await db.refresh(prof, ["skills"])
    skills = await _job_skills(db, student_id, job, {s.skill.lower() for s in (prof.skills if prof else [])})
    _, reasons = rank_contact(c.position, job.title)
    subject, body = draft_message(channel=channel, contact_name=c.full_name, relationship=c.relationship_note,
                                  student_name=(prof.full_name if prof else None) or st.user.full_name,
                                  headline=prof.headline if prof else None, skills=skills, job_title=job.title,
                                  company=job.company_name, job_url=job.apply_url or job.url,
                                  student_links={"linkedin": st.linkedin_url})
    r = (await db.execute(select(ReferralRequest).where(ReferralRequest.student_id == student_id, ReferralRequest.contact_id == c.id,
                                                        ReferralRequest.job_id == job.id))).scalar_one_or_none()
    now = datetime.now(UTC).isoformat()
    if r is None:
        r = ReferralRequest(student_id=student_id, org_id=st.org_id, contact_id=c.id, job_id=job.id, history=[])
        db.add(r)
    elif r.status not in ("draft", "approved", "cancelled"):
        raise ValueError("This request was already sent; use follow-up instead")
    r.channel, r.subject, r.message, r.status, r.reasons = channel, subject, body, "draft", reasons
    r.history = [*(r.history or []), {"at": now, "event": "drafted", "channel": channel}]
    await db.flush()
    return {"request_id": str(r.id), "channel": channel, "skills_used": skills}


async def contact_email(c: NetworkContact) -> str | None:
    return decrypt(c.email_enc) if c.email_enc else None


async def due_follow_ups(db) -> int:
    """Housekeeping: one follow-up suggestion for requests sent 7+ days ago with no reply recorded."""
    now = datetime.now(UTC)
    rows = (await db.execute(select(ReferralRequest).where(ReferralRequest.status == "sent", ReferralRequest.follow_ups == 0,
                                                           ReferralRequest.follow_up_at.is_(None),
                                                           ReferralRequest.sent_at <= now - FOLLOW_UP_AFTER))).scalars().all()
    for r in rows:
        st, c, job = await db.get(Student, r.student_id), await db.get(NetworkContact, r.contact_id), await db.get(Job, r.job_id)
        r.follow_up_at = now
        r.history = [*(r.history or []), {"at": now.isoformat(), "event": "follow_up_suggested"}]
        await notify(db, st.user_id, "referral", f"Follow up with {c.full_name}?",
                     f"No update in 7 days on your referral request for {job.title} at {job.company_name}. A short follow-up is drafted for you to review.",
                     data={"link": "/student/referrals", "referral_id": str(r.id)}, dedupe_key=f"reffu:{r.id}")
    return len(rows)
