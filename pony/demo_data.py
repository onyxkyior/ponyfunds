"""Demo data: the fictional sample catalog, the real SMU listings, and fictional student activity.

Used by scripts/setup_local.py (first install) and by the admin "Reset demo data"
button, so a rehearsal can be repeated from the same starting point.

The real SMU listings come from data/smu_official_scholarships.csv (copied from official SMU
web pages, with source links). Everything else here is made up. Demo students have usernames that start with "demo."
(plus "maya", the student account used in the live demo).
"""
import random
from pathlib import Path

from . import config, db, details, importer, repo, seed

ROOT = Path(__file__).resolve().parent.parent
DEMO_STUDENT = {"username": "maya", "email": "maya@example.edu", "display_name": "Maya (demo student)",
                "class_year": "Masters", "student_status": "Incoming", "school": "COX", "program": "MSBA"}
# (class year, incoming or continuing, school code) for the background demo students
CROWD = [("Freshman", "Incoming", "DEDMAN"), ("Freshman", "Incoming", "LYLE"), ("Sophomore", "Continuing", "COX"),
         ("Sophomore", "Continuing", "MEADOWS"), ("Junior", "Continuing", "COX"), ("Junior", "Continuing", "DEDMAN"),
         ("Junior", "Continuing", "LYLE"), ("Senior", "Continuing", "MOODY"), ("Senior", "Continuing", "COX"),
         ("Masters", "Incoming", "COX"), ("Masters", "Continuing", "LYLE"), ("Professional", "Incoming", "LAW"),
         ("PhD", "Continuing", "DEDMAN"), ("PhD", "Incoming", "LYLE"), ("Masters", "Incoming", "SIMMONS"),
         ("Junior", "Continuing", "MEADOWS")]
# How often a saved award has moved on, by step (adds up to 1)
STEP_WEIGHTS = {"Separate application": [("Saved", 0.45), ("Applying", 0.33), ("Applied", 0.22)],
                "Automatic with admission": [("Saved", 0.6), ("Applied for admission", 0.4)],
                "Department nomination": [("Saved", 0.7), ("Contacted department", 0.3)],
                "Unconfirmed": [("Saved", 1.0)]}


FIRST_DEADLINE_IN_DAYS = 5   # the soonest sample deadline lands this many days after setup


def shifted_sample_csv(today=None):
    """The fictional sample catalog with its deadlines moved so the soonest upcoming one is a few
    days away. Every sample date moves by the same number of days, so the spread stays the same.
    This only touches the fictional sample listings (never real ones), so the deadline features
    (Closing this week, Closing soon badges) always have something to show in a demo."""
    import csv
    import io
    from datetime import date, timedelta
    today = today or date.today()
    text = (ROOT / "data" / "sample_catalog.csv").read_text(encoding="utf-8")
    rows = list(csv.DictReader(io.StringIO(text)))
    dates = [date.fromisoformat(r["deadline"]) for r in rows if r["deadline"]]
    future = sorted(d for d in dates if d >= date(2026, 12, 1))   # the catalog's "upcoming" dates
    if not future:
        return text
    shift = (today + timedelta(days=FIRST_DEADLINE_IN_DAYS)) - future[0]
    for r in rows:
        if r["deadline"]:
            r["deadline"] = (date.fromisoformat(r["deadline"]) + shift).isoformat()
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


def load_sample_catalog(today=None):
    return importer.run_import(shifted_sample_csv(today), dataset="sample")


REAL_CSV = ROOT / "data" / "smu_official_scholarships.csv"


def load_real_catalog():
    """Adds the real SMU listings (or refreshes them in place). Never removes the samples.
    Returns None when the file is missing, so an older copy of the project still works."""
    if not REAL_CSV.exists():
        return None
    return importer.run_import(REAL_CSV.read_text(encoding="utf-8-sig"), dataset="real",
                               replace_samples=False, update_existing=True)


VERIFIED_CSV = ROOT / "data" / "seed_import.csv"        # made from data/pony_funds_smu_seed.csv
VERIFIED_SOURCES = ROOT / "data" / "seed_details.csv"   # by scripts/convert_seed_csv.py


def load_verified_catalog():
    """The verified demo dataset: the team's 39 researched opportunities for CURRENT SMU students
    (data/pony_funds_smu_seed.csv), then their details (cycle status, how to apply, notes, links).
    Removes fictional sample listings if any are present.
    Safe to run twice: listings and details are updated in place, never duplicated."""
    imp, det = seed.convert(seed.read_seed(), seed.template_columns())   # always from the seed sheet itself
    details.rekey(det)                    # a checked update may rename a listing: keep the same row
    rep = importer.run_import(seed.to_csv_text(imp), dataset="real", replace_samples=True, update_existing=True)
    if rep["errors"]:
        return rep, None
    return rep, details.load(seed.to_csv_text(det))


def ensure_verified_current():
    """The live site keeps its database between deploys. When the seed sheet or the fellowship batch changes
    (seed.version()), load the verified catalog once, in place. Returns the load result or None."""
    if config.demo_dataset() != "verified":
        return None
    key, ver = "funding_seed_version", seed.version()
    try:
        row = db.fetch_one("SELECT meta_value FROM app_meta WHERE meta_key = %s", (key,))
        if row and row["meta_value"] == ver:
            return None
        if not db.fetch_one("SELECT 1 AS x FROM scholarships WHERE is_sample = 0 LIMIT 1"):
            return None                   # empty database: the normal first-time setup loads it
    except Exception:
        return None
    lock = db.connect()
    try:
        with lock.cursor() as cur:
            cur.execute("SELECT GET_LOCK('ponyfunds_seed', 120) AS ok")
        with db.transaction() as conn, conn.cursor() as cur:   # fresh read: another session may have loaded it
            cur.execute("SELECT meta_value FROM app_meta WHERE meta_key = %s", (key,))
            row = cur.fetchone()
        if row and row["meta_value"] == ver:
            return None
        rep, det = load_verified_catalog()
        if rep["errors"] or (det and (det["errors"] or det["unmatched"])):
            return {"problems": importer.format_report(rep) if rep["errors"] else details.format_report(det)}
        with db.transaction() as conn, conn.cursor() as cur:
            cur.execute("INSERT INTO app_meta (meta_key, meta_value) VALUES (%s, %s) "
                        "ON DUPLICATE KEY UPDATE meta_value = VALUES(meta_value)", (key, ver))
        db.invalidate()
        return {"added": rep["added"], "updated": rep["updated"], "details": det["matched"] if det else 0}
    finally:
        try:
            with lock.cursor() as cur:
                cur.execute("SELECT RELEASE_LOCK('ponyfunds_seed')")
        finally:
            lock.close()


def load_demo_catalog():
    """Loads the catalog chosen by config.demo_dataset(). Returns a dict of counts and any problems."""
    if config.demo_dataset() == "verified":
        rep, det = load_verified_catalog()
        problems = importer.format_report(rep) if rep["errors"] else (
            details.format_report(det) if det and (det["errors"] or det["unmatched"]) else None)
        return {"dataset": "verified", "real": rep["added"] + rep["updated"], "sample": 0,
                "details": det["matched"] if det else 0, "problems": problems}
    sample = load_sample_catalog()
    real = load_real_catalog()
    ok = real and not real["errors"]
    return {"dataset": "classic", "real": (real["added"] + real["updated"]) if ok else 0, "sample": sample["added"],
            "details": 0, "problems": importer.format_report(real) if real and real["errors"] else None}


def _listings_for(level):
    levels = repo.filter_levels("Graduate", level) if level in repo.GRAD_DEGREES else [level]
    # Demo students only save the fictional sample listings, so no made-up activity lands on real awards.
    return [r for r in repo.search_catalog(levels=levels) if r["is_sample"]]


def seed_students(password_hash, seed=6265):
    """Creates maya + the demo crowd and their saved awards. Returns (students, saves)."""
    rng = random.Random(seed)
    sch = {s["school_code"]: s["school_id"] for s in repo.schools()}
    prg = {p["program_code"]: p["program_id"] for p in repo.programs()}
    d = dict(DEMO_STUDENT)
    if config.demo_dataset() == "verified":
        d["student_status"] = "Continuing"   # the verified demo is about students who are already enrolled
    users = [(d["username"], d["email"], d["display_name"], d["class_year"], d["student_status"],
              sch.get(d["school"]), prg.get(d["program"]))]
    for i, (year, status, school) in enumerate(CROWD, start=1):
        users.append((f"demo.student{i:02d}", f"demo.student{i:02d}@example.edu", f"Demo Student {i}",
                      year, status, sch.get(school), None))
    saves = 0
    for username, email, name, year, status, school_id, program_id in users:
        uid = repo.create_student(username, email, name, password_hash, year, [], status, school_id, program_id)
        options = _listings_for(year)
        if not options:
            continue
        # Bigger and sooner awards get saved a bit more often, like in real life.
        weights = [1 + (float(r["award_amount"] or 0) / 5000) + (2 if r["deadline"] else 0) for r in options]
        n = min(len(options), 2 if username == "maya" else rng.randint(2, 6))
        picked = []
        while len(picked) < n:
            r = rng.choices(options, weights=weights)[0]
            if r not in picked:
                picked.append(r)
        for r in picked:
            steps = STEP_WEIGHTS[r["consideration_method"]]
            state = "Saved" if username == "maya" else rng.choices([s for s, _ in steps],
                                                                   weights=[w for _, w in steps])[0]
            repo.save_listing(uid, r["scholarship_id"], state)
            saves += 1
    return len(users), saves


def reset(password_hash_for_students):
    """Puts the demo back to its starting point. Admin accounts are kept as they are.

    Removes: every listing (and its links and saves), every student account, every
    suggestion, and the change log. Then loads the sample catalog, the real SMU listings,
    and the demo students again.
    Uses only DELETE, so the app's own database login is enough."""
    with db.transaction() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM scholarships")              # links + saves go by ON DELETE CASCADE
        cur.execute("DELETE FROM users WHERE role <> 'admin'")  # interests + saves go by ON DELETE CASCADE
        cur.execute("DELETE FROM suggestions")
    loaded = load_demo_catalog()
    students, saves = seed_students(password_hash_for_students)
    with db.transaction() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM listing_changes")  # start the change log empty for the demo
    return {"listings": loaded["sample"], "real_listings": loaded["real"], "dataset": loaded["dataset"],
            "details": loaded["details"], "students": students, "saves": saves}
