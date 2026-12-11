"""Idempotent seed: roles, platform org + super admin, subscription plans, verified job sources, agent configs,
email templates. Run: python -m app.seed  (SUPERADMIN_EMAIL / SUPERADMIN_PASSWORD env vars for the admin)."""
import asyncio
import os
import secrets

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.agents.base import REGISTRY
from app.core.db import SessionLocal
from app.core.permissions import ROLES
from app.core.security import hash_password
from app.models import AgentConfig, EmailTemplate, JobSource, Organization, Role, SubscriptionPlan, User
from app.services.sources.connectors import LICENSE_NOTES

# Verified boards: each token resolves to the employer's own public Greenhouse/Lever job board.
SOURCES = [
    ("greenhouse", "stripe", "Stripe"), ("greenhouse", "gitlab", "GitLab"), ("greenhouse", "databricks", "Databricks"),
    ("greenhouse", "airbnb", "Airbnb"), ("greenhouse", "coinbase", "Coinbase"), ("greenhouse", "mongodb", "MongoDB"),
    ("greenhouse", "elastic", "Elastic"), ("greenhouse", "twilio", "Twilio"), ("greenhouse", "okta", "Okta"),
    ("greenhouse", "groww", "Groww"), ("greenhouse", "hackerrank", "HackerRank"), ("greenhouse", "druva", "Druva"),
    ("greenhouse", "figma", "Figma"), ("greenhouse", "cloudflare", "Cloudflare"),
    ("lever", "paytm", "Paytm"), ("lever", "cred", "CRED"), ("lever", "spotify", "Spotify"),
]
DISABLED_SOURCES = [("remotive", "all", "Remotive", 360), ("arbeitnow", "all", "Arbeitnow", 60),
                    ("linkedin", "partner", "LinkedIn (partner API)", 60)]

PLANS = [
    ("student_free", "Student Free", "student", 0, 20, {"resumes": 2, "optimizations": 5, "monitors": 1}, ["Resume intelligence", "Job matching", "5 ATS optimizations / month", "Hourly job alerts"]),
    ("student_pro", "Student Pro", "student", 29900, 300, {"resumes": 10, "optimizations": 100, "monitors": 1}, ["Unlimited job matching", "100 ATS optimizations / month", "Gmail intelligence", "Mock interviews", "Career roadmap"]),
    ("agency_starter", "Agency Starter", "agency", 499900, 2000, {"students": 100, "requirements": 25, "seats": 3}, ["100 students", "AI candidate matching", "HR email workflows", "3 recruiter seats"]),
    ("agency_growth", "Agency Growth", "agency", 1499900, 10000, {"students": 1000, "requirements": 250, "seats": 15}, ["1,000 students", "Gmail intelligence", "Placement analytics", "15 seats"]),
    ("employer_basic", "Employer Basic", "employer", 0, 50, {"requirements": 3, "seats": 2}, ["3 active requirements", "Agency candidate recommendations"]),
    ("employer_pro", "Employer Pro", "employer", 999900, 5000, {"requirements": 50, "seats": 10}, ["50 active requirements", "Interview scheduling", "10 seats"]),
    ("enterprise", "Enterprise", "enterprise", 0, 100000, {"students": 100000, "requirements": 10000, "seats": 500}, ["Custom limits", "SSO", "Dedicated support", "Custom pricing"]),
]

TEMPLATES = [
    ("hr_outreach", "HR outreach — candidates", "Candidates for {{role}}",
     "Hi {{hr_first_name}},\n\nThank you for sharing the {{role}} requirement. Please find shortlisted, consented candidates below.\n\n{{candidates}}\n\nBest regards,\n{{sender}}"),
    ("hr_follow_up", "HR follow-up", "Following up: {{role}}",
     "Hi {{hr_first_name}},\n\nFollowing up on the candidates shared for {{role}}. Would you like to schedule interviews?\n\nBest regards,\n{{sender}}"),
    ("student_interview", "Student — interview scheduled", "Interview scheduled: {{role}} at {{company}}",
     "Hi {{student_first_name}},\n\nYour interview for {{role}} at {{company}} is scheduled for {{when}}.\n\nGood luck!\n{{sender}}"),
    ("student_consent", "Student — consent request", "Can we share your profile with {{company}}?",
     "Hi {{student_first_name}},\n\nWe'd like to share your profile with {{company}} for the {{role}} role. Please approve or decline in TalentPilot.\n\n{{sender}}"),
]


async def seed() -> None:
    async with SessionLocal() as db:
        for name, (desc, perms) in ROLES.items():
            await db.execute(pg_insert(Role).values(name=name, description=desc, permissions=perms)
                             .on_conflict_do_update(index_elements=["name"], set_={"description": desc, "permissions": perms}))
        org = (await db.execute(select(Organization).where(Organization.slug == "platform"))).scalar_one_or_none()
        if org is None:
            org = Organization(name="TalentPilot Platform", kind="platform", slug="platform")
            db.add(org)
            await db.flush()
        email = os.environ.get("SUPERADMIN_EMAIL", "admin@talentpilot.local").lower()
        if not (await db.execute(select(User).where(User.email == email))).scalar_one_or_none():
            pw = os.environ.get("SUPERADMIN_PASSWORD") or secrets.token_urlsafe(14)
            db.add(User(email=email, password_hash=hash_password(pw), full_name="Platform Admin", role="super_admin",
                        org_id=org.id, email_verified=True))
            if not os.environ.get("SUPERADMIN_PASSWORD"):
                print(f"Created super admin {email} with generated password: {pw}")
        for i, (code, name, aud, price, credits, limits, feats) in enumerate(PLANS):
            vals = dict(name=name, audience=aud, price_minor=price, currency="INR", interval="month", ai_credits=credits,
                        limits=limits, features=feats, sort_order=i, is_active=True)
            await db.execute(pg_insert(SubscriptionPlan).values(code=code, **vals).on_conflict_do_nothing(index_elements=["code"]))
        for kind, ident, name in SOURCES:
            await db.execute(pg_insert(JobSource).values(kind=kind, identifier=ident, display_name=name, enabled=True,
                                                         license_note=LICENSE_NOTES[kind], min_interval_minutes=60,
                                                         config={}, last_stats={})
                             .on_conflict_do_nothing(index_elements=["kind", "identifier"]))
        for kind, ident, name, interval in DISABLED_SOURCES:
            await db.execute(pg_insert(JobSource).values(kind=kind, identifier=ident, display_name=name, enabled=False,
                                                         license_note=LICENSE_NOTES[kind], min_interval_minutes=interval,
                                                         config={}, last_stats={})
                             .on_conflict_do_nothing(index_elements=["kind", "identifier"]))
        import app.agents.orchestrator  # noqa: F401  (registers all agents)

        for key in REGISTRY:
            await db.execute(pg_insert(AgentConfig).values(agent=key, enabled=True, use_llm=True, settings={})
                             .on_conflict_do_nothing(index_elements=["agent"]))
        for key, name, subj, body in TEMPLATES:
            exists = (await db.execute(select(EmailTemplate).where(EmailTemplate.org_id.is_(None), EmailTemplate.key == key))).scalar_one_or_none()
            if not exists:
                db.add(EmailTemplate(org_id=None, key=key, name=name, subject=subj, body=body))
        await db.commit()
    print("seed complete")


if __name__ == "__main__":
    asyncio.run(seed())
