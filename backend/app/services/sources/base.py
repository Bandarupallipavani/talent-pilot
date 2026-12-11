"""Job source connector interface. Only official/authorized feeds are implemented. No scraping of
sites whose terms forbid it, no login-walled content, no CAPTCHA circumvention."""
from dataclasses import dataclass, field
from datetime import datetime

import httpx

USER_AGENT = "TalentPilotAI-JobDiscovery/1.0 (+job aggregation via official public job board APIs)"


@dataclass
class RawJob:
    external_id: str
    title: str
    company_name: str
    url: str
    description_text: str
    location: str | None = None
    country: str | None = None
    work_mode_hint: str | None = None
    employment_type_hint: str | None = None
    apply_url: str | None = None
    posted_at: datetime | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    salary_text: str | None = None
    department: str | None = None
    tags: list[str] = field(default_factory=list)
    company_careers_url: str | None = None


class SourceError(RuntimeError):
    pass


class SourceNotConfigured(SourceError):
    pass


def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=httpx.Timeout(45.0, connect=10.0), headers={"User-Agent": USER_AGENT},
                             follow_redirects=True)
