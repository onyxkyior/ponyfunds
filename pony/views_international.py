"""International Students: the funding an international student at SMU can actually get.

Many U.S. awards need U.S. citizenship, permanent residency or a FAFSA. Every real listing has a row in
listing_citizenship (data/listing_citizenship.csv) that records what its official page says about citizenship
or visa status, in the page's own words. This page sorts the catalog by that rule. Nothing is guessed:
"No citizenship rule listed" means the official page names none, and the page tells students to confirm.
"""
import html

import streamlit as st

from . import common, repo, ui

ISSS_URL = "https://www.smu.edu/international/isss/About"
MERIT_URL = "https://www.smu.edu/admission/international"
GRANTS_URL = "https://www.smu.edu/enrollment-services/student-financial-services/grants"
UG = {"Freshman", "Sophomore", "Junior", "Senior"}
GRAD = {"Graduate", "Masters", "Professional", "PhD"}

FACTS = [
    ("Merit scholarships are open to you",
     "SMU says every first-year applicant is considered for academic merit scholarships, regardless of "
     "citizenship. No separate application.", MERIT_URL, "SMU Admission: International students"),
    ("Need-based and federal aid are not",
     "SMU says need-based aid is only for U.S. citizens and permanent residents. Pell and SEOG grants need U.S. "
     "citizenship or eligible noncitizen status and a FAFSA.", GRANTS_URL, "SMU Student Financial Services: Grants"),
    ("Ask ISSS before you take paid work",
     "Paid internships, research jobs and stipends can involve visa work rules. International Student and Scholar "
     "Services: intloffice@smu.edu, 214-768-4475.", ISSS_URL, "SMU International Student and Scholar Services"),
]


def _levels(r):
    return {x.strip() for x in (r.get("levels") or "").split(",") if x.strip()}


def _keep(r, level, stage):
    lv = _levels(r)
    if level == "Undergraduate" and lv and not lv & UG:
        return False
    if level == "Graduate or professional" and lv and not lv & GRAD:
        return False
    if stage == "Applying to SMU" and r.get("student_status") == "Continuing":
        return False
    if stage == "Already at SMU" and r.get("student_status") == "Incoming":
        return False
    return True


def _facts_html():
    e = html.escape
    cards = "".join(
        f'<div class="pf-intl-fact"><b>{e(t)}</b><div>{e(body)}</div>'
        f'<a href="{e(url)}" target="_blank" rel="noopener">{e(src)} ↗</a></div>' for t, body, url, src in FACTS)
    return f'<div class="pf-intl-facts">{cards}</div>'


def _restricted_html(rows):
    e = html.escape
    items = []
    for r in rows:
        quote = f' The page says: “{e(r["citizenship_evidence"])}”' if r.get("citizenship_evidence") else ""
        link = (f' <a href="{e(r["citizenship_source"])}" target="_blank" rel="noopener">Official page ↗</a>'
                if r.get("citizenship_source") else "")
        items.append(f'<li><b>{e(r["title"])}</b> ({e(r.get("citizenship_rule") or "U.S. status required")}).'
                     f'{quote}{link}</li>')
    return '<ul class="pf-intl-list">' + "".join(items) + "</ul>"


def international_page():
    st.title("International Students")
    ui.show_flash()
    st.markdown(
        "Many U.S. scholarships need U.S. citizenship, permanent residency or a FAFSA. We read the official page "
        "of every award in Pony Funds and sorted them by what it says about citizenship, so you can see what you "
        "can actually apply for.")
    st.markdown(_facts_html(), unsafe_allow_html=True)

    u = common.user()
    saved = repo.my_saved_map(u["user_id"]) if common.is_student() else {}
    acts = common.actions_for_viewer()

    c1, c2 = st.columns(2)
    with c1:
        level = st.radio("Your level", ["Any", "Undergraduate", "Graduate or professional"], horizontal=True,
                         key="intl_level")
    with c2:
        stage = st.radio("Where you are", ["Either", "Applying to SMU", "Already at SMU"], horizontal=True,
                         key="intl_stage")
    rows = [r for r in repo.search_catalog() if _keep(r, level, stage)]
    by = {k: [r for r in rows if r.get("intl_access") == k]
          for k in (repo.INTL_FOR, repo.INTL_OPEN, repo.INTL_NONE, repo.INTL_US)}
    m1, m2, m3 = st.columns(3)
    m1.metric("Say international students can get them", len(by[repo.INTL_FOR]) + len(by[repo.INTL_OPEN]))
    m2.metric("No citizenship rule listed", len(by[repo.INTL_NONE]))
    m3.metric("Need U.S. status", len(by[repo.INTL_US]))

    best = by[repo.INTL_FOR] + by[repo.INTL_OPEN]
    st.subheader("1. Made for you or open to every citizenship")
    st.caption("The official page says international students can get these. The quote is in each card's details.")
    if not best:
        st.info("None match these choices. Try “Any” above.")
    for r in best:
        ui.listing_card(r, key=f"intl{r['scholarship_id']}", saved_status=saved.get(r["scholarship_id"]),
                        extra_note=ui.citizenship_text(r), **acts)

    none = by[repo.INTL_NONE]
    st.subheader(f"2. No citizenship rule listed ({len(none)})")
    st.caption("The official page names no citizenship or visa rule, so these may be open to you. That is not a "
               "promise: email the office on the card before you apply.")
    with st.expander(f"Show all {len(none)}", expanded=False):
        for r in none:
            ui.listing_card(r, key=f"intln{r['scholarship_id']}", saved_status=saved.get(r["scholarship_id"]),
                            compact=True, extra_note=r.get("citizenship_note"), **acts)

    us = by[repo.INTL_US]
    st.subheader(f"3. Need U.S. citizenship, residency or work status ({len(us)})")
    st.caption("Skip these unless your status changes. Each line has the page's own words.")
    with st.expander(f"Show all {len(us)}", expanded=False):
        st.markdown(_restricted_html(us), unsafe_allow_html=True)

    checked = max((r.get("citizenship_checked_on") for r in rows if r.get("citizenship_checked_on")), default=None)
    st.caption("How we checked: we read each award's official page"
               + (f" on {ui.short_date(checked)}" if checked else "")
               + ". Rules change, so the official page always wins. Know an award for international students we "
                 "missed? Tell us on “Did we miss a scholarship?”.")
