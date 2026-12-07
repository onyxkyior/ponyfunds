"""Admin screens. Each one checks the admin role in MySQL first, and every
repo.admin_* function checks it again right before its SQL runs."""
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from . import auth, common, config, db, demo_data, importer, insights, repo, ui
from . import sql_templates as q


def _require_admin():
    u = auth.current_user()  # fresh from MySQL, not from the browser
    if not u or u["role"] != "admin":
        st.error("This page is for Pony Funds admins only.")
        st.stop()
    return u


# ---------------------------------------------------------------------------
def _criteria_text(existing, ctype):
    """(lines without a GPA, the GPA value) for one criterion type."""
    items = (existing.get("criteria") or {}).get(ctype, [])
    lines = [c["description"] for c in items if c["min_gpa"] is None]
    gpa = next((c["min_gpa"] for c in items if c["min_gpa"] is not None), None)
    return "\n".join(lines), "" if gpa is None else f"{gpa:.2f}"


def _listing_form(prefix, existing=None):
    """Returns a validated record dict or None."""
    e = existing or {}
    types = repo.funding_types()
    levels = {l["level_code"]: l["level_label"] for l in repo.class_levels()}
    schools = {sc["school_id"]: sc["school_name"] for sc in repo.schools()}
    programs = {p["program_id"]: f"{p['school_code']}: {p['program_name']}" for p in repo.programs()}
    tags_all = [i["interest_name"] for i in repo.interests()]
    statuses = ["Both", "Incoming", "Continuing"]
    elig0, egpa0 = _criteria_text(e, "Eligibility")
    sel0, _ = _criteria_text(e, "Selection")
    ren0, rgpa0 = _criteria_text(e, "Renewal")
    with st.form(f"{prefix}-form", clear_on_submit=existing is None):
        st.markdown("**The award**")
        c1, c2 = st.columns(2)
        with c1:
            title = st.text_input("Title *", value=e.get("title", ""), max_chars=200)
            ftype = st.selectbox("Funding type *", types,
                                 index=types.index(e["funding_type"]) if e.get("funding_type") in types else 0)
            award = st.text_input("Amount in dollars (leave blank if not published)",
                                  value="" if e.get("award_amount") is None else f"{e['award_amount']:.0f}")
            has_deadline = st.checkbox("Deadline is published", value=existing is None or e.get("deadline") is not None)
            dl = st.date_input("Deadline", value=e.get("deadline") or date.today())
        with c2:
            provider = st.text_input("Provider *", value=e.get("provider", ""), max_chars=200)
            sopts = [None] + list(schools)
            admin_school = st.selectbox("Administering school (who runs it)", sopts,
                                        index=sopts.index(e.get("admin_school_id")) if e.get("admin_school_id") in sopts else 0,
                                        format_func=lambda i: "University-wide office or outside provider" if i is None else schools[i])
            sample = st.checkbox("Sample listing (fictional, no links)", value=bool(e.get("is_sample")))
            verified = st.radio("Eligibility details", ["Confirmed", "Needs verification"], horizontal=True,
                                index=0 if e.get("eligibility_status") == "Confirmed" else 1,
                                help="Confirmed = you checked the official source")
        desc = st.text_area("Description *", value=e.get("description", ""))

        st.markdown("**Who it is for**")
        c3, c4 = st.columns(2)
        with c3:
            lv = st.multiselect("Class years *", list(levels), format_func=levels.get,
                                default=[x for x in (e.get("level_codes") or "").split(";") if x])
            sstat = st.selectbox("Incoming or continuing students", statuses,
                                 index=statuses.index(e.get("student_status") or "Both"))
        with c4:
            sch = st.multiselect("Eligible schools (leave empty = all SMU schools)", list(schools),
                                 format_func=schools.get, default=repo._ids(e.get("school_ids")))
            prg = st.multiselect("Eligible programs (leave empty = any program)", list(programs),
                                 format_func=programs.get, default=repo._ids(e.get("program_ids")))
        tags = st.multiselect("Interest tags", tags_all,
                              default=[t for t in (e.get("tags") or "").split(", ") if t in tags_all])

        st.markdown("**How students are considered**")
        c5, c6 = st.columns(2)
        with c5:
            method = st.selectbox("Consideration method *", repo.METHODS,
                                  index=repo.METHODS.index(e.get("consideration_method") or "Unconfirmed"))
            trigger = st.text_input("If automatic: which program application triggers it",
                                    value=e.get("admission_trigger") or "", max_chars=300,
                                    placeholder="your application to the Cox MSBA program")
            nominator = st.text_input("If nomination: who nominates", value=e.get("nominator") or "", max_chars=300,
                                      placeholder="Your graduate program director")
        with c6:
            info = st.text_input("Official information URL (required unless sample)", value=e.get("info_url") or "",
                                 max_chars=500)
            app = st.text_input("Verified application URL (separate applications only)",
                                value=e.get("application_url") or "", max_chars=500)

        st.markdown("**Criteria** (one per line; leave blank when not published)")
        c7, c8, c9 = st.columns(3)
        with c7:
            elig = st.text_area("Eligibility requirements", value=elig0)
            egpa = st.text_input("Minimum GPA to be eligible", value=egpa0)
        with c8:
            selc = st.text_area("Selection factors", value=sel0)
        with c9:
            ren = st.text_area("Renewal requirements", value=ren0)
            rgpa = st.text_input("Minimum GPA to keep (renew) it", value=rgpa0,
                                 help="Shown only as a renewal rule, never as a GPA needed to win")
        submitted = st.form_submit_button("Save listing" if existing else "Add listing", type="primary")
    if not submitted:
        return None
    problems, notes = [], []
    if not title.strip() or not provider.strip() or not desc.strip():
        problems.append("Title, provider, and description are required.")
    if not lv:
        problems.append("Pick at least one class year.")
    amount = None
    try:
        amount = importer._parse_amount(award)
    except ValueError as ex:
        problems.append(str(ex))
    if not sample and not importer.URL_RE.match(info.strip()):
        problems.append("Real listings need the official information URL (https://...). Verify the source first.")
    if app.strip() and not importer.URL_RE.match(app.strip()):
        problems.append("The application URL must be a full web address (https://...).")
    criteria = []
    for ctype, text, gpa_txt, label in (("Eligibility", elig, egpa, "Minimum GPA to be eligible"),
                                        ("Selection", selc, "", None),
                                        ("Renewal", ren, rgpa, "Minimum GPA to keep the award")):
        criteria += [(ctype, line.strip()[:500], None) for line in text.splitlines() if line.strip()]
        if gpa_txt.strip():
            try:
                criteria.append((ctype, label, importer._parse_gpa(gpa_txt, label)))
            except ValueError as ex:
                problems.append(str(ex))
    if problems:
        for p in problems:
            st.error(p)
        return None
    return {"title": title.strip(), "provider": provider.strip(), "funding_type": ftype, "description": desc.strip(),
            "award_amount": amount, "deadline": dl if has_deadline else None, "student_status": sstat,
            "consideration_method": method, "admission_trigger": trigger.strip() or None,
            "nominator": nominator.strip() or None,
            "info_url": None if sample else info.strip(), "application_url": None if sample else (app.strip() or None),
            "eligibility_status": verified, "admin_school_id": admin_school, "is_sample": sample, "levels": lv,
            "school_ids": sch, "program_ids": prg, "tags": tags, "criteria": criteria}


def manage_scholarships():
    admin = _require_admin()
    st.title("Admin Management")
    st.caption("Manage scholarship listings: add, view, edit, delete, check what needs review, and see the change log.")
    ui.show_flash()
    review = repo.admin_needs_review(admin["user_id"])
    tab_list, tab_review, tab_add, tab_import, tab_log = st.tabs(
        ["All listings", f"Needs review ({len(review)})", "Add a listing", "Import spreadsheet", "Change log"])

    with st.expander("See the SQL behind this page"):
        for label, sql, params in q.DEMO_WORKFLOWS["Admin: Manage Scholarships"]:
            st.markdown(f"**{label}**")
            st.code(sql.strip(), language="sql")
            st.caption(f"Values: {params}")

    with tab_log:
        from . import history as hist
        if hist.triggers_active():
            st.write("Every add, edit, and delete of a listing is recorded here **by MySQL itself**, using triggers "
                     "(small rules stored in the database that run automatically). The app only tells MySQL which "
                     "admin is signed in.")
        else:
            st.write("Every add, edit, and delete of a listing is recorded here. This database host doesn't let "
                     "ordinary accounts create triggers, so the app writes the same records itself, in the same "
                     "step as the change (the trigger SQL below shows what MySQL does on hosts that allow it).")
        log = insights.change_log(50)
        if log:
            st.dataframe(pd.DataFrame([{"When": r["changed_at"], "What": r["action"], "Listing": f"#{r['scholarship_id']} {r['title']}",
                                        "Details": r["details"], "By": r["changed_by"]} for r in log]),
                         hide_index=True, width="stretch")
        else:
            st.info("No changes yet. Add, edit, or delete a listing and it appears here.")
        with st.expander("See the trigger SQL"):
            st.code(_insights_sql_part("CREATE TRIGGER trg_listing_edited", "DROP TRIGGER IF EXISTS trg_listing_deleted"),
                    language="sql")
            st.code(q.CHANGE_LOG.strip(), language="sql")

    with tab_list:
        rows = repo.admin_list_listings(admin["user_id"])
        real = sum(1 for r in rows if not r["is_sample"])
        st.caption(f"{len(rows)} listings: {real} real, {len(rows) - real} sample. Changes show in the public catalog right away.")
        df = pd.DataFrame([{"ID": r["scholarship_id"], "Title": r["title"], "Provider": r["provider"],
                            "How considered": r["consideration_method"], "Class years": r["levels"],
                            "Schools": r["eligible_schools"] or "All SMU schools",
                            "Programs": r["eligible_programs"] or "Any",
                            "Amount": ui.money(r["award_amount"]), "Deadline": ui.deadline_text(r["deadline"]),
                            "Sample": "Yes" if r["is_sample"] else "No", "Student saves": r["save_count"]}
                           for r in rows])
        st.dataframe(df, hide_index=True, width="stretch", height=300)
        if not rows:
            return
        options = {r["scholarship_id"]: f"#{r['scholarship_id']} {r['title']}" for r in rows}
        if "adm_pick_next" in st.session_state:   # set after Add a listing, applied before the widget exists
            st.session_state["adm_pick"] = st.session_state.pop("adm_pick_next")
        if st.session_state.get("adm_pick") not in options:
            st.session_state.pop("adm_pick", None)
        pick = st.selectbox("Choose a listing to edit or delete", list(options), format_func=options.get,
                            key="adm_pick")
        current = next(r for r in rows if r["scholarship_id"] == pick)
        st.markdown(f"**Edit #{pick}**")
        rec = _listing_form(f"edit{pick}", current)
        if rec:
            try:
                reset = repo.admin_update_listing(admin["user_id"], pick, rec)
                msg = f"Updated “{rec['title']}”."
                if reset:
                    msg += f" {reset} saved record(s) went back to 'Saved' because the consideration method changed."
                ui.flash("success", msg)
                st.rerun()
            except ValueError as ex:
                st.error(str(ex))
        with st.container(border=True):
            st.markdown("**Delete this listing**")
            if st.button("Delete listing...", key=f"del-{pick}"):
                st.session_state["confirm_delete"] = pick
            if st.session_state.get("confirm_delete") == pick:
                n = repo.admin_listing_save_count(admin["user_id"], pick)
                st.warning(f"Delete “{current['title']}”? This also removes it from {n} student "
                           f"saved list{'s' if n != 1 else ''}. This cannot be undone.")
                y, c, _ = st.columns([1, 1, 3])
                if y.button("Yes, delete", type="primary", key=f"dely-{pick}"):
                    deleted, saves = repo.admin_delete_listing(admin["user_id"], pick)
                    st.session_state.pop("confirm_delete", None)
                    st.session_state.pop("adm_pick", None)
                    ui.flash("success", f"Deleted “{current['title']}” and {saves} related student save(s).")
                    st.rerun()
                if c.button("Cancel", key=f"deln-{pick}"):
                    st.session_state.pop("confirm_delete", None)
                    st.rerun()

    with tab_review:
        st.write("Listings with a missing or unconfirmed detail. The public card says the detail is not "
                 "confirmed instead of guessing. Fix them in All listings.")
        if not review:
            st.success("Nothing needs review.")
        else:
            for r in review:
                sample = " (sample)" if r["is_sample"] else ""
                st.markdown(f"- **#{r['scholarship_id']} {ui.html.escape(r['title'])}**{sample}: "
                            f"{ui.html.escape(r['issues'])}")

    with tab_add:
        st.caption("Verify the provider's official page before adding a real listing.")
        rec = _listing_form("add")
        if rec:
            try:
                new_id = repo.admin_create_listing(admin["user_id"], rec)
                st.session_state["adm_pick_next"] = new_id
                ui.flash("success", f"Added “{rec['title']}” (#{new_id}). It is now in the public catalog.")
                st.rerun()
            except ValueError as ex:
                st.error(str(ex))

    with tab_import:
        st.write("Upload a CSV saved from Excel using the Pony Funds template. The whole file is checked first; "
                 "if any row has a problem, nothing changes.")
        st.write("**Try a short test first:** upload two or three rows with *Replace the sample catalog* unchecked, "
                 "check them in the catalog, then delete them or import the full file.")
        d1, d2 = st.columns(2)
        d1.download_button("Download the CSV template", open(importer_template(), "rb").read(),
                           file_name="ponyfunds_import_template.csv", mime="text/csv")
        d2.download_button("Download a 2-row test file", open(importer_template("test_import_short.csv"), "rb").read(),
                           file_name="ponyfunds_test_import.csv", mime="text/csv")
        up = st.file_uploader("Spreadsheet (.csv)", type=["csv"])
        replace = st.checkbox("Replace the sample catalog (also removes student saves of sample listings)", value=False)
        update = st.checkbox("Update listings already in the catalog (same title and provider) instead of skipping them",
                             value=False, help="Student saves of updated listings are kept.")
        c1, c2 = st.columns(2)
        if up is not None:
            text = up.getvalue().decode("utf-8-sig", errors="replace")
            if c1.button("Check file only"):
                st.code(importer.format_report(importer.run_import(text, dry_run=True, actor_id=admin["user_id"])),
                        language=None)
            if c2.button("Import verified listings", type="primary"):
                rep = importer.run_import(text, replace_samples=replace, actor_id=admin["user_id"],
                                          update_existing=update)
                (st.error if rep["errors"] else st.success)("Import finished." if not rep["errors"] else "Import stopped.")
                st.code(importer.format_report(rep), language=None)


def _insights_sql_part(start, end):
    """A slice of sql/insights.sql, for showing a trigger or view on screen."""
    from pathlib import Path
    text = (Path(__file__).resolve().parent.parent / "sql" / "insights.sql").read_text(encoding="utf-8")
    a = text.index(start)
    b = text.index(end, a) if end else len(text)
    return text[a:b].strip()


def importer_template(name="import_template.csv"):
    from pathlib import Path
    return Path(__file__).resolve().parent.parent / "data" / name


# ---------------------------------------------------------------------------
def review_suggestions():
    admin = _require_admin()
    st.title("Review Suggestions")
    ui.show_flash()
    st.caption("Suggestions from the public form. Verify the official source before publishing a listing.")
    rows = repo.admin_list_suggestions(admin["user_id"])
    show = st.segmented_control("Show", ["All"] + repo.SUGGESTION_STATUSES, default="New", key="sg_filter") or "All"
    rows_shown = [r for r in rows if show == "All" or r["status"] == show]
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in repo.SUGGESTION_STATUSES}
    st.write(" · ".join(f"**{counts[s]}** {s}" for s in repo.SUGGESTION_STATUSES))
    if not rows_shown:
        st.info("No suggestions here.")
    for r in rows_shown:
        sid = r["suggestion_id"]
        with st.container(border=True):
            e = ui.html.escape
            st.markdown(f'<span class="pf-badge type">{r["status"]}</span>'
                        f'<div class="pf-title">{e(r["scholarship_name"])}</div>'
                        f'<div class="pf-provider">Submitted {r["submitted_at"]:%b %d, %Y %I:%M %p} · #{sid}</div>',
                        unsafe_allow_html=True)
            st.markdown(f"Source: [{e(r['source_url'])}]({r['source_url']})")
            ctx = [f"Role: {r['submitter_role']}" if r["submitter_role"] else None,
                   f"Affiliation: {r['affiliation']}" if r["affiliation"] else None,
                   f"Contact: {r['contact_email']}" if r["contact_email"] else None]
            ctx = [c for c in ctx if c]
            st.caption(" · ".join(ctx) if ctx else "No optional details given.")
            if r["notes"]:
                st.write(r["notes"])
            if r["reviewed_by_name"]:
                st.caption(f"Last updated by {r['reviewed_by_name']} on {r['reviewed_at']:%b %d, %Y}")
            c1, c2, c3 = st.columns([2, 1, 1])
            new = c1.selectbox("Status", repo.SUGGESTION_STATUSES,
                               index=repo.SUGGESTION_STATUSES.index(r["status"]), key=f"sgs-{sid}",
                               label_visibility="collapsed")
            if c2.button("Update status", key=f"sgu-{sid}", width="stretch"):
                repo.admin_set_suggestion_status(admin["user_id"], sid, new)
                ui.flash("success", f"Suggestion #{sid} is now {new}.")
                st.rerun()
            if c3.button("Delete...", key=f"sgd-{sid}", width="stretch"):
                st.session_state["confirm_sg"] = sid
            if st.session_state.get("confirm_sg") == sid:
                st.warning("Delete this suggestion? Use this for test or duplicate submissions. It cannot be undone.")
                y, n, _ = st.columns([1, 1, 3])
                if y.button("Yes, delete", key=f"sgy-{sid}", type="primary"):
                    repo.admin_delete_suggestion(admin["user_id"], sid)
                    st.session_state.pop("confirm_sg", None)
                    ui.flash("success", f"Deleted suggestion #{sid}.")
                    st.rerun()
                if n.button("Cancel", key=f"sgn-{sid}"):
                    st.session_state.pop("confirm_sg", None)
                    st.rerun()


# ---------------------------------------------------------------------------
ANALYTICS_FILTERS = {"All class years": [], "Freshman": ["Freshman"], "Sophomore": ["Sophomore"],
                     "Junior": ["Junior"], "Senior": ["Senior"],
                     "Graduate (all degrees)": ["Graduate", "Masters", "Professional", "PhD"],
                     "Master's": ["Graduate", "Masters"], "Professional degree": ["Graduate", "Professional"],
                     "Research doctorate": ["Graduate", "PhD"]}


def analytics():
    admin = _require_admin()
    st.title("Analytics")
    st.page_link(common.page("insights"), label="More charts and the grouping model are on the public Insights page →")
    st.write("Open opportunities by funding type. \"Open\" means the deadline is today or later, "
             "or has not been published yet.")
    choice = st.selectbox("Class year", list(ANALYTICS_FILTERS), key="an_year")
    rows, by_method = repo.admin_analytics(admin["user_id"], ANALYTICS_FILTERS[choice])
    types = [r["funding_type"] for r in rows]
    known = [int(r["deadline_known"]) for r in rows]
    unknown = [int(r["deadline_unknown"]) for r in rows]
    total = sum(known) + sum(unknown)
    c1, c2, c3 = st.columns(3)
    c1.metric("Open listings", total)
    c2.metric("With a deadline", sum(known))
    c3.metric("Deadline not published", sum(unknown))
    fig = go.Figure()
    fig.add_bar(name="Deadline published", x=types, y=known, marker_color="#354CA1" if ui.display_mode() == "Light" else "#7C90E0",
                hovertemplate="%{x}: %{y} with a deadline<extra></extra>")
    fig.add_bar(name="Deadline not published", x=types, y=unknown, marker_color="#9AA7D6",
                hovertemplate="%{x}: %{y} with no deadline yet<extra></extra>")
    fig.update_layout(barmode="stack", height=380, margin=dict(l=10, r=10, t=40, b=10),
                      title=f"Open opportunities by funding type: {choice}",
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(size=15, color="#6B7487"), legend=dict(orientation="h", y=-0.15),
                      yaxis=dict(title="Listings", dtick=1, gridcolor="rgba(128,128,128,0.25)"))
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})
    st.dataframe(pd.DataFrame({"Funding type": types, "Deadline published": known, "Deadline not published": unknown,
                               "Total": [a + b for a, b in zip(known, unknown)]}), hide_index=True, width="stretch")
    st.subheader("How students are considered")
    st.table(pd.DataFrame([{"Consideration method": r["consideration_method"], "Open listings": int(r["listings"])}
                           for r in by_method]).set_index("Consideration method"))
    st.caption("Counts are calculated in MySQL. A listing open to several class years is counted once.")


# ---------------------------------------------------------------------------
def demo_sql():
    _require_admin()
    st.title("Demo SQL")
    ui.show_flash()
    st.write("The exact parameterized SQL the app runs for its two main CRUD workflows. "
             "Values are sent separately from the SQL text (the %s markers), which blocks SQL injection.")
    for workflow, steps in q.DEMO_WORKFLOWS.items():
        st.subheader(workflow)
        for label, sql, params in steps:
            st.markdown(f"**{label}**")
            st.code(sql.strip(), language="sql")
            st.caption(f"Parameters: {params}")
    with st.expander("Scholarship Explorer: university-wide plus school and program matches"):
        st.code((q.CATALOG_BASE + q.CATALOG_LEVEL_FILTER.format(placeholders="%s, %s") + q.CATALOG_SCHOOL_FILTER
                 + q.CATALOG_PROGRAM_FILTER + q.CATALOG_STATUS_FILTER + " AND " + q.OPEN_ONLY + q.CATALOG_ORDER).strip(),
                language="sql")
        st.caption("Parameters: ('Graduate', 'Masters', school_id, program_id, 'Incoming'). Each filter is an "
                   "EXISTS test, so an award linked to several years, schools, or programs appears once.")
    with st.expander("Needs review: missing details flagged for admins"):
        st.code(q.NEEDS_REVIEW.strip(), language="sql")
    with st.expander("Recommended for you (SQL personalization)"):
        st.code(q.RECOMMENDED.strip(), language="sql")
    with st.expander("Analytics: open opportunities by funding type"):
        st.code(q.ANALYTICS_BY_TYPE.format(level_condition=q.ANALYTICS_LEVEL_CONDITION).strip(), language="sql")
    st.subheader("Database features beyond tables")
    with st.expander("A saved view: v_listing_engagement (powers the Insights page)"):
        st.code(_insights_sql_part("CREATE OR REPLACE VIEW v_listing_engagement", None), language="sql")
        st.dataframe(pd.DataFrame(db.fetch_all(
            "SELECT title, saves, applying, applied, contacted FROM v_listing_engagement "
            "ORDER BY saves DESC, title LIMIT 5")), hide_index=True)
    with st.expander("Triggers: MySQL keeps the change log by itself"):
        st.code(_insights_sql_part("CREATE TRIGGER trg_listing_added", "-- One row per listing"), language="sql")
        st.caption("See the results under Admin Management > Change log.")
    with st.expander("Indexes: how MySQL finds rows fast (EXPLAIN)"):
        sql = ("SELECT title, deadline FROM scholarships s WHERE s.deadline BETWEEN CURDATE() "
               "AND CURDATE() + INTERVAL 60 DAY ORDER BY s.deadline")
        st.code("EXPLAIN " + sql, language="sql")
        st.dataframe(pd.DataFrame(db.fetch_all("EXPLAIN " + sql)), hide_index=True)
        st.caption("The 'key' column names the index MySQL chose (ix_scholarships_deadline) instead of reading "
                   "every row. With only ~50 sample rows MySQL may decide a full read is just as fast; with "
                   "thousands of listings the index is what keeps search instant.")
    with st.expander("Live table row counts"):
        tables = ["users", "scholarships", "scholarship_levels", "scholarship_schools", "scholarship_programs",
                  "award_criteria", "listing_details", "scholarship_interests", "saved_scholarships", "suggestions", "schools",
                  "programs", "interests"]
        counts = []
        for t in tables:  # table names come from the fixed list above, not from user input
            counts.append({"Table": t, "Rows": db.fetch_one(f"SELECT COUNT(*) AS n FROM {t}")["n"]})
        st.dataframe(pd.DataFrame(counts), hide_index=True)
        st.caption("Database connection details come from secrets.toml and are never shown here.")

    st.subheader("Rehearsal tools")
    with st.container(border=True):
        st.markdown("**Reset demo data**")
        if config.demo_dataset() == "verified":
            st.write("Puts the verified catalog and the demo students back exactly as they were after setup, so you "
                     "can rehearse the demo again. Admin logins stay. The verified opportunities for current SMU "
                     "students (data/pony_funds_smu_seed.csv) are loaded again; any "
                     "other listings you imported or edits you made are removed.")
        else:
            st.write("Puts the sample catalog and the demo students back exactly as they were after setup, so you "
                     "can rehearse the demo again. Admin logins stay. The real SMU listings from "
                     "data/smu_official_scholarships.csv are loaded again, but any other listings you imported or "
                     "edits you made are removed.")
        sure = st.checkbox("I understand this erases all listings, student accounts, saves, and the change log",
                           key="reset_sure")
        if st.button("Reset demo data", type="primary", disabled=not sure, key="reset_go"):
            admin = auth.current_user()
            row = db.fetch_one("SELECT password_hash FROM users WHERE username = 'maya'") or \
                db.fetch_one("SELECT password_hash FROM users WHERE user_id = %s", (admin["user_id"],))
            with st.spinner("Resetting..."):
                result = demo_data.reset(row["password_hash"])
            st.session_state.pop("reset_sure", None)
            if result.get("dataset") == "verified":
                ui.flash("success", f"Demo data reset: {result['real_listings']} verified opportunities "
                                    f"({result['details']} with verified details), {result['students']} demo "
                                    f"students, {result['saves']} saved awards.")
            else:
                ui.flash("success", f"Demo data reset: {result['listings']} sample listings, {result['students']} "
                                    f"demo students, {result['saves']} saved awards, plus "
                                    f"{result.get('real_listings', 0)} real SMU listings.")
            st.rerun()
