"""Match Me: the shared profile in, six honest groups of awards out, with the reason for every rule."""
import streamlit as st

from . import common, matching, profile, repo, ui
from . import sql_templates as q

ICONS = {matching.OK: "✅", matching.ASK: "❔", matching.NO: "❌"}
GROUP_HELP = {
    matching.PROGRAM: "Every rule we can check fits, and the listing names your program.",
    matching.SCHOOL: "Every rule we can check fits, and the listing is limited to your school.",
    matching.UNIVERSITY: "Every rule we can check fits, and the listing is open across SMU.",
    matching.CONDITIONAL: "The rules we can check fit, but it depends on something we don't ask. "
                          "The condition is shown right under the name.",
    matching.NEEDS: "A question you skipped decides this one. We say which answer is missing.",
    matching.EXCLUDED: "A published rule clearly doesn't fit you (a known exclusion). Shown so you know why.",
}


def seed_from_account():
    """A signed-in student's saved answers fill an untouched profile once; a guest starts blank."""
    u = common.user()
    if not common.is_student() or st.session_state.get("pf_profile_seeded"):
        return
    st.session_state["pf_profile_seeded"] = True
    p = profile.get()
    if p["stage"] or p["programs"]:
        return
    year, degree = common.split_level(u.get("class_year") or "")
    stage = {"Masters": "Master's", "Professional": "Professional degree (JD, MDiv)",
             "PhD": "Research doctorate (PhD, SJD)"}.get(degree, "") if year == "Graduate" else (year or "")
    profile.update(stage=stage if stage in profile.STAGES else "", status=u.get("student_status") or "",
                   school_id=u.get("school_id"))


def what_needs_answers(result):
    """The missing facts that would move the most listings out of 'Needs an answer from you'."""
    from collections import Counter
    c = Counter(m for r in result[matching.NEEDS] for m in r.get("_missing", []))
    return c.most_common()


def zero_program_note(m, result):
    """A real program with no listing named for it is still a real program: say so, then show the rest."""
    if m.get("program_names") and not result[matching.PROGRAM]:
        names = " and ".join(m["program_names"])
        broader = sum(len(result[g]) for g in (matching.SCHOOL, matching.UNIVERSITY, matching.CONDITIONAL,
                                              matching.NEEDS))
        st.info(f"**0 listings name {names} yet.** That's about our catalog, not your program. "
                f"Below are the {broader} broader opportunities that aren't ruled out for you.")


def render_groups(result, key, saved=None, acts=None, limit=12, show_excluded=True):
    saved, acts = saved or {}, acts or {}
    for g in matching.GROUPS:
        rows = result[g]
        if g == matching.EXCLUDED:
            if show_excluded and rows:
                with st.expander(f"{g} ({len(rows)}): known exclusions, with the reason"):
                    for r in rows:
                        why = "; ".join(t for x, t in r["_reasons"] if x == matching.NO)
                        st.markdown(f"- **{ui.html.escape(r['title'])}**: {ui.html.escape(why)}")
            continue
        st.subheader(f"{g} ({len(rows)})")
        st.caption(GROUP_HELP[g])
        if not rows:
            st.write("None right now.")
        for r in rows[:limit]:
            ui.listing_card(r, key=f"{key}-{g[:4]}-{r['scholarship_id']}", saved_status=saved.get(r["scholarship_id"]),
                            compact=True, **acts)
            with st.expander(f"Why it's in this group: rule by rule ({r['_points']} ranking points)"):
                for res, text in r["_reasons"]:
                    st.markdown(f"{ICONS[res]} {ui.html.escape(text)}")
        if len(rows) > limit:
            st.caption(f"Showing the top {limit} of {len(rows)}: accepting applications first, then ranking points.")


def match_me():
    st.title("Match Me: find funding for me")
    st.write("Answer what you know and skip the rest. We compare you with **every current funding listing** "
             "(open, upcoming, and recurring ones whose dates aren't confirmed), rule by rule, and sort each one into a group. "
             "Nothing is pre-filled for guests, and GPA is optional.")
    seed_from_account()
    u = common.user()
    with st.container(border=True):
        m = profile.editor("mm", show_interests=True)
        types = st.multiselect("Funding type (optional)", repo.funding_types(), key="mm-types", placeholder="All types")
        if st.button("Start over (clear my answers)", key="mm-reset"):
            profile.reset()
            st.rerun()
    result = matching.classify(m, types=types or None)
    counts = {g: len(v) for g, v in result.items()}
    accepting = sum(1 for g in matching.GROUPS if g != matching.EXCLUDED
                    for r in result[g] if r.get("cycle_status") == "open")
    c = st.columns(4)
    c[0].metric("Fit you on every rule we can check", sum(counts[g] for g in matching.MATCHES))
    c[1].metric("Conditional", counts[matching.CONDITIONAL])
    c[2].metric("Need an answer from you", counts[matching.NEEDS])
    c[3].metric("Of those not excluded, accepting now", accepting)
    zero_program_note(m, result)
    need = what_needs_answers(result)
    if need:
        st.info("**Answer one more question to sort more listings:** "
                + "; ".join(f"{fact} (decides {n})" for fact, n in need[:3]) + ".")
    saved = repo.my_saved_map(u["user_id"]) if common.is_student() else {}
    render_groups(result, "mm", saved, common.actions_for_viewer())
    with st.expander("How Find funding for me works (and its SQL)"):
        st.markdown(matching.__doc__.split("\n", 1)[1])
        st.code((q.CATALOG_BASE + " AND " + q.OPEN_ONLY + q.CATALOG_ORDER).strip(), language="sql")
        st.caption("MySQL returns every current funding listing shown to students (deadline not passed) with its class "
                   "years, schools, programs, criteria and decisive condition. The rule-by-rule comparison runs in Python "
                   "(pony/matching.py) so every reason can be shown. Your program comes from the shared SMU academic "
                   "catalog (academic_programs), bridged to the funding rules by legacy_program_id.")
