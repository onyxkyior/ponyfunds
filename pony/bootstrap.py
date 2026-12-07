"""First-run setup for a hosted copy of Pony Funds (for example Streamlit Community Cloud).

On a website there is no terminal to run scripts/setup_local.py, so the app sets up an EMPTY
database by itself the first time it starts: tables, triggers, the view, the sample and real
listings, the demo students, and the admin logins.

Safety rules:
  * It only runs when [setup] auto_setup = true is in the app's secrets.
  * It only runs on an empty database (no listings and no accounts). It never erases data.
  * The admin password must come from the secrets ([setup] demo_password); a public website
    must not use the password printed in SETUP.md.
  * A MySQL lock stops two visitors from running it at the same time.
"""
from pathlib import Path

from . import config, db

ROOT = Path(__file__).resolve().parent.parent
ADMINS = [("jessica", "Jessica", "jessica@example.edu"), ("raissa", "Raissa", "raissa@example.edu")]
PUBLISHED_PASSWORD = "PonyFunds-Demo-2026"


def enabled():
    return str(config.get("setup", "auto_setup", "PONY_AUTO_SETUP", "false")).lower() == "true"


def _is_empty(cur):
    cur.execute("SELECT table_name AS t FROM information_schema.tables WHERE table_schema = DATABASE()")
    tables = {r["t"].lower() for r in cur.fetchall()}
    for t in ("scholarships", "users"):
        if t in tables:
            cur.execute(f"SELECT COUNT(*) AS n FROM `{t}`")
            if cur.fetchone()["n"]:
                return False
    return True


def ensure_database():
    """Returns None when nothing was needed, or a short report after a first-run setup.
    Raises RuntimeError with a plain-language message when setup can't run safely."""
    if not enabled():
        return None
    try:
        conn = db.connect()
    except Exception as e:
        if not (getattr(e, "args", None) and e.args[0] == 1049):   # 1049 = the database doesn't exist yet
            raise
        name = config.mysql_settings()["database"]
        server = db.connect(database=None)
        try:
            with server.cursor() as cur:
                cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        finally:
            server.close()
        conn = db.connect()
    conn.autocommit(True)   # hold no table locks while the setup below rebuilds tables
    try:
        with conn.cursor() as cur:
            if not _is_empty(cur):
                return None
            cur.execute("SELECT GET_LOCK('ponyfunds_first_run', 120) AS ok")
            if not cur.fetchone()["ok"]:
                raise RuntimeError("Another visitor is setting up the database. Refresh in a minute.")
            try:
                if not _is_empty(cur):          # someone finished while we waited
                    return None
                return _first_run()
            finally:
                cur.execute("SELECT RELEASE_LOCK('ponyfunds_first_run')")
    finally:
        conn.close()


def _first_run():
    password = config.get("setup", "demo_password", "PONY_DEMO_PASSWORD")
    if not password or password == PUBLISHED_PASSWORD or len(password) < 10:
        raise RuntimeError("Set [setup] demo_password in the app's secrets to a new password of 10 or more "
                           "characters (not the one printed in SETUP.md), then reboot the app.")
    import logging
    import streamlit_authenticator as stauth
    from . import demo_data
    for name in list(logging.root.manager.loggerDict):
        if name.startswith("streamlit"):
            logging.getLogger(name).setLevel(logging.ERROR)
    skipped = 0
    for f in ("schema.sql", "reference_data.sql", "insights.sql"):
        skipped += db.run_sql_file(ROOT / "sql" / f, skip_blocked_triggers=True)
    from . import academic
    academic.ensure_loaded()   # shared SMU program catalog
    hashed = stauth.Hasher.hash(password)
    loaded = demo_data.load_demo_catalog()
    with db.transaction() as c, c.cursor() as cur:
        for username, name, email in ADMINS:
            cur.execute("""INSERT INTO users (username, email, display_name, password_hash, role)
                           VALUES (%s, %s, %s, %s, 'admin')""", (username, email, name, hashed))
    students, saves = demo_data.seed_students(hashed)
    with db.transaction() as c, c.cursor() as cur:
        cur.execute("DELETE FROM listing_changes")
    return {"sample": loaded["sample"], "real": loaded["real"], "dataset": loaded["dataset"],
            "students": students, "saves": saves,
            "triggers": "skipped (the app writes the history itself)" if skipped else "created"}
