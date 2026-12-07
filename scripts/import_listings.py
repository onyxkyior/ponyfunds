"""Import scholarship listings from a CSV spreadsheet.

Examples
  Check a file without changing anything:
      python scripts/import_listings.py data/verified_listings.csv --dry-run
  Replace the fictional catalog with verified listings:
      python scripts/import_listings.py data/verified_listings.csv
  Add verified listings but keep the samples:
      python scripts/import_listings.py data/more.csv --keep-samples
  (Re)load the fictional sample catalog:
      python scripts/import_listings.py data/sample_catalog.csv --sample
"""
import argparse
import sys

import _bootstrap  # noqa: F401
from pony import importer


def main():
    p = argparse.ArgumentParser(description="Import Pony Funds listings from CSV")
    p.add_argument("csv_path")
    p.add_argument("--sample", action="store_true", help="load as fictional sample listings")
    p.add_argument("--keep-samples", action="store_true", help="do not remove the sample catalog (use for test imports)")
    p.add_argument("--update-existing", action="store_true",
                   help="update listings already in the catalog (same title and provider) instead of skipping them")
    p.add_argument("--dry-run", action="store_true", help="only check the file")
    a = p.parse_args()
    with open(a.csv_path, encoding="utf-8-sig") as f:
        text = f.read()
    report = importer.run_import(text, dataset="sample" if a.sample else "real",
                                 replace_samples=not a.keep_samples, dry_run=a.dry_run,
                                 update_existing=a.update_existing)
    print(importer.format_report(report))
    sys.exit(1 if report["errors"] else 0)


if __name__ == "__main__":
    main()
