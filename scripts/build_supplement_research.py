"""Builds the VERIFIED demo dataset: real funding that CURRENT SMU students can pursue.

Writes two files from the records below (one record per opportunity):
  data/verified_current_students.csv          import-ready, exact headers of data/import_template.csv
  data/verified_current_students_sources.csv  the companion source sheet: what each award pays for,
                                              application status on the reference date, how to apply,
                                              master's/professional eligibility, sources, date checked.

Every fact below was read on an official SMU page (and the sponsor's own page for outside awards)
on December 6, 2026 (US Central time). Rules followed:
  * deadline is filled in ONLY when an official page prints a full date for the CURRENT cycle that is
    still ahead of the reference date. Last cycle's dates and dates with no year go in deadline_note.
  * award_amount is filled in only for one plain published number ("up to $750"). Ranges, conflicts
    between pages, and "varies" stay blank and are explained in amount_note.
  * application_status is "Open" or "Rolling" only when an official page supports it on Dec 6, 2026.
  * masters_eligibility separates "Names professional/master's students" from "Any graduate student"
    from "Unclear" (a page that says "graduate students" but adds research or department rules)
    from "Not eligible".

Run:  python scripts/build_verified_catalog.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "data" / "import_template.csv"
OUT_IMPORT = ROOT / "data" / "supplement" / "claude_research_import.csv"
OUT_SOURCES = ROOT / "data" / "supplement" / "claude_research_sources.csv"
REFERENCE_DATE = "2026-12-06"
CHECKED = "2026-12-06"

SOURCE_COLUMNS = ["source_key", "title", "provider", "smu_relationship", "pays_for_category", "pays_for",
                  "helps_with_tuition", "amount_note", "eligible_students", "masters_eligibility",
                  "masters_note", "how_to_apply", "application_status", "status_as_of", "deadline_note",
                  "official_info_url", "application_url", "sponsor_url", "other_official_pages",
                  "date_checked", "verification_notes"]

UG = "Freshman;Sophomore;Junior;Senior"
MOODY_FUND = "https://www.smu.edu/moody/funding"
ONUF = "https://www.smu.edu/provost/saes/academic-enrichment/national-undergraduate-fellowships/featured-awards"
COUNSELING = "https://www.smu.edu/simmons/academics/counseling/ms-counseling/scholarships/current-students"
COUNSELING_APP = "https://gradadmission.smu.edu/register/counselingscholarshipapp"
ALUMNI = "https://www.smu.edu/alumni/resources/scholarships"

R = []  # (import row dict, source row dict)


def add(key, imp, src):
    base = {c: "" for c in ("title", "provider", "funding_type", "eligible_levels", "student_status",
                            "administering_school", "eligible_schools", "eligible_programs",
                            "consideration_method", "admission_trigger", "nominator", "description",
                            "award_amount", "deadline", "official_info_url", "application_url",
                            "eligibility_requirements", "eligibility_min_gpa", "selection_factors",
                            "renewal_requirements", "renewal_min_gpa", "eligibility_status", "interest_tags")}
    base.update(imp)
    base["student_status"] = base["student_status"] or "Continuing"
    s = {c: "" for c in SOURCE_COLUMNS}
    s.update(src)
    s.update(source_key=key, title=base["title"], provider=base["provider"],
             official_info_url=base["official_info_url"], application_url=base["application_url"],
             status_as_of=REFERENCE_DATE, date_checked=CHECKED)
    R.append((base, s))


# ---------------------------------------------------------------- alumni scholarships (open now)
for key, name, board, app in (
        ("PF-001", "Black Alumni of SMU Scholarship", "Black Alumni Board",
         "https://blog.smu.edu/agar/blackalumnischolarship/"),
        ("PF-002", "Latino Alumni of SMU Scholarship", "Latino Alumni Board",
         "https://blog.smu.edu/agar/latinoalumnischolarship/"),
        ("PF-003", "Asian Pacific Islander Alumni of SMU Scholarship", "Asian Pacific Islander Alumni Board",
         "https://blog.smu.edu/agar/asian-pacific-islander-alumni-scholarship-application/")):
    add(key, {
        "title": name, "provider": f"SMU Alumni Relations ({board})", "funding_type": "Scholarship",
        "eligible_levels": "Sophomore;Junior;Senior;Graduate", "consideration_method": "Separate application",
        "description": (f"Scholarship from the {board.replace(' Board', '')} community of SMU for current full-time "
                        "students, awarded for the 2026-2027 academic year. SMU's alumni page says these "
                        "scholarships go toward tuition and fees. Apply with the online form and an essay by "
                        "11:59 p.m. CT on December 31, 2026."),
        "deadline": "2026-12-31", "official_info_url": ALUMNI, "application_url": app,
        "eligibility_requirements": ("Current SMU undergraduate or graduate student with full-time status;"
                                     "At least a rising sophomore, up to and including graduate students;"
                                     "Financial need as determined by the Office of Financial Aid;"
                                     "Active member of an eligible SMU-sanctioned student organization listed on the form"),
        "eligibility_min_gpa": "3.0", "selection_factors": "Essay attached to the application",
        "eligibility_status": "Confirmed", "interest_tags": "Leadership;Community Service",
    }, {
        "smu_relationship": f"SMU-administered: SMU Alumni Relations scholarship supported by the {board}",
        "pays_for_category": "Tuition and fees", "pays_for": "Tuition and fees (SMU alumni scholarships page)",
        "helps_with_tuition": "Yes", "amount_note": "Not published: number and amounts of awards vary each year",
        "eligible_students": "Full-time current undergraduates (rising sophomore or above) and graduate students",
        "masters_eligibility": "Any graduate student",
        "masters_note": ("Graduate students are explicitly included with no school or degree limit, so a full-time Cox "
                         "MSBA student can apply if they meet the GPA, need, and student-organization rules."),
        "how_to_apply": "Fill out the online application form and attach the essay before 11:59 p.m. CT, Dec 31, 2026",
        "application_status": "Open",
        "deadline_note": ("Due 11:59 p.m. CT, Thursday, December 31, 2026 (2026-2027 application). "
                          "SMU's alumni page: applications open at the start of the fall semester and close December 31."),
        "verification_notes": "2026-2027 application form is posted with the Dec 31, 2026 deadline; recipients notified early 2027.",
    })

# ---------------------------------------------------------------- Cox
add("PF-004", {
    "title": "Cox Junior and Senior Business Scholarships", "provider": "SMU Cox School of Business",
    "funding_type": "Scholarship", "eligible_levels": "Sophomore;Junior", "administering_school": "COX",
    "eligible_schools": "COX", "eligible_programs": "COX:BBA", "consideration_method": "Separate application",
    "description": ("Donor-funded scholarships for upper-class Cox BBA students. Cox emails the application to "
                    "Cox students at the beginning of each spring semester, and awards are for the following "
                    "academic year. The page does not publish amounts or a deadline."),
    "official_info_url": "https://www.smu.edu/cox/business-school-community/students/undergraduate-students/scholarships",
    "eligibility_requirements": "Current Cox BBA student moving into junior or senior year",
    "selection_factors": "Donor criteria may include GPA, major, career interest, volunteer work, community service, or hometown",
    "eligibility_status": "Needs verification", "interest_tags": "Business",
}, {
    "smu_relationship": "SMU-administered by the Cox School of Business (BBA program)",
    "pays_for_category": "Not stated", "pays_for": "Scholarship for the following academic year; the page does not say which costs",
    "helps_with_tuition": "Not stated", "amount_note": "Not published",
    "eligible_students": "Upper-class Cox BBA students (apply in spring for the next academic year)",
    "masters_eligibility": "Not eligible", "masters_note": "BBA (undergraduate) students only.",
    "how_to_apply": "Watch your SMU email: Cox sends the application to Cox students at the start of spring semester",
    "application_status": "Not open yet",
    "deadline_note": "Application is emailed at the beginning of each spring semester; no deadline is published.",
    "verification_notes": ("Class years entered as Sophomore;Junior because students apply in spring for the next "
                           "year as juniors or seniors; confirm with Cox. Questions: Mane Desk, manedesk@smu.edu."),
})
add("PF-005", {
    "title": "Niemi Center Research Fellowships", "provider": "SMU Cox Niemi Center",
    "funding_type": "Fellowship", "eligible_levels": "Sophomore;Junior;Senior;Graduate", "administering_school": "COX",
    "consideration_method": "Separate application",
    "description": ("Paid, part-time research fellowships (10 to 20 hours a week) with the George W. Bush Institute "
                    "or with SMU faculty, centers, and institutes. Positions are posted as they become available. "
                    "Apply by emailing the application PDF and your resume to niemicenter@smu.edu."),
    "official_info_url": "https://www.smu.edu/cox/centers-institutes/niemi-center/fellowship-program",
    "application_url": "https://www.smu.edu/-/media/site/cox/centersandinstitutes/niemicenter/niemi-center-fellowship-application.pdf",
    "eligibility_requirements": ("Must be an enrolled SMU student;Undergraduates apply in sophomore year or later;"
                                 "First-year graduate students usually wait until their second semester"),
    "eligibility_status": "Confirmed", "interest_tags": "Research;Business;Public Service",
}, {
    "smu_relationship": ("SMU-administered by the Cox Niemi Center; Bush Institute fellowships are applied for "
                         "through the Niemi Center only (do not contact the Bush Institute)"),
    "pays_for_category": "Wages for work", "pays_for": "Paid research position (pay for 10-20 hours of work a week)",
    "helps_with_tuition": "No", "amount_note": "Pay not published",
    "eligible_students": "Enrolled undergraduates (sophomore or later) and graduate students",
    "masters_eligibility": "Any graduate student",
    "masters_note": ("Graduate students are included with no degree limit, but first-year graduate students usually "
                     "must wait until their second semester. Positions are research jobs, not tuition aid."),
    "how_to_apply": "Email the completed application PDF and your resume to niemicenter@smu.edu",
    "application_status": "Rolling",
    "deadline_note": "No deadline published; positions are posted as they become available and usually start with a semester.",
    "verification_notes": "Rolling status rests on 'positions are posted as they become available'; a specific open position is not guaranteed.",
})

# ---------------------------------------------------------------- Moody / graduate
add("PF-006", {
    "title": "Moody Graduate Student Travel Grant", "provider": "SMU Moody School of Graduate and Advanced Studies",
    "funding_type": "Grant", "eligible_levels": "Graduate", "administering_school": "MOODY",
    "consideration_method": "Separate application",
    "description": ("Up to $750 toward travel to a conference where you present an accepted paper, poster, creative "
                    "project, or performance (registration for some virtual events). One grant per academic year. "
                    "Applications are accepted year-round, at least 10 business days before travel; no "
                    "retroactive awards."),
    "award_amount": "750",
    "official_info_url": "https://www.smu.edu/moody/funding/moody-grad-student-travel-grant",
    "application_url": "https://smu.az1.qualtrics.com/jfe/form/SV_3WAipLOMVPoU9cp",
    "eligibility_requirements": ("Graduate student presenting accepted work that names SMU;"
                                 "Sponsored by your department chair and graduate advisor;"
                                 "Proof of acceptance required;One grant per student per academic year"),
    "selection_factors": "Priority to requests with matching funds from other sources",
    "eligibility_status": "Needs verification", "interest_tags": "Research",
}, {
    "smu_relationship": "SMU-administered by the Moody School of Graduate and Advanced Studies",
    "pays_for_category": "Travel reimbursement",
    "pays_for": "Conference travel to present accepted work (Moody funding page: reimbursement up to $750); some virtual registration fees",
    "helps_with_tuition": "No", "amount_note": "Up to $750 per academic year",
    "eligible_students": "Graduate students presenting accepted work, sponsored by their department chair and graduate advisor",
    "masters_eligibility": "Unclear",
    "masters_note": ("The page says 'graduate students' but requires sponsorship by a department chair and graduate "
                     "advisor and an accepted presentation. It does not say whether professional master's students "
                     "(such as Cox MSBA) qualify; ask travelgrants@smu.edu."),
    "how_to_apply": ("Tell your department administrator first, then submit one PDF (proposal, one-page CV, travel grant "
                     "form, proof of acceptance) through the online form at least 10 business days before travel"),
    "application_status": "Rolling",
    "deadline_note": "Year-round; submit at least 10 business days before travel (or before a virtual event).",
    "other_official_pages": MOODY_FUND,
})
add("PF-007", {
    "title": "Dedman Graduate Student Assembly Funding", "provider": "Dedman Graduate Student Assembly (GSA)",
    "funding_type": "Grant", "eligible_levels": "Graduate", "administering_school": "MOODY",
    "eligible_schools": "DEDMAN", "consideration_method": "Separate application",
    "description": ("Small grants for Dedman College graduate students, paid from student fees: up to $1,200 a year "
                    "for thesis or dissertation costs (including presenting at a conference, research travel, and "
                    "data), plus smaller amounts for attending a conference, copying, and professional memberships. "
                    "Apply any time before you need the money, or within 30 days of the activity."),
    "award_amount": "1200",
    "official_info_url": "https://www.smu.edu/moody/funding/gsa",
    "application_url": "https://www.smu.edu/-/media/site/moody/gsa/smu-gsa_application-for-funding-2025.pdf",
    "eligibility_requirements": ("Graduate student in a Dedman College department (Anthropology, Biological Sciences, Chemistry, "
                                 "Earth Sciences, Economics, English, History, Mathematics, Physics, Psychology, Religious Studies, Statistics)"),
    "eligibility_status": "Confirmed", "interest_tags": "Research",
}, {
    "smu_relationship": "Student-run assembly listed and hosted by the Moody School funding pages",
    "pays_for_category": "Research and project expenses",
    "pays_for": ("Thesis/dissertation costs incl. conference presentation travel and data (up to $1,200/yr), conference "
                 "attendance ($450), copying ($150), memberships ($300); paid back against receipts on an expense report"),
    "helps_with_tuition": "No", "amount_note": "Up to $1,200 a year across all categories",
    "eligible_students": "Graduate students in Dedman College departments",
    "masters_eligibility": "Not eligible",
    "masters_note": "Dedman College graduate departments only, so Cox MSBA students are not eligible; Dedman master's students are.",
    "how_to_apply": "Submit the GSA application form to your department's GSA representative; after approval, file the expense report, W-9, and receipts",
    "application_status": "Rolling",
    "deadline_note": "Moody funding page: apply any time before the funds are needed, or within 30 days of the activity.",
    "other_official_pages": MOODY_FUND,
    "verification_notes": "Forms on the page are labeled 2025 (W-9 2024); confirm the current form with your GSA representative.",
})
add("PF-008", {
    "title": "Moody Dissertation Fellowship", "provider": "SMU Moody School of Graduate and Advanced Studies",
    "funding_type": "Fellowship", "eligible_levels": "PhD", "administering_school": "MOODY",
    "consideration_method": "Department nomination", "nominator": "Your Ph.D. department",
    "description": ("One-year fellowship for Ph.D. students writing their dissertations whose research shows "
                    "exceptional promise. Includes a stipend, a tuition waiver, and health insurance. Recipients "
                    "must finish and defend the dissertation during the fellowship year. Departments nominate."),
    "official_info_url": "https://www.smu.edu/moody/funding/phd-fellows",
    "eligibility_requirements": "Ph.D. student in the dissertation-writing phase;Nominated by your department",
    "renewal_requirements": "Complete and defend the dissertation in the fellowship year",
    "eligibility_status": "Confirmed", "interest_tags": "Research",
}, {
    "smu_relationship": "SMU-administered by the Moody School; departments nominate",
    "pays_for_category": "Tuition waiver and stipend", "pays_for": "One-year stipend, tuition waiver, and health insurance",
    "helps_with_tuition": "Yes",
    "amount_note": "SMU pages disagree: Moody funding overview says $31,500 stipend; the Ph.D. fellows page says $30,000. Left blank.",
    "eligible_students": "Ph.D. students in the dissertation-writing phase",
    "masters_eligibility": "Not eligible", "masters_note": "Ph.D. students only.",
    "how_to_apply": "Ask your Ph.D. program director about department nomination",
    "application_status": "Not verified", "deadline_note": "No nomination deadline is published.",
    "other_official_pages": MOODY_FUND,
})
add("PF-009", {
    "title": "Dean's Dissertation Fellowship", "provider": "SMU Moody School of Graduate and Advanced Studies",
    "funding_type": "Fellowship", "eligible_levels": "PhD", "administering_school": "MOODY",
    "consideration_method": "Department nomination", "nominator": "Your Ph.D. department",
    "description": ("Lets Ph.D. students focus on finishing and defending the dissertation. The stipend matches the "
                    "standard Ph.D. stipend in the student's department, plus a tuition waiver and health insurance. "
                    "Departments nominate."),
    "official_info_url": "https://www.smu.edu/moody/funding/phd-fellows",
    "eligibility_requirements": "Ph.D. student in the dissertation-writing phase;Nominated by your department",
    "renewal_requirements": "Complete and defend the dissertation in the fellowship year",
    "eligibility_status": "Confirmed", "interest_tags": "Research",
}, {
    "smu_relationship": "SMU-administered by the Moody School; departments nominate",
    "pays_for_category": "Tuition waiver and stipend",
    "pays_for": "Stipend equal to the department's standard Ph.D. stipend, tuition waiver, and health insurance",
    "helps_with_tuition": "Yes", "amount_note": "No dollar amount published (matches department stipend)",
    "eligible_students": "Ph.D. students in the dissertation-writing phase",
    "masters_eligibility": "Not eligible", "masters_note": "Ph.D. students only.",
    "how_to_apply": "Ask your Ph.D. program director about department nomination",
    "application_status": "Not verified", "deadline_note": "No nomination deadline is published.",
    "other_official_pages": MOODY_FUND,
})

# ---------------------------------------------------------------- Simmons M.S. Counseling (professional master's)
COUN_COMMON = {"funding_type": "Scholarship", "eligible_levels": "Masters", "administering_school": "SIMMONS",
               "eligible_schools": "SIMMONS", "eligible_programs": "SIMMONS:MS-COUN",
               "consideration_method": "Separate application", "official_info_url": COUNSELING,
               "application_url": COUNSELING_APP, "eligibility_status": "Confirmed",
               "provider": "SMU Simmons School, M.S. in Counseling program"}
COUN_SRC = {"smu_relationship": "SMU-administered by the Simmons School M.S. in Counseling program",
            "masters_eligibility": "Names professional/master's students",
            "masters_note": "Written for current M.S. in Counseling students (a professional master's program). Not open to other programs.",
            "eligible_students": "Current SMU M.S. in Counseling students",
            "how_to_apply": "Use the program's scholarship application form (one form for all four awards)",
            "application_status": "Not verified",
            "verification_notes": "The page shows an Apply Now form and yearly deadlines but no opening date or year, so open/closed is not verified."}
add("PF-010", {**COUN_COMMON,
    "title": "Aurora Opportunity Scholarship",
    "description": ("For current M.S. in Counseling students who have finished at least one regular semester and "
                    "have volunteered with under-represented or marginalized populations. Bilingual ability is "
                    "considered but not required. Due April 15 for the following fall term."),
    "eligibility_requirements": ("Completed at least one regular semester in the program;Volunteer service with under-represented or "
                                 "marginalized populations;At least 6 credit hours each regular semester;500-word essay"),
    "eligibility_min_gpa": "3.0", "selection_factors": "Bilingual ability considered but not essential",
    "interest_tags": "Health;Community Service;Education"}, {**COUN_SRC,
    "pays_for_category": "Not stated", "pays_for": "Scholarship for the fall and spring terms; the page does not say which costs",
    "helps_with_tuition": "Not stated",
    "amount_note": "Page shows both '$4200 Scholarship' and '$2,100 for two semesters'; left blank until the program confirms.",
    "deadline_note": "Applications due April 15 for the following fall term (the page gives no year).",
})
add("PF-011", {**COUN_COMMON,
    "title": "Celestial Achievement Scholarship",
    "description": ("Merit scholarship for current M.S. in Counseling students with a record of achievement in "
                    "academics, leadership, engagement, and counseling-related experience. Financial need may be "
                    "considered. Due April 15 for the following fall term."),
    "eligibility_requirements": "Completed at least one regular semester in the program;At least 6 credit hours each regular semester;Brief essay",
    "eligibility_min_gpa": "3.5",
    "selection_factors": "Academics, leadership, engagement, and counseling-related experience;Financial need may be considered",
    "interest_tags": "Health;Leadership;Education"}, {**COUN_SRC,
    "pays_for_category": "Not stated", "pays_for": "Scholarship for the fall and spring terms; the page does not say which costs",
    "helps_with_tuition": "Not stated",
    "amount_note": "Page shows both '$4200 Scholarship' and '$2,100 for two semesters'; left blank until the program confirms.",
    "deadline_note": "Applications due April 15 for the following fall term (the page gives no year).",
})
add("PF-012", {**COUN_COMMON,
    "title": "Nova Summer Scholarship",
    "description": ("$2,100 toward summer coursework for one current M.S. in Counseling student each academic year "
                    "(self-nomination). Cannot be used for study abroad or SMU-in-Taos courses. Due April 15 for "
                    "the summer term."),
    "award_amount": "2100",
    "eligibility_requirements": ("Self-nomination;Good academic standing;At least six credit hours completed when applying;"
                                 "500-word statement on financial need and academic merit"),
    "eligibility_min_gpa": "3.5",
    "selection_factors": "Preference for academic, professional, or leadership achievements;Awarded to one student per academic year",
    "interest_tags": "Health;Education"}, {**COUN_SRC,
    "pays_for_category": "Tuition and fees", "pays_for": "Summer coursework in the M.S. in Counseling program (not study abroad or Taos)",
    "helps_with_tuition": "Yes", "amount_note": "$2,100, summer only",
    "deadline_note": "Applications due April 15 for the subsequent summer term (the page gives no year).",
})
add("PF-013", {**COUN_COMMON,
    "title": "Discovery Travel Scholarship",
    "description": ("$900 toward M.S. in Counseling coursework taken on a study abroad program or at SMU-in-Taos "
                    "in the summer. Based on merit and financial need; students who have not received it before "
                    "get preference. Due April 1 for the summer session."),
    "award_amount": "900",
    "eligibility_requirements": "Taking M.S. in Counseling coursework abroad or at SMU-in-Taos;At least 3 credit hours;FAFSA strongly encouraged",
    "eligibility_min_gpa": "3.0",
    "selection_factors": "Academic merit and financial need;Preference for students who have not received it before",
    "interest_tags": "Health;Study Abroad"}, {**COUN_SRC,
    "pays_for_category": "Study abroad costs", "pays_for": "Counseling coursework taken in study abroad or at SMU-in-Taos (summer)",
    "helps_with_tuition": "Yes", "amount_note": "$900, summer only",
    "deadline_note": "Applications due April 1 for the subsequent summer session (the page gives no year).",
})

# ---------------------------------------------------------------- university-wide support
add("PF-014", {
    "title": "SMU Student Emergency Fund", "provider": "SMU Office of the Dean of Students (Student Advocacy and Support)",
    "funding_type": "Grant", "eligible_levels": UG + ";Graduate", "consideration_method": "Separate application",
    "description": ("One-time emergency grant of up to $1,000 that does not need to be repaid, for urgent costs such as "
                    "rent, utilities, medical care, books, or travel for a family emergency. It cannot be used for "
                    "tuition and fees. Start with a Caring Community Connections referral or email "
                    "deanofstudents@smu.edu; decisions in 5 to 7 business days."),
    "award_amount": "1000",
    "official_info_url": "https://www.smu.edu/studentaffairs/dean-of-students/student-support/student-emergency-fund",
    "application_url": "https://cm.maxient.com/reportingform.php?SouthernMethodistUniv&layout_id=1",
    "eligibility_requirements": ("Currently enrolled undergraduate, graduate, or professional student;"
                                 "Completed at least one semester at SMU and enrolled in the semester of the request;"
                                 "Good financial standing with SMU (no past-due balance);"
                                 "Other options (aid, payment plans, insurance) already used;FAFSA/TAFSA if applicable"),
    "eligibility_status": "Confirmed", "interest_tags": "Emergency Aid",
}, {
    "smu_relationship": "SMU-administered by the Dean of Students office (committee includes Student Financial Services and Moody)",
    "pays_for_category": "Emergency living costs",
    "pays_for": "Urgent essential costs (rent, utilities, medical, books, emergency travel); NOT tuition or fees",
    "helps_with_tuition": "No", "amount_note": "Up to $1,000, one time",
    "eligible_students": "Currently enrolled undergraduate, graduate, and professional students after one semester at SMU",
    "masters_eligibility": "Names professional/master's students",
    "masters_note": "The page names graduate and professional students; a Cox MSBA student qualifies after one semester if the other rules are met.",
    "how_to_apply": "Submit a Caring Community Connections referral (or email deanofstudents@smu.edu), then the full application with documents",
    "application_status": "Rolling",
    "deadline_note": "No deadline; applications are not reviewed when SMU is closed (holidays, breaks, weekends).",
})
add("PF-015", {
    "title": "Maguire Public Service Fellowships", "provider": "SMU Maguire Center for Ethics and Public Responsibility",
    "funding_type": "Fellowship", "eligible_levels": UG + ";Graduate", "consideration_method": "Separate application",
    "description": ("Summer fellowships (with support from the Irby Family Foundation) for a public service project "
                    "or ethics research of at least 200 hours. Fellows receive a summer stipend; applicants explain why "
                    "the stipend is essential. Application: biography, 2-4 page proposal, a letter from the sponsoring "
                    "organization, and an SMU faculty or staff reference."),
    "official_info_url": "https://www.smu.edu/provost/ethics/studentengagement/fellowship",
    "application_url": "https://www.smu.edu/provost/ethics/studentengagement/fellowship/application",
    "eligibility_requirements": ("Full-time SMU undergraduate or graduate student;Return to campus in the fall after the fellowship;"
                                 "At least 200 hours of service during the project"),
    "eligibility_min_gpa": "3.0", "eligibility_status": "Confirmed", "interest_tags": "Public Service;Community Service",
}, {
    "smu_relationship": "SMU-administered by the Maguire Center for Ethics (funded with the Irby Family Foundation)",
    "pays_for_category": "Stipend", "pays_for": "Summer stipend while doing unpaid public service or ethics research",
    "helps_with_tuition": "No", "amount_note": "Per-fellow stipend not published",
    "eligible_students": "All full-time SMU undergraduate and graduate students with a 3.0 GPA",
    "masters_eligibility": "Any graduate student",
    "masters_note": "The page says all full-time undergraduate and graduate students; no degree limit.",
    "how_to_apply": "Submit the online application with biography, proposal, sponsor letter, and SMU reference",
    "application_status": "Not verified",
    "deadline_note": "The posted page still describes the 2026 cycle (return for fall 2026); no 2027 deadline is published yet.",
    "other_official_pages": "https://smu.edu/perkins/admission/affording-seminary/scholarships/outside-scholarships/maguireirbyfamily",
    "verification_notes": "Also listed on a Perkins School page as Maguire and Irby Family Public Service Internships (same program, not duplicated).",
})
add("PF-016", {
    "title": "SMU Abroad Scholarships", "provider": "SMU Abroad", "funding_type": "Scholarship",
    "eligible_levels": UG, "consideration_method": "Separate application",
    "description": ("Need-based scholarships of $500 to $4,000 for SMU Abroad programs. You apply from inside your SMU "
                    "Abroad program application by the Early Decision and Scholarship deadline (December 15 for May and "
                    "summer programs; January 15 for fall and academic year). You must be accepted to the program."),
    "official_info_url": "https://www.smu.edu/abroad/cost-and-aid/scholarships",
    "eligibility_requirements": ("Open SMU Abroad program application;Scholarship application submitted by the Early Decision deadline;"
                                 "Accepted to the program before accepting a scholarship"),
    "selection_factors": "Financial need as assessed by the Office of Financial Aid;Total funding available",
    "eligibility_status": "Needs verification", "interest_tags": "Study Abroad",
}, {
    "smu_relationship": "SMU-administered by SMU Abroad (need assessed by the Office of Financial Aid)",
    "pays_for_category": "Study abroad costs", "pays_for": "SMU Abroad program costs; the page does not split tuition from other costs",
    "helps_with_tuition": "Not stated", "amount_note": "$500 to $4,000 range (not stored as one number)",
    "eligible_students": "Students applying to an SMU Abroad program",
    "masters_eligibility": "Unclear", "masters_note": "The page does not say whether graduate students are eligible.",
    "how_to_apply": "Open the scholarship application inside your SMU Abroad program application",
    "application_status": "Not verified",
    "deadline_note": "Early Decision & Scholarship deadlines: Dec 15 (May/summer), Jan 15 (fall/year), Jun 15 (spring), Aug 15 (January); no years printed.",
    "other_official_pages": "https://smu.edu/Abroad/Get-Started/Dates-and-Deadlines",
    "verification_notes": "Class years entered as all undergraduate years; the page does not state class-year or graduate rules.",
})

# ---------------------------------------------------------------- paid research (undergraduate)
add("PF-017", {
    "title": "Undergraduate Research Assistantships (URA)", "provider": "SMU Office of Engaged Learning",
    "funding_type": "Assistantship", "eligible_levels": UG, "consideration_method": "Department nomination",
    "nominator": "A faculty member who hires you (faculty apply for URA funding)",
    "description": ("Part-time paid campus jobs working with faculty on research in any discipline. The Office of "
                    "Engaged Learning pays half of each URA (up to $1,500 a year); the recommended wage is $15 an hour. "
                    "Students do not apply to the office: ask professors directly or watch Engaged Learning's postings."),
    "official_info_url": "https://www.smu.edu/provost/saes/academic-enrichment/engaged-learning/research/undergraduate-research-assistant",
    "eligibility_requirements": "Current SMU undergraduate hired by a faculty member;I-9 with Human Resources for first-time employees",
    "eligibility_status": "Confirmed", "interest_tags": "Research",
}, {
    "smu_relationship": "SMU-administered by the Office of Engaged Learning (pays half the wage; faculty pay the rest)",
    "pays_for_category": "Wages for work", "pays_for": "Hourly wages for research work (recommended $15/hour, paid every two weeks)",
    "helps_with_tuition": "No", "amount_note": "Wage-based; total depends on hours (not stored as one number)",
    "eligible_students": "SMU undergraduates in any discipline recruited by faculty",
    "masters_eligibility": "Not eligible", "masters_note": "Undergraduate research positions.",
    "how_to_apply": "Contact professors whose research interests you; faculty submit the URA funding application",
    "application_status": "Not verified",
    "deadline_note": "No deadline published; contact engagedlearning@smu.edu for the current funding window.",
})
add("PF-018", {
    "title": "Summer Research Internship (SRI)", "provider": "SMU Office of Engaged Learning",
    "funding_type": "Assistantship", "eligible_levels": UG, "consideration_method": "Department nomination",
    "nominator": "A faculty mentor (faculty submit the application and recruit students)",
    "description": ("Paid summer research with an SMU faculty mentor: the standard package is $4,000 for about 30 "
                    "hours a week over 8 weeks (expanded package up to $6,000 over 10 weeks). Students must be "
                    "enrolled in both spring 2027 and fall 2027. Faculty apply; the faculty application opens January 20."),
    "official_info_url": "https://www.smu.edu/provost/saes/academic-enrichment/engaged-learning/research/summer-research-internship",
    "application_url": "https://blog.smu.edu/ugradresearch/summer-research-intensive-faculty-application/",
    "eligibility_requirements": "Current SMU undergraduate enrolled in spring 2027 and fall 2027;Recruited by a faculty mentor",
    "eligibility_status": "Confirmed", "interest_tags": "Research",
}, {
    "smu_relationship": "SMU-administered by the Office of Engaged Learning with faculty or department co-funding",
    "pays_for_category": "Wages for work", "pays_for": "Summer research stipend that pays for the student's research work",
    "helps_with_tuition": "No", "amount_note": "$4,000 standard or $6,000 expanded package (two options, not one number)",
    "eligible_students": "Current undergraduates enrolled spring 2027 and fall 2027",
    "masters_eligibility": "Not eligible", "masters_note": "Undergraduate program.",
    "how_to_apply": "Talk to a faculty mentor; the faculty member applies and recruits the student",
    "application_status": "Not open yet",
    "deadline_note": "Faculty application opens January 20 and closes in early March (page shows both March 1 and March 4; no year).",
})
add("PF-019", {
    "title": "Hamilton Undergraduate Research Scholars", "provider": "Dedman College Interdisciplinary Institute",
    "funding_type": "Assistantship", "eligible_levels": UG, "administering_school": "DEDMAN",
    "eligible_schools": "DEDMAN", "consideration_method": "Department nomination",
    "nominator": "A Dedman College faculty member (faculty submit the application)",
    "description": ("Paid research with Dedman College faculty: $12 to $15 an hour for up to 10 hours a week, up to "
                    "$3,000 for the year (up to $200 may go to research expenses). Faculty applied by August 7 for "
                    "the 2026-27 year, so the current round is closed."),
    "award_amount": "3000",
    "official_info_url": "https://www.smu.edu/-/media/site/dedman/dcii/calls/hamilton-scholars-cfa-ay-2026-27.pdf",
    "eligibility_requirements": "Dedman College undergraduate;In the United States for most work hours;Faculty mentor applies",
    "eligibility_status": "Confirmed", "interest_tags": "Research;Humanities;STEM",
}, {
    "smu_relationship": "SMU-administered by the Dedman College Interdisciplinary Institute (call for applications)",
    "pays_for_category": "Wages for work", "pays_for": "Hourly wages ($12-15/hour) plus up to $200 of research expenses",
    "helps_with_tuition": "No", "amount_note": "Up to $3,000 for the academic year ($1,500 for one semester)",
    "eligible_students": "Dedman College undergraduates with a faculty mentor",
    "masters_eligibility": "Not eligible", "masters_note": "Undergraduate program.",
    "how_to_apply": "Ask a Dedman faculty member to apply for you through the DCII Hamilton application",
    "application_status": "Closed for this cycle",
    "deadline_note": "2026-27 call: faculty applications due Friday, August 7 (2026-27 cycle, now past).",
    "verification_notes": "Contact Dr. Karisa Cloward (kcloward@smu.edu) about single-semester or next-year rounds.",
})
add("PF-020", {
    "title": "Big iDeas Pitch Contest", "provider": "SMU Office of Engaged Learning (Big iDeas)",
    "funding_type": "Award", "eligible_levels": UG, "consideration_method": "Separate application",
    "description": ("Up to $1,000 in seed funding for an undergraduate's early-stage idea after a 90-second live pitch. "
                    "Winners have 6 months to spend the money and attend E-Launch workshops. The 2026 contest "
                    "closed November 4, 2026."),
    "award_amount": "1000",
    "official_info_url": "https://www.smu.edu/provost/saes/academic-enrichment/engaged-learning/entrepreneurship/bigideas-contest",
    "application_url": "https://cglink.me/2vb/s596",
    "eligibility_requirements": "SMU undergraduate with an early-stage idea",
    "selection_factors": "90-second live pitch to judges",
    "eligibility_status": "Confirmed", "interest_tags": "Business;Leadership",
}, {
    "smu_relationship": "SMU-administered by the Office of Engaged Learning",
    "pays_for_category": "Research and project expenses", "pays_for": "Seed money to launch the student's idea (spent within 6 months)",
    "helps_with_tuition": "No", "amount_note": "Up to $1,000",
    "eligible_students": "Undergraduates", "masters_eligibility": "Not eligible",
    "masters_note": "The page names undergraduate students only.",
    "how_to_apply": "Short online application, then a 90-second pitch if selected",
    "application_status": "Closed for this cycle",
    "deadline_note": "2026 cycle: applications closed November 4, 2026; contest held November 13, 2026.",
    "verification_notes": "Big iDeas Business Plan Competition (up to $5,000, closed Sept 17, 2026) is on the same page; not added separately.",
})

# ---------------------------------------------------------------- outside awards with an SMU role
add("PF-021", {
    "title": "Barry Goldwater Scholarship", "provider": "Barry Goldwater Scholarship and Excellence in Education Foundation",
    "funding_type": "Scholarship", "eligible_levels": "Sophomore;Junior", "consideration_method": "Department nomination",
    "nominator": "SMU National Undergraduate Fellowships office (campus nomination)",
    "description": ("National scholarship for sophomores and juniors planning a research career in STEM: $7,500 a year "
                    "toward tuition, fees, and room and board. Every applicant must be nominated by their campus; SMU's "
                    "campus deadline is January 1."),
    "award_amount": "7500",
    "official_info_url": ONUF + "/goldwater", "application_url": "",
    "eligibility_requirements": "U.S. citizen or national;Current sophomore or junior;Intends a research career in a STEM field",
    "eligibility_min_gpa": "3.0", "eligibility_status": "Confirmed", "interest_tags": "STEM;Research",
}, {
    "smu_relationship": ("External award. SMU's National Undergraduate Fellowships office runs the campus process and "
                         "workshops (October and December); the Foundation requires campus nomination."),
    "pays_for_category": "Tuition and fees", "pays_for": "Tuition, mandatory fees, and room and board",
    "helps_with_tuition": "Yes", "amount_note": "$7,500 per year (sophomores receive it for two years)",
    "eligible_students": "Sophomores and juniors (U.S. citizens/nationals) planning STEM research careers",
    "masters_eligibility": "Not eligible", "masters_note": "Undergraduates only.",
    "how_to_apply": "Contact Dr. Brandon Gray Miller (bgmiller@smu.edu) and submit to SMU's campus process by January 1",
    "application_status": "Not verified",
    "deadline_note": ("SMU campus deadline: January 1 (no year printed). Foundation: applications open the first Tuesday "
                      "in September; nomination deadline the last Friday in January (no year printed)."),
    "sponsor_url": "https://goldwaterscholarship.gov/",
    "verification_notes": "Neither page prints a year, so the cycle is likely open but is not marked Open.",
})
add("PF-022", {
    "title": "Harry S. Truman Scholarship", "provider": "Harry S. Truman Scholarship Foundation",
    "funding_type": "Scholarship", "eligible_levels": "Junior", "consideration_method": "Department nomination",
    "nominator": "SMU National Undergraduate Fellowships office (campus nomination)",
    "description": ("National scholarship of up to $30,000 for graduate school for students preparing for public "
                    "service careers. SMU may nominate four students (plus three transfer students). Submit complete "
                    "materials to SMU's campus process by January 1; the Foundation's 2027 deadline is February 2, 2027."),
    "award_amount": "30000",
    "official_info_url": ONUF + "/truman",
    "eligibility_requirements": ("U.S. citizen or national;Penultimate year of a four-year degree (final year if graduating in three years or fewer);"
                                 "Plans graduate school for a public service career;Nominated by SMU"),
    "eligibility_status": "Confirmed", "interest_tags": "Public Service;Leadership",
}, {
    "smu_relationship": "External award. SMU's National Undergraduate Fellowships office runs the required campus nomination.",
    "pays_for_category": "Future graduate school costs", "pays_for": "Graduate school after SMU (not current SMU tuition)",
    "helps_with_tuition": "No", "amount_note": "Up to $30,000 for graduate school (SMU page)",
    "eligible_students": "Students in their penultimate undergraduate year (usually juniors)",
    "masters_eligibility": "Not eligible", "masters_note": "Undergraduates only.",
    "how_to_apply": "Contact Dr. Brandon Gray Miller (bgmiller@smu.edu); submit complete materials to SMU's campus process",
    "application_status": "Open",
    "deadline_note": ("SMU campus deadline: January 1 (year not printed on SMU's page). Foundation's 2027 application "
                      "deadline: February 2, 2027 (truman.gov)."),
    "sponsor_url": "https://www.truman.gov/apply/applying/important-dates",
    "verification_notes": "Open: truman.gov lists the 2027 competition with a Feb 2, 2027 deadline; SMU's campus step comes first.",
})
add("PF-023", {
    "title": "Benjamin A. Gilman International Scholarship", "provider": "U.S. Department of State (Gilman Program)",
    "funding_type": "Scholarship", "eligible_levels": UG, "consideration_method": "Separate application",
    "description": ("Up to $5,000 for study abroad costs (tuition, housing, meals, transportation) for undergraduates "
                    "who receive a Federal Pell Grant. SMU's National Undergraduate Fellowships office lists the award "
                    "and holds workshops. The fall 2026 Gilman cycle closed October 1, 2026."),
    "award_amount": "5000",
    "official_info_url": ONUF + "/gilman", "application_url": "https://www.gilmanscholarship.org/",
    "eligibility_requirements": ("U.S. citizen or national;Current undergraduate;Federal Pell Grant recipient during the study abroad program;"
                                 "Applying to or accepted into a credit-bearing SMU Abroad program"),
    "eligibility_status": "Confirmed", "interest_tags": "Study Abroad;First-Generation",
}, {
    "smu_relationship": "External award. SMU's National Undergraduate Fellowships office lists it, advises, and runs workshops (September and February).",
    "pays_for_category": "Study abroad costs", "pays_for": "Study abroad costs including tuition, housing, meals, and transportation",
    "helps_with_tuition": "Yes", "amount_note": "Up to $5,000 (SMU page)",
    "eligible_students": "Pell Grant undergraduates studying abroad for credit",
    "masters_eligibility": "Not eligible", "masters_note": "Undergraduates only.",
    "how_to_apply": "Apply on gilmanscholarship.org; ask Dr. Brandon Gray Miller (bgmiller@smu.edu) for help",
    "application_status": "Closed for this cycle",
    "deadline_note": ("Sponsor: Gilman Program fall 2026 cycle closed Oct 1, 2026. Only the separate Gilman-McCain cycle "
                      "(due Jan 5, 2027) is open. SMU page lists March and October deadlines (no year)."),
    "sponsor_url": "https://www.gilmanscholarship.org/",
    "verification_notes": "Gilman-McCain is a separate award with its own eligibility; not added.",
})
add("PF-024", {
    "title": "Fulbright U.S. Student Program", "provider": "U.S. Department of State (Fulbright Program)",
    "funding_type": "Fellowship", "eligible_levels": "Senior;Graduate", "consideration_method": "Separate application",
    "description": ("Grants for a year of graduate study, research, or English teaching abroad after your degree: "
                    "round-trip travel, a living stipend, and health benefits. Current students apply through SMU's "
                    "Fulbright advisers. The 2027-2028 competition closed October 6, 2026; the next application is "
                    "expected to open in spring 2027."),
    "official_info_url": ONUF + "/fulbright", "application_url": "https://us.fulbrightonline.org/",
    "eligibility_requirements": ("U.S. citizen or national;Bachelor's degree conferred before the grant starts;"
                                 "Meet country-specific and award-specific requirements"),
    "eligibility_status": "Confirmed", "interest_tags": "Research;Education;Study Abroad",
}, {
    "smu_relationship": ("External award. SMU advises applicants: undergraduates through the National Undergraduate "
                         "Fellowships office, graduate students through Moody (internal process and group advising)."),
    "pays_for_category": "Stipend", "pays_for": "Round-trip travel, living stipend, and health benefits abroad (not SMU tuition)",
    "helps_with_tuition": "No", "amount_note": "Varies by country; not published",
    "eligible_students": "Seniors and current graduate students (U.S. citizens) through their institution's adviser",
    "masters_eligibility": "Any graduate student",
    "masters_note": "Fulbright accepts U.S. citizens in graduate degree programs; Moody advises SMU graduate students. Citizenship required.",
    "how_to_apply": "Undergraduates: bgmiller@smu.edu. Graduate students: Dr. Rachel Ball-Phillips (rmball@smu.edu). Apply on us.fulbrightonline.org",
    "application_status": "Closed for this cycle",
    "deadline_note": "2027-2028 competition closed Oct 6, 2026; 2028-2029 application expected spring 2027. SMU campus deadline Sept 1 (no year).",
    "sponsor_url": "https://us.fulbrightonline.org/",
    "other_official_pages": "https://www.smu.edu/moody/current-students/external-fellowships",
    "verification_notes": "Deduplicated: listed on both the ONUF Fulbright page and the Moody graduate fellowships page.",
})
add("PF-025", {
    "title": "Boren Fellowship", "provider": "National Security Education Program (Boren Awards)",
    "funding_type": "Fellowship", "eligible_levels": "Graduate", "consideration_method": "Separate application",
    "description": ("Up to $25,000 for U.S. graduate students to study a less commonly taught language abroad (25 to "
                    "52 weeks preferred), with a federal service commitment. Eligible costs include the tuition and "
                    "fees needed to stay enrolled at your home school, airfare, and living costs. The 2027 national "
                    "deadline is January 20, 2027; SMU's Moody School manages the campus process."),
    "award_amount": "25000", "deadline": "2027-01-20",
    "official_info_url": "https://www.smu.edu/moody/current-students/external-fellowships",
    "application_url": "https://www.borenawards.org/application-instructions-boren-fellowships",
    "eligibility_requirements": ("U.S. citizen;Matriculated in a U.S. graduate degree program for the whole funded study;"
                                 "Plan to meet the federal service requirement"),
    "eligibility_status": "Needs verification", "interest_tags": "Study Abroad;Public Service",
}, {
    "smu_relationship": "External award. Moody's Graduate Fellowships and Awards office manages SMU's internal Boren process and advising.",
    "pays_for_category": "Study abroad costs",
    "pays_for": "Home-school tuition and fees needed to stay enrolled, airfare, visa, room and board, books, insurance",
    "helps_with_tuition": "Yes", "amount_note": "$25,000 for 25-52 weeks; $12,500 for 12-24 weeks",
    "eligible_students": "U.S. citizen graduate students in U.S. degree programs",
    "masters_eligibility": "Any graduate student",
    "masters_note": ("Open to matriculated U.S. graduate students; borenawards.org does not say whether every field or "
                     "professional master's program qualifies, so check the Fields of Study rules."),
    "how_to_apply": "Tell Moody's fellowship advisers early (eschlicht@smu.edu), then apply on borenawards.org",
    "application_status": "Open",
    "deadline_note": "National deadline January 20, 2027 (2027 awards). SMU may set an earlier campus deadline; none is published.",
    "sponsor_url": "https://www.borenawards.org/",
    "verification_notes": "Boren Scholarship (undergraduate, Jan 27, 2027) is a separate award not added here.",
})


def main():
    template_cols = next(csv.reader(open(TEMPLATE, encoding="utf-8-sig")))
    imp_rows = [i for i, _ in R]
    for row in imp_rows:
        assert list(row) == template_cols, f"columns differ from the template: {row['title']}"
    keys = [s["source_key"] for _, s in R]
    assert len(set(keys)) == len(keys)
    with open(OUT_IMPORT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=template_cols)
        w.writeheader()
        w.writerows(imp_rows)
    with open(OUT_SOURCES, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=SOURCE_COLUMNS)
        w.writeheader()
        w.writerows(s for _, s in R)
    print(f"Wrote {len(R)} opportunities to {OUT_IMPORT.name} and {OUT_SOURCES.name}")


if __name__ == "__main__":
    main()
