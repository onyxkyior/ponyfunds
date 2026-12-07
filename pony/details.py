"""Verified listing details: data/seed_details.csv -> the listing_details table.

The import CSV (data/import_template.csv headers) cannot hold everything the team's research sheet
records: what the money is for, amount terms, the cycle and its status (open / upcoming / closed /
recurring_unconfirmed / unknown), when it opens, how to apply, notes, and supporting links. Those go in
listing_details, one row per opportunity, matched to its listing by title + provider. Loading checks
every row first (all-or-nothing) and is safe to repeat: a second run updates rows in place.
"""
import csv
import io
from datetime import date

from . import db
from . import sql_templates as q

PAYS_FOR = ["Tuition and fees", "Tuition waiver and stipend", "General education costs", "Study abroad costs",
            "Future graduate school costs", "Wages for work", "Stipend", "Travel reimbursement",
            "Research and project expenses", "Emergency living costs", "Prize money", "Organization project funds",
            "Not stated"]
TUITION = ["Yes", "No", "Not stated"]
STATUSES = ["open", "upcoming", "closed", "recurring_unconfirmed", "unknown"]
MASTERS = ["Names professional/master's students", "Any graduate student", "Unclear", "Not eligible"]
REQUIRED = ["source_key", "title", "provider", "opportunity_type", "pays_for_category", "helps_with_tuition",
            "eligible_levels_source", "masters_eligibility", "personal_aid", "cycle_status", "checked_on"]


def _clip(v, n):
    v = (v or "").strip()
    return v[:n] or None


def _date(v, col, probs):
    v = (v or "").strip()
    if not v:
        return None
    try:
        return date.fromisoformat(v)
    except ValueError:
        probs.append(f"{col} '{v}' must be a date like 2026-12-06")
        return None


def rekey(det_rows):
    """Listings are matched by title + provider on import. When a checked update renames a listing (new
    title or provider under the same source_key), rename the stored listing first, so the import updates it
    in place (same scholarship_id, student saves kept) instead of adding a second copy. Returns rows renamed."""
    renamed = 0
    try:
        with db.transaction() as conn, conn.cursor() as cur:
            for r in det_rows:
                cur.execute("UPDATE scholarships s JOIN listing_details d ON d.scholarship_id = s.scholarship_id "
                            "SET s.title = %s, s.provider = %s "
                            "WHERE d.source_key = %s AND (s.title <> %s OR s.provider <> %s)",
                            (r["title"].strip(), r["provider"].strip(), r["source_key"].strip(),
                             r["title"].strip(), r["provider"].strip()))
                renamed += cur.rowcount
    except Exception:
        return 0                      # first build: no listing_details rows yet
    if renamed:
        db.invalidate()
    return renamed


def load(text, dry_run=False):
    """Returns a report dict: rows, matched, unmatched [(row, title)], errors [(row, message)]."""
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    rows = list(reader)
    report = {"rows": len(rows), "matched": 0, "unmatched": [], "errors": [], "changed": False}
    missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
    if missing:
        report["errors"].append((1, "missing column(s): " + ", ".join(missing)))
        return report
    clean, keys = [], {}
    for i, r in enumerate(rows, start=2):
        probs = []
        for col, allowed in (("pays_for_category", PAYS_FOR), ("helps_with_tuition", TUITION),
                             ("cycle_status", STATUSES), ("masters_eligibility", MASTERS)):
            if r.get(col) not in allowed:
                probs.append(f"{col} '{r.get(col)}' must be one of: {', '.join(allowed)}")
        opens = _date(r.get("opens_on"), "opens_on", probs)
        checked = _date(r.get("checked_on"), "checked_on", probs)
        if checked is None and not any("checked_on" in p for p in probs):
            probs.append("checked_on is required")
        key = (r.get("source_key") or "").strip()
        if not key:
            probs.append("source_key is required")
        elif key in keys:
            probs.append(f"source_key {key} repeats row {keys[key]}")
        keys[key] = i
        if probs:
            report["errors"].append((i, "; ".join(probs)))
        clean.append((i, r, opens, checked))
    if report["errors"]:
        return report
    with db.transaction() as conn, conn.cursor() as cur:
        for i, r, opens, checked in clean:
            cur.execute(q.DETAILS_FIND_LISTING, (r["title"].strip(), r["provider"].strip()))
            hit = cur.fetchone()
            if not hit:
                report["unmatched"].append((i, r["title"]))
                continue
            sid = hit["scholarship_id"]
            cur.execute(q.DETAILS_DELETE_KEY_ELSEWHERE, (r["source_key"].strip(), sid))
            cur.execute(q.DETAILS_UPSERT, (
                sid, r["source_key"].strip(), r["opportunity_type"].strip()[:60], _clip(r.get("funding_use"), 150),
                r["pays_for_category"], r["helps_with_tuition"], _clip(r.get("amount_terms"), 400),
                r["eligible_levels_source"].strip()[:80], _clip(r.get("eligibility_text"), 1000),
                r["masters_eligibility"], 0 if str(r.get("personal_aid")).strip() == "0" else 1,
                _clip(r.get("application_route"), 600), _clip(r.get("cycle"), 60), r["cycle_status"], opens,
                _clip(r.get("cycle_notes"), 600), _clip(r.get("supporting_urls"), 1000), checked,
                0 if str(r.get("shown_to_students", "1")).strip() == "0" else 1, _clip(r.get("review_note"), 300)))
            report["matched"] += 1
        if dry_run:
            conn.rollback()
    report["changed"] = not dry_run
    return report


def format_report(report):
    lines = [f"Source sheet rows: {report['rows']}  |  matched to listings: {report['matched']}"]
    if report["errors"]:
        lines.append("Nothing was changed because these rows need fixing:")
        lines += [f"  row {r}: {m}" for r, m in report["errors"]]
    for r, t in report["unmatched"]:
        lines.append(f"  row {r} ('{t}'): no real listing with this title and provider; import the CSV first")
    return "\n".join(lines)
