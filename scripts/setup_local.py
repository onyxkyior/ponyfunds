"""One-time setup on your own computer (Windows or Mac). Run by setup_windows.bat / setup_mac.command.

What it does, in order:
  1. connects to MySQL with the password you chose when you installed MySQL
  2. creates the "ponyfunds" database and a separate login just for the app
  3. writes .streamlit/secrets.toml (the app's private settings file)
  4. creates the tables, the change-log triggers, and the saved view
  5. loads the 39 researched opportunities for current SMU students (data/pony_funds_smu_seed.csv,
     converted to data/seed_import.csv + data/seed_details.csv) and the demo student accounts. Set PONY_DATASET=classic for the older
     fictional sample catalog + data/smu_official_scholarships.csv
  6. creates the admin logins jessica and raissa, and the student login maya

Run it again any time to start fresh. Options for scripted use (tests):
  --yes                 do not ask questions; use defaults and environment variables
  PONY_ROOT_PASSWORD    MySQL root password (else you are asked)
  PONY_DEMO_PASSWORD    password for jessica, raissa and maya (default: see SETUP.md)
"""
import argparse
import getpass
import os
import secrets
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    raise SystemExit("Pony Funds needs Python 3.11 or newer. You have " + sys.version.split()[0] +
                     ". See SETUP.md, step 1.")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pymysql  # noqa: E402

DEFAULT_DEMO_PASSWORD = "PonyFunds-Demo-2026"   # local demo only; written down in SETUP.md
ADMINS = [("jessica", "Jessica", "jessica@example.edu"), ("raissa", "Raissa", "raissa@example.edu")]
# Same columns as sql/sql_chat_readonly_user.sql: everything public about a listing (not who created it).
READER_COLUMNS = ("scholarship_id, title, provider, funding_type, description, award_amount, deadline, "
                  "student_status, consideration_method, admission_trigger, nominator, info_url, "
                  "application_url, eligibility_status, admin_school_id, is_sample, created_at, updated_at")
SECRETS = Path(os.environ.get("PONY_SETUP_SECRETS_OUT") or ROOT / ".streamlit" / "secrets.toml")  # tests write elsewhere


def say(text=""):
    print(text, flush=True)


def ask(prompt, default, quiet):
    if quiet:
        return default
    got = input(f"{prompt} [{default}]: ").strip()
    return got or default


def read_existing_secrets():
    if not SECRETS.exists():
        return {}
    import tomllib
    try:
        with open(SECRETS, "rb") as f:
            return tomllib.load(f)
    except Exception:
        return {}


def toml_str(v):
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


def write_secrets(host, port, db_name, app_user, app_password, cookie_key, api_key, model):
    SECRETS.parent.mkdir(exist_ok=True)
    SECRETS.write_text(f"""# Pony Funds private settings. Written by scripts/setup_local.py. Never share or upload this file.

[mysql]
host = {toml_str(host)}
port = {int(port)}
user = {toml_str(app_user)}
password = {toml_str(app_password)}
database = {toml_str(db_name)}
ssl = "false"

[auth]
cookie_name = "ponyfunds_auth"
cookie_key = {toml_str(cookie_key)}

[llm]
# Turns on both AI features (Scholarship Assistant and Ask the Catalog).
# Paste your free Gemini API key (aistudio.google.com) between the quotes, save, and restart the app.
gemini_api_key = {toml_str(api_key)}
model = {toml_str(model)}

[sql_chat]
# Optional read-only login for Ask the Catalog. Filled in by the setup script.
user = {toml_str(app_user + "_ro")}
password = {toml_str(app_password)}
""", encoding="utf-8")


def connect_root(host, port, user, password, database=None):
    return pymysql.connect(host=host, port=int(port), user=user, password=password, database=database,
                           charset="utf8mb4", autocommit=True, connect_timeout=10)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--yes", action="store_true")
    p.add_argument("--host", default=os.environ.get("PONY_DB_HOST", "localhost"))
    p.add_argument("--port", default=os.environ.get("PONY_DB_PORT", "3306"))
    p.add_argument("--root-user", default=os.environ.get("PONY_ROOT_USER", "root"))
    p.add_argument("--database", default=os.environ.get("PONY_DB_NAME", "ponyfunds"))
    a = p.parse_args()
    quiet = a.yes

    say("=" * 64)
    say(" Pony Funds setup")
    say("=" * 64)
    say("This creates the Pony Funds database on this computer and fills it with sample data.")
    say("")

    # ---- 1. reach MySQL as root ------------------------------------------------
    host = ask("MySQL server address", a.host, quiet)
    port = ask("MySQL port", a.port, quiet)
    root_user = ask("MySQL admin user name", a.root_user, quiet)
    root_pw = os.environ.get("PONY_ROOT_PASSWORD")
    if root_pw is None:
        root_pw = "" if quiet else getpass.getpass(
            f"MySQL password for '{root_user}' (the one you chose when you installed MySQL; typing stays hidden): ")
    try:
        conn = connect_root(host, port, root_user, root_pw)
    except pymysql.err.OperationalError as e:
        code = e.args[0] if e.args else None
        say("")
        if code == 1045:
            say("MySQL said the password is wrong. Run the setup again and type the MySQL root password.")
            say("Forgot it? See 'If something goes wrong' in SETUP.md.")
        else:
            say(f"Could not reach MySQL at {host}:{port}.")
            say("Is MySQL installed and running? Windows: open the Services app and start 'MySQL84' or 'MySQL80'.")
            say("Mac: run  brew services start mysql  (or start it in System Settings > MySQL).")
            say("Full steps: SETUP.md, step 2.")
        say(f"(Technical detail: {e})")
        raise SystemExit(1)
    with conn.cursor() as cur:
        cur.execute("SELECT VERSION()")
        version = cur.fetchone()[0]
    say(f"Connected to MySQL {version}.")

    # ---- 2. database + app logins ----------------------------------------------
    db_name = a.database
    with conn.cursor() as cur:
        cur.execute("SHOW DATABASES LIKE %s", (db_name,))
        exists = cur.fetchone() is not None
    if exists and not quiet:
        say(f"\nA database named '{db_name}' already exists. Setup will ERASE it and start fresh.")
        if input("Type YES to continue: ").strip() != "YES":
            raise SystemExit("Cancelled. Nothing was changed.")
    old = read_existing_secrets()
    app_user = os.environ.get("PONY_APP_USER", "ponyfunds_app")   # tests use their own login
    app_pw = secrets.token_urlsafe(18)
    with conn.cursor() as cur:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        for h in ("localhost", "127.0.0.1", "::1"):
            for user, grant in ((app_user, "ALL PRIVILEGES"), (app_user + "_ro", None)):
                cur.execute(f"CREATE USER IF NOT EXISTS '{user}'@'{h}' IDENTIFIED BY %s", (app_pw,))
                cur.execute(f"ALTER USER '{user}'@'{h}' IDENTIFIED BY %s", (app_pw,))
                if grant:
                    cur.execute(f"GRANT {grant} ON `{db_name}`.* TO '{user}'@'{h}'")
    say(f"Database '{db_name}' and the app's own login are ready.")

    # ---- 3. secrets.toml ---------------------------------------------------------
    llm = old.get("llm", {})
    api_key = llm.get("gemini_api_key", "") or os.environ.get("GEMINI_API_KEY", "")
    if not api_key and not quiet:
        say("\nOptional: paste a free Gemini API key (aistudio.google.com) to turn on the two AI features.")
        say("No key yet? Just press Enter. You can add it later (SETUP.md, 'Turn on the two AI features').")
        api_key = getpass.getpass("Gemini API key (hidden, Enter to skip): ").strip()
    cookie_key = old.get("auth", {}).get("cookie_key") or secrets.token_hex(32)
    write_secrets(host, port, db_name, app_user, app_pw, cookie_key, api_key,
                  llm.get("model", "gemini-flash-latest") if str(llm.get("model", "")).startswith("gemini") else "gemini-flash-latest")
    os.environ["PONYFUNDS_SECRETS"] = str(SECRETS)   # the steps below use the app's own login
    say("Saved the app settings in .streamlit/secrets.toml.")

    # ---- 4. tables, triggers, view -----------------------------------------------
    from pony import db, demo_data
    from pony.importer import format_report as importer_report
    root_login = {"user": root_user, "password": root_pw}
    for f in ("schema.sql", "reference_data.sql", "insights.sql"):
        db.run_sql_file(ROOT / "sql" / f, **root_login)
    from pony import academic
    academic.ensure_loaded()   # shared SMU program catalog (sql/academic_catalog.sql)
    with conn.cursor() as cur:   # read-only login for Ask the Catalog: public catalog tables only
        for h in ("localhost", "127.0.0.1", "::1"):
            cur.execute(f"GRANT SELECT ({READER_COLUMNS}) ON `{db_name}`.`scholarships` TO '{app_user}_ro'@'{h}'")
            for t in ("scholarship_levels", "scholarship_schools", "scholarship_programs", "listing_details",
                      "listing_citizenship",
                      "award_criteria", "scholarship_interests", "funding_types", "class_levels", "interests",
                      "schools", "programs"):
                cur.execute(f"GRANT SELECT ON `{db_name}`.`{t}` TO '{app_user}_ro'@'{h}'")
    conn.close()
    say("Created the tables, the change-log triggers, and the saved view.")

    # ---- 5 + 6. sample data and logins --------------------------------------------
    import streamlit_authenticator as stauth
    demo_pw = os.environ.get("PONY_DEMO_PASSWORD") or DEFAULT_DEMO_PASSWORD
    hashed = stauth.Hasher.hash(demo_pw)
    import logging
    for name in list(logging.root.manager.loggerDict):   # hide Streamlit's "no runtime" notes
        if name.startswith("streamlit"):
            logging.getLogger(name).setLevel(logging.ERROR)
    loaded = demo_data.load_demo_catalog()
    if loaded["problems"]:
        say("Note: the listings file has problems:")
        say(loaded["problems"])
    with db.transaction() as c, c.cursor() as cur:
        for username, name, email in ADMINS:
            cur.execute("""INSERT INTO users (username, email, display_name, password_hash, role)
                           VALUES (%s, %s, %s, %s, 'admin')""", (username, email, name, hashed))
    students, saves = demo_data.seed_students(hashed)
    with db.transaction() as c, c.cursor() as cur:
        cur.execute("DELETE FROM listing_changes")
    if loaded["dataset"] == "verified":
        say(f"Loaded {loaded['real']} verified real opportunities for current SMU students "
            f"({loaded['details']} with verified details), {students} demo students and {saves} saved awards.")
    else:
        say(f"Loaded {loaded['real']} real SMU listings, {loaded['sample']} sample listings, "
            f"{students} demo students and {saves} saved awards.")

    say("")
    say("=" * 64)
    say(" All set!")
    say("=" * 64)
    say(" Start the app:  double-click  start_windows.bat  (Windows)")
    say("                 or            start_mac.command  (Mac)")
    say(" It opens at http://localhost:8501")
    say("")
    say(" Admin logins:   jessica  and  raissa")
    say(" Student login:  maya")
    say(" Password (all three): " + ("the one in PONY_DEMO_PASSWORD" if os.environ.get("PONY_DEMO_PASSWORD")
                                    else DEFAULT_DEMO_PASSWORD))
    say(" AI features:    " + ("ON (API key saved)" if api_key else "off until you add an API key (SETUP.md, 'Turn on the two AI features')"))
    say("=" * 64)


if __name__ == "__main__":
    main()
