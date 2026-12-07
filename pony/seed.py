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
TEMPLATE = ROOT / "data" / "import_template.csv"
OUT_IMPORT = ROOT / "data" / "seed_import.csv"
OUT_DETAILS = ROOT / "data" / "seed_details.csv"
UG = "Freshman;Sophomore;Junior;Senior"

LEVELS = {"Undergraduate": UG, "Graduate": "Graduate", "Doctoral": "PhD", "Professional master's": "Professional",
          "Undergraduate; Graduate": UG + ";Graduate", "Undergraduate; Graduate; Professional": UG + ";Graduate",
          # Not a class year in the seed: listed for every level, flagged Needs verification, and the seed's
          # own wording is kept in listing_details.eligible_levels_source.
          "Program-specific": UG + ";Graduate", "Student organization": UG + ";Graduate"}
# Class years narrowed only where the seed's eligibility text names them.
LEVEL_OVERRIDES = {"PF-004": "Junior;Senior",            # "Upper-class BBA students"
                   "PF-018": "Sophomore;Junior",         # "Second- or third-year ... Honors students"
                   "PF-028": "Senior", "PF-029": "Senior",  # "Graduating Film and Media Arts majors"
                   "PF-036": "Sophomore;Junior",         # "Sophomore or junior"
                   "PF-037": "Junior"}                   # "Apply during undergraduate junior ... year"
TYPE = {"Scholarship": "Scholarship", "External scholarship": "Scholarship", "Scholarship application pool": "Scholarship",
        "Grant": "Grant", "Emergency aid": "Grant", "Travel grant": "Grant", "Research grant": "Grant",
        "Project grant": "Grant", "Internship grant": "Grant", "Organization grant": "Grant",
        "Fellowship": "Fellowship", "Research fellowship": "Fellowship", "Dissertation fellowship": "Fellowship",
        "Project fellowship": "Fellowship", "Paid research": "Assistantship", "Paid internship": "Assistantship",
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
          "PF-025": ("Unconfirmed", ""), "PF-026": ("Unconfirmed", ""), "PF-027": ("Unconfirmed", "")}
# (administering_school, eligible_schools, eligible_programs) only where the seed names the school.
SCHOOL = {"PF-003": ("MOODY", "", ""), "PF-004": ("COX", "COX", "COX:BBA"), "PF-008": ("DEDMAN", "DEDMAN", ""),
          "PF-009": ("MOODY", "", ""), "PF-010": ("MOODY", "", ""), "PF-011": ("DEDMAN", "", ""),
          "PF-015": ("LYLE", "", ""), "PF-016": ("DEDMAN", "DEDMAN", ""), "PF-017": ("DEDMAN", "DEDMAN", ""),
          "PF-027": ("MEADOWS", "", ""), "PF-028": ("MEADOWS", "MEADOWS", "MEADOWS:BA-FILM"),
          "PF-029": ("MEADOWS", "MEADOWS", "MEADOWS:BA-FILM"), "PF-038": ("", "PERKINS", "PERKINS:MDIV")}
# What the money pays for, from funding_use. "Education" stays "Not stated" for tuition: the seed
# does not split tuition from other education costs.
PAYS = {"Tuition": ("Tuition and fees", "Yes"), "Tuition and education expenses": ("Tuition and fees", "Yes"),
        "Taos tuition and possible room/board": ("Tuition and fees", "Yes"),
        "Tuition, insurance and stipend": ("Tuition waiver and stipend", "Yes"),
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
           "PF-003": "Unclear",   # "confirm Cox participation with administrator"
           "PF-011": "Unclear",   # "Graduate program scope should be confirmed"
           "PF-023": "Unclear", "PF-024": "Unclear", "PF-025": "Unclear", "PF-026": "Unclear", "PF-032": "Unclear"}
TAGS = {"Research": ["PF-008", "PF-009", "PF-010", "PF-011", "PF-012", "PF-013", "PF-014", "PF-015", "PF-016",
                     "PF-017", "PF-018", "PF-036"],
        "Study Abroad": ["PF-018", "PF-022", "PF-023", "PF-024", "PF-025", "PF-026", "PF-035"],
        "Business": ["PF-004", "PF-030", "PF-031"], "Arts": ["PF-027", "PF-028", "PF-029"],
        "Public Service": ["PF-006", "PF-007", "PF-020", "PF-037"], "Emergency Aid": ["PF-002"],
        "Community Service": ["PF-007", "PF-020"], "STEM": ["PF-015", "PF-036"]}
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
}


def convert(rows, template_cols):
    imp, det = [], []
    for r in rows:
        k = r["opportunity_id"].strip()
        method, nominator = METHOD.get(k, ("Separate application", ""))
        admin, schools, programs = SCHOOL.get(k, ("", "", ""))
        pays, tuition = PAYS[r["funding_use"]]
        bits = [r["funding_use"] + "."]
        if r["amount_terms"]:
            bits.append(r["amount_terms"])
        bits.append(f"Cycle: {r['cycle']} ({r['cycle_status'].replace('_', ' ')} as of {r['checked_on']}).")
        unsure = (r["eligible_levels"] in ("Program-specific", "Student organization")
                  or any(w in (r["eligibility"] + " " + r["eligibility_and_cycle_notes"]).lower() for w in UNSURE))
        tags = [t for t, ids in TAGS.items() if k in ids]
        imp.append({
            "title": r["title"], "provider": r["provider"], "funding_type": TYPE[r["funding_type"]],
            "eligible_levels": LEVEL_OVERRIDES.get(k, LEVELS[r["eligible_levels"]]), "student_status": "Continuing",
            "administering_school": admin, "eligible_schools": schools, "eligible_programs": programs,
            "consideration_method": method, "admission_trigger": "", "nominator": nominator,
            "description": " ".join(bits), "award_amount": r["amount_usd"], "deadline": r["deadline"],
            "official_info_url": r["official_url"], "application_url": "",
            "eligibility_requirements": r["eligibility"], "eligibility_min_gpa": "", "selection_factors": "",
            "renewal_requirements": "", "renewal_min_gpa": "",
            "eligibility_status": "Needs verification" if unsure else "Confirmed", "interest_tags": ";".join(tags)})
        assert list(imp[-1]) == template_cols
        det.append({
            "source_key": k, "title": r["title"], "provider": r["provider"], "opportunity_type": r["funding_type"],
            "funding_use": r["funding_use"], "pays_for_category": pays, "helps_with_tuition": tuition,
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


def read_seed(path=SEED):
    return list(csv.DictReader(open(path, encoding="utf-8-sig")))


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
    return len(rows)
