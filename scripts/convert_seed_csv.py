"""Turns the team's research sheet into the two files the app imports.

    python scripts/convert_seed_csv.py                     (reads data/pony_funds_smu_seed.csv)
    python scripts/convert_seed_csv.py path/to/sheet.csv   (same columns)

Writes data/seed_import.csv (exact headers of data/import_template.csv) and data/seed_details.csv
(every other seed column, for the listing_details table). The rules are in pony/seed.py.
"""
import sys
from pathlib import Path

import _bootstrap  # noqa: F401
from pony import seed

if __name__ == "__main__":
    n = seed.write_outputs(Path(sys.argv[1]) if len(sys.argv) > 1 else seed.SEED)
    print(f"Converted {n} opportunities -> {seed.OUT_IMPORT.name} and {seed.OUT_DETAILS.name}")
