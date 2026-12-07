# Pony Funds database design

How the database is shaped and why. The column-by-column list is in
[`DATA_DICTIONARY.md`](DATA_DICTIONARY.md) (generated from the live database). The
diagram is [`ERD.pdf`](ERD.pdf) (source: `erd.dot`; DBML version: `schema.dbml`).

**Size:** 18 tables, 1 view, 5 triggers, 23 foreign keys, 3 CHECK rules.
**Scripts:** `sql/schema.sql` (tables), `sql/insights.sql` (change log, status
history, triggers, view), `sql/reference_data.sql` and `sql/seed_sample.sql` (data),
`sql/queries.sql` (every query the app runs, 88 statements).

## 1. The tables in four groups

| Group | Tables | Job |
|---|---|---|
| Lookups | `class_levels`, `funding_types`, `interests`, `schools`, `programs` | Fixed lists the other tables point to, so a typo like "Masterss" can't be stored |
| The catalog | `scholarships` plus `scholarship_levels`, `scholarship_schools`, `scholarship_programs`, `scholarship_interests`, `award_criteria` | One row per listing, with who it is for kept in separate link tables |
| People | `users`, `user_interests`, `saved_scholarships`, `suggestions` | Accounts, each student's saved awards and status, suggested listings |
| History (filled by MySQL itself) | `listing_changes`, `application_status_history`, view `v_listing_engagement` | An audit trail of admin edits, a dated status history for each saved award, and engagement counts for Insights |

## 2. Relationships

| Relationship | Type | How it is stored | On delete |
|---|---|---|---|
| A school offers programs | 1 to many | `programs.school_id` → `schools` | blocked (can't delete a school that has programs) |
| A listing is open to class years | many to many | `scholarship_levels` | listing deleted → its rows go (cascade) |
| A listing is limited to schools | many to many | `scholarship_schools` (no rows = all SMU schools) | cascade |
| A listing is limited to programs | many to many | `scholarship_programs` (no rows = any program) | cascade |
| A listing is tagged with topics | many to many | `scholarship_interests` | cascade |
| A listing has eligibility rules | 1 to many | `award_criteria.scholarship_id` | cascade |
| A funding type classifies listings | 1 to many | `scholarships.funding_type` | blocked |
| A school administers a listing | 0 or 1 to many | `scholarships.admin_school_id` | set to NULL |
| A student saves listings | many to many with data | `saved_scholarships` (status, notes, dates); unique (user, listing) | cascade from either side |
| A saved award has a status history | 1 to many | `application_status_history.saved_id` | cascade |
| A student has a class year, school, program, interests | many to 1 / many to many | `users.class_year`, `school_id`, `program_id`; `user_interests` | school/program set to NULL |
| An admin reviews suggestions / creates listings | 0 or 1 to many | `suggestions.reviewed_by`, `scholarships.created_by` | set to NULL |
| A listing change is logged | 1 to many, **no foreign key on purpose** | `listing_changes.scholarship_id`, `changed_by` | the log keeps the row after the listing is deleted |

Why "no rows = open to all": most awards are university-wide. Storing nothing for
them, instead of nine school rows, means a new school never has to be added to old
awards, and the query can show university-wide awards next to school matches once
(`UNION` in `INSIGHTS_BY_SCHOOL`, `NOT EXISTS` in the catalog search).

## 3. Normalization

The design is in **third normal form (3NF)**, with two deliberate, documented exceptions.

* **1NF (one value per cell).** Nothing is stored as a list. Class years, schools,
  programs, interests and criteria each have their own link table instead of a
  comma-separated column like `"Junior, Senior"`. That is what lets SQL ask
  "which awards are open to Masters students in Cox?" with plain joins.
* **2NF (no column depends on part of a key).** Every link table has a two-column key
  (for example `scholarship_id, level_code`) and no other columns, so nothing can
  depend on half of it. `saved_scholarships` uses its own `saved_id` key, and its extra
  columns (status, notes) describe the pair as a whole.
* **3NF (no column depends on another non-key column).** School names live only in
  `schools`; programs point to their school, and listings point to programs and schools
  by id. A student's school name is never copied into `users`. Funding type descriptions
  live in `funding_types`, not on each listing.

Deliberate exceptions:

1. `listing_changes.title` copies the listing title at the moment of the change. This is
   history, not current data: after a listing is deleted or renamed the log must still
   say what it was called.
2. `application_status_history.old_status` repeats the previous row's `new_status`. It
   makes each history row readable on its own and costs one short string.

`v_listing_engagement` is a **view**, not a table, so the counts are always computed
from the real saves and can never get out of step.

## 4. Rules the database enforces itself

| Rule | How |
|---|---|
| Amounts can't be negative | `CHECK (award_amount IS NULL OR award_amount >= 0)` |
| A real (non-sample) listing must have an official link | `CHECK (is_sample = 1 OR info_url IS NOT NULL)` |
| A GPA rule is between 0 and 4 | `CHECK (min_gpa IS NULL OR min_gpa BETWEEN 0 AND 4)` |
| One save per student per award | `UNIQUE (user_id, scholarship_id)` |
| No duplicate listing | `UNIQUE (title, provider)` |
| Fixed choices (status, how considered, role ...) | `ENUM` columns and lookup tables |
| "Unknown" is never shown as zero | amount and deadline are `NULL` when not published |
| Every listing change and status change is recorded | 5 triggers, so app code can't skip the history |
| Ask the Catalog can only read | a separate MySQL login with `SELECT` on catalog columns only (`scripts/setup_local.py`) |

These rules are tested in `tests/test_features.py` (the "constraints" and "triggers"
sections) and `tests/test_server_rules.py`.

## 5. Indexes and why each exists

Every primary key and unique key is an index. The extra ones:

| Index | Speeds up | Where in the app |
|---|---|---|
| `scholarships.ix_scholarships_deadline (deadline)` | "due in the next 7/14/30 days", sort by deadline | Explorer, Insights deadline section, Closing soon badges |
| `scholarship_levels.ix_sl_level (level_code)` | find listings for a class year (the reverse of the primary key) | every search and every Insights group filter |
| `scholarship_schools.ix_ss_school`, `scholarship_programs.ix_sp_program` | find listings for a school or program | Explorer, Match Me, Insights by school / program |
| `award_criteria.ix_ac_scholarship (scholarship_id, criterion_type)` | load a listing's rules in order; the GPA filter's `NOT EXISTS` | listing cards, Match Me |
| `saved_scholarships.ix_saved_status (status)` | count saves by status | Insights funnel |
| `suggestions.ix_suggestions_status` | "New" suggestions first | admin Suggestions tab |
| `listing_changes.ix_changes_when`, `ix_changes_listing` | newest changes first; one listing's history | admin Change log |
| `application_status_history.ix_history_saved (saved_id, changed_at)` | one saved award's history in date order | My Applications |

Proof from `EXPLAIN` on the demo database (MariaDB 10.11; the admin Demo SQL page runs
the first one live):

```
EXPLAIN SELECT scholarship_id, title, deadline FROM scholarships
 WHERE deadline BETWEEN CURDATE() AND CURDATE() + INTERVAL 30 DAY;
type=range  key=ix_scholarships_deadline  rows=9   (reads 9 of 49 rows)

EXPLAIN SELECT status, COUNT(*) FROM saved_scholarships GROUP BY status;
type=index  key=ix_saved_status  Extra=Using index   (answers from the index alone)

EXPLAIN SELECT s.title FROM scholarships s
  JOIN scholarship_levels sl ON sl.scholarship_id = s.scholarship_id
 WHERE sl.level_code IN ('Masters');
sl: type=ref key=ix_sl_level rows=3;  s: type=eq_ref key=PRIMARY rows=1
```

With 49 listings every query is fast anyway; the indexes matter when a real catalog
grows to thousands of listings and students. We did not index columns that are only
displayed (description, notes) or have very few distinct values used alone
(`is_sample`), because an index there costs write time and saves nothing.

## 6. Security in the design

* Passwords are stored only as bcrypt hashes (`users.password_hash`).
* Every app query uses parameters (`%s`), never pasted-in text, so typed input can't
  change the SQL.
* The app's MySQL login can read and write only the `ponyfunds` database. A second,
  read-only login is used by Ask the Catalog and can see only public catalog columns
  (no users, no saves, no emails).
* Public Insights shows totals only. No student name, email or single student's record
  appears there (checked by `tests/e2e_round3.js` and `tests/test_features.py`).
