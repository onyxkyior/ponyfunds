# Pony Funds

Pony Funds is a student-built class project that helps SMU students find
scholarships and fellowships in one place. It answers three questions:

1. **What funding fits me?** Pick a class year, then a school and program. Awards open
   to every SMU school appear alongside the ones for your school, and each award
   appears once.
2. **How am I considered?** Every award has one consideration method: a separate
   application, automatic consideration when you apply for admission, a department
   nomination, or "not confirmed yet".
3. **What do I do next?** Every listing has one matching next step and its official source.

The Home page cards open Scholarship Explorer and a short **How it works** page.
The app opens with a white background; the **Display** setting in the header offers
Light, Dark, or Match my system. Anyone can browse. Students can make an account to save awards and track their next
step. Two admins (Jessica and Raissa) keep the catalog up to date. Built for SMU
ITOM6265 (Team 5: Jessica Ogwuru and Raissa Umwali) with **Python, Streamlit, and MySQL**.
It is not an official SMU website.

## Start here

* **Put it online as its own website:** [`HOSTING.md`](HOSTING.md) (Azure MySQL + GitHub + Streamlit Community Cloud, no commands).
* **Install and run on your own computer:** [`SETUP.md`](SETUP.md) (Windows + VS Code, and Mac). One setup command, one start command.
* **Project report (sections a-f + appendix):** [`docs/PROJECT_REPORT.md`](docs/PROJECT_REPORT.md). **Demo plan:** [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md).
* **Database design:** [`docs/DATABASE_DESIGN.md`](docs/DATABASE_DESIGN.md), [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md), [`docs/ERD.pdf`](docs/ERD.pdf).
* **Tests:** [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md).

## The eight pages

| Page | Who | What it does |
|---|---|---|
| Home | everyone | Live numbers and an "ask in your own words" box |
| Scholarship Explorer | everyone | Forgiving search (typos, abbreviations, follow-ups) plus step-by-step filters; shows its SQL |
| Match Me | everyone | Sorts every award into Confirmed match, Possible match, Unknown, Not a fit, rule by rule |
| Insights | everyone, no sign-in | KPIs, 12+ charts, deadline window, what-if, a k-means model, completeness; every chart shows its SQL |
| Ask the Catalog | everyone | LLM feature: SQL-chat (checked, read-only, SQL and chart shown) |
| Knowledge Assistant | everyone | LLM feature: RAG over our guides and the listings, with [L#]/[G#] citations |
| My Applications | students | CRUD set 1: save, read, update status and notes, remove; trigger-written history; calendar export |
| Admin Management | admins | CRUD set 2: listings with linked records; suggestions; import; change log written by triggers |

Admins also get **Analytics** and **Demo SQL** (both CRUD sets' SQL, the view, the triggers,
`EXPLAIN`, and a Reset demo data button).

## For grading: where each required part is

| Requirement | Where to see it in the app | Where it lives in the code |
|---|---|---|
| **CRUD set 1** | **My Applications** (students) | `pony/views_student.py`, `SAVED_*` in `pony/sql_templates.py` |
| **CRUD set 2** | **Admin Management** (admins) | `pony/views_admin.py`, `LISTING_*` in `pony/sql_templates.py` |
| **Analytics** | **Insights** (public) and **Analytics** (admin) | `pony/views_insights.py`, `pony/insights.py`, `INSIGHTS_*` queries |
| **LLM 1: SQL-chat** | **Ask the Catalog** | `pony/sql_chat.py` |
| **LLM 2: RAG** | **Knowledge Assistant** | `pony/assistant.py` (ChromaDB + Gemini) |
| **Beyond the rubric: Ask Pony** | Chat button on **every page** (bottom-right); **Match my resume** on Home | `pony/pony_chat.py` (resume reading, matching, RAG + Gemini), `pony/chat_widget.py` |
| Speed on a far-away database | Every page after the first visit | `pony/db.py` (connection reuse + remembered results), `pony/warmup.py` |
| Database features | Demo SQL page | `sql/insights.sql`: 2 history tables, 5 triggers, 1 view |

Both AI features need a free Gemini API key (SETUP.md explains where to paste it). Without
one, each shows a clear message and still works in a reduced, clearly labeled way.

## What's in this folder

| Path | What it is |
|---|---|
| `streamlit_app.py` | Starts the app, the header, and the page menu |
| `pony/` | The app code: screens, database queries, sign-in, assistant, smart search (`smart_search.py`), Match Me (`matching.py`), Insights (`insights.py`) |
| `pony/sql_templates.py` | Every SQL statement the app runs, all parameterized |
| `pony/sql_chat.py` | Ask the Catalog: turns a question into one checked, read-only SELECT |
| `sql/schema.sql` | Creates all tables for a fresh install (DDL, no data) |
| `sql/reference_data.sql` | Class years, funding types, interests, the 9 SMU schools, and a 52-program starter list |
| `sql/seed_sample.sql` | Loads the fictional sample catalog (DML) |
| `sql/migrate_v1_to_v2.sql` | Upgrades a round 1 database in place, keeping real listings and student saves |
| `sql/sql_chat_readonly_user.sql` | Optional: a database login that can only read the catalog, for Ask the Catalog |
| `sql/queries.sql` | Every app query in one plain SQL file, for reuse (for example from R Shiny) |
| `data/sample_catalog.csv` | The fictional catalog, kept separate from real data |
| `data/smu_official_scholarships.csv` | 47 real SMU scholarships and fellowships from official SMU pages (see `data/REAL_DATA_SOURCES.md`) |
| `scripts/clean_source.py` | Turns a messy list (Google Doc table, Excel) into the import template without guessing |
| `data/import_template.csv` | Excel-friendly template for real listings (2 example rows) |
| `data/test_import_short.csv` | A 2-row test file to try the import safely |
| `scripts/import_listings.py` | Checks a spreadsheet, then imports it |
| `scripts/init_db.py` | Fresh install: tables, reference data, sample catalog |
| `scripts/create_admin.py` | Creates an admin login (admins can't sign up in the app) |
| `scripts/export_queries.py` | Rebuilds `sql/queries.sql` from the app |
| `scripts/setup_local.py` | The one-time local setup (run by `setup_windows.bat` / `setup_mac.command`) |
| `scripts/make_data_dictionary.py` | Rebuilds `docs/DATA_DICTIONARY.md` from the live database |
| `sql/insights.sql` | Change log and status history tables, 5 triggers, the engagement view |
| `SETUP.md` | Step-by-step install for Windows + VS Code and Mac |
| `guides/` | Short guides the Knowledge Assistant searches |
| `docs/ERD.pdf`, `docs/erd.dot`, `docs/schema.dbml` | Database diagram |
| `docs/PROJECT_REPORT.md` | The project report (sections a-f) with the appendix: relationships, data dictionary, screenshots, sample AI conversations, tests |
| `docs/DATABASE_DESIGN.md`, `docs/DATA_DICTIONARY.md` | Design notes (normalization, indexes with EXPLAIN) and the generated column list |
| `docs/DEMO_SCRIPT.md`, `docs/screenshots/demo/` | The 8-minute demo plan and backup screenshots |
| `docs/DEPLOY.md` | How to put the app online, and how to upgrade from round 1 |
| `docs/TEST_REPORT.md` | What was tested, on which database, and what still needs checking |
| `PROMPT_LOG.md` | Prompts used to design, build, and debug |
| `preview/` | The no-install browser preview (simulated data in the browser) |
| `tests/` | Automated checks |
| `.streamlit/secrets.toml.example` | Settings template. Real passwords never go in code. |

## Run it on your own computer

Follow [`SETUP.md`](SETUP.md). In short, with MySQL 8 and Python 3.11+ installed:

```
.\setup_windows.bat      (Mac: ./setup_mac.command)
.\start_windows.bat      (Mac: ./start_mac.command)
```

Setup creates the database, an app-only MySQL login, `.streamlit/secrets.toml`, the
sample catalog, the demo students, and the logins `jessica`, `raissa` (admins) and `maya`
(student). The app opens at http://localhost:8501.

**Already running the round 1 database?** Follow "Upgrading from round 1" in `docs/DEPLOY.md`.

## How the database models the three questions

* **Schools and programs** are tables (`schools`, `programs`), so drop-downs come
  from the database. The program list is a starter list: please check it against
  SMU's current catalog and add or rename programs as needed. If a class year and a school
  don't fit (for example a freshman and the law school), Scholarship Explorer says so and
  offers one-click options, such as the Pre-Law awards for that class year.
* **Who is eligible** uses linked records: `scholarship_levels` (class years),
  `scholarship_schools` (eligible schools; no rows means all SMU schools), and
  `scholarship_programs` (no rows means any program). The **administering school**
  (`scholarships.admin_school_id`) is stored separately from the eligible schools.
* **Incoming or continuing** is `scholarships.student_status` (Incoming, Continuing, Both).
* **How you are considered** is `scholarships.consideration_method`, plus
  `admission_trigger` (which program application triggers an automatic award) and
  `nominator` (who nominates). The next-step button follows the method:
  "Apply on provider site" (only when a verified `application_url` exists),
  "View admissions details", "View nomination details", or "View official information".
  The official information page (`info_url`) is stored separately from the application page.
* **Eligibility, selection, and renewal** are separate rows in `award_criteria`. A
  renewal GPA is always shown as "to keep the award", never as the GPA needed to win it.
* Unknown amounts and deadlines stay blank and show as "Not published". The app never
  shows chances or probabilities.
* Listings with a missing or unconfirmed detail appear under **Admin Management >
  Needs review**.

## Dec 7 fellowship sheet: now 64 records, 59 shown

The checked fellowship sheet (`pony_funds_fellowships_checked.xlsx`) is in `data/` as two CSVs with the seed's
18 columns: `pony_funds_fellowships_new.csv` (25 new, PF-040 to PF-073) and
`pony_funds_fellowships_updates.csv` (9 checked replacements for PF-006, 007, 009, 010, 011, 015, 016, 017, 018).
`pony/seed.py` applies them on top of the seed: an update replaces its row under the same ID, so the listing
and every student save are kept. If an update renames a listing, `details.rekey` renames the stored row first,
so the import never adds a second copy. Running `python scripts/import_seed.py` twice adds 0 the second time.

* **Hidden as records** (kept, not shown to students or either chat): PF-013, PF-016, PF-019 (paid jobs, Dec 7
  review), PF-052 McNair (no money named) and PF-063 Niemi (paid job), as the team decided.
* **Email-sourced:** PF-071 Cox MS Admission Ambassador Scholarship is kept on the team's decision. Its only
  source is the Cox Graduate Admissions email of Dec 3, 2026, so it links to the Cox MS FAQ page and is marked
  "Eligibility needs verification".
* Incoming-applicant awards (Ph.D. and seminary fellowships, Cox MS merit) are stored as `Incoming`.
* The live site reloads the sheets once when they change (`demo_data.ensure_verified_current`, version in
  `app_meta`). Totals now: 64 records, 59 shown, 52 current, 8 accepting applications.

## The real catalog: the team's 39-record research sheet (Dec 7, 2026)

Setup and **Reset demo data** now load the team's research sheet `data/pony_funds_smu_seed.csv`:
**39 real SMU records** (PF-001 to PF-039), each with an official source link, checked Dec 6, 2026.
No fictional listings are loaded. Blank amounts, dates, and other unknowns stay blank in the database.

* **One command, safe to rerun:** `python scripts/import_seed.py` converts the sheet into
  `data/seed_import.csv` (the import template's exact headers) and `data/seed_details.csv`, then imports both.
  Running it again adds nothing: rows are matched on title + provider and updated in place.
* **What the template can't hold** goes in the `listing_details` table (one row per listing): the sheet's
  funding type, what the money pays for, whether it can help with tuition, who can apply (as written),
  how to apply, the cycle, its **application status** (`open`, `upcoming`, `closed`,
  `recurring_unconfirmed`, `unknown`), notes, supporting links, and the check date.
  Search, filters, the detail view, and both chats JOIN to it.
* **Funding review:** 36 of the 39 are shown to students. Three are ordinary paid jobs whose official page
  names hourly wages or pay for work time, with no stipend or tuition support. They are kept in the database
  with the reason and hidden from student search and both chats: PF-013 Undergraduate Research Assistantship,
  PF-016 Hamilton Undergraduate Research Scholars Program, and PF-019 Hegi ACCESS Internship Program.
  Admins still see all 39. The rules are in `pony/seed.py` (`NOT_FUNDING`).
* "Accepting applications" means the sheet records `open`. "Upcoming", "cycle unconfirmed", and
  "unknown" are shown as they are, never as open and never as closed.
* The older 47-listing catalog plus fictional samples is still available: set `PONY_DATASET=classic`
  (or `[demo] dataset = "classic"` in secrets) before setup.

## Earlier real SMU listings (Dec 2-3, 2026, now the "classic" dataset)

The catalog now holds **47 real SMU listings** (35 scholarships and 12 national fellowships) from official SMU web pages
(`data/smu_official_scholarships.csv`) next to the 49 fictional sample listings. Setup and
**Reset demo data** load both. Real listings link to their SMU source page; samples keep the
"Sample listing" badge and have no links. Demo students only save sample listings, so no
made-up activity appears on real awards. Sources, rules, and the list of things to verify are in
`data/REAL_DATA_SOURCES.md`. To add a messy list (Google Doc table, faculty Excel file), run
`python scripts/clean_source.py <file> data/cleaned.csv` first, then import as below.

## Adding real listings from a spreadsheet

1. Open `data/import_template.csv` in Excel. Keep the header row. One listing per row.
   * `eligible_levels`: Freshman, Sophomore, Junior, Senior, Graduate, Masters, Professional, PhD, separated by `;`
   * `student_status`: Incoming, Continuing, or Both
   * `administering_school`, `eligible_schools`: school codes (COX, DEDMAN, LAW, LYLE, MEADOWS, MOODY, PERKINS, SIMMONS, GUILDHALL) or full names; blank eligible schools means all SMU schools
   * `eligible_programs`: like `COX:MSBA;COX:MBA`; blank means any program
   * `consideration_method`: Separate application, Automatic with admission, Department nomination, or Unconfirmed
   * `official_info_url`: required for real listings. `application_url`: only a verified application page
   * `eligibility_requirements`, `selection_factors`, `renewal_requirements`: separated by `;`
   * `eligibility_min_gpa`, `renewal_min_gpa`: numbers from 0 to 4, or blank
   * `award_amount`, `deadline`: blank if not published
2. Save as **CSV UTF-8**.
3. Try the short test file first, keeping the sample catalog:
   `python scripts/import_listings.py data/test_import_short.csv --keep-samples --dry-run`, then without `--dry-run`.
   Delete the two "TEST ... (delete me)" listings afterwards in Admin Management.
4. Check your file: `python scripts/import_listings.py my_listings.csv --dry-run`
5. Import it: `python scripts/import_listings.py my_listings.csv`. This removes the
   fictional sample listings (and any student saves of them). Add `--keep-samples` to keep them.

If any row has a problem, the script lists the row numbers and changes nothing.
Listings already in the catalog (same title and provider) are skipped, or updated in
place with `--update-existing` (student saves are kept). Round 1 files (with
`official_url` and `eligibility_notes`) still import. Admins can do the same in the
app under **Admin Management > Import spreadsheet**.

## The Knowledge Assistant

SQL finds the matching awards from the choices on screen (class year, degree,
school, program, incoming or continuing). The assistant then retrieves short guide
passages from `guides/` by meaning (semantic search: all-MiniLM-L6-v2 embeddings in ChromaDB) and asks an AI model (Google
Gemini) to explain eligibility and next steps using only that material. Official
sources appear beside the answer. Only public text is sent: the on-screen choices,
the guides, and public listing details. No names, emails, notes, or saved lists.
If the model is unavailable or no API key is set, the listings, sources, and guide
passages still show. Add a Gemini API key under `[llm]` in `secrets.toml` to turn it on.

## Ask the Catalog (SQL-chat)

Anyone can type a question about the catalog in everyday words, such as "Which awards
close in the next 60 days?" Here is what happens:

1. **The AI writes a query.** Gemini gets the question plus a description of the public
   catalog tables only (scholarships, schools, programs, class years, criteria, and the
   tables that link them). It never learns that the users, saved lists, or suggestions
   tables exist. It returns one SQL query, or says the question can't be answered.
2. **Pony Funds checks the query before it runs** (`check_sql` in `pony/sql_chat.py`):
   one statement only, SELECT only, public catalog tables only, no `SELECT *`, no
   comments, no variables, no `SELECT ... INTO`, no locking, no risky functions such as
   `SLEEP` or `LOAD_FILE`, and a limit of 200 rows is always added. If any check fails,
   the page says why and nothing runs.
3. **The query runs read-only.** It runs inside a read-only transaction with a 5-second
   time limit, and the transaction is always undone afterwards. So even a query that got
   past every check could not change data.
4. **The page shows the answer, the SQL, and the rows.** A short plain-English answer is
   written from the rows, with the exact SQL and the result table under it.

For an extra lock, run `sql/sql_chat_readonly_user.sql` to make a database login that can
only read the catalog tables, and put it under `[sql_chat]` in `secrets.toml`. Without
it, Ask the Catalog uses the main login (still checked and read-only).

Each visitor can ask up to 20 questions per visit, so one person can't use up the API budget.

## Reusing the SQL from another tool

`sql/queries.sql` holds every statement the app runs. To use it from R Shiny with
DBI, replace each `%s` with `?` and pass the values as parameters.

## Security in plain words

* Passwords are stored only as bcrypt hashes (via the streamlit-authenticator library).
* Students can sign up. Admin accounts can only be created with `scripts/create_admin.py`.
* Every student query includes the signed-in student's id, so nobody can read or
  change another student's saved list.
* Every admin action re-checks in MySQL that the signed-in person is an admin.
* Signing out also stops that browser's sign-in cookie from working on the server.
* The app has no analytics or ad trackers. Streamlit's own usage tracking is off (`gatherUsageStats = false`
  in `.streamlit/config.toml`; keep it off). The only cookies are for form security and staying signed in.
  `tests/e2e_no_tracking.js` checks this in a real browser. If analytics are ever added, load them only
  after the visitor clicks Accept. This covers the
  app's own code only. Streamlit Community Cloud, the free host, adds its own trackers around every app
  (checked 2026-12-23: Google Tag Manager, Segment, Streamlit usage stats) and overrides the setting above,
  so a no-tracking site needs a different host. Run the test against the new address after moving.
* All SQL uses placeholders (`%s`), never pasted-in text. The one exception is Ask the
  Catalog, where the AI writes the SQL; that query is checked, limited to public catalog
  tables, and run read-only (see "Ask the Catalog" above).
* Real passwords and keys live only in `secrets.toml`, which is not committed.
