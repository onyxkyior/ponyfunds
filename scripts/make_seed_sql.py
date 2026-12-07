"""Writes sql/seed_sample.sql (plain INSERT statements) from data/sample_catalog.csv.
Use it to load the fictional catalog with a MySQL client instead of Python:
    mysql ... < sql/schema.sql ; mysql ... < sql/reference_data.sql ; mysql ... < sql/seed_sample.sql
    python scripts/make_seed_sql.py
Schools, programs, and tags are looked up by code or name, so ids never need to match.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def lit(v):
    if v is None or v == "":
        return "NULL"
    return "'" + str(v).replace("\\", "\\\\").replace("'", "''") + "'"


def parts(v):
    return [p.strip() for p in (v or "").split(";") if p.strip()]


def main():
    out = ["-- Pony Funds: FICTIONAL sample catalog (DML). Every award here is made up.",
           "-- Run after sql/schema.sql and sql/reference_data.sql.",
           "-- Generated from data/sample_catalog.csv by scripts/make_seed_sql.py", "",
           "START TRANSACTION;", ""]
    with open(ROOT / "data" / "sample_catalog.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for i, r in enumerate(rows, start=1):
        admin = (f"(SELECT school_id FROM schools WHERE school_code = {lit(r['administering_school'])})"
                 if r["administering_school"] else "NULL")
        out.append(
            "INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, "
            "deadline, student_status, consideration_method, admission_trigger, nominator, info_url, "
            "application_url, eligibility_status, admin_school_id, is_sample) VALUES "
            f"({i}, {lit(r['title'])}, {lit(r['provider'])}, {lit(r['funding_type'])}, {lit(r['description'])}, "
            f"{r['award_amount'] or 'NULL'}, {lit(r['deadline'])}, {lit(r['student_status'] or 'Both')}, "
            f"{lit(r['consideration_method'])}, {lit(r['admission_trigger'])}, {lit(r['nominator'])}, NULL, NULL, "
            f"{lit(r['eligibility_status'])}, {admin}, 1);")
        for lv in parts(r["eligible_levels"]):
            out.append(f"INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES ({i}, {lit(lv)});")
        for sc in parts(r["eligible_schools"]):
            out.append(f"INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) "
                       f"SELECT {i}, school_id FROM schools WHERE school_code = {lit(sc)};")
        for pg in parts(r["eligible_programs"]):
            out.append(f"INSERT INTO scholarship_programs (scholarship_id, program_id) "
                       f"SELECT {i}, program_id FROM programs WHERE program_code = {lit(pg)};")
            out.append(f"INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) "
                       f"SELECT {i}, school_id FROM programs WHERE program_code = {lit(pg)};")
        n = 0
        for ctype, col, gcol, glabel in (("Eligibility", "eligibility_requirements", "eligibility_min_gpa",
                                          "Minimum GPA to be eligible"),
                                         ("Selection", "selection_factors", None, None),
                                         ("Renewal", "renewal_requirements", "renewal_min_gpa",
                                          "Minimum GPA to keep the award")):
            for text in parts(r[col]):
                n += 1
                out.append(f"INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, "
                           f"sort_order) VALUES ({i}, '{ctype}', {lit(text)}, NULL, {n});")
            if gcol and r[gcol]:
                n += 1
                out.append(f"INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, "
                           f"sort_order) VALUES ({i}, '{ctype}', {lit(glabel)}, {r[gcol]}, {n});")
        for tag in parts(r["interest_tags"]):
            out.append(f"INSERT INTO scholarship_interests (scholarship_id, interest_id) "
                       f"SELECT {i}, interest_id FROM interests WHERE interest_name = {lit(tag)};")
        out.append("")
    out += ["COMMIT;", ""]
    (ROOT / "sql" / "seed_sample.sql").write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote sql/seed_sample.sql with {len(rows)} sample listings")


if __name__ == "__main__":
    main()
