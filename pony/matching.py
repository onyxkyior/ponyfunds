"""Eligibility: compares a student's profile with every current listing, rule by rule.

The same function (classify) feeds Match Me, the Scholarship Explorer and both chats, so one profile
gets the same opportunity IDs everywhere. Every listing lands in exactly one group:

  Made for your program     every rule fits and the listing names one of your programs
  For your school           every rule fits and the listing is limited to your school (not a program)
  Open to all SMU students  every rule fits and the listing has no school or program limit
  Conditional               every rule we can check fits, but it depends on something Pony Funds does
                            not ask (for example SMU-in-Japan participation, financial need, or a GPA
                            you chose not to share). The condition is shown right under the name.
  Needs an answer from you  a question you skipped decides it (class year, program, school, or
                            incoming/continuing). We name the missing fact.
  Not for you               a rule clearly doesn't fit (a known exclusion), with the reason.

School-wide availability never confirms eligibility on its own: a listing limited to Cox is "for your
school" only when we know you are in Cox, and a listing's own written condition still makes it
Conditional. Nothing is guessed: a listing is never called a match on a rule it does not publish.
Ranking inside a group: listings named for your program, then your school, then university-wide;
within those, accepting applications first, then program +3, school +2, shared topic +1,
published amount +1, deadline within 60 days +1.
"""
from datetime import date

from . import repo

PROGRAM, SCHOOL, UNIVERSITY = "Made for your program", "For your school", "Open to all SMU students"
CONDITIONAL, NEEDS, EXCLUDED = "Conditional", "Needs an answer from you", "Not for you"
GROUPS = [PROGRAM, SCHOOL, UNIVERSITY, CONDITIONAL, NEEDS, EXCLUDED]
MATCHES = [PROGRAM, SCHOOL, UNIVERSITY]
OK, ASK, NO = "fits", "unknown", "no"
UNDERGRAD_YEARS = ["Freshman", "Sophomore", "Junior", "Senior"]
SCOPE_RANK = {PROGRAM: 0, SCHOOL: 1, UNIVERSITY: 2}   # inside a group: made for you first
STATUS_RANK = {"open": 0, "upcoming": 1, "recurring_unconfirmed": 2, "unknown": 3, "closed": 4}


def _ids(v):
    return {int(x) for x in (v or "").split(";") if x}


def check(r, p, today=None):
    """Returns (group, points, reasons, extra) where extra = {"missing", "conditions", "scope"}.

    p: {"levels": set of level codes or None, "undergrad_unknown_year": bool, "status": str|None,
        "school_ids": set, "program_ids": set (bridged funding program ids), "programs_known": bool,
        "undeclared": bool, "gpa": float|None, "interests": [names]}"""
    reasons, missing, pts = [], [], 0
    codes = set((r.get("level_codes") or "").split(";")) - {""}
    mine = set(p["levels"]) if p.get("levels") else None
    undergrad_codes = codes & set(UNDERGRAD_YEARS)
    if not codes:
        reasons.append((OK, "Open to every class year"))
    elif mine is None:
        if p.get("undergrad_unknown_year") and set(UNDERGRAD_YEARS) <= codes:
            reasons.append((OK, f"Open to every undergraduate year ({r.get('levels')})"))
        elif p.get("undergrad_unknown_year") and not undergrad_codes:
            reasons.append((NO, f"Only for {r.get('levels')}"))
        else:
            reasons.append((ASK, f"Only for {r.get('levels')}; you didn't say your class year or degree level"))
            missing.append("your class year or degree level")
    else:
        grad_any = "Graduate" in codes and mine & {"Masters", "Professional", "PhD", "Graduate"}
        fits = bool(mine & codes) or bool(grad_any)
        reasons.append((OK, f"Class year: open to {r.get('levels')}") if fits
                       else (NO, f"Class year: only for {r.get('levels')}"))
    st_ = r.get("student_status")
    if st_ in (None, "", "Both"):
        reasons.append((OK, "Open to incoming and continuing students"))
    elif not p.get("status"):
        reasons.append((ASK, f"Only for {st_.lower()} students; you didn't say which you are"))
        missing.append("whether you are incoming or continuing")
    else:
        reasons.append((OK, f"For {st_.lower()} students, like you") if st_ == p["status"]
                       else (NO, f"Only for {st_.lower()} students"))
    scope = UNIVERSITY
    schools = _ids(r.get("school_ids"))
    mine_s = set(p.get("school_ids") or [])
    if not schools:
        reasons.append((OK, "Open to every SMU school"))
    elif not mine_s:
        reasons.append((ASK, f"Only for {r.get('eligible_schools')}; you didn't give a program or school"))
        missing.append("your program or school")
    elif mine_s & schools:
        reasons.append((OK, f"Limited to {r.get('eligible_schools')}, your school"))
        scope, pts = SCHOOL, pts + 2
    else:
        reasons.append((NO, f"Only for {r.get('eligible_schools')}"))
    programs = _ids(r.get("program_ids"))
    if programs:
        mine_p = set(p.get("program_ids") or [])
        if mine_p & programs:
            reasons.append((OK, f"Names your program ({r.get('eligible_programs')})"))
            scope, pts = PROGRAM, pts + 3
        elif not p.get("programs_known"):
            reasons.append((ASK, f"Only for {r.get('eligible_programs')}; you didn't give your program"))
            missing.append("your program")
        else:
            reasons.append((NO, f"Only for {r.get('eligible_programs')}"
                                + (" (undeclared students are not included)" if p.get("undeclared") else "")))
    conditional = []
    elig = (r.get("criteria") or {}).get("Eligibility", [])
    mins = [float(c["min_gpa"]) for c in elig if c["min_gpa"] is not None]
    if mins:
        need = max(mins)
        if p.get("gpa") is None:
            reasons.append((ASK, f"Requires a GPA of at least {need:.2f}; you didn't share yours (optional)"))
            conditional.append(f"Requires a GPA of at least {need:.2f}")
        elif p["gpa"] >= need:
            reasons.append((OK, f"GPA minimum {need:.2f}: yours is {p['gpa']:.2f}"))
        else:
            reasons.append((NO, f"Requires a GPA of at least {need:.2f} (yours is {p['gpa']:.2f})"))
    if r.get("condition_gate"):
        conditional.insert(0, r.get("decisive_condition"))
        reasons.append((ASK, f"Depends on {r.get('missing_fact') or 'a condition'}: {r.get('decisive_condition')}"))
    for t in (c["description"] for c in elig if c["min_gpa"] is None):
        reasons.append((ASK, f"Check yourself: {t}"))
    if r.get("eligibility_status") == "Needs verification" or r.get("consideration_method") == "Unconfirmed":
        reasons.append((ASK, "Pony Funds hasn't confirmed every detail of this listing yet"))
    tags = {t.strip() for t in (r.get("tags") or "").split(",") if t.strip()}
    shared = sorted(tags & set(p.get("interests") or []))
    if shared:
        pts += len(shared)
        reasons.append((OK, "Shares your interests: " + ", ".join(shared)))
    if r.get("award_amount") is not None:
        pts += 1
    if r.get("deadline") and 0 <= (r["deadline"] - (today or date.today())).days <= 60:
        pts += 1
    if any(x == NO for x, _ in reasons):
        group = EXCLUDED
    elif missing:
        group = NEEDS
    elif conditional:
        group = CONDITIONAL
    else:
        group = scope
    return group, pts, reasons, {"missing": missing, "conditions": [c for c in conditional if c], "scope": scope}


def classify(profile, rows=None, types=None, today=None):
    """Every current listing (or the given rows), sorted into GROUPS and ranked inside each group."""
    rows = repo.search_catalog(types=types or None) if rows is None else rows
    out = {g: [] for g in GROUPS}
    for r in rows:
        group, pts, reasons, extra = check(r, profile, today)
        out[group].append({**r, "_group": group, "_points": pts, "_reasons": reasons,
                           **{"_" + k: v for k, v in extra.items()}})
    for g in GROUPS:
        out[g].sort(key=lambda r: (SCOPE_RANK.get(r.get("_scope"), 3), STATUS_RANK.get(r.get("cycle_status"), 5),
                                   -r["_points"],
                                   r["deadline"] is None, r["deadline"] or date.max))
    return out


def ids(result, groups=None):
    groups = groups or [g for g in GROUPS if g != EXCLUDED]
    return sorted(r["scholarship_id"] for g in groups for r in result[g])


def match(profile, types=None, today=None):
    return classify(profile, types=types, today=today)


def counts(profile, types=None):
    return {g: len(v) for g, v in classify(profile, types=types).items()}
