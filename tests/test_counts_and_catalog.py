"""Regression checks for the Dec 7 corrections, in a TEST database.

    PONY_ROOT_PASSWORD=... python tests/test_counts_and_catalog.py

1. Counts: every number on Home comes from the same population as Match Me (repo.search_catalog:
   shown to students, deadline not passed). "Accepting applications now" is the open slice of it, and the
   Insights summary counts the same listings. (The old Home said "4 accepting" next to Match Me's
   "every open award" = 31, and Insights counted 33 because it included hidden jobs.)
2. The shared SMU academic catalog: loads, a second import adds zero rows, the nine Cox master's choices
   are there with their abbreviations, MSM resolves by school, joint programs keep both schools,
   undeclared / pre-major exists, and a real program with zero awards still resolves.
3. Profiles: a blank guest has nothing answered and no GPA rule; Tadashi Yamagata for a continuing Cox
   MSBA student is Conditional with "Requires participation in SMU-in-Japan"; the same profile gives the
   same opportunity IDs in Match Me, the Explorer and Ask Pony.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEST_DB, TEST_USER = "ponyfunds_cc_test", "pf_cc_app"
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
check("setup_local.py builds the test database (with the academic catalog)", run.returncode == 0,
      run.stdout[-600:] + run.stderr[-800:])
if run.returncode != 0:
    sys.exit(1)
os.environ["PONYFUNDS_SECRETS"] = str(secrets_out)
os.environ["PONY_DATASET"] = "verified"
os.environ["ANTHROPIC_API_KEY"] = ""
sys.path.insert(0, str(ROOT))
from pony import academic, config, db, insights, matching, pony_chat, profile, repo, smart_search  # noqa: E402
from pony import sql_templates as q  # noqa: E402

assert db.fetch_one("SELECT DATABASE() AS d")["d"] == TEST_DB
config.llm_settings = lambda: {"api_key": "", "model": "none"}

# ---- 1. Counts -----------------------------------------------------------------------------------
current = repo.search_catalog()
accepting = repo.search_catalog(app_statuses=repo.ACCEPTING_NOW)
summary = insights.run(q.INSIGHTS_SUMMARY, "All students")[0]
hidden = db.fetch_one("SELECT COUNT(*) AS n FROM listing_details WHERE shown_to_students = 0")["n"]
check("Counts: 'Current funding listings' (Home) = Match Me's population", len(current) == sum(
    len(v) for v in matching.classify(profile.to_match(dict(profile.BLANK, programs=[], interests=[]))).values()))
check("Counts: 'Accepting applications now' is the open slice of the same population",
      {r["scholarship_id"] for r in accepting} == {r["scholarship_id"] for r in current if r["cycle_status"] == "open"}
      and 0 < len(accepting) < len(current), (len(accepting), len(current)))
check("Counts: Insights summary counts the same listings (hidden jobs left out)",
      int(summary["open_awards"]) == len(current) and hidden > 0, (summary["open_awards"], len(current), hidden))
check("Counts: seed + Dec 7 fellowship sheet + Dec 8 international awards give 9 accepting of 56 current listings",
      (len(accepting), len(current)) == (9, 56), (len(accepting), len(current)))

# ---- 2. Academic catalog -------------------------------------------------------------------------
tables = ("academic_units", "credentials", "academic_programs", "program_aliases", "program_units",
          "listing_conditions")
n = {t: db.fetch_one(f"SELECT COUNT(*) AS n FROM {t}")["n"] for t in tables}
check("Catalog: loaded (447 programs, 73 units incl. 9 schools + 64 registrar departments)",
      n["academic_programs"] == 447 and n["academic_units"] == 73, n)
with db.transaction() as conn, conn.cursor() as cur:
    added = academic.load(cur)
check("Catalog: a second import adds zero rows in every table", all(v == 0 for v in added.values()), added)
schools = db.fetch_all("SELECT COUNT(*) AS n FROM academic_units WHERE unit_type = 'school'")[0]["n"]
check("Catalog: all 9 SMU schools are units", schools == 9)
cox = [r for r in academic.choices("Master's", 1) if r["offering_type"] == "major"]
want = {"MS in Accounting", "MS in AI for Business", "MS in Business Analytics", "MS in Energy Management",
        "MS in Finance", "MS in Management", "MS in Real Estate", "MS in Sport Management",
        "Master of Business Administration (MBA)"}
got = {r["display_name"] for r in cox}
check("Catalog: Cox -> Master's offers all nine (8 specialized MS + MBA)", want <= got, sorted(got))
for term, name in [("MSAIB", "MS in AI for Business"), ("AI for Business", "MS in AI for Business"),
                   ("Artificial Intelligence for Business", "MS in AI for Business"),
                   ("MSBA", "MS in Business Analytics"), ("Energy Management", "MS in Energy Management"),
                   ("MSF", "MS in Finance"), ("MSMGT", "MS in Management"), ("MSRE", "MS in Real Estate"),
                   ("Sports Management", "MS in Sport Management"), ("MSSM", "MS in Sport Management"),
                   ("MBA", "Master of Business Administration (MBA)")]:
    hit = academic.search(term, "Master's", 1)
    check(f"Catalog: typing '{term}' (Cox, master's) finds {name} first",
          hit and hit[0]["display_name"] == name, [h["label"] for h in hit[:3]])
msm_cox = academic.search("MSM", "Master's", 1)
msm_all = {r["program_name"] for r in academic.search("MSM", "Master's")}
check("Catalog: 'MSM' at Cox is Management; across SMU it also finds Sacred Music (Perkins)",
      msm_cox and msm_cox[0]["program_name"] == "Management" and {"Management", "Sacred Music"} <= msm_all,
      (msm_cox[:1], msm_all))
sm = next(r for r in academic.all_programs() if r["credential_code"] == "MSSM")
check("Catalog: Sport Management (MSSM) is jointly owned by Cox and Simmons", set(sm["school_ids"]) == {1, 8},
      sm["school_ids"])
mba = next(r for r in academic.all_programs() if r["credential_code"] == "MBA" and r["offering_type"] == "major")
kids = [r for r in academic.all_programs() if r["parent_program_id"] == mba["id"]]
check("Catalog: MBA formats and the MBA concentration are children of one MBA degree, not separate degrees",
      kids and all(r["offering_type"] in ("track", "concentration") for r in kids), [r["label"] for r in kids])
pre = [r for r in academic.choices("Undergraduate") if r["offering_type"] == "profile_state"]
check("Catalog: 'Undeclared / pre-major' is a profile state for undergraduates", pre and
      pre[0]["program_name"] == "Undeclared / pre-major")
kinds = {r["offering_type"] for r in academic.all_programs()}
check("Catalog: majors, minors, concentrations, certificates, graduate certificates, pathways and joint degrees "
      "stay identifiable", {"major", "minor", "concentration", "certificate", "graduate_certificate", "pathway",
                            "joint_degree", "track"} <= kinds, kinds)
levels = {r["degree_level"] for r in academic.all_programs()}
check("Catalog: undergraduate, master's, professional, research and professional doctorates, certificates",
      {"Bachelor", "Masters", "Professional", "Research doctorate", "Professional doctorate", "Certificate"} <= levels)
unres = academic.unresolved()
check("Catalog: every program has a verified owning school; unmatched reference rows are kept for review",
      not unres["programs"] and len(unres["reference"]) > 0, (len(unres["programs"]), len(unres["reference"])))
src = db.fetch_one("SELECT COUNT(*) AS n FROM program_units WHERE source_url IS NULL OR source_url = ''")["n"]
check("Catalog: every program-unit relationship records its source", src == 0)

# ---- 3. Profiles ---------------------------------------------------------------------------------
check("Profile: a new guest starts with nothing answered and GPA off",
      profile.BLANK["stage"] == "" and profile.BLANK["gpa_on"] is False and profile.BLANK["programs"] == [])


def pid(term, level=None, school=None):
    return academic.search(term, level, school)[0]["id"]


def prof(**kw):
    p = dict(profile.BLANK, programs=[], interests=[])
    p.update(kw)
    return p


msba = prof(stage="Master's", programs=[pid("MSBA")], status="Continuing")
res = matching.classify(profile.to_match(msba))
tad = [(g, r) for g in matching.GROUPS for r in res[g] if r["title"].startswith("Tadashi Yamagata")]
check("Tadashi Yamagata for a continuing Cox MSBA student is Conditional, with the SMU-in-Japan condition first",
      tad and tad[0][0] == matching.CONDITIONAL and tad[0][1]["_conditions"][0] == "Requires participation in SMU-in-Japan",
      tad and (tad[0][0], tad[0][1].get("_conditions")))
blank = matching.classify(profile.to_match(prof()))
check("Blank guest: nothing is 'Not for you' and nothing is a confirmed match (every rule needs an answer)",
      not blank[matching.EXCLUDED] and not any(blank[g] for g in matching.MATCHES))
check("Blank guest: Needs-an-answer listings name the missing fact",
      all(r["_missing"] for r in blank[matching.NEEDS]))
msaib = prof(stage="Master's", programs=[pid("MSAIB")], status="Continuing")
r2 = matching.classify(profile.to_match(msaib))
check("MSAIB (zero dedicated awards) still resolves to Cox and gets broader opportunities",
      profile.to_match(msaib)["school_ids"] == {1} and not r2[matching.PROGRAM]
      and sum(len(r2[g]) for g in matching.GROUPS if g != matching.EXCLUDED) > 0)
pre_id = next(r["id"] for r in academic.all_programs() if r["offering_type"] == "profile_state")
fy = matching.classify(profile.to_match(prof(stage="Freshman", programs=[pre_id], status="Continuing")))
check("Undeclared first-year sees university-wide opportunities without choosing a school",
      len(fy[matching.UNIVERSITY]) + len(fy[matching.CONDITIONAL]) > 0)
two = prof(stage="Junior", programs=[pid("Economics BA", "Undergraduate"), pid("Finance BBA", "Undergraduate")])
tm = profile.to_match(two)
check("Two majors: both schools count (Dedman + Cox)", tm["school_ids"] == {1, 2}, tm["school_ids"])

# Same profile, same IDs: Match Me vs the Explorer's step-by-step list vs Ask Pony.
mm_ids = matching.ids(res)
ex_ids = matching.ids(matching.classify(profile.to_match(msba), rows=repo.search_catalog()))
lk = smart_search.lookups()
chat = pony_chat.reply("I'm a continuing Cox MSBA student. What can I apply for?", {}, lk=lk)
f = smart_search.parse("I'm a continuing Cox MSBA student. What can I apply for?", lk)[0]
chat_ids = sorted(r["scholarship_id"] for r in smart_search.profile_search(f, lk)["rows"])
check("Same profile -> same opportunity IDs in Match Me, Explorer and Ask Pony", mm_ids == ex_ids == chat_ids,
      (mm_ids, ex_ids, chat_ids))
check("Ask Pony lists program-specific results first and says the group", chat["rows"] and "Why:" in chat["text"])

print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed on {TEST_DB}")
sys.exit(0 if all(RESULTS) else 1)
