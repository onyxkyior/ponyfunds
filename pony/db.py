"""Small helpers around PyMySQL. Every query uses %s placeholders (parameterized SQL).

Speed (Dec 2026): the hosted database is far away (Azure, Denmark), so each new connection costs
about half a second and each query about a tenth. Two things keep pages fast:

* Connections are kept open and reused (a small pool) instead of opening one per query.
* Read-only queries (SELECT/WITH) are remembered in memory. Any write through this module
  (INSERT, UPDATE, DELETE, ...) clears the memory at once, so nobody ever sees stale data after an
  edit. Remembered results older than CACHE_SECONDS are still shown instantly while a fresh copy
  loads in the background.
"""
import copy
import os
import queue
import threading
import time
from contextlib import contextmanager

import pymysql
from pymysql.cursors import DictCursor

from . import config

READ_WORDS = ("SELECT", "WITH", "SHOW", "SET", "EXPLAIN", "DESCRIBE", "START", "COMMIT", "ROLLBACK", "CHECKSUM")
CACHE_SECONDS = int(os.environ.get("PONY_CACHE_SECONDS", "900"))
CACHE_MAX_ENTRIES = 800
POOL_SIZE = 6
PING_AFTER_IDLE_SECONDS = 30
CACHE_ON = os.environ.get("PONY_NO_CACHE", "") != "1"


class _TrackingCursor(DictCursor):
    """A normal dict cursor that notes when a statement changes data."""

    def execute(self, query, args=None):
        word = query.lstrip().split(None, 1)[0].upper() if query.strip() else ""
        if word not in READ_WORDS or "FOR UPDATE" in query.upper():
            self.connection._pony_wrote = True
        return super().execute(query, args)


def connect(**overrides):
    """overrides can swap in another login (user, password), for example the read-only one."""
    cursorclass = overrides.pop("cursorclass", DictCursor)
    s = {**config.mysql_settings(), **overrides}
    if not s["user"]:
        raise RuntimeError("MySQL is not configured. Copy .streamlit/secrets.toml.example "
                           "to .streamlit/secrets.toml and fill in the [mysql] section.")
    kwargs = dict(host=s["host"], port=s["port"], user=s["user"], password=s["password"],
                  database=s["database"], charset="utf8mb4", cursorclass=cursorclass,
                  autocommit=False, connect_timeout=10)
    if s["ssl"]:
        kwargs["ssl"] = {"ssl": {}}
    return pymysql.connect(**kwargs)


# ---------------------------------------------------------------------------
# Connection pool (main login only)
# ---------------------------------------------------------------------------
_pool = queue.LifoQueue()
_settings_seen = None


def _borrow():
    global _settings_seen
    settings = config.mysql_settings()
    if settings != _settings_seen:          # settings changed (tests, reconfiguration): start fresh
        _drain()
        _settings_seen = settings
    while True:
        try:
            conn, last_used = _pool.get_nowait()
        except queue.Empty:
            conn = connect(cursorclass=_TrackingCursor)
            break
        try:
            if time.monotonic() - last_used > PING_AFTER_IDLE_SECONDS:
                conn.ping(reconnect=True)
            break
        except Exception:
            _close_quietly(conn)
    conn._pony_wrote = False
    return conn


def _give_back(conn):
    if _pool.qsize() < POOL_SIZE:
        _pool.put((conn, time.monotonic()))
    else:
        _close_quietly(conn)


def _close_quietly(conn):
    try:
        conn.close()
    except Exception:
        pass


def _drain():
    while True:
        try:
            conn, _ = _pool.get_nowait()
        except queue.Empty:
            return
        _close_quietly(conn)


@contextmanager
def transaction():
    """Borrows a connection, commits if the block succeeds, rolls back if it fails.

    If the block changed any data, the remembered query results are cleared."""
    conn = _borrow()
    healthy = True
    try:
        yield conn
        conn.commit()
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            healthy = False
        if isinstance(e, (pymysql.err.OperationalError, pymysql.err.InterfaceError)):
            healthy = False
        raise
    finally:
        if getattr(conn, "_pony_wrote", False):
            invalidate()
        if healthy and conn.open:
            _give_back(conn)
        else:
            _close_quietly(conn)


# ---------------------------------------------------------------------------
# Remembered read-only results
# ---------------------------------------------------------------------------
_cache = {}                 # key -> (generation, saved_at, rows)
_cache_lock = threading.Lock()
_refreshing = set()
_generation = 0
stats = {"hits": 0, "misses": 0, "stale": 0}


def invalidate():
    """Forget every remembered result (called after any write)."""
    global _generation
    with _cache_lock:
        _generation += 1
        _cache.clear()


# Changes made outside this app (for example an import script run from a laptop) are noticed by a
# cheap background check of the catalog's "fingerprint" at most once a minute.
FINGERPRINT_SECONDS = 60
_fp = {"value": None, "checked": 0.0, "running": False}


def _fingerprint_now():
    with transaction() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS n, MAX(updated_at) AS m FROM scholarships")
        a = cur.fetchone()
        try:
            cur.execute("CHECKSUM TABLE listing_details")
            b = cur.fetchone()
        except Exception:
            b = None
        return (a["n"], str(a["m"]), str(b))


def _check_fingerprint():
    try:
        value = _fingerprint_now()
        if _fp["value"] is not None and value != _fp["value"]:
            invalidate()
        _fp["value"] = value
    except Exception:
        pass
    finally:
        _fp["running"] = False


def _maybe_check_outside_changes(now):
    if now - _fp["checked"] < FINGERPRINT_SECONDS or _fp["running"]:
        return
    _fp.update(checked=now, running=True)
    threading.Thread(target=_check_fingerprint, daemon=True).start()


def cached(key, compute):
    """Returns compute() and remembers it under key until data changes.

    Old (but still valid) results come back instantly while a fresh copy loads in the background."""
    if not CACHE_ON:
        return compute()
    now = time.monotonic()
    _maybe_check_outside_changes(now)
    with _cache_lock:
        hit = _cache.get(key)
        gen = _generation
        if hit and hit[0] == gen:
            stats["hits"] += 1
            if now - hit[1] > CACHE_SECONDS and key not in _refreshing:
                stats["stale"] += 1
                _refreshing.add(key)
                threading.Thread(target=_refresh, args=(key, compute), daemon=True).start()
            return copy.deepcopy(hit[2])
        stats["misses"] += 1
    value = compute()
    _store(key, gen, value)
    return copy.deepcopy(value)


def _store(key, gen, value):
    with _cache_lock:
        if gen != _generation:          # a write happened while we were reading: don't keep it
            return
        if len(_cache) >= CACHE_MAX_ENTRIES:
            oldest = min(_cache, key=lambda k: _cache[k][1])
            _cache.pop(oldest, None)
        _cache[key] = (gen, time.monotonic(), value)


def _refresh(key, compute):
    try:
        with _cache_lock:
            gen = _generation
        _store(key, gen, compute())
    except Exception:
        pass
    finally:
        with _cache_lock:
            _refreshing.discard(key)


def _is_read(sql):
    head = sql.lstrip().split(None, 1)[0].upper() if sql.strip() else ""
    return head in ("SELECT", "WITH") and "FOR UPDATE" not in sql.upper()


def _fetch_all_uncached(sql, params=None):
    with transaction() as conn, conn.cursor() as cur:
        cur.execute(sql, params or ())
        return list(cur.fetchall())


def fetch_all(sql, params=None):
    if not _is_read(sql):
        return _fetch_all_uncached(sql, params)
    key = ("sql", sql, tuple(params) if isinstance(params, (list, tuple)) else repr(params))
    return cached(key, lambda: _fetch_all_uncached(sql, params))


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
    invalidate()
    from . import history
    history.forget()
    return skipped
