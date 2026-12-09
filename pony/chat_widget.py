"""The Ask Pony button that floats on every page, and the chat window it opens."""
import streamlit as st

from . import config, pony_chat

FAB_CSS = """
<style>
  .st-key-askpony-fab {position:fixed; right:22px; bottom:84px; z-index:1000; width:auto !important;}
  .st-key-askpony-fab button {border-radius:999px !important; padding:10px 20px !important;
      box-shadow:0 6px 18px rgba(16,24,48,.28); font-weight:700;}
  @media (max-width: 640px) { .st-key-askpony-fab {right:14px; bottom:74px;} }
  .st-key-askpony-dialog [data-testid="stChatMessage"] {padding:10px 12px;}
  body:has([role="dialog"]) .st-key-askpony-fab {display:none;}
  @media (max-width: 640px) {
    .st-key-askpony-dialog [data-testid^="stChatMessageAvatar"] {display:none;}
    .st-key-askpony-dialog [data-testid="stChatMessage"] {padding:8px 10px; gap:0;}
  }
</style>
"""


def _live(pieces):
    """Shows Claude's reply word by word while it is written; returns the full text, or None if it failed."""
    from . import llm_stream
    with st.chat_message("assistant", avatar=":material/school:"):
        c = llm_stream.Collector(pieces)
        st.write_stream(c)
    return None if c.failed else c.text


def _ask(text, resume):
    state = st.session_state.setdefault("askpony_state", {})
    msgs = st.session_state.setdefault("askpony_msgs", [])
    shown = text or ""
    if resume:
        shown = f"📎 {resume[0]}" + (f"\n\n{text}" if text else "")
    msgs.append({"role": "user", "text": shown})
    from . import profile
    if not state.get("filters") and profile.describe() != "Nothing answered yet":
        state["filters"] = profile.to_filters()      # start from the answers given on the other pages
    with st.chat_message("user", avatar=":material/person:"):
        st.markdown(shown)
    with st.spinner("Reading and searching..." if resume else "Searching..."):
        out = pony_chat.reply(text, state, resume=resume, live=_live)
    if state.get("filters") and profile.describe() == "Nothing answered yet":
        p = profile.from_filters(state["filters"])   # a resume or a first message fills a blank profile
        profile.update(**{k: p[k] for k in ("stage", "programs", "school_id", "status", "gpa_on", "gpa")})
    msgs.append({"role": "assistant", "text": out["text"], "source": out["source"]})
    st.session_state["askpony_msgs"] = msgs[-16:]


@st.dialog("Ask Pony", width="large")
def chat_dialog():
    with st.container(key="askpony-dialog"):
        ai_on = bool(config.llm_settings()["api_key"])
        st.caption("Ask about SMU funding in your own words, or attach your resume (PDF or Word) with the "
                   "paperclip to get matches. Your resume is read in memory only and never saved. "
                   + ("Answers are written by Claude from Pony Funds data only."
                      if ai_on else "Answers come straight from the Pony Funds database and guides."))
        msgs = st.session_state.get("askpony_msgs", [])
        pick = None
        if not msgs:
            pick = st.pills("Try one", pony_chat.STARTERS, key="askpony_pick", label_visibility="collapsed")
        for m in st.session_state.get("askpony_msgs", []):
            with st.chat_message("user" if m["role"] == "user" else "assistant",
                                 avatar=":material/person:" if m["role"] == "user" else ":material/school:"):
                st.markdown(m["text"])
        sub = st.chat_input("Ask a question, or drop your resume here", key="askpony_input", max_chars=500,
                            accept_file=True, file_type=pony_chat.RESUME_TYPES)
        if sub is not None and (sub.text or sub.files):
            f = sub.files[0] if sub.files else None
            _ask(sub.text or "", (f.name, f.getvalue()) if f else None)
            st.rerun(scope="fragment")
        elif pick:
            _ask(pick, None)
            st.rerun(scope="fragment")
        if msgs and st.button("Start over", key="askpony_clear", icon=":material/refresh:"):
            for k in ("askpony_msgs", "askpony_state", "askpony_pick"):
                st.session_state.pop(k, None)
            st.rerun(scope="fragment")


def floating_button():
    """Call once per page run. Shows the Ask Pony button; a click opens the chat window."""
    st.markdown(FAB_CSS, unsafe_allow_html=True)
    with st.container(key="askpony-fab"):
        if st.button("Ask Pony", key="askpony-open", type="primary", icon=":material/forum:"):
            chat_dialog()
