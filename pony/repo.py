"""Data access for Pony Funds. The Streamlit screens call these functions.

Security rules enforced here (on the server, not in the browser):
  * Student functions always filter by the signed-in student's user_id.
  * Admin functions re-check the caller's role in MySQL before every read or write.
"""
import pymysql

from . import db, history
from . import sql_templates as q

UNDERGRAD_LEVELS = ["Freshman", "Sophomore", "Junior", "Senior"]
# Cycle status as recorded in the research sheet (listing_details.cycle_status).
APP_STATUSES = ["open", "upcoming", "closed", "recurring_unconfirmed", "unknown"]
APP_STATUS_LABELS = {"open": "Accepting applications", "upcoming": "Upcoming (not open yet)",
                     "closed": "Closed for this cycle", "recurring_unconfirmed": "Recurs, current cycle unconfirmed",
                     "unknown": "Cycle status unknown"}
ACCEPTING_NOW = ["open"]
GRAD_DEGREES = ["Masters", "Professional", "PhD"]
GRAD_LEVELS = ["Graduate"] + GRAD_DEGREES
METHODS = ["Separate application", "Automatic with admission", "Department nomination", "Unconfirmed"]
# Saved-record statuses that make sense for each way a student is considered.
# Application-tracking words (Applying / Applied) are used only for separate applications.
STATUS_BY_METHOD = {
    "Separate application": ["Saved", "Applying", "Applied"],
    "Automatic with admission": ["Saved", "Applied for admission"],
    "Department nomination": ["Saved", "Contacted department"],
    "Unconfirmed": ["Saved"],
}
SAVED_STATUSES = ["Saved", "Applying", "Applied", "Applied for admission", "Contacted department"]
SUGGESTION_STATUSES = ["New", "Reviewed", "Closed"]
STUDENT_STATUSES = ["Incoming", "Continuing"]
CRITERION_TYPES = ["Eligibility", "Selection", "Renewal"]


class NotAllowed(Exception):
    """Raised when someone tries to do something their account may not do."""


class AlreadySaved(Exception):
    pass


def filter_levels(class_year, degree="Any"):
    """Turns the public filter choice into level codes.

    Graduate narrowed to one degree type still includes listings open to any graduate student.
    A stored student level (Masters / Professional / PhD) can be passed directly too.
    """
    if not class_year or class_year == "All":
        return []
    if class_year in GRAD_DEGREES:
        degree, class_year = class_year, "Graduate"
    if class_year == "Graduate":
        if degree in GRAD_DEGREES:
            return ["Graduate", degree]
        return list(GRAD_LEVELS)
    return [class_year]


def attach_criteria(rows):
    """Adds r["criteria"] = {"Eligibility": [...], "Selection": [...], "Renewal": [...]} to each row."""
    rows = list(rows)
    for r in rows:
        r["criteria"] = {t: [] for t in CRITERION_TYPES}
    if not rows:
        return rows
    by_id = {r["scholarship_id"]: r for r in rows}
    ids = list(by_id)
    for c in db.fetch_all(q.CRITERIA_FOR_LISTINGS.format(placeholders=q.placeholders(len(ids))), ids):
        by_id[c["scholarship_id"]]["criteria"][c["criterion_type"]].append(
            {"description": c["description"], "min_gpa": c["min_gpa"]})
    conds = listing_conditions()
    for r in rows:
        c = conds.get(r.get("source_key") or "")
        r["decisive_condition"] = c["decisive_condition"] if c else None
        r["condition_gate"] = int(c["condition_gate"]) if c else 0
        r["missing_fact"] = c["missing_fact"] if c else None
    cits = listing_citizenship()
    for r in rows:
        c = cits.get(r.get("source_key") or "")
        r["intl_access"] = c["intl_access"] if c else None
        r["citizenship_rule"] = c["citizenship_rule"] if c else None
        r["citizenship_evidence"] = c["evidence"] if c else None
        r["citizenship_source"] = c["source_url"] if c else None
        r["citizenship_note"] = c["note"] if c else None
        r["citizenship_checked_on"] = c["checked_on"] if c else None
    return rows


def listing_conditions():
    """source_key -> the one decisive condition shown under a listing's name (listing_conditions table)."""
    try:
        return {c["source_key"]: c for c in db.fetch_all(
            "SELECT source_key, decisive_condition, condition_gate, missing_fact FROM listing_conditions")}
    except Exception:       # table not created yet on an old database
        return {}


INTL_FOR, INTL_OPEN, INTL_NONE, INTL_US = ("For international applicants", "Open to all citizenships",
                                         "No citizenship rule listed", "U.S. status required")
INTL_ORDER = {INTL_FOR: 0, INTL_OPEN: 1, INTL_NONE: 2, None: 3, INTL_US: 4}


def intl_sorted(rows):
    """Keeps the order otherwise, but puts awards the official page opens to international students first."""
    return sorted(rows, key=lambda r: INTL_ORDER.get(r.get("intl_access"), 3))


def listing_citizenship():
    """source_key -> who can get the listing by citizenship or visa status (listing_citizenship table)."""
    try:
        return {c["source_key"]: c for c in db.fetch_all(
            "SELECT source_key, intl_access, citizenship_rule, evidence, source_url, note, checked_on "
            "FROM listing_citizenship")}
    except Exception:       # table not created yet on an old database
        return {}


def _ids(value):
    return [int(x) for x in (value or "").split(";") if x]


# ---------------------------------------------------------------------------
# Lookups
# ---------------------------------------------------------------------------
def funding_types():
    return [r["funding_type"] for r in db.fetch_all(q.FUNDING_TYPES)]


def class_levels():
    return db.fetch_all(q.CLASS_LEVELS)


def interests():
    return db.fetch_all(q.INTERESTS)


def schools():
    return db.fetch_all(q.SCHOOLS)


def programs():
    return db.fetch_all(q.PROGRAMS)


# ---------------------------------------------------------------------------
# Public catalog
# ---------------------------------------------------------------------------
def build_catalog_sql(levels=None, text="", types=None, include_past=False, school_id=None, program_id=None,
                      student_status=None, interests=None, methods=None, gpa=None, due_within_days=None,
                      app_statuses=None, tuition_only=False, include_not_funding=False):
    """The catalog search as (sql, params). Every filter is a parameterized condition."""
    sql, params = q.CATALOG_BASE, []
    if not include_not_funding:
        sql += q.CATALOG_FUNDING_ONLY_FILTER
    if levels:
        sql += q.CATALOG_LEVEL_FILTER.format(placeholders=q.placeholders(len(levels)))
        params += list(levels)
    if school_id:
        sql += q.CATALOG_SCHOOL_FILTER
        params.append(school_id)
    if program_id:
        sql += q.CATALOG_PROGRAM_FILTER
        params.append(program_id)
    if student_status in STUDENT_STATUSES:
        sql += q.CATALOG_STATUS_FILTER
        params.append(student_status)
    if interests:
        sql += q.CATALOG_INTEREST_FILTER.format(placeholders=q.placeholders(len(interests)))
        params += list(interests)
    if text and text.strip():
        like = f"%{text.strip()}%"
        sql += q.CATALOG_TEXT_FILTER
        params += [like, like, like]
    if types:
        sql += q.CATALOG_TYPE_FILTER.format(placeholders=q.placeholders(len(types)))
        params += list(types)
    if methods:
        sql += q.CATALOG_METHOD_FILTER.format(placeholders=q.placeholders(len(methods)))
        params += list(methods)
    if gpa is not None:
        sql += q.CATALOG_GPA_FILTER
        params.append(float(gpa))
    if due_within_days:
        sql += q.CATALOG_DUE_WITHIN_FILTER
        params.append(int(due_within_days))
    if app_statuses:
        sql += q.CATALOG_APP_STATUS_FILTER.format(placeholders=q.placeholders(len(app_statuses)))
        params += list(app_statuses)
    if tuition_only:
        sql += q.CATALOG_TUITION_FILTER
    if not include_past:
        sql += " AND " + q.OPEN_ONLY
    sql += q.CATALOG_ORDER
    return sql, params


def has_verified_details():
    """True when at least one listing has a verified details row (listing_details)."""
    try:
        return db.fetch_one(q.DETAILS_ANY) is not None
    except Exception:   # an older database without the table
        return False


def search_catalog(**filters):
    sql, params = build_catalog_sql(**filters)
    return attach_criteria(db.fetch_all(sql, params))


def get_listing(scholarship_id):
    row = db.fetch_one(q.LISTING_BY_ID, (scholarship_id,))
    return attach_criteria([row])[0] if row else None


# ---------------------------------------------------------------------------
# Suggestions (anyone may submit; only admins may read)
# ---------------------------------------------------------------------------
def create_suggestion(name, url, role=None, affiliation=None, notes=None, email=None):
    def clean(v):
        v = (v or "").strip()
        return v or None
    with db.transaction() as conn, conn.cursor() as cur:
        cur.execute(q.SUGGESTION_CREATE, (name.strip(), url.strip(), clean(role),
                                          clean(affiliation), clean(notes), clean(email)))
        return cur.lastrowid


def _require_admin(cur, actor_id):
    cur.execute(q.USER_ROLE, (actor_id,))
    row = cur.fetchone()
    if not row or row["role"] != "admin":
        raise NotAllowed("Admin access required.")
    # The change-log triggers (sql/insights.sql) record this admin as the person who made the change.
    cur.execute(q.SET_ACTOR, (actor_id,))


def admin_list_suggestions(actor_id):
    with db.transaction() as conn, conn.cursor() as cur:
        _require_admin(cur, actor_id)
        cur.execute(q.SUGGESTION_LIST)
        return list(cur.fetchall())


def admin_set_suggestion_status(actor_id, suggestion_id, status):
    if status not in SUGGESTION_STATUSES:
        raise ValueError("Unknown status")
    with db.transaction() as conn, conn.cursor() as cur:
        _require_admin(cur, actor_id)
        cur.execute(q.SUGGESTION_UPDATE_STATUS, (status, actor_id, suggestion_id))
        return cur.rowcount


def admin_delete_suggestion(actor_id, suggestion_id):
    with db.transaction() as conn, conn.cursor() as cur:
        _require_admin(cur, actor_id)
        cur.execute(q.SUGGESTION_DELETE, (suggestion_id,))
        return cur.rowcount


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
def users_for_auth():
    return db.fetch_all(q.USERS_FOR_AUTH)


def user_by_username(username):
    return db.fetch_one(q.USER_BY_USERNAME, (username,))


def create_student(username, email, display_name, password_hash, class_year, interest_ids,
                   student_status=None, school_id=None, program_id=None):
    with db.transaction() as conn, conn.cursor() as cur:
        cur.execute(q.USER_CREATE_STUDENT, (username, email, display_name, password_hash, class_year,
                                            student_status, school_id, program_id))
        user_id = cur.lastrowid
        for iid in interest_ids:
            cur.execute(q.USER_INTEREST_ADD, (user_id, iid))
        return user_id


def user_interests(user_id):
    return db.fetch_all(q.USER_INTERESTS, (user_id,))


def update_profile(user_id, display_name, class_year, interest_ids, student_status=None, school_id=None,
                   program_id=None):
    with db.transaction() as conn, conn.cursor() as cur:
        cur.execute(q.USER_UPDATE_PROFILE, (display_name, class_year, student_status, school_id, program_id,
                                            user_id))
        cur.execute(q.USER_INTERESTS_CLEAR, (user_id,))
        for iid in interest_ids:
            cur.execute(q.USER_INTEREST_ADD, (user_id, iid))


# ---------------------------------------------------------------------------
# CRUD workflow 1: saved scholarships (owner only)
# ---------------------------------------------------------------------------
def save_listing(user_id, scholarship_id, status="Saved"):
    if status not in SAVED_STATUSES:
        raise ValueError("Unknown status")
    try:
        with db.transaction() as conn, conn.cursor() as cur:
            cur.execute(q.SAVED_CREATE, (user_id, scholarship_id, status))
            saved_id = cur.lastrowid
            history.saved_added(cur, saved_id, status)
            return saved_id
    except pymysql.err.IntegrityError as e:
        if e.args and e.args[0] == 1062:  # duplicate key: already saved
            raise AlreadySaved() from e
        raise


def track_listing(user_id, scholarship_id):
    """Track application: only for awards with a separate application."""
    listing = db.fetch_one("SELECT consideration_method FROM scholarships WHERE scholarship_id = %s",
                           (scholarship_id,))
    if not listing or listing["consideration_method"] != "Separate application":
        raise NotAllowed("This award has no separate application to track. Save it instead.")
    try:
        save_listing(user_id, scholarship_id, "Applying")
        return "added"
    except AlreadySaved:
        with db.transaction() as conn, conn.cursor() as cur:
            before = history.saved_statuses(cur, "user_id = %s AND scholarship_id = %s", (user_id, scholarship_id))
            cur.execute(q.SAVED_MARK_APPLYING, (user_id, scholarship_id))
            history.saved_changed(cur, before)
            return "updated" if cur.rowcount else "unchanged"


def my_saved(user_id):
    return attach_criteria(db.fetch_all(q.SAVED_READ, (user_id,)))


def my_history(user_id):
    """{saved_id: [(old, new, when), ...]} for the signed-in student only."""
    out = {}
    for h in db.fetch_all(q.SAVED_HISTORY, (user_id,)):
        out.setdefault(h["saved_id"], []).append((h["old_status"], h["new_status"], h["changed_at"]))
    return out


def my_saved_map(user_id):
    return {r["scholarship_id"]: r["status"] for r in db.fetch_all(q.SAVED_IDS_FOR_USER, (user_id,))}


def update_saved(user_id, saved_id, status, notes):
    """Owner-only update. The status must fit the award's consideration method."""
    with db.transaction() as conn, conn.cursor() as cur:
        cur.execute(q.SAVED_METHOD_FOR_OWNER, (saved_id, user_id))
        row = cur.fetchone()
        if not row:
            return 0  # not yours, or gone
        if status not in STATUS_BY_METHOD[row["consideration_method"]]:
            raise ValueError(f"'{status}' does not fit an award with consideration method "
                             f"'{row['consideration_method']}'.")
        before = history.saved_statuses(cur, "saved_id = %s AND user_id = %s", (saved_id, user_id))
        cur.execute(q.SAVED_UPDATE, (status, (notes or "").strip() or None, saved_id, user_id))
        n = cur.rowcount
        history.saved_changed(cur, before)
        return max(n, 1)


def delete_saved(user_id, saved_id):
    with db.transaction() as conn, conn.cursor() as cur:
        cur.execute(q.SAVED_DELETE, (saved_id, user_id))
        if cur.rowcount == 0:
            raise NotAllowed("That saved record was not found in your account.")
        return cur.rowcount


def recommended(user_id, limit=6):
    return attach_criteria(db.fetch_all(q.RECOMMENDED, {"user_id": user_id, "limit": limit}))


# ---------------------------------------------------------------------------
# CRUD workflow 2: listings (admin only)
# ---------------------------------------------------------------------------
def _interest_id(cur, name):
    cur.execute(q.INTEREST_FIND, (name,))
    row = cur.fetchone()
    if row:
        return row["interest_id"]
    cur.execute(q.INTEREST_CREATE, (name,))
    return cur.lastrowid


def _write_links(cur, scholarship_id, rec):
    for lv in rec["levels"]:
        cur.execute(q.LISTING_LEVEL_ADD, (scholarship_id, lv))
    for sch in dict.fromkeys(rec.get("school_ids") or []):
        cur.execute(q.LISTING_SCHOOL_ADD, (scholarship_id, sch))
    for pid in dict.fromkeys(rec.get("program_ids") or []):
        cur.execute(q.LISTING_PROGRAM_ADD, (scholarship_id, pid))
        cur.execute(q.LISTING_PROGRAM_SCHOOL_ADD, (scholarship_id, pid))
    for tag in dict.fromkeys(t.strip() for t in rec.get("tags", []) if t and t.strip()):
        cur.execute(q.LISTING_INTEREST_ADD, (scholarship_id, _interest_id(cur, tag)))
    for n, (ctype, desc, gpa) in enumerate(rec.get("criteria") or [], start=1):
        cur.execute(q.LISTING_CRITERION_ADD, (scholarship_id, ctype, desc, gpa, n))


def _clear_links(cur, scholarship_id):
    for sql in (q.LISTING_LEVELS_CLEAR, q.LISTING_SCHOOLS_CLEAR, q.LISTING_PROGRAMS_CLEAR,
                q.LISTING_INTERESTS_CLEAR, q.LISTING_CRITERIA_CLEAR):
        cur.execute(sql, (scholarship_id,))


def _listing_values(rec):
    return (rec["title"], rec["provider"], rec["funding_type"], rec["description"], rec.get("award_amount"),
            rec.get("deadline"), rec.get("student_status") or "Both",
            rec.get("consideration_method") or "Unconfirmed", rec.get("admission_trigger"), rec.get("nominator"),
            rec.get("info_url"), rec.get("application_url"),
            rec.get("eligibility_status") or "Needs verification", rec.get("admin_school_id"),
            1 if rec.get("is_sample") else 0)


def insert_listing(cur, rec, created_by=None):
    """Inserts one validated listing using an open cursor (shared with the importer)."""
    cur.execute(q.LISTING_CREATE, _listing_values(rec) + (created_by,))
    sid = cur.lastrowid
    history.listing_added(cur, sid)
    _write_links(cur, sid, rec)
    return sid


def update_listing(cur, scholarship_id, rec):
    """Rewrites one listing and its linked rows; fixes saved statuses that no longer fit."""
    old = history.listing_snapshot(cur, scholarship_id)
    cur.execute(q.LISTING_UPDATE, _listing_values(rec) + (scholarship_id,))
    history.listing_edited(cur, old)
    _clear_links(cur, scholarship_id)
    _write_links(cur, scholarship_id, rec)
    allowed = STATUS_BY_METHOD[rec.get("consideration_method") or "Unconfirmed"]
    before = history.saved_statuses(cur, "scholarship_id = %s", (scholarship_id,))
    cur.execute(q.SAVED_NORMALIZE_FOR_LISTING.format(placeholders=q.placeholders(len(allowed))),
                [scholarship_id] + allowed)
    n = cur.rowcount
    history.saved_changed(cur, before)
    return n  # saved records reset to 'Saved'


def admin_list_listings(actor_id):
    with db.transaction() as conn, conn.cursor() as cur:
        _require_admin(cur, actor_id)
        cur.execute(q.LISTING_READ_ALL)
        rows = list(cur.fetchall())
    return attach_criteria(rows)


def admin_needs_review(actor_id):
    with db.transaction() as conn, conn.cursor() as cur:
        _require_admin(cur, actor_id)
        cur.execute(q.NEEDS_REVIEW)
        return list(cur.fetchall())


def admin_create_listing(actor_id, rec):
    with db.transaction() as conn, conn.cursor() as cur:
        _require_admin(cur, actor_id)
        cur.execute(q.LISTING_FIND_DUPLICATE, (rec["title"], rec["provider"]))
        if cur.fetchone():
            raise ValueError("A listing with this title and provider already exists.")
        return insert_listing(cur, rec, created_by=actor_id)


def admin_update_listing(actor_id, scholarship_id, rec):
    with db.transaction() as conn, conn.cursor() as cur:
        _require_admin(cur, actor_id)
        cur.execute(q.LISTING_FIND_DUPLICATE, (rec["title"], rec["provider"]))
        dup = cur.fetchone()
        if dup and dup["scholarship_id"] != scholarship_id:
            raise ValueError("Another listing already uses this title and provider.")
        return update_listing(cur, scholarship_id, rec)


def admin_listing_save_count(actor_id, scholarship_id):
    with db.transaction() as conn, conn.cursor() as cur:
        _require_admin(cur, actor_id)
        cur.execute(q.LISTING_SAVE_COUNT, (scholarship_id,))
        return cur.fetchone()["n"]


def admin_delete_listing(actor_id, scholarship_id):
    """Deletes a listing. Student saves of it are removed in the same step (ON DELETE CASCADE)."""
    with db.transaction() as conn, conn.cursor() as cur:
        _require_admin(cur, actor_id)
        cur.execute(q.LISTING_SAVE_COUNT, (scholarship_id,))
        saves = cur.fetchone()["n"]
        old = history.listing_snapshot(cur, scholarship_id)
        cur.execute(q.LISTING_DELETE, (scholarship_id,))
        n = cur.rowcount
        if n:
            history.listing_deleted(cur, old)
        return n, saves


def admin_analytics(actor_id, level_codes):
    """Returns (rows by funding type, rows by consideration method)."""
    with db.transaction() as conn, conn.cursor() as cur:
        _require_admin(cur, actor_id)
        cond, params = "", []
        if level_codes:
            cond = q.ANALYTICS_LEVEL_CONDITION.format(placeholders=q.placeholders(len(level_codes)))
            params = list(level_codes)
        cur.execute(q.ANALYTICS_BY_TYPE.format(level_condition=cond), params)
        by_type = list(cur.fetchall())
        cur.execute(q.ANALYTICS_BY_METHOD.format(level_condition=cond), params)
        by_method = list(cur.fetchall())
        return by_type, by_method
