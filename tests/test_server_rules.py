"""Server-side rule checks against a TEST MySQL/MariaDB database (it is wiped first).

    PONYFUNDS_SECRETS=tests/secrets.test.toml python tests/test_server_rules.py
    PONYFUNDS_SECRETS=tests/secrets.mysql8.test.toml python tests/test_server_rules.py

The database name in that file must end in "_test", so the real database can never be wiped.
"""
import os
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
assert os.environ.get("PONYFUNDS_SECRETS"), "point PONYFUNDS_SECRETS at a TEST database secrets file"

from pony import assistant, config, db, importer, repo, sql_chat, ui  # noqa: E402
sys.path.insert(0, str(ROOT / "scripts"))
from init_db import run_sql_file  # noqa: E402

DB_NAME = config.mysql_settings()["database"]
assert DB_NAME.endswith("_test"), f"refusing to wipe '{DB_NAME}': test database names must end in _test"

RESULTS = []


def check(name, ok):
    RESULTS.append(ok)
    print(("PASS  " if ok else "FAIL  ") + name)


def setup():
    run_sql_file(ROOT / "sql" / "schema.sql")
    run_sql_file(ROOT / "sql" / "reference_data.sql")
    run_sql_file(ROOT / "sql" / "insights.sql")   # change log + history tables (the app writes to them)
    importer.run_import((ROOT / "data" / "sample_catalog.csv").read_text(), dataset="sample")
    with db.transaction() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO users (username,email,display_name,password_hash,role) VALUES "
                    "('admin1','a@x.edu','Admin','x','admin')")
    sch = {s["school_code"]: s["school_id"] for s in repo.schools()}
    prg = {p["program_code"]: p["program_id"] for p in repo.programs()}
    a = repo.create_student("s1", "s1@x.edu", "S1", "x", "Junior", [], "Continuing", sch["COX"], prg["BBA"])
    b = repo.create_student("s2", "s2@x.edu", "S2", "x", "Masters", [], "Incoming", sch["COX"], prg["MSBA"])
    admin = repo.user_by_username("admin1")["user_id"]
    return admin, a, b, sch, prg


def by_title(rows, title):
    return next((r for r in rows if r["title"] == title), None)


def main():
    print(f"Database: {DB_NAME} on {db.fetch_one('SELECT VERSION() AS v')['v']}")
    admin, s1, s2, sch, prg = setup()

    # ---- Demo question 1: what funding fits me? ----
    msba = repo.search_catalog(levels=repo.filter_levels("Graduate", "Masters"), school_id=sch["COX"],
                               program_id=prg["MSBA"], student_status="Incoming")
    auto = by_title(msba, "MSBA Incoming Merit Award")
    check("incoming Cox MSBA applicant finds an automatic award",
          auto is not None and auto["consideration_method"] == "Automatic with admission"
          and "MSBA" in auto["admission_trigger"])
    check("MSBA filter keeps university-wide awards alongside Cox ones",
          any(not r["eligible_schools"] for r in msba) and any(r["eligible_schools"] for r in msba))
    check("graduate-program filter excludes awards limited to other programs (e.g. the MBA grant)",
          by_title(msba, "Professional Program Grant A") is None
          and all(not r["program_ids"] or str(prg["MSBA"]) in r["program_ids"].split(";") for r in msba))
    phd_cs = repo.search_catalog(levels=repo.filter_levels("Graduate", "PhD"), school_id=sch["LYLE"],
                                 program_id=prg["PHD-CS"])
    check("PhD in Computer Science filter excludes the economics-only fellowship and other schools",
          by_title(phd_cs, "PhD Fellowship B") is None and by_title(phd_cs, "PhD Assistantship B") is not None
          and all(not r["school_ids"] or str(sch["LYLE"]) in r["school_ids"].split(";") for r in phd_cs))
    junior = repo.search_catalog(levels=["Junior"], student_status="Continuing")
    sep = by_title(junior, "Junior Scholarship A")
    check("continuing undergraduate finds a separate-application award",
          sep is not None and sep["consideration_method"] == "Separate application")
    check("incoming-only awards are hidden from continuing students",
          all(r["student_status"] in ("Continuing", "Both") for r in junior))
    for label, rows in [("browse all", repo.search_catalog()),
                        ("all graduate levels", repo.search_catalog(levels=repo.filter_levels("Graduate", "Any"))),
                        ("Cox + incoming", repo.search_catalog(school_id=sch["COX"], student_status="Incoming"))]:
        ids = [r["scholarship_id"] for r in rows]
        n = sum(1 for r in rows if r["title"] == "Mustang All-Class Service Award")
        check(f"university-wide multi-year award appears exactly once ({label})", n == 1 and len(ids) == len(set(ids)))

    # ---- Demo question 2: how am I considered? ----
    fb = by_title(repo.search_catalog(include_past=True), "Freshman Scholarship B")
    elig_gpas = [c["min_gpa"] for c in fb["criteria"]["Eligibility"] if c["min_gpa"] is not None]
    ren_gpas = [c["min_gpa"] for c in fb["criteria"]["Renewal"] if c["min_gpa"] is not None]
    card = ui._criteria_html(fb)
    who = card.split("How recipients are chosen")[0]
    check("a renewal GPA is stored and shown only as a renewal rule",
          elig_gpas == [] and [float(g) for g in ren_gpas] == [3.0] and "3.00" not in who and "3.00" in card)
    law = by_title(repo.search_catalog(include_past=True), "Law Entering Class Scholarship")
    check("unpublished amount stays unknown (NULL, shown as 'Not published')",
          law["award_amount"] is None and ui.money(law["award_amount"]) == "Not published")
    actions = {m: ui.next_step({"consideration_method": m, "application_url": "https://a.org", "info_url": "https://i.org",
                                "is_sample": 0})[0] for m in repo.METHODS}
    check("each consideration method has its own action label", actions == {
        "Separate application": "Apply on provider site", "Automatic with admission": "View admissions details",
        "Department nomination": "View nomination details", "Unconfirmed": "View official information"})
    no_app = ui.next_step({"consideration_method": "Separate application", "application_url": None,
                           "info_url": "https://i.org", "is_sample": 0})
    check("separate application without a verified link falls back to official information",
          no_app == ("View official information", "https://i.org"))

    # ---- Demo question 3: what do I do next? (saved records) ----
    jsa = sep["scholarship_id"]
    saved_id = repo.save_listing(s1, jsa)
    try:
        repo.save_listing(s1, jsa)
        check("duplicate save is rejected", False)
    except repo.AlreadySaved:
        check("duplicate save is rejected", True)
    check("other student cannot update someone else's save", repo.update_saved(s2, saved_id, "Applied", "x") == 0)
    try:
        repo.delete_saved(s2, saved_id)
        check("other student cannot delete someone else's save", False)
    except repo.NotAllowed:
        check("other student cannot delete someone else's save", True)
    check("owner still has the save, unchanged", repo.my_saved(s1)[0]["status"] == "Saved")
    a_saved = repo.save_listing(s2, auto["scholarship_id"])
    try:
        repo.update_saved(s2, a_saved, "Applying", None)
        check("application-tracking status is refused for an automatic award", False)
    except ValueError:
        check("application-tracking status is refused for an automatic award", True)
    check("automatic award accepts 'Applied for admission'",
          repo.update_saved(s2, a_saved, "Applied for admission", "submitted MSBA app") == 1)
    try:
        repo.track_listing(s2, auto["scholarship_id"])
        check("Track application is refused for an automatic award", False)
    except repo.NotAllowed:
        check("Track application is refused for an automatic award", True)
    check("Track application works for a separate application", repo.track_listing(s1, jsa) == "updated")
    db_saves = db.fetch_all("SELECT status FROM saved_scholarships WHERE user_id = %s", (s1,))
    check("saved record is stored in the database (read back on a new connection)",
          [r["status"] for r in db_saves] == ["Applying"])

    # ---- Admin CRUD and authorization ----
    rec = {"title": "CRUD Test Award", "provider": "Test Office", "funding_type": "Award", "description": "Test",
           "award_amount": 500, "deadline": None, "student_status": "Both",
           "consideration_method": "Separate application", "info_url": "https://example.org/info",
           "application_url": None, "eligibility_status": "Confirmed", "admin_school_id": None, "is_sample": False,
           "levels": ["Junior"], "school_ids": [], "program_ids": [prg["BBA"]], "tags": ["Pre-Law"],
           "criteria": [("Eligibility", "Junior standing", None), ("Renewal", "Minimum GPA to keep the award", 3.2)]}
    new_id = repo.admin_create_listing(admin, rec)
    r = repo.get_listing(new_id)
    check("admin creates a listing; the catalog shows it with its program's school linked",
          by_title(repo.search_catalog(levels=["Junior"]), "CRUD Test Award") is not None
          and r["eligible_schools"] == "Cox School of Business")
    check("missing application link is flagged in Needs review",
          any(x["scholarship_id"] == new_id and "No verified application link" in x["issues"]
              for x in repo.admin_needs_review(admin)))
    repo.save_listing(s1, new_id, "Applied")
    rec2 = dict(rec, award_amount=750, consideration_method="Department nomination", nominator="your advisor")
    reset = repo.admin_update_listing(admin, new_id, rec2)
    r = repo.get_listing(new_id)
    check("admin update shows in the catalog (amount and method changed)",
          float(r["award_amount"]) == 750 and r["consideration_method"] == "Department nomination")
    check("statuses that no longer fit go back to Saved after a method change",
          reset == 1 and repo.my_saved_map(s1)[new_id] == "Saved")
    rows, saves = repo.admin_delete_listing(admin, new_id)
    check("admin deletes the listing; it leaves the catalog and the student's list",
          rows == 1 and saves == 1 and repo.get_listing(new_id) is None and new_id not in repo.my_saved_map(s1))
    for name, fn in [("list suggestions", lambda u: repo.admin_list_suggestions(u)),
                     ("create listing", lambda u: repo.admin_create_listing(u, dict(rec, title="X"))),
                     ("delete listing", lambda u: repo.admin_delete_listing(u, jsa)),
                     ("needs review", lambda u: repo.admin_needs_review(u)),
                     ("analytics", lambda u: repo.admin_analytics(u, [])),
                     ("import", lambda u: importer.run_import((ROOT / "data" / "test_import_short.csv").read_text(),
                                                              actor_id=u))]:
        try:
            fn(s1)
            check(f"student blocked from admin action: {name}", False)
        except repo.NotAllowed:
            check(f"student blocked from admin action: {name}", True)
    by_type, by_method = repo.admin_analytics(admin, ["Freshman", "Sophomore"])
    n_chart = sum(int(r["deadline_known"]) + int(r["deadline_unknown"]) for r in by_type)
    n_catalog = len(repo.search_catalog(levels=["Freshman", "Sophomore"]))
    check(f"analytics counts each listing once ({n_chart} = {n_catalog} catalog rows)",
          n_chart == n_catalog == sum(int(r["listings"]) for r in by_method))

    # ---- Recommendations from the profile (no probabilities) ----
    recs = repo.recommended(s2)
    check("MSBA student's recommendations start with program matches",
          recs and recs[0]["program_match"] == 1 and recs[0]["title"] == "MSBA Incoming Merit Award")
    check("recommendations stay inside the student's school or university-wide, and incoming-friendly",
          all((not r["school_ids"] or str(sch["COX"]) in r["school_ids"].split(";"))
              and r["student_status"] in ("Incoming", "Both") for r in recs))
    check("recommendations carry no probability or score of winning",
          not any(k for k in recs[0] if "prob" in k or "chance" in k))

    # ---- Spreadsheet import ----
    before = len(repo.search_catalog(include_past=True))
    bad = ("title,provider,funding_type,eligible_levels,description,consideration_method,eligible_programs,"
           "official_info_url,renewal_min_gpa\n"
           "Good One,Real Org,Scholarship,Junior,Desc,Separate application,,https://real.org/a,\n"
           ",Real Org,Loan,Alien,Desc,Lottery,COX:NOPE,ftp://x,5\n")
    rep = importer.run_import(bad, actor_id=admin)
    check("invalid spreadsheet reports its bad row and changes nothing",
          len(rep["errors"]) == 1 and not rep["changed"] and len(repo.search_catalog(include_past=True)) == before)
    rep = importer.run_import((ROOT / "data" / "test_import_short.csv").read_text(), replace_samples=False,
                              actor_id=admin)
    cat = repo.search_catalog(include_past=True)
    check("short test import adds 2 real rows and keeps the sample catalog",
          rep["added"] == 2 and len(cat) == before + 2 and sum(1 for r in cat if r["is_sample"]) == before)
    v1 = ("title,provider,funding_type,eligible_levels,description,award_amount,deadline,official_url,"
          "interest_tags,eligibility_notes\n"
          "Old Format Award,Real Org,Award,Senior,Desc,100,2027-03-01,https://real.org/old,Leadership,Seniors only\n")
    importer.run_import(v1, replace_samples=False, actor_id=admin)
    old = by_title(repo.search_catalog(include_past=True), "Old Format Award")
    check("version 1 spreadsheet still imports (official_url -> both links, method Separate application)",
          old and old["info_url"] == old["application_url"] == "https://real.org/old"
          and old["consideration_method"] == "Separate application"
          and old["criteria"]["Eligibility"][0]["description"] == "Seniors only")
    sample_id = by_title(cat, "Upperclass Grant A")["scholarship_id"]
    repo.save_listing(s1, sample_id)
    rep = importer.run_import((ROOT / "data" / "sample_catalog.csv").read_text(), dataset="sample")
    check("re-importing the sample catalog updates in place and keeps student saves",
          rep["updated"] == 49 and rep["added"] == 0 and sample_id in repo.my_saved_map(s1))
    good = ("title,provider,funding_type,eligible_levels,description,consideration_method,official_info_url,"
            "application_url\n"
            "Real Award One,Real Org,Award,Senior;Junior,Desc,Separate application,https://real.org/a,https://real.org/apply\n")
    rep = importer.run_import(good, actor_id=admin, replace_samples=True)
    cat = repo.search_catalog(include_past=True)
    check("full import replaces samples, keeps real rows and accounts",
          rep["added"] == 1 and not any(r["is_sample"] for r in cat) and len(cat) == 4
          and rep["sample_saves_removed"] >= 1 and repo.user_by_username("s1") is not None)

    # ---- Assistant: SQL matching + retrieval + model, with a fallback ----
    col = assistant.build_index()
    p = assistant.retrieve(col, "Masters", "How am I considered for these awards?")
    check("retrieval finds the consideration-method guide for 'How am I considered?'",
          any(x["doc"] == "How you are considered" for x in p))
    importer.run_import((ROOT / "data" / "sample_catalog.csv").read_text(), dataset="sample")
    from pony import academic, profile as shared_profile
    academic.ensure_loaded()
    msba_id = academic.search("MSBA", "Master's", sch["COX"])[0]["id"]
    m = shared_profile.to_match(dict(shared_profile.BLANK, programs=[msba_id], interests=[], stage="Master's",
                                     status="Incoming"))
    rows, _ = assistant.matching_listings(m)
    check("assistant matching uses the same rules as Match Me (shared profile)",
          by_title(rows, "MSBA Incoming Merit Award") is not None)
    profile = assistant.describe_choices("Graduate", "Masters", "Cox School of Business",
                                         "Master of Science in Business Analytics (MSBA)", "Incoming student")
    text, reason = assistant.explain(profile, "What do I do next?", p, rows)
    check("assistant degrades gracefully with no API key (listings still shown)", text is None and "no LLM API key" in reason)
    sent = {}

    class FakeMessages:
        def create(self, **kw):
            sent.update(kw)
            return types.SimpleNamespace(stop_reason="end_turn",
                                         content=[types.SimpleNamespace(type="text", text="Apply to the MSBA.")])

    class FakeClient:
        def __init__(self, **kw):
            self.beta = types.SimpleNamespace(messages=FakeMessages())

    import anthropic
    real_client, anthropic.Anthropic = anthropic.Anthropic, FakeClient
    os.environ["ANTHROPIC_API_KEY"] = "test-key"
    try:
        text, reason = assistant.explain(profile, "What do I do next?", p, rows)
    finally:
        anthropic.Anthropic = real_client
        del os.environ["ANTHROPIC_API_KEY"]
    prompt = sent["messages"][0]["content"]
    # The public guides themselves mention the status "Applied for admission", so look for it outside them.
    own_words = prompt
    for passage in p:
        own_words = own_words.replace(passage["text"], "")
    check("model gets only public context: no emails, usernames, notes, or saved list",
          text == "Apply to the MSBA." and "@" not in prompt and "s2" not in prompt.split()
          and "submitted MSBA app" not in prompt and "Applied for admission" not in own_words)
    check("model context keeps renewal apart from eligibility",
          "renewal requirements (to KEEP the award, not to win it): Stay enrolled full time in the MSBA; "
          "Minimum GPA to keep the award 3.00" in prompt)

    # ---- Ask the Catalog (SQL-chat): checked SQL, read-only run, fallback ----
    res = sql_chat.ask("Which awards are biggest?")
    check("SQL-chat: no key means a clear message and nothing runs", res["status"] == "off" and res["rows"] == [])
    safe = sql_chat.check_sql("SELECT title AS Award, award_amount AS Amount FROM scholarships "
                              "WHERE award_amount IS NOT NULL ORDER BY award_amount DESC")
    cols, rows, more = sql_chat.run_readonly(safe)
    check("SQL-chat: a checked query runs and returns catalog rows",
          cols == ["Award", "Amount"] and len(rows) > 0 and not more)
    _, big, more = sql_chat.run_readonly(sql_chat.check_sql(
        "SELECT a.title FROM scholarships a JOIN scholarships b JOIN class_levels c"))
    check("SQL-chat: results stop at the row limit", len(big) == sql_chat.MAX_ROWS and more)
    before = db.fetch_one("SELECT COUNT(*) AS n FROM scholarships")["n"]
    try:  # skip the checker on purpose: the database itself must still refuse the write
        sql_chat.run_readonly("DELETE FROM scholarships")
        wrote = True
    except Exception:
        wrote = False
    check("SQL-chat: the read-only transaction refuses a write even without the checker",
          not wrote and db.fetch_one("SELECT COUNT(*) AS n FROM scholarships")["n"] == before)

    plans = []

    class FakeSqlMessages:
        def create(self, **kw):
            plans.append(kw)
            if kw.get("output_config", {}).get("format"):  # the SQL-writing call
                return types.SimpleNamespace(stop_reason="end_turn", content=[types.SimpleNamespace(
                    type="text", text=__import__("json").dumps(FAKE_PLAN))])
            return types.SimpleNamespace(stop_reason="end_turn",
                                         content=[types.SimpleNamespace(type="text", text="Short answer.")])

    class FakeSqlClient:
        def __init__(self, **kw):
            self.beta = types.SimpleNamespace(messages=FakeSqlMessages())

    with db.transaction() as conn, conn.cursor() as cur:  # one saved row, so we can see it survive
        cur.execute("INSERT IGNORE INTO saved_scholarships (user_id, scholarship_id) "
                    "SELECT %s, MIN(scholarship_id) FROM scholarships", (s1,))
    saves_before = db.fetch_one("SELECT COUNT(*) AS n FROM saved_scholarships")["n"]
    real_client, anthropic.Anthropic = anthropic.Anthropic, FakeSqlClient
    os.environ["ANTHROPIC_API_KEY"] = "test-key"
    try:
        FAKE_PLAN = {"answerable": True, "explanation": "Counts awards per funding type.",
                     "sql": "SELECT funding_type AS Type, COUNT(*) AS Awards FROM scholarships GROUP BY funding_type"}
        ok = sql_chat.ask("How many awards of each type?")
        first_prompt = plans[0]["system"] + plans[0]["messages"][0]["content"]
        FAKE_PLAN = {"answerable": True, "explanation": "x", "sql": "SELECT email, password_hash FROM users"}
        bad = sql_chat.ask("Show me the users")
        FAKE_PLAN = {"answerable": True, "explanation": "x", "sql": "DELETE FROM saved_scholarships"}
        bad2 = sql_chat.ask("Delete the saved lists")
        FAKE_PLAN = {"answerable": False, "explanation": "There is no student data in the catalog.", "sql": ""}
        no = sql_chat.ask("Who saved the most awards?")
    finally:
        anthropic.Anthropic = real_client
        del os.environ["ANTHROPIC_API_KEY"]
    check("SQL-chat: question -> SQL -> rows -> plain answer",
          ok["status"] == "ok" and ok["cols"] == ["Type", "Awards"] and len(ok["rows"]) > 0
          and ok["summary"] == "Short answer." and "LIMIT 200" in ok["sql"])
    check("SQL-chat: the AI is told only about public tables",
          "TABLE scholarships" in first_prompt and "users" not in first_prompt.split()
          and "saved_scholarships" not in first_prompt and "password_hash" not in first_prompt)
    check("SQL-chat: AI SQL that reads accounts is refused and never run",
          bad["status"] == "rejected" and bad["rows"] == [] and "account data" in bad["message"])
    check("SQL-chat: AI SQL that deletes is refused and saved lists are untouched",
          bad2["status"] == "rejected" and saves_before > 0
          and db.fetch_one("SELECT COUNT(*) AS n FROM saved_scholarships")["n"] == saves_before)
    check("SQL-chat: questions outside the catalog get a plain explanation", no["status"] == "unanswerable"
          and "no student data" in no["message"])

    print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed on {DB_NAME}")
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
