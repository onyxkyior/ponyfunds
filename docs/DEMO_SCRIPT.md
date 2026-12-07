# Pony Funds: live demo script (5 minutes, Tuesday Dec 8, 2026)

Run the **real Streamlit app** at **https://ponyfunds-smu.streamlit.app** (works from any laptop or phone, no install).
Never the HTML preview. Backup screenshots are in `docs/screenshots/seed/` in case something fails live.

## Before class (10 minutes)

1. Open https://ponyfunds-smu.streamlit.app about 10 minutes early. If it says the app is asleep, click
   **Yes, get this app back up** and wait about a minute.
2. Click through Home, Scholarship Explorer, Insights and Ask the Catalog once. This loads the data into the
   app's memory, so every page is instant during the demo (the database is in Denmark; without this the
   first visit to each page takes a few seconds).
3. Have the demo resume ready on the laptop: `tests/fixtures/resume_msba.pdf` (a made-up MSBA student) or your own.
4. Zoom the browser to 110-125% so the room can read it.

Logins on the public site: `jessica`, `raissa` (admins) and `maya` (student), with the password you set in
Streamlit secrets (`demo_password`).

## The 5-minute demo

| Time | Who | Do this | Say this (short) |
|---|---|---|---|
| 0:00 | Jessica | **Home** (public link, on screen or phone) | "Pony Funds is live on the web. 63 real SMU records from official pages; 58 are funding and 8 are accepting applications right now." |
| 0:30 | Jessica | Click **Ask Pony** (bottom-right, on every page) → drop `resume_msba.pdf` with the paperclip → Enter | "Our assistant reads a resume in memory only, never saved. It found MSBA, Cox, graduating 2027, GPA 3.72, and matched it to real opportunities, accepting applications first, each with why it may fit and the official link." |
| 1:15 | Jessica | In the same chat type `only ones accepting applications` | "It remembers the conversation. Every listing comes from MySQL, not from the AI's imagination." |
| 1:45 | Raissa | **Scholarship Explorer** → open one card's details | "Who can apply, what it pays for, tuition or not, status, how to apply, official source. A JOIN of scholarships and listing_details." |
| 2:15 | Raissa | **Insights** → **Graduate students** → **Show the SQL** | "Public analytics, counted live in MySQL, plus a k-means grouping." |
| 2:45 | Jessica | **Ask the Catalog** → **What funding can I apply for as a current SMU graduate student?** | "LLM feature 1, SQL-chat: question to SQL, checked, run read-only. 12 matches grouped by status." |
| 3:20 | Jessica | **Knowledge Assistant** → Graduate → *Which awards fit me?* → **Get guidance** | "LLM feature 2, RAG over our guides plus the matching listings." |
| 3:50 | Raissa | **Sign in** as `jessica` → **Admin Management** → edit one listing → **Change log** | "Admin CRUD, and a trigger records every change. Students have their own CRUD in My Applications." |
| 4:30 | Both | Optional: switch **Display → Dark** | "Light, dark, or match your phone." Then: "Thank you. Questions?" |

Tip: if a typed question in Ask the Catalog says the AI is off, that is expected without an API key. Use the
example buttons; Ask Pony and the Explorer chat work fully without a key.

## Longer version (8 minutes, from the earlier plan)


The catalog is the team's research sheet: **39 real SMU records** (`data/pony_funds_smu_seed.csv`, checked Dec 6,
2026). After the funding review, **36** are shown to students. Three are ordinary paid jobs and are kept only as
records: PF-013 Undergraduate Research Assistantship, PF-016 Hamilton Scholars, and PF-019 Hegi ACCESS.
**4** are accepting applications. Backup screenshots for this version are in `docs/screenshots/seed/`.

| Time | Who | Do this | Say this (short) | Backup |
|---|---|---|---|---|
| 0:00 | Jessica | **Home** | "We replaced the fictional catalog with 39 real SMU records from official pages, checked December 6. 36 are funding, and 4 are accepting applications right now." | `v01-home.png` |
| 0:45 | Jessica | **Scholarship Explorer** → in *Ask in your own words* type `I'm a current SMU graduate student, what funding can I apply for?` | "It understood 'graduate' and searched the database. Every card shows its application status from our research sheet." | `v04a-explorer-chat-grad.png` |
| 1:30 | Jessica | *More filters* → search `Travel Grant` → read the card | "Who can apply, what it pays for, whether it helps with tuition, status, how to apply, and the official source link. All of this comes from a JOIN of scholarships and listing_details." | `v02-detail-travel-grant.png` |
| 2:15 | Raissa | Clear the search → *Application status* = **Accepting applications**, then tick **Only funding that can help pay tuition** | "Accepting applications is separate from 'cycle unconfirmed' or 'unknown'. We never call those closed." | `v03-filter-open.png` |
| 3:00 | Raissa | **Insights** (signed out) | "Public analytics, counted live." Click **Graduate students** and open one **Show the SQL**. | |
| 3:45 | Jessica | **Ask the Catalog** → click **What funding can I apply for as a current SMU graduate student?** | "LLM feature 1, SQL-chat. 12 matches, grouped by status, each with why it may fit and its official link. The SQL is shown, checked, and run read-only." | `v05-ask-q1.png` |
| 4:30 | Jessica | Same page → **Which opportunities are accepting applications now, and how do I apply?** | "Four are open, each with how to apply." Open **Safety tests**: "unsafe queries are refused." | `v08-ask-q4.png` |
| 5:00 | Jessica | **Knowledge Assistant** → ask *What funding can a graduate student get for conference travel?* | "LLM feature 2, RAG. It answers only from our guides and listings and cites them." Without an API key it still shows the matching listings and guide passages it would use. | |
| 5:45 | Raissa | *Sign in* as `maya` → Explorer → search `Travel Grant` → **Track my application** → **My Applications** | "Student CRUD on a real listing. Change Saved to Applying and add a note. A MySQL trigger records the history." | `v09-my-applications.png` |
| 6:45 | Jessica | Sign out → sign in as `jessica` → **Admin Management** | "Admin CRUD. Admins see all 39 records, including the 3 jobs hidden from students." Edit one listing, save, and open the **Change log** tab. | |
| 7:30 | Jessica | **Demo SQL** | "The view, the five triggers, and EXPLAIN. All 97 queries are in `sql/queries.sql`." | `v10-demo-sql.png` |
| 8:00 | Both | Stop | "Thank you. Questions?" | |

## If something goes wrong

* **A page shows an error:** say "let me show you the screenshot" and open the backup.
* **The app won't start:** check MySQL is running (Windows: Services → MySQL84 or MySQL80 → Start).
* **Data looks changed from a rehearsal:** Demo SQL → Reset demo data (takes a few seconds).
* **A page feels slow:** it is loading from the database for the first time since a restart. Wait a few
  seconds; after that it is instant. (Step 2 of "Before class" avoids this.)
* **Ask the Catalog says the AI is off:** that is expected without a key. Use the example buttons.
* **Signed out after refresh:** sign in again and wait for "Signing you in..." to finish.
