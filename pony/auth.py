"""Sign-in with streamlit-authenticator (bcrypt password hashes + signed cookie).

Student accounts live in the MySQL users table. Admin accounts are created only
with scripts/create_admin.py, never through the sign-up form.
"""
import re
import time

import jwt
import pymysql
import streamlit as st
import streamlit_authenticator as stauth

from . import config, repo

USERNAME_RE = re.compile(r"^[a-z0-9_.]{3,30}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def get_authenticator():
    """Builds the authenticator once per page run, from the users in MySQL."""
    creds = {"usernames": {}}
    for u in repo.users_for_auth():
        creds["usernames"][u["username"]] = {
            "email": u["email"], "first_name": u["display_name"], "last_name": "",
            "password": u["password_hash"], "roles": [u["role"]]}
    s = config.auth_settings()
    if not s["cookie_key"]:
        raise RuntimeError("Set [auth] cookie_key in .streamlit/secrets.toml")
    return stauth.Authenticate(creds, s["cookie_name"], s["cookie_key"], cookie_expiry_days=COOKIE_DAYS,
                               auto_hash=False, login_sleep_time=0)


COOKIE_DAYS = 1


@st.cache_resource
def _signed_out_at():
    """When each username last signed out, kept on the server. A sign-in cookie issued
    before that moment no longer signs anyone in, even if the browser still has it."""
    return {}


def _cookie_issued_before_sign_out():
    s = config.auth_settings()
    raw = st.context.cookies.get(s["cookie_name"])
    if not raw:
        return False
    try:
        token = jwt.decode(raw, s["cookie_key"], algorithms=["HS256"])
        issued = float(token["exp_date"]) - COOKIE_DAYS * 86400
        out = _signed_out_at().get(token["username"])
    except Exception:
        return False
    return out is not None and issued <= out


def restore_session(authenticator):
    """Signs a returning visitor back in from their cookie, without showing a form."""
    if not st.session_state.get("authentication_status") and _cookie_issued_before_sign_out():
        st.session_state["logout"] = True   # tells streamlit-authenticator to ignore this cookie
    authenticator.login(location="unrendered")


def current_user():
    """The signed-in user, re-read from MySQL on every run (so role changes apply at once)."""
    if not st.session_state.get("authentication_status"):
        return None
    username = st.session_state.get("username")
    return repo.user_by_username(username) if username else None


def sign_out(authenticator):
    if st.session_state.get("username"):
        _signed_out_at()[st.session_state["username"]] = time.time()
    authenticator.logout(location="unrendered")
    for k in ("pending_action", "focus_id", "assistant_init", "a_result", "a_year", "a_degree",
              "a_school", "a_program", "a_status"):
        st.session_state.pop(k, None)


def register_student(username, email, display_name, password, password2, class_year, interest_ids,
                     student_status=None, school_id=None, program_id=None):
    """Creates a STUDENT account. Returns an error message, or None on success."""
    username = (username or "").strip().lower()
    email = (email or "").strip().lower()
    display_name = (display_name or "").strip()
    if not USERNAME_RE.match(username):
        return "Username must be 3-30 characters: lowercase letters, numbers, dots, or underscores."
    if not EMAIL_RE.match(email):
        return "Please enter a valid email address."
    if not display_name:
        return "Please enter your name."
    if len(password or "") < 8:
        return "Password must be at least 8 characters."
    if password != password2:
        return "The two passwords do not match."
    try:
        repo.create_student(username, email, display_name, stauth.Hasher.hash(password),
                            class_year, interest_ids, student_status, school_id, program_id)
    except pymysql.err.IntegrityError:
        return "That username or email is already registered."
    return None
