"""Small helpers around PyMySQL. Every query uses %s placeholders (parameterized SQL)."""
from contextlib import contextmanager

import pymysql
from pymysql.cursors import DictCursor

from . import config


def connect(**overrides):
    """overrides can swap in another login (user, password), for example the read-only one."""
    s = {**config.mysql_settings(), **overrides}
    if not s["user"]:
        raise RuntimeError("MySQL is not configured. Copy .streamlit/secrets.toml.example "
                           "to .streamlit/secrets.toml and fill in the [mysql] section.")
    kwargs = dict(host=s["host"], port=s["port"], user=s["user"], password=s["password"],
                  database=s["database"], charset="utf8mb4", cursorclass=DictCursor,
                  autocommit=False, connect_timeout=10)
    if s["ssl"]:
        kwargs["ssl"] = {"ssl": {}}
    return pymysql.connect(**kwargs)


@contextmanager
def transaction():
    """Opens a connection, commits if the block succeeds, rolls back if it fails."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def fetch_all(sql, params=None):
    with transaction() as conn, conn.cursor() as cur:
        cur.execute(sql, params or ())
        return list(cur.fetchall())


def fetch_one(sql, params=None):
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def sql_statements(text):
    """Splits a .sql file into statements (each ends with ';' at the end of a line)."""
    return [s.strip() for s in text.split(";\n") if s.strip() and not all(
        line.strip().startswith("--") or not line.strip() for line in s.splitlines())]


TRIGGER_NOT_ALLOWED = (1419, 1227, 1142)   # hosts that don't let ordinary accounts create triggers


def run_sql_file(path, skip_blocked_triggers=False, **overrides):
    """Runs every statement in a .sql file in one go. overrides can swap in another login (for example root).

    With skip_blocked_triggers=True, a CREATE TRIGGER the host refuses is skipped instead of
    stopping everything (the app then writes the same history itself, see pony/history.py).
    Returns the number of triggers skipped."""
    with open(path, encoding="utf-8") as f:
        statements = sql_statements(f.read().replace("\r\n", "\n"))
    skipped = 0
    conn = connect(**overrides)
    try:
        with conn.cursor() as cur:
            for stmt in statements:
                try:
                    cur.execute(stmt)
                except pymysql.err.MySQLError as e:
                    blocked = e.args and e.args[0] in TRIGGER_NOT_ALLOWED
                    if not (skip_blocked_triggers and blocked and "CREATE TRIGGER" in stmt.upper()):
                        raise
                    skipped += 1
        conn.commit()
    finally:
        conn.close()
    from . import history
    history.forget()
    return skipped
