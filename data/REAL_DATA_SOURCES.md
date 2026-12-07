# Real SMU scholarships: where they came from and what to check

`data/smu_official_scholarships.csv` holds **47 real SMU listings**: 35 scholarships copied on **Dec 2, 2026** and 12 national
fellowships added on **Dec 3, 2026**,
from SMU's official scholarships page and the official SMU pages it links to. Each row keeps its
source link in `official_info_url`.

The setup script and the **Reset demo data** button load this file automatically, next to the
49 fictional sample listings. Real listings have real links and no "Sample listing" badge.

## Rules we followed

* Only what the page says. Nothing was guessed.
* A dollar amount is filled in only when the page gives one plain number per year
  (for example "up to $30,000 per year"). Ranges, "full tuition", "per term" or "per semester"
  only, and "varies" are left blank and written out in the description instead.
* A deadline is filled in only when the page gives a full date **with a year**. None of the
  SMU pages did, so every deadline is blank. Dates without a year are written in the
  eligibility text, for example "by January 15 (the page does not give the year)".
* "How you are considered" is set only when the page says it. Otherwise it is **Unconfirmed**.
* Rows with anything unclear are marked **Needs verification** (28 of 47). They show up in the
  app under Admin Management > Needs review.

## Sources

| Page | Rows from it |
|---|---|
| https://www.smu.edu/enrollment-services/student-financial-services/scholarships | most rows (main list) |
| https://www.smu.edu/provost/saes/academic-enrichment/honors-and-scholars-programs/presidents-scholars | President's Scholar Award |
| https://www.smu.edu/studentaffairs/hunt-scholars | Hunt Leadership Scholars |
| https://www.smu.edu/admission/financial-aid-resources/scholarships-assistance/robert-dedman-scholarship-program | Robert H. Dedman SMU Scholarship |
| https://www.smu.edu/dedman/prospective-students/undergraduate-students/dedmancollegescholarsprogram | Dedman College Scholars |
| https://www.smu.edu/cox/business-degrees/undergraduate/bachelor-business-administration/admissions/scholarships | Cox BBA Scholarship, Cox Continuing Student Scholarships |
| https://www.smu.edu/meadows/admissions/undergraduate/financialaid | Meadows Artistic Merit |
| https://www.smu.edu/policy/7-human-resources/7-12-ministers-family-tuition-award | Minister's Family Tuition Award |
| https://www.smu.edu/admission/financial-aid-resources/access-smu | Access SMU |
| https://www.smu.edu/enrollment-services/student-financial-services/scholarships/tuition-exchange-program | Tuition Exchange |
| https://www.smu.edu/alumni/resources/scholarships | 3 alumni scholarship funds |
| https://www.smu.edu/provost/saes/academic-enrichment/national-undergraduate-fellowships | Pickering Fellowship |
| .../national-undergraduate-fellowships/featured-awards | Boren, Churchill, Gaither Junior Fellows, Udall (campus nomination list) |
| .../featured-awards/critical-language-scholarship, /fulbright, /gilman, /goldwater, /marshall, /rhodes, /truman | one row each |

## For Jessica and Raissa to check

1. **Graduate scholarships are missing.** SMU's page covers undergraduates only and tells graduate
   students to ask their department. If you get graduate lists (for example from the faculty Excel
   file), add them with the steps below.
2. **Alumni scholarships (3 rows): deadline.** The page says they "close December 31" but gives no
   year. If you confirm it is Dec 31, 2026, we can fill in the deadline and they will show as closing soon.
3. **President's Scholars:** essay due November 16 (no year on the page). Probably already past for
   this cycle. Confirm before the demo if you mention it.
4. **Transfer awards (3 rows):** the page does not say which class year transfers enter as. We used
   Sophomore and Junior (Junior only for the Kramp award, which needs 50+ credit hours).
5. **How you are considered is unclear** for Dean's, IB, National Merit, PTK, Kramp, Dedman College
   Scholars, Discovery, United Methodist, Access SMU, ROTC and Athletics. They show "Unconfirmed".
6. **Engineering (Embrey, Lyle) and Cox BBA** are listed as "automatic with admission" because the
   pages tie them to the admission application; the pages don't use the word "automatic".
7. **Discovery Scholarship:** the page says "certain STEM disciplines" without naming them.
8. **Two small errors on SMU's page:** the Army ROTC link text says UT Arlington but goes to UT Dallas,
   and the athletics email shows athleticcompliance@smu.edu but links to a different address.
   We did not copy either into the app.

## National fellowships (added Dec 3): what to check

9. **Campus deadlines disagree between SMU pages.** Goldwater and Truman: January 1 on their own pages,
   December 31 on the featured awards list. Marshall and Rhodes: August 15 on their own pages,
   September 1 on the list. Both dates are written in the listing; no deadline date is filled in.
10. **Boren, Churchill, Gaither Junior Fellows and Udall** are only named on SMU's list (with a campus
    deadline and "requires a university nomination"). Class year, citizenship and GPA are not on SMU's
    page, so they are listed for all undergraduate years and marked Needs verification.
11. **Pickering Fellowship** is only described in a student success story on SMU's page.
12. **Not added:** Gates Cambridge, Knight-Hennessy, Schwarzman and the State Department Internship are
    named on SMU's list with no details at all. SMU also links an "Additional opportunities" PDF
    we did not read.
13. Fellowships that need a campus nomination use the app's "Department nomination" process
    (nominator: the Office of National Undergraduate Fellowships).

## Adding more sources later (Google Doc, faculty Excel)

1. Put the table in a spreadsheet with a header row (any friendly names work: "Scholarship Name",
   "Amount", "Due Date", "Link", "GPA"...). Save as CSV, or keep .xlsx (needs `pip install openpyxl`).
2. Clean it: `python scripts/clean_source.py faculty_list.xlsx data/cleaned_faculty.csv`
   It writes `data/cleaned_faculty_NOTES.txt` listing every value it could not clean without guessing.
3. Fix what the notes list, then check: `python scripts/import_listings.py data/cleaned_faculty.csv --keep-samples --dry-run`
4. Load: the same command without `--dry-run`. `--keep-samples` keeps the fictional listings for the demo.
