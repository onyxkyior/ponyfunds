"""Round 3 checks against a real TEST database: the one-command setup, schema rules, both CRUD workflows
with their triggers, Insights numbers, the model, smart search, Match Me, Ask the Catalog without a key,
the knowledge assistant's retrieval, and the demo reset.

    PONY_ROOT_PASSWORD=... python tests/test_features.py          (MySQL root password)
Options: PONY_DB_HOST, PONY_DB_PORT, PONY_ROOT_USER. The test database is always "ponyfunds_t3_test"
and the test login "pf_t3_app", so your real database and login are never touched.
"""
import os
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEST_DB, TEST_USER = "ponyfunds_t3_test", "pf_t3_app"
DEMO_PW = "Test-Demo-Password-123"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail and not ok else ""), flush=True)


# ---- 1. The one-command setup, run exactly as a student would (but into the test database) ----
secrets_out = Path(tempfile.mkdtemp()) / "secrets.toml"
env = {**os.environ, "PONY_SETUP_SECRETS_OUT": str(secrets_out), "PONY_APP_USER": TEST_USER,
       "PONY_DB_NAME": TEST_DB, "PONY_DEMO_PASSWORD": DEMO_PW, "ANTHROPIC_API_KEY": "",
       "PONY_DATASET": "classic"}  # these checks use the fictional sample catalog
os.environ["PONY_DATASET"] = "classic"
env.pop("PONYFUNDS_SECRETS", None)
run = subprocess.run([sys.executable, str(ROOT / "scripts" / "setup_local.py"), "--yes"], env=env,
                     capture_output=True, text=True, timeout=600)
check("setup_local.py finishes without errors", run.returncode == 0 and "All set!" in run.stdout,
      run.stdout[-800:] + run.stderr[-1500:])
if run.returncode != 0:
    print(run.stdout, run.stderr)
    sys.exit(1)
text = secrets_out.read_text()
check("setup wrote a settings file with the app's own login, a cookie key, and no API key",
      f'user = "{TEST_USER}"' in text and 'cookie_key = "' in text and 'anthropic_api_key = ""' in text)
check("setup output never prints the MySQL root password",
      os.environ.get("PONY_ROOT_PASSWORD", "x-not-set") not in run.stdout or not os.environ.get("PONY_ROOT_PASSWORD"))

os.environ["PONYFUNDS_SECRETS"] = str(secrets_out)
sys.path.insert(0, str(ROOT))
import pymysql  # noqa: E402
import streamlit_authenticator as stauth  # noqa: E402

from pony import assistant, config, db, demo_data, insights, matching, repo, smart_search, sql_chat  # noqa: E402
from pony import sql_templates as q  # noqa: E402

assert config.mysql_settings()["database"] == TEST_DB
print(f"Database: {TEST_DB} on {db.fetch_one('SELECT VERSION() AS v')['v']}")

# ---- 2. What setup built ----
tables = {r["t"] for r in db.fetch_all(
    "SELECT table_name AS t FROM information_schema.tables WHERE table_schema = %s", (TEST_DB,))}
need = {"users", "schools", "programs", "class_levels", "funding_types", "interests", "scholarships",
        "scholarship_levels", "scholarship_schools", "scholarship_programs", "scholarship_interests", "award_criteria",
        "saved_scholarships", "suggestions", "user_interests", "listing_changes", "application_status_history",
        "v_listing_engagement"}
check("all tables and the view exist", need <= tables, need - tables)
trig = {r["t"] for r in db.fetch_all("SELECT trigger_name AS t FROM information_schema.triggers "
                                     "WHERE trigger_schema = %s", (TEST_DB,))}
NO_TRIGGERS = os.environ.get("PONY_TEST_NO_TRIGGERS") == "1"
if NO_TRIGGERS:
    # Act like a hosted MySQL that refuses CREATE TRIGGER: drop them, so the app's own backup
    # (pony/history.py) must write exactly the same history. Every check below then tests that backup.
    from pony import history
    for t in history.TRIGGERS:
        with db.transaction() as c, c.cursor() as cur:
            cur.execute(f"DROP TRIGGER IF EXISTS {t}")
    history.forget()
    check("no-trigger mode: triggers removed, the app's backup history is in charge",
          not db.fetch_all("SELECT trigger_name FROM information_schema.triggers WHERE trigger_schema = %s", (TEST_DB,)))
else:
    check("all five triggers exist", {"trg_listing_added", "trg_listing_edited", "trg_listing_deleted", "trg_saved_added",
                                      "trg_saved_status_changed"} <= trig, trig)
users = {r["username"]: r for r in db.fetch_all("SELECT username, role, password_hash FROM users")}
check("admin logins jessica and raissa exist", users.get("jessica", {}).get("role") == "admin"
      and users.get("raissa", {}).get("role") == "admin")
check("demo student maya exists", users.get("maya", {}).get("role") == "student")
import bcrypt  # noqa: E402
check("demo password works for jessica (stored only as a bcrypt hash)",
      bcrypt.checkpw(DEMO_PW.encode(), users["jessica"]["password_hash"].encode())
      and DEMO_PW not in users["jessica"]["password_hash"])
n_listings = db.fetch_one("SELECT COUNT(*) n FROM scholarships")["n"]
N_REAL = sum(1 for _ in open(ROOT / "data" / "smu_official_scholarships.csv", encoding="utf-8")) - 1
N_ALL = 49 + N_REAL
check("49 fictional sample listings loaded, all marked as samples",
      db.fetch_one("SELECT COUNT(*) n FROM scholarships WHERE is_sample = 1")["n"] == 49, n_listings)
check(f"{N_REAL} real SMU listings loaded, none marked as samples, each with an official SMU source link",
      db.fetch_one("SELECT COUNT(*) n FROM scholarships WHERE is_sample = 0 AND info_url LIKE %s", ("https://www.smu.edu/%",))["n"]
      == N_REAL == n_listings - 49, n_listings)
check("demo students saved only sample listings (no made-up activity on real awards)",
      db.fetch_one("""SELECT COUNT(*) n FROM saved_scholarships ss JOIN scholarships s
                      ON s.scholarship_id = ss.scholarship_id WHERE s.is_sample = 0""")["n"] == 0)
check("17 demo students with saved awards", db.fetch_one("SELECT COUNT(*) n FROM users WHERE role='student'")["n"] == 17
      and db.fetch_one("SELECT COUNT(*) n FROM saved_scholarships")["n"] > 30)
check("change log starts empty", db.fetch_one("SELECT COUNT(*) n FROM listing_changes")["n"] == 0)
soonest = db.fetch_one("SELECT MIN(deadline) d FROM scholarships WHERE deadline >= CURDATE()")["d"]
check("sample deadlines are moved so the soonest is 5 days away (demo of 'closing soon')",
      (soonest - date.today()).days == demo_data.FIRST_DEADLINE_IN_DAYS, soonest)
check("demo student activity: every saved status fits the award's consideration method",
      db.fetch_one("""SELECT COUNT(*) n FROM saved_scholarships ss JOIN scholarships s USING (scholarship_id)
                      WHERE (ss.status IN ('Applying','Applied') AND s.consideration_method <> 'Separate application')
                         OR (ss.status = 'Applied for admission' AND s.consideration_method <> 'Automatic with admission')
                         OR (ss.status = 'Contacted department' AND s.consideration_method <> 'Department nomination')""")["n"] == 0)

# ---- 3. Database rules (constraints) ----
def fails(sql, params=()):
    try:
        with db.transaction() as c, c.cursor() as cur:
            cur.execute(sql, params)
        return False
    except pymysql.err.MySQLError:
        return True


maya = repo.user_by_username("maya")["user_id"]
any_id = db.fetch_one("SELECT MIN(scholarship_id) i FROM scholarships")["i"]
check("CHECK constraint: a negative award amount is refused",
      fails("UPDATE scholarships SET award_amount = -5 WHERE scholarship_id = %s", (any_id,)))
check("FOREIGN KEY: saving a listing that doesn't exist is refused",
      fails("INSERT INTO saved_scholarships (user_id, scholarship_id) VALUES (%s, 999999)", (maya,)))
check("UNIQUE: the same student can't save the same listing twice",
      fails("INSERT INTO saved_scholarships (user_id, scholarship_id) SELECT user_id, scholarship_id "
            "FROM saved_scholarships WHERE user_id = %s LIMIT 1", (maya,)))
check("ENUM: an unknown saved status is refused",
      fails("UPDATE saved_scholarships SET status = 'Won' WHERE user_id = %s", (maya,)))
check("UNIQUE: duplicate usernames are refused",
      fails("INSERT INTO users (username, email, display_name, password_hash, role) "
            "VALUES ('maya', 'x@y.edu', 'X', 'x', 'student')"))

# ---- 4. CRUD workflow 1: admin listings, with the change-log triggers ----
admin = repo.user_by_username("jessica")["user_id"]
sch = {s["school_code"]: s["school_id"] for s in repo.schools()}
rec = {"title": "T3 Test Award", "provider": "Test Provider", "funding_type": "Grant", "description": "Test.",
       "award_amount": 1234, "deadline": date(2030, 1, 1), "student_status": "Both",
       "consideration_method": "Separate application", "admission_trigger": None, "nominator": None,
       "info_url": "https://example.edu/t3", "application_url": None, "eligibility_status": "Confirmed",
       "admin_school_id": sch["COX"], "is_sample": 0, "levels": ["Junior"], "school_ids": [], "program_ids": [],
       "tags": [], "criteria": []}
try:
    new_id = repo.admin_create_listing(admin, rec)
    created = True
except Exception as e:  # show the reason
    created, new_id = False, None
    print("create error:", repr(e))
check("Admin Create: listing added", created and repo.get_listing(new_id)["title"] == "T3 Test Award")
log = insights.change_log(5)
check("Trigger logs the add, naming the admin who did it",
      log and log[0]["action"] == "Added" and log[0]["changed_by"] == "Jessica" and log[0]["scholarship_id"] == new_id, log[:1])
repo.admin_update_listing(admin, new_id, {**rec, "award_amount": 2000, "deadline": date(2030, 2, 1)})
log = insights.change_log(1)[0]
check("Admin Update + trigger logs exactly what changed", log["action"] == "Edited" and "$1,234 -> $2,000"
      in log["details"] and "2030-01-01 -> 2030-02-01" in log["details"], log)
repo.save_listing(maya, new_id)
deleted, saves = repo.admin_delete_listing(admin, new_id)
check("Admin Delete: listing gone and its student save removed with it (ON DELETE CASCADE)",
      deleted == 1 and saves == 1 and repo.get_listing(new_id) is None
      and db.fetch_one("SELECT COUNT(*) n FROM saved_scholarships WHERE scholarship_id = %s", (new_id,))["n"] == 0)
check("Trigger logs the delete, and the history outlives the listing",
      insights.change_log(1)[0]["action"] == "Deleted")
try:
    repo.admin_create_listing(maya, {**rec, "title": "Not allowed"})
    check("a student cannot create listings", False)
except repo.NotAllowed:
    check("a student cannot create listings", True)

# ---- 5. CRUD workflow 2: student applications, with history ----
sep = db.fetch_one("SELECT scholarship_id FROM scholarships WHERE consideration_method='Separate application' "
                   "AND scholarship_id NOT IN (SELECT scholarship_id FROM saved_scholarships WHERE user_id=%s) "
                   "AND (deadline IS NULL OR deadline >= CURDATE()) LIMIT 1", (maya,))["scholarship_id"]
saved_id = repo.save_listing(maya, sep)
check("Student Create: save a listing", any(r["saved_id"] == saved_id for r in repo.my_saved(maya)))
repo.update_saved(maya, saved_id, "Applying", "Asked for a letter")
repo.update_saved(maya, saved_id, "Applied", "Submitted")
row = next(r for r in repo.my_saved(maya) if r["saved_id"] == saved_id)
check("Student Read + Update: status and note stored", row["status"] == "Applied" and row["notes"] == "Submitted")
hist = repo.my_history(maya).get(saved_id, [])
check("Trigger records the application history Saved -> Applying -> Applied",
      [h[1] for h in hist] == ["Saved", "Applying", "Applied"], hist)
other = repo.user_by_username("demo.student01")["user_id"]
check("Another student cannot change maya's record", repo.update_saved(other, saved_id, "Saved", "") == 0)
try:
    repo.delete_saved(other, saved_id)
    check("Another student cannot delete maya's record", False)
except repo.NotAllowed:
    check("Another student cannot delete maya's record", True)
auto = db.fetch_one("SELECT scholarship_id FROM scholarships WHERE consideration_method='Automatic with admission' "
                   "AND scholarship_id NOT IN (SELECT scholarship_id FROM saved_scholarships WHERE user_id=%s) "
                   "LIMIT 1", (maya,))["scholarship_id"]
sid2 = repo.save_listing(maya, auto)
try:
    repo.update_saved(maya, sid2, "Applying", "")
    refused = False
except ValueError:
    refused = True
repo.delete_saved(maya, sid2)
check("A status that doesn't fit the award ('Applying' to an automatic award) is refused", refused)
repo.delete_saved(maya, saved_id)
check("Student Delete: record removed, and its history goes with it",
      not any(r["saved_id"] == saved_id for r in repo.my_saved(maya))
      and db.fetch_one("SELECT COUNT(*) n FROM application_status_history WHERE saved_id=%s", (saved_id,))["n"] == 0)

# ---- 6. Insights numbers match independent counts ----
open_rows = repo.search_catalog()
data = insights.load("All students")
s = data["summary"][0]
check("Insights: open listings = catalog search count", int(s["open_awards"]) == len(open_rows))
check("Insights: listed amounts = sum of published amounts",
      float(s["published_total"]) == sum(float(r["award_amount"] or 0) for r in open_rows))
check("Insights: 'amount not published' counted, not guessed",
      int(s["amount_unknown"]) == sum(1 for r in open_rows if r["award_amount"] is None))
check("Insights: due-in-60-days matches",
      int(s["due_60_days"]) == sum(1 for r in open_rows if r["deadline"] and 0 <= (r["deadline"] - date.today()).days <= 60))
allsch = next(int(r["awards"]) for r in data["by_school"] if r["school"] == "Open to all SMU schools")
check("Insights: 'open to all schools' = listings with no school limits",
      allsch == sum(1 for r in open_rows if not r["school_ids"]))
check("Insights: amount bands add up to all open listings",
      sum(int(r["awards"]) for r in data["amount_bands"]) == len(open_rows))
check("Insights: process chart adds up", sum(int(r["awards"]) for r in data["by_method"]) == len(open_rows))
check("Insights: 'who runs it' adds up", sum(int(r["awards"]) for r in data["by_source"]) == len(open_rows))
total_saves = db.fetch_one("SELECT COUNT(*) n FROM saved_scholarships")["n"]
check("View v_listing_engagement: saves add up to the saved table",
      int(db.fetch_one("SELECT SUM(saves) n FROM v_listing_engagement")["n"]) == total_saves)
f = data["funnel"][0]
direct = db.fetch_one("""SELECT COUNT(*) a, SUM(ss.status IN ('Applying','Applied')) b, SUM(ss.status = 'Applied') c
                           FROM saved_scholarships ss JOIN scholarships s USING (scholarship_id)
                          WHERE s.consideration_method = 'Separate application'""")
check("Insights funnel matches a direct count", (int(f["on_a_list"]), int(f["started"]), int(f["applied"]))
      == (int(direct["a"]), int(direct["b"]), int(direct["c"])), (f, direct))
ug = insights.load("Undergraduates")
ug_rows = repo.search_catalog(levels=list(repo.UNDERGRAD_LEVELS))
check("Insights group filter (Undergraduates) matches the catalog search",
      int(ug["summary"][0]["open_awards"]) == len(ug_rows))
check("Insights group filter works in the two-part (UNION) school query",
      sum(int(r["awards"]) for r in ug["by_school"] if r["school"] == "Open to all SMU schools")
      == sum(1 for r in ug_rows if not r["school_ids"]))
w7 = insights.deadline_window("All students", 7)
check("Deadline window: 7-day list matches", len(w7) == sum(1 for r in open_rows if r["deadline"]
                                                         and 0 <= (r["deadline"] - date.today()).days <= 7) and w7)
story = insights.story(data)
check("Data story is written from the numbers", any(str(len(open_rows)) in line for line in story), story)
student_cols = {"username", "email", "notes", "user_id", "display_name"}
check("Public Insights never returns student-level columns",
      not any(student_cols & set(r) for v in data.values() for r in v))

# ---- 7. The model ----
pts = data["model_points"]
x = insights.features(pts)
l1, s1 = insights.kmeans(x, 3)
l2, s2 = insights.kmeans(x, 3)
check("k-means gives the same answer every run (fixed seed)", list(l1) == list(l2) and s1 == s2)
rows, groups = insights.group_awards(pts, 3)
check("k-means: 3 non-empty groups covering every award", len(groups) == 3 and sum(g["count"] for g in groups) == len(pts))
check("Groups are ordered by how soon they're due (Group A soonest)",
      [g["avg_days"] for g in groups] == sorted(g["avg_days"] for g in groups))
elbow = [v for _, v in insights.spread_by_k(x, 6)]
check("More groups -> tighter groups (elbow curve goes down)", all(a >= b - 1e-9 for a, b in zip(elbow, elbow[1:])))

# ---- 8. Smart search against the database ----
lk = smart_search.lookups()
a = smart_search.answer("im in msba and need funding for next semester", use_llm=False, lk=lk)
check("Search: 'im in msba...' finds the MSBA Incoming Merit Award first",
      a["rows"] and a["rows"][0]["title"] == "MSBA Incoming Merit Award", [r["title"] for r in a["rows"][:3]])
b = smart_search.answer("which gives the most money", previous=a["filters"], use_llm=False, lk=lk)
amts = [float(r["award_amount"]) for r in b["rows"] if r["award_amount"] is not None]
check("Search follow-up keeps MSBA and sorts by amount", b["filters"]["program"] == "MSBA" and amts == sorted(amts, reverse=True))
typo = smart_search.answer("fellowshps for reserch", use_llm=False, lk=lk)
right = smart_search.answer("fellowships for research", use_llm=False, lk=lk)
check("Search: misspelled query gives the same results as the correct one",
      [r["scholarship_id"] for r in typo["rows"]] == [r["scholarship_id"] for r in right["rows"]] and right["rows"])
check("Search: every result is a Fellowship when asked for fellowships",
      all(r["funding_type"] == "Fellowship" for r in right["rows"]))
e = smart_search.answer("fellowships for freshmen closing this week", use_llm=False, lk=lk)
check("Search with no exact match: says so, offers ways to widen, and labels broader suggestions",
      not e["rows"] and e["relaxations"] and all(r["_why"][0].startswith("does not match") for r in e["broader"]), e["relaxations"])
g = smart_search.answer("gpa 2.0", use_llm=False, lk=lk)
check("Search: a GPA filter hides higher-minimum awards and says how many (never loosened silently)",
      g["gpa_hidden"] > 0 and any("higher GPA" in n for n in g["notes"])
      and all(g["filters"]["gpa"] == 2.0 for _ in [0]))
noamt = smart_search.answer("biggest awards", use_llm=False, lk=lk)
check("Search: awards with no published amount are listed last when sorting by money, with a note",
      noamt["rows"][-1]["award_amount"] is None and any("don't publish an amount" in n for n in noamt["notes"]))
nd = smart_search.answer("closing soon", use_llm=False, lk=lk)
check("Search: listings without a deadline are not counted as closing soon",
      all(r["deadline"] is not None for r in nd["rows"]))
name = smart_search.answer("mustang service award", use_llm=False, lk=lk)
check("Search: approximate award name suggests the real title",
      any(r["title"] == "Mustang All-Class Service Award" for r in name["suggestions"] + name["rows"][:1]))
inj = smart_search.answer("'; DROP TABLE scholarships; --", use_llm=False, lk=lk)
check("Search: SQL-looking input is just text (table still there, parameterized SQL)",
      db.fetch_one("SELECT COUNT(*) n FROM scholarships")["n"] == N_ALL and "DROP" not in inj["sql"])

from pony import profile  # noqa: E402
# ---- 9. Match Me (shared profile -> six groups) ----
msba_prog = db.fetch_one("SELECT academic_program_id AS id FROM academic_programs WHERE credential_code = 'MSBA' "
                         "AND offering_type = 'major'")["id"]
pf = dict(profile.BLANK, programs=[msba_prog], interests=[], stage="Master's", status="Incoming", gpa_on=True, gpa=3.4)
mm = profile.to_match(pf)
m = matching.classify(mm)
check("Match Me: the six groups cover every current listing exactly once",
      sum(len(v) for v in m.values()) == len(open_rows) and len(matching.ids(m, matching.GROUPS)) == len(open_rows))
check("Match Me: the MSBA program from the shared catalog bridges to the funding rules (school Cox)",
      sch["COX"] in mm["school_ids"] and mm["program_ids"])
check("Match Me: MSBA applicant's 'made for your program' group starts with the MSBA award",
      m[matching.PROGRAM] and m[matching.PROGRAM][0]["title"] == "MSBA Incoming Merit Award",
      [r["title"] for r in m[matching.PROGRAM][:3]])
check("Match Me: every 'Not for you' listing shows at least one ❌ reason",
      all(any(res == matching.NO for res, _ in r["_reasons"]) for r in m[matching.EXCLUDED]))
blank_m = matching.classify(profile.to_match(dict(profile.BLANK, programs=[], interests=[])))
check("Match Me: a blank guest gets no 'Not for you' and no GPA rule applied",
      not blank_m[matching.EXCLUDED] and not any("yours is" in t for g in matching.GROUPS
                                                 for r in blank_m[g] for _, t in r["_reasons"]))

# ---- 10. Ask the Catalog without a key, and the read-only run ----
for ex in sql_chat.EXAMPLE_QUESTIONS:
    r = sql_chat.ask(ex)
    check(f"Ask the Catalog (no key) example works: {ex[:45]}...", r["status"] == "ok" and r["source"] == "demo"
          and r["rows"], r.get("message"))
r = sql_chat.ask("a typed question with no key")
check("Ask the Catalog: typed question without a key says the AI is off", r["status"] == "off")
try:
    sql_chat.run_readonly("INSERT INTO interests (interest_name) VALUES ('Hacked')")
    wrote = db.fetch_one("SELECT COUNT(*) n FROM interests WHERE interest_name='Hacked'")["n"] > 0
except Exception:
    wrote = False
check("Read-only run: even a write that skipped the checker is refused by MySQL", not wrote)

# ---- 11. Knowledge Assistant (RAG) retrieval ----
col = assistant.build_index()
ps = assistant.retrieve(col, "Masters", "deadlines")
check("RAG: ChromaDB returns guide passages for a question", len(ps) >= 2 and all(p["text"] for p in ps))
ctx = assistant._listing_context(repo.search_catalog()[:2])
check("RAG: listings sent to the model are labeled [L1], [L2] and marked FICTIONAL SAMPLE",
      "[L1]" in ctx and "[L2]" in ctx and "FICTIONAL SAMPLE LISTING" in ctx)
text, reason = assistant.explain("x", "deadlines", ps, [])
check("RAG: no key -> clear reason, no crash", text is None and "turned off" in reason)

# ---- 12. Reset demo ----
repo.admin_create_listing(admin, {**rec, "title": "Leftover"})
reset = demo_data.reset(users["maya"]["password_hash"])
check("Reset demo: back to 49 sample + the real SMU listings and 17 students, admins kept, change log empty",
      db.fetch_one("SELECT COUNT(*) n FROM scholarships")["n"] == N_ALL
      and reset["real_listings"] == N_REAL
      and db.fetch_one("SELECT COUNT(*) n FROM users WHERE role='student'")["n"] == 17
      and db.fetch_one("SELECT COUNT(*) n FROM users WHERE role='admin'")["n"] == 2
      and db.fetch_one("SELECT COUNT(*) n FROM listing_changes")["n"] == 0, reset)

print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed on {TEST_DB}")
sys.exit(0 if all(RESULTS) else 1)
