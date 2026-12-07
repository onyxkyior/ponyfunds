"""Create all tables, load reference data (schools, programs, levels), and load the fictional sample catalog.

    python scripts/init_db.py            # build tables + load samples (erases existing data!)
    python scripts/init_db.py --no-sample
"""
import argparse
from pathlib import Path

import _bootstrap  # noqa: F401
from pony import db, importer

ROOT = Path(__file__).resolve().parent.parent


def run_sql_file(path):
    db.run_sql_file(path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--no-sample", action="store_true")
    p.add_argument("--yes", action="store_true", help="skip the confirmation question")
    a = p.parse_args()
    if not a.yes and input("This erases all Pony Funds tables. Type YES to continue: ") != "YES":
        raise SystemExit("Cancelled.")
    run_sql_file(ROOT / "sql" / "schema.sql")
    run_sql_file(ROOT / "sql" / "reference_data.sql")
    run_sql_file(ROOT / "sql" / "insights.sql")
    from pony import academic
    academic.ensure_loaded()
    print("Tables and reference data created.")
    if not a.no_sample:
        text = (ROOT / "data" / "sample_catalog.csv").read_text(encoding="utf-8")
        print(importer.format_report(importer.run_import(text, dataset="sample")))


if __name__ == "__main__":
    main()
