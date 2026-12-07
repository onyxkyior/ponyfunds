"""Checks the team's 39-opportunity seed sheet end to end in a TEST database.

    PONY_ROOT_PASSWORD=... python tests/test_verified_catalog.py

Runs the one-command setup into "ponyfunds_vc_test" (login "pf_vc_app"), then checks: all 39 rows load with
every field preserved and blanks kept unknown, re-importing creates no duplicates, the search filters
(joins), the detail view, the graduate-student question and the other chat questions (SQL, safety check,
read-only run, links, statuses kept apart), the Explorer chat, and the Knowledge Assistant context.
"""
import csv
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEST_DB, TEST_USER = "ponyfunds_vc_test", "pf_vc_app"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail and not ok else ""), flush=True)


secrets_out = Path(tempfile.mkdtemp()) / "secrets.toml"
env = {**os.environ, "PONY_SETUP_SECRETS_OUT": str(secrets_out), "PONY_APP_USER": TEST_USER,
       "PONY_DB_NAME": TEST_DB, "PONY_DEMO_PASSWORD": "Test-Demo-Password-123", "ANTHROPIC_API_KEY": "",
       "PONY_DATASET": "verified"}
env.pop("PONYFUNDS_SECRETS", None)
run = subprocess.run([sys.executable, str(ROOT / "scripts" / "setup_local.py"), "--yes"], env=env,
                     capture_output=True, text=True, timeout=600)
check("setup_local.py loads the verified dataset", run.returncode == 0 and "verified real opportunities" in run.stdout,
      run.stdout[-600:] + run.stderr[-800:])
if run.returncode != 0:
    sys.exit(1)
os.environ["PONYFUNDS_SECRETS"] = str(secrets_out)
os.environ["PONY_DATASET"] = "verified"
sys.path.insert(0, str(ROOT))
from pony import assistant, db, demo_data, details, importer, repo, smart_search, sql_chat  # noqa: E402

assert db.fetch_one("SELECT DATABASE() AS d")["d"] == TEST_DB

from pony import seed, ui  # noqa: E402

SEED = list(csv.DictReader(open(ROOT / "data" / "pony_funds_smu_seed.csv", encoding="utf-8-sig")))
template = next(csv.reader(open(ROOT / "data" / "import_template.csv", encoding="utf-8-sig")))
imp_rows, det_rows = seed.convert(SEED, template)
N = len(SEED)
by_key = {r["opportunity_id"]: r for r in SEED}
HIDDEN = set(seed.NOT_FUNDING)            # ordinary jobs: kept as source records, left out of student search
SHOWN = [r for r in SEED if r["opportunity_id"] not in HIDDEN]


def counts():
    return db.fetch_one("""SELECT (SELECT COUNT(*) FROM scholarships) AS s, (SELECT COUNT(*) FROM listing_details) AS d,
        (SELECT COUNT(*) FROM scholarship_levels) AS l, (SELECT COUNT(*) FROM award_criteria) AS c,
        (SELECT COUNT(*) FROM scholarship_schools) AS ss, (SELECT COUNT(*) FROM scholarship_programs) AS sp,
        (SELECT COUNT(*) FROM scholarship_interests) AS si""")


# ---- 1. The seed sheet and its conversion ----
check("seed sheet has 39 opportunities with unique ids PF-001..PF-039",
      N == 39 and sorted(by_key) == [f"PF-{i:03d}" for i in range(1, 40)], N)
check("converted import CSV uses exactly the template's headers", all(list(r) == template for r in imp_rows))
check("converted files are in sync with the seed (data/seed_import.csv, data/seed_details.csv)",
      (ROOT / "data" / "seed_import.csv").read_text(encoding="utf-8") == seed.to_csv_text(imp_rows)
      and (ROOT / "data" / "seed_details.csv").read_text(encoding="utf-8") == seed.to_csv_text(det_rows))

# ---- 2. What setup loaded: all 39, every field preserved, blanks kept unknown ----
c0 = counts()
check("database holds exactly the 39 seed opportunities and no fictional ones",
      c0["s"] == N and c0["d"] == N and db.fetch_one("SELECT COUNT(*) AS n FROM scholarships WHERE is_sample = 1")["n"] == 0, c0)
rows = {r["source_key"]: r for r in db.fetch_all(
    "SELECT s.*, d.* FROM scholarships s JOIN listing_details d ON d.scholarship_id = s.scholarship_id")}
check("every seed id is in the database exactly once", sorted(rows) == sorted(by_key))
bad = []
for k, r in by_key.items():
    d = rows[k]
    amt = None if d["award_amount"] is None else f"{d['award_amount']:.0f}"
    exp = {"title": r["title"], "provider": r["provider"], "info_url": r["official_url"],
           "opportunity_type": r["funding_type"], "funding_use": r["funding_use"],
           "eligible_levels_source": r["eligible_levels"], "eligibility_text": r["eligibility"] or None,
           "application_route": r["application_route"] or None, "cycle": r["cycle"] or None,
           "cycle_status": r["cycle_status"], "cycle_notes": r["eligibility_and_cycle_notes"] or None,
           "supporting_urls": r["supporting_urls"] or None, "amount_terms": r["amount_terms"] or None}
    got = {key: d[key] for key in exp}
    got_dates = (str(d["deadline"]) if d["deadline"] else "", str(d["opens_on"]) if d["opens_on"] else "",
                 str(d["checked_on"]))
    if got != exp or amt != (r["amount_usd"] or None) or got_dates != (r["deadline"], r["opens_on"], r["checked_on"]):
        bad.append(k)
check("every field matches the seed (links, eligibility, route, cycle, status, notes, amounts, dates)", not bad, bad)
check("blank amounts stay NULL (unknown), never 0",
      sum(1 for r in rows.values() if r["award_amount"] is None) == sum(1 for r in SEED if not r["amount_usd"]))
check("blank deadlines and open dates stay NULL",
      sum(1 for r in rows.values() if r["deadline"] is None) == sum(1 for r in SEED if not r["deadline"])
      and sum(1 for r in rows.values() if r["opens_on"] is None) == sum(1 for r in SEED if not r["opens_on"]))
check("eligibility restrictions are also stored as Eligibility criteria rows", db.fetch_one(
    "SELECT COUNT(DISTINCT scholarship_id) AS n FROM award_criteria WHERE criterion_type = 'Eligibility'")["n"] == N)

# ---- 3. Importing the same data again creates no duplicates ----
text_imp, text_det = seed.to_csv_text(imp_rows), seed.to_csv_text(det_rows)
r1 = importer.run_import(text_imp, dataset="real")
r2 = importer.run_import(text_imp, dataset="real", update_existing=True)
d1 = details.load(text_det)
check("second import adds 0 and skips all 39 as already in the catalog",
      r1["added"] == 0 and len(r1["skipped_duplicates"]) == N, (r1["added"], len(r1["skipped_duplicates"])))
check("import with update changes rows in place (0 added, 39 updated)", r2["added"] == 0 and r2["updated"] == N)
check("details load again and match all 39", d1["matched"] == N and not d1["unmatched"])
check("row counts unchanged after importing twice", counts() == c0, (counts(), c0))
run2 = subprocess.run([sys.executable, str(ROOT / "scripts" / "import_seed.py")], capture_output=True, text=True,
                      env={**os.environ}, timeout=300)
check("scripts/import_seed.py (the one-command import) runs again with no duplicates",
      run2.returncode == 0 and "Added 0 listings" in run2.stdout and counts() == c0, run2.stdout[-400:] + run2.stderr[-400:])
again = demo_data.load_verified_catalog()
check("Reset demo reload also leaves counts unchanged", counts() == c0 and again[0]["added"] == 0)
check("a details row with a bad status is refused and nothing changes",
      details.load(text_det.replace(",open,", ",maybe,", 1))["errors"] and counts() == c0)

# ---- 4. Funding review: jobs stay in the database but not in student search or chats ----
check("funding review hides exactly PF-013, PF-016, PF-019 (hourly or paid-for-work jobs)",
      HIDDEN == {"PF-013", "PF-016", "PF-019"})
hid = {r["source_key"]: r for r in rows.values() if r["shown_to_students"] == 0}
check("the 3 hidden records are still stored, each with a reason", set(hid) == HIDDEN and all(r["review_note"] for r in hid.values()))
everything = repo.search_catalog(include_past=True, include_not_funding=True)
check("admin-style search with include_not_funding sees all 39", len(everything) == N)

# ---- 5. Search and filters (joins) ----
all_open_deadline = repo.search_catalog()
past = sum(1 for r in SHOWN if r["deadline"] and r["deadline"] < str(__import__("datetime").date.today()))
check("default search hides only past deadlines and the 3 jobs",
      len(all_open_deadline) == len(SHOWN) - past, (len(all_open_deadline), len(SHOWN), past))
shown_all = repo.search_catalog(include_past=True)
check("'include past deadlines' shows the 36 funding opportunities and none of the jobs",
      len(shown_all) == 36 and not ({r["source_key"] for r in shown_all} & HIDDEN))
acc = repo.search_catalog(app_statuses=repo.ACCEPTING_NOW, include_past=True)
check("status filter 'open' = rows the seed marks open",
      sorted(r["source_key"] for r in acc) == sorted(r["opportunity_id"] for r in SHOWN if r["cycle_status"] == "open"))
for st_ in ("upcoming", "closed", "recurring_unconfirmed", "unknown"):
    got = repo.search_catalog(app_statuses=[st_], include_past=True)
    check(f"status filter '{st_}' matches the seed", len(got) == sum(1 for r in SHOWN if r["cycle_status"] == st_))
tu = repo.search_catalog(tuition_only=True, include_past=True)
check("tuition filter returns only rows whose source says tuition", tu and all(r["helps_with_tuition"] == "Yes" for r in tu))
grad = repo.search_catalog(levels=repo.filter_levels("Graduate"), student_status="Continuing", include_past=True)
check("Graduate filter includes graduate, doctoral, and professional listings",
      {"PF-001", "PF-002", "PF-003", "PF-009", "PF-038"} <= {r["source_key"] for r in grad})
check("Graduate filter excludes undergraduate-only listings", not ({"PF-033", "PF-036"} & {r["source_key"] for r in grad}))
cox = repo.search_catalog(school_id=next(s["school_id"] for s in repo.schools() if s["school_code"] == "COX"), include_past=True)
check("school filter keeps university-wide awards and Cox's own, drops other schools' only",
      "PF-004" in {r["source_key"] for r in cox} and "PF-028" not in {r["source_key"] for r in cox})
one = repo.search_catalog(text="Travel Grant")
check("keyword search finds the Graduate Student Travel Grant", [r["source_key"] for r in one] == ["PF-003"],
      [r["title"] for r in one])
det = repo.get_listing(one[0]["scholarship_id"])
html_ = ui.details_html(det)
check("detail view shows who can apply, what it pays for, status, how to apply, notes, and links",
      all(x in html_ for x in ("Who can apply", "Conference travel", "Accepting applications", "How to apply",
                               "confirm Cox participation", "Official source", "Supporting page 1")))

# ---- 6. The chat: the graduate question and the current-student questions (no API key) ----
res = sql_chat.ask("What funding can I apply for as a current SMU graduate student?")
exp_grad = {k for k, r in by_key.items() if any(x in r["eligible_levels"] for x in ("Graduate", "Doctoral", "Professional"))
            and r["eligible_levels"] not in ("Program-specific", "Student organization") and k not in HIDDEN}
got_grad = {rows_by["source_key"] for rows_by in [next(v for v in rows.values() if v["title"] == r["Opportunity"])
                                                   for r in res["rows"]]}
check("graduate question returns every graduate/doctoral/professional opportunity in the seed",
      res["status"] == "ok" and got_grad == exp_grad, sorted(got_grad ^ exp_grad))
s_ = res["summary"]
check("graduate answer groups 'accepting applications' apart from unconfirmed and unknown cycles",
      s_.index("Accepting applications now") < s_.index("cycle is unconfirmed") < s_.index("Cycle status unknown"))
check("graduate answer says why each may fit and links each official source",
      s_.count("may fit because") == len(res["rows"]) and s_.count("](https://") == len(res["rows"]))
check("graduate answer never lists an undergraduate-only award", "Pell" not in s_ and "Goldwater" not in s_)
for i, qtext in enumerate(sql_chat.CURRENT_STUDENT_QUESTIONS[1:], start=2):
    r = sql_chat.ask(qtext)
    check(f"Q{i} runs through the safety check and read-only run, with links",
          r["status"] == "ok" and r["source"] == "demo" and "](https://" in (r["summary"] or ""), r.get("message"))
r4 = sql_chat.ask(sql_chat.CURRENT_STUDENT_QUESTIONS[3])
check("'accepting now' lists only status 'open'", all(x["Status"] == "open" for x in r4["rows"])
      and "not the same as closed" in r4["summary"])
check("empty results say 'couldn't verify', not invent", sql_chat._summarize_open([], []).startswith("I couldn't verify")
      and sql_chat._summarize_grad([], []).startswith("I couldn't verify"))
rt = sql_chat.ask(sql_chat.CURRENT_STUDENT_QUESTIONS[2])
check("tuition question covers the 36 funding opportunities and never the 3 jobs",
      len(rt["rows"]) == 36 and not any(x in rt["summary"] for x in ("Undergraduate Research Assistantship",
                                                                     "Hamilton", "Hegi ACCESS")))
check("listing_details is readable by the read-only chat login", sql_chat.run_readonly(sql_chat.check_sql(
    "SELECT s.title, d.cycle_status FROM scholarships s JOIN listing_details d ON d.scholarship_id = s.scholarship_id"))[1])
check("Ask the Catalog still refuses account tables", sql_chat.safety_test(0)[3])

# ---- 7. Explorer chat and Knowledge Assistant ----
lk = smart_search.lookups()
a = smart_search.answer("I'm a current SMU graduate student, what funding can I apply for?", use_llm=False, lk=lk)
check("Explorer chat understands 'current graduate student'",
      a["filters"]["level_group"] == "Graduate" and a["rows"] and all(
          set((r["level_codes"] or "").split(";")) & {"Graduate", "Masters", "Professional", "PhD"} for r in a["rows"]))
b = smart_search.answer("what's accepting applications now?", use_llm=False, lk=lk)
check("Explorer chat 'accepting applications now' uses the recorded status",
      b["rows"] and all(r["cycle_status"] == "open" for r in b["rows"]))
jb = smart_search.answer("paid research job or internship for undergrads", use_llm=False, lk=lk)
check("Explorer chat never returns the 3 hidden jobs", not ({r.get("source_key") for r in jb["rows"]} & HIDDEN))
ctx = assistant._listing_context(repo.search_catalog(text="Emergency"))
check("Knowledge Assistant context carries status, route, and official link",
      "application status: open" in ctx and "official source: https://" in ctx)

n = sum(RESULTS)
print(f"\n{n}/{len(RESULTS)} checks passed on {TEST_DB}")
sys.exit(0 if n == len(RESULTS) else 1)
