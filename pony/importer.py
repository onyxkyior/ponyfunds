"""Spreadsheet import for scholarship listings (template version 2).

Steps:
  1. Read the CSV (Excel "CSV UTF-8" works).
  2. Check every row. If ANY row has a problem, nothing in the database changes.
  3. In one transaction: optionally remove the fictional sample catalog (and the
     student saves that point to it), then add the new rows. Rows already in the
     catalog (same title and provider) are skipped, or updated in place when you
     ask for it, so student saves of them are kept.
Student accounts and existing real listings are never removed.
Version 1 files (official_url, eligibility_notes) are still accepted.
"""
import csv
import io
import re
from datetime import datetime

from . import db
from . import repo
from . import sql_templates as q

REQUIRED_COLUMNS = ["title", "provider", "funding_type", "eligible_levels", "description"]
COLUMNS_V2 = ["title", "provider", "funding_type", "eligible_levels", "student_status",
              "administering_school", "eligible_schools", "eligible_programs",
              "consideration_method", "admission_trigger", "nominator",
              "description", "award_amount", "deadline", "official_info_url", "application_url",
              "eligibility_requirements", "eligibility_min_gpa", "selection_factors",
              "renewal_requirements", "renewal_min_gpa", "eligibility_status", "interest_tags"]
URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)
LEVEL_ALIASES = {"freshman": "Freshman", "first-year": "Freshman", "sophomore": "Sophomore",
                 "junior": "Junior", "senior": "Senior", "graduate": "Graduate", "grad": "Graduate",
                 "masters": "Masters", "master's": "Masters", "master": "Masters",
                 "professional": "Professional", "professional degree": "Professional",
                 "phd": "PhD", "ph.d.": "PhD", "doctoral": "PhD", "research doctorate": "PhD"}
METHOD_ALIASES = {"separate application": "Separate application", "separate": "Separate application",
                  "application": "Separate application",
                  "automatic with admission": "Automatic with admission", "automatic": "Automatic with admission",
                  "department nomination": "Department nomination", "nomination": "Department nomination",
                  "unconfirmed": "Unconfirmed", "": None}
STATUS_ALIASES = {"incoming": "Incoming", "new": "Incoming", "continuing": "Continuing",
                  "current": "Continuing", "both": "Both", "": "Both"}
VERIFY_ALIASES = {"confirmed": "Confirmed", "published": "Confirmed", "verified": "Confirmed",
                  "needs verification": "Needs verification", "unverified": "Needs verification", "": None}


def _lookups():
    schools = repo.schools()
    programs = repo.programs()
    school_map = {}
    for sc in schools:
        school_map[sc["school_code"].lower()] = sc["school_id"]
        school_map[sc["school_name"].lower()] = sc["school_id"]
    prog_map, code_count = {}, {}
    for p in programs:
        code_count[p["program_code"].lower()] = code_count.get(p["program_code"].lower(), 0) + 1
    for p in programs:
        prog_map[f"{p['school_code']}:{p['program_code']}".lower()] = p["program_id"]
        prog_map[p["program_name"].lower()] = p["program_id"]
        if code_count[p["program_code"].lower()] == 1:
            prog_map[p["program_code"].lower()] = p["program_id"]
    return school_map, prog_map


def _split(value):
    return [p.strip() for p in re.split(r"[;,|]", value or "") if p.strip()]


def _parse_date(value):
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"deadline '{value}' is not a date (use YYYY-MM-DD or MM/DD/YYYY)")


def _parse_gpa(value, col):
    value = (value or "").strip()
    if not value:
        return None
    try:
        gpa = float(value)
    except ValueError:
        raise ValueError(f"{col} '{value}' is not a number") from None
    if not 0 <= gpa <= 4:
        raise ValueError(f"{col} must be between 0 and 4")
    return round(gpa, 2)


def _criteria_list(value):
    return [p.strip() for p in (value or "").split(";") if p.strip()]


def _parse_amount(value):
    value = (value or "").strip().replace("$", "").replace(",", "")
    if not value:
        return None
    try:
        amount = float(value)
    except ValueError:
        raise ValueError(f"award_amount '{value}' is not a number") from None
    if amount < 0:
        raise ValueError("award_amount cannot be negative")
    return round(amount, 2)


def read_csv_text(text):
    text = text.lstrip("﻿")  # Excel adds this marker to UTF-8 files
    reader = csv.DictReader(io.StringIO(text))
    headers = [h.strip().lower() for h in (reader.fieldnames or [])]
    rows = []
    for r in reader:
        extra = r.pop(None, None)  # cells beyond the header row (often an unquoted comma)
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        if extra and any((x or "").strip() for x in extra):
            row["__extra__"] = "yes"
        rows.append(row)
    return headers, rows


def _check_url(value, col, problems):
    value = (value or "").strip()
    if not value:
        return None
    if not URL_RE.match(value) or len(value) > 500:
        problems.append(f"{col} '{value}' must be a full web address starting with https://")
        return None
    return value


def validate(headers, rows, dataset="real", funding_types=None, lookups=None):
    """Returns (records, errors). errors is a list of (spreadsheet_row_number, message)."""
    errors = []
    missing = [c for c in REQUIRED_COLUMNS if c not in headers]
    if missing:
        return [], [(1, "missing column(s): " + ", ".join(missing))]
    v1_file = "official_url" in headers and "official_info_url" not in headers
    funding_types = funding_types or repo.funding_types()
    school_map, prog_map = lookups or _lookups()
    ft_lookup = {f.lower(): f for f in funding_types}
    seen, records = {}, []
    for i, r in enumerate(rows, start=2):  # row 1 is the header
        if not any(r.values()):
            continue
        problems, rec = [], {"row": i, "is_sample": dataset == "sample"}
        if r.pop("__extra__", None):
            problems.append("row has more cells than the header; put quotes around values that contain commas")
        for col in ("title", "provider", "description"):
            if not r.get(col):
                problems.append(f"{col} is required")
        rec["title"], rec["provider"], rec["description"] = r.get("title"), r.get("provider"), r.get("description")
        if len(rec["title"] or "") > 200 or len(rec["provider"] or "") > 200:
            problems.append("title and provider must be 200 characters or fewer")
        ft = ft_lookup.get((r.get("funding_type") or "").lower())
        if not ft:
            problems.append(f"funding_type '{r.get('funding_type')}' must be one of: {', '.join(funding_types)}")
        rec["funding_type"] = ft
        levels, bad = [], []
        for lv in _split(r.get("eligible_levels")):
            code = LEVEL_ALIASES.get(lv.lower())
            (levels if code else bad).append(code or lv)
        if bad:
            problems.append("unknown eligible_levels: " + ", ".join(bad))
        if not levels and not bad:
            problems.append("eligible_levels is required (for example Junior;Senior)")
        rec["levels"] = list(dict.fromkeys(levels))

        status = STATUS_ALIASES.get((r.get("student_status") or "").lower())
        if status is None:
            problems.append("student_status must be Incoming, Continuing, or Both")
        rec["student_status"] = status

        admin = (r.get("administering_school") or "").strip()
        rec["admin_school_id"] = school_map.get(admin.lower()) if admin else None
        if admin and rec["admin_school_id"] is None:
            problems.append(f"administering_school '{admin}' is not a known school code or name")
        rec["school_ids"], bad = [], []
        for sc in _split(r.get("eligible_schools")):
            sid = school_map.get(sc.lower())
            rec["school_ids"].append(sid) if sid else bad.append(sc)
        if bad:
            problems.append("unknown eligible_schools: " + ", ".join(bad))
        rec["program_ids"], bad = [], []
        for pg in [p.strip() for p in re.split(r"[;|]", r.get("eligible_programs") or "") if p.strip()]:
            pid = prog_map.get(pg.lower())
            rec["program_ids"].append(pid) if pid else bad.append(pg)
        if bad:
            problems.append("unknown eligible_programs (use codes like COX:MSBA): " + ", ".join(bad))

        raw_method = (r.get("consideration_method") or "").strip()
        method = METHOD_ALIASES.get(raw_method.lower(), "bad")
        if method == "bad":
            problems.append("consideration_method must be Separate application, Automatic with admission, "
                            "Department nomination, or Unconfirmed")
            method = None
        if method is None and not raw_method:
            method = "Separate application" if v1_file and r.get("official_url") else "Unconfirmed"
        rec["consideration_method"] = method
        rec["admission_trigger"] = (r.get("admission_trigger") or "").strip() or None
        rec["nominator"] = (r.get("nominator") or "").strip() or None

        try:
            rec["award_amount"] = _parse_amount(r.get("award_amount"))
        except ValueError as e:
            problems.append(str(e))
        try:
            rec["deadline"] = _parse_date(r.get("deadline"))
        except ValueError as e:
            problems.append(str(e))

        info = r.get("official_info_url") if not v1_file else r.get("official_url")
        app = r.get("application_url") if not v1_file else r.get("official_url")
        if dataset == "sample":
            rec["info_url"] = rec["application_url"] = None  # sample listings never link anywhere
        else:
            rec["info_url"] = _check_url(info, "official_info_url", problems)
            rec["application_url"] = _check_url(app, "application_url", problems)
            if not (info or "").strip():
                problems.append("official_info_url is required for real listings")

        criteria = []
        elig = r.get("eligibility_requirements") or r.get("eligibility_notes")
        for ctype, text_col, gpa_col in (("Eligibility", None, "eligibility_min_gpa"),
                                         ("Selection", "selection_factors", None),
                                         ("Renewal", "renewal_requirements", "renewal_min_gpa")):
            text = elig if ctype == "Eligibility" else r.get(text_col)
            for line in _criteria_list(text):
                criteria.append((ctype, line[:500], None))
            if gpa_col:
                try:
                    gpa = _parse_gpa(r.get(gpa_col), gpa_col)
                except ValueError as e:
                    problems.append(str(e))
                    gpa = None
                if gpa is not None:
                    label = ("Minimum GPA to be eligible" if ctype == "Eligibility"
                             else "Minimum GPA to keep the award")
                    criteria.append((ctype, label, gpa))
        rec["criteria"] = criteria

        verified = VERIFY_ALIASES.get((r.get("eligibility_status") or "").lower(), "bad")
        if verified == "bad":
            problems.append("eligibility_status must be Confirmed or Needs verification")
        rec["eligibility_status"] = verified if verified not in (None, "bad") else "Needs verification"
        rec["tags"] = _split(r.get("interest_tags"))

        key = ((rec["title"] or "").lower(), (rec["provider"] or "").lower())
        if key in seen and rec["title"]:
            problems.append(f"duplicate of row {seen[key]} in this file (same title and provider)")
        else:
            seen[key] = i
        if problems:
            errors.append((i, "; ".join(problems)))
        else:
            records.append(rec)
    if not records and not errors:
        errors.append((2, "the file has no listing rows"))
    return records, errors


def run_import(text, dataset="real", replace_samples=True, dry_run=False, actor_id=None, update_existing=False):
    """Validates first, then imports in one transaction. Returns a report dict."""
    headers, rows = read_csv_text(text)
    records, errors = validate(headers, rows, dataset=dataset)
    report = {"rows_checked": len(rows), "valid": len(records), "errors": errors,
              "added": 0, "updated": 0, "skipped_duplicates": [], "samples_removed": 0,
              "sample_saves_removed": 0, "changed": False, "dry_run": dry_run}
    if errors or dry_run:
        return report
    with db.transaction() as conn, conn.cursor() as cur:
        if actor_id is not None:
            repo._require_admin(cur, actor_id)
        if dataset == "real" and replace_samples:
            cur.execute(q.SAMPLE_SAVE_COUNT)
            report["sample_saves_removed"] = cur.fetchone()["n"]
            cur.execute(q.SAMPLE_LISTING_COUNT)
            report["samples_removed"] = cur.fetchone()["n"]
            cur.execute(q.SAMPLE_DELETE_ALL)
        for rec in records:
            cur.execute(q.LISTING_FIND_DUPLICATE, (rec["title"], rec["provider"]))
            dup = cur.fetchone()
            if dup:
                same_kind = bool(dup["is_sample"]) == bool(rec["is_sample"])
                if same_kind and (update_existing or dataset == "sample"):
                    repo.update_listing(cur, dup["scholarship_id"], rec)  # keeps student saves
                    report["updated"] += 1
                else:
                    report["skipped_duplicates"].append((rec["row"], rec["title"]))
                continue
            repo.insert_listing(cur, rec, created_by=actor_id)
            report["added"] += 1
    report["changed"] = True
    return report


def format_report(report):
    lines = [f"Rows checked: {report['rows_checked']}  |  valid: {report['valid']}"]
    if report["errors"]:
        lines.append("Nothing was changed because these rows need fixing:")
        lines += [f"  row {r}: {m}" for r, m in report["errors"]]
        return "\n".join(lines)
    if report["dry_run"]:
        lines.append("Check only (dry run): the file is valid. Nothing was changed.")
        return "\n".join(lines)
    if report["samples_removed"]:
        lines.append(f"Removed {report['samples_removed']} sample listings and "
                     f"{report['sample_saves_removed']} student saves of sample listings.")
    lines.append(f"Added {report['added']} listings.")
    if report.get("updated"):
        lines.append(f"Updated {report['updated']} listings already in the catalog (student saves kept).")
    for r, t in report["skipped_duplicates"]:
        lines.append(f"  skipped row {r} ('{t}'): already in the catalog")
    return "\n".join(lines)
