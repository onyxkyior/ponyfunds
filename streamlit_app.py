"""Pony Funds: scholarship and fellowship discovery for SMU students (a student-built class project).

Run locally:  streamlit run streamlit_app.py
"""
import streamlit as st

from pony import auth, ui, views_admin as va, views_insights as vi, views_international as vintl, views_match as vm, views_public as vp, views_student as vs

st.set_page_config(page_title="Pony Funds", page_icon="assets/favicon.svg", layout="wide",
                   initial_sidebar_state="collapsed")
ui.setup_page()

@st.cache_resource(show_spinner="Setting up the database for the first time. This takes about a minute...")
def _first_run_setup(data_version):
    """data_version is only a cache key: the hosted app keeps running when new code arrives, so a changed
    funding sheet or program catalog must give a new key for this setup step to run again."""
    from pony import academic, bootstrap, demo_data   # bootstrap only acts on a hosted copy with an empty database
    report = bootstrap.ensure_database()
    academic.ensure_loaded()     # the shared SMU program catalog; reloads only when its CSVs change
    demo_data.ensure_verified_current()   # the funding sheets; reloads in place only when they change
    return report


try:
    from pony import academic as _ac, seed as _seed
    _first_run_setup(f"{_ac.CATALOG_VERSION}|{_seed.version()}")
    from pony import warmup
    warmup.start()   # fills the in-memory results in the background (once per server start)
except RuntimeError as e:
    st.markdown(ui.wordmark_html(), unsafe_allow_html=True)
    st.error(f"Pony Funds could not finish its first-time setup: {e}")
    st.stop()
except Exception as e:
    import traceback
    traceback.print_exc()   # full detail goes to the server log (Manage app > Logs on Streamlit Cloud)
    from pony import bootstrap
    if bootstrap.enabled():
        st.markdown(ui.wordmark_html(), unsafe_allow_html=True)
        st.error("Pony Funds could not finish its first-time setup. The team can see why in the app's logs.")
        st.caption(f"Technical detail for the team: {type(e).__name__}: {str(e)[:300]}")
        st.stop()

try:
    authenticator = auth.get_authenticator()
except Exception as e:  # database not reachable: show a friendly message, not a stack trace
    st.markdown(ui.wordmark_html(), unsafe_allow_html=True)
    st.error("Pony Funds cannot reach its database right now. Please try again in a moment.")
    st.caption(f"Technical detail for the team: {type(e).__name__}")
    st.stop()

st.session_state["_auth"] = authenticator
auth.restore_session(authenticator)
user = auth.current_user()
st.session_state["_user"] = user

pages = {
    "home": st.Page(vp.home, title="Home", url_path="home", default=True),
    "find": st.Page(vp.find_scholarships, title="Scholarship Explorer", url_path="find"),
    "match": st.Page(vm.match_me, title="Match Me", url_path="match"),
    "intl": st.Page(vintl.international_page, title="International Students", url_path="international"),
    "how": st.Page(vp.how_it_works, title="How it works", url_path="how-it-works"),
    "insights": st.Page(vi.insights_page, title="Insights", url_path="insights"),
    "assistant": st.Page(vp.scholarship_assistant, title="Knowledge Assistant", url_path="assistant"),
    "ask": st.Page(vp.ask_catalog, title="Ask the Catalog", url_path="ask"),
    "suggest": st.Page(vp.suggest_scholarship, title="Did we miss a scholarship?", url_path="suggest"),
    "privacy": st.Page(vp.privacy, title="Privacy note", url_path="privacy"),
    "account": st.Page(vp.account_page, title="Sign in / Create account", url_path="account"),
    "saved": st.Page(vs.my_saved, title="My Applications", url_path="saved"),
    "profile": st.Page(vs.my_profile, title="My Profile", url_path="profile"),
    "manage": st.Page(va.manage_scholarships, title="Admin Management", url_path="admin-listings"),
    "review": st.Page(va.review_suggestions, title="Review Suggestions", url_path="admin-suggestions"),
    "analytics": st.Page(va.analytics, title="Analytics", url_path="admin-analytics"),
    "demo_sql": st.Page(va.demo_sql, title="Demo SQL", url_path="admin-sql"),
}
st.session_state["_pages"] = pages

# The main pages are in the top navigation; smaller pages sit under "More".
public = [pages["home"], pages["find"], pages["match"], pages["intl"], pages["insights"], pages["ask"],
          pages["assistant"]]
more = [pages["how"], pages["suggest"], pages["privacy"], pages["account"]]
if user is None:
    nav = {"": public, "More": more}
elif user["role"] == "admin":
    nav = {"": public, "Admin": [pages["manage"], pages["review"], pages["analytics"], pages["demo_sql"]],
           "More": more}
else:
    nav = {"": public + [pages["saved"]], "More": [pages["profile"]] + more}
if user is not None:
    # The sign-in page stays registered (a browser can still be on it for a moment right after
    # signing in), but signed-in visitors do not see it in the menu; it forwards them on.
    st.markdown('<style>[data-testid="stTopNavLinkContainer"]:has(a[href$="/account"]),'
                'a[data-testid="stTopNavLink"][href$="/account"],'
                '[data-testid="stSidebarNavLink"][href$="/account"]{display:none !important}</style>',
                unsafe_allow_html=True)

current = st.navigation(nav, position="top")
st.session_state["_current_page"] = current.url_path

# The sign-in form can rerun the app once it succeeds; finish the sign-in here in that case.
if user and st.session_state.get("_on_account"):
    vp.after_sign_in(user)

# Header on every page: the wordmark goes home; Find Scholarships and sign in / sign out on the right.
h1, h2 = st.columns([1, 1], vertical_alignment="center")
with h1:
    st.markdown(ui.wordmark_html(), unsafe_allow_html=True)
with h2:
    a, d, b = st.columns([1.25, 1, 1.25], vertical_alignment="center")
    with d:
        ui.display_setting()
    if current is not pages["find"]:
        if a.button("Explore", key="hdr-find", width="stretch", icon=":material/search:"):
            st.switch_page(pages["find"])
    if user:
        if b.button("Sign out", key="hdr-signout", width="stretch",
                    help=f"Signed in as {user['display_name']} ({'admin' if user['role'] == 'admin' else 'student'})"):
            auth.sign_out(authenticator)
            ui.flash("info", "You are signed out.")
            st.switch_page(pages["home"])
    elif current is not pages["account"]:
        if b.button("Sign in", key="hdr-signin", width="stretch"):
            st.switch_page(pages["account"])
if user:
    st.markdown(f'<div class="pf-muted" style="text-align:right">Signed in as <b>{ui.html.escape(user["display_name"])}</b>'
                f' ({"admin" if user["role"] == "admin" else "student"})</div>', unsafe_allow_html=True)

# A Save or Track click from a guest sends them to sign in, then back to the listing.
if st.session_state.pop("go_to", None) == "account" and user is None:
    st.switch_page(pages["account"])

# Ask Pony: the chat assistant button that floats on every page.
from pony import chat_widget
chat_widget.floating_button()

current.run()
ui.footer()
