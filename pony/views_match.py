"""Match Me: a profile in, four honest groups of awards out, with the reason for every rule."""
import streamlit as st

from . import common, matching, repo, ui
from . import sql_templates as q

ICONS = {matching.OK: "✅", matching.ASK: "❔", matching.NO: "❌"}
GROUP_HELP = {
    "Confirmed match": "Every rule we can check fits you, the listing is confirmed, and it has no extra written requirements.",
    "Possible match": "Every rule we can check fits, but the award lists requirements only you can confirm (shown with ❔).",
    "Unknown": "We can't tell yet. Fill in the detail marked ❔ above, or the listing still needs verification.",
    "Not a fit": "At least one rule clearly doesn't fit (marked ❌). Shown so you know why.",
}


def profile_inputs(prefix, user=None):
    """The profile widgets (also used by the what-if on the Insights page). Returns a profile dict."""
    year0, degree0 = common.split_level((user or {}).get("class_year") or "Junior")
    c1, c2, c3 = st.columns(3)
    with c1:
        year = st.selectbox("Class year", common.CLASS_YEARS, index=common.CLASS_YEARS.index(year0), key=f"{prefix}-year")
    degree = "Any"
    with c2:
        if year == "Graduate":
            labels = list(common.GRAD_DEGREES)
            degree = common.GRAD_DEGREES[st.selectbox("Graduate degree", labels, key=f"{prefix}-degree",
                                                      index=labels.index(common.degree_label(degree0)))]
        else:
            st.selectbox("Graduate degree", ["Not a graduate student"], disabled=True, key=f"{prefix}-degree-off")
    with c3:
        status_opts = ["", "Incoming", "Continuing"]
        s0 = (user or {}).get("student_status")
        status = st.selectbox("Incoming or continuing", status_opts, key=f"{prefix}-status",
                              index=status_opts.index(s0) if s0 in status_opts else 0,
                              format_func=lambda v: "Not sure / skip" if not v else f"{v} student") or None
    schools = {sc["school_id"]: sc["school_name"] for sc in repo.schools()}
    opts = [0] + list(schools)   # 0 = skipped
    c4, c5, c6 = st.columns(3)
    with c4:
        sid0 = (user or {}).get("school_id")
        school_id = st.selectbox("School", opts, key=f"{prefix}-school", index=opts.index(sid0) if sid0 in opts else 0,
                                 format_func=lambda i: "Skip" if not i else schools[i]) or None
    progs = {p["program_id"]: p["program_name"] for p in common.programs_for(school_id, year, degree)}
    popts = [0] + list(progs)
    with c5:
        pid0 = (user or {}).get("program_id")
        program_id = st.selectbox("Program", popts, key=f"{prefix}-program",
                                  index=popts.index(pid0) if pid0 in popts else 0,
                                  format_func=lambda i: "Skip" if not i else progs[i]) or None
    with c6:
        gpa_on = st.toggle("Include my GPA", key=f"{prefix}-gpa-on", value=True)
        gpa = st.slider("GPA", 0.0, 4.0, 3.3, 0.05, key=f"{prefix}-gpa", disabled=not gpa_on,
                        label_visibility="collapsed") if gpa_on else None
    level = common.join_level(year, degree)
    return {"level": level, "status": status, "school_id": school_id, "program_id": program_id,
            "gpa": gpa, "school_name": schools.get(school_id), "program_name": progs.get(program_id)}


def match_me():
    st.title("Match Me")
    st.write("Tell us about you, and we'll compare you with **every open award, rule by rule**. "
             "You'll see what fits (✅), what we can't check (❔), and what doesn't fit (❌).")
    u = common.user()
    with st.container(border=True):
        profile = profile_inputs("mm", u if common.is_student() else None)
        i1, i2 = st.columns(2)
        profile["interests"] = i1.multiselect("Interests (optional, helps ranking)",
                                              [i["interest_name"] for i in repo.interests()], key="mm-int")
        types = i2.multiselect("Funding type (optional)", repo.funding_types(), key="mm-types", placeholder="All types")
    st.caption("Your answers stay on this page. They are not saved and not sent to any AI.")

    result = matching.match(profile, types)
    counts = {g: len(v) for g, v in result.items()}
    c = st.columns(4)
    for col, g in zip(c, matching.GROUPS):
        col.metric(g, counts[g], help=GROUP_HELP[g])
    saved = repo.my_saved_map(u["user_id"]) if common.is_student() else {}
    acts = common.actions_for_viewer()
    tabs = st.tabs([f"{g} ({counts[g]})" for g in matching.GROUPS])
    for tab, g in zip(tabs, matching.GROUPS):
        with tab:
            st.caption(GROUP_HELP[g])
            rows = result[g]
            if not rows:
                st.write("None right now.")
            for r in rows[:12]:
                with st.container():
                    ui.listing_card(r, key=f"mm-{g[:3]}-{r['scholarship_id']}", saved_status=saved.get(r["scholarship_id"]),
                                    compact=True, show_actions=g != "Not a fit", **acts)
                    with st.expander(f"Why: rule by rule ({r['_points']} ranking points)"):
                        for res, text in r["_reasons"]:
                            st.markdown(f"{ICONS[res]} {ui.html.escape(text)}")
            if len(rows) > 12:
                st.caption(f"Showing the top 12 of {len(rows)}, ranked by points.")
    with st.expander("How Match Me works (and its SQL)"):
        st.markdown(matching.__doc__.split("\n", 1)[1])
        st.code((q.CATALOG_BASE + " AND " + q.OPEN_ONLY + q.CATALOG_ORDER).strip(), language="sql")
        st.caption("MySQL returns every open award with its class years, schools, programs, and criteria. "
                   "The rule-by-rule comparison runs in Python (pony/matching.py) so every reason can be shown.")
