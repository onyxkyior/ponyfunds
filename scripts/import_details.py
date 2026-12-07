"""Load the companion source sheet into listing_details (what each award pays for, application
status on the reference date, how to apply, master's/professional eligibility, sources).

Import the listings first, then the details:
    python scripts/import_listings.py data/seed_import.csv
    python scripts/import_details.py data/seed_details.csv
Safe to run again: rows are updated in place, never duplicated. --dry-run only checks.
"""
import argparse
import sys

import _bootstrap  # noqa: F401
from pony import details


def main():
    p = argparse.ArgumentParser(description="Load the verified details source sheet")
    p.add_argument("csv_path")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    with open(a.csv_path, encoding="utf-8-sig") as f:
        report = details.load(f.read(), dry_run=a.dry_run)
    print(details.format_report(report))
    sys.exit(1 if report["errors"] or report["unmatched"] else 0)


if __name__ == "__main__":
    main()
