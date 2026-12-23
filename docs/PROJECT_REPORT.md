# Pony Funds: Project Documentation Report

**SMU ITOM6265, Fall 2026. Team 5: Jessica Ogwuru and Raissa Umwali.**
**Stack:** Python, Streamlit, MySQL 8 (also tested on MariaDB 10.11), Plotly, ChromaDB, Anthropic Claude API.

> **How this report was made.** As required, this report was drafted with an LLM (Claude). Claude read our
> Python code, `sql/schema.sql`, the ERD (`docs/schema.dbml`, `docs/ERD.pdf`), `PROMPT_LOG.md`, the test report,
> and our proposal, and checked numbers against a live run of the app on Dec 2, 2026. It was updated the same day for the final build
> (Insights, smart search, Match Me, change log). We reviewed and edited it.

## a. Project Overview and Scope

**Problem.** SMU funding information is spread across many school, department, and outside websites. Students
cannot easily tell which awards fit them, whether they must apply or are considered automatically, and what to
do next. **Pony Funds** keeps these opportunities in one MySQL database and answers three questions: *What
funding fits me? How am I considered? What do I do next?*

**Users and pages.**

| User | What they do | Pages |
|---|---|---|
| Any visitor (no sign-in) | Search in plain words, see which awards fit, explore the numbers, ask questions, suggest a missing award | Home, Scholarship Explorer, Match Me, Insights, Ask the Catalog, Knowledge Assistant |
| Student (signs up in the app) | Save awards, track Saved → Applying → Applied with notes, export deadlines to a calendar, get "Recommended for you" | My Applications, My Profile |
| Admin (Jessica, Raissa; created only by a script) | Add, edit, delete listings; import spreadsheets; review suggestions; see the change log | Admin Management, Analytics, Demo SQL |

**Changes since the proposal.** We kept all four proposed features (search and filter, save and track, admin
listing management, analytics) and moved from SQL Server + R Shiny to Python + Streamlit + MySQL. We added schools
and programs as filters, a "how you are considered" field (separate application, automatic with admission,
department nomination, unconfirmed), and statuses that fit each method instead of the proposal's single list.
For the final build we added a public **Insights** page, a forgiving **Scholarship Explorer**
search, **Match Me**, a trigger-written **change log** and **application history**, calendar export, and a one-command
local setup. **Scope:** no award decisions, payments, or links to official SMU systems. The catalog holds 47 real SMU
scholarships and national fellowships copied from official SMU web pages (each with its source link; `data/REAL_DATA_SOURCES.md`) plus 49 clearly
labeled fictional sample listings, kept because the real pages publish few amounts and no dated deadlines. Seventeen
fictional demo students (`maya`, `demo.student01-16`) create the saving activity Insights counts, on sample listings only.
Amount and deadline numbers in this report come mostly from the samples and do not describe real SMU funding.

## b. Database Design and Implementation

**LLM-assisted ERD process.** We did not run separate "PRD", "entities", and "DBML" prompts; Claude produced and
refined the ERD inside larger design requests, all in `PROMPT_LOG.md`. (1) *Nov 22:* our proposal plus a feature
list gave version 1 (`sql/archive/schema_v1.sql`), 10 tables around users, scholarships, and saved scholarships.
(2) *Nov 25:* we asked for school and program filters, one consideration method per award, information and
application links kept apart, eligibility / selection / renewal kept apart, and the administering school kept
apart from eligible schools. This became version 2 (15 tables) with a migration script that keeps existing data.
(3) *Nov 26:* testing "a freshman at the law school" exposed a confusing empty list, leading to a 52-program
starter list and a clear message. (4) *Dec 2:* for the final build we asked for an audit trail and analytics; Claude proposed two history tables
filled by **triggers** and a **view** for engagement counts (`sql/insights.sql`), giving version 3: **18 tables (including listing_details for the research sheet), 1 view,
5 triggers, 23 foreign keys, 3 CHECK rules**. (5) Claude generated `schema.dbml` and `ERD.pdf` from the final SQL,
and `scripts/make_data_dictionary.py` generates `docs/DATA_DICTIONARY.md` from the live database.
**Our decisions** were the topic, users, priorities, the three questions, and rules such as "a renewal GPA must
never look like the GPA needed to win" and "unknown stays unknown". **Claude suggested how to store them:** link
tables where *no rows means open to all*, a typed `award_criteria` table, a check that real listings have an
official link, and statuses that depend on the consideration method.

**Entities.** `scholarships` is the center. `users` holds students and admins with a `role`. `saved_scholarships`
links a student to a saved award with status and note. `schools` and `programs` support filtering. `class_levels`,
`funding_types`, and `interests` are lookup lists. `award_criteria` holds typed requirements. `suggestions` is the
private queue for the public form. `listing_changes` records every add, edit and delete of a listing (old → new,
which admin) and `application_status_history` records every status a saved award has been in, with its date; both
are written only by triggers, so app code cannot skip them. The view `v_listing_engagement` counts saves,
applying and applied per listing. **Relationships:** 1:N for school→programs, funding type→scholarships,
scholarship→criteria, and several optional links (administering school, creating admin, reviewer, a user's class
year, school, and program). M:N, each through a link table, for scholarships with class levels, eligible schools,
eligible programs, and interests; users with interests; and **users with scholarships through
`saved_scholarships`**. All 17 relationships are written out in Appendix A.

**Logical design.** Each entity became a table with a primary key (auto-increment, except two lookups keyed by a
readable code such as `Junior`). Each 1:N became a foreign key on the "many" side; each M:N became a link table
keyed by both foreign keys, so a pair cannot repeat. `saved_scholarships` has its own id plus a unique
(user, scholarship) rule because it carries data. Deleting a listing cascades to its links, criteria, and saves;
deleting a school a user chose only blanks that field. Checks keep amounts non-negative and GPAs between 0 and 4.

**Normalization.** The design is in **third normal form**. 1NF: no lists in a column; "open to Juniors and
Seniors" is two link rows. 2NF: link tables have no extra columns. 3NF: each fact is stored once (a school's name
lives only in `schools`). Text like "Junior, Senior" is built at query time with `GROUP_CONCAT`. The only copies are deliberate,
in the history tables (the title at the time of a change; the previous status), because history must stay readable
after the source row changes or is deleted. Engagement counts are a view, so they can never drift from the saves. Two trade-offs: short fixed lists the code depends on (method, status, role) are `ENUM` columns,
and "status must fit the method" spans two tables, so the app enforces it. "No rows means all schools" avoids
nine rows per university-wide award.

**Indexing.** Primary keys and unique rules (including title + provider and user + scholarship) are indexes. Link
tables get a second index on their other column (`ix_sl_level`, `ix_ss_school`, `ix_sp_program`) for searches like
"awards open to Cox". `ix_scholarships_deadline` serves the "open awards" filter used on almost every page;
`ix_ac_scholarship` and `ix_suggestions_status` serve criteria and the review queue. `ix_saved_status` serves the
Insights funnel, and the history tables are indexed by date and by parent. `EXPLAIN` on the demo database confirms the
30-day deadline window is a range scan on `ix_scholarships_deadline` (9 of 49 rows read) and the status funnel is
answered from `ix_saved_status` alone ("Using index"); the Demo SQL page runs the first `EXPLAIN` live. Full notes:
`docs/DATABASE_DESIGN.md`.

## c. Application Architecture

**Layout and roles.** A multi-page Streamlit app with a top menu that grows with the role. Everyone: Home,
Scholarship Explorer, Match Me, Insights, Ask the Catalog, Knowledge Assistant, and under *More*: How it works, Did we
miss a scholarship?, Sign in. Students add My Applications and My Profile. Admins add Admin Management, Review
Suggestions, Analytics, and Demo SQL.
Built for non-technical users: white page with SMU blue and red, an Explore button on every page, a Light/Dark
setting, filters in the order a student thinks (class year, school, program), one next-step button per award,
"Not published" instead of guesses, confirmation before every delete, and phone-friendly (tested at 390 px).
Screens are in `pony/views_*.py`, rules in `pony/repo.py`, and every SQL statement in `pony/sql_templates.py`.

**CRUD: two full sets plus a partial third.**

| | Set 1: student saved list (`saved_scholarships`) | Set 2: admin catalog (`scholarships` + linked rows) |
|---|---|---|
| Create | Save / Track my application on an award card | Add a listing form, or Import spreadsheet |
| Read | My Applications | All listings table, edit form, public catalog |
| Update | Change status and note | Edit any field |
| Delete | Remove, then confirm | Delete, then confirm (shows affected student saves) |

A third, partial set covers `suggestions`: the public creates one, and admins read, update its status, and delete it. Every student query includes
the signed-in student's id, so no one can touch another student's list; every admin action re-checks the admin
role in MySQL.

**Validation, in layers.** *Form:* required fields, length limits matching the columns, at least one class year,
full `https://` links, numeric amounts, GPA 0–4, all problems listed at once. *Rules:* a status must fit the
award's method ("Applying" is refused for an automatic award); if an admin changes the method, statuses that no
longer fit reset to "Saved". *Database:* NOT NULL, foreign keys, unique rules (a duplicate save shows "already
saved"), and checks. *Import:* every row is checked first; one bad row means nothing changes.

**SQL patterns.** Parameterized SQL everywhere (`%s`), which blocks SQL injection; the Demo SQL page shows it.
A listing and all its linked rows are written in **one transaction**. **EXISTS** filters keep an award with
several class years from appearing twice, and `NOT EXISTS … OR EXISTS …` implements "no rows means all".
"Recommended for you" is ranked in SQL: program match, school match, shared interests, then soonest deadline.

**Final-build features.**
* **Scholarship Explorer (hybrid search).** A student types the way they text ("im in msba and need fundng"). Rules map
  words to database values (`msba` → the MSBA program, `grad` → graduate levels), **RapidFuzz** fixes typos against the
  database's own vocabulary and says so, and when a key is set Claude fills gaps (Section e). Follow-ups keep context
  ("which gives the most money" keeps MSBA and sorts by amount). With no exact match it says so, shows which filter to
  relax, and labels anything else "Broader suggestions"; it never drops a GPA rule to make a student look eligible.
  Every answer has "See the SQL for this search".
* **Match Me** sorts every award into **Confirmed match, Possible match, Unknown, Not a fit** from a profile, with a
  rule-by-rule explanation (fits / can't check / doesn't fit).
* **My Applications** shows each record's trigger-written history and exports deadlines as an `.ics` calendar file.
* **Admin Management** has a **Change log** tab read from `listing_changes`. The app sets `@pony_actor` to the admin's id
  before each change so the trigger records who made it.
* **Demo SQL** shows both CRUD sets' SQL, the view, the triggers, a live `EXPLAIN`, and **Reset demo data**.
* **Setup.** `setup_windows.bat` / `setup_mac.command` create the database, an app-only MySQL login, a read-only login
  for Ask the Catalog, the settings file, the sample data, and the demo logins (`SETUP.md`).

## d. Analytics Implementation

We chose **interactive visualizations** and a **simple model**, on a public **Insights** page that needs no sign-in.
Everything is counted live in MySQL, and every KPI and chart has a **Show the SQL** button with the exact query. A
group switch (All students, Undergraduates, Graduate students) re-runs every query.

* **Eight KPI cards:** open opportunities, listed award amounts, typical (average) listed amount, due in 60 days,
  SMU schools named, programs named, undergraduate and graduate counts. Under them: *"Listed award amounts add up
  what providers publish for open listings. They are not money available or awarded."* Unpublished amounts are left
  out and counted, never guessed.
* **A data story** written from the query results, not typed by hand.
* **Charts (Plotly, 12+):** by school and class year (count or dollars), by program, amount bands, funding type, how
  students are considered, who runs the award, and deadlines by week and month.
* **Deadline intelligence:** a 7/14/30/60/90-day window, a "Closing this week" box, and "Closing soon" badges on
  cards across the app.
* **What if?** Change a profile and see how many awards become confirmed, possible, unknown or not a fit.
* **Saving activity:** most-saved listings and a saved → started → applied funnel from the view, totals only, so no
  student can be identified.
* **Model:** k-means clustering (NumPy, k-means++, 20 restarts, fixed seed) on award size (log scale) and days to
  deadline, z-scored. The viewer picks k from 2 to 5 with an elbow chart; groups are named from their centers (for
  example "Bigger awards, due later") with a plain-language explanation. It describes listings; it never predicts
  who wins.
* **Data completeness:** listings missing an amount, a deadline, a link or verification.

With the sample data: 47 open listings, $292,400 in listed amounts (not money available), 21 due in the next 60 days.
The admin **Analytics** page keeps the earlier stacked bar chart of open listings by funding type, split by whether
a deadline is published.

## e. LLM Integration Strategy

We built **both** options (and use Claude a third time to read search questions), using Anthropic's Claude through
the `anthropic` Python SDK. The rest of the app works
without them.

**RAG: Knowledge Assistant** (`pony/assistant.py`). Eight short guides in `guides/` are split at each `##`
heading into 41 passages, one idea each. They are stored in **ChromaDB** (in memory, cosine distance) with
**semantic embeddings** (the open all-MiniLM-L6-v2 model, run on the CPU), so a question finds the right passage even
when it uses different words. If the model can't load, a small word-matching embedding takes over. SQL
picks the open awards that match the on-screen choices; ChromaDB returns the top 3 passages for the question plus
one tip passage for the class year. Claude then explains, told to use only this material, stay under 230 words,
keep eligibility / selection / renewal apart, say "not published" instead of guessing, never estimate
chances, cite each fact as `[L1]` (listing) or `[G1]` (guide), say when a listing is a fictional sample, and say plainly
when Pony Funds doesn't have reliable information. Only public text is sent (no names, emails, notes, or saved lists). Without a key, the page still shows
listings, sources, and passages.

**SQL-chat: Ask the Catalog** (`pony/sql_chat.py`). *Prompt:* Claude sees the CREATE TABLE text of the public
catalog tables only (private tables never appear), notes on what the data means, and must reply in fixed JSON
(`answerable`, `sql`, `explanation`); a second prompt turns the rows into a plain answer. *Security:* before
running, `check_sql` parses the query with `sqlglot` and allows one SELECT only, public tables only (also through
joins, subqueries, and WITH names), no `SELECT *`, comments, variables, `INTO`, locking, UNION, or functions such
as `SLEEP`, and always adds `LIMIT 200`. The query then runs in a **read-only transaction** with a 5-second limit
and is always rolled back; an optional read-only database login adds a third lock. *Errors:* each case has a plain
message (no key, cannot be answered, refused with the reason, database error). The page always shows the SQL and
rows, and draws a chart when the result is one label and one number. A **Safety tests** panel shows three unsafe
queries being refused. Without a key, the six example questions run pre-written SQL labeled "Demo query, written
ahead of time (not AI)". Questions are capped at 300 characters and 20 per visit.

**Search interpretation** (`pony/smart_search.py`). Claude turns a search message into a fixed JSON shape (class
years, school, program, funding types, topics, GPA, sort) using only values from lists we pass in. Pony Funds discards
any value not in the database's lists, and the rule-based reading wins when the two disagree. Any API error falls back
to rules only.

**API keys.** Keys and passwords live only in `.streamlit/secrets.toml` (or environment variables), which is
ignored by Git; the zip holds only `secrets.toml.example`. **Limit:** no API key was available while building, so
the AI paths were tested with a stand-in model and with forced failures. The safety checks (59 tests), retrieval, read-only run, and
fallbacks were tested for real on MariaDB and MySQL 8; real Claude answers still need a run with our key.

## f. Challenges and Learnings

| Challenge | Solution |
|---|---|
| "Open to all schools" would need nine rows per award | No rows means all, with `NOT EXISTS … OR EXISTS …` |
| Awards open to several years appeared twice | Filter with `EXISTS` instead of joins |
| A renewal GPA could read as the GPA to win | Typed rows in `award_criteria` |
| Changing the schema after data existed | A migration script, tested on MariaDB and MySQL 8 |
| A test run once wiped the demo database | Tests refuse any database not named `*_test` |
| AI-written SQL could read private data or change data | Parse-and-check, read-only transaction, rollback, read-only login |
| Signing in did not survive a page refresh (found by our browser test) | Wait for the sign-in cookie to be saved before switching pages |
| An audit trail written by app code could be skipped | Triggers write `listing_changes` and `application_status_history` |
| Deadline charts were empty because sample deadlines were months away | Setup shifts only the fictional sample deadlines to start 5 days out |
| Prompt-injection words became search keywords | Ignore them; match keywords word by word |
| Big totals could be read as money available | A visible caption under the KPIs, and "listed" in every label |

**What we learned.** Tables should follow the user's real questions. Small rules (unknown is not zero; keep vs.
win GPA; one save per award) belong in the database where possible. Parameterized SQL and transactions prevent
whole classes of bugs. An LLM drafts schemas and code quickly, but its work must be tested against real
scenarios; our freshman + law test exposed a gap no diagram showed.

**Future work.** Load verified SMU listings, have staff confirm the program list, deploy to Streamlit Community
Cloud with hosted MySQL, test both AI features with a real key, add deadline reminder emails, and let students
record award outcomes.

---
---

# Appendix


## Appendix A. Relationship Definitions

1. A **School** OFFERS zero or more **Programs**; each Program BELONGS TO exactly one School. (1:N)
2. A **Funding Type** CLASSIFIES zero or more **Scholarships**; each Scholarship HAS exactly one Funding Type. (1:N)
3. A **School** ADMINISTERS zero or more **Scholarships**; each Scholarship IS ADMINISTERED BY at most one School
   (none means a university-wide office or an outside provider). (1:N, optional)
4. A **Scholarship** IS OPEN TO one or more **Class Levels**; a Class Level APPLIES TO zero or more Scholarships.
   (M:N through `scholarship_levels`; "at least one" is enforced by the admin form and import)
5. A **Scholarship** IS LIMITED TO zero or more eligible **Schools**; a School IS ELIGIBLE FOR zero or more
   Scholarships. Zero schools means all SMU schools. (M:N through `scholarship_schools`)
6. A **Scholarship** IS LIMITED TO zero or more eligible **Programs**; a Program IS ELIGIBLE FOR zero or more
   Scholarships. Zero programs means any program. (M:N through `scholarship_programs`)
7. A **Scholarship** IS TAGGED WITH zero or more **Interests**; an Interest TAGS zero or more Scholarships.
   (M:N through `scholarship_interests`)
8. A **Scholarship** HAS zero or more **Award Criteria**; each Award Criterion BELONGS TO exactly one Scholarship. (1:N)
9. A **User** (student) SAVES zero or more **Scholarships**; a Scholarship IS SAVED BY zero or more Users. Each
   **Saved Scholarship** record BELONGS TO exactly one User and exactly one Scholarship, and a User can save a
   given Scholarship only once. (M:N through `saved_scholarships`)
10. A **User** HAS zero or more **Interests**; an Interest IS CHOSEN BY zero or more Users. (M:N through `user_interests`)
11. A **Class Level** DESCRIBES zero or more **Users**; each User HAS at most one Class Level (students only). (1:N, optional)
12. A **School** ENROLLS zero or more **Users**; each User BELONGS TO at most one School. (1:N, optional)
13. A **Program** ENROLLS zero or more **Users**; each User IS IN at most one Program. (1:N, optional)
14. A **User** (admin) CREATES zero or more **Scholarships**; each Scholarship IS CREATED BY at most one User. (1:N, optional)
15. A **User** (admin) REVIEWS zero or more **Suggestions**; each Suggestion IS REVIEWED BY at most one User. (1:N, optional)
16. A **Saved Scholarship** HAS zero or more **Status History** entries; each entry BELONGS TO exactly one Saved
    Scholarship and is deleted with it. (1:N, cascade)
17. A **Scholarship** IS LOGGED IN zero or more **Listing Changes**; each change describes one listing and, when made in
    the app, one admin. No foreign key on purpose: the log must outlive a deleted listing. (1:N, not enforced)

The view `v_listing_engagement` is derived from `scholarships` LEFT JOIN `saved_scholarships` (one row per listing).

## Appendix B. Data Dictionary

All tables use the InnoDB engine and the utf8mb4 character set (`sql/schema.sql`). "FK" means foreign key.

### Table: class_levels
Description: Class years a listing can be open to. "Graduate" means any graduate student; Masters, Professional, and PhD narrow it.
- level_code (VARCHAR(20), PRIMARY KEY): Short code, e.g. `Junior`, `Masters`
- level_label (VARCHAR(60), NOT NULL): Name shown on screen
- level_group (ENUM('Undergraduate','Graduate'), NOT NULL): Which group the level belongs to
- sort_order (TINYINT, NOT NULL): Order in drop-downs

### Table: funding_types
Description: Kinds of funding (Scholarship, Fellowship, Grant, Award, Assistantship).
- funding_type (VARCHAR(30), PRIMARY KEY): Type name
- description (VARCHAR(200), NOT NULL): Plain-language meaning

### Table: interests
Description: Optional interest tags (for example Pre-Law, Pre-Health) for listings and students.
- interest_id (INT, PRIMARY KEY, AUTO_INCREMENT): Unique identifier
- interest_name (VARCHAR(60), NOT NULL, UNIQUE): Tag name

### Table: schools
Description: The 9 SMU schools.
- school_id (INT, PRIMARY KEY, AUTO_INCREMENT): Unique identifier
- school_code (VARCHAR(20), NOT NULL, UNIQUE): Short code used in imports, e.g. `COX`
- school_name (VARCHAR(120), NOT NULL, UNIQUE): Full name
- sort_order (TINYINT, NOT NULL, DEFAULT 50): Order in drop-downs

### Table: programs
Description: Degree programs inside a school (52-program starter list).
- program_id (INT, PRIMARY KEY, AUTO_INCREMENT): Unique identifier
- school_id (INT, NOT NULL, FK → schools.school_id): School that offers the program
- program_code (VARCHAR(30), NOT NULL): Short code, e.g. `MSBA`; UNIQUE together with school_id
- program_name (VARCHAR(150), NOT NULL): Full name
- degree_type (ENUM('Bachelor','Masters','Professional','PhD'), NOT NULL): Kind of degree

### Table: users
Description: Everyone who signs in. Students sign up in the app; admins are created only by `scripts/create_admin.py`.
- user_id (INT, PRIMARY KEY, AUTO_INCREMENT): Unique identifier
- username (VARCHAR(40), NOT NULL, UNIQUE): Sign-in name
- email (VARCHAR(255), NOT NULL, UNIQUE): Email address
- display_name (VARCHAR(100), NOT NULL): Name shown in the app
- password_hash (VARCHAR(255), NOT NULL): bcrypt hash; the password itself is never stored
- role (ENUM('student','admin'), NOT NULL, DEFAULT 'student'): What the user may do
- class_year (VARCHAR(20), NULL, FK → class_levels.level_code): Student's class year
- student_status (ENUM('Incoming','Continuing'), NULL): New or current student
- school_id (INT, NULL, FK → schools.school_id, ON DELETE SET NULL): Student's school
- program_id (INT, NULL, FK → programs.program_id, ON DELETE SET NULL): Student's program
- created_at (TIMESTAMP, NOT NULL, DEFAULT CURRENT_TIMESTAMP): When the account was made
- updated_at (TIMESTAMP, NOT NULL, auto-updated): Last change

### Table: user_interests
Description: Interests a student picked (links users and interests).
- user_id (INT, PRIMARY KEY part, FK → users.user_id, ON DELETE CASCADE): The student
- interest_id (INT, PRIMARY KEY part, FK → interests.interest_id, ON DELETE CASCADE): The interest

### Table: scholarships
Description: One row per funding opportunity. The center of the catalog.
- scholarship_id (INT, PRIMARY KEY, AUTO_INCREMENT): Unique identifier
- title (VARCHAR(200), NOT NULL): Award name; UNIQUE together with provider
- provider (VARCHAR(200), NOT NULL): Who gives the award
- funding_type (VARCHAR(30), NOT NULL, FK → funding_types.funding_type): Kind of funding
- description (TEXT, NOT NULL): What the award is
- award_amount (DECIMAL(10,2), NULL, CHECK ≥ 0): Amount in USD; NULL means not published
- deadline (DATE, NULL, INDEXED): Deadline; NULL means not published
- student_status (ENUM('Incoming','Continuing','Both'), NOT NULL, DEFAULT 'Both'): Who may receive it
- consideration_method (ENUM('Separate application','Automatic with admission','Department nomination','Unconfirmed'), NOT NULL, DEFAULT 'Unconfirmed'): How a student is considered
- admission_trigger (VARCHAR(300), NULL): For automatic awards, which program application triggers it
- nominator (VARCHAR(300), NULL): For nominated awards, who nominates
- info_url (VARCHAR(500), NULL): Official information page; required for real listings (CHECK)
- application_url (VARCHAR(500), NULL): Verified application form, if one exists
- eligibility_status (ENUM('Confirmed','Needs verification'), NOT NULL, DEFAULT 'Needs verification'): Whether an admin checked the source
- admin_school_id (INT, NULL, FK → schools.school_id, ON DELETE SET NULL): School that runs the award
- is_sample (TINYINT(1), NOT NULL, DEFAULT 0): 1 = fictional demo listing
- created_by (INT, NULL, FK → users.user_id, ON DELETE SET NULL): Admin who added it
- created_at (TIMESTAMP, NOT NULL, DEFAULT CURRENT_TIMESTAMP): When added
- updated_at (TIMESTAMP, NOT NULL, auto-updated): Last change

### Table: scholarship_levels
Description: Class levels a listing is open to.
- scholarship_id (INT, PRIMARY KEY part, FK → scholarships.scholarship_id, ON DELETE CASCADE): The listing
- level_code (VARCHAR(20), PRIMARY KEY part, FK → class_levels.level_code, INDEXED): The class level

### Table: scholarship_schools
Description: Schools whose students are eligible. No rows = open to all SMU schools.
- scholarship_id (INT, PRIMARY KEY part, FK → scholarships.scholarship_id, ON DELETE CASCADE): The listing
- school_id (INT, PRIMARY KEY part, FK → schools.school_id, INDEXED): An eligible school

### Table: scholarship_programs
Description: Programs whose students are eligible. No rows = any program.
- scholarship_id (INT, PRIMARY KEY part, FK → scholarships.scholarship_id, ON DELETE CASCADE): The listing
- program_id (INT, PRIMARY KEY part, FK → programs.program_id, INDEXED): An eligible program

### Table: scholarship_interests
Description: Interest tags on a listing.
- scholarship_id (INT, PRIMARY KEY part, FK → scholarships.scholarship_id, ON DELETE CASCADE): The listing
- interest_id (INT, PRIMARY KEY part, FK → interests.interest_id, ON DELETE CASCADE): The tag

### Table: award_criteria
Description: Published requirements, kept apart by purpose.
- criterion_id (INT, PRIMARY KEY, AUTO_INCREMENT): Unique identifier
- scholarship_id (INT, NOT NULL, FK → scholarships.scholarship_id, ON DELETE CASCADE): The listing
- criterion_type (ENUM('Eligibility','Selection','Renewal'), NOT NULL): To qualify, how winners are picked, or to keep it
- description (VARCHAR(500), NOT NULL): The requirement in words
- min_gpa (DECIMAL(3,2), NULL, CHECK 0 to 4): A GPA number, only when the source publishes one
- sort_order (SMALLINT, NOT NULL, DEFAULT 0): Display order
- Index: ix_ac_scholarship (scholarship_id, criterion_type)

### Table: saved_scholarships
Description: A student's saved and tracked awards. One row per student per award.
- saved_id (INT, PRIMARY KEY, AUTO_INCREMENT): Unique identifier
- user_id (INT, NOT NULL, FK → users.user_id, ON DELETE CASCADE): The student
- scholarship_id (INT, NOT NULL, FK → scholarships.scholarship_id, ON DELETE CASCADE): The award; UNIQUE together with user_id
- status (ENUM('Saved','Applying','Applied','Applied for admission','Contacted department'), NOT NULL, DEFAULT 'Saved'): Progress; allowed values depend on the award's consideration method (checked in the app)
- notes (VARCHAR(500), NULL): Student's private note
- saved_at (TIMESTAMP, NOT NULL, DEFAULT CURRENT_TIMESTAMP): When saved
- updated_at (TIMESTAMP, NOT NULL, auto-updated): Last change

### Table: suggestions
Description: Private review queue for the public "Did we miss a scholarship?" form.
- suggestion_id (INT, PRIMARY KEY, AUTO_INCREMENT): Unique identifier (shown as a reference number)
- scholarship_name (VARCHAR(200), NOT NULL): Suggested award
- source_url (VARCHAR(500), NOT NULL): Where it was found
- submitter_role (VARCHAR(60), NULL): Student, staff, and so on
- affiliation (VARCHAR(150), NULL): School or department
- notes (VARCHAR(1000), NULL): Extra details
- contact_email (VARCHAR(255), NULL): Optional contact
- status (ENUM('New','Reviewed','Closed'), NOT NULL, DEFAULT 'New', INDEXED): Review progress
- submitted_at (TIMESTAMP, NOT NULL, DEFAULT CURRENT_TIMESTAMP): When sent
- reviewed_by (INT, NULL, FK → users.user_id, ON DELETE SET NULL): Admin who reviewed it
- reviewed_at (TIMESTAMP, NULL): When reviewed

### Table: listing_changes
Description: History of every add, edit and delete of a listing. Written only by triggers.
- change_id (INT, PRIMARY KEY, AUTO_INCREMENT): Unique identifier
- scholarship_id (INT, NOT NULL, INDEXED): The listing (no FK, so the history outlives a deleted listing)
- title (VARCHAR(200), NOT NULL): The title at the time of the change
- action (ENUM('Added','Edited','Deleted'), NOT NULL): What happened
- details (VARCHAR(600), NULL): Fields that changed, old → new
- changed_by (INT, NULL): Admin's user_id from `@pony_actor`; NULL = setup or import script
- changed_at (TIMESTAMP, NOT NULL, DEFAULT CURRENT_TIMESTAMP, INDEXED): When

### Table: application_status_history
Description: Every status a saved award has been in, with its date. Written only by triggers.
- history_id (INT, PRIMARY KEY, AUTO_INCREMENT): Unique identifier
- saved_id (INT, NOT NULL, FK → saved_scholarships.saved_id, ON DELETE CASCADE): The saved award
- old_status (VARCHAR(30), NULL): Previous status; NULL = just saved
- new_status (VARCHAR(30), NOT NULL): New status
- changed_at (TIMESTAMP, NOT NULL, DEFAULT CURRENT_TIMESTAMP): When
- Index: ix_history_saved (saved_id, changed_at)

### View: v_listing_engagement
Description: One row per listing with `saves`, `applying`, `applied` (incl. Applied for admission) and `contacted`
counts, from `scholarships` LEFT JOIN `saved_scholarships`. Used by Insights.

### Triggers
| Trigger | When | What it writes |
|---|---|---|
| trg_listing_added | after INSERT on scholarships | an "Added" row in listing_changes |
| trg_listing_edited | after UPDATE on scholarships | an "Edited" row listing each changed field, old → new |
| trg_listing_deleted | after DELETE on scholarships | a "Deleted" row (keeps the title) |
| trg_saved_added | after INSERT on saved_scholarships | the first history row (NULL → status) |
| trg_saved_status_changed | after UPDATE on saved_scholarships | a history row only when the status really changed |

A complete dictionary generated from the live database is in `docs/DATA_DICTIONARY.md`.

## Appendix C. Application Workflow Screenshots

All screenshots are of the real Streamlit app on MySQL-compatible databases, taken by our automated browser test
(`tests/e2e_demo.js`). Images are in `docs/screenshots/`.

**1. Home.** The three student questions as clickable cards and the "Browse scholarships" button.
![Home](screenshots/01-home.png)

**2. Find Scholarships, filters in action.** An incoming Cox MSBA student finds an automatic award. Note the
"Automatic with admission" label and the matching "View admissions details" button.
![MSBA automatic award](screenshots/02-msba-automatic-award.png)

**3. A clear message instead of an empty list.** A freshman who picks the law school gets one-click options.
![Freshman and law](screenshots/01c-freshman-law.png)

### CRUD set 1: Student saved list

**4. Read and Update.** After signing out and back in, the status ("Applying") and note are still there. Only
statuses that fit a separate application are offered.
![My Saved Scholarships](screenshots/05-my-saved.png)

**5. Delete.** Remove asks for confirmation first.
![Remove a saved award](screenshots/06-student-remove-confirm.png)

### CRUD set 2: Admin catalog

**6. Needs review.** Listings with a missing or unconfirmed detail are flagged, not guessed.
![Needs review](screenshots/20-admin-needs-review.png)

**7. Create.** The Add a listing form: class years, how students are considered, official and application links
kept apart, and criteria split into eligibility, selection, and renewal.
![Add a listing](screenshots/21-admin-create-form.png)

**8. Read.** All listings table, with the chosen listing opened in the edit form.
![All listings and edit form](screenshots/23-admin-read-edit-form.png)

**9. Update.** The edit is saved; the method changed to Department nomination.
![Listing updated](screenshots/24-admin-updated.png)

**10. Public catalog reflects the update** ($2,000, "Nominated by your academic advisor").
![Public catalog after update](screenshots/08-public-after-admin-update.png)

**11. Delete.** Confirmation names how many student saved lists will be affected.
![Delete confirmation](screenshots/25-admin-delete-confirm.png)

**12. Demo SQL.** The exact parameterized SQL behind each CRUD step.
![Demo SQL](screenshots/27-demo-sql.png)

### Analytics

**13. Analytics.** Metric cards, the Plotly stacked bar chart with a class-year filter, and counts by
consideration method.
![Analytics](screenshots/26-analytics.png)

### LLM features

**14. Scholarship Assistant (RAG).** Matching awards from SQL with official sources, the model status message,
and the privacy note.
![Scholarship Assistant](screenshots/09-assistant.png)

**15. Ask the Catalog (SQL-chat), success.** The answer, then the rows (the SQL appears below on the same page).
![Ask the Catalog](screenshots/12-ask-catalog.png)

**16. Ask the Catalog, refused.** "Show me every student email" is refused with a plain reason, and nothing runs.
![Refused question](screenshots/13-ask-refused.png)

**17. Ask the Catalog with no API key.** A friendly "turned off" message; the rest of the app keeps working.
![No key](screenshots/11-ask-no-key.png)

### Final-build pages

Taken from the real Streamlit app on Dec 2, 2026 (`docs/screenshots/demo/`).

**18. Scholarship Explorer.** A typo fixed and explained, what the search understood, and the matching cards.
![Explorer chat](screenshots/demo/02-explorer-chat.png)

**19. Match Me.** Four honest groups with rule-by-rule reasons.
![Match Me](screenshots/demo/04-match-me.png)

**20. Insights (public).** KPI cards, the honesty caption, and the data story; every chart below has Show the SQL.
![Insights](screenshots/demo/05-insights-top.png)

**21. My Applications.** Status, notes, trigger-written history, and the calendar download.
![My Applications](screenshots/demo/08-my-applications.png)

**22. Change log.** Written by MySQL triggers, with who changed what.
![Change log](screenshots/demo/10-change-log.png)

## Appendix D. Sample LLM Conversations

**Please read first:** no Anthropic API key was available while building, so the SQL below stands in for what
the model writes. Everything after that, the safety check result, the checked SQL, and the rows, is real
output from Pony Funds run against the sample catalog on December 2, 2026.

### Conversation 1: SQL-chat, a successful question

**User:** Which awards close in the next 60 days?

**SQL the model returns:**
```sql
SELECT s.title AS Award, s.provider AS Provider, s.deadline AS Deadline,
       s.consideration_method AS `How considered`
FROM scholarships s
WHERE s.deadline BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 60 DAY)
ORDER BY s.deadline
```

**What Pony Funds actually ran after its check** (note the added row limit):
```sql
SELECT s.title AS Award, s.provider AS Provider, s.deadline AS Deadline,
       s.consideration_method AS `How considered`
FROM scholarships AS s
WHERE s.deadline BETWEEN CURRENT_DATE AND DATE_ADD(CURRENT_DATE, INTERVAL '60' DAY)
ORDER BY s.deadline
LIMIT 200
```

**Rows returned (7):**

| Award | Provider | Deadline | How considered |
|---|---|---|---|
| PhD Fellowship A | Pinecrest Engineering Society | 2027-01-10 | Automatic with admission |
| Freshman Scholarship A | Maple Grove Community Fund | 2027-01-15 | Separate application |
| MSBA Incoming Merit Award | Hilltop Analytics Alumni Circle | 2027-01-15 | Automatic with admission |
| Underclass Award A | Riverbend Alumni Circle | 2027-01-20 | Department nomination |
| Senior Scholarship A | Westgate Teaching Guild | 2027-01-25 | Separate application |
| Graduate Fellowship A | Northfield Education Trust | 2027-01-30 | Separate application |
| Sophomore Scholarship A | Cedar Point Business League | 2027-01-31 | Separate application |

The page then shows a short plain-English summary written by the model from these rows only.

### Conversation 2: SQL-chat, private data is refused

**User:** Show me every student email

**If the model returned:** `SELECT email, display_name FROM users`

**Pony Funds:** "Pony Funds did not run the query the AI wrote, because it failed a safety check: The table
'users' holds account data and cannot be read here. Try asking in a different way." No rows are shown and nothing
reaches the database. (Screenshot 16.)

Other real refusals from the same check:

| Model's SQL | Pony Funds' message |
|---|---|
| `DELETE FROM scholarships WHERE is_sample = 1` | Only SELECT queries are allowed (no changes to the data). |
| `SELECT title FROM scholarships; DROP TABLE users` | Only one statement is allowed. |

### Conversation 3: RAG, Knowledge Assistant

**User choices:** Junior, any school, continuing student. **Question:** "How am I considered for these awards?"

**Passages ChromaDB retrieved (real output):**
1. *Tips by class year / Junior tips:* "Juniors are a good fit for research grants, internship support, and summer fellowships..."
2. *How you are considered / Automatic with admission:* "Some awards come with admission. You do not fill out a separate form..."
3. *Eligibility terms / Incoming and continuing students:* "Incoming students are about to start a program..."
4. *How you are considered / Separate application:* "Some awards have their own application form. You fill it out on the provider's site before the award's deadline..."

These passages, plus the matching open listings from SQL, are sent to Claude with the assistant system prompt.
With no key set, the page shows the listings, their official sources, and these passages, with a note that the
AI explanation is turned off (Screenshot 14).

## Appendix E. Testing

All tests ran on a cloud test machine against **real MySQL 8.0.46** and **MariaDB 10.11**, on throwaway test databases
(the tests refuse any database not named `*_test`). Raw output is in `docs/`; the summary is `docs/TEST_REPORT.md`.

| Test | What it covers | Result |
|---|---|---|
| `tests/test_features.py` | setup script, schema, constraints, both CRUD sets, all 5 triggers, Insights numbers re-counted with direct SQL, model, search, Match Me, Ask the Catalog read-only, RAG retrieval, reset | 75/75 on both |
| `tests/test_server_rules.py` | sign-in, admin-only actions, students limited to their own saves, SQL-chat rules | 56/56 on both |
| `tests/test_sql_chat.py` | 59 unsafe or tricky SQL attempts | 59/59 |
| `tests/test_smart_search.py` | misspellings, abbreviations, informal text, contradictions, unknown programs, empty results, AI failure, prompt injection, follow-ups | 51/51 |
| `tests/e2e_round3.js` | real browser click-through of the final-build pages, incl. phone width | 45/45 on both |
| `tests/e2e_demo.js` | real browser click-through of both CRUD sets, each change read back from the database | 55/55 on both |

**Not verified yet:** answers from a real Claude API key, and the Windows setup files on our own laptop.

