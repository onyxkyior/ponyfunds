# Pony Funds: 8-minute live demo script

Run the **real Streamlit app**: the public link (see HOSTING.md), or on your laptop with `.\start_windows.bat`. Never the HTML preview.
Backup screenshots for every step are in `docs/screenshots/demo/` in case something fails live.

## Before class (10 minutes)

1. Start MySQL (it starts with Windows) and run `.\start_windows.bat`.
2. Sign in as `jessica` → *Admin* → *Demo SQL* → *Rehearsal tools* → tick the box →
   **Reset demo data**. Sign out.
3. Open these tabs in the browser, signed out: Home, Insights.
4. Zoom the browser to 110-125% so the room can read it.
5. If you have an API key, check one question on Ask the Catalog works. If not, plan to
   use the example buttons (they work without a key and say so).

Password for all three demo logins: `PonyFunds-Demo-2026`.

## The demo (about 8 minutes, Tuesday Dec 8, 2026)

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
* **Ask the Catalog says the AI is off:** that is expected without a key. Use the example buttons.
* **Signed out after refresh:** sign in again and wait for "Signing you in..." to finish.
