"""Job-scam and fake-recruiter detection (rule-based, explainable).

Fake offers that ask freshers for "registration", "training" or "security deposit" fees are common, and they borrow the
names of well-known employers. Every signal here is a pattern a careful person would check by hand; each one carries a
short, human-readable reason and the text that triggered it, so the student can judge for themselves.

The result is a risk estimate, never a verdict: a "low" result does not prove a posting is genuine.
"""
import re
from urllib.parse import urlparse

VERSION = 1
DISCLAIMER = ("This is an automated risk check based on common scam patterns. It can miss scams and can flag genuine "
              "posts. Never pay to get a job, and verify the recruiter through the company's official website.")

FREE_MAIL = {
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.in", "yahoo.in", "outlook.com", "hotmail.com", "live.com",
    "rediffmail.com", "rediff.com", "aol.com", "icloud.com", "me.com", "protonmail.com", "proton.me", "zoho.in",
    "yandex.com", "gmx.com", "mail.com", "tutanota.com",
}
# Employers whose names are most often impersonated in India, with their official domains. A sender or link that uses
# the brand in some other domain (e.g. "tcs-careers.in") is a classic impersonation pattern.
BRANDS: dict[str, tuple[str, ...]] = {
    "tcs": ("tcs.com",), "infosys": ("infosys.com",), "wipro": ("wipro.com",), "accenture": ("accenture.com",),
    "cognizant": ("cognizant.com",), "hcl": ("hcltech.com", "hcl.com"), "techmahindra": ("techmahindra.com",),
    "capgemini": ("capgemini.com",), "ibm": ("ibm.com",), "amazon": ("amazon.com", "amazon.jobs", "amazon.in"),
    "google": ("google.com",), "microsoft": ("microsoft.com",), "deloitte": ("deloitte.com",), "kpmg": ("kpmg.com",),
    "pwc": ("pwc.com", "pwc.in"), "flipkart": ("flipkart.com", "flipkartcareers.com"), "oracle": ("oracle.com",),
    "genpact": ("genpact.com",), "ltimindtree": ("ltimindtree.com",), "mindtree": ("mindtree.com", "ltimindtree.com"),
    "zoho": ("zohocorp.com", "zoho.com"), "reliance": ("ril.com", "jio.com", "relianceretail.com"),
    "airtel": ("airtel.com", "airtel.in"), "hdfc": ("hdfcbank.com", "hdfc.com"), "icici": ("icicibank.com", "icici.com"),
    "byjus": ("byjus.com",), "paytm": ("paytm.com",), "swiggy": ("swiggy.in", "swiggy.com"), "zomato": ("zomato.com",),
}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "rb.gy", "cutt.ly", "is.gd", "shorturl.at", "tiny.cc", "ow.ly"}
RISKY_TLDS = {"xyz", "top", "click", "buzz", "online", "site", "live", "icu", "work", "loan", "monster", "rest", "fun"}
UPI_HANDLES = r"(?:okaxis|oksbi|okhdfcbank|okicici|ybl|paytm|upi|ibl|axl|apl|fbl|kotak|icici|sbi|hdfcbank)"

_EMAIL_RE = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
_URL_RE = re.compile(r"https?://[^\s<>\"')\]]+", re.I)
_MONEY = r"(?:rs\.?|inr|₹)\s*[\d,]+(?:\.\d+)?|[\d,]+\s*(?:rs|rupees|/-)"

# (code, label, weight, patterns). Weights add up to a 0-100 score; a single fee request is enough for "high".
_RULES: list[tuple[str, str, int, list[str]]] = [
    ("fee_request", "Asks you to pay a fee or deposit to get the job", 55, [
        r"(registration|processing|training|joining|enrol?ment|application|verification|interview|onboarding|security|"
        r"caution|kit|laptop|uniform|id card|document(ation)?)\s+(fee|fees|charges?|amount|deposit|money)",
        r"(refundable|security|caution)\s+deposit",
        r"(pay|deposit|transfer|send)\s+(an?\s+)?(amount|fee|sum)?\s*(of\s+)?(" + _MONEY + r")",
        r"(" + _MONEY + r")\s*(is\s+)?(to be paid|payable|must be paid|non[- ]?refundable|refundable)",
        r"pay\s+(for|towards)\s+(the\s+)?(training|kit|laptop|uniform|certificat\w+|verification|background check)",
    ]),
    ("payment_channel", "Gives payment details (UPI, wallet or bank account)", 30, [
        r"\b[\w.-]{2,}@" + UPI_HANDLES + r"\b", r"\b(google ?pay|gpay|phone ?pe|paytm)\s*(number|no\.?|id|to)\b",
        r"\bifsc\b", r"\b(account|a/c)\s*(no|number)\b.{0,40}\d{9,18}", r"scan (the|this) qr",
    ]),
    ("sensitive_data", "Asks for an OTP, CVV, PIN or bank login", 45, [
        r"\b(share|send|tell|provide)\b.{0,30}\b(otp|cvv|upi pin|atm pin|net ?banking password)\b",
        r"\b(otp|cvv|upi pin)\b.{0,30}\b(share|send|provide)\b",
    ]),
    ("early_documents", "Wants identity or bank documents before any interview", 15, [
        r"(send|share|submit|upload)\b.{0,40}\b(aadhaar|aadhar|pan card|bank (details|statement|passbook)|cancelled cheque)\b"
        r".{0,60}\b(before|to (confirm|book|reserve)|immediately)",
    ]),
    ("no_interview", "Promises a job with no interview or selection process", 20, [
        r"\b(no|without( any)?)\s+(interview|selection process|test)\b", r"\bdirect (joining|selection|appointment)\b",
        r"\b(100|hundred)\s*%\s*(job|placement)\s*(guarantee|guaranteed|assured)", r"\bguaranteed (job|placement|selection)\b",
    ]),
    ("too_good", "Pay that is unrealistic for the work described", 20, [
        r"\bearn\b.{0,20}(" + _MONEY + r").{0,20}\b(per|a|/|every)\s*(day|daily|week|hour)\b",
        r"\b(daily|weekly) (payout|payment|income) of\b", r"\bearn (up ?to )?(" + _MONEY + r")\s*(daily|per day|a day)\b",
    ]),
    ("task_scam", "Looks like a paid-task scam (likes, reviews, ratings)", 30, [
        r"\b(like|subscribe to|rate|review)\b.{0,25}\b(youtube|videos?|products?|hotels?|apps?|google maps)\b.{0,40}\b(earn|paid|payment|commission)\b",
        r"\b(prepaid|merchant|vip)\s+tasks?\b", r"\btask[- ]based (job|work|income)\b",
    ]),
    ("pressure", "Pressures you to act or pay immediately", 10, [
        r"\b(within|in)\s+(24|48|12|2|1)\s*(hours|hrs|hour)\b", r"\b(limited|few) (seats|slots|vacancies) (left|only|remaining)\b",
        r"\boffer (will be|gets) (cancelled|withdrawn|revoked)\b.{0,40}\b(pay|deposit|fee)\b", r"\b(urgent|immediately)\b.{0,30}\b(pay|deposit|transfer)\b",
    ]),
    ("chat_only", "Recruitment happens only over WhatsApp or Telegram", 10, [
        r"\b(whats ?app|telegram)\b.{0,30}\b(only|for (further|more) (details|process)|to (apply|join|confirm))\b",
        r"wa\.me/\d+", r"t\.me/[\w_]+", r"chat\.whatsapp\.com",
    ]),
]
_COMPILED = [(code, label, w, [re.compile(p, re.I | re.S) for p in pats]) for code, label, w, pats in _RULES]


def _domain(addr_or_url: str) -> str:
    s = (addr_or_url or "").strip().lower()
    if "@" in s and "://" not in s:
        s = s.rsplit("@", 1)[1]
    elif "://" in s:
        s = urlparse(s).hostname or ""
    return s.strip(".>").removeprefix("www.")


def _registrable(domain: str) -> str:
    """example.co.in -> example.co.in, mail.example.com -> example.com (good enough for brand checks)."""
    parts = domain.split(".")
    if len(parts) >= 3 and parts[-2] in ("co", "com", "net", "org", "gov", "ac", "edu"):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def _official(domain: str, brand: str) -> bool:
    reg = _registrable(domain)
    return any(reg == d or domain.endswith("." + d) for d in BRANDS[brand])


def _brands_in(text: str) -> set[str]:
    low = re.sub(r"[^a-z0-9 ]", " ", text.lower())
    found = {b for b in BRANDS if re.search(rf"\b{b}\b", low)}
    if re.search(r"\btech ?mahindra\b", low):
        found.add("techmahindra")
    return found


def _snippet(text: str, m: re.Match) -> str:
    a, b = max(0, m.start() - 40), min(len(text), m.end() + 40)
    s = re.sub(r"\s+", " ", text[a:b]).strip()
    return ("…" if a else "") + s[:160] + ("…" if b < len(text) else "")


def assess(text: str, *, sender: str = "", company: str = "", title: str = "") -> dict:
    """Risk of a job post, recruiter email or offer being a scam. `sender` is an email address, if known."""
    body = f"{title}\n{text or ''}"[:30_000]
    signals: list[dict] = []
    notes: list[str] = []

    for code, label, weight, pats in _COMPILED:
        for p in pats:
            m = p.search(body)
            if m:
                signals.append({"code": code, "label": label, "weight": weight, "evidence": _snippet(body, m)})
                break

    claimed = _brands_in(f"{company} {title} {body[:3000]}")
    sender_domain = _domain(sender) if sender else ""
    domains = {_domain(u) for u in _URL_RE.findall(body)} | {d.lower() for d in _EMAIL_RE.findall(body)}
    if sender_domain:
        domains.add(sender_domain)
    domains.discard("")

    if sender_domain in FREE_MAIL and (claimed or company or re.search(r"\b(hr|recruit\w*|talent acquisition|human resources)\b", body, re.I)):
        who = ", ".join(sorted(claimed)).upper() if claimed else (company or "a company")
        signals.append({"code": "free_mail", "label": f"Claims to recruit for {who} but writes from a free email address",
                        "weight": 20, "evidence": sender})
    # Contact emails inside the text that use free mail while claiming a big brand.
    elif claimed and any(d in FREE_MAIL for d in domains):
        signals.append({"code": "free_mail", "label": "Uses a free email address (Gmail, Yahoo…) for a company recruitment",
                        "weight": 15, "evidence": next(d for d in sorted(domains) if d in FREE_MAIL)})

    for d in sorted(domains):
        if d in FREE_MAIL:
            continue
        for brand in _brands_in(d.replace("-", " ").replace(".", " ")) or ():
            if not _official(d, brand):
                signals.append({"code": "lookalike_domain", "label": f"Uses \"{brand}\" in a domain that isn't {brand.upper()}'s official site",
                                "weight": 35, "evidence": d})
                break
            if d == sender_domain:
                notes.append(f"Sent from {brand.upper()}'s official domain ({d}).")
        if d in SHORTENERS:
            signals.append({"code": "shortener", "label": "Hides its destination behind a link shortener", "weight": 5, "evidence": d})
        elif d.rsplit(".", 1)[-1] in RISKY_TLDS:
            signals.append({"code": "risky_tld", "label": f"Uses a .{d.rsplit('.', 1)[-1]} domain, common in throwaway scam sites",
                            "weight": 5, "evidence": d})

    # One signal per code (the strongest), then score.
    best: dict[str, dict] = {}
    for s in signals:
        if s["code"] not in best or s["weight"] > best[s["code"]]["weight"]:
            best[s["code"]] = s
    signals = sorted(best.values(), key=lambda s: -s["weight"])
    score = min(100, sum(s["weight"] for s in signals))
    level = "high" if score >= 50 else "medium" if score >= 25 else "low"
    return {"level": level, "score": score, "signals": signals, "notes": notes, "version": VERSION}


def assess_job(job) -> dict:
    return assess(job.description_text or "", company=job.company_name or "", title=job.title or "")
