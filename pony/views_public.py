"""Public screens: Home, Find Scholarships, Did we miss a scholarship?, Scholarship Assistant,
Ask the Catalog (SQL-chat), Sign in."""
import re

import pandas as pd
import streamlit as st

from . import sql_templates as q
from . import smart_search, assistant, auth, common, config, repo, sql_chat, ui

URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ---------------------------------------------------------------------------
def home():
    st.markdown('<div class="pf-hero"><h1>A simpler way to fund your education.</h1>'
                '<p>Explore scholarships and fellowships for SMU students. See who qualifies, which awards come '
                'with admission, and where to apply.</p></div>', unsafe_allow_html=True)
    ui.show_flash()
    with st.form("home-ask", border=False):
        q1, q2 = st.columns([4, 1], vertical_alignment="bottom")
        question = q1.text_input("Ask Pony Funds in your own words",
                                 placeholder="e.g. im in msba and need funding  ·  fellowships for research  ·  closing soon")
        go = q2.form_submit_button("Search", type="primary", width="stretch")
    if go and question.strip():
        st.session_state["chat_pending"] = question.strip()
        st.switch_page(common.page("find"))
    b1, b2, b3, b4 = st.columns([1.1, 1, 1, 1.4])
    if b4.button("Match my resume", key="home-resume", width="stretch", icon=":material/upload_file:",
                 help="Opens Ask Pony. Attach a PDF or Word resume; it is read in memory and never saved."):
        from . import chat_widget
        chat_widget.chat_dialog()
    if b1.button("Browse scholarships", key="home-browse", width="stretch"):
        st.switch_page(common.page("find"))
    if b2.button("Match Me", key="home-match", width="stretch"):
        st.switch_page(common.page("match"))
    if b3.button("See Insights", key="home-insights", width="stretch"):
        st.switch_page(common.page("insights"))
    _home_stats()
    st.write("")
    c1, c2, c3 = st.columns(3)
    cards = [
        (c1, "card-fit", "What funding fits me?",
         "Start with your class year, then your school and program. Awards open to every SMU student show "
         "alongside the ones for your school, and each award appears once.",
         "find", None, "Find funding that fits me"),
        (c2, "card-how", "How am I considered?",
         "Each listing says whether you apply separately, are considered automatically when you apply for "
         "admission, or need a department nomination.",
         "how", {"section": "considered"}, "See the ways you're considered"),
        (c3, "card-next", "What do I do next?",
         "Every listing has one clear next step and a link to the official source. Save awards to keep "
         "track of them.",
         "how", {"section": "next"}, "See your next steps"),
    ]
    for col, key, title, text, target, params, link in cards:
        with col.container(border=True, key=key):
            st.markdown(f"#### {title}")
            st.write(text)
            st.page_link(common.page(target), label=f"{link} →", query_params=params)
    st.markdown("## Who we are")
    st.markdown('<p class="pf-founders">We\'re Jessica Ogwuru and Raissa Umwali, two SMU students who wanted one '
                'place to look for funding. Some opportunities appear on admissions pages, others arrive in '
                'department emails, and it can be hard to know which ones still apply to you. We built Pony Funds '
                'to make that search easier.</p>', unsafe_allow_html=True)


def _home_stats():
    """A few live numbers from MySQL, so a visitor sees what the catalog holds right away."""
    from . import insights
    try:
        summ = insights.run(q.INSIGHTS_SUMMARY, "All students")[0]
        nxt = repo.search_catalog(due_within_days=30)
    except Exception:
        return
    c = st.columns(4)
    accepting = repo.search_catalog(app_statuses=repo.ACCEPTING_NOW)
    if accepting:
        c[0].metric("Accepting applications now", len(accepting),
                    help="Status 'open' in the research sheet on the date checked. "
                         f"{int(summ['open_awards'])} listings in all.")
    else:
        c[0].metric("Open opportunities", int(summ["open_awards"]))
    c[1].metric("Listed award amounts", f"${float(summ['published_total']):,.0f}",
                help="The sum of award amounts that providers publish. It is not money available or awarded.")
    c[2].metric("Due in the next 60 days", int(summ["due_60_days"] or 0))
    c[3].metric("Closing in 30 days", len(nxt))
    kinds = {bool(r["is_sample"]) for r in repo.search_catalog()}
    if kinds == {False}:
        accepting = sum(1 for r in repo.search_catalog(app_statuses=repo.ACCEPTING_NOW))
        st.caption(f"Numbers come from the database. Every listing is a real opportunity with an official source "
                   f"link (checked Dec 6, 2026). {accepting} are accepting applications; the rest show whether they "
                   "are upcoming, closed, or have an unconfirmed cycle on each card.")
    elif kinds == {True}:
        st.caption("Numbers come from the database. The catalog currently holds fictional sample listings.")
    elif kinds == {True, False}:
        st.caption("Numbers come from the database. The catalog mixes real SMU listings (from official SMU pages) "
                   "with fictional sample listings, which are marked \"Sample listing\".")


HOW_SECTIONS = {
    "fits": ("What funding fits me?", """
Pony Funds shows an award when **all** of these fit you:

* **Class year.** Freshman, Sophomore, Junior, Senior, or Graduate. Graduate students can narrow to a
  master's, a professional degree (like the J.D. or MBA), or a research doctorate (Ph.D.).
* **School.** Pick your SMU school. Awards open to **all SMU schools** always show alongside the ones for
  your school, and each award appears only once.
* **Program (optional).** Pick your program to hide awards meant for other programs.
* **Incoming or continuing.** Some awards are only for students who are just starting (incoming), others
  only for students already enrolled (continuing).
* **Interests (optional).** Tags like **Pre-Law** or **Pre-Health** help undergraduates find awards that
  fit their plans.

A badge that says **Eligibility needs verification** means we could not confirm every detail yet, so
check the official source.
"""),
    "considered": ("How am I considered?", """
Every award is considered in exactly one of these ways. The listing tells you which one.

**Separate application.** The award has its own application. You fill it out on the provider's site
before the deadline, often with an essay, a resume, or letters.

**Automatic with admission.** There is no separate form. You are considered when you submit a specific
program application, and the listing names which one (for example, your application to the Cox MSBA
program).

**Department nomination.** A department, program director, or faculty member nominates students. You
cannot apply directly. The listing says who nominates.

**Not confirmed yet.** We could not confirm how students are considered. The listing links to the official
information, and our team reviews it.

#### Eligibility, selection, and renewal are different things

* **Eligibility requirements** decide who can be considered at all, like class year, program, or a
  minimum GPA to be eligible.
* **Selection factors** are how winners are chosen among eligible students, like essays or interviews.
  Meeting eligibility does not guarantee an award, and Pony Funds never estimates your chances.
* **Renewal requirements** are what you must do to **keep** an award, like keeping a 3.0 GPA. A renewal
  GPA is not the GPA you need to win it.
"""),
    "next": ("What do I do next?", """
Each listing has one button that matches how you are considered:

| If the award is... | Your next step | The button says |
|---|---|---|
| A separate application | Apply on the provider's site before the deadline | Apply on provider site |
| Automatic with admission | Apply to the named program by its admission deadline | View admissions details |
| A department nomination | Read the details and tell your advisor or the nominator you are interested | View nomination details |
| Not confirmed yet | Read the official page or ask the office that runs it | View official information |

#### Keep track of it

1. **Save** the award (you need a free student account). It goes to **My Applications**.
2. Update its status as you go. The choices match the award: *Applying* and *Applied* for a separate
   application, *Applied for admission* for an automatic award, *Contacted department* for a nomination.
3. Plan backward from the deadline: ask for letters about three weeks ahead and submit a few days early.
4. Always confirm amounts, deadlines, and rules on the official source. If something says
   **Not published**, the official source did not state it, so ask the office instead of guessing.
"""),
}


def how_it_works():
    st.title("How Pony Funds works")
    st.write("Three questions, answered in order. Pony Funds is a student-built project, so always confirm "
             "details on the official source.")
    first = st.query_params.get("section", "fits")
    order = [first] + [k for k in HOW_SECTIONS if k != first] if first in HOW_SECTIONS else list(HOW_SECTIONS)
    for i, k in enumerate(order):
        title, body = HOW_SECTIONS[k]
        with st.container(border=True, key=f"how-{k}"):
            st.markdown(f"## {i + 1}. {title}")
            st.markdown(body)
            if k == "fits":
                if st.button("Scholarship Explorer", type="primary", key="how-find"):
                    st.switch_page(common.page("find"))


def _why_recommended(r):
    if r.get("program_match"):
        return "Why it's here: it is for your program."
    if r.get("school_match"):
        return "Why it's here: it is for your school."
    if not r.get("eligible_schools"):
        why = "Why it's here: it is open to all SMU schools"
    else:
        why = "Why it's here: it matches your class year"
    if r.get("interest_matches"):
        why += f" and shares {r['interest_matches']} of your interests"
    return why + "."


def _recommended_section(u, saved, acts):
    with st.expander("Recommended for you", expanded=True):
        if not u["class_year"]:
            st.write("Add your class year in **My Profile** to see recommendations.")
            return
        recs = repo.recommended(u["user_id"])
        st.caption("Picked by SQL from your profile: class year, school, program, and incoming or continuing. "
                   "Program matches come first, then your school, then awards open to everyone. "
                   "This helps you find awards; it does not predict who receives them.")
        if not recs:
            st.write("No open listings match your profile right now.")
        cols = st.columns(2)
        for i, r in enumerate(recs):
            with cols[i % 2]:
                ui.listing_card(r, key=f"rec{r['scholarship_id']}", saved_status=saved.get(r["scholarship_id"]),
                                compact=True, extra_note=_why_recommended(r), **acts)


def _set_filters(year=None, school="keep", tags=None):
    """Button callback: changes the Find Scholarships filters before the widgets are drawn."""
    if year is not None:
        st.session_state["f_year"] = year
        st.session_state.pop("f_degree", None)
    if school != "keep":
        st.session_state["f_school"] = school
    st.session_state.pop("f_program", None)
    if tags is not None:
        st.session_state["f_tags"] = tags


def _school_year_mismatch(school_id, school_name, year, degree):
    """Explains a class year and school that don't fit together (for example a freshman and the
    law school), and offers sensible next choices instead of a confusing result list."""
    offered = [p for p in repo.programs() if p["school_id"] == school_id]
    if not offered:
        st.info(f"{school_name} oversees graduate study across SMU. Programs are listed under the school "
                "that teaches them. Below are awards it runs plus awards open to all SMU schools.")
        return
    undergrad = year in common.CLASS_YEARS[:4]
    plural = "freshmen" if year == "Freshman" else year.lower() + "s"
    names = ", ".join(p["program_name"] for p in offered[:6]) + (", and more" if len(offered) > 6 else "")
    if undergrad:
        msg = (f"**{school_name} does not admit {plural}.** It offers graduate and professional "
               f"degrees: {names}. Below are only the awards open to all SMU schools.")
        if school_id == st.session_state.get("_law_school_id"):
            msg += " Planning on law school? The Pre-Law tag finds awards for undergraduates."
    else:
        msg = (f"**{school_name} has no {common.degree_label(degree).lower()} programs in our list.** "
               f"It offers: {names}. Below are its other awards and awards open to all SMU schools.")
    st.info(msg)
    b1, b2, b3 = st.columns(3)
    if undergrad and school_id == st.session_state.get("_law_school_id"):
        b1.button(f"Show Pre-Law awards for {plural}", key="mm-prelaw", on_click=_set_filters,
                  kwargs={"school": None, "tags": ["Pre-Law"]}, width="stretch")
    if undergrad:
        b2.button(f"Show {school_name} graduate awards", key="mm-grad", on_click=_set_filters,
                  kwargs={"year": "Graduate"}, width="stretch")
    else:
        b2.button(f"Show all {school_name} graduate awards", key="mm-grad", on_click=_set_filters,
                  kwargs={"year": "Graduate"}, width="stretch")
    b3.button(f"Show {year.lower()} awards at every school", key="mm-all", on_click=_set_filters,
              kwargs={"school": None}, width="stretch")


EXAMPLE_QUESTIONS = ["im a current msba student and need funding", "what's accepting applications now?",
                     "funding that can help pay my tuition", "do u have fellowships for research",
                     "i have a 3.5 gpa what can i get", "what's closing soon?"]


def _run_chat(message):
    prev = st.session_state.get("chat_filters")
    with st.spinner("Searching..."):
        ans = smart_search.answer(message, previous=prev)
    st.session_state["chat_filters"] = ans["filters"]
    st.session_state.setdefault("chat", []).append({"role": "user", "text": message})
    st.session_state["chat"].append({"role": "assistant", "answer": ans})
    st.session_state["chat"] = st.session_state["chat"][-12:]


def _answer_block(ans, turn, saved, acts, latest):
    if ans["reset"]:
        st.caption("Starting a new search.")
    if ans["fixes"]:
        st.caption("I read " + ", ".join(f"\u201c{a}\u201d as \u201c{b}\u201d" for a, b in ans["fixes"]) + ".")
    chips = ans["chips"] or ["All open awards"]
    st.markdown("**What I understood:** " + " ".join(f'<span class="pf-badge type">{ui.html.escape(c)}</span>'
                                                  for c in chips), unsafe_allow_html=True)
    if ans["llm"] == "ok":
        st.caption("Claude helped read your question; every filter was checked against the database.")
    n = len(ans["rows"])
    if n:
        st.markdown(f"**{n} award{'s' if n != 1 else ''} match everything you asked**"
                    + (" (sorted by amount)" if ans["filters"]["sort"] == "amount" else "") + ".")
    else:
        st.markdown("**No award matches everything you asked.**")
    for note in ans["notes"]:
        st.info(note)
    if ans["suggestions"]:
        st.markdown("**Did you mean:** " + ", ".join(ui.html.escape(r["title"]) for r in ans["suggestions"]))
    if not latest:
        return
    show = ans["rows"] if st.session_state.get(f"chat_all_{turn}") else ans["rows"][:4]
    cols = st.columns(2)
    for i, r in enumerate(show):
        with cols[i % 2]:
            why = ("Why it's here: " + ", ".join(r["_why"]) + ".") if r["_why"] else None
            ui.listing_card(r, key=f"chat{turn}-{r['scholarship_id']}", saved_status=saved.get(r["scholarship_id"]),
                            compact=True, extra_note=why, **acts)
    if len(ans["rows"]) > len(show):
        st.button(f"Show all {len(ans['rows'])}", key=f"chat_more_{turn}",
                  on_click=lambda: st.session_state.update({f"chat_all_{turn}": True}))
    if ans["relaxations"]:
        st.markdown("**Ways to widen the search:** " + "; ".join(
            f"without {w}: {c} award{'s' if c != 1 else ''}" for w, c in ans["relaxations"]) + ".")
    if ans["broader"]:
        st.markdown('<div class="pf-notice"><b>Broader suggestions.</b> These do <b>not</b> match everything you '
                    'asked. Check each one before you count on it.</div>', unsafe_allow_html=True)
        cols = st.columns(2)
        for i, r in enumerate(ans["broader"][:4]):
            with cols[i % 2]:
                ui.listing_card(r, key=f"chatb{turn}-{r['scholarship_id']}", saved_status=saved.get(r["scholarship_id"]),
                                compact=True, extra_note="Not a full match: " + ", ".join(r["_why"]) + ".", **acts)
    with st.expander("See the SQL for this search"):
        st.code(ans["sql"].strip(), language="sql")
        st.caption(f"Values sent separately: {tuple(ans['params'])}. Typo fixes, ranking by topic and words, and "
                   "the follow-up memory happen in Python (pony/smart_search.py).")


def _smart_search(saved, acts):
    with st.container(border=True, key="smart-search"):
        st.markdown("### Ask in your own words")
        st.caption("Type like you'd text a friend: typos, abbreviations, and follow-ups are fine "
                   "(try \u201conly ones still open\u201d or \u201cwhich gives the most money\u201d after a search). "
                   "Every result comes from the Pony Funds database.")
        pending = st.session_state.pop("chat_pending", None)
        pick = st.pills("Try one", EXAMPLE_QUESTIONS, key="chat_example", label_visibility="collapsed")
        if pick and st.session_state.get("_last_example") != pick:
            st.session_state["_last_example"] = pick
            pending = pick
        typed = st.chat_input("e.g. im in msba and need funding", key="chat_box", max_chars=300)
        if typed:
            pending = typed
        if pending:
            _run_chat(pending)
        chat = st.session_state.get("chat", [])
        last_turn = len(chat) - 1
        for i, m in enumerate(chat):
            with st.chat_message("user" if m["role"] == "user" else "assistant",
                                 avatar=":material/person:" if m["role"] == "user" else ":material/school:"):
                if m["role"] == "user":
                    st.write(m["text"])
                else:
                    _answer_block(m["answer"], i, saved, acts, latest=(i == last_turn))
        if chat and st.button("Start a new search", key="chat_clear"):
            for k in ("chat", "chat_filters", "_last_example", "chat_example"):
                st.session_state.pop(k, None)
            st.rerun()


def find_scholarships():
    st.title("Scholarship Explorer")
    ui.show_flash()
    u = common.user()
    saved = repo.my_saved_map(u["user_id"]) if common.is_student() else {}
    acts = common.actions_for_viewer()
    _smart_search(saved, acts)
    st.markdown("### Or choose step by step")

    focus_id = st.session_state.get("focus_id")
    if not focus_id and str(st.query_params.get("focus", "")).isdigit():
        focus_id = int(st.query_params["focus"])   # survives a page reload right after sign-in
    if focus_id:
        r = repo.get_listing(focus_id)
        if r:
            ui.listing_card(r, key="focus", saved_status=saved.get(focus_id), focus=True, **acts)
            if st.button("Hide this", key="focus-hide"):
                st.session_state.pop("focus_id", None)
                st.query_params.pop("focus", None)
                st.rerun()
        else:
            st.session_state.pop("focus_id", None)

    if common.is_student():
        _recommended_section(u, saved, acts)

    st.subheader("1. Your class year")
    year = st.segmented_control("Class year", [common.BROWSE_ALL] + common.CLASS_YEARS, default=common.BROWSE_ALL,
                                key="f_year", label_visibility="collapsed") or common.BROWSE_ALL
    degree = "Any"
    if year == "Graduate":
        label = st.segmented_control("Graduate degree", list(common.GRAD_DEGREES), default="Any graduate degree",
                                     key="f_degree") or "Any graduate degree"
        degree = common.GRAD_DEGREES[label]

    st.subheader("2. Your school and program")
    schools = repo.schools()
    names = {sc["school_id"]: sc["school_name"] for sc in schools}
    st.session_state["_law_school_id"] = next((sc["school_id"] for sc in schools if sc["school_code"] == "LAW"), None)
    c1, c2 = st.columns(2)
    with c1:
        school_id = st.selectbox("School", [None] + list(names), key="f_school",
                                 format_func=lambda i: "All schools" if i is None else names[i])
    program_id = None
    progs = common.programs_for(school_id, year, degree)
    with c2:
        if progs:
            pnames = {p["program_id"]: p["program_name"] for p in progs}
            if st.session_state.get("f_program") not in [None] + list(pnames):
                st.session_state.pop("f_program", None)
            program_id = st.selectbox("Program (optional)", [None] + list(pnames), key="f_program",
                                      format_func=lambda i: "Any program" if i is None else pnames[i])
        elif school_id and year == common.BROWSE_ALL:
            st.caption("Pick a class year to choose a program.")
    if school_id and year != common.BROWSE_ALL and not progs:
        _school_year_mismatch(school_id, names[school_id], year, degree)
    status_label = st.segmented_control("Are you an incoming or a continuing student?", list(common.STATUS_CHOICES),
                                        default="Incoming or continuing", key="f_status") or "Incoming or continuing"
    student_status = common.STATUS_CHOICES[status_label]

    with st.expander("More filters: search, application status, tuition, interests, funding type, how you're considered"):
        text = st.text_input("Search by name, provider, or keyword", key="f_text", placeholder="e.g. research, analytics")
        f1, f2 = st.columns(2)
        with f1:
            tags = st.multiselect("Interest tags (optional)", [i["interest_name"] for i in repo.interests()],
                                  key="f_tags", placeholder="Any interest")
            types = st.multiselect("Funding type", repo.funding_types(), key="f_types", placeholder="All types")
        with f2:
            methods = st.multiselect("How you're considered", repo.METHODS, key="f_methods", placeholder="Any way")
            include_past = st.checkbox("Include listings whose deadline has passed", key="f_past")
        g1, g2 = st.columns(2)
        with g1:
            app_statuses = st.multiselect("Application status", repo.APP_STATUSES, key="f_appstatus",
                                          placeholder="Any status", format_func=repo.APP_STATUS_LABELS.get,
                                          help="As recorded in the team's research sheet on the date checked.")
        with g2:
            tuition_only = st.checkbox("Only funding that can help pay tuition", key="f_tuition",
                                       help="Hides wages, stipends, travel reimbursements, and emergency grants.")

    levels = repo.filter_levels(None if year == common.BROWSE_ALL else year, degree)
    rows = repo.search_catalog(levels=levels, text=text, types=types, include_past=include_past,
                               school_id=school_id, program_id=program_id, student_status=student_status,
                               interests=tags, methods=methods, app_statuses=app_statuses,
                               tuition_only=tuition_only)
    wide = sum(1 for r in rows if not r["eligible_schools"])
    summary = f"**{len(rows)} award{'s' if len(rows) != 1 else ''}** match"
    if school_id:
        summary += f": {len(rows) - wide} for {names[school_id]} and {wide} open to all SMU schools."
    else:
        summary += f". {wide} of them are open to all SMU schools."
    st.markdown(summary)
    if year == "Graduate" and degree != "Any":
        st.caption(f"Showing {common.degree_label(degree)} awards plus awards open to any graduate student.")
    if rows and all(r["is_sample"] for r in rows):
        st.markdown('<div class="pf-notice">These are <b>fictional sample listings</b> made up for our class demo. '
                    'The SMU school and program names are real, but these awards are not, so their links are '
                    'turned off.</div>', unsafe_allow_html=True)
    for r in rows:
        ui.listing_card(r, key=f"cat{r['scholarship_id']}", saved_status=saved.get(r["scholarship_id"]), **acts)
    if not rows:
        st.info("No listings match. Try Browse all, All schools, or Any program.")


# ---------------------------------------------------------------------------
def suggest_scholarship():
    st.title("Did we miss a scholarship?")
    st.write("Tell us about a scholarship, grant, or fellowship that should be listed. "
             "Anyone can suggest one. The Pony Funds team checks the official source before publishing it.")
    with st.form("suggest", clear_on_submit=True):
        name = st.text_input("Scholarship name *", max_chars=200)
        url = st.text_input("Official source URL *", placeholder="https://", max_chars=500)
        c1, c2 = st.columns(2)
        with c1:
            role = st.selectbox("Your role (optional)", ["", "Student", "Faculty or staff", "Alumni",
                                                         "Parent or family", "Scholarship provider", "Other"])
        with c2:
            aff = st.text_input("Department or affiliation (optional)", max_chars=150)
        notes = st.text_area("Notes (optional)", max_chars=1000)
        email = st.text_input("Contact email (optional)", max_chars=255,
                              help="Only the Pony Funds team can see this.")
        sent = st.form_submit_button("Send suggestion", type="primary")
    if sent:
        problems = []
        if not name.strip():
            problems.append("Please enter the scholarship name.")
        if not URL_RE.match(url.strip()):
            problems.append("Please enter the full official web address, starting with https://")
        if email.strip() and not EMAIL_RE.match(email.strip()):
            problems.append("The contact email does not look right. You can also leave it blank.")
        if problems:
            for p in problems:
                st.error(p)
        else:
            try:
                ref = repo.create_suggestion(name, url, role, aff, notes, email)
            except Exception:
                st.error("Sorry, we could not save your suggestion. Please try again.")
            else:
                st.success(f"Thank you! Your suggestion was saved (reference #{ref}). "
                           "The Pony Funds team will review it.")


# ---------------------------------------------------------------------------
def _guide_index():
    return assistant.get_index()


def scholarship_assistant():
    st.title("Knowledge Assistant")
    st.write("Tell us who you are and pick a question. The assistant finds matching awards with SQL, reads "
             "our short guides, and explains your eligibility and next steps in plain language.")
    u = common.user()
    if "assistant_init" not in st.session_state:  # start from the student's profile, if any
        st.session_state["assistant_init"] = True
        if u and u.get("class_year"):
            y, d = common.split_level(u["class_year"])
            st.session_state["a_year"] = y
            st.session_state["a_degree"] = common.degree_label(d)
            st.session_state["a_school"] = u.get("school_id")
            st.session_state["a_program"] = u.get("program_id")
            st.session_state["a_status"] = {"Incoming": "Incoming student", "Continuing": "Continuing student"}.get(
                u.get("student_status"), "Incoming or continuing")
    if u and u.get("class_year"):
        st.caption("Your profile is filled in below. You can change any choice.")
    year = st.segmented_control("Class year", common.CLASS_YEARS, default="Freshman" if "a_year" not in st.session_state else None,
                                key="a_year") or "Freshman"
    degree = "Any"
    if year == "Graduate":
        degree = common.GRAD_DEGREES[st.segmented_control("Graduate degree", list(common.GRAD_DEGREES),
                                                          default="Any graduate degree" if "a_degree" not in st.session_state else None,
                                                          key="a_degree") or "Any graduate degree"]
    schools = {sc["school_id"]: sc["school_name"] for sc in repo.schools()}
    c1, c2 = st.columns(2)
    with c1:
        if st.session_state.get("a_school") not in [None] + list(schools):
            st.session_state.pop("a_school", None)
        school_id = st.selectbox("School", [None] + list(schools), key="a_school",
                                 format_func=lambda i: "All schools" if i is None else schools[i])
    program_id = None
    with c2:
        progs = {p["program_id"]: p["program_name"] for p in common.programs_for(school_id, year, degree)}
        if progs:
            if st.session_state.get("a_program") not in [None] + list(progs):
                st.session_state.pop("a_program", None)
            program_id = st.selectbox("Program (optional)", [None] + list(progs), key="a_program",
                                      format_func=lambda i: "Any program" if i is None else progs[i])
    status_label = st.segmented_control("Incoming or continuing?", list(common.STATUS_CHOICES),
                                        default="Incoming or continuing" if "a_status" not in st.session_state else None,
                                        key="a_status") or "Incoming or continuing"
    topic = st.radio("What would you like help with?", list(assistant.TOPICS), key="a_topic")
    profile = assistant.describe_choices(year, degree, schools.get(school_id), progs.get(program_id), status_label)
    if st.button("Get guidance", type="primary"):
        with st.spinner("Finding matching awards and guide passages..."):
            rows = assistant.matching_listings(repo.filter_levels(year, degree), school_id, program_id,
                                               common.STATUS_CHOICES[status_label])
            passages = assistant.retrieve(_guide_index(), year if degree == "Any" else degree, topic)
            text, reason = assistant.explain(profile, topic, passages, rows)
        st.session_state["a_result"] = (profile, topic, passages, rows, text, reason)
    res = st.session_state.get("a_result")
    if not res:
        return
    profile, topic, passages, rows, text, reason = res
    st.divider()
    st.subheader(topic)
    st.caption(f"For: {profile}")
    left, right = st.columns([3, 2])
    with left:
        if text:
            with st.container(border=True):
                st.markdown(text)
                st.caption("Written by an AI model from the guide passages and listings shown here. "
                           "The official source always wins.")
        else:
            st.info(f"{reason} The matching awards, their official sources, and the guide passages are still "
                    "shown here.")
    with right:
        st.markdown("**Sources** (the labels match the citations in the answer)")
        if not rows:
            st.write("No open awards match these choices.")
        for i, r in enumerate(rows, start=1):
            label, url = ui.next_step(r)
            if r["is_sample"]:
                st.markdown(f"- **[L{i}]** {ui.html.escape(r['title'])} "
                            '<span class="pf-badge sample">Fictional sample</span> no official link',
                            unsafe_allow_html=True)
            elif not (r.get("info_url") or url):
                st.markdown(f"- **[L{i}]** {ui.html.escape(r['title'])}: real listing, official link not on file yet")
            else:
                st.markdown(f"- **[L{i}]** [{r['title']}]({r.get('info_url') or url}) (real listing, official page)")
        for i, p in enumerate(passages, start=1):
            st.markdown(f"- **[G{i}]** Pony Funds guide: {ui.html.escape(p['doc'])}, {ui.html.escape(p['section'])}")
    st.markdown("**Matching open awards** (straight from the catalog)")
    saved = repo.my_saved_map(u["user_id"]) if common.is_student() else {}
    acts = common.actions_for_viewer()
    for r in rows:
        ui.listing_card(r, key=f"as{r['scholarship_id']}", saved_status=saved.get(r["scholarship_id"]),
                        compact=True, **acts)
    with st.expander("Guide passages the assistant used (retrieved from the ChromaDB vector store)"):
        for i, p in enumerate(passages, start=1):
            st.markdown(f"**[G{i}] {p['doc']}: {p['section']}**")
            st.write(p["text"].split(". ", 1)[-1])
    st.caption("Privacy: the assistant receives only the choices on this screen, public guide text, and public "
               "listing details. It never receives your name, email, interests, notes, or saved list.")


# ---------------------------------------------------------------------------
def sql_chat_chart(df):
    """A bar chart when the answer is 'a label and a number' (2 to 30 rows), else None."""
    import plotly.graph_objects as go
    from decimal import Decimal
    if df is None or not 2 <= len(df) <= 30 or len(df.columns) < 2:
        return None
    nums = [c for c in df.columns if df[c].map(lambda v: isinstance(v, (int, float, Decimal)) and not isinstance(v, bool)
                                               or v is None).all() and df[c].notna().any()]
    labels = [c for c in df.columns if c not in nums]
    if not nums or not labels:
        return None
    label, value = labels[0], nums[-1]
    if any(w in value.lower() for w in ("_id", "id")) and value.lower().endswith("id"):
        return None
    fig = go.Figure(go.Bar(x=[float(v or 0) for v in df[value]], y=[str(v) for v in df[label]], orientation="h",
                           marker_color="#354CA1" if ui.display_mode() != "Dark" else "#7C90E0",
                           hovertemplate="%{y}: %{x:,}<extra></extra>"))
    fig.update_layout(height=max(220, 34 * len(df) + 60), margin=dict(l=8, r=8, t=30, b=8),
                      title=f"{value.replace('_', ' ')} by {label.replace('_', ' ')}", plot_bgcolor="rgba(0,0,0,0)",
                      paper_bgcolor="rgba(0,0,0,0)", font=dict(size=14))
    fig.update_yaxes(autorange="reversed")
    return fig


def ask_catalog():
    """SQL-chat: a plain-English question becomes one checked, read-only SELECT on the public catalog."""
    st.title("Ask the Catalog")
    st.write("Ask a question about the scholarship catalog in everyday words. An AI model writes a database "
             "query (SQL) for it, Pony Funds checks that the query only reads public catalog data, runs it, "
             "and shows you the answer, the query, and the rows it found.")
    has_key = bool(config.llm_settings()["api_key"])
    if not has_key:
        st.info("The AI is off right now because no Anthropic API key is set, so typed questions can't be answered. "
                "The example questions below still work: they use queries written ahead of time and go "
                "through the same safety check and read-only run.")
    st.markdown("**Questions current SMU students ask**")
    for i, ex in enumerate(sql_chat.CURRENT_STUDENT_QUESTIONS):
        if st.button(ex, key=f"sqlc-cs{i}", width="stretch"):
            st.session_state["sqlc_q"] = ex
            st.session_state["sqlc_go"] = True
    st.markdown("**More examples**")
    cols = st.columns(2)
    for i, ex in enumerate(sql_chat.EXAMPLE_QUESTIONS):
        if cols[i % 2].button(ex, key=f"sqlc-ex{i}", width="stretch"):
            st.session_state["sqlc_q"] = ex  # fills the box and asks right away
            st.session_state["sqlc_go"] = True
    with st.form("sqlc-form", border=False):
        q = st.text_input("Your question", key="sqlc_q", max_chars=sql_chat.MAX_QUESTION_CHARS,
                          placeholder="For example: which Cox awards have no published deadline?")
        go = st.form_submit_button("Ask", type="primary")
    go = go or st.session_state.pop("sqlc_go", False)
    used = st.session_state.get("sqlc_count", 0)
    if go:
        if not q.strip():
            st.warning("Type a question first.")
        elif used >= sql_chat.QUESTIONS_PER_SESSION:
            st.warning(f"You've asked {used} questions in this visit, which is the limit. "
                       "Reload the page later to ask more.")
        else:
            st.session_state["sqlc_count"] = used + 1
            with st.spinner("Writing and checking a query..."):
                st.session_state["sqlc_result"] = sql_chat.ask(q)
    with st.expander("Safety tests: watch Pony Funds refuse unsafe SQL"):
        st.caption("These are written on purpose to break the rules. They go through the exact check that every "
                   "AI-written query goes through, and none of them reaches the database.")
        for i, (label, question, sql) in enumerate(sql_chat.SAFETY_TESTS):
            _, _, _, refusal = sql_chat.safety_test(i)
            st.markdown(f"**{label}**: \u201c{question}\u201d")
            st.code(sql, language="sql")
            (st.success if refusal else st.error)(f"Refused: {refusal}" if refusal else "Not refused (this is a bug)")
    res = st.session_state.get("sqlc_result")
    if not res:
        st.caption("Privacy: the AI sees only your question and a description of the public catalog tables. "
                   "It cannot read accounts, saved lists, notes, or suggestions.")
        return
    st.divider()
    st.subheader(res["question"])
    if res.get("source") == "demo":
        st.markdown('<span class="pf-badge sample">Demo query, written ahead of time (not AI)</span>',
                    unsafe_allow_html=True)
    elif res.get("source") == "ai" and res["status"] == "ok":
        st.markdown('<span class="pf-badge type">Written by Claude just now, then checked</span>',
                    unsafe_allow_html=True)
    if res["status"] == "ok":
        if res["summary"]:
            with st.container(border=True):
                st.markdown(res["summary"])
                st.caption("Written by an AI model from the rows below. The official source always wins."
                           if res.get("summary_by") == "ai" else
                           "Written from the database rows below (no AI). The official source always wins.")
        n = len(res["rows"])
        st.markdown(f"**Rows found:** {n}{' (the limit, so there may be more)' if res['more'] else ''}")
        if n:
            df = pd.DataFrame(res["rows"], columns=res["cols"])
            fig = sql_chat_chart(df)
            if fig is not None:
                st.plotly_chart(fig, width="stretch", config={"displaylogo": False}, key="sqlc-chart")
                st.caption("Chart drawn automatically because the result has a label column and a number column.")
            links = {c: st.column_config.LinkColumn(c) for c in df.columns
                     if df[c].astype(str).str.startswith("http").any()}   # official links stay clickable
            st.dataframe(df, hide_index=True, width="stretch", column_config=links)
        else:
            st.write("Nothing in the catalog matched. Try asking in a different way.")
        with st.expander("The SQL query that ran", expanded=True):
            st.code(res["sql"], language="sql")
            if res["message"]:
                st.caption(f"What the AI says this query does: {res['message']}")
            st.caption(f"Checked before running: one SELECT only, public catalog tables only, at most "
                       f"{sql_chat.MAX_ROWS} rows, run read-only with a {sql_chat.TIMEOUT_SECONDS}-second time limit.")
    elif res["status"] == "rejected":
        st.warning("Pony Funds did not run the query the AI wrote, because it failed a safety check: "
                   f"{res['message']} Try asking in a different way.")
        with st.expander("The query that was refused"):
            st.code(res["sql"] or "", language="sql")
    elif res["status"] == "unanswerable":
        st.info(f"This question can't be answered from the public catalog. {res['message']}")
    else:
        st.info(res["message"] or "Something went wrong. Please try again.")
    st.caption("Privacy: the AI sees only your question, a description of the public catalog tables, and the "
               "public rows it found. It cannot read accounts, saved lists, notes, or suggestions.")


# ---------------------------------------------------------------------------
def after_sign_in(u):
    """Runs once right after a successful sign-in: finishes a guest's Save or Track click,
    then opens Find Scholarships (students) or Manage Scholarships (admins)."""
    just_signed_in = st.session_state.pop("_on_account", None)
    st.session_state["_user"] = u
    st.session_state.pop("assistant_init", None)
    pending = st.session_state.pop("pending_action", None)
    if pending and u and u["role"] == "student":
        common.perform(pending["action"], u["user_id"], pending["scholarship_id"])
    elif u and just_signed_in:
        ui.flash("success", f"Welcome back, {u['display_name']}!")
    if pending and u and u["role"] == "student":
        st.switch_page(common.page("find"), query_params={"focus": str(pending["scholarship_id"])})
    st.switch_page(common.page("manage" if u and u["role"] == "admin" else "find"))


def account_page():
    authenticator = st.session_state["_auth"]
    if st.session_state.get("_user"):
        # Already signed in (for example, the page reran right after signing in).
        after_sign_in(st.session_state["_user"])
    st.session_state["_on_account"] = True
    pending = st.session_state.get("pending_action")
    if pending:
        r = repo.get_listing(pending["scholarship_id"])
        what = "save" if pending["action"] == "save" else "track"
        if r:
            st.info(f"Sign in or create a free student account to {what} “{r['title']}”. "
                    "We'll bring you right back to it.")
    if "acct_mode_next" in st.session_state:
        st.session_state["acct_mode"] = st.session_state.pop("acct_mode_next")
    mode = st.segmented_control("Account", ["Sign in", "Create account"], key="acct_mode", default=None if "acct_mode" in st.session_state else "Sign in",
                                label_visibility="collapsed") or "Sign in"
    ui.show_flash()
    if mode == "Sign in":
        authenticator.login(location="main", key="login_form",
                            fields={"Form name": "Sign in", "Username": "Username", "Password": "Password",
                                    "Login": "Sign in"})
        if st.session_state.get("authentication_status") is False:
            st.error("That username and password do not match. Please try again.")
        if st.session_state.get("authentication_status"):
            # Give the browser a moment to store the sign-in cookie before we change pages,
            # so a page refresh keeps you signed in.
            with st.spinner("Signing you in..."):
                import time
                time.sleep(1.2)
            after_sign_in(auth.current_user())
        st.caption("Student accounts only. Admin accounts are set up separately by the Pony Funds team.")
    else:
        st.subheader("Create a student account")
        ints = repo.interests()
        schools = {sc["school_id"]: sc["school_name"] for sc in repo.schools()}
        with st.form("signup"):
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Your name", max_chars=100)
                username = st.text_input("Username", max_chars=30, help="Lowercase letters, numbers, dots, underscores")
                pw = st.text_input("Password", type="password", help="At least 8 characters")
                year = st.selectbox("Class year", common.CLASS_YEARS)
                school = st.selectbox("School (optional)", [None] + list(schools),
                                      format_func=lambda i: "Not sure yet" if i is None else schools[i])
            with c2:
                email = st.text_input("Email", max_chars=255)
                pw2 = st.text_input("Confirm password", type="password")
                st.write("")
                degree = st.selectbox("If graduate: degree", list(common.GRAD_DEGREES),
                                      help="Only used when your class year is Graduate")
                status = st.selectbox("Incoming or continuing?", ["Not sure", "Incoming", "Continuing"])
            chosen = st.multiselect("Interests (optional)", [i["interest_name"] for i in ints],
                                    help="Used to rank your recommendations")
            st.caption("You can add your program in My Profile after you sign in.")
            ok = st.form_submit_button("Create account", type="primary")
        if ok:
            code = common.join_level(year, common.GRAD_DEGREES[degree])
            ids = [i["interest_id"] for i in ints if i["interest_name"] in chosen]
            err = auth.register_student(username, email, name, pw, pw2, code, ids,
                                        student_status=None if status == "Not sure" else status, school_id=school)
            if err:
                st.error(err)
            else:
                ui.flash("success", f"Account created for {username.strip().lower()}. Sign in below to continue.")
                st.session_state["acct_mode_next"] = "Sign in"
                st.rerun()
