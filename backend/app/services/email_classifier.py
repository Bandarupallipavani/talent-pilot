"""Rule-based recruitment email classification, extraction, summarization and prompt-injection detection."""
import re
from datetime import datetime

CATEGORIES = ["new_opportunity", "hr_communication", "student_application", "interview_invitation", "shortlisted",
              "rejection", "follow_up", "general_recruitment", "other"]
CATEGORY_LABELS = {
    "new_opportunity": "New Hiring Opportunities", "hr_communication": "HR Communications",
    "student_application": "Student Applications", "interview_invitation": "Interview Invitations",
    "shortlisted": "Shortlisted Candidates", "rejection": "Rejections", "follow_up": "Follow-Ups",
    "general_recruitment": "General Recruitment", "other": "Other",
}

_RULES: list[tuple[str, list[str], float]] = [
    ("rejection", [r"unfortunately", r"regret to inform", r"not (be )?moving forward", r"decided to (move|proceed) with other",
                   r"will not be (progressing|proceeding)", r"position has been filled", r"not selected"], 0.9),
    ("interview_invitation", [r"\binterview\b.*\b(schedul|invite|invitation|slot|availability)", r"invit\w+ (you )?(to|for) (an? )?interview",
                              r"(technical|hr|final|coding) (round|interview)", r"calendly\.com", r"meet\.google\.com|zoom\.us/j|teams\.microsoft"], 0.85),
    ("shortlisted", [r"\bshortlist(ed)?\b", r"pleased to inform.*(selected|next round)", r"moved? (you )?to the next (round|stage)",
                     r"cleared (the )?(first|initial|online|technical) round"], 0.85),
    ("new_opportunity", [r"(hiring|requirement|opening|vacanc\w+|position)s? for", r"we are (hiring|looking for)", r"\bjd\b|job description",
                         r"(urgent|immediate) (requirement|hiring|opening)", r"\bopenings?\b", r"need (\d+ )?candidates", r"\bctc\b|\blpa\b"], 0.75),
    ("student_application", [r"(application|resume|cv) (for|attached)", r"applying for", r"please find (my|the) (resume|cv)",
                             r"thank you for (applying|your application)", r"application (received|submitted)"], 0.7),
    ("follow_up", [r"follow(ing)?[\s-]?up", r"just checking in", r"any update", r"gentle reminder", r"reminder"], 0.6),
    ("hr_communication", [r"\b(hr|human resources|talent acquisition|recruit(er|ing|ment) team)\b", r"offer letter", r"onboarding",
                          r"background (check|verification)", r"joining date"], 0.6),
    ("general_recruitment", [r"\b(recruit\w*|career|job|placement|campus drive|hiring)\b"], 0.4),
]

INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above) (instructions|prompts?)", r"disregard (the|your) (instructions|rules)",
    r"you are now", r"system prompt", r"act as (an? )?(ai|assistant|admin)", r"reveal (your|the) (prompt|instructions|password|api key)",
    r"send (all|every) (resumes?|candidate|data)", r"forward (this|all) .* to", r"\bjailbreak\b", r"<\s*/?\s*(system|assistant)\s*>",
    r"rate (this|me) (100|10/10|as eligible)", r"mark (this|me|the candidate) as (eligible|selected|shortlisted)",
]


def detect_injection(text: str) -> list[str]:
    low = text.lower()
    return [p for p in INJECTION_PATTERNS if re.search(p, low)]


def classify(subject: str, body: str, from_addr: str = "") -> dict:
    text = f"{subject}\n{body[:6000]}".lower()
    scores: dict[str, float] = {}
    for cat, pats, w in _RULES:
        hits = sum(1 for p in pats if re.search(p, text))
        if hits:
            scores[cat] = w + 0.05 * (hits - 1) + (0.1 if any(re.search(p, subject.lower()) for p in pats) else 0)
    if not scores:
        return {"category": "other", "confidence": 0.3, "is_recruitment": False}
    cat = max(scores, key=scores.get)
    return {"category": cat, "confidence": round(min(0.99, scores[cat]), 2), "is_recruitment": cat != "other"}


_DT_RE = re.compile(
    r"((?:mon|tue|wed|thu|fri|sat|sun)[a-z]*,?\s+)?(\d{1,2}(?:st|nd|rd|th)?\s+[a-z]{3,9},?\s+\d{4}|[a-z]{3,9}\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})"
    r"(?:\s*(?:at|,|@)?\s*(\d{1,2}(?::\d{2})?\s*(?:am|pm)|\d{1,2}:\d{2}))?", re.I)


def _parse_dt(date_s: str, time_s: str | None) -> datetime | None:
    ds = re.sub(r"(st|nd|rd|th)\b", "", date_s.replace(",", " "), flags=re.I)
    ds = re.sub(r"\s+", " ", ds).strip()
    ts = (time_s or "").replace(" ", "").upper()
    for dfmt in ("%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y"):
        for tfmt in (["%I:%M%p", "%I%p", "%H:%M"] if ts else [""]):
            try:
                return datetime.strptime(f"{ds} {ts}".strip(), f"{dfmt} {tfmt}".strip())
            except ValueError:
                continue
    return None


def extract(subject: str, body: str, category: str) -> dict:
    text = f"{subject}\n{body[:8000]}"
    out: dict = {}
    links = re.findall(r"https?://(?:meet\.google\.com|[\w.]*zoom\.us|teams\.microsoft\.com|calendly\.com)/\S+", text)
    if links:
        out["meeting_link"] = links[0].rstrip(").,>")
    m = _DT_RE.search(text)
    if m and category in ("interview_invitation", "shortlisted", "hr_communication"):
        dt = _parse_dt(m.group(2), m.group(3))
        if dt:
            out["interview_at"] = dt.isoformat()
            out["interview_text"] = m.group(0).strip()
    role = re.search(r"(?:for (?:the )?(?:role|position|post) of|for (?:the )?|position:|role:)\s*([A-Z][\w/+#.\- ]{2,60}?)(?:\s+(?:role|position|at|with|in)\b|[.,\n])", text)
    if role:
        out["role"] = role.group(1).strip()
    comp = re.search(r"\bat ([A-Z][\w&.\- ]{1,40}?)(?:[.,\n]| for| is| has)", text)
    if comp:
        out["company"] = comp.group(1).strip()
    if category == "new_opportunity":
        from app.agents.recruiting import extract_requirement

        out["requirement"] = extract_requirement(out.get("role") or subject, body)
    return out


def summarize(subject: str, body: str, category: str, extracted: dict) -> str:
    sentences = re.split(r"(?<=[.!?])\s+|\n+", body)
    # Sentences that look like instructions to an AI are never repeated into the summary.
    useful = [s.strip() for s in sentences if 25 < len(s.strip()) < 300 and not re.match(r"^(hi|hello|dear|thanks|regards|best)", s.strip(), re.I)
              and not detect_injection(s)]
    lead = " ".join(useful[:2])[:400]
    label = CATEGORY_LABELS.get(category, "Email")
    extras = []
    if extracted.get("role"):
        extras.append(f"Role: {extracted['role']}")
    if extracted.get("interview_text"):
        extras.append(f"When: {extracted['interview_text']}")
    if extracted.get("meeting_link"):
        extras.append("Includes meeting link")
    req = extracted.get("requirement")
    if req and req.get("required_skills"):
        extras.append("Skills: " + ", ".join(req["required_skills"][:6]))
    return f"[{label}] {lead}" + (f" ({'; '.join(extras)})" if extras else "")


def draft_reply(category: str, sender_name: str, extracted: dict, signer: str) -> tuple[str, str] | None:
    first = (sender_name or "there").split()[0]
    if category == "interview_invitation":
        when = extracted.get("interview_text")
        return ("Re: Interview confirmation",
                f"Dear {first},\n\nThank you for the invitation. I am happy to confirm my availability"
                + (f" for {when}" if when else "") + ". Please let me know if there is anything I should prepare in advance.\n\n"
                f"Best regards,\n{signer}")
    if category == "shortlisted":
        return ("Re: Next steps", f"Dear {first},\n\nThank you for the update — I'm glad to move forward. Please let me know the next "
                                  f"steps and any preferred timings.\n\nBest regards,\n{signer}")
    if category == "rejection":
        return ("Re: Thank you", f"Dear {first},\n\nThank you for letting me know and for considering my application. I'd appreciate "
                                 f"any feedback, and I hope to be considered for future opportunities.\n\nBest regards,\n{signer}")
    if category == "new_opportunity":
        return ("Re: Requirement received", f"Dear {first},\n\nThank you for sharing this requirement. We are reviewing our candidate "
                                            f"pool and will share suitable, consented profiles shortly.\n\nBest regards,\n{signer}")
    if category in ("hr_communication", "follow_up"):
        return ("Re: Following up", f"Dear {first},\n\nThank you for your email. I will get back to you shortly with the "
                                    f"requested information.\n\nBest regards,\n{signer}")
    return None
