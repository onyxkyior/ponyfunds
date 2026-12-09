"""The shared SMU academic catalog: loading it into MySQL and asking it questions.

Every screen that asks "what do you study?" (Explorer, Match Me, Knowledge Assistant, Ask Pony and the
natural-language search) uses these functions, so a student describes their program once and the same
answer works everywhere. See sql/academic_catalog.sql for the tables and scripts/build_academic_catalog.py
for how the CSVs are built from the registrar catalog and the team's reference file.
"""
import csv
import re
from pathlib import Path

from . import db

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "academic"
CATALOG_YEAR = "2026-27"


def _version():
    """Catalog year plus a fingerprint of the CSVs, so any rebuilt CSV reloads once and an unchanged one never does."""
    import hashlib
    h = hashlib.sha1()
    for name in ("units.csv", "credentials.csv", "programs.csv", "aliases.csv", "program_units.csv",
                 "legacy_bridge.csv", "unresolved_reference.csv"):
        p = DATA / name
        h.update(p.read_bytes() if p.exists() else b"")
    for lc in (ROOT / "data" / "listing_conditions.csv", ROOT / "data" / "listing_citizenship.csv"):
        h.update(lc.read_bytes() if lc.exists() else b"")
    return f"{CATALOG_YEAR}:{h.hexdigest()[:12]}"


CATALOG_VERSION = _version()

# How the profile pickers describe credential levels.
LEVEL_CHOICES = {
    "Undergraduate": ["Bachelor"],
    "Master's": ["Masters"],
    "Professional degree (JD, MDiv)": ["Professional"],
    "Research doctorate (PhD, SJD)": ["Research doctorate"],
    "Professional doctorate (EdD, DE, DMin, DLS)": ["Professional doctorate"],
    "Certificate": ["Certificate"],
}
# The funding database's level codes for each credential level.
FUNDING_LEVEL = {"Bachelor": None, "Masters": "Masters", "Professional": "Professional",
                 "Research doctorate": "PhD", "Professional doctorate": "Professional", "Certificate": "Graduate"}
NOT_SURE, SKIP = "not_sure", "skip"


def _read(name):
    p = DATA / name
    if not p.exists() or not p.read_text(encoding="utf-8").strip():
        return []
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------------------
# Loading (rerunnable: natural keys + upserts, so a reimport adds zero rows)
# ---------------------------------------------------------------------------
def load(cur):
    """Upserts the catalog CSVs. Returns counts of rows added per table (0 on a rerun)."""
    added = {}

    def count(table):
        cur.execute(f"SELECT COUNT(*) AS n FROM {table}")
        return cur.fetchone()["n"]

    before = {t: count(t) for t in ("academic_units", "credentials", "academic_programs", "program_aliases",
                                    "program_units", "listing_conditions")}
    cur.execute("SELECT school_id, school_code FROM schools")
    school_ids = {r["school_code"]: r["school_id"] for r in cur.fetchall()}
    # executemany turns each INSERT ... VALUES into one multi-row statement, so a far-away database
    # (production is in Denmark) gets a handful of round trips instead of thousands.
    cur.executemany("""INSERT INTO academic_units (unit_code, unit_name, unit_type, school_id, source_url)
                       VALUES (%s, %s, %s, %s, %s)
                       ON DUPLICATE KEY UPDATE unit_name = VALUES(unit_name), unit_type = VALUES(unit_type),
                           school_id = VALUES(school_id), source_url = VALUES(source_url)""",
                    [(u["unit_code"], u["unit_name"], u["unit_type"], school_ids.get(u["school_code"]), u["source_url"])
                     for u in _read("units.csv")])
    cur.executemany("""INSERT INTO credentials (credential_code, credential_name, credential_kind, degree_level, sort_order)
                       VALUES (%s, %s, %s, %s, %s)
                       ON DUPLICATE KEY UPDATE credential_name = VALUES(credential_name),
                           credential_kind = VALUES(credential_kind), degree_level = VALUES(degree_level),
                           sort_order = VALUES(sort_order)""",
                    [(c["credential_code"], c["credential_name"], c["credential_kind"], c["degree_level"],
                      int(c["sort_order"] or 100)) for c in _read("credentials.csv")])
    progs = _read("programs.csv")
    cur.execute("SELECT p.program_id, p.program_code, s.school_code FROM programs p JOIN schools s USING (school_id)")
    legacy = {f'{r["school_code"]}:{r["program_code"]}': r["program_id"] for r in cur.fetchall()}
    bridge = {r["program_key"]: r["legacy_code"] for r in _read("legacy_bridge.csv")}
    upsert = """INSERT INTO academic_programs (program_key, program_name, credential_code, offering_type,
                    level_group, legacy_program_id, catalog_code, status_note, source_url, parent_program_id,
                    display_name, search_terms)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE program_name = VALUES(program_name),
                    credential_code = VALUES(credential_code), offering_type = VALUES(offering_type),
                    level_group = VALUES(level_group), legacy_program_id = VALUES(legacy_program_id),
                    catalog_code = VALUES(catalog_code), status_note = VALUES(status_note),
                    source_url = VALUES(source_url), parent_program_id = VALUES(parent_program_id),
                    display_name = VALUES(display_name), search_terms = VALUES(search_terms)"""

    def prog_rows(ids):
        return [(p["program_key"], p["program_name"], p["credential_code"], p["offering_type"], p["level_group"],
                 legacy.get(bridge.get(p["program_key"], "")), p["catalog_code"] or None, p["status_note"] or None,
                 p["source_url"] or None, ids.get(p["parent_key"]) if p["parent_key"] else None,
                 p.get("display_name") or None, p.get("search_terms") or None) for p in progs]
    cur.execute("SELECT academic_program_id AS id, program_key FROM academic_programs")
    ids = {r["program_key"]: r["id"] for r in cur.fetchall()}
    cur.executemany(upsert, prog_rows(ids))
    cur.execute("SELECT academic_program_id AS id, program_key FROM academic_programs")
    ids2 = {r["program_key"]: r["id"] for r in cur.fetchall()}
    if any(p["parent_key"] and p["parent_key"] not in ids for p in progs):   # first load: parents now have ids
        cur.executemany(upsert, prog_rows(ids2))
    ids = ids2
    cur.executemany("INSERT IGNORE INTO program_aliases (academic_program_id, alias) VALUES (%s, %s)",
                    [(ids[a["program_key"]], a["alias"][:120]) for a in _read("aliases.csv") if a["program_key"] in ids])
    cur.execute("SELECT unit_id, unit_code FROM academic_units")
    units = {r["unit_code"]: r["unit_id"] for r in cur.fetchall()}
    cur.executemany("""INSERT INTO program_units (academic_program_id, unit_id, relationship, verified, source_url, note)
                       VALUES (%s, %s, %s, %s, %s, %s)
                       ON DUPLICATE KEY UPDATE verified = VALUES(verified), source_url = VALUES(source_url),
                           note = VALUES(note)""",
                    [(ids[l["program_key"]], units[l["unit_code"]], l["relationship"], int(l["verified"]),
                      l["source_url"], (l["note"] or "")[:300] or None)
                     for l in _read("program_units.csv") if l["program_key"] in ids and l["unit_code"] in units])
    cur.execute("DELETE FROM academic_reconciliation")      # a rebuilt list replaces the old one
    cur.executemany("""INSERT INTO academic_reconciliation (reference_program, reference_credential, issue,
                           resolution, source_url) VALUES (%s, %s, %s, %s, %s)""",
                    [(u["program"], u["credential"], u["issue"][:300], u["resolution"], u["source_url"])
                     for u in _read("unresolved_reference.csv")])
    with open(ROOT / "data" / "listing_conditions.csv", encoding="utf-8", newline="") as f:
        conds = list(csv.DictReader(f))
    cur.executemany("""INSERT INTO listing_conditions (source_key, decisive_condition, condition_gate, missing_fact)
                       VALUES (%s, %s, %s, %s)
                       ON DUPLICATE KEY UPDATE decisive_condition = VALUES(decisive_condition),
                           condition_gate = VALUES(condition_gate), missing_fact = VALUES(missing_fact)""",
                    [(c["source_key"], c["decisive_condition"], int(c["condition_gate"]), c["missing_fact"] or None)
                     for c in conds])
    cit = ROOT / "data" / "listing_citizenship.csv"
    if cit.exists():
        with open(cit, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        cur.executemany("""INSERT INTO listing_citizenship (source_key, intl_access, citizenship_rule, evidence,
                               source_url, note, checked_on)
                           VALUES (%s, %s, %s, %s, %s, %s, %s)
                           ON DUPLICATE KEY UPDATE intl_access = VALUES(intl_access),
                               citizenship_rule = VALUES(citizenship_rule), evidence = VALUES(evidence),
                               source_url = VALUES(source_url), note = VALUES(note), checked_on = VALUES(checked_on)""",
                        [(c["source_key"], c["intl_access"], c["citizenship_rule"] or None, c["evidence"] or None,
                          c["source_url"], c["note"] or None, c["checked_on"]) for c in rows])
        keep = [c["source_key"] for c in rows]
        if keep:     # a row taken out of the file is taken out of the table
            cur.execute("DELETE FROM listing_citizenship WHERE source_key NOT IN (" + ", ".join(["%s"] * len(keep)) + ")",
                        keep)
    cur.execute("""INSERT INTO app_meta (meta_key, meta_value) VALUES ('academic_catalog_version', %s)
                   ON DUPLICATE KEY UPDATE meta_value = VALUES(meta_value)""", (CATALOG_VERSION,))
    for t, n in before.items():
        added[t] = count(t) - n
    return added


def ensure_loaded():
    """Creates the catalog tables and loads the CSVs when this version is not in the database yet."""
    try:
        row = db.fetch_one("SELECT meta_value FROM app_meta WHERE meta_key = 'academic_catalog_version'")
        if row and row["meta_value"] == CATALOG_VERSION:
            return None
    except Exception:
        pass                                     # tables not there yet
    lock = db.connect()          # one dedicated connection holds the lock while another one loads
    try:
        with lock.cursor() as cur:
            cur.execute("SELECT GET_LOCK('ponyfunds_academic', 120) AS ok")
        db.run_sql_file(ROOT / "sql" / "academic_catalog.sql")
        with db.transaction() as conn, conn.cursor() as cur:
            cur.execute("SELECT meta_value FROM app_meta WHERE meta_key = 'academic_catalog_version'")
            row = cur.fetchone()
            if row and row["meta_value"] == CATALOG_VERSION:
                return None
            result = load(cur)
        db.invalidate()
        return result
    finally:
        try:
            with lock.cursor() as cur:
                cur.execute("SELECT RELEASE_LOCK('ponyfunds_academic')")
        finally:
            lock.close()


# ---------------------------------------------------------------------------
# Questions the screens ask
# ---------------------------------------------------------------------------
PROGRAM_SQL = """
SELECT ap.academic_program_id AS id, ap.program_name, ap.credential_code, c.credential_name, c.degree_level,
       ap.offering_type, ap.level_group, ap.legacy_program_id, ap.status_note, ap.parent_program_id,
       ap.display_name, ap.search_terms,
       GROUP_CONCAT(DISTINCT CASE WHEN pu.relationship IN ('owner','joint_owner') THEN s.school_id END
                    ORDER BY s.school_id SEPARATOR ';') AS school_ids,
       GROUP_CONCAT(DISTINCT CASE WHEN pu.relationship IN ('owner','joint_owner') THEN s.school_name END
                    ORDER BY s.school_name SEPARATOR ' and ') AS schools,
       MAX(CASE WHEN pu.relationship IN ('owner','joint_owner') AND pu.verified = 1 THEN 1 ELSE 0 END) AS verified,
       GROUP_CONCAT(DISTINCT pa.alias ORDER BY pa.alias SEPARATOR '|') AS aliases
FROM academic_programs ap
JOIN credentials c ON c.credential_code = ap.credential_code
LEFT JOIN program_units pu ON pu.academic_program_id = ap.academic_program_id
LEFT JOIN academic_units u ON u.unit_id = pu.unit_id
LEFT JOIN schools s ON s.school_id = u.school_id
LEFT JOIN program_aliases pa ON pa.academic_program_id = ap.academic_program_id
GROUP BY ap.academic_program_id, ap.program_name, ap.credential_code, c.credential_name, c.degree_level,
         ap.offering_type, ap.level_group, ap.legacy_program_id, ap.status_note, ap.parent_program_id,
         ap.display_name, ap.search_terms
ORDER BY ap.program_name, c.sort_order, ap.credential_code"""


def all_programs():
    """Every catalog entry with its schools (owner or joint owner), aliases, and level. Remembered in memory."""
    try:
        rows = db.fetch_all(PROGRAM_SQL)
    except Exception:
        return []
    for r in rows:
        r["school_ids"] = [int(x) for x in (r["school_ids"] or "").split(";") if x]
        r["aliases"] = [a for a in (r["aliases"] or "").split("|") if a]
        r["label"] = label(r)
    return rows


def label(r):
    kind = {"minor": "Minor", "concentration": "Concentration", "certificate": "Certificate",
            "graduate_certificate": "Graduate certificate", "track": "Format", "joint_degree": "Dual degree",
            "profile_state": ""}.get(r["offering_type"])
    cred = r["credential_code"]
    if r.get("display_name"):
        head = (r["display_name"] if f"({cred})" in r["display_name"] or cred == "MS"
                else f"{r['display_name']} ({cred})")
    elif r["offering_type"] == "major":
        head = f"{r['program_name']} ({cred})"
    elif r["offering_type"] == "profile_state":
        head = r["program_name"]
    else:
        head = f"{r['program_name']} ({kind}{', ' + cred if cred not in ('MINOR', 'CERT', 'GRCE', 'FORMAT', 'DUAL', 'MBA-MINOR') else ''})"
    if r.get("schools") and r["offering_type"] != "profile_state":
        head += f" · {r['schools']}"
    return head


def by_id(ids):
    want = {int(i) for i in ids or []}
    return [r for r in all_programs() if r["id"] in want]


def choices(level_label=None, school_id=None, include_minors=False):
    """Programs a student can pick, narrowed by level and school. Majors and degrees first; minors,
    concentrations and formats only when asked for, and always labelled as such."""
    levels = LEVEL_CHOICES.get(level_label) if level_label else None
    out = []
    for r in all_programs():
        if r["offering_type"] == "profile_state":
            if level_label in (None, "Undergraduate"):
                out.append(r)
            continue
        if levels and r["degree_level"] not in levels:
            if not (include_minors and r["offering_type"] in ("minor",) and level_label == "Undergraduate"):
                continue
        if not include_minors and r["offering_type"] in ("minor", "concentration", "track"):
            continue
        if school_id and school_id not in r["school_ids"]:
            continue
        out.append(r)
    out.sort(key=lambda r: (r["offering_type"] != "profile_state", r["offering_type"] == "joint_degree",
                            r["label"].lower()))
    return out


def _norm(s):
    return re.sub(r"[^a-z0-9 ]+", " ", (s or "").lower()).split()


def search(text, level_label=None, school_id=None, limit=12):
    """Programs whose name or alias matches the words typed (full names or abbreviations)."""
    words = _norm(text)
    if not words:
        return choices(level_label, school_id)[:limit]
    scored = []
    for r in choices(level_label, school_id, include_minors=True):
        hay_names = [r["program_name"]] + r["aliases"] + [r["credential_code"]]
        best = 0
        for h in hay_names:
            hw = _norm(h)
            if hw == words:
                best = max(best, 100)
            elif all(any(x == y or (len(x) > 2 and y.startswith(x)) for y in hw) for x in words):
                best = max(best, 60 + (10 if r["offering_type"] == "major" else 0))
        if best:
            scored.append((-best, r["program_name"], r))
    scored.sort(key=lambda x: (x[0], x[1]))
    return [r for _, _, r in scored[:limit]]


def profile_facts(program_ids):
    """What the chosen programs tell the funding rules: schools, funding level codes, bridged program ids."""
    rows = by_id(program_ids)
    schools, legacy, levels, names = set(), set(), set(), []
    undeclared = bachelor = False
    for r in rows:
        if r["offering_type"] == "profile_state":
            undeclared = True
            continue
        schools.update(r["school_ids"])
        if r["legacy_program_id"]:
            legacy.add(r["legacy_program_id"])
        lvl = FUNDING_LEVEL.get(r["degree_level"])
        if lvl:
            levels.add(lvl)
        bachelor = bachelor or r["degree_level"] == "Bachelor"
        names.append(label(r).split(" · ")[0])
    return {"school_ids": schools, "legacy_program_ids": legacy, "levels": levels, "names": names,
            "undeclared": undeclared, "bachelor": bachelor, "rows": rows}


_COMMON = {"business", "finance", "law", "art", "music", "management", "marketing", "english", "history",
           "accounting", "theology", "education", "dance", "theatre", "economics", "physics", "chemistry"}


def find_in_text(text):
    """Programs named in a sentence ("I'm in the MSAIB", "Cox real estate master's", "MDiv student").
    Only abbreviations and multi-word names count, so everyday words like "business" never pick a program."""
    t = " " + " ".join(_norm(text)) + " "
    hits = {}
    for r in all_programs():
        if r["offering_type"] in ("track", "concentration"):
            continue
        for a in r["aliases"]:
            aw = _norm(a)
            if not aw or (len(aw) == 1 and (aw[0] in _COMMON or len(aw[0]) < 2)):
                continue
            if len(aw) == 1 and r["offering_type"] != "profile_state" and not (
                    a.isupper() or any(ch.isupper() for ch in a[1:])):
                continue                          # single plain word: too vague
            phrase = " " + " ".join(aw) + " "
            if phrase in t:
                hits[r["id"]] = max(hits.get(r["id"], 0), len(phrase))
    if not hits:
        return []
    best = max(hits.values())
    return [i for i, n in hits.items() if n >= best - 2]


def counts_by_school_and_credential():
    """Catalog counts for reports: rows of (school, degree level, offering type, programs)."""
    return db.fetch_all("""
        SELECT COALESCE(s.school_name, '(no single school)') AS school, c.degree_level, ap.offering_type,
               COUNT(DISTINCT ap.academic_program_id) AS programs
        FROM academic_programs ap
        JOIN credentials c ON c.credential_code = ap.credential_code
        LEFT JOIN program_units pu ON pu.academic_program_id = ap.academic_program_id
             AND pu.relationship IN ('owner','joint_owner')
        LEFT JOIN academic_units u ON u.unit_id = pu.unit_id
        LEFT JOIN schools s ON s.school_id = u.school_id
        GROUP BY s.school_name, c.degree_level, ap.offering_type
        ORDER BY school, c.degree_level, ap.offering_type""")


def unresolved():
    """Programs without a verified owning school (should be none) and reference entries still to confirm."""
    return {"programs": db.fetch_all("SELECT * FROM v_unresolved_program_mappings ORDER BY program_name"),
            "reference": db.fetch_all("SELECT * FROM academic_reconciliation ORDER BY reference_program")}
