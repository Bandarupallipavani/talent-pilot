"""Deadline radar: every date a student needs to act on, in one list.

Most items are derived from what the platform already knows, so they stay correct when the source changes:
application deadlines (the application's own deadline, the posting's expiry, or a "last date to apply" in the posting),
scheduled interviews, interview invitations found in the student's inbox, offer accept-by and joining dates, and
well-matched jobs that close soon. Students add anything else themselves (tests, campus drives, documents).

Reminders go out 3 days and 1 day before each item, and a weekly summary on Monday mornings. Notification dedupe keys
include the due date, so moving a date re-arms its reminders and nothing is ever sent twice.
"""
import re
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Application,
    EmailAccount,
    EmailMessage,
    Interview,
    Job,
    JobMatch,
    Offer,
    Student,
    StudentDeadline,
)
from app.services.email_classifier import _DT_RE, _parse_dt

TZ = ZoneInfo("Asia/Kolkata")
SUBMITTED = {"applied", "under_review", "shortlisted", "interview_scheduled", "selected", "offer_received", "joined",
             "rejected", "withdrawn", "declined"}
KIND_LABELS = {"application": "Application deadline", "closing_soon": "Matched job closing soon", "interview": "Interview",
               "test": "Test / assessment", "drive": "Campus drive", "offer": "Offer decision", "joining": "Joining day",
               "document": "Documents", "other": "Reminder"}
_DEADLINE_RE = re.compile(r"(last date( to apply| for (applying|applications?|registration|submission))?|apply (by|before|on or before)|"
                          r"application(s)? (deadline|close[sd]?|closing date)|deadline( to apply| for applications)?|closing date|"
                          r"registrations? close[sd]?|register (by|before))\s*(is|:|-|on)?\s*", re.I)


def end_of_day(d: date) -> datetime:
    return datetime.combine(d, time(23, 59), TZ).astimezone(UTC)


def find_deadline(text: str | None, today: date | None = None) -> date | None:
    """A 'last date to apply' stated in a posting, if any (only dates from about a year back to a year ahead)."""
    if not text:
        return None
    today = today or datetime.now(TZ).date()
    for m in _DEADLINE_RE.finditer(text[:20_000]):
        d = _DT_RE.search(text[m.end(): m.end() + 60])
        if d and d.start() <= 5:
            dt = _parse_dt(d.group(2), None)
            if dt and abs((dt.date() - today).days) <= 370:
                return dt.date()
    return None


def _job_deadline(j: Job, today: date) -> tuple[datetime, bool] | None:
    if j.expires_at:
        return j.expires_at, False
    d = find_deadline(j.description_text, today)
    return (end_of_day(d), True) if d else None


def _item(key, kind, title, due_at: datetime, *, all_day=False, subtitle="", link=None, source="platform", editable=False,
          done=False, notes=None) -> dict:
    return {"key": key, "kind": kind, "kind_label": KIND_LABELS.get(kind, kind), "title": title[:300], "subtitle": subtitle,
            "due_at": due_at.astimezone(UTC).isoformat(), "all_day": all_day, "link": link, "source": source,
            "editable": editable, "done": done, "notes": notes}


async def build(db: AsyncSession, st: Student, *, now: datetime | None = None, days: int = 90, past_days: int = 14,
                closing_soon: bool = True) -> list[dict]:
    now = now or datetime.now(UTC)
    start, end = now - timedelta(days=past_days), now + timedelta(days=days)
    today = now.astimezone(TZ).date()
    items: list[dict] = []

    # 1. The student's own dates. A job tracked here isn't listed again from its application or match.
    tracked = set((await db.execute(select(StudentDeadline.job_id).where(
        StudentDeadline.student_id == st.id, StudentDeadline.job_id.is_not(None)))).scalars())
    for d in (await db.execute(select(StudentDeadline).where(
            StudentDeadline.student_id == st.id, StudentDeadline.due_at <= end,
            or_(StudentDeadline.done_at.is_(None), StudentDeadline.due_at >= start)))).scalars():
        if d.done_at is None or d.due_at >= start:
            items.append(_item(f"custom:{d.id}", d.kind, d.title, d.due_at, all_day=d.all_day, link=d.link, source="you",
                               editable=True, done=d.done_at is not None, notes=d.notes,
                               subtitle="" if not d.job_id else "Linked to a job"))

    # 2. Applications not yet submitted.
    applied_job_ids: set = set()
    for a in (await db.execute(select(Application).where(Application.student_id == st.id))).scalars():
        applied_job_ids.add(a.job_id)
        if a.status in SUBMITTED or a.job_id in tracked:
            continue
        due = (a.deadline, False) if a.deadline else _job_deadline(a.job, today)
        if due and start <= due[0] <= end:
            items.append(_item(f"app:{a.id}", "application", f"Apply: {a.job.title} at {a.job.company_name}", due[0], all_day=due[1],
                               subtitle=f"Application {a.status.replace('_', ' ')}", link=f"/student/applications/{a.id}"))

    # 3. Scheduled interviews.
    ivs = (await db.execute(select(Interview).where(Interview.student_id == st.id, Interview.status == "scheduled",
                                                    Interview.scheduled_at.between(start, end)))).scalars().all()
    for iv in ivs:
        items.append(_item(f"iv:{iv.id}", "interview", iv.title, iv.scheduled_at,
                           subtitle=" · ".join(x for x in (iv.round_name, iv.mode, iv.location) if x), link="/student/interviews"))

    # 4. Interview invitations found in the student's own inbox (unless already scheduled above).
    msgs = (await db.execute(select(EmailMessage).join(EmailAccount, EmailMessage.account_id == EmailAccount.id).where(
        EmailAccount.user_id == st.user_id, EmailMessage.category.in_(["interview_invitation", "shortlisted"]),
        EmailMessage.received_at >= now - timedelta(days=60)))).scalars().all()
    for m in msgs:
        raw = (m.extracted or {}).get("interview_at")
        if not raw:
            continue
        try:
            at = datetime.fromisoformat(raw)
        except ValueError:
            continue
        at = (at.replace(tzinfo=TZ) if at.tzinfo is None else at).astimezone(UTC)
        if not (start <= at <= end) or any(abs((iv.scheduled_at - at).total_seconds()) < 3 * 3600 for iv in ivs):
            continue
        items.append(_item(f"email:{m.id}", "interview", f"Interview: {m.subject or 'from your inbox'}", at,
                           subtitle=f"From {m.from_addr}", link=f"/inbox?m={m.id}", source="inbox"))

    # 5. Offers: accept-by dates while deciding, joining day once accepted.
    for o in (await db.execute(select(Offer).where(Offer.student_id == st.id, Offer.status.in_(["considering", "accepted"])))).scalars():
        a = o.analysis or {}
        name = o.company_name or "an employer"
        if o.status == "considering" and a.get("valid_until"):
            due = end_of_day(date.fromisoformat(a["valid_until"]))
            if start <= due <= end:
                items.append(_item(f"offer:{o.id}:accept", "offer", f"Decide on the offer from {name}", due, all_day=True,
                                   subtitle=o.role_title or "", link="/student/offers"))
        if o.status == "accepted" and a.get("joining_date"):
            due = datetime.combine(date.fromisoformat(a["joining_date"]), time(9, 0), TZ).astimezone(UTC)
            if start <= due <= end:
                items.append(_item(f"offer:{o.id}:join", "joining", f"Joining day at {name}", due, all_day=True,
                                   subtitle=o.role_title or "", link="/student/offers"))

    # 6. Good, eligible matches that close soon and haven't been applied to.
    if closing_soon:
        rows = (await db.execute(select(JobMatch).join(Job).where(
            JobMatch.student_id == st.id, JobMatch.eligible.is_(True), JobMatch.status != "dismissed", Job.is_active.is_(True),
            JobMatch.recommendation.in_(["strong_match", "good_match"])).order_by(JobMatch.overall.desc()).limit(150))).scalars().all()
        soon = now + timedelta(days=14)
        for m in rows:
            if m.job_id in applied_job_ids or m.job_id in tracked:
                continue
            due = _job_deadline(m.job, today)
            if due and now <= due[0] <= soon:
                items.append(_item(f"job:{m.job_id}", "closing_soon", f"{m.job.title} at {m.job.company_name}", due[0], all_day=due[1],
                                   subtitle=f"{round(m.overall)}% match · not applied yet", link=f"/student/jobs/{m.job_id}"))

    items.sort(key=lambda x: (x["done"], x["due_at"]))
    return items


def bucket(item: dict, now: datetime) -> str:
    due = datetime.fromisoformat(item["due_at"])
    local_today = now.astimezone(TZ).date()
    d = due.astimezone(TZ).date()
    if item["done"]:
        return "done"
    if due < now and not (item["all_day"] and d == local_today):
        return "overdue"
    if d == local_today:
        return "today"
    if d <= local_today + timedelta(days=7):
        return "this_week"
    if d <= local_today + timedelta(days=14):
        return "next_week"
    return "later"


# ------------------------------------------------------------------ calendar export
def _ics_text(s: str) -> str:
    return (s or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")[:900]


def to_ics(items: list[dict], base_url: str) -> str:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//TalentPilot//Deadline radar//EN", "CALSCALE:GREGORIAN",
           "X-WR-CALNAME:TalentPilot deadlines"]
    for it in items:
        if it["done"]:
            continue
        due = datetime.fromisoformat(it["due_at"])
        out += ["BEGIN:VEVENT", f"UID:{it['key'].replace(':', '-')}@talentpilot", f"DTSTAMP:{stamp}"]
        if it["all_day"]:
            d = due.astimezone(TZ).date()
            out += [f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}"]
        else:
            out += [f"DTSTART:{due.astimezone(UTC):%Y%m%dT%H%M%SZ}", f"DTEND:{(due + timedelta(hours=1)).astimezone(UTC):%Y%m%dT%H%M%SZ}"]
        desc = " · ".join(x for x in (it["kind_label"], it["subtitle"], it.get("notes") or "") if x)
        out += [f"SUMMARY:{_ics_text(it['title'])}", f"DESCRIPTION:{_ics_text(desc)}"]
        if it["link"]:
            url = it["link"] if it["link"].startswith("http") else base_url.rstrip("/") + it["link"]
            out.append(f"URL:{_ics_text(url)}")
        out += ["BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:Reminder", "TRIGGER:-P1D", "END:VALARM", "END:VEVENT"]
    out.append("END:VCALENDAR")
    # RFC 5545: CRLF line endings, lines folded at 75 octets.
    folded = []
    for line in out:
        while len(line.encode()) > 75:
            cut = 74
            while len(line[:cut].encode()) > 74:
                cut -= 1
            folded.append(line[:cut])
            line = " " + line[cut:]
        folded.append(line)
    return "\r\n".join(folded) + "\r\n"


# ------------------------------------------------------------------ reminders (called by the worker)
async def _students_with_upcoming(db: AsyncSession, now: datetime) -> set:
    soon = now + timedelta(hours=72)
    ids = set((await db.execute(select(StudentDeadline.student_id).where(StudentDeadline.done_at.is_(None),
                                                                         StudentDeadline.due_at.between(now, soon)))).scalars())
    ids |= set((await db.execute(select(Application.student_id).where(Application.status.not_in(SUBMITTED)))).scalars())
    ids |= set((await db.execute(select(Offer.student_id).where(Offer.status.in_(["considering", "accepted"])))).scalars())
    ids |= set((await db.execute(select(Student.id).join(EmailAccount, EmailAccount.user_id == Student.user_id).join(
        EmailMessage, EmailMessage.account_id == EmailAccount.id).where(
        and_(EmailMessage.category == "interview_invitation", EmailMessage.received_at >= now - timedelta(days=30)))))
        .scalars())
    return ids


async def send_reminders(db: AsyncSession, now: datetime | None = None) -> int:
    from app.services.events import notify

    now = now or datetime.now(UTC)
    sent = 0
    for sid in await _students_with_upcoming(db, now):
        st = await db.get(Student, sid)
        if not st:
            continue
        for it in await build(db, st, now=now, days=3, past_days=0, closing_soon=False):
            if it["done"] or it["key"].startswith("iv:"):  # scheduled interviews have their own 24h reminder
                continue
            left = datetime.fromisoformat(it["due_at"]) - now
            if left <= timedelta(0):
                continue
            stage = "1d" if left <= timedelta(hours=24) else "3d" if left <= timedelta(hours=72) else None
            if not stage:
                continue
            when = "tomorrow or sooner" if stage == "1d" else "in 3 days"
            due_local = datetime.fromisoformat(it["due_at"]).astimezone(TZ)
            body = f"{it['kind_label']} due {when}: {due_local:%a %d %b}" + ("" if it["all_day"] else f", {due_local:%I:%M %p} IST")
            n = await notify(db, st.user_id, "deadline", it["title"], body, data={"link": it["link"] or "/student/radar", "key": it["key"]},
                             priority="high" if stage == "1d" else "normal",
                             dedupe_key=f"radar:{it['key']}:{stage}:{it['due_at'][:10]}")
            sent += n is not None
    return sent


async def send_weekly_digest(db: AsyncSession, now: datetime | None = None) -> int:
    """Monday-morning summary of the week ahead, one per student per ISO week."""
    from app.models import CandidateProfile
    from app.services.events import notify

    now = now or datetime.now(UTC)
    year, week, _ = now.astimezone(TZ).isocalendar()
    sent = 0
    for sid in (await db.execute(select(CandidateProfile.student_id))).scalars():
        st = await db.get(Student, sid)
        if not st:
            continue
        items = [it for it in await build(db, st, now=now, days=7, past_days=0) if not it["done"]]
        if not items:
            continue
        lines = [f"• {datetime.fromisoformat(it['due_at']).astimezone(TZ):%a %d %b} — {it['title']}" for it in items[:6]]
        more = f"\n…and {len(items) - 6} more" if len(items) > 6 else ""
        n = await notify(db, st.user_id, "deadline", f"Your week: {len(items)} deadline{'s' if len(items) != 1 else ''}",
                         "\n".join(lines) + more, data={"link": "/student/radar"}, dedupe_key=f"radar:weekly:{sid}:{year}-{week}")
        sent += n is not None
    return sent
