"""Match Me: compares a student's profile with every open award, rule by rule.

Each award gets one of four results, and every rule shows its reason:
  Confirmed match  - every rule we can check fits, the listing is confirmed, and it has
                     no extra written requirements we cannot check
  Possible match   - every rule we can check fits, but the award has written requirements
                     (like "first in your family to attend college") that only you can confirm
  Unknown          - we can't tell yet: you left a needed detail blank (for example your
                     program or GPA), or the listing's eligibility is not verified
  Not a fit        - at least one rule clearly doesn't fit (class year, school, program,
                     incoming/continuing, or a GPA minimum above yours)

Nothing is guessed: an award is never called a match on a rule it does not publish.
Ranking points (shown on screen): program-specific +3, school-specific +2, each shared
topic +1, published amount +1, deadline within 60 days +1.
"""
from datetime import date

from . import repo

GROUPS = ["Confirmed match", "Possible match", "Unknown", "Not a fit"]
OK, ASK, NO = "fits", "unknown", "no"


def _ids(v):
    return {int(x) for x in (v or "").split(";") if x}


def check(r, p, today=None):
    """Returns (group, points, reasons). reasons = [(result, text)], result in OK / ASK / NO.

    p: {"level": "Junior" | "Masters" | "Graduate" | ..., "status": "Incoming"|"Continuing"|None,
        "school_id": int|None, "program_id": int|None, "gpa": float|None, "interests": [names]}"""
    reasons, pts = [], 0
    codes = set((r.get("level_codes") or "").split(";")) - {""}
    lvl = p.get("level")
    if not lvl:
        reasons.append((ASK, "Class year: you didn't say"))
    else:
        grad_any = lvl == "Graduate" and codes & set(repo.GRAD_LEVELS)
        fits = lvl in codes or (lvl in repo.GRAD_DEGREES and "Graduate" in codes) or grad_any
        reasons.append((OK, f"Class year: open to {r.get('levels')}") if fits
                       else (NO, f"Class year: only for {r.get('levels')}"))
    st = r.get("student_status")
    if st == "Both":
        reasons.append((OK, "Open to incoming and continuing students"))
    elif not p.get("status"):
        reasons.append((ASK, f"Only for {st.lower()} students; you didn't say which you are"))
    else:
        reasons.append((OK, f"For {st.lower()} students, like you") if st == p["status"]
                       else (NO, f"Only for {st.lower()} students"))
    schools = _ids(r.get("school_ids"))
    if not schools:
        reasons.append((OK, "Open to all SMU schools"))
    elif not p.get("school_id"):
        reasons.append((ASK, f"Only for {r.get('eligible_schools')}; you didn't pick a school"))
    elif p["school_id"] in schools:
        reasons.append((OK, "Made for your school"))
        pts += 2
    else:
        reasons.append((NO, f"Only for {r.get('eligible_schools')}"))
    programs = _ids(r.get("program_ids"))
    if programs:
        if not p.get("program_id"):
            reasons.append((ASK, f"Only for {r.get('eligible_programs')}; you didn't pick a program"))
        elif p["program_id"] in programs:
            reasons.append((OK, "Made for your program"))
            pts += 3
        else:
            reasons.append((NO, f"Only for {r.get('eligible_programs')}"))
    elig = (r.get("criteria") or {}).get("Eligibility", [])
    mins = [float(c["min_gpa"]) for c in elig if c["min_gpa"] is not None]
    if not mins:
        reasons.append((OK, "No GPA minimum listed"))
    elif p.get("gpa") is None:
        reasons.append((ASK, f"Needs a GPA of at least {max(mins):.2f}; you didn't enter yours"))
    elif p["gpa"] >= max(mins):
        reasons.append((OK, f"GPA minimum {max(mins):.2f}: yours is {p['gpa']:.2f}"))
    else:
        reasons.append((NO, f"Needs a GPA of at least {max(mins):.2f} (yours is {p['gpa']:.2f})"))
    text_rules = [c["description"] for c in elig if c["min_gpa"] is None]
    for t in text_rules:
        reasons.append((ASK, f"Check yourself: {t}"))
    unverified = r.get("eligibility_status") == "Needs verification" or r.get("consideration_method") == "Unconfirmed"
    if unverified:
        reasons.append((ASK, "Pony Funds hasn't confirmed this listing's details yet"))
    tags = {t.strip() for t in (r.get("tags") or "").split(",") if t.strip()}
    shared = sorted(tags & set(p.get("interests") or []))
    if shared:
        pts += len(shared)
        reasons.append((OK, "Shares your interests: " + ", ".join(shared)))
    if r.get("award_amount") is not None:
        pts += 1
    if r.get("deadline") and 0 <= (r["deadline"] - (today or date.today())).days <= 60:
        pts += 1

    results = [x for x, _ in reasons]
    if NO in results:
        group = "Not a fit"
    elif any(x == ASK and not t.startswith("Check yourself") for x, t in reasons):
        group = "Unknown"
    elif text_rules:
        group = "Possible match"
    else:
        group = "Confirmed match"
    return group, pts, reasons


def match(profile, types=None, today=None):
    """All open awards, sorted into the four groups and ranked inside each group."""
    rows = repo.search_catalog(types=types or None)
    out = {g: [] for g in GROUPS}
    for r in rows:
        group, pts, reasons = check(r, profile, today)
        out[group].append({**r, "_group": group, "_points": pts, "_reasons": reasons})
    for g in GROUPS:
        out[g].sort(key=lambda r: (-r["_points"], r["deadline"] is None, r["deadline"] or date.max))
    return out


def counts(profile, types=None):
    m = match(profile, types)
    return {g: len(v) for g, v in m.items()}
