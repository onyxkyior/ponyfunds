# Prompt log

Prompts actually used to design, build, and debug Pony Funds with Claude (an AI
assistant), in order. Passwords and private values are left out.

## 1. Design and build request (Jessica, Nov 22, 2026, 9:27 PM Central)

> Build Pony Funds, a complete, clickable scholarship discovery web app for Jessica
> and Raissa's two-week SQL class project. Run it in the hosted environment
> available to you and open a working browser preview. [...] Use Python, Streamlit,
> and MySQL for the class deliverable. Make the interface clean and polished, with
> an original Pony Funds wordmark, simple navigation, and institution-neutral
> branding. Skip animations. Prioritize a reliable live classroom demo.

The full request also covered: the public view and filters, the "Did we miss a
scholarship?" form, student accounts and the saved list (Saved / Applying /
Applied), SQL-based "Recommended for you", the RAG Scholarship Assistant (vector
store + real LLM, public content only), the private admin pages (Manage
Scholarships, Review Suggestions, Analytics, Demo SQL), the fictional catalog
(about 15 freshman/sophomore, 12 junior/senior, 7 graduate incl. professional,
9 PhD), the CSV template and import, the handoff files, and the test path.

Earlier project context used: the team's proposal PDF (PonyFund: search and
filter, save and track applications, admin CRUD, analytics), which originally
planned SQL Server + R Shiny. The request above switched the stack to
Python + Streamlit + MySQL.

## 2. Prompt used inside the app (Scholarship Assistant)

Sent to the LLM as the system prompt, with the retrieved guide passages and the
matching listings from MySQL as the user message (see `pony/assistant.py`):

> You are the Pony Funds Scholarship Assistant. You help college students understand
> scholarship listings. Use ONLY the guide passages and listings provided in the user
> message. Rules: Write in plain, friendly language for a student. No jargon. Under
> 220 words. Refer to listings by their exact title. Do not invent listings, amounts,
> deadlines, or rules. If a listing is marked FICTIONAL SAMPLE LISTING, say once that
> these are sample listings for a demo. Remind the student that they apply on the
> provider's official site, and the provider's rules win. If the context does not
> answer something, say so briefly.

User message shape:
```
Student class year: <year>
Question: <one of the four preset questions>
GUIDE PASSAGES:
[<guide> / <section>] <text> ...
CURRENT OPEN LISTINGS FROM THE CATALOG:
- <title> | provider | type | open to | award | deadline | eligibility | about
```

## 3. Debugging (found by the automated browser test, then fixed)

| What went wrong | Fix |
|---|---|
| Assistant retrieval returned class-year tips for every question | Search the question and the class year separately, then combine |
| After sign-in, the "Saved ..." message disappeared | The sign-in cookie helper causes an extra automatic refresh; messages now stay for a few seconds |
| Long button labels were cut off on small cards | Compact cards put the buttons on two rows |
| Spreadsheet with an unquoted comma (`$1,200`) crashed the import | The row is now reported as invalid and nothing changes |
| Blank space above the page header | Hid the invisible sign-in cookie helper |
| Student pages hidden in a dropdown menu | Student pages are now plain links in the top menu |

## 4. Round 2 update request (Jessica, relayed Nov 25, 2026, 10:10 PM Central)

> Update Jessica Ogwuru and Raissa Umwali's existing Pony Funds web app. [...]
> Inspect the current source, schema, preview, and test report before editing.
> Reuse the working catalog, accounts, saved records, admin tools, and import
> workflow. Our goal is a reliable classroom demo that answers three student
> questions: What funding fits me? How am I considered? What do I do next?

The full request covered seven parts:
1. A Home page with the exact headline, sub-text, "Browse scholarships" button,
   and founder text; Find Scholarships reachable from every page; the wordmark goes home.
2. White background, SMU blue #354CA1 for headings and navigation, SMU red #CC0035
   for the primary action, a text wordmark (no logo was supplied), a "student-built
   project" label, phone and projector friendly, visible keyboard focus.
3. Filters in the order class year, then school, then program; graduate degree
   groups (master's, professional, research doctorate); Pre-Law and Pre-Health as
   optional interest tags; incoming vs continuing; the 9 SMU schools from the
   database; university-wide awards shown once alongside school matches; broad vs
   needs-verification eligibility.
4. One consideration method per award, each with its own next-step button; the
   official information URL stored apart from the application URL; eligibility,
   selection, and renewal kept apart; unknown values stay unknown; no probabilities.
5. SQL changes in tables, queries, admin forms, and import; administering school
   separate from eligible schools; existing records and saves survive; short test
   imports; both CRUD workflows demonstrated.
6. The AI assistant: SQL matching, retrieved guides, LLM explanation, official
   sources beside the answer, no private records sent, listings still shown if the model fails.
7. Six test scenarios, updated ERD, SQL examples, CSV template, deploy notes, and this
   log; say exactly which checks ran on browser storage, MariaDB, or MySQL.

Working order agreed: parts 1-5 first, then 6, then 7.

### Updated assistant system prompt (round 2)

> You are the Pony Funds Scholarship Assistant for SMU students. Pony Funds is a
> student-built class project, not an official SMU service. Use ONLY the guide
> passages and listings in the user message. Rules: Plain, friendly language. No
> jargon. Under 230 words. Use the exact listing titles. For each listing you
> mention, say how the student is considered (separate application, automatic with
> admission, department nomination, or not confirmed) and the matching next step.
> Keep eligibility requirements, selection factors, and renewal requirements apart.
> A renewal GPA is what it takes to KEEP an award; never describe it as a GPA needed
> to win or apply. If an amount, deadline, or rule is "not published" or "not
> confirmed", say so. Do not guess. Never estimate chances or probability of
> receiving an award. If listings are marked FICTIONAL SAMPLE LISTING, say once that
> they are sample listings for a demo. End by reminding the student to confirm
> details on the official source.

The user message now carries the on-screen choices (class year, degree, school,
program, incoming or continuing), the question, the guide passages, and each
matching listing with its method, trigger or nominator, and criteria by type.

### Round 2 debugging (found by automated tests, then fixed)

| What went wrong | Fix |
|---|---|
| A test run wiped the main demo database, because the app's own secrets file took priority over the test settings | Test settings now take priority, and the server-rule tests refuse to run unless the database name ends in `_test` |
| The wordmark was hidden under the Streamlit header | More top padding on the page body |
| "Browse scholarships" stayed small | Styled it by its widget key |
| On phones the top menu folds away, hiding Find Scholarships | Added a Find Scholarships button in the header on every page |
| Form submit buttons were blue instead of SMU red | Styled form submit buttons as primary actions |
| After signing in from a guest "Save", the app sometimes landed on Home instead of the listing | The sign-in helper reruns the page; the sign-in page now stays registered (hidden from the menu) and forwards to Find Scholarships |
| After signing out, opening the site again signed the student back in from the browser cookie | Signing out now records that cookie on the server, so it can no longer sign anyone in |
| Needs review list could not be read by the test (tables draw on a canvas) | Needs review is now a plain text list |
| In the browser preview, a message stayed on screen after moving to another page | Messages now belong to the page that showed them |

## 5. Feedback after trying the preview (Jessica, Nov 26, 2026, 1:22 AM Central)

> I noticed that you have it [...] already permanently on dark mode. We should be able to
> toggle that based on our system in like settings, whether we want light mode or dark mode.
> I think automatically it should just be a white screen. You can keep the blue words or
> something. Aim for contrast. [...] When you have these three bubbles [...] Why this funding
> fits me, how am I considered, what do I do next? I should be able to click on those. [...]
> There was no information about that. [...] I'm a freshman. I go to [Dedman] School of Law,
> and any program. We need to probably put in particular programs in there as well.

What changed: white by default with a Light / Dark / Match my system Display setting;
clickable Home cards and a How it works page; 52 programs across the schools; a clear
message and one-click options when a class year and school don't fit; a freshman Pre-Law
sample listing.

| What went wrong while making these changes | Fix |
|---|---|
| The preview followed the device's dark mode automatically | It now opens in Light and only goes dark when chosen |
| The whole Home card was not clickable at first (only the link at the bottom) | The card's link now covers the whole card |
| A message box was hard to read in dark mode | Message boxes use the dark colors too |
| "freshmans" in a button label | Says "freshmen" |

## 6. Second LLM feature: SQL-chat (Jessica, Dec 1, 2026)

The instructor asked for CRUD, analytics, and at least one LLM integration (SQL-chat or
RAG). RAG already existed (Scholarship Assistant), so Jessica asked to add SQL-chat too:

> yes please do

(replying to the plan: a new page where a person asks a question in plain English, the
AI writes one read-only SELECT against the public catalog tables only, the app checks it,
runs it, and shows the SQL and the results; a friendly message when no API key is set;
tests for the safety checks; docs updated to point graders to CRUD, analytics, RAG, and SQL-chat.)

The prompt Ask the Catalog sends to the model (`SYSTEM_PROMPT` in `pony/sql_chat.py`) gives
it the CREATE TABLE text of the public tables only (read from `sql/schema.sql`, with private
tables and the `created_by` column left out), what the data means (open = no deadline or a
future one; no linked schools means all schools; renewal GPA is to keep an award), and the
rules (one SELECT, named columns with friendly aliases, no student data, LIMIT 200 or less).
The model answers in a fixed JSON shape: `answerable`, `sql`, `explanation`. A second short
prompt (`SUMMARY_PROMPT`) turns the rows into a plain-English answer.

| What went wrong while building it | Fix |
|---|---|
| `WITH users AS (SELECT ... FROM users)` could hide the real users table behind a WITH name | A WITH name may not reuse any table name |
| UNION queries were refused with a confusing "only SELECT" message | They now get their own plain message ("ask one thing at a time") |
| The "there may be more rows" note never showed, because the 200-row limit is in the SQL itself | The note now shows whenever 200 rows come back |
| A test expected a saved row to exist, but earlier tests had removed them | The test now adds one saved row first, then checks it survives |

## 7. Final build directive (Jessica, Dec 2, 2026)

Jessica asked to "knock socks off" and then sent the full final-project directive (eight
pages; public Insights with KPIs, charts, deadline intelligence, what-if and a model with
"View SQL" everywhere; forgiving hybrid search; Match Me; both LLM features with honest
fallbacks; tests on isolated databases; full documentation; no invented listings, no
fabricated analytics, no keys or passwords in the submission). Later: "i have visual studio
code" (so SETUP.md is written for Windows + VS Code).

What was built in response, in order: a one-command setup for Windows and Mac
(`scripts/setup_local.py`); database features (`sql/insights.sql`: change log, status history,
5 triggers, a view); the Insights page; smart search (`pony/smart_search.py`); Match Me;
calendar export; demo reset; tests (`tests/test_features.py`, `tests/test_smart_search.py`,
`tests/e2e_round3.js`); docs (SETUP.md, REPORT.md, DATABASE_DESIGN.md, DATA_DICTIONARY.md,
DEMO_SCRIPT.md, updated ERD).

The prompt the Explorer sends to Claude (`LLM_PROMPT` in `pony/smart_search.py`) asks it to
turn a student's message into a fixed JSON shape (class years, school, program, funding
types, topics, GPA, sort order) using only values from lists we pass in. Pony Funds then
throws away any value not in the database's own lists, and the rule-based reading wins
whenever the two disagree.

| What went wrong while building it | Fix |
|---|---|
| Refreshing the page after signing in signed you out | Wait for the sign-in cookie to be saved before switching pages |
| "3.5" became "3. 5" after typo fixing | Typo-check letters only |
| Prompt-injection words became search keywords | Ignore them; match keywords word by word |
| Deadline charts empty because sample deadlines were far away | Move fictional sample deadlines relative to setup day |
| A chart helper crashed with "multiple values for showlegend" | The helper takes showlegend as its own option |
| Drop-downs showed "Choose an option" for "skip" choices | Use an explicit "Any" value |

## 8. Put it online (Jessica, Dec 3, 2026)

> if its a real database i want it to open easily
> it shiudl be its own website that has a databse right??

What changed: the app can now set up an empty hosted database by itself on first start
(`pony/bootstrap.py`, turned on with `[setup] auto_setup` in the secrets), and a new `HOSTING.md`
walks through Azure for Students (MySQL), GitHub and Streamlit Community Cloud with no commands.

| What went wrong | Fix |
|---|---|
| Cloud MySQL hosts refuse CREATE TRIGGER for ordinary accounts (error 1419) | Setup skips the triggers there, and `pony/history.py` writes exactly the same history rows in the same transaction |
| The first-run check held a table lock, so the setup waited on itself forever | The check runs with autocommit, holding no locks |
| Aiven's free MySQL plan was retired in Nov 2026 | HOSTING.md uses Azure for Students (free with an SMU email) and lists Aiven's $5 plan as the alternative |

## 9. Load the team's research sheet (Jessica, Dec 6-7, 2026)

> Use the attached CSV as the seed data... Preserve all 39 opportunities, their official source links,
> eligibility restrictions, deadlines, and application statuses. Keep missing values unknown.
> A student should be able to ask "What funding can I apply for as a current SMU graduate student?"

> Review the 39 records for funding relevance... Exclude ordinary job listings from student-facing search
> and both chats. Preserve all 39 source records.

What changed: `pony/seed.py` converts the sheet into the import template plus a new `listing_details` table
(status, what it pays for, tuition, how to apply, notes, links). Search, filters, cards, Ask the Catalog and
the Explorer chat JOIN to it. `scripts/import_seed.py` imports both in one command and is safe to rerun.
The funding review hides 3 ordinary paid jobs from students (kept in the database with the reason).

| What went wrong | Fix |
|---|---|
| "Open" used to mean "deadline not passed", which would call unconfirmed cycles open | "Accepting applications" now comes only from the sheet's `open` status |
| The template has no place for status, tuition, or how to apply | New 1:1 `listing_details` table, LEFT JOINed into the catalog queries |
| Closed records with past deadlines disappeared from the default Explorer view | Kept that behavior (they are closed) and the "Include listings whose deadline has passed" box shows them |

## 10. Faster, dark mode, and an assistant on every page (Jessica, Dec 7, 2026)

> "it's so slow ... it's a 5 min presentation we won't have time to wait ... dark mode looks a bit weird ...
> i don't see a constant chat bot on the screen i can talk to, maybe drop even my resume to get scholarship
> matches ... think big"

What changed: connection reuse, in-memory results and a warm-up (`pony/db.py`, `pony/warmup.py`); dark-mode
colors for the chat box, chat bubbles and Display button (`pony/ui.py`); Ask Pony, a chat on every page that
searches MySQL, reads our guides (RAG) and can match an uploaded resume read in memory only
(`pony/pony_chat.py`, `pony/chat_widget.py`).

## Dec 7, 2026 overnight (round 3 follow-up)
- Program picker: tall dropdown (all 9 Cox master's at once), registrar name instead of an asterisk, contains
  search with no "Select all" row (on a phone, typing "msaib" + Enter could pick "Select 8 matches").
- Imported the checked fellowship sheet (25 new, 9 updates); hid McNair and Niemi as jessica decided; held
  PF-071 (no public page). Live site reloads the sheets once when they change.
- Public sign-off screenshots saved to /mnt/project-files/signoff/.
- Dec 7 morning: kept PF-071 Cox Ambassador as an email-sourced listing (jessica: "keep as email opportunity").
  Insights: every stat has "See the listings" and every chart bar/dot opens the listings behind it
  (tests/e2e_insights_click.js). Live site now reruns its data setup when the sheets or catalog change.
