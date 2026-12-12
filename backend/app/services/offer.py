"""Offer-letter analysis: CTC breakdown, an in-hand pay estimate and clauses worth a second look.

Rule-based and explainable. Indian offer letters quote a "CTC" that bundles cash pay with things that are not monthly
cash (employer PF, gratuity, insurance, variable pay, one-time bonuses). This module separates those, estimates the
monthly take-home under the new income-tax regime, and points at clauses that students commonly regret not reading:
service bonds, training-cost recovery, withheld original certificates, long notice periods and bonus clawbacks.

Every number is an estimate with its assumptions listed; nothing here is legal or tax advice.
"""
import re

from app.services import scam
from app.services.email_classifier import _DT_RE, _parse_dt

VERSION = 1
DISCLAIMER = ("Estimates only, not legal or tax advice. In-hand pay depends on your state, tax choices and the employer's "
              "payroll rules. Ask HR for a monthly salary breakup and read every clause before you sign.")

# New tax regime, FY 2025-26 (Finance Act 2025): standard deduction ₹75,000; section 87A rebate makes income up to
# ₹12 lakh tax-free (with marginal relief just above it); 4% health and education cess.
TAX_YEAR = "FY 2025-26 (new regime)"
STANDARD_DEDUCTION = 75_000
SLABS = [(400_000, 0.0), (800_000, 0.05), (1_200_000, 0.10), (1_600_000, 0.15), (2_000_000, 0.20), (2_400_000, 0.25),
         (float("inf"), 0.30)]
REBATE_LIMIT = 1_200_000
CESS = 0.04
PF_RATE = 0.12
PF_WAGE_CEILING = 15_000  # many employers cap PF at 12% of ₹15,000 = ₹1,800 a month
PROFESSIONAL_TAX = 2_400  # most states charge up to ₹2,500 a year; some charge none

_NUM = r"(?<![\d.,])(?:\d{1,3}(?:,\d{2,3})+|\d+)(?:\.\d+)?(?![\d,]*\s*%)"
_AMOUNT_RE = re.compile(_NUM)
_LAKH_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(lpa|lakhs?|lacs?|l\b|crores?|cr\b)", re.I)

# kind: fixed | employer_pf | gratuity | insurance | variable | one_time | esop
COMPONENTS: list[tuple[str, str, str]] = [
    ("one_time", "Joining / sign-on bonus", r"(joining|sign[- ]?on|signing)\s*(bonus|amount)"),
    ("one_time", "Relocation", r"relocation"),
    ("one_time", "Retention bonus", r"retention\s*(bonus|pay)"),
    ("esop", "Stock / ESOP", r"\b(esops?|rsus?|stock options?|equity)\b"),
    ("employer_pf", "Employer PF contribution", r"(employer'?s?\s*(contribution\s*(to|towards)\s*)?(pf|provident|epf))|^\s*(pf|epf|provident fund)\b(?!.*employee)"),
    ("gratuity", "Gratuity", r"gratuity"),
    ("insurance", "Insurance", r"(insurance|mediclaim|health cover|group (term|health|medical))"),
    ("variable", "Variable / performance pay", r"(variable|performance)\s*(pay|bonus|incentive|linked|component)|\bincentives?\b|annual bonus|\bbonus\b(?!.*(statutory|joining|sign|retention))"),
    ("fixed", "Basic", r"\bbasic\b"),
    ("fixed", "HRA", r"\b(hra|house rent)"),
    ("fixed", "Special allowance", r"special\s*allowance"),
    ("fixed", "Conveyance / transport", r"(conveyance|transport)"),
    ("fixed", "LTA", r"\b(lta|leave travel)"),
    ("fixed", "Medical allowance", r"medical\s*(allowance|reimbursement)"),
    ("fixed", "Food / meal", r"(food|meal)\s*(coupons?|allowance|card)|sodexo|pluxee"),
    ("fixed", "Statutory bonus", r"statutory\s*bonus"),
    ("fixed", "Other allowance", r"(flexi(ble)?|other|city compensatory|telephone|internet|communication|dearness|shift)\s*(allowance|benefit|pay|plan)|\ballowance\b"),
]
_COMPONENT_RES = [(k, label, re.compile(p, re.I)) for k, label, p in COMPONENTS]
_TOTAL_RE = re.compile(r"^\W*(total|gross|net|annual ctc|ctc|cost to (the )?company|sub[- ]?total|take[- ]home|in[- ]hand)", re.I)
_DEDUCTION_RE = re.compile(r"(employee'?s?\s*(contribution|pf|share)|professional tax|\btds\b|income tax|deduction)", re.I)


def parse_amount(s: str) -> float | None:
    """'6,50,000' -> 650000; '6.5 LPA' -> 650000; '1.2 crore' -> 12000000."""
    m = _LAKH_RE.search(s)
    if m:
        v = float(m.group(1))
        return v * (10_000_000 if m.group(2).lower().startswith("c") else 100_000)
    m = _AMOUNT_RE.search(s)
    return float(m.group(0).replace(",", "")) if m else None


def _amounts(line: str) -> list[float]:
    out = []
    for m in _AMOUNT_RE.finditer(line):
        v = float(m.group(0).replace(",", ""))
        if v >= 100 and not (1900 <= v <= 2100 and "," not in m.group(0)):  # skip small numbers and bare years
            out.append(v)
    return out


def find_ctc(text: str) -> float | None:
    cands = []
    for m in re.finditer(r"(ctc|cost to (the )?company|annual (compensation|package|salary|remuneration)|total (annual )?(compensation|package)|package of)", text, re.I):
        window = text[m.end(): m.end() + 120]
        lk = _LAKH_RE.search(window)
        if lk and lk.start() < 40:
            cands.append(parse_amount(lk.group(0)))
            continue
        nums = _amounts(window)
        if nums:
            cands.append(nums[0] if len(nums) == 1 else max(nums[:2]))
    plausible = [c for c in cands if c and 50_000 <= c <= 100_000_000]
    return max(plausible) if plausible else None


def extract_components(text: str, ctc: float | None) -> list[dict]:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    rows: list[tuple[str, str, list[float], str]] = []
    for ln in lines:
        if _TOTAL_RE.search(ln) or _DEDUCTION_RE.search(ln):
            continue
        nums = _amounts(ln)
        if not nums or len(ln) > 160:
            continue
        for kind, label, rx in _COMPONENT_RES:
            if rx.search(ln):
                rows.append((kind, label, nums, ln.lower()))
                break
    if not rows:
        return []
    # Decide per document whether single-number rows are monthly or annual: whichever makes them add up to the CTC.
    singles = sum(n[0] for _, _, n, _ in rows if len(n) == 1)
    monthly_mode = bool(ctc) and singles > 0 and abs(singles * 12 - ctc) < abs(singles - ctc)
    out: dict[str, dict] = {}
    for kind, label, nums, low in rows:
        if len(nums) >= 2 and 10 <= max(nums[:2]) / max(1, min(nums[:2])) <= 14:
            annual = max(nums[:2])
        elif re.search(r"per month|p\.?\s?m\.?\b|monthly|/\s*month", low):
            annual = nums[0] * 12
        elif re.search(r"per annum|p\.?\s?a\.?\b|annual|yearly|/\s*year", low):
            annual = nums[0]
        else:
            annual = nums[0] * 12 if monthly_mode else nums[0]
        key = f"{kind}:{label}"
        if key in out:  # e.g. two "Other allowance" lines
            out[key]["annual"] += annual
        else:
            out[key] = {"kind": kind, "label": label, "annual": annual}
    for c in out.values():
        c["annual"] = round(c["annual"])
        c["monthly"] = round(c["annual"] / 12)
    return list(out.values())


def income_tax(annual_income: float) -> float:
    taxable = max(0.0, annual_income - STANDARD_DEDUCTION)
    tax, lower = 0.0, 0.0
    for upper, rate in SLABS:
        if taxable > lower:
            tax += (min(taxable, upper) - lower) * rate
        lower = upper
    if taxable <= REBATE_LIMIT:
        tax = 0.0
    else:
        tax = min(tax, taxable - REBATE_LIMIT)  # marginal relief just above the rebate limit
    return round(tax * (1 + CESS))


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.;!?])\s+|\n{2,}", re.sub(r"[ \t]+", " ", text)) if s.strip()]


def _duration_months(s: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(\(\w+\)\s*)?(years?|yrs?|months?|days?)", s, re.I)
    if not m:
        return None
    v, unit = float(m.group(1)), m.group(3).lower()
    return v * 12 if unit.startswith("y") else v / 30 if unit.startswith("d") else v


def _flag(flags, code, severity, title, detail, evidence=""):
    flags.append({"code": code, "severity": severity, "title": title, "detail": detail, "evidence": evidence[:300]})


def clauses(text: str) -> list[dict]:
    flags: list[dict] = []
    seen: set[str] = set()
    for s in _sentences(text):
        low = s.lower()
        if "bond" not in seen and re.search(r"service (agreement|bond)|\bbond\b|liquidated damages|minimum (service )?(period|tenure)|commit(ment)? to (serve|work)", low):
            seen.add("bond")
            amt = parse_amount(s) if re.search(r"(rs\.?|inr|₹|lakh|lpa)", low) else None
            dur = _duration_months(s)
            detail = "You may have to pay the company if you leave early."
            if dur:
                detail += f" Period: about {dur:g} months."
            if amt:
                detail += f" Amount mentioned: ₹{amt:,.0f}."
            detail += " Ask for the exact amount, whether it reduces over time, and how it's enforced, in writing."
            _flag(flags, "service_bond", "high", "Service bond / minimum service period", detail, s)
        if "training_cost" not in seen and re.search(r"(cost|expenses?|fees?) of (the )?training|training (cost|expenses?|fees?)", low) \
                and re.search(r"recover|reimburse|repa(y|id)|pay back|refund|deduct|liable", low):
            seen.add("training_cost")
            _flag(flags, "training_cost", "high", "Training-cost recovery",
                  "The company can recover training costs from you. Ask how the amount is calculated and when it applies.", s)
        if "originals" not in seen and re.search(r"original", low) and re.search(r"certificate|mark ?sheet|document|degree", low) \
                and re.search(r"retain|retention|kept|custody|deposit|hold|submit", low) and not re.search(r"verif\w+ and (returned|return)", low):
            seen.add("originals")
            _flag(flags, "original_documents", "high", "Original certificates may be kept by the employer",
                  "Holding original certificates is often used to enforce bonds. You can offer originals for verification "
                  "and ask for them back the same day.", s)
        if "notice" not in seen and "notice" in low:
            m = re.search(r"(\d+)\s*(\(\w+\)\s*)?(days?|months?)['’]?\s*(written\s*)?notice|notice period\D{0,30}(\d+)\s*(\(\w+\)\s*)?(days?|months?)", low)
            if m:
                n, unit = (m.group(1), m.group(3)) if m.group(1) else (m.group(5), m.group(7))
                days = int(n) * (30 if unit.startswith("month") else 1)
                seen.add("notice")
                if days >= 90:
                    _flag(flags, "notice_period", "high", f"Long notice period ({days} days)",
                          "A 90-day notice makes switching jobs slower; many employers won't wait that long for you.", s)
                elif days > 60:
                    _flag(flags, "notice_period", "medium", f"Notice period of {days} days", "Longer than the usual 30-60 days.", s)
                else:
                    _flag(flags, "notice_period", "info", f"Notice period of {days} days", "Within the usual range.", s)
        if "probation" not in seen and "probation" in low:
            dur = _duration_months(s)
            if dur:
                seen.add("probation")
                if dur > 6:
                    _flag(flags, "probation", "medium", f"Probation of {dur:g} months",
                          "Longer than the usual 3-6 months. Confirmation and some benefits may wait until it ends.", s)
                else:
                    _flag(flags, "probation", "info", f"Probation of {dur:g} months", "Within the usual range.", s)
        if "non_compete" not in seen and re.search(r"non[- ]?compet|not (join|work for) (any )?(competitor|client)", low):
            seen.add("non_compete")
            _flag(flags, "non_compete", "medium", "Non-compete clause",
                  "Restrictions after you leave are generally unenforceable in India (Section 27, Indian Contract Act), "
                  "but read the wording and ask HR what it covers.", s)
        if "clawback" not in seen and re.search(r"(joining|sign[- ]?on|relocation|retention) (bonus|amount|allowance)", low) \
                and re.search(r"repa(y|id)|refund|recover|return|claw ?back|pro[- ]?rata", low):
            seen.add("clawback")
            dur = _duration_months(s)
            _flag(flags, "bonus_clawback", "medium", "Bonus must be repaid if you leave early",
                  "Count this bonus as yours only after" + (f" {dur:g} months." if dur else " the stated period."), s)
        if "termination" not in seen and re.search(r"(company|employer|management) (may|can|reserves the right to) terminate", low) \
                and re.search(r"without (any )?(notice|reason|cause|assigning)", low):
            seen.add("termination")
            _flag(flags, "one_sided_termination", "medium", "The company can end the job without notice",
                  "Check whether the notice you must give is matched by the notice the company gives you.", s)
        if "transfer" not in seen and re.search(r"(transfer(red|able)?|posted|deput\w+|relocat\w+)\b.{0,40}\b(any|anywhere|other) (location|place|office|city|part)", low):
            seen.add("transfer")
            _flag(flags, "transfer", "info", "You can be transferred to any location", "Common in services companies; ask about the likely posting.", s)
        if "bgv" not in seen and re.search(r"background (verification|check)|subject to (satisfactory )?verification", low):
            seen.add("bgv")
            _flag(flags, "background_check", "info", "Offer depends on background verification",
                  "Keep mark sheets, ID and any experience letters ready, and make sure your resume matches them.", s)
    return flags


def _company(text: str) -> str | None:
    for ln in text.splitlines()[:25]:
        m = re.search(r"([A-Z][\w&.,' -]{1,60}?\b(Private Limited|Pvt\.? ?Ltd\.?|Limited|Ltd\.?|LLP|Inc\.?|Technologies|Solutions|Services))", ln)
        if m:
            return m.group(1).strip(" ,.")
    return None


def _role(text: str) -> str | None:
    m = re.search(r"(?:position|designation|role|post)\s*(?:of|as|:|-)\s*[\"“']?([A-Z][\w /&+().-]{2,60}?)[\"”']?(?:\s+(?:at|in|with|on|for)\b|[.,\n])", text) \
        or re.search(r"appoint(?:ed|ing)? you as (?:an? )?[\"“']?([A-Z][\w /&+().-]{2,60}?)[\"”']?(?:\s+(?:at|in|with|on|for)\b|[.,\n])", text)
    return m.group(1).strip() if m else None


def _date_after(text: str, pattern: str) -> str | None:
    m = re.search(pattern, text, re.I)
    if not m:
        return None
    d = _DT_RE.search(text[m.end(): m.end() + 80])
    if not d:
        return None
    dt = _parse_dt(d.group(2), None)
    return dt.date().isoformat() if dt else None


def analyze(text: str, *, company: str | None = None, role: str | None = None) -> dict:
    text = (text or "")[:60_000]
    ctc = find_ctc(text)
    comps = extract_components(text, ctc)
    by_kind: dict[str, float] = {}
    for c in comps:
        by_kind[c["kind"]] = by_kind.get(c["kind"], 0) + c["annual"]
    comp_total = sum(by_kind.values())
    assumptions: list[str] = []
    ctc_source = "stated"
    if not ctc and comp_total:
        ctc, ctc_source = comp_total, "sum_of_components"
    elif not ctc:
        ctc_source = "missing"

    fixed = by_kind.get("fixed", 0.0)
    if ctc and not fixed:
        fixed = max(0.0, ctc - sum(v for k, v in by_kind.items() if k != "fixed"))
        assumptions.append("No fixed-pay breakup was found, so everything in the CTC that isn't listed as variable, "
                           "PF, gratuity, insurance or a one-time bonus is treated as fixed pay.")
    basic = next((c["annual"] for c in comps if c["label"] == "Basic"), None)
    if basic is None and fixed:
        basic = fixed * 0.5
        assumptions.append("Basic pay isn't stated; assumed to be 50% of fixed pay.")
    employer_pf = by_kind.get("employer_pf", 0.0)
    if employer_pf:
        employee_pf = employer_pf
        assumptions.append("Your PF deduction is assumed to equal the employer's PF contribution.")
    elif basic:
        employee_pf = min(basic * PF_RATE, PF_WAGE_CEILING * PF_RATE * 12)
        assumptions.append("PF deduction assumed at 12% of basic, capped at ₹1,800 a month (many employers use this cap).")
    else:
        employee_pf = 0.0
    tax = income_tax(fixed) if fixed else 0
    assumptions.append(f"Income tax uses {TAX_YEAR} slabs with the ₹{STANDARD_DEDUCTION:,} standard deduction, on fixed pay only.")
    assumptions.append(f"Professional tax assumed at ₹{PROFESSIONAL_TAX:,} a year (varies by state; some states charge none).")
    if fixed > 5_000_000:
        assumptions.append("Income above ₹50 lakh also attracts a surcharge, which this estimate leaves out.")
    in_hand_annual = max(0.0, fixed - employee_pf - PROFESSIONAL_TAX - tax) if fixed else 0.0

    variable = by_kind.get("variable", 0.0)
    not_monthly_cash = sum(by_kind.get(k, 0.0) for k in ("employer_pf", "gratuity", "insurance", "variable", "one_time", "esop"))
    flags = clauses(text)
    if ctc and variable / ctc > 0.2:
        _flag(flags, "high_variable", "medium", f"{variable / ctc:.0%} of the CTC is variable pay",
              "Variable pay depends on company and individual performance and is often paid out below 100%.")
    if ctc and not_monthly_cash / ctc > 0.25:
        _flag(flags, "ctc_inflation", "info", f"{not_monthly_cash / ctc:.0%} of the CTC isn't monthly cash",
              "Employer PF, gratuity, insurance, variable pay and one-time bonuses are counted in the CTC but don't reach your monthly salary.")
    if ctc_source == "missing":
        _flag(flags, "no_ctc", "medium", "No CTC figure found",
              "Ask HR for the annual CTC and a component-wise salary breakup before you accept.")
    risk = scam.assess(text, company=company or "")
    if risk["level"] != "low":
        _flag(flags, "scam_risk", "high", "Looks like a possible job scam",
              "; ".join(s["label"] for s in risk["signals"][:3]) + ". Genuine employers never ask you to pay to join.")
    order = {"high": 0, "medium": 1, "info": 2}
    flags.sort(key=lambda f: order[f["severity"]])

    return {
        "version": VERSION,
        "company": company or _company(text),
        "role": role or _role(text),
        "joining_date": _date_after(text, r"(date of joining|joining date|join (us )?on|report(ing)? (to \w+ )?on)"),
        "valid_until": _date_after(text, r"(valid (till|until|up to)|accept (this offer )?(by|before)|on or before)"),
        "ctc": {"annual": round(ctc) if ctc else None, "monthly": round(ctc / 12) if ctc else None, "source": ctc_source},
        "components": comps,
        "breakdown": {k: round(by_kind.get(k, 0.0)) for k in ("fixed", "variable", "employer_pf", "gratuity", "insurance", "one_time", "esop")}
                     | ({"fixed": round(fixed)} if fixed else {}),
        "in_hand": {
            "monthly": round(in_hand_annual / 12) if fixed else None,
            "annual": round(in_hand_annual) if fixed else None,
            "fixed_annual": round(fixed) if fixed else None,
            "employee_pf_annual": round(employee_pf),
            "professional_tax_annual": PROFESSIONAL_TAX if fixed else 0,
            "income_tax_annual": tax,
            "tax_year": TAX_YEAR,
            "assumptions": assumptions,
        },
        "flags": flags,
        "scam": risk,
        "disclaimer": DISCLAIMER,
    }
