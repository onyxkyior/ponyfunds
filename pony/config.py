"""Reads settings from .streamlit/secrets.toml, with environment variables as a fallback.

Nothing secret is stored in source code. See .streamlit/secrets.toml.example.
"""
import os

try:
    import streamlit as st
except ImportError:  # scripts can run without Streamlit
    st = None


def _secrets_section(name):
    if st is None:
        return {}
    try:
        return dict(st.secrets.get(name, {}))
    except Exception:
        return {}


def _load_toml_file():
    """Used by command-line scripts, which do not have st.secrets."""
    path = os.environ.get("PONYFUNDS_SECRETS",
                          os.path.join(os.path.dirname(__file__), "..", ".streamlit", "secrets.toml"))
    if not os.path.exists(path):
        return {}
    import tomllib
    with open(path, "rb") as f:
        return tomllib.load(f)


def get(section, key, env_name=None, default=None):
    # PONYFUNDS_SECRETS points scripts and tests at a specific secrets file.
    # When it is set, it wins over Streamlit's own secrets (so a test can never
    # touch the real database by accident).
    if os.environ.get("PONYFUNDS_SECRETS"):
        value = _load_toml_file().get(section, {}).get(key)
        if value in (None, "") and env_name:
            value = os.environ.get(env_name)
        return default if value in (None, "") else value
    value = _secrets_section(section).get(key)
    if value in (None, ""):
        value = _load_toml_file().get(section, {}).get(key)
    if value in (None, "") and env_name:
        value = os.environ.get(env_name)
    return default if value in (None, "") else value


def mysql_settings():
    return {
        "host": get("mysql", "host", "PONY_DB_HOST", "localhost"),
        "port": int(get("mysql", "port", "PONY_DB_PORT", 3306)),
        "user": get("mysql", "user", "PONY_DB_USER"),
        "password": get("mysql", "password", "PONY_DB_PASSWORD", ""),
        "database": get("mysql", "database", "PONY_DB_NAME", "ponyfunds"),
        "ssl": str(get("mysql", "ssl", "PONY_DB_SSL", "false")).lower() == "true",
    }


def auth_settings():
    return {
        "cookie_name": get("auth", "cookie_name", "PONY_COOKIE_NAME", "ponyfunds_auth"),
        "cookie_key": get("auth", "cookie_key", "PONY_COOKIE_KEY"),
    }


def llm_settings():
    return {
        "api_key": get("llm", "anthropic_api_key", "ANTHROPIC_API_KEY"),
        "model": get("llm", "model", "PONY_LLM_MODEL", "claude-opus-5-5"),
    }


def sql_chat_login():
    """Optional separate database login for Ask the Catalog (SQL-chat).

    If [sql_chat] user and password are set in secrets.toml, Ask the Catalog connects as that
    login, which should only be allowed to read the public catalog tables
    (see sql/sql_chat_readonly_user.sql). If not, it uses the main [mysql] login; the query is
    still checked first and still runs in a read-only transaction.
    """
    user = get("sql_chat", "user", "PONY_SQLCHAT_DB_USER")
    if not user:
        return {}
    return {"user": user, "password": get("sql_chat", "password", "PONY_SQLCHAT_DB_PASSWORD", "")}


def demo_dataset():
    """Which catalog the setup script, first-run setup, and Reset demo data load.

    "verified" (default): only the verified real opportunities for current SMU students
                          (data/pony_funds_smu_seed.csv, the team's 39 researched opportunities). No fictional listings.
    "classic":            the earlier mix: 49 fictional sample listings + data/smu_official_scholarships.csv.
    Set [demo] dataset = "classic" in secrets.toml (or PONY_DATASET=classic) to go back.
    """
    value = str(get("demo", "dataset", "PONY_DATASET", "verified")).strip().lower()
    return "classic" if value == "classic" else "verified"

