"""Loads the most-used query results into memory right after the app starts, in the background,
so the first visitor (for example the professor during the demo) does not wait on the database.
Every step is optional: if one fails, the page simply loads it when visited."""
import threading
import time

_started = False
_lock = threading.Lock()
status = {"done": False, "seconds": None, "steps": 0, "failed": 0}


def _steps():
    from . import assistant, insights, repo, sql_chat
    yield lambda: assistant.get_index()
    yield lambda: repo.schools()
    yield lambda: repo.interests()
    yield lambda: repo.funding_types()
    yield lambda: insights.run(insights.q.INSIGHTS_SUMMARY, "All students")
    yield lambda: repo.search_catalog(due_within_days=30)
    yield lambda: repo.search_catalog(app_statuses=repo.ACCEPTING_NOW)
    yield lambda: repo.search_catalog(levels=repo.filter_levels(None))
    for year in ("Graduate", "Senior", "Junior", "Sophomore", "Freshman"):
        yield lambda y=year: repo.search_catalog(levels=repo.filter_levels(y))
    for group in insights.GROUPS:
        yield lambda g=group: insights.load(g)
        for days in (7, 30):
            yield lambda g=group, d=days: insights.deadline_window(g, d)
    for plan in list(sql_chat.DEMO_PLANS.values()):
        yield lambda p=plan: sql_chat.run_readonly(sql_chat.check_sql(p["sql"]))


def _run():
    t0 = time.monotonic()
    try:
        for step in _steps():
            status["steps"] += 1
            try:
                step()
            except Exception:
                status["failed"] += 1
    except Exception:
        status["failed"] += 1
    status.update(done=True, seconds=round(time.monotonic() - t0, 1))


def start():
    """Starts the warm-up once per server process."""
    global _started
    with _lock:
        if _started:
            return
        _started = True
    threading.Thread(target=_run, name="pony-warmup", daemon=True).start()
