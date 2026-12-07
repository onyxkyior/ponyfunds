"""Backup for the five history triggers in sql/insights.sql.

Normally MySQL itself writes the change log (listing_changes) and the application history
(application_status_history) with triggers. Some hosted MySQL services do not let an ordinary
account create triggers (MySQL error 1419: "You do not have the SUPER privilege and binary
logging is enabled"). On those hosts setup skips the triggers, and the app writes exactly the
same rows itself, using the functions below, inside the same transaction as the change.

When the triggers exist, every function here does nothing, so nothing is ever logged twice.
"""
_cache = {}
TRIGGERS = ("trg_listing_added", "trg_listing_edited", "trg_listing_deleted",
            "trg_saved_added", "trg_saved_status_changed")
LISTING_COLUMNS = "scholarship_id, title, award_amount, deadline, funding_type, consideration_method, eligibility_status"


def triggers_on(cur):
    """True when the database has all five history triggers. Checked once per database."""
    cur.execute("SELECT DATABASE() AS d")
    name = cur.fetchone()["d"]
    if name not in _cache:
        cur.execute("""SELECT COUNT(*) AS n FROM information_schema.triggers
                        WHERE trigger_schema = DATABASE() AND trigger_name IN (%s, %s, %s, %s, %s)""", TRIGGERS)
        _cache[name] = cur.fetchone()["n"] == len(TRIGGERS)
    return _cache[name]


def forget():
    """Call after (re)creating the tables, so the next check looks again."""
    _cache.clear()


def _money(v):
    return "not published" if v is None else f"${float(v):,.0f}"


def _log(cur, sid, title, action, details):
    cur.execute("""INSERT INTO listing_changes (scholarship_id, title, action, details, changed_by)
                   VALUES (%s, %s, %s, %s, @pony_actor)""", (sid, title, action, details))


def listing_snapshot(cur, sid):
    if triggers_on(cur):
        return None
    cur.execute(f"SELECT {LISTING_COLUMNS} FROM scholarships WHERE scholarship_id = %s", (sid,))
    return cur.fetchone()


def listing_added(cur, sid):
    row = listing_snapshot(cur, sid)
    if row:
        parts = [row["funding_type"],
                 "amount not published" if row["award_amount"] is None else _money(row["award_amount"]),
                 "deadline not published" if row["deadline"] is None else f"due {row['deadline']}"]
        _log(cur, sid, row["title"], "Added", ", ".join(parts))


def listing_edited(cur, old):
    """old = listing_snapshot() taken before the UPDATE."""
    if not old:
        return
    new = listing_snapshot(cur, old["scholarship_id"])
    if not new:
        return
    changes = []
    if old["title"] != new["title"]:
        changes.append(f'title was "{old["title"]}"')
    if old["award_amount"] != new["award_amount"]:
        changes.append(f"amount {_money(old['award_amount'])} -> {_money(new['award_amount'])}")
    if old["deadline"] != new["deadline"]:
        changes.append(f"deadline {old['deadline'] or 'not published'} -> {new['deadline'] or 'not published'}")
    for col, label in (("funding_type", "type"), ("consideration_method", "how considered"),
                       ("eligibility_status", "status")):
        if old[col] != new[col]:
            changes.append(f"{label} {old[col]} -> {new[col]}")
    _log(cur, new["scholarship_id"], new["title"], "Edited", "; ".join(changes) or "other details saved")


def listing_deleted(cur, old):
    if old:
        _log(cur, old["scholarship_id"], old["title"], "Deleted", "listing and its student saves removed")


def saved_statuses(cur, where_sql, params):
    """{saved_id: status} for the rows an UPDATE is about to touch (only when triggers are off)."""
    if triggers_on(cur):
        return None
    cur.execute(f"SELECT saved_id, status FROM saved_scholarships WHERE {where_sql}", params)
    return {r["saved_id"]: r["status"] for r in cur.fetchall()}


def saved_added(cur, saved_id, status):
    if not triggers_on(cur):
        cur.execute("""INSERT INTO application_status_history (saved_id, old_status, new_status)
                       VALUES (%s, NULL, %s)""", (saved_id, status))


def saved_changed(cur, before):
    """before = saved_statuses() taken before the UPDATE; logs each row whose status really changed."""
    if not before:
        return
    ids = list(before)
    cur.execute(f"SELECT saved_id, status FROM saved_scholarships WHERE saved_id IN ({', '.join(['%s'] * len(ids))})", ids)
    for r in cur.fetchall():
        if r["status"] != before[r["saved_id"]]:
            cur.execute("""INSERT INTO application_status_history (saved_id, old_status, new_status)
                           VALUES (%s, %s, %s)""", (r["saved_id"], before[r["saved_id"]], r["status"]))


def triggers_active():
    """For the screens: True when MySQL's own triggers record the history on this database."""
    from . import db
    with db.transaction() as conn, conn.cursor() as cur:
        return triggers_on(cur)
