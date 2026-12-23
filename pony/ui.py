"""Shared look and feel: SMU colors, the text wordmark, flash messages, and the listing card."""
import html
import time

import streamlit as st

from . import config

BLUE = "#354CA1"   # SMU blue: headings and navigation
RED = "#CC0035"    # SMU red: the primary action

# Light is the default. Dark (or "Match my system") is chosen under Display in the header.
LIGHT_VARS = """
  --pf-bg:#FFFFFF; --pf-surface:#FFFFFF; --pf-soft:#F3F5FB; --pf-field:#F3F5FB; --pf-ink:#1B2430;
  --pf-body:#2D3743; --pf-muted:#4A5361; --pf-line:#D9DEE8; --pf-blue:#354CA1; --pf-blue-hover:#26387D;
  --pf-red:#CC0035; --pf-red-hover:#A8002C; --pf-chip:#E9EDF8;
  --pf-sample-bg:#FFF4DB; --pf-sample-ink:#7A4E00; --pf-sample-line:#E8C77A;
  --pf-verify-bg:#FFF0F3; --pf-verify-ink:#9C0029; --pf-verify-line:#F2B8C6;
  --pf-ok-bg:#E3F4EC; --pf-ok-ink:#17663F; --pf-notice-bg:#FFF8E8; --pf-notice-ink:#5C3B00;
"""
DARK_VARS = """
  --pf-bg:#111522; --pf-surface:#181D2C; --pf-soft:#1F2638; --pf-field:#232B40; --pf-ink:#E9ECF4;
  --pf-body:#D5DAE6; --pf-muted:#AEB6C6; --pf-line:#36405C; --pf-blue:#A9B9F2; --pf-blue-hover:#C8D3F7;
  --pf-red:#E0244F; --pf-red-hover:#F04A70; --pf-chip:#26304C;
  --pf-sample-bg:#3A2E14; --pf-sample-ink:#F6D58F; --pf-sample-line:#6B5320;
  --pf-verify-bg:#3B1A24; --pf-verify-ink:#F7B6C6; --pf-verify-line:#7A3347;
  --pf-ok-bg:#173726; --pf-ok-ink:#8FDDB0; --pf-notice-bg:#3A2E14; --pf-notice-ink:#F6D58F;
"""
# Streamlit's own widgets are drawn in its light theme; in dark mode these rules recolor them.
DARK_WIDGETS = """
  html, body, .stApp, [data-testid="stHeader"], [data-testid="stAppViewContainer"] {background:var(--pf-bg) !important;}
  .stApp p, .stApp li, .stApp label, .stApp td, .stApp th, .stApp summary, .stApp legend,
  [data-testid="stWidgetLabel"] p, [data-testid="stCaptionContainer"], [data-testid="stMetricLabel"] p,
  [data-testid="stMarkdownContainer"] {color:var(--pf-ink);}
  [data-testid="stCaptionContainer"] p {color:var(--pf-muted) !important;}
  .stApp input, .stApp textarea {background:var(--pf-field) !important; color:var(--pf-ink) !important;
      -webkit-text-fill-color:var(--pf-ink);}
  .stApp input::placeholder, .stApp textarea::placeholder {color:var(--pf-muted) !important; -webkit-text-fill-color:var(--pf-muted);}
  [data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"], [data-baseweb="select"] > div,
  .stApp [data-rac][role="group"], [data-testid="stNumberInputContainer"] {
      background:var(--pf-field) !important; border-color:var(--pf-line) !important; color:var(--pf-ink) !important;}
  .stApp svg {color:inherit;}
  [role="listbox"], [data-baseweb="popover"] > div, [data-baseweb="menu"], [data-testid="stPopoverBody"],
  .react-aria-Popover, .react-aria-ListBox {background:var(--pf-surface) !important; color:var(--pf-ink) !important;}
  [role="option"] {color:var(--pf-ink) !important; background:transparent;}
  [role="option"][aria-selected="true"], [role="option"]:hover, [role="option"][data-focused] {background:var(--pf-chip) !important;}
  [data-testid="stVerticalBlock"], [data-testid="stExpander"] details, [data-testid="stForm"] {border-color:var(--pf-line) !important;}
  [data-testid="stExpander"] details, [data-testid="stExpander"] summary {background:var(--pf-surface) !important; color:var(--pf-ink) !important;}
  [data-testid="stBaseButton-secondary"], [data-testid="stBaseLinkButton-secondary"],
  [data-testid="stBaseButton-secondaryFormSubmit"], [data-testid="stPopoverButton"] {background:var(--pf-surface) !important;}
  [data-testid="stBaseButton-secondary"] p, [data-testid="stPopoverButton"] p {color:var(--pf-blue) !important;}
  [data-testid="stButtonGroup"] button {background:var(--pf-surface) !important; color:var(--pf-ink) !important; border-color:var(--pf-line) !important;}
  [data-testid="stButtonGroup"] button[aria-checked="true"], [data-testid="stButtonGroup"] button[kind*="Active"] {
      background:var(--pf-chip) !important; color:var(--pf-blue) !important; border-color:var(--pf-blue) !important;}
  [data-testid="stButtonGroup"] button p {color:inherit !important;}
  [data-testid="stTable"] table, [data-testid="stTable"] th, [data-testid="stTable"] td,
  [data-testid="stMarkdownContainer"] table, [data-testid="stMarkdownContainer"] th, [data-testid="stMarkdownContainer"] td {
      color:var(--pf-ink) !important; border-color:var(--pf-line) !important; background:transparent !important;}
  [data-testid="stCode"] pre, [data-testid="stCode"] code, .stApp code {background:var(--pf-soft) !important; color:var(--pf-ink) !important;}
  [data-testid="stCheckbox"] label span, [data-testid="stRadio"] label span {border-color:var(--pf-muted);}
  [data-testid="stMultiSelect"] span[data-baseweb="tag"] {background:var(--pf-chip) !important; color:var(--pf-ink) !important;}
  [data-testid="stDialog"] > div > div, [role="dialog"] {background:var(--pf-surface) !important; color:var(--pf-ink) !important;}
  [data-testid="stTopNavLinkContainer"] a:hover {background:var(--pf-chip) !important;}
  [data-testid="stDataFrame"] {filter:invert(0.88) hue-rotate(180deg);}
  [data-testid="stAlertContainer"] {background:var(--pf-chip) !important; color:var(--pf-ink) !important;}
  [data-testid="stAlertContainer"] p, [data-testid="stAlertContainer"] strong {color:var(--pf-ink) !important;}
  /* chat: input box, message bubbles, avatars (Dec 2026 dark-mode fix) */
  [data-testid="stChatInput"], [data-testid="stChatInput"] > div, [data-testid="stChatInput"] div:has(> textarea),
  [data-testid="stBottom"], [data-testid="stBottomBlockContainer"], [data-testid="stBottom"] > div {
      background:var(--pf-field) !important; border-color:var(--pf-line) !important;}
  [data-testid="stBottom"], [data-testid="stBottom"] > div {background:var(--pf-bg) !important;}
  .stApp [data-testid="stChatInputTextArea"] {background:transparent !important;}
  [data-testid="stChatInputSubmitButton"] {background:var(--pf-chip) !important; color:var(--pf-ink) !important;}
  [data-testid="stChatInputSubmitButton"]:not(:disabled) {background:var(--pf-red) !important; color:#FFFFFF !important;}
  [data-testid="stChatMessage"] {background:var(--pf-soft) !important; border:1px solid var(--pf-line);}
  [data-testid="stChatMessage"] [data-testid="stChatMessageContent"], [data-testid="stChatMessage"] p {color:var(--pf-ink) !important;}
  [data-testid^="stChatMessageAvatar"] {background:var(--pf-chip) !important; color:var(--pf-blue) !important;}
  [data-testid^="stChatMessageAvatar"] svg, [data-testid^="stChatMessageAvatar"] span {color:var(--pf-blue) !important; fill:currentColor;}
  [data-testid="stPopoverButton"] {border:1px solid var(--pf-line) !important; color:var(--pf-ink) !important;}
  [data-testid="stPopoverButton"] span, [data-testid="stPopoverButton"] svg {color:var(--pf-blue) !important;}
  [data-testid="stFileUploaderDropzone"] {background:var(--pf-field) !important; border-color:var(--pf-line) !important;}
  [data-testid="stFileUploaderDropzone"] span, [data-testid="stFileUploaderDropzone"] small {color:var(--pf-muted) !important;}
  [data-testid="stFileUploaderFile"] {color:var(--pf-ink) !important;}
  [data-testid="stSidebar"], [data-testid="stSidebarContent"] {background:var(--pf-surface) !important;}
"""

CSS = """
<style>
  :root {__LIGHT__}
  html, body, .stApp {background:var(--pf-bg);}
  .stApp {font-size:17px;}
  h1, h2, h3, h4 {color:var(--pf-blue) !important;}
  .stMainBlockContainer.block-container {padding-top:4.6rem !important; max-width:1100px;}

  /* top navigation in SMU blue */
  [data-testid="stTopNavLink"] span, [data-testid="stTopNavSection"] span {color:var(--pf-blue); font-weight:600;}
  [data-testid="stTopNavLink"][aria-current="page"] {border-bottom:3px solid var(--pf-red);}

  /* primary action = SMU red (buttons and link buttons) */
  [data-testid="stBaseButton-primary"], [data-testid="stBaseLinkButton-primary"],
  [data-testid="stBaseButton-primaryFormSubmit"] {
      background:var(--pf-red) !important; border-color:var(--pf-red) !important; color:#FFFFFF !important;}
  [data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseLinkButton-primary"]:hover,
  [data-testid="stBaseButton-primaryFormSubmit"]:hover {
      background:var(--pf-red-hover) !important; border-color:var(--pf-red-hover) !important;}
  [data-testid="stBaseButton-primary"] p, [data-testid="stBaseLinkButton-primary"] p,
  [data-testid="stBaseButton-primaryFormSubmit"] p {color:#FFFFFF !important;}
  [data-testid="stBaseButton-secondary"], [data-testid="stBaseLinkButton-secondary"],
  [data-testid="stBaseButton-secondaryFormSubmit"] {
      border-color:var(--pf-blue) !important; color:var(--pf-blue) !important;}

  /* keyboard focus is always visible */
  a:focus-visible, button:focus-visible, [role="radio"]:focus-visible, [role="tab"]:focus-visible,
  input:focus-visible, textarea:focus-visible, [role="combobox"]:focus-visible, summary:focus-visible {
      outline:3px solid var(--pf-blue) !important; outline-offset:2px !important; box-shadow:0 0 0 5px var(--pf-bg) !important;}

  .pf-header {display:flex; align-items:center; gap:12px; flex-wrap:wrap;}
  a.pf-wordmark {font-family: Georgia, 'Times New Roman', serif; font-size:30px; font-weight:700;
      color:var(--pf-blue) !important; text-decoration:none; letter-spacing:0.2px; line-height:1.1;
      border-bottom:4px solid var(--pf-red); padding-bottom:1px;}
  a.pf-wordmark:hover {color:var(--pf-blue-hover) !important;}
  .pf-student {font-size:13px; color:var(--pf-muted); border:1px solid var(--pf-line); border-radius:999px; padding:2px 10px;}

  .pf-hero h1 {font-size:44px; line-height:1.15; margin:10px 0 8px 0;}
  .pf-hero p {font-size:20px; color:var(--pf-body); max-width:760px;}
  .pf-founders {font-size:18px; line-height:1.6; color:var(--pf-body); max-width:820px;}

  /* the three Home cards: the whole card is clickable */
  .st-key-card-fit, .st-key-card-how, .st-key-card-next {position:relative; transition:box-shadow .15s, border-color .15s;}
  .st-key-card-fit:hover, .st-key-card-how:hover, .st-key-card-next:hover {border-color:var(--pf-blue) !important; box-shadow:0 0 0 1px var(--pf-blue);}
  .st-key-card-fit a[data-testid="stPageLink-NavLink"]::after, .st-key-card-how a[data-testid="stPageLink-NavLink"]::after,
  .st-key-card-next a[data-testid="stPageLink-NavLink"]::after {content:""; position:absolute; inset:0; z-index:1;}
  .st-key-card-fit [data-testid="stPageLink"] *, .st-key-card-how [data-testid="stPageLink"] *,
  .st-key-card-next [data-testid="stPageLink"] *,
  .st-key-card-fit .stElementContainer, .st-key-card-how .stElementContainer,
  .st-key-card-next .stElementContainer {position:static !important;}
  .st-key-card-fit a[data-testid="stPageLink-NavLink"] p, .st-key-card-how a[data-testid="stPageLink-NavLink"] p,
  .st-key-card-next a[data-testid="stPageLink-NavLink"] p {color:var(--pf-blue) !important; font-weight:700;}

  .pf-badge {display:inline-block; padding:2px 9px; border-radius:999px; font-size:13px;
      font-weight:600; margin:0 6px 4px 0; border:1px solid transparent;}
  .pf-badge.sample {background:var(--pf-sample-bg); color:var(--pf-sample-ink); border-color:var(--pf-sample-line);}
  .pf-badge.type {background:var(--pf-chip); color:var(--pf-blue);}
  .pf-badge.method {background:var(--pf-surface); color:var(--pf-blue); border-color:var(--pf-blue);}
  .pf-badge.verify {background:var(--pf-verify-bg); color:var(--pf-verify-ink); border-color:var(--pf-verify-line);}
  .pf-badge.saved {background:var(--pf-ok-bg); color:var(--pf-ok-ink);}
  .pf-badge.focus {background:var(--pf-blue); color:var(--pf-bg);}
  .pf-badge.soon {background:var(--pf-red); color:#FFFFFF; border-color:var(--pf-red); font-weight:600;}
  .pf-badge.open {background:var(--pf-ok-bg); color:var(--pf-ok-ink); font-weight:600;}
  .pf-badge.notopen {background:var(--pf-soft); color:var(--pf-ink);}
  .pf-keyfacts {display:grid; grid-template-columns:110px 1fr; gap:3px 10px; font-size:15px; margin:6px 0 8px;
      color:var(--pf-ink);}
  .pf-keyfacts div {display:contents;}
  .pf-keyfacts span {color:var(--pf-muted); font-size:12px; text-transform:uppercase; letter-spacing:.4px; padding-top:3px;}
  .pf-group {display:block; width:fit-content; margin:4px 0 2px; font-size:14px;}
  @media (max-width: 640px) { .pf-keyfacts {grid-template-columns:86px 1fr;} }
  .pf-intl-facts {display:grid; grid-template-columns:repeat(auto-fit, minmax(230px, 1fr)); gap:12px; margin:8px 0 16px;}
  .pf-intl-fact {border:1px solid var(--pf-line); border-top:3px solid var(--pf-blue); border-radius:8px;
                 padding:10px 12px; background:var(--pf-soft); color:var(--pf-body);}
  .pf-intl-fact b {color:var(--pf-ink); display:block; margin-bottom:4px;}
  .pf-intl-fact a {display:inline-block; margin-top:6px; color:var(--pf-blue); font-size:0.9em;}
  .pf-intl-list li {margin-bottom:6px;}
  .pf-details {margin:8px 0 4px; padding:8px 12px; border-left:3px solid var(--pf-blue); background:var(--pf-soft);}
  .pf-details div {margin:2px 0;}
  .pf-title {font-size:20px; font-weight:700; color:var(--pf-ink); margin:2px 0 0 0;}
  .pf-provider {color:var(--pf-muted); font-size:15px; margin-bottom:6px;}
  .pf-facts {display:flex; flex-wrap:wrap; gap:8px 22px; font-size:15px; margin:6px 0; color:var(--pf-ink);}
  .pf-facts div span {display:block; color:var(--pf-muted); font-size:12px; text-transform:uppercase; letter-spacing:0.4px;}
  .pf-how {background:var(--pf-soft); border-left:4px solid var(--pf-blue); padding:8px 12px; border-radius:6px;
      font-size:15px; margin:8px 0; color:var(--pf-ink);}
  .pf-how b {color:var(--pf-blue);}
  .pf-criteria {display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:6px 18px;
      font-size:14px; margin:6px 0; color:var(--pf-ink);}
  .pf-criteria h5 {font-size:13px; text-transform:uppercase; letter-spacing:0.4px; color:var(--pf-blue); margin:4px 0 2px 0;}
  .pf-criteria ul {margin:0 0 0 18px; padding:0;}
  .pf-desc {font-size:15px; color:var(--pf-body); margin:4px 0 2px 0;}
  .pf-muted {color:var(--pf-muted); font-size:14px;}
  .pf-notice {background:var(--pf-notice-bg); border:1px solid var(--pf-sample-line); border-radius:8px; padding:8px 12px;
      font-size:14px; color:var(--pf-notice-ink); margin-bottom:12px;}
  .pf-footer {margin-top:36px; padding-top:12px; border-top:1px solid var(--pf-line); font-size:13px; color:var(--pf-muted);}
  div[data-testid="stMetricValue"] {font-size:28px; color:var(--pf-blue);}
  /* the sign-in cookie helper is an invisible component; keep it from taking space */
  div.stElementContainer:has(iframe[title*="CookieManager"]) {height:0; min-height:0; margin:0; overflow:hidden;}
  iframe[title*="CookieManager"] {height:0 !important;}
  @media (max-width: 640px) {
    .pf-hero h1 {font-size:32px;}
    .pf-hero p {font-size:18px;}
    a.pf-wordmark {font-size:26px;}
  }
  /* Program pickers: tall enough to show a whole school's list (e.g. all 9 Cox master's) at once. */
  [data-testid="stMultiSelectDropdown"], [data-testid="stSelectboxDropdown"] {max-height:min(640px, 78vh) !important;}
  [data-testid="stMultiSelectDropdown"] [role="listbox"], [data-testid="stSelectboxDropdown"] [role="listbox"] {
      max-height:min(636px, calc(78vh - 4px)) !important; height:auto !important;}
  __DARK__
</style>
""".replace("__LIGHT__", LIGHT_VARS)

DISPLAY_CHOICES = ["Light", "Dark", "Match my system"]


def display_mode():
    return st.session_state.get("_display", "Light")


def setup_page():
    mode = display_mode()
    dark = ":root {" + DARK_VARS + "}" + DARK_WIDGETS
    if mode == "Dark":
        extra = dark
    elif mode == "Match my system":
        extra = "@media (prefers-color-scheme: dark) {" + dark + "}"
    else:
        extra = ""
    st.markdown(CSS.replace("__DARK__", extra), unsafe_allow_html=True)


def _remember_display():
    st.session_state["_display"] = st.session_state.get("display_choice") or "Light"


def display_setting():
    """Light / Dark / Match my system. Light is the default for every new visit."""
    with st.popover("Display", icon=":material/contrast:", width="stretch"):
        st.segmented_control("Color theme", DISPLAY_CHOICES, key="display_choice", default=display_mode(),
                             on_change=_remember_display)
        st.caption("Light is the default. Match my system follows your computer or phone setting.")


def wordmark_html():
    return ('<div class="pf-header"><a class="pf-wordmark" href="./" target="_self" '
            'aria-label="Pony Funds home">Pony Funds</a>'
            '<span class="pf-student">Student-built project</span></div>')


def footer():
    st.markdown('<div class="pf-footer">Pony Funds is a student-built class project by Jessica Ogwuru and '
                'Raissa Umwali. It is not an official SMU website. Always confirm details on the official '
                'source before you apply. Streamlit, the company that hosts this site, uses cookies and '
                'collects data about visits.</div>', unsafe_allow_html=True)
    st.page_link(st.session_state["_pages"]["privacy"], label="Privacy note", icon=":material/shield:")


def ai_notice():
    """Shown beside every box whose text goes to Gemini. Nothing is sent when no key is set."""
    if config.llm_settings()["api_key"]:
        st.caption("What you type or choose here goes to Google's Gemini AI. Google may use it and people there may "
                   "read it, so leave out names, ID numbers, and other private details.")


FLASH_SECONDS = 6


def show_flash():
    """Shows a one-time message. It survives the extra automatic reruns that happen
    right after sign-in, then disappears on the next click after a few seconds."""
    msg = st.session_state.get("flash")
    if not msg:
        return
    kind, text, at, page = msg
    here = st.session_state.get("_current_page")
    if page is None:                      # first page that shows it owns it
        page = here
        st.session_state["flash"] = (kind, text, at, page)
    if time.time() - at > FLASH_SECONDS or page != here:
        st.session_state.pop("flash", None)
        return
    getattr(st, kind, st.info)(text)


def flash(kind, text):
    st.session_state["flash"] = (kind, text, time.time(), None)


def money(v):
    return f"${v:,.0f}" if v is not None else "Not published"


CLOSING_SOON_DAYS = 14


def days_left(d, today=None):
    if not d:
        return None
    from datetime import date
    return (d - (today or date.today())).days


def closing_soon_text(d, today=None):
    """'Closing soon: 5 days left' when the deadline is within CLOSING_SOON_DAYS, else ''."""
    n = days_left(d, today)
    if n is None or n < 0 or n > CLOSING_SOON_DAYS:
        return ""
    return "Closes today" if n == 0 else f"Closing soon: {n} day{'s' if n != 1 else ''} left"


def deadline_text(d):
    return d.strftime("%b %d, %Y").replace(" 0", " ") if d else "Not published"


DEADLINE_LABEL = {"Automatic with admission": "Admission deadline",
                  "Department nomination": "Nomination deadline"}
STATUS_WORDS = {"Both": "Incoming and continuing", "Incoming": "Incoming students", "Continuing": "Continuing students"}


def how_considered(r):
    """One plain sentence on how a student is considered for this award."""
    m = r["consideration_method"]
    if m == "Separate application":
        text = "<b>Separate application.</b> You apply on the provider's site."
        if not r.get("application_url") and not r.get("is_sample"):
            text += " The application link is not verified yet, so start from the official information page."
        return text
    if m == "Automatic with admission":
        trig = r.get("admission_trigger") or "your program application (which one is not confirmed yet)"
        return f"<b>Automatic with admission.</b> You are considered when you submit {html.escape(trig)}. No separate form."
    if m == "Department nomination":
        who = r.get("nominator") or "your department (who exactly is not confirmed yet)"
        return f"<b>Department nomination.</b> Nominated by {html.escape(who)}. Students do not apply directly."
    return ("<b>Not confirmed yet.</b> We have not confirmed how students are considered. "
            "Check the official information. This listing is flagged for our team to review.")


def next_step(r):
    """(button label, url or None) for the one action that matches the consideration method."""
    m = r["consideration_method"]
    if m == "Separate application" and r.get("application_url"):
        return "Apply on provider site", r["application_url"]
    if m == "Automatic with admission":
        return "View admissions details", r.get("info_url")
    if m == "Department nomination":
        return "View nomination details", r.get("info_url")
    if m == "Separate application" and r.get("is_sample"):
        return "Apply on provider site", None
    return "View official information", r.get("info_url")


def _criteria_html(r):
    crit = r.get("criteria") or {}
    e = html.escape

    def items(ctype):
        out = []
        for c in crit.get(ctype, []):
            if c["min_gpa"] is not None:
                if ctype == "Renewal":
                    out.append(f"Keep at least a {c['min_gpa']:.2f} GPA to renew. This is not a requirement to win it.")
                else:
                    out.append(f"{e(c['description'])}: {c['min_gpa']:.2f}")
            else:
                out.append(e(c["description"]))
        return out

    cols = []
    for ctype, heading in (("Eligibility", "Who is eligible"), ("Selection", "How recipients are chosen"),
                           ("Renewal", "To keep it (renewal)")):
        lst = items(ctype)
        body = "<ul>" + "".join(f"<li>{x}</li>" for x in lst) + "</ul>" if lst else "<div>Not published</div>"
        cols.append(f"<div><h5>{heading}</h5>{body}</div>")
    return '<div class="pf-criteria">' + "".join(cols) + "</div>"


def scope_text(r):
    schools = r.get("eligible_schools") or "All SMU schools"
    programs = r.get("eligible_programs") or "Any program"
    return schools, programs


# ---------------------------------------------------------------------------
# Verified details (listing_details): what it pays for, status, how to apply
# ---------------------------------------------------------------------------
STATUS_BADGE = {"open": ("open", "Accepting applications"),
                "upcoming": ("notopen", "Upcoming: not open yet"),
                "closed": ("notopen", "Closed for this cycle"),
                "recurring_unconfirmed": ("verify", "Recurs; current cycle unconfirmed"),
                "unknown": ("verify", "Cycle status unknown")}
TUITION_WORDS = {"Yes": "Yes, it can go toward tuition",
                 "No": "No, it does not pay tuition", "Not stated": "Not stated by the source"}


def short_date(d):
    return d.strftime("%b %d, %Y").replace(" 0", " ") if d else ""


def status_badge(r):
    st_ = r.get("cycle_status")
    if not st_:
        return ""
    cls, text = STATUS_BADGE.get(st_, ("verify", st_))
    asof = f" (checked {short_date(r.get('checked_on'))})" if r.get("checked_on") else ""
    return f'<span class="pf-badge {cls}">{html.escape(text + asof)}</span>'


def details_html(r):
    """The researched details for a real listing (listing_details); empty when there is no details row."""
    if not r.get("source_key"):
        return ""
    e = html.escape
    status = STATUS_BADGE.get(r["cycle_status"], ("", r["cycle_status"]))[1]
    if r.get("cycle"):
        status += f" ({r['cycle']})"
    if r.get("opens_on"):
        status += f"; opens {short_date(r['opens_on'])}"
    rows = [("Who can apply", f"{r['eligible_levels_source']}" + (f". {r['eligibility_text']}" if r.get("eligibility_text") else "")),
            ("What it pays for", (r.get("funding_use") or "Not stated") + (f" ({r['amount_terms']})" if r.get("amount_terms") else "")),
            ("Can it help pay tuition?", TUITION_WORDS.get(r["helps_with_tuition"], r["helps_with_tuition"])),
            ("Application status", status),
            ("How to apply", r.get("application_route")),
            ("Notes", r.get("cycle_notes")),
            ("Master's and professional students", r["masters_eligibility"]),
            ("International students", citizenship_text(r))]
    if not r.get("personal_aid", 1):
        rows.insert(0, ("Who receives the money", "A student organization, not an individual student"))
    if r.get("shown_to_students") == 0:
        rows.insert(0, ("Hidden from student search and chats", r.get("review_note") or "Not funding"))
    body = "".join(f"<div><b>{e(k)}:</b> {e(str(v))}</div>" for k, v in rows if v)
    links = []
    if r.get("info_url"):
        links.append(f'<a href="{e(r["info_url"])}" target="_blank" rel="noopener">Official source ↗</a>')
    import re as _re
    sup = [x.strip() for x in _re.split(r"[|;]", r.get("supporting_urls") or "") if x.strip()]
    for n, u in enumerate([x for x in sup if x.startswith(("http://", "https://"))], start=1):
        links.append(f'<a href="{e(u)}" target="_blank" rel="noopener">Supporting page {n} ↗</a>')
    checked = f"{e(r['source_key'])} · checked {short_date(r.get('checked_on'))}" if r.get("checked_on") else ""
    foot = " &middot; ".join(x for x in [checked] + links if x)
    return f'<div class="pf-details">{body}<div class="pf-muted">{foot}</div></div>'


INTL_BADGE = {"For international applicants": ("open", "For international students"),
              "Open to all citizenships": ("open", "Open to international students")}


def citizenship_text(r):
    """What the official page says about citizenship or visa status, in plain words (empty if not checked)."""
    a = r.get("intl_access")
    if not a:
        return ""
    if a == "No citizenship rule listed":
        text = "The official page lists no citizenship rule. That is not a promise, so confirm with the office."
    else:
        text = (r.get("citizenship_rule") or a) + (f'. The page says: "{r["citizenship_evidence"]}"'
                                                  if r.get("citizenship_evidence") else "")
    if r.get("citizenship_note"):
        text += " " + r["citizenship_note"]
    return text


def intl_badge_html(r):
    a = r.get("intl_access")
    if a in INTL_BADGE:
        cls, text = INTL_BADGE[a]
    elif a == "U.S. status required":
        cls, text = "notopen", r.get("citizenship_rule") or "U.S. status required"
    else:
        return ""
    return f'<span class="pf-badge {cls}">{html.escape(text)}</span>'


GROUP_STYLE = {"Made for your program": "open", "For your school": "open", "Open to all SMU students": "open",
               "Conditional": "verify", "Needs an answer from you": "notopen", "Not for you": "notopen"}


def key_facts_html(r):
    """The five things a student needs first: name (drawn by the caller), what it pays for, application
    status, the decisive eligibility condition, and the next step."""
    e = html.escape
    pays = r.get("funding_use") or ("Not stated by the source" if r.get("source_key") else r.get("funding_type")) or ""
    amount = money(r.get("award_amount"))
    if amount and amount != "Not published":
        pays = f"{pays} · {amount}" if pays else amount
    status = STATUS_BADGE.get(r.get("cycle_status"), ("", "Status not recorded"))[1] if r.get("cycle_status") else (
        "Deadline " + deadline_text(r.get("deadline")))
    if r.get("checked_on"):
        status += f" (checked {short_date(r['checked_on'])})"
    cond = r.get("decisive_condition") or r.get("eligible_levels_source") or r.get("levels") or ""
    label_, _url = next_step(r)
    step = r.get("application_route") or label_
    rows = [("Pays for", pays), ("Status", status), ("Must have", cond), ("Next step", step)]
    body = "".join(f'<div><span>{e(k)}</span>{e(str(v))}</div>' for k, v in rows if v)
    grp = r.get("_group")
    head = ""
    if grp:
        why = ""
        if grp == "Conditional" and r.get("_conditions"):
            why = ": " + "; ".join(r["_conditions"])
        elif grp == "Needs an answer from you" and r.get("_missing"):
            why = ": tell us " + " and ".join(r["_missing"])
        elif grp == "Not for you":
            why = ": " + "; ".join(t for x, t in r.get("_reasons", []) if x == "no")
        head = f'<div class="pf-group pf-badge {GROUP_STYLE.get(grp, "type")}">{e(grp + why)}</div>'
    return head + f'<div class="pf-keyfacts">{body}</div>'


def listing_card(r, key, saved_status=None, on_save=None, on_track=None, focus=False, compact=False,
                 show_actions=True, extra_note=None):
    """Draws one award: name and key facts first, detailed notes below.
    on_save / on_track are callbacks taking the scholarship_id."""
    e = html.escape
    with st.container(border=True):
        badges = f'<span class="pf-badge type">{e(r["funding_type"])}</span>'
        badges += f'<span class="pf-badge method">{e(r["consideration_method"])}</span>'
        soon = closing_soon_text(r.get("deadline"))
        if soon:
            badges += f'<span class="pf-badge soon">{e(soon)}</span>'
        if r.get("is_sample"):
            badges += '<span class="pf-badge sample">Sample listing</span>'
        if r.get("eligibility_status") == "Needs verification":
            badges += '<span class="pf-badge verify">Eligibility needs verification</span>'
        badges += intl_badge_html(r)
        if saved_status:
            badges += f'<span class="pf-badge saved">In my list: {e(saved_status)}</span>'
        if focus:
            badges += '<span class="pf-badge focus">You just picked this one</span>'
        st.markdown(f'<div class="pf-title">{e(r["title"])}</div>'
                    f'<div class="pf-provider">{e(r["provider"])}</div>' + key_facts_html(r) + badges,
                    unsafe_allow_html=True)
        schools, programs = scope_text(r)
        admin = f" &middot; Administered by {e(r['admin_school'])}" if r.get("admin_school") else ""
        with st.expander("Details, eligibility rules and notes"):
            st.markdown(
                f'<div class="pf-facts"><div><span>Amount</span>{e(money(r["award_amount"]))}</div>'
                f'<div><span>{DEADLINE_LABEL.get(r["consideration_method"], "Deadline")}</span>'
                f'{e(deadline_text(r["deadline"]))}</div>'
                f'<div><span>Class year</span>{e(r["levels"] or "")}</div>'
                f'<div><span>Students</span>{e(STATUS_WORDS.get(r["student_status"], r["student_status"]))}</div>'
                f'<div><span>Schools</span>{e(schools)}</div>'
                f'<div><span>Programs</span>{e(programs)}</div></div>'
                f'<div class="pf-muted">{e(r["provider"])}{admin}</div>'
                f'<div class="pf-how">{how_considered(r)}</div>' + details_html(r)
                + (f'<div class="pf-desc">{e(r["description"])}</div>' if not compact else "")
                + _criteria_html(r)
                + (f'<div class="pf-muted"><b>Topics:</b> {e(r["tags"])}</div>' if r.get("tags") else ""),
                unsafe_allow_html=True)
        if extra_note:
            st.caption(extra_note)
        if not show_actions:
            return
        label, url = next_step(r)
        if compact:
            c1 = st.container()
            c2, c3 = st.columns(2)
        else:
            c1, c2, c3 = st.columns([1.5, 1, 1.2])
        with c1:
            if r.get("is_sample") or not url:
                why = ("Sample listings are fictional, so they have no link." if r.get("is_sample")
                       else "No official link is on file yet.")
                st.button(f"{label} (sample, no link)" if r.get("is_sample") else label, key=f"{key}-link",
                          disabled=True, width="stretch", help=why)
            else:
                st.link_button(f"{label} ↗", url, type="primary", width="stretch")
        with c2:
            if on_save:
                st.button("Saved ✓" if saved_status else "Save", key=f"{key}-save", disabled=bool(saved_status),
                          width="stretch", on_click=on_save, args=(r["scholarship_id"],))
        with c3:
            if on_track and r["consideration_method"] == "Separate application":
                done = saved_status in ("Applying", "Applied")
                st.button("Tracking application" if done else "Track my application", key=f"{key}-track",
                          disabled=done, width="stretch", on_click=on_track, args=(r["scholarship_id"],))
        if (not r.get("is_sample") and r["consideration_method"] == "Separate application"
                and r.get("application_url") and r.get("info_url") and r["info_url"] != r["application_url"]):
            st.markdown(f'<div class="pf-muted"><a href="{e(r["info_url"])}" target="_blank" rel="noopener">'
                        f'Official information page ↗</a></div>', unsafe_allow_html=True)
