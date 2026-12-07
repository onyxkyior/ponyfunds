"""One student profile, shared by every screen (Explorer, Match Me, Knowledge Assistant, Ask Pony).

A new guest starts with nothing answered: no class year, no program, no GPA. GPA is opt-in. Whatever
the student answers on one screen is what the next screen shows, because every screen reads and writes
the same st.session_state["pf_profile"].
"""
import streamlit as st

from . import academic, repo

KEY = "pf_profile"
STAGES = ["", "Freshman", "Sophomore", "Junior", "Senior", "Undergraduate (year not sure)", "Master's",
          "Professional degree (JD, MDiv)", "Research doctorate (PhD, SJD)",
          "Professional doctorate (EdD, DE, DMin, DLS)", "Graduate certificate", "I'm not sure"]
STAGE_LEVELS = {"Freshman": {"Freshman"}, "Sophomore": {"Sophomore"}, "Junior": {"Junior"}, "Senior": {"Senior"},
                "Master's": {"Masters", "Graduate"}, "Professional degree (JD, MDiv)": {"Professional", "Graduate"},
                "Research doctorate (PhD, SJD)": {"PhD", "Graduate"},
                "Professional doctorate (EdD, DE, DMin, DLS)": {"Professional", "Graduate"},
                "Graduate certificate": {"Graduate"}}
STAGE_TO_LEVEL_LABEL = {"Freshman": "Undergraduate", "Sophomore": "Undergraduate", "Junior": "Undergraduate",
                        "Senior": "Undergraduate", "Undergraduate (year not sure)": "Undergraduate",
                        "Master's": "Master's", "Professional degree (JD, MDiv)": "Professional degree (JD, MDiv)",
                        "Research doctorate (PhD, SJD)": "Research doctorate (PhD, SJD)",
                        "Professional doctorate (EdD, DE, DMin, DLS)": "Professional doctorate (EdD, DE, DMin, DLS)",
                        "Graduate certificate": "Certificate"}
STATUSES = ["", "Incoming", "Continuing"]
BLANK = {"stage": "", "programs": [], "program_not_sure": False, "school_id": None, "status": "",
         "gpa_on": False, "gpa": 3.0, "interests": []}


def get():
    p = st.session_state.get(KEY)
    if p is None:
        p = dict(BLANK, programs=[], interests=[])
        st.session_state[KEY] = p
    return p


def update(**kw):
    get().update(kw)


def reset():
    st.session_state[KEY] = dict(BLANK, programs=[], interests=[])


def from_filters(f):
    """A profile from the natural-language search filters (smart_search), without touching the session."""
    p = dict(BLANK, programs=list(f.get("catalog_programs") or []), interests=list(f.get("topics") or []))
    if not p["programs"] and f.get("program"):          # a program named the older way (e.g. "MSBA")
        from . import db
        row = db.fetch_one("""SELECT ap.academic_program_id AS id FROM academic_programs ap JOIN programs p
                              ON p.program_id = ap.legacy_program_id WHERE p.program_code = %s
                              ORDER BY ap.offering_type = 'major' DESC, ap.academic_program_id LIMIT 1""",
                           (f["program"],))
        if row:
            p["programs"] = [row["id"]]
    if f.get("year"):
        p["stage"] = f["year"]
    elif f.get("level_group") == "Graduate":
        p["stage"] = {"Masters": "Master's", "Professional": "Professional degree (JD, MDiv)",
                      "PhD": "Research doctorate (PhD, SJD)"}.get(f.get("degree"), "")
        if not p["stage"]:
            p["graduate_any"] = True
    elif f.get("level_group") == "Undergraduate":
        p["stage"] = "Undergraduate (year not sure)"
    if f.get("school_id"):
        p["school_id"] = f["school_id"]
    elif f.get("school"):
        p["school_id"] = next((s["school_id"] for s in repo.schools() if s["school_code"] == f["school"]), None)
    p["status"] = f.get("student_status") or ""
    if f.get("gpa") is not None:
        p.update(gpa_on=True, gpa=float(f["gpa"]))
    return p


def to_filters(p=None):
    """The shared profile as natural-language-search filters (for Ask Pony follow-ups)."""
    from . import smart_search
    p = p or get()
    f = smart_search.empty_filters()
    stage = p.get("stage") or ""
    if stage in ("Freshman", "Sophomore", "Junior", "Senior"):
        f["year"] = stage
    elif stage == "Undergraduate (year not sure)":
        f["level_group"] = "Undergraduate"
    elif stage in STAGE_LEVELS:
        f["level_group"] = "Graduate"
        f["degree"] = {"Master's": "Masters", "Research doctorate (PhD, SJD)": "PhD"}.get(
            stage, "Professional" if "Professional" in stage else None)
    f["catalog_programs"] = list(p.get("programs") or [])
    if p.get("school_id"):
        f["school"] = next((s["school_code"] for s in repo.schools() if s["school_id"] == p["school_id"]), None)
    f["student_status"] = p.get("status") or None
    if p.get("gpa_on"):
        f["gpa"] = float(p["gpa"])
    return f


def to_match(p=None):
    """The profile in the shape pony/matching.py checks, plus a plain description and what is missing."""
    p = p or get()
    facts = academic.profile_facts(p.get("programs") or [])
    levels = set(STAGE_LEVELS.get(p.get("stage"), set()))
    if p.get("graduate_any"):
        levels = {"Graduate", "Masters", "Professional", "PhD"} if not levels else levels
    if not levels and facts["levels"]:
        levels = set(facts["levels"]) | ({"Graduate"} if facts["levels"] else set())
    schools = set(facts["school_ids"])
    if p.get("school_id") and not schools:
        schools = {p["school_id"]}
    programs_known = bool(p.get("programs")) and not p.get("program_not_sure")
    out = {"levels": levels or None,
           "undergrad_unknown_year": p.get("stage") == "Undergraduate (year not sure)" or (
               not p.get("stage") and (facts["undeclared"] or facts["bachelor"])),
           "status": p.get("status") or None, "school_ids": schools,
           "program_ids": set(facts["legacy_program_ids"]), "programs_known": programs_known,
           "undeclared": facts["undeclared"], "gpa": float(p["gpa"]) if p.get("gpa_on") else None,
           "interests": list(p.get("interests") or []), "program_names": facts["names"]}
    out["summary"] = describe(p, facts)
    return out


def describe(p=None, facts=None):
    p = p or get()
    facts = facts or academic.profile_facts(p.get("programs") or [])
    bits = []
    if p.get("stage") and p["stage"] != "I'm not sure":
        bits.append(p["stage"])
    if facts["names"]:
        bits.append(" + ".join(facts["names"]))
    elif facts["undeclared"]:
        bits.append("Undeclared / pre-major")
    elif p.get("program_not_sure"):
        bits.append("program not sure")
    if p.get("status"):
        bits.append(f"{p['status'].lower()} student")
    if p.get("gpa_on"):
        bits.append(f"GPA {float(p['gpa']):.2f}")
    return ", ".join(bits) or "Nothing answered yet"


# ---------------------------------------------------------------------------
# The editor (same widgets on every screen; keys differ per screen)
# ---------------------------------------------------------------------------
def _sync(prefix, field, transform=lambda v: v):
    def cb():
        update(**{field: transform(st.session_state[f"{prefix}-{field}"])})
    return cb


def editor(prefix, show_interests=False):
    """Draws the profile questions and returns to_match(). Every answer is optional."""
    p = get()
    schools = {s["school_id"]: s["school_name"] for s in repo.schools()}
    c1, c2 = st.columns(2)
    st.session_state[f"{prefix}-stage"] = p["stage"]
    c1.selectbox("Where are you in school?", STAGES, key=f"{prefix}-stage", on_change=_sync(prefix, "stage"),
                 format_func=lambda v: "Not answered" if not v else v)
    st.session_state[f"{prefix}-status"] = p["status"]
    c2.selectbox("Incoming or continuing?", STATUSES, key=f"{prefix}-status", on_change=_sync(prefix, "status"),
                 format_func=lambda v: "Not answered / skip" if not v else f"{v} student")
    c3, _ = st.columns([1, 1])
    c4 = st.container()
    opts = [0] + list(schools)                    # 0 = all schools (a real option, so it shows its label)
    st.session_state[f"{prefix}-school_id"] = p["school_id"] if p["school_id"] in schools else 0
    c3.selectbox("School (optional)", opts, key=f"{prefix}-school_id",
                 on_change=_sync(prefix, "school_id", lambda v: v or None),
                 format_func=lambda i: "All schools / skip" if not i else schools[i])
    level_label = STAGE_TO_LEVEL_LABEL.get(p["stage"])
    rows = academic.choices(level_label, p["school_id"])
    chosen = [i for i in p["programs"] if i]
    known = {r["id"]: r for r in rows}
    for r in academic.by_id(chosen):          # keep earlier answers visible even if the filter changed
        known.setdefault(r["id"], r)
    labels = {i: _option_label(r) for i, r in known.items()}
    st.session_state[f"{prefix}-programs"] = [i for i in chosen if i in labels]
    with c4:
        st.multiselect("Your program(s): type a name or abbreviation (e.g. MSAIB, JD, Finance BBA)",
                       list(labels), key=f"{prefix}-programs", on_change=_sync(prefix, "programs", list),
                       format_func=lambda i: labels.get(i, str(i)), placeholder="Not answered (skip)",
                       max_selections=3, select_all=False, filter_mode="contains",
                       help="Pick two for a double major. Undeclared / pre-major is in the list for undergraduates. "
                            "Typing MSAIB, JD or Finance shows only the programs whose name or abbreviation "
                            "contains those letters.")
    c5, c6, c7 = st.columns([1.2, 1, 1])
    st.session_state[f"{prefix}-program_not_sure"] = p["program_not_sure"]
    c5.checkbox("I'm not sure of my program", key=f"{prefix}-program_not_sure",
                on_change=_sync(prefix, "program_not_sure"))
    st.session_state[f"{prefix}-gpa_on"] = p["gpa_on"]
    c6.checkbox("Add my GPA (optional)", key=f"{prefix}-gpa_on", on_change=_sync(prefix, "gpa_on"))
    if p["gpa_on"]:
        st.session_state[f"{prefix}-gpa"] = float(p["gpa"])
        c7.number_input("GPA", 0.0, 4.0, step=0.05, key=f"{prefix}-gpa", on_change=_sync(prefix, "gpa", float),
                        label_visibility="collapsed")
    if show_interests:
        names = [i["interest_name"] for i in repo.interests()]
        st.session_state[f"{prefix}-interests"] = [i for i in p["interests"] if i in names]
        st.multiselect("Interests (optional, helps ranking)", names, key=f"{prefix}-interests",
                       on_change=_sync(prefix, "interests", list))
    m = to_match()
    st.caption(f"Your profile: **{m['summary']}**. It stays in this browser tab, is shared by Explorer, Match Me, "
               "the Knowledge Assistant and Ask Pony, and is never saved or sent to an AI unless you ask a question.")
    return m


def _option_label(r):
    """What the picker shows and searches: the full name first, then the words students type."""
    lab = r["label"]
    if r.get("search_terms"):
        lab += f" — also: {r['search_terms']}"
    else:
        short = [a for a in r["aliases"] if len(a) <= 8 and a.replace(".", "").isupper() and a not in lab]
        if short:
            lab += f" — also: {', '.join(short[:3])}"
    if r.get("status_note") and r.get("display_name") and r.get("program_name") \
            and r["program_name"].lower() not in lab.lower():
        lab += f" (registrar name: {r['program_name']})"
    return lab
