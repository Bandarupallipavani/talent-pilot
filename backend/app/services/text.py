"""Text utilities shared by resume and job-description intelligence."""
import hashlib
import html
import re
from datetime import date

from bs4 import BeautifulSoup

DEGREE_LEVELS = {"none": 0, "high_school": 1, "diploma": 2, "bachelor": 3, "master": 4, "phd": 5}

_DEGREE_PATTERNS: list[tuple[str, str]] = [
    ("phd", r"\b(ph\.?\s?d|doctorate|doctoral)\b"),
    ("master", r"\b(m\.?\s?tech|m\.?\s?e\b|m\.?\s?sc|m\.?s\.?\b|mca|mba|master'?s?|ms in|m\.?\s?com|pgdm|post[\s-]?graduate)"),
    ("bachelor", r"\b(b\.?\s?tech|b\.?\s?e\b|b\.?\s?sc|b\.?s\.?\b|bca|bba|b\.?\s?com|bachelor'?s?|undergraduate|b\.?\s?a\b|be in|bs in|graduate degree)"),
    ("diploma", r"\b(diploma|polytechnic|associate'?s? degree)\b"),
    ("high_school", r"\b(12th|xii|hsc|higher secondary|intermediate|10th|ssc|high school|cbse|icse)\b"),
]

FIELDS = [
    "computer science", "information technology", "software engineering", "electronics", "electrical",
    "mechanical", "civil", "chemical", "data science", "artificial intelligence", "mathematics", "statistics",
    "physics", "economics", "commerce", "business administration", "finance", "information systems",
    "computer engineering", "electronics and communication", "biotechnology", "design",
]

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}


def html_to_text(raw: str | None) -> str:
    if not raw:
        return ""
    raw = html.unescape(raw)  # Greenhouse double-encodes
    soup = BeautifulSoup(raw, "lxml")
    for li in soup.find_all("li"):
        li.insert_before("\n• ")
    for br in soup.find_all(["br", "p", "div", "h1", "h2", "h3", "h4", "tr"]):
        br.insert_after("\n")
    text = soup.get_text()
    text = re.sub(r"[ \t\xa0]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()


def clean(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t\xa0]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()


def sha256(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode()
    return hashlib.sha256(data).hexdigest()


def degree_level(text: str) -> str | None:
    low = text.lower()
    for level, pat in _DEGREE_PATTERNS:
        if re.search(pat, low):
            return level
    return None


def highest_degree(levels: list[str | None]) -> str | None:
    vals = [lv for lv in levels if lv]
    return max(vals, key=lambda lv: DEGREE_LEVELS.get(lv, 0)) if vals else None


def fields_of_study(text: str) -> list[str]:
    low = text.lower()
    out = [f for f in FIELDS if f in low]
    if re.search(r"\b(cse|cs)\b", low) and "computer science" not in out:
        out.append("computer science")
    if re.search(r"\b(ece)\b", low) and "electronics and communication" not in out:
        out.append("electronics and communication")
    if re.search(r"\b(it)\b", text) and "information technology" not in out:  # case-sensitive "IT"
        out.append("information technology")
    return out


_YEARS_RE = re.compile(
    r"(\d{1,2}(?:\.\d)?)\s*(?:\+|plus)?\s*(?:-|–|to)?\s*(\d{1,2})?\s*\+?\s*(?:years?|yrs?)(?:'|’)?\s*(?:of\s+)?"
    r"(?:(?:relevant|professional|industry|hands[\s-]on|work(?:ing)?|proven)\s+)*(?:experience|exp\b)?",
    re.I,
)


def experience_range(text: str) -> tuple[float | None, float | None]:
    """Extract required experience (years) from a JD. Returns (min, max)."""
    low = text.lower()
    if re.search(r"\b(fresher|freshers|no experience required|entry[\s-]level|new grad|graduate program|0\s*-\s*1 years?)\b", low):
        fresher = True
    else:
        fresher = False
    candidates: list[tuple[float, float | None]] = []
    for m in _YEARS_RE.finditer(text):
        ctx = text[max(0, m.start() - 40): m.end() + 40].lower()
        if "experience" not in ctx and "exp" not in ctx:
            continue
        if re.search(r"(company|founded|history|old|anniversary|warranty)", ctx):
            continue
        lo = float(m.group(1))
        hi = float(m.group(2)) if m.group(2) else None
        if lo > 30:
            continue
        if re.search(r"(up to|upto|maximum of|max\.?|less than|under)\s*~?\s*$", text[max(0, m.start() - 15):m.start()].lower()):
            lo, hi = 0.0, lo
        candidates.append((lo, hi))
    if candidates:
        lo = min(c[0] for c in candidates)
        his = [c[1] for c in candidates if c[1] is not None]
        return lo, (max(his) if his else None)
    if fresher:
        return 0.0, 1.0
    return None, None


def seniority_from_title(title: str) -> str | None:
    t = title.lower()
    if re.search(r"\b(intern|internship|trainee|apprentice)\b", t):
        return "fresher"
    if re.search(r"\b(graduate|fresher|entry|junior|jr\.?|associate)\b", t):
        return "junior"
    if re.search(r"\b(principal|staff|director|head|vp|chief|lead|manager)\b", t):
        return "lead"
    if re.search(r"\b(senior|sr\.?|level\s*3)\b|\b(sde|engineer|developer|analyst|scientist)\s*(iii|3|iv|4)\b", t):
        return "senior"
    if re.search(r"\b(sde|engineer|developer|analyst|scientist)\s*(ii|2)\b|\bmid[\s-]?level\b|\blevel\s*2\b", t):
        return "mid"
    return None


def employment_type(title: str, text: str = "") -> str:
    t = f"{title} {text[:400]}".lower()
    if re.search(r"\b(intern|internship)\b", title.lower()):
        return "internship"
    if re.search(r"\b(contract|contractor|freelance|temporary)\b", t):
        return "contract"
    if re.search(r"\bpart[\s-]time\b", t):
        return "part_time"
    return "full_time"


def work_mode(location: str | None, text: str = "", hint: str | None = None) -> str:
    if hint in ("remote", "hybrid", "onsite"):
        return hint
    s = f"{location or ''} {text[:1500]}".lower()
    if re.search(r"\bhybrid\b", s):
        return "hybrid"
    if re.search(r"\b(remote|work from home|wfh|anywhere)\b", (location or "").lower()):
        return "remote"
    if re.search(r"\b(fully remote|100% remote|remote-first|remote first)\b", s):
        return "remote"
    return "onsite"


def parse_month_year(s: str) -> date | None:
    s = s.strip().lower()
    if re.match(r"^(present|current|now|till date|ongoing)$", s):
        return None
    m = re.match(r"([a-z]{3})[a-z]*\.?\s*[,']?\s*(\d{2,4})", s)
    if m and m.group(1) in MONTHS:
        y = int(m.group(2))
        y = y + 2000 if y < 100 else y
        return date(y, MONTHS[m.group(1)], 1)
    m = re.match(r"(\d{1,2})[/\-.](\d{4})", s)
    if m:
        return date(int(m.group(2)), max(1, min(12, int(m.group(1)))), 1)
    m = re.match(r"(\d{4})", s)
    if m:
        return date(int(m.group(1)), 1, 1)
    return None


DATE_TOKEN = r"(?:[A-Za-z]{3,9}\.?\s*[,']?\s*\d{2,4}|\d{1,2}[/\-.]\d{4}|\d{4})"
DATE_RANGE_RE = re.compile(
    rf"({DATE_TOKEN})\s*(?:-|–|—|to|until)\s*({DATE_TOKEN}|present|current|now|till date|ongoing)", re.I
)


def months_between(start: date, end: date | None) -> int:
    end = end or date.today()
    return max(0, (end.year - start.year) * 12 + end.month - start.month + 1)


def tokens(text: str) -> list[str]:
    return re.findall(r"[a-z][a-z0-9+#.]{1,}", text.lower())


STOPWORDS = set("""a about above after again against all am an and any are as at be because been before being below
between both but by can could did do does doing down during each few for from further had has have having he her
here hers herself him himself his how i if in into is it its itself just me more most my myself no nor not now of off
on once only or other our ours ourselves out over own same she should so some such than that the their theirs them
themselves then there these they this those through to too under until up very was we were what when where which
while who whom why will with would you your yours yourself yourselves also etc including within across able well
work working team teams role job company you'll we're our you're us new must strong good great plus help using
use used based make ensure across experience years year looking join world people opportunity opportunities
candidate candidates position apply responsibilities requirements qualifications preferred required skills
knowledge ability understanding excellent""".split())


# ------------------------------------------------------------------ job function families
# Ordered: the first family whose pattern matches the title wins ("Technical Recruiter" is recruiting, not engineering).
FUNCTION_PATTERNS: list[tuple[str, str]] = [
    ("recruiting", r"recruit|talent acquisition|sourcer|candidate experience|people partner|human resources|\bhr\b|"
                   r"people operations|hrbp"),
    ("legal", r"counsel|legal|paralegal|attorney|lawyer|compliance|privacy officer"),
    ("finance", r"accountant|accounting|finance|financial|\btax\b|payroll|treasury|controller|auditor|\baudit\b|billing ops"),
    ("presales", r"sales engineer|solutions? engineer|solutions? architect|solutions? consultant|pre-?sales"),
    ("sales", r"account executive|\bsales\b|business development|\bbdr\b|\bsdr\b|account manager|partner manager|"
              r"partnerships|revenue|deal desk|customer success manager"),
    ("marketing", r"marketing|growth(?! engineer)|content(?! engineer)|\bseo\b|brand|communications|\bpr\b|social media|copywriter|events"),
    ("design", r"designer|\bux\b|\bui\b|user experience|user research|design lead|creative"),
    ("product", r"product manager|product owner|program manager|\btpm\b|product lead|product operations"),
    ("data", r"data scien|data analy|business analy|machine learning|\bml\b|\bai\b|analytics|data engineer|business intelligence|"
             r"\bbi\b|statistic|research scientist"),
    ("support", r"support|helpdesk|help desk|customer care|technical account manager|implementation"),
    ("engineering", r"engineer|developer|\bsde\b|programmer|devops|\bsre\b|reliability|architect|\bqa\b|tester|"
                    r"\btest\b|security analyst|firmware|embedded|full[\s-]?stack|back[\s-]?end|front[\s-]?end|mobile|"
                    r"android|ios|software|technical lead|tech lead|cto"),
    ("operations", r"operations|\bops\b|facilities|workplace|office manager|executive assistant|administrat|"
                   r"supply chain|logistics|procurement"),
]
_FUNCTION_RES = [(name, re.compile(pat, re.I)) for name, pat in FUNCTION_PATTERNS]
# Families that commonly hire from one another (a developer can reasonably target data/support/pre-sales roles).
ADJACENT_FUNCTIONS: dict[str, set[str]] = {
    "engineering": {"engineering", "data", "support", "presales"},
    "data": {"data", "engineering", "product"},
    "support": {"support", "engineering", "operations"},
    "presales": {"presales", "engineering", "sales"},
    "design": {"design", "product", "marketing"},
    "product": {"product", "design", "data", "engineering"},
    "sales": {"sales", "presales", "marketing"},
    "marketing": {"marketing", "sales", "design"},
    "recruiting": {"recruiting", "operations"},
    "legal": {"legal"},
    "finance": {"finance", "operations"},
    "operations": {"operations", "support", "finance", "recruiting"},
}
FUNCTION_LABELS = {"engineering": "Software engineering", "data": "Data / ML", "support": "Technical support",
                   "presales": "Pre-sales / solutions", "design": "Design", "product": "Product management",
                   "sales": "Sales", "marketing": "Marketing", "recruiting": "Recruiting / HR", "legal": "Legal",
                   "finance": "Finance", "operations": "Operations"}


def job_function(title: str | None) -> str | None:
    """Classify a job title into a function family, or None when the title gives no signal."""
    if not title:
        return None
    for name, rx in _FUNCTION_RES:
        if rx.search(title):
            return name
    return None


def functions_compatible(candidate: set[str], job: str | None) -> bool:
    if not job or not candidate:
        return True  # unknown on either side: no basis to call it a mismatch
    return any(job in ADJACENT_FUNCTIONS.get(f, {f}) for f in candidate)


TECH_CATEGORIES = {"language", "backend", "frontend", "database", "devops", "cloud", "mobile", "testing", "embedded", "security"}
DATA_CATEGORIES = {"data", "ml"}


def candidate_functions(titles: list[str], skill_categories: list[str]) -> set[str]:
    """Job functions a candidate plausibly targets: from their stated/held titles, else from their skill mix."""
    fams = {f for f in (job_function(t) for t in titles if t) if f}
    if fams:
        return fams
    tech = sum(1 for c in skill_categories if c in TECH_CATEGORIES)
    data = sum(1 for c in skill_categories if c in DATA_CATEGORIES)
    if tech >= 3:
        fams.add("engineering")
    if data >= 3:
        fams.add("data")
    if sum(1 for c in skill_categories if c == "design") >= 2:
        fams.add("design")
    return fams
