"""Turn a messy scholarship list (pasted Google Doc table, faculty Excel file, etc.) into the
import template, without guessing.

    python scripts/clean_source.py raw_list.csv data/cleaned_from_raw.csv
    python scripts/clean_source.py faculty_list.xlsx data/cleaned_faculty.csv   (needs: pip install openpyxl)
    python scripts/import_listings.py data/cleaned_faculty.csv --keep-samples --dry-run

What it does
  * Matches friendly column names ("Scholarship Name", "Amount", "Due Date", "Link", "GPA", ...)
    to the template's columns. Columns it doesn't recognize are listed, never dropped silently.
  * Cleans values: "$2,500" -> 2500; "March 1, 2027" -> 2027-03-01; "3.0 GPA" -> 3.0.
  * Never invents anything. A range ("$5,000-$10,000"), "varies", "full tuition", or a date with no
    year is left blank in the number/date column and kept word-for-word in the description, and the
    row is marked "Needs verification".
  * Every row it could not fully clean is listed in a notes file next to the output
    (for example data/cleaned_faculty_NOTES.txt) so the team knows exactly what to check.
Nothing here touches the database. Load the result with scripts/import_listings.py.
"""
import csv
import re
import sys
from datetime import datetime
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "data" / "import_template.csv"
COLUMNS = TEMPLATE.read_text(encoding="utf-8").splitlines()[0].split(",")

ALIASES = {  # friendly header (lower case, punctuation removed) -> template column
    "title": ["scholarship", "scholarship name", "name", "award", "award name", "fellowship", "title"],
    "provider": ["provider", "sponsor", "office", "department", "funded by", "organization", "school office"],
    "funding_type": ["type", "funding type", "kind"],
    "eligible_levels": ["level", "levels", "class", "class year", "classification", "student level", "eligible levels"],
    "student_status": ["status", "incoming or continuing", "student status", "new or current"],
    "administering_school": ["school", "college", "administering school"],
    "eligible_schools": ["eligible schools", "schools"],
    "eligible_programs": ["program", "programs", "major", "majors", "eligible programs"],
    "consideration_method": ["how to apply", "method", "consideration", "consideration method", "process"],
    "description": ["description", "about", "details", "summary", "notes"],
    "award_amount": ["amount", "award", "award amount", "value", "dollars"],
    "deadline": ["deadline", "due", "due date", "apply by", "closes"],
    "official_info_url": ["link", "url", "website", "info link", "source", "source url", "official link", "official info url"],
    "application_url": ["application link", "apply link", "application url", "apply url"],
    "eligibility_requirements": ["eligibility", "requirements", "who can apply", "eligibility requirements", "criteria"],
    "eligibility_min_gpa": ["gpa", "min gpa", "minimum gpa", "eligibility min gpa"],
    "selection_factors": ["selection", "selection factors", "judged on"],
    "renewal_requirements": ["renewal", "renewal requirements", "to keep it"],
    "renewal_min_gpa": ["renewal gpa", "renewal min gpa"],
    "interest_tags": ["tags", "interests", "interest tags", "field"],
}
for c in COLUMNS:
    ALIASES.setdefault(c, [c])


def _key(h):
    return re.sub(r"[^a-z0-9 ]", "", (h or "").lower().replace("_", " ")).strip()


HEADER_MAP = {_key(a): col for col, names in ALIASES.items() for a in names}


def read_rows(path):
    path = Path(path)
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        try:
            import openpyxl
        except ImportError:
            sys.exit("Reading Excel needs openpyxl (pip install openpyxl), or save the sheet as 'CSV UTF-8' first.")
        ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
        data = [["" if v is None else str(v) for v in row] for row in ws.iter_rows(values_only=True)]
        data = [r for r in data if any(x.strip() for x in r)]
        headers, body = data[0], data[1:]
        return headers, [dict(zip(headers, r)) for r in body]
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames or [], list(reader)


def clean_amount(v):
    """Returns (number_or_blank, problem_or_None). Only a single plain dollar figure becomes a number."""
    v = (v or "").strip()
    if not v:
        return "", None
    m = re.fullmatch(r"\$?\s*([\d,]+(?:\.\d\d)?)\s*(?:usd)?", v, re.IGNORECASE)
    if m:
        return m.group(1).replace(",", ""), None
    return "", f"amount '{v}' is not one plain number, so it was left blank (kept in the description)"


def clean_date(v):
    v = (v or "").strip()
    if not v:
        return "", None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%B %d, %Y", "%b %d, %Y", "%B %d %Y", "%d %B %Y",
                "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(v, fmt).date().isoformat(), None
        except ValueError:
            pass
    return "", f"deadline '{v}' has no full date with a year, so it was left blank (kept in the description)"


def clean_gpa(v, col):
    v = (v or "").strip()
    if not v:
        return "", None
    m = re.search(r"\b([0-4](?:\.\d{1,3})?)\b", v)
    if m and len(re.findall(r"[0-4]\.\d", v)) <= 1:
        return m.group(1), None
    return "", f"{col} '{v}' is unclear, so it was left blank"


def main(src, out):
    headers, rows = read_rows(src)
    mapping, unknown = {}, []
    for h in headers:
        col = HEADER_MAP.get(_key(h))
        if col and col not in mapping.values():
            mapping[h] = col
        elif h and h.strip():
            unknown.append(h)
    notes, cleaned = [], []
    for n, raw in enumerate(rows, start=2):
        r = {c: "" for c in COLUMNS}
        for h, col in mapping.items():
            r[col] = (raw.get(h) or "").strip()
        if not any(r.values()):
            continue
        problems, keep = [], []
        amt, p = clean_amount(r["award_amount"])
        if p:
            problems.append(p)
            keep.append(f"Amount as listed: {r['award_amount']}.")
        r["award_amount"] = amt
        d, p = clean_date(r["deadline"])
        if p:
            problems.append(p)
            keep.append(f"Deadline as listed: {r['deadline']}.")
        r["deadline"] = d
        for col in ("eligibility_min_gpa", "renewal_min_gpa"):
            g, p = clean_gpa(r[col], col)
            if p:
                problems.append(p)
                keep.append(f"GPA as listed: {r[col]}.")
            r[col] = g
        extra = [f"{h}: {raw.get(h).strip()}" for h in unknown if (raw.get(h) or "").strip()]
        r["description"] = " ".join(x for x in [r["description"]] + keep if x).strip()
        if not r["description"]:
            r["description"] = "Details not provided in the source; see the official link."
            problems.append("no description in the source")
        if not r["funding_type"]:
            r["funding_type"] = "Scholarship"
        for col, msg in (("title", "no scholarship name"), ("provider", "no provider"),
                         ("eligible_levels", "no class level (required by the importer)"),
                         ("official_info_url", "no official link (required for real listings)")):
            if not r[col]:
                problems.append(msg)
        if not r["consideration_method"]:
            r["consideration_method"] = "Unconfirmed"
        if problems or r["consideration_method"] == "Unconfirmed" or not r["eligibility_status"]:
            r["eligibility_status"] = "Needs verification"
        if problems or extra:
            notes.append(f"row {n} ({r['title'] or 'no name'}): " + "; ".join(problems + [f"unused info -> {e}" for e in extra]))
        cleaned.append(r)
    out = Path(out)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(cleaned)
    note_path = out.with_name(out.stem + "_NOTES.txt")
    lines = [f"Source: {src}", f"Rows written: {len(cleaned)}",
             "Columns matched: " + ", ".join(f"{h} -> {c}" for h, c in mapping.items()),
             "Columns not recognized (their text is listed per row below): " + (", ".join(unknown) or "none"), ""]
    note_path.write_text("\n".join(lines + (notes or ["Every row was cleaned without guessing anything."])) + "\n",
                         encoding="utf-8")
    print(f"Wrote {len(cleaned)} rows to {out}\nNotes for the team: {note_path}")
    print("Next: python scripts/import_listings.py", out, "--keep-samples --dry-run")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
