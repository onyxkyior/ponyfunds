"""One command: the team's research sheet -> the database. Safe to run again (no duplicates).

    python scripts/import_seed.py                          (uses data/pony_funds_smu_seed.csv)
    python scripts/import_seed.py path/to/new_sheet.csv    (same columns as the seed sheet)
    python scripts/import_seed.py --dry-run                (check only)

Steps: convert the sheet (scripts/convert_seed_csv.py) -> check every row -> add or update the listings
(matched by title + provider, so student saves are kept) -> add or update their details.
Fictional sample listings, if any, are removed. Student accounts are never touched.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import _bootstrap  # noqa: F401
from pony import details, importer

ROOT = Path(__file__).resolve().parent.parent


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("csv_path", nargs="?", default=str(ROOT / "data" / "pony_funds_smu_seed.csv"))
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    subprocess.run([sys.executable, str(ROOT / "scripts" / "convert_seed_csv.py"), a.csv_path], check=True)
    if not a.dry_run:   # a checked update may rename a listing: rename the stored row so it is updated in place
        import csv
        det_rows = list(csv.DictReader(open(ROOT / "data" / "seed_details.csv", encoding="utf-8")))
        print(f"Renamed {details.rekey(det_rows)} listing(s) to their checked title/provider.")
    rep = importer.run_import((ROOT / "data" / "seed_import.csv").read_text(encoding="utf-8"), dataset="real",
                              replace_samples=True, update_existing=True, dry_run=a.dry_run)
    print(importer.format_report(rep))
    if rep["errors"]:
        sys.exit(1)
    if a.dry_run:
        print("Dry run: details not loaded.")
        return
    det = details.load((ROOT / "data" / "seed_details.csv").read_text(encoding="utf-8"))
    print(details.format_report(det))
    sys.exit(1 if det["errors"] or det["unmatched"] else 0)


if __name__ == "__main__":
    main()
