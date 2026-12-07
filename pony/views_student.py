"""Student screens: My Saved Scholarships and My Profile."""
import streamlit as st

from . import calendar_export, common, repo, ui
from . import sql_templates as q


def _require_student():
    u = common.user()
    if not u or u["role"] != "student":
        st.warning("Please sign in with a student account to see this page.")
        st.stop()
    return u


def my_saved():
    u = _require_student()
    st.title("My Applications")
    st.write("Your saved awards and where each application stands. Change a status, add a note, or remove one.")
    ui.show_flash()
    rows = repo.my_saved(u["user_id"])
    working = sum(1 for r in rows if r["status"] == "Applying")
    done = sum(1 for r in rows if r["status"] in ("Applied", "Applied for admission", "Contacted department"))
    c = st.columns(3)
    c[0].metric("On my list", len(rows))
    c[1].metric("Applications in progress", working)
    c[2].metric("Next step done", done)
    st.caption("The status choices for each award match how you are considered for it. "
               "Applying and Applied are only offered for awards with a separate application.")
    if rows:
        ics, n = calendar_export.saved_deadlines_ics(rows)
        if n:
            st.download_button(f"Add my {n} deadline{'s' if n != 1 else ''} to my calendar",
                               ics.encode("utf-8"), file_name="ponyfunds_deadlines.ics", mime="text/calendar",
                               icon=":material/calendar_month:", key="dl-ics",
                               help="Opens in Outlook, Google Calendar or Apple Calendar, with a reminder 3 days before each deadline.")
    _saved_sql_box()
    history = repo.my_history(u["user_id"]) if rows else {}
    from . import history as _hist
    _triggers = _hist.triggers_active() if rows else True
    if not rows:
        st.info("Nothing saved yet. Go to the Scholarship Explorer and press Save on a listing.")
        if st.button("Scholarship Explorer", type="primary"):
            st.switch_page(common.page("find"))
        return
    for r in rows:
        sid = r["saved_id"]
        allowed = repo.STATUS_BY_METHOD[r["consideration_method"]]
        with st.container(border=True):
            e = ui.html.escape
            badge = '<span class="pf-badge sample">Sample listing</span>' if r["is_sample"] else ""
            st.markdown(f'<span class="pf-badge type">{e(r["funding_type"])}</span>'
                        f'<span class="pf-badge method">{e(r["consideration_method"])}</span>{badge}'
                        f'<div class="pf-title">{e(r["title"])}</div>'
                        f'<div class="pf-provider">{e(r["provider"])} &middot; '
                        f'Amount {ui.money(r["award_amount"])} &middot; Deadline {ui.deadline_text(r["deadline"])}</div>'
                        f'<div class="pf-how">{ui.how_considered(r)}</div>',
                        unsafe_allow_html=True)
            with st.form(f"saved-{sid}", border=False):
                c1, c2 = st.columns([1.3, 3])
                with c1:
                    current = r["status"] if r["status"] in allowed else "Saved"
                    status = st.selectbox("Status", allowed, index=allowed.index(current), key=f"st-{sid}",
                                          format_func=lambda x: x, help=" · ".join(
                                              f"{a}: {common.STATUS_HELP[a]}" for a in allowed))
                with c2:
                    notes = st.text_input("Note (optional)", value=r["notes"] or "", max_chars=500, key=f"nt-{sid}")
                b1, b2, b3 = st.columns([1, 1, 2])
                with b1:
                    upd = st.form_submit_button("Update", type="primary", width="stretch")
                with b2:
                    rem = st.form_submit_button("Remove", width="stretch")
                with b3:
                    label, url = ui.next_step(r)
                    if url and not r["is_sample"]:
                        st.link_button(f"{label} ↗", url, width="stretch")
            steps = history.get(sid, [])
            if steps:
                st.caption("History: " + " → ".join(f"{new} ({when:%b %d})" for _, new, when in steps)
                           + ("  ·  recorded automatically by a database trigger" if _triggers else "  ·  recorded automatically"))
            if upd:
                try:
                    repo.update_saved(u["user_id"], sid, status, notes)
                    ui.flash("success", f"Updated “{r['title']}”.")
                except ValueError as ex:
                    ui.flash("error", str(ex))
                st.rerun()
            if rem:
                st.session_state["confirm_remove"] = sid
            if st.session_state.get("confirm_remove") == sid:
                st.warning(f"Remove “{r['title']}” from your list?")
                y, n, _ = st.columns([1, 1, 3])
                if y.button("Yes, remove", key=f"yes-{sid}", type="primary"):
                    try:
                        repo.delete_saved(u["user_id"], sid)
                        ui.flash("success", f"Removed “{r['title']}”.")
                    except repo.NotAllowed as ex:
                        ui.flash("error", str(ex))
                    st.session_state.pop("confirm_remove", None)
                    st.rerun()
                if n.button("Cancel", key=f"no-{sid}"):
                    st.session_state.pop("confirm_remove", None)
                    st.rerun()


def _saved_sql_box():
    """The four SQL statements behind this page (create, read, update, delete), for the demo."""
    with st.expander("See the SQL behind this page"):
        st.caption("Every statement only touches rows that belong to the signed-in student (user_id comes from the "
                   "sign-in, never from the browser). Values are sent separately from the SQL (the %s markers).")
        for label, sql in [("Create: the Save button on Scholarship Explorer", q.SAVED_CREATE),
                           ("Read: this list", q.SAVED_READ),
                           ("Update: the Update button (status and note)", q.SAVED_UPDATE),
                           ("Delete: the Remove button", q.SAVED_DELETE)]:
            st.markdown(f"**{label}**")
            st.code(sql.strip(), language="sql")


def my_profile():
    """Profile widgets sit outside a form so the program list follows the chosen school."""
    u = _require_student()
    st.title("My Profile")
    ui.show_flash()
    st.write(f"Signed in as **{u['username']}** ({u['email']})")
    st.caption("Your profile is used by SQL to pick recommendations. It is never sent to the AI assistant.")
    ints = repo.interests()
    mine = {i["interest_name"] for i in repo.user_interests(u["user_id"])}
    year0, degree0 = common.split_level(u["class_year"] or "Freshman")
    k = f"pf{u['user_id']}"
    name = st.text_input("Your name", value=u["display_name"], max_chars=100, key=f"{k}-name")
    c1, c2 = st.columns(2)
    with c1:
        year = st.selectbox("Class year", common.CLASS_YEARS, index=common.CLASS_YEARS.index(year0), key=f"{k}-year")
    degree = "Any"
    with c2:
        if year == "Graduate":
            labels = list(common.GRAD_DEGREES)
            degree = common.GRAD_DEGREES[st.selectbox("Graduate degree", labels,
                                                      index=labels.index(common.degree_label(degree0)),
                                                      key=f"{k}-degree")]
    schools = {sc["school_id"]: sc["school_name"] for sc in repo.schools()}
    opts = [None] + list(schools)
    c3, c4 = st.columns(2)
    with c3:
        school_id = st.selectbox("School", opts, index=opts.index(u["school_id"]) if u["school_id"] in opts else 0,
                                 format_func=lambda i: "Not set" if i is None else schools[i], key=f"{k}-school")
    progs = {p["program_id"]: p["program_name"] for p in common.programs_for(school_id, year, degree)}
    popts = [None] + list(progs)
    with c4:
        program_id = st.selectbox("Program", popts,
                                  index=popts.index(u["program_id"]) if u["program_id"] in popts else 0,
                                  format_func=lambda i: "Not set" if i is None else progs[i], key=f"{k}-program",
                                  disabled=not progs, help=None if progs else "Pick a school with programs for your year")
    sopts = [None, "Incoming", "Continuing"]
    status = st.selectbox("Incoming or continuing?", sopts, index=sopts.index(u["student_status"]),
                          format_func=lambda x: "Not set" if x is None else f"{x} student", key=f"{k}-status")
    chosen = st.multiselect("Interests (optional)", [i["interest_name"] for i in ints], default=sorted(mine),
                            key=f"{k}-ints")
    if st.button("Save profile", type="primary"):
        if not name.strip():
            st.error("Please enter your name.")
        else:
            repo.update_profile(u["user_id"], name.strip(), common.join_level(year, degree),
                                [i["interest_id"] for i in ints if i["interest_name"] in chosen],
                                student_status=status, school_id=school_id, program_id=program_id)
            st.session_state.pop("assistant_init", None)
            ui.flash("success", "Profile saved. Your recommendations are updated.")
            st.rerun()
