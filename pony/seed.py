"""Turns the team's research sheet into what the app imports (used by setup, Reset demo, and
scripts/convert_seed_csv.py / scripts/import_seed.py).

Input:  data/pony_funds_smu_seed.csv  (39 opportunities, PF-001 .. PF-039; kept exactly as received)
Output: data/seed_import.csv          exact headers of data/import_template.csv (scholarships + link tables)
        data/seed_details.csv         every seed column the template cannot hold, plus three columns read
                                      from the seed's own words (pays_for_category, helps_with_tuition,
                                      masters_eligibility) -> table listing_details

Rules: nothing is invented. A blank amount, date, or URL stays blank (NULL = unknown). The seed's
cycle_status (open / upcoming / closed / recurring_unconfirmed / unknown) is stored as written. Where the
template needs a value the seed does not give (class years for "Program-specific" awards, how a student
is considered), the choice and the reason are written in DECISIONS below and in the listing's
eligibility_status ("Needs verification").
"""
import csv
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "data" / "pony_funds_smu_seed.csv"
# Dec 7, 2026 fellowship batch (checked sheet pony_funds_fellowships_checked.xlsx, kept exactly as received):
# 25 new opportunities (PF-040 .. PF-073) and 9 checked replacements for rows already in the seed.
BATCH_NEW = ROOT / "data" / "pony_funds_fellowships_new.csv"
BATCH_UPDATES = ROOT / "data" / "pony_funds_fellowships_updates.csv"
# Dec 8, 2026: awards for international students (PF-074 .. PF-077), each from an official SMU page that
# names who can get it. Same columns as the seed sheet.
BATCH_INTL = ROOT / "data" / "international_listings.csv"
TEMPLATE = ROOT / "data" / "import_template.csv"
OUT_IMPORT = ROOT / "data" / "seed_import.csv"
OUT_DETAILS = ROOT / "data" / "seed_details.csv"
UG = "Freshman;Sophomore;Junior;Senior"

LEVELS = {"Undergraduate": UG, "Graduate": "Graduate", "Doctoral": "PhD", "Professional master's": "Professional",
          "Undergraduate; Graduate": UG + ";Graduate", "Undergraduate; Graduate; Professional": UG + ";Graduate",
          "Professional": "Professional", "Graduate; Professional": "Graduate;Professional",
          "Graduate; Doctoral": "Graduate;PhD", "Graduate; Professional; Doctoral": "Graduate;Professional;PhD",
          # Not a class year in the seed: listed for every level, flagged Needs verification, and the seed's
          # own wording is kept in listing_details.eligible_levels_source.
          "Program-specific": UG + ";Graduate", "Student organization": UG + ";Graduate"}
# Class years narrowed only where the seed's eligibility text names them.
LEVEL_OVERRIDES = {"PF-004": "Junior;Senior",            # "Upper-class BBA students"
                   "PF-018": "Sophomore;Junior",         # "Second- or third-year ... Honors students"
                   "PF-028": "Senior", "PF-029": "Senior",  # "Graduating Film and Media Arts majors"
                   "PF-036": "Sophomore;Junior",         # "Sophomore or junior"
                   "PF-037": "Junior",                   # "Apply during undergraduate junior ... year"
                   "PF-062": "Masters",                  # "pursuing a master's degree in ..."
                   "PF-070": "Masters", "PF-071": "Masters",
                   "PF-074": "Freshman",                 # "first-year applicants"
                   "PF-076": "Masters", "PF-077": "Masters"}  # LL.M. for Foreign Law School Graduates                  # "Applicants to any SMU Cox MS program"
TYPE = {"Scholarship": "Scholarship", "External scholarship": "Scholarship", "Scholarship application pool": "Scholarship",
        "Grant": "Grant", "Emergency aid": "Grant", "Travel grant": "Grant", "Research grant": "Grant",
        "Project grant": "Grant", "Internship grant": "Grant", "Organization grant": "Grant",
        "Fellowship": "Fellowship", "Research fellowship": "Fellowship", "Dissertation fellowship": "Fellowship",
        "Project fellowship": "Fellowship", "Paid research": "Assistantship", "Paid internship": "Assistantship",
        "Paid research assistantship": "Assistantship",
        "Prize": "Award", "Competition": "Award"}
# (consideration_method, nominator) read from application_route; default is a separate application.
METHOD = {"PF-009": ("Department nomination", "Your Ph.D. department (ask the director of graduate studies)"),
          "PF-010": ("Department nomination", "Your Ph.D. department"),
          "PF-013": ("Department nomination", "A faculty member who hires you (faculty apply for the funds)"),
          "PF-014": ("Department nomination", "A faculty supervisor (faculty submit the funding application)"),
          "PF-016": ("Department nomination", "A Dedman faculty researcher (faculty identify the student)"),
          "PF-036": ("Department nomination", "SMU Office of National Undergraduate Fellowships"),
          "PF-037": ("Department nomination", "SMU campus nomination (Office of National Undergraduate Fellowships)"),
          "PF-011": ("Unconfirmed", ""), "PF-023": ("Unconfirmed", ""), "PF-024": ("Unconfirmed", ""),
          "PF-025": ("Unconfirmed", ""), "PF-026": ("Unconfirmed", ""), "PF-027": ("Unconfirmed", ""),
          # Dec 7 batch, read from application_route
          "PF-040": ("Department nomination", "Your Ph.D. department (one nominee per department)"),
          "PF-041": ("Department nomination", "Your Ph.D. department (limited nominations)"),
          "PF-042": ("Department nomination", "Your Ph.D. department (one nominee per department)"),
          "PF-056": ("Department nomination", "Graduate Program in Religious Studies Steering Committee"),
          "PF-068": ("Department nomination", "Mathematics graduate program"),
          "PF-065": ("Unconfirmed", ""), "PF-066": ("Unconfirmed", ""),
          "PF-077": ("Unconfirmed", "")}   # the Law page does not say how to apply
# How an applicant is considered automatically (admission_trigger), from application_route.
TRIGGER = {"PF-045": "Applying to the SMU Economics Ph.D. program",
           "PF-067": "The Mathematics Ph.D. application (explain what you know about Richard Haberman's work)",
           "PF-070": "Applying to any SMU Cox MS program",
           "PF-071": "Answering Yes to ambassador consideration on the Cox MS application",
           "PF-073": "The Meadows audition or portfolio for admission",
           "PF-074": "Applying to SMU as a first-year student",
           "PF-075": "Admission to a Dallas-based Perkins degree program",
           "PF-076": "The LL.M. admission application"}
# (administering_school, eligible_schools, eligible_programs) only where the seed names the school.
SCHOOL = {"PF-003": ("MOODY", "", ""), "PF-004": ("COX", "COX", "COX:BBA"), "PF-008": ("DEDMAN", "DEDMAN", ""),
          "PF-009": ("MOODY", "", ""), "PF-010": ("MOODY", "", ""), "PF-011": ("DEDMAN", "", ""),
          "PF-015": ("LYLE", "", ""), "PF-016": ("DEDMAN", "DEDMAN", ""), "PF-017": ("DEDMAN", "DEDMAN", ""),
          "PF-027": ("MEADOWS", "", ""), "PF-028": ("MEADOWS", "MEADOWS", "MEADOWS:BA-FILM"),
          "PF-029": ("MEADOWS", "MEADOWS", "MEADOWS:BA-FILM"), "PF-038": ("", "PERKINS", "PERKINS:MDIV"),
          # Dec 7 batch
          "PF-040": ("MOODY", "", ""), "PF-041": ("MOODY", "", ""), "PF-042": ("MOODY", "", ""),
          "PF-045": ("DEDMAN", "DEDMAN", ""), "PF-052": ("SIMMONS", "", ""),
          "PF-053": ("MEADOWS", "MEADOWS", ""), "PF-054": ("LAW", "LAW", ""),
          "PF-055": ("PERKINS", "PERKINS", ""), "PF-056": ("DEDMAN", "DEDMAN", ""),
          "PF-057": ("PERKINS", "PERKINS;DEDMAN", ""), "PF-058": ("PERKINS", "", ""),
          "PF-062": ("DEDMAN", "DEDMAN", ""), "PF-063": ("COX", "", ""), "PF-064": ("MEADOWS", "", ""),
          "PF-065": ("DEDMAN", "DEDMAN", "DEDMAN:PHD-MATH"), "PF-066": ("DEDMAN", "DEDMAN", "DEDMAN:PHD-MATH"),
          "PF-067": ("DEDMAN", "DEDMAN", "DEDMAN:PHD-MATH"), "PF-068": ("DEDMAN", "DEDMAN", "DEDMAN:PHD-MATH"),
          "PF-069": ("DEDMAN", "DEDMAN", ""), "PF-070": ("COX", "COX", ""), "PF-071": ("COX", "COX", ""),
          "PF-072": ("LYLE", "LYLE", ""), "PF-073": ("MEADOWS", "MEADOWS", ""),
          "PF-075": ("PERKINS", "PERKINS", ""), "PF-076": ("LAW", "LAW", "LAW:LLM"),
          "PF-077": ("LAW", "LAW", "LAW:LLM")}
# What the money pays for, from funding_use. "Education" stays "Not stated" for tuition: the seed
# does not split tuition from other education costs.
PAYS = {"Tuition": ("Tuition and fees", "Yes"), "Tuition and education expenses": ("Tuition and fees", "Yes"),
        "Taos tuition and possible room/board": ("Tuition and fees", "Yes"),
        "Tuition, insurance and stipend": ("Tuition waiver and stipend", "Yes"),
        "Tuition, fees and living stipend": ("Tuition waiver and stipend", "Yes"),
        "Education": ("General education costs", "Not stated"), "Seminary education": ("General education costs", "Not stated"),
        "Study abroad": ("Study abroad costs", "Not stated"),
        "Credit-bearing study or internship abroad": ("Study abroad costs", "Not stated"),
        "Future graduate or professional education": ("Future graduate school costs", "No"),
        "Emergency living expenses": ("Emergency living costs", "No"),
        "Conference travel or registration": ("Travel reimbursement", "No"),
        "Hourly wages": ("Wages for work", "No"), "Faculty research wages": ("Wages for work", "No"),
        "Internship earnings": ("Wages for work", "No"),
        "Summer research stipend": ("Stipend", "No"), "Summer service or ethics research stipend": ("Stipend", "No"),
        "Community internship stipend": ("Stipend", "No"), "Support for an unpaid internship": ("Stipend", "No"),
        "Peace and justice service experience": ("Stipend", "No"),
        "Summer salary, research travel or expenses": ("Stipend", "No"),
        "Research, conferences and professional expenses": ("Research and project expenses", "No"),
        "Research expenses or conference travel": ("Research and project expenses", "No"),
        "International or multicultural research": ("Research and project expenses", "No"),
        "Capstone project expenses": ("Research and project expenses", "No"),
        "Venture seed funding": ("Research and project expenses", "No"),
        "Artistic project expenses": ("Research and project expenses", "No"),
        "Creative achievement prize": ("Prize money", "No"), "Screenwriting prize": ("Prize money", "No"),
        "Organization project": ("Organization project funds", "No")}
# Can a master's or professional student apply? From eligible_levels + the seed's own notes.
MASTERS = {"PF-002": "Names professional/master's students",   # "Professional students explicitly included"
           "PF-038": "Names professional/master's students",   # "Professional master's explicitly included for MDiv only"
           "PF-001": "Any graduate student", "PF-006": "Any graduate student", "PF-007": "Any graduate student",
           "PF-008": "Any graduate student", "PF-019": "Any graduate student", "PF-020": "Any graduate student",
           "PF-039": "Any graduate student",
           "PF-075": "Names professional/master's students",   # any Dallas-based Perkins degree
           "PF-076": "Names professional/master's students", "PF-077": "Names professional/master's students",  # LL.M.
           "PF-003": "Unclear",   # "confirm Cox participation with administrator"
           "PF-011": "Unclear",   # "Graduate program scope should be confirmed"
           "PF-023": "Unclear", "PF-024": "Unclear", "PF-025": "Unclear", "PF-026": "Unclear", "PF-032": "Unclear"}
TAGS = {"Research": ["PF-008", "PF-009", "PF-010", "PF-011", "PF-012", "PF-013", "PF-014", "PF-015", "PF-016",
                     "PF-017", "PF-018", "PF-036"],
        "Study Abroad": ["PF-018", "PF-022", "PF-023", "PF-024", "PF-025", "PF-026", "PF-035"],
        "Business": ["PF-004", "PF-030", "PF-031"], "Arts": ["PF-027", "PF-028", "PF-029"],
        "Public Service": ["PF-006", "PF-007", "PF-020", "PF-037"], "Emergency Aid": ["PF-002"],
        "Community Service": ["PF-007", "PF-020"], "STEM": ["PF-015", "PF-036"]}
for _tag, _ids in {"Research": ["PF-045", "PF-046", "PF-052", "PF-056", "PF-057", "PF-061", "PF-064", "PF-068",
                                "PF-069"],
                   "Public Service": ["PF-054", "PF-061"], "Law": ["PF-054", "PF-076", "PF-077"], "Arts": ["PF-053", "PF-064", "PF-073"],
                   "Business": ["PF-063", "PF-070", "PF-071"],
                   "STEM": ["PF-065", "PF-066", "PF-067", "PF-068", "PF-072"], "Engineering": ["PF-072"],
                   "First-Generation": ["PF-052"], "Study Abroad": ["PF-057"]}.items():
    TAGS.setdefault(_tag, []).extend(_ids)
UNSURE = ("confirm", "verify", "unverified", "unclear")


# Funding-relevance review (Dec 7, 2026). Kept for students: scholarships, grants, funded fellowships,
# emergency aid, prizes, and paid internships or research programs whose official source names a stipend
# or grant. Hidden from student search and both chats (still stored as source records): ordinary paid jobs,
# where the source describes hourly wages or pay for work and no stipend or tuition support.
NOT_FUNDING = {
    "PF-013": "Campus job: the official page says research assistants are paid an hourly wage through SMU payroll, "
              "like other hourly employees, with no stipend or tuition support.",
    "PF-016": "Paid research job: the official page says the program gives awards to faculty so they can "
              "compensate students for their research time. No stipend or tuition support is named.",
    "PF-019": "Paid internship: the official page says only that students are paid four times during the "
              "internship. No stipend, grant, or tuition support is named.",
    # Dec 7 fellowship batch, decided by jessica ("yes hide"): kept as records, hidden from students.
    "PF-052": "No money named: McNair is a research-preparation program; the official page names no stipend, "
              "grant, or tuition support.",
    "PF-063": "Paid job: the official page describes paid research placements (wages), with no stipend or "
              "tuition support.",
}
# Kept on the team's decision (Dec 7, "keep as email opportunity"): the only source is the Cox Graduate
# Admissions (MS Programs) email reply of Dec 3, 2026. The app needs one page to link students to, so the link is
# Cox's MS FAQ page, where applicants reach that office; the notes say the source is the email.
EMAIL_SOURCE_PAGE = {"PF-071": "https://www.smu.edu/cox/ms-degrees/faqs"}
HOLD = {}
INCOMING_NOTE = "for incoming/admitted applicants"
# Rows whose text names both new and current students.
STATUS_OVERRIDES = {"PF-062": "Both",   # SMU undergraduates continuing into a Dedman master's
                    "PF-072": "Both"}   # "Admitted incoming first-year ... and continuing Lyle students"


def pays_for(use):
    """(pays_for_category, helps_with_tuition) from the sheet's funding_use. The Dec 7 batch lists several
    uses separated by semicolons (e.g. "Stipend;Tuition;Health insurance"); the strongest one decides."""
    if use in PAYS:
        return PAYS[use]
    parts = {p.strip().lower() for p in (use or "").split(";") if p.strip()}
    if not parts:
        return ("Not stated", "Not stated")
    if "tuition" in parts:
        return ("Tuition waiver and stipend", "Yes") if "stipend" in parts else ("Tuition and fees", "Yes")
    if "stipend" in parts:
        return ("Stipend", "No")
    if "wages" in parts:
        return ("Wages for work", "No")
    if any(w in p for p in parts for w in ("research", "project", "dissertation")):
        return ("Research and project expenses", "No")
    if "travel" in parts:
        return ("Travel reimbursement", "No")
    if "education" in parts:
        return ("General education costs", "Not stated")
    raise KeyError(f"funding_use '{use}' has no pays-for rule in pony/seed.py")


def convert(rows, template_cols):
    imp, det = [], []
    for r in rows:
        k = r["opportunity_id"].strip()
        if k in HOLD:
            continue
        method, nominator = METHOD.get(k, ("Separate application", ""))
        if k in TRIGGER:
            method = "Automatic with admission"
        incoming = INCOMING_NOTE in (r["eligibility_and_cycle_notes"] or "").lower()
        admin, schools, programs = SCHOOL.get(k, ("", "", ""))
        pays, tuition = pays_for(r["funding_use"])
        use = ", ".join(p.strip() for p in (r["funding_use"] or "").split(";") if p.strip())
        bits = [(use[:1].upper() + use[1:] + ".") if use else "What it pays for is not stated."]
        if r["amount_terms"]:
            bits.append(r["amount_terms"])
        bits.append(f"Cycle: {r['cycle']} ({r['cycle_status'].replace('_', ' ')} as of {r['checked_on']}).")
        unsure = k in EMAIL_SOURCE_PAGE or (r["eligible_levels"] in ("Program-specific", "Student organization")
                  or any(w in (r["eligibility"] + " " + r["eligibility_and_cycle_notes"]).lower() for w in UNSURE))
        tags = [t for t, ids in TAGS.items() if k in ids]
        imp.append({
            "title": r["title"], "provider": r["provider"], "funding_type": TYPE[r["funding_type"]],
            "eligible_levels": LEVEL_OVERRIDES.get(k, LEVELS[r["eligible_levels"]]), "student_status": STATUS_OVERRIDES.get(k, "Incoming" if incoming else "Continuing"),
            "administering_school": admin, "eligible_schools": schools, "eligible_programs": programs,
            "consideration_method": method, "admission_trigger": TRIGGER.get(k, ""), "nominator": nominator,
            "description": " ".join(bits), "award_amount": r["amount_usd"], "deadline": r["deadline"],
            "official_info_url": r["official_url"] or EMAIL_SOURCE_PAGE.get(k, ""), "application_url": "",
            "eligibility_requirements": r["eligibility"], "eligibility_min_gpa": "", "selection_factors": "",
            "renewal_requirements": "", "renewal_min_gpa": "",
            "eligibility_status": "Needs verification" if unsure else "Confirmed", "interest_tags": ";".join(tags)})
        assert list(imp[-1]) == template_cols
        det.append({
            "source_key": k, "title": r["title"], "provider": r["provider"], "opportunity_type": r["funding_type"],
            "funding_use": use, "pays_for_category": pays, "helps_with_tuition": tuition,
            "amount_terms": r["amount_terms"], "eligible_levels_source": r["eligible_levels"],
            "eligibility_text": r["eligibility"],
            "masters_eligibility": MASTERS.get(k, "Not eligible"),
            "personal_aid": "0" if r["eligible_levels"] == "Student organization" else "1",
            "application_route": r["application_route"], "cycle": r["cycle"], "cycle_status": r["cycle_status"],
            "opens_on": r["opens_on"], "cycle_notes": r["eligibility_and_cycle_notes"],
            "supporting_urls": r["supporting_urls"], "checked_on": r["checked_on"],
            "shown_to_students": "0" if k in NOT_FUNDING else "1", "review_note": NOT_FUNDING.get(k, "")})
    return imp, det


def template_columns():
    return next(csv.reader(open(TEMPLATE, encoding="utf-8-sig")))


def _read(path):
    return list(csv.DictReader(open(path, encoding="utf-8-sig")))


def read_seed(path=SEED):
    """The seed sheet, with the Dec 7 batch applied: each checked update replaces its row (same ID, so the
    listing and every student save are kept), and the new opportunities are added after."""
    rows = _read(path)
    if Path(path) != SEED:
        return rows                                   # another sheet: import exactly that sheet
    by_id = {r["opportunity_id"].strip(): i for i, r in enumerate(rows)}
    if BATCH_UPDATES.exists():
        for u in _read(BATCH_UPDATES):
            k = u["opportunity_id"].strip()
            if k not in by_id:
                raise ValueError(f"update row {k} is not in the seed sheet")
            rows[by_id[k]] = u
    for batch in (BATCH_NEW, BATCH_INTL):
        if not batch.exists():
            continue
        for n in _read(batch):
            k = n["opportunity_id"].strip()
            if k in by_id:
                raise ValueError(f"new row {k} already exists; put it in the updates sheet")
            by_id[k] = len(rows)
            rows.append(n)
    return rows


def version():
    """Fingerprint of everything that decides the imported listings, so a changed sheet loads once."""
    import hashlib
    h = hashlib.sha1()
    for p in (SEED, BATCH_NEW, BATCH_UPDATES, BATCH_INTL, Path(__file__)):
        h.update(p.read_bytes() if p.exists() else b"")
    return h.hexdigest()[:12]


def to_csv_text(data):
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=list(data[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(data)
    return out.getvalue()


def write_outputs(path=SEED):
    rows = read_seed(path)
    imp, det = convert(rows, template_columns())
    OUT_IMPORT.write_text(to_csv_text(imp), encoding="utf-8")
    OUT_DETAILS.write_text(to_csv_text(det), encoding="utf-8")
    return len(imp)
