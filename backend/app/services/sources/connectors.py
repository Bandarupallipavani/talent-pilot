"""Connectors for authorized job sources.

greenhouse  — Greenhouse Job Board API (public, published by each employer for display of its openings)
lever       — Lever Postings API (public, published by each employer)
remotive    — Remotive public API (terms: attribution + link back; no signup-gated display; max ~4 calls/day)
arbeitnow   — Arbeitnow free API (commercial use requires agreement with Arbeitnow)
linkedin    — LinkedIn Jobs data is only available to approved partners (Talent Solutions). Interface only.
"""
from datetime import UTC, datetime

from app.services.sources.base import RawJob, SourceError, SourceNotConfigured, client
from app.services.text import html_to_text


def _dt(v) -> datetime | None:
    if v is None or v == "":
        return None
    try:
        if isinstance(v, (int, float)) or (isinstance(v, str) and v.isdigit()):
            n = float(v)
            return datetime.fromtimestamp(n / 1000 if n > 1e11 else n, tz=UTC)
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=UTC)
    except (ValueError, OSError):
        return None


async def fetch_greenhouse(board: str) -> list[RawJob]:
    async with client() as c:
        r = await c.get(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs", params={"content": "true"})
        if r.status_code == 404:
            raise SourceError(f"Greenhouse board '{board}' not found")
        r.raise_for_status()
        meta = await c.get(f"https://boards-api.greenhouse.io/v1/boards/{board}")
        company = meta.json().get("name") if meta.status_code == 200 else board.title()
    out = []
    for j in r.json().get("jobs", []):
        loc = (j.get("location") or {}).get("name")
        deps = j.get("departments") or []
        out.append(RawJob(
            external_id=f"{board}:{j['id']}", title=j.get("title", "").strip(), company_name=j.get("company_name") or company,
            url=j.get("absolute_url"), apply_url=j.get("absolute_url"), description_text=html_to_text(j.get("content")),
            location=loc, posted_at=_dt(j.get("first_published") or j.get("updated_at")),
            department=deps[0]["name"] if deps else None,
            company_careers_url=f"https://boards.greenhouse.io/{board}",
        ))
    return out


async def fetch_lever(company: str) -> list[RawJob]:
    async with client() as c:
        r = await c.get(f"https://api.lever.co/v0/postings/{company}", params={"mode": "json"})
        if r.status_code == 404:
            raise SourceError(f"Lever company '{company}' not found")
        r.raise_for_status()
        data = r.json()
    if not isinstance(data, list):
        raise SourceError(f"Lever returned unexpected payload for '{company}'")
    out = []
    for j in data:
        cat = j.get("categories") or {}
        parts = [j.get("descriptionPlain") or html_to_text(j.get("description"))]
        for lst in j.get("lists") or []:
            parts.append(f"\n{lst.get('text', '')}\n{html_to_text(lst.get('content'))}")
        parts.append(j.get("additionalPlain") or "")
        sal = j.get("salaryRange") or {}
        commitment = (cat.get("commitment") or "").lower()
        out.append(RawJob(
            external_id=f"{company}:{j['id']}", title=(j.get("text") or "").strip(), company_name=company.title(),
            url=j.get("hostedUrl"), apply_url=j.get("applyUrl"), description_text="\n".join(parts).strip(),
            location=cat.get("location"), country=j.get("country"),
            work_mode_hint={"remote": "remote", "hybrid": "hybrid", "on-site": "onsite", "onsite": "onsite"}.get(
                (j.get("workplaceType") or "").lower()),
            employment_type_hint="internship" if "intern" in commitment else (
                "part_time" if "part" in commitment else ("contract" if "contract" in commitment else None)),
            posted_at=_dt(j.get("createdAt")), department=cat.get("department") or cat.get("team"),
            salary_min=sal.get("min"), salary_max=sal.get("max"), salary_currency=sal.get("currency"),
            company_careers_url=f"https://jobs.lever.co/{company}",
        ))
    return out


async def fetch_remotive(_: str = "all") -> list[RawJob]:
    async with client() as c:
        r = await c.get("https://remotive.com/api/remote-jobs")
        r.raise_for_status()
        data = r.json()
    out = []
    for j in data.get("jobs", []):
        jt = (j.get("job_type") or "").lower()
        out.append(RawJob(
            external_id=str(j["id"]), title=j.get("title", "").strip(), company_name=j.get("company_name", ""),
            url=j.get("url"), apply_url=j.get("url"), description_text=html_to_text(j.get("description")),
            location=j.get("candidate_required_location"), work_mode_hint="remote",
            employment_type_hint={"full_time": "full_time", "contract": "contract", "part_time": "part_time",
                                  "internship": "internship", "freelance": "contract"}.get(jt),
            posted_at=_dt(j.get("publication_date")), salary_text=j.get("salary") or None,
            department=j.get("category"), tags=list(j.get("tags") or [])[:20],
        ))
    return out


async def fetch_arbeitnow(_: str = "all") -> list[RawJob]:
    out = []
    async with client() as c:
        for page in (1, 2):
            r = await c.get("https://www.arbeitnow.com/api/job-board-api", params={"page": page})
            r.raise_for_status()
            for j in r.json().get("data", []):
                out.append(RawJob(
                    external_id=j["slug"], title=j.get("title", "").strip(), company_name=j.get("company_name", ""),
                    url=j.get("url"), apply_url=j.get("url"), description_text=html_to_text(j.get("description")),
                    location=j.get("location"), work_mode_hint="remote" if j.get("remote") else None,
                    posted_at=_dt(j.get("created_at")), tags=list(j.get("tags") or [])[:20],
                ))
    return out


async def fetch_linkedin(_: str) -> list[RawJob]:
    raise SourceNotConfigured(
        "LinkedIn job data is only available through LinkedIn's approved partner programs (Talent Solutions / "
        "Job Posting API). Configure partner credentials before enabling this source. Students can still use the "
        "guided manual flow: TalentPilot opens the LinkedIn job page and they apply themselves."
    )


FETCHERS = {
    "greenhouse": fetch_greenhouse,
    "lever": fetch_lever,
    "remotive": fetch_remotive,
    "arbeitnow": fetch_arbeitnow,
    "linkedin": fetch_linkedin,
}

LICENSE_NOTES = {
    "greenhouse": "Official Greenhouse Job Board API published by the employer for public display of its openings. "
                  "Applications happen on the employer's own page.",
    "lever": "Official Lever Postings API published by the employer for public display. Applications happen on "
             "the employer's Lever page.",
    "remotive": "Remotive public API: must credit Remotive and link to the Remotive job URL; must NOT be shown behind "
                "a signup wall; max ~4 requests/day. Disabled by default for a signup-based SaaS — enable only after "
                "obtaining Remotive's permission or a paid API agreement.",
    "arbeitnow": "Arbeitnow free API: free for non-commercial use; commercial use requires an agreement with "
                 "Arbeitnow. Disabled by default.",
    "linkedin": "Requires LinkedIn partner approval. Not operational until credentials are configured.",
}
