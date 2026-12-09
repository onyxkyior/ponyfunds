"""Checks the International Students section on a TEST database.

    PONYFUNDS_SECRETS=/path/to/test-secrets.toml PONY_DATASET=verified python tests/test_international.py

Every real listing has a citizenship row read from its official page; nothing is guessed; the Explorer
checkbox, the smart search and Ask the Catalog all leave out awards that need U.S. status.
"""
import csv
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
assert os.environ.get("PONYFUNDS_SECRETS"), "point PONYFUNDS_SECRETS at a TEST database secrets file"
from pony import config, db, repo, smart_search, sql_chat, ui  # noqa: E402

assert config.mysql_settings()["database"].endswith("_test"), "tests only run on *_test databases"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail and not ok else ""), flush=True)


rows = list(csv.DictReader(open(ROOT / "data" / "listing_citizenship.csv", encoding="utf-8")))
allowed = {repo.INTL_FOR, repo.INTL_OPEN, repo.INTL_NONE, repo.INTL_US}
check("every citizenship row uses one of the four rules", all(r["intl_access"] in allowed for r in rows))
check("every rule that names a group quotes the official page",
      all(r["evidence"] and r["citizenship_rule"] for r in rows if r["intl_access"] != repo.INTL_NONE))
check("'No citizenship rule listed' rows carry no made-up quote",
      all(not r["evidence"] for r in rows if r["intl_access"] == repo.INTL_NONE))
check("every row links an official page", all(r["source_url"].startswith("https://") for r in rows))
missing = db.fetch_all("SELECT d.source_key FROM listing_details d WHERE d.shown_to_students = 1 AND d.source_key "
                       "NOT IN (SELECT source_key FROM listing_citizenship)")
check("every listing shown to students has a citizenship row", not missing, missing)

cat = repo.search_catalog()
check("listings carry the rule for the cards", all(r.get("intl_access") for r in cat))
us = [r for r in cat if r["intl_access"] == repo.INTL_US]
check("Pell, Truman and the Mustang Fellowship are marked U.S. status required",
      {"Federal Pell Grant", "Harry S. Truman Scholarship", "Mustang Fellowship"} <= {r["title"] for r in us})
best = [r for r in cat if r["intl_access"] in (repo.INTL_FOR, repo.INTL_OPEN)]
check("the four international awards are in the catalog", len(best) == 4, [r["title"] for r in best])
check("cards show a badge for open and restricted awards",
      "international students" in ui.intl_badge_html(best[0]) and ui.intl_badge_html(us[0]))
check("the details row says 'not a promise' when no rule is listed",
      "not a promise" in ui.citizenship_text({"intl_access": repo.INTL_NONE}))
srt = repo.intl_sorted(cat)
check("intl_sorted puts made-for and open awards first",
      [r["intl_access"] for r in srt[:4]].count(repo.INTL_FOR) + [r["intl_access"] for r in srt[:4]].count(repo.INTL_OPEN) == 4)

a = smart_search.answer("I'm an international student on an F-1 visa", use_llm=False)
check("smart search leaves out awards that need U.S. status",
      a["rows"] and not any(r.get("intl_access") == repo.INTL_US for r in a["rows"]))
check("smart search says what it left out", any("left out" in n for n in a["notes"]), a["notes"])
check("smart search lists the international awards first",
      a["rows"][0]["intl_access"] in (repo.INTL_FOR, repo.INTL_OPEN))

r = sql_chat.ask(sql_chat.CURRENT_STUDENT_QUESTIONS[4])
check("Ask the Catalog answers the international question from the database",
      not r.get("error") and r["rows"] and "Your strongest options" in r["summary"], str(r)[:300])
check("Ask the Catalog's answer names the U.S.-only awards to skip", "skip these" in r["summary"])
check("Ask the Catalog's AI schema includes listing_citizenship",
      "TABLE listing_citizenship (" in sql_chat.schema_for_prompt())

print(f"\n{sum(RESULTS)}/{len(RESULTS)} international checks passed on {config.mysql_settings()['database']}")
sys.exit(0 if all(RESULTS) else 1)
