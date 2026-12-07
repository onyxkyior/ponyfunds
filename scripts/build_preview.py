"""Builds preview/pony_funds_preview.html: a no-install browser preview with the
same screens and the same fictional catalog as the Streamlit app.

Data comes from data/sample_catalog.csv, sql/reference_data.sql (schools and
programs, read from a local database built from it), guides/*.md,
pony/sql_templates.py and pony/sql_chat.py, so the preview never drifts from the
real app's content.

Ask the Catalog in the preview runs real SQL on an in-browser SQLite copy of the
public catalog, using sql.js (MIT license, preview/vendor/), which is inlined so
the page needs no internet besides fonts.
    python scripts/build_preview.py
"""
import csv
import base64
import json
from pathlib import Path

import _bootstrap  # noqa: F401
from pony import assistant, db, repo, sql_chat, sql_templates as q

ROOT = Path(__file__).resolve().parent.parent


def parts(v):
    return [x.strip() for x in (v or "").split(";") if x.strip()]


def main():
    schools = [{"code": s["school_code"], "name": s["school_name"]} for s in repo.schools()]
    programs = [{"code": f"{p['school_code']}:{p['program_code']}", "school": p["school_code"],
                 "name": p["program_name"], "degree": p["degree_type"]} for p in repo.programs()]
    by_code = {p["code"].split(":")[1]: p["code"] for p in programs}
    listings = []
    with open(ROOT / "data" / "sample_catalog.csv", encoding="utf-8") as f:
        for i, r in enumerate(csv.DictReader(f), start=1):
            progs = [by_code.get(x, x) for x in parts(r["eligible_programs"])]
            sch = list(dict.fromkeys(parts(r["eligible_schools"]) + [p.split(":")[0] for p in progs]))
            crit = {"Eligibility": [{"d": x, "gpa": None} for x in parts(r["eligibility_requirements"])],
                    "Selection": [{"d": x, "gpa": None} for x in parts(r["selection_factors"])],
                    "Renewal": [{"d": x, "gpa": None} for x in parts(r["renewal_requirements"])]}
            if r["eligibility_min_gpa"]:
                crit["Eligibility"].append({"d": "Minimum GPA to be eligible", "gpa": float(r["eligibility_min_gpa"])})
            if r["renewal_min_gpa"]:
                crit["Renewal"].append({"d": "Minimum GPA to keep the award", "gpa": float(r["renewal_min_gpa"])})
            listings.append({
                "id": i, "title": r["title"], "provider": r["provider"], "type": r["funding_type"],
                "levels": parts(r["eligible_levels"]), "status": r["student_status"] or "Both",
                "adminSchool": r["administering_school"] or None, "schools": sch, "programs": progs,
                "method": r["consideration_method"], "trigger": r["admission_trigger"] or None,
                "nominator": r["nominator"] or None, "desc": r["description"],
                "award": float(r["award_amount"]) if r["award_amount"] else None,
                "deadline": r["deadline"] or None, "infoUrl": None, "appUrl": None,
                "verified": r["eligibility_status"] or "Needs verification", "sample": True,
                "tags": parts(r["interest_tags"]), "criteria": crit})
    data = {
        "listings": listings, "schools": schools, "programs": programs,
        "interests": [i["interest_name"] for i in repo.interests()],
        "passages": assistant.load_passages(),
        "topics": assistant.TOPICS,
        "demo": {k: [[label, sql.strip(), params] for label, sql, params in v] for k, v in q.DEMO_WORKFLOWS.items()},
        "catalogSql": (q.CATALOG_BASE + q.CATALOG_LEVEL_FILTER.format(placeholders="%s, %s") + q.CATALOG_SCHOOL_FILTER
                       + q.CATALOG_PROGRAM_FILTER + q.CATALOG_STATUS_FILTER + " AND " + q.OPEN_ONLY
                       + q.CATALOG_ORDER).strip(),
        "recommendedSql": q.RECOMMENDED.strip(),
        "needsReviewSql": q.NEEDS_REVIEW.strip(),
        "analyticsSql": q.ANALYTICS_BY_TYPE.format(level_condition=q.ANALYTICS_LEVEL_CONDITION).strip(),
        "systemPrompt": assistant.SYSTEM_PROMPT,
        "ask": {
            "examples": sql_chat.EXAMPLE_QUESTIONS,
            "systemPrompt": sql_chat.SYSTEM_PROMPT.replace("{schema}", sql_chat.schema_for_prompt()),
            "summaryPrompt": sql_chat.SUMMARY_PROMPT,
            "allowed": sorted(sql_chat.ALLOWED_TABLES), "private": sorted(sql_chat.PRIVATE_TABLES),
            "blockedCols": sorted(sql_chat.BLOCKED_COLUMNS), "blockedFns": sorted(sql_chat.BLOCKED_FUNCTIONS),
            "maxRows": sql_chat.MAX_ROWS, "maxChars": sql_chat.MAX_QUESTION_CHARS,
            "perSession": sql_chat.QUESTIONS_PER_SESSION,
            # Reference tables, exactly as the real database holds them.
            "ref": {t: db.fetch_all(f"SELECT {cols} FROM {t}") for t, cols in {
                "class_levels": "level_code, level_label, level_group, sort_order",
                "funding_types": "funding_type, description",
                "interests": "interest_id, interest_name",
                "schools": "school_id, school_code, school_name, sort_order",
                "programs": "program_id, school_id, program_code, program_name, degree_type"}.items()},
        },
    }
    tpl = (ROOT / "preview" / "template.html").read_text(encoding="utf-8")
    out = tpl.replace("/*__PONY_DATA__*/null", json.dumps(data, ensure_ascii=False, default=str).replace("</", "<\\/"))
    vendor = ROOT / "preview" / "vendor"
    sqljs = (vendor / "sql-wasm.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
    wasm = base64.b64encode((vendor / "sql-wasm.wasm").read_bytes()).decode("ascii")
    out = out.replace("/*__SQLJS__*/", sqljs).replace("__SQLJS_WASM_B64__", wasm)
    (ROOT / "preview" / "pony_funds_preview.html").write_text(out, encoding="utf-8")
    print(f"Wrote preview with {len(listings)} sample listings, {len(schools)} schools, {len(programs)} programs")


if __name__ == "__main__":
    main()
