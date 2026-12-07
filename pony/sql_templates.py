"""Every SQL statement the app runs, in one place.

All values are passed separately as parameters (%s or %(name)s), never pasted
into the SQL text. The Demo SQL page in Admin shows these exact strings, and
scripts/export_queries.py writes them to sql/queries.sql so another front end
(for example R Shiny) can reuse the same SQL.
"""

# ---------------------------------------------------------------------------
# Shared pieces
# ---------------------------------------------------------------------------
LISTING_COLUMNS = """
    s.scholarship_id, s.title, s.provider, s.funding_type, s.description,
    s.award_amount, s.deadline, s.student_status, s.consideration_method,
    s.admission_trigger, s.nominator, s.info_url, s.application_url,
    s.eligibility_status, s.admin_school_id, s.is_sample,
    (SELECT sc.school_name FROM schools sc WHERE sc.school_id = s.admin_school_id) AS admin_school,
    (SELECT GROUP_CONCAT(cl.level_label ORDER BY cl.sort_order SEPARATOR ', ')
       FROM scholarship_levels sl JOIN class_levels cl ON cl.level_code = sl.level_code
      WHERE sl.scholarship_id = s.scholarship_id) AS levels,
    (SELECT GROUP_CONCAT(sl.level_code ORDER BY sl.level_code SEPARATOR ';')
       FROM scholarship_levels sl WHERE sl.scholarship_id = s.scholarship_id) AS level_codes,
    (SELECT GROUP_CONCAT(sc.school_name ORDER BY sc.sort_order SEPARATOR ', ')
       FROM scholarship_schools ss JOIN schools sc ON sc.school_id = ss.school_id
      WHERE ss.scholarship_id = s.scholarship_id) AS eligible_schools,
    (SELECT GROUP_CONCAT(ss.school_id ORDER BY ss.school_id SEPARATOR ';')
       FROM scholarship_schools ss WHERE ss.scholarship_id = s.scholarship_id) AS school_ids,
    (SELECT GROUP_CONCAT(p.program_name ORDER BY p.program_name SEPARATOR ', ')
       FROM scholarship_programs sp JOIN programs p ON p.program_id = sp.program_id
      WHERE sp.scholarship_id = s.scholarship_id) AS eligible_programs,
    (SELECT GROUP_CONCAT(sp.program_id ORDER BY sp.program_id SEPARATOR ';')
       FROM scholarship_programs sp WHERE sp.scholarship_id = s.scholarship_id) AS program_ids,
    (SELECT GROUP_CONCAT(i.interest_name ORDER BY i.interest_name SEPARATOR ', ')
       FROM scholarship_interests si JOIN interests i ON i.interest_id = si.interest_id
      WHERE si.scholarship_id = s.scholarship_id) AS tags
"""

OPEN_ONLY = "(s.deadline IS NULL OR s.deadline >= CURDATE())"

# Criteria for a set of listings, kept apart by purpose (Eligibility / Selection / Renewal).
CRITERIA_FOR_LISTINGS = """
SELECT scholarship_id, criterion_type, description, min_gpa
  FROM award_criteria
 WHERE scholarship_id IN ({placeholders})
 ORDER BY scholarship_id, FIELD(criterion_type, 'Eligibility', 'Selection', 'Renewal'), sort_order, criterion_id"""

# ---------------------------------------------------------------------------
# Public catalog: "What funding fits me?"
# Each filter is an EXISTS test, so a listing linked to several years, schools,
# or programs still appears exactly once.
# ---------------------------------------------------------------------------
# Verified details (what it pays for, application status, how to apply) live in listing_details,
# one row per real listing. LEFT JOIN keeps listings that have no details row (samples, older imports).
DETAIL_COLUMNS = """,
    d.source_key, d.opportunity_type, d.funding_use, d.pays_for_category, d.helps_with_tuition, d.amount_terms,
    d.eligible_levels_source, d.eligibility_text, d.masters_eligibility, d.personal_aid, d.application_route,
    d.cycle, d.cycle_status, d.opens_on, d.cycle_notes, d.supporting_urls, d.checked_on,
    d.shown_to_students, d.review_note"""
DETAILS_JOIN = " LEFT JOIN listing_details d ON d.scholarship_id = s.scholarship_id"
CATALOG_BASE = "SELECT " + LISTING_COLUMNS + DETAIL_COLUMNS + " FROM scholarships s" + DETAILS_JOIN + " WHERE 1 = 1"
CATALOG_LEVEL_FILTER = (" AND EXISTS (SELECT 1 FROM scholarship_levels sl"
                        " WHERE sl.scholarship_id = s.scholarship_id AND sl.level_code IN ({placeholders}))")
# No eligible-school rows means the award is university-wide, so it matches every school.
CATALOG_SCHOOL_FILTER = """
   AND (NOT EXISTS (SELECT 1 FROM scholarship_schools ss WHERE ss.scholarship_id = s.scholarship_id)
        OR EXISTS (SELECT 1 FROM scholarship_schools ss
                    WHERE ss.scholarship_id = s.scholarship_id AND ss.school_id = %s))"""
# No eligible-program rows means any program (inside the eligible schools).
CATALOG_PROGRAM_FILTER = """
   AND (NOT EXISTS (SELECT 1 FROM scholarship_programs sp WHERE sp.scholarship_id = s.scholarship_id)
        OR EXISTS (SELECT 1 FROM scholarship_programs sp
                    WHERE sp.scholarship_id = s.scholarship_id AND sp.program_id = %s))"""
CATALOG_STATUS_FILTER = " AND s.student_status IN (%s, 'Both')"
CATALOG_INTEREST_FILTER = (" AND EXISTS (SELECT 1 FROM scholarship_interests si"
                           " JOIN interests i ON i.interest_id = si.interest_id"
                           " WHERE si.scholarship_id = s.scholarship_id AND i.interest_name IN ({placeholders}))")
CATALOG_TEXT_FILTER = " AND (s.title LIKE %s OR s.provider LIKE %s OR s.description LIKE %s)"
CATALOG_TYPE_FILTER = " AND s.funding_type IN ({placeholders})"
CATALOG_METHOD_FILTER = " AND s.consideration_method IN ({placeholders})"
# GPA: hide awards whose eligibility GPA minimum is above the student's GPA (no minimum = kept).
CATALOG_GPA_FILTER = (" AND NOT EXISTS (SELECT 1 FROM award_criteria ac WHERE ac.scholarship_id = s.scholarship_id"
                      " AND ac.criterion_type = 'Eligibility' AND ac.min_gpa > %s)")
CATALOG_DUE_WITHIN_FILTER = " AND s.deadline BETWEEN CURDATE() AND CURDATE() + INTERVAL %s DAY"
CATALOG_APP_STATUS_FILTER = " AND d.cycle_status IN ({placeholders})"
CATALOG_TUITION_FILTER = " AND d.helps_with_tuition = 'Yes'"
# Funding review: records that are ordinary jobs stay in the database but are left out of student search.
CATALOG_FUNDING_ONLY_FILTER = " AND (d.shown_to_students IS NULL OR d.shown_to_students = 1)"
CATALOG_ORDER = " ORDER BY s.deadline IS NULL, s.deadline, s.title"

LISTING_BY_ID = ("SELECT " + LISTING_COLUMNS + DETAIL_COLUMNS + " FROM scholarships s" + DETAILS_JOIN
                 + " WHERE s.scholarship_id = %s")

FUNDING_TYPES = "SELECT funding_type, description FROM funding_types ORDER BY funding_type"
CLASS_LEVELS = "SELECT level_code, level_label, level_group FROM class_levels ORDER BY sort_order"
INTERESTS = "SELECT interest_id, interest_name FROM interests ORDER BY interest_name"
SCHOOLS = "SELECT school_id, school_code, school_name FROM schools ORDER BY sort_order, school_name"
PROGRAMS = """
SELECT p.program_id, p.program_code, p.program_name, p.degree_type, p.school_id, sc.school_code, sc.school_name
  FROM programs p JOIN schools sc ON sc.school_id = p.school_id
 ORDER BY sc.sort_order, FIELD(p.degree_type, 'Bachelor', 'Professional', 'Masters', 'PhD'), p.program_name"""

# ---------------------------------------------------------------------------
# Suggestions ("Did we miss a scholarship?")
# ---------------------------------------------------------------------------
SUGGESTION_CREATE = """
INSERT INTO suggestions (scholarship_name, source_url, submitter_role, affiliation, notes, contact_email)
VALUES (%s, %s, %s, %s, %s, %s)"""
SUGGESTION_LIST = """
SELECT g.suggestion_id, g.scholarship_name, g.source_url, g.submitter_role, g.affiliation,
       g.notes, g.contact_email, g.status, g.submitted_at, g.reviewed_at,
       u.display_name AS reviewed_by_name
  FROM suggestions g LEFT JOIN users u ON u.user_id = g.reviewed_by
 ORDER BY FIELD(g.status, 'New', 'Reviewed', 'Closed'), g.submitted_at DESC"""
SUGGESTION_UPDATE_STATUS = """
UPDATE suggestions SET status = %s, reviewed_by = %s, reviewed_at = CURRENT_TIMESTAMP
 WHERE suggestion_id = %s"""
SUGGESTION_DELETE = "DELETE FROM suggestions WHERE suggestion_id = %s"

# ---------------------------------------------------------------------------
# Users and profiles
# ---------------------------------------------------------------------------
USERS_FOR_AUTH = "SELECT username, email, display_name, password_hash, role FROM users"
USER_BY_USERNAME = """
SELECT u.user_id, u.username, u.email, u.display_name, u.role, u.class_year, u.student_status,
       u.school_id, u.program_id, sc.school_name, p.program_name
  FROM users u
  LEFT JOIN schools sc ON sc.school_id = u.school_id
  LEFT JOIN programs p ON p.program_id = u.program_id
 WHERE u.username = %s"""
USER_ROLE = "SELECT role FROM users WHERE user_id = %s"
SET_ACTOR = "SET @pony_actor = %s"  # read by the change-log triggers in sql/insights.sql
USER_CREATE_STUDENT = """
INSERT INTO users (username, email, display_name, password_hash, role, class_year,
                   student_status, school_id, program_id)
VALUES (%s, %s, %s, %s, 'student', %s, %s, %s, %s)"""
USER_UPDATE_PROFILE = """
UPDATE users SET display_name = %s, class_year = %s, student_status = %s, school_id = %s, program_id = %s
 WHERE user_id = %s"""
USER_INTERESTS = """
SELECT i.interest_id, i.interest_name FROM user_interests ui
  JOIN interests i ON i.interest_id = ui.interest_id WHERE ui.user_id = %s ORDER BY i.interest_name"""
USER_INTERESTS_CLEAR = "DELETE FROM user_interests WHERE user_id = %s"
USER_INTEREST_ADD = "INSERT INTO user_interests (user_id, interest_id) VALUES (%s, %s)"

# ---------------------------------------------------------------------------
# CRUD workflow 1: a student's saved scholarships
# (every statement is limited to the signed-in student's own user_id)
# ---------------------------------------------------------------------------
SAVED_CREATE = """
INSERT INTO saved_scholarships (user_id, scholarship_id, status)
VALUES (%s, %s, %s)"""
SAVED_READ = """
SELECT ss.saved_id, ss.status, ss.notes, ss.saved_at, ss.updated_at, """ + LISTING_COLUMNS + """
  FROM saved_scholarships ss
  JOIN scholarships s ON s.scholarship_id = ss.scholarship_id
 WHERE ss.user_id = %s
 ORDER BY s.deadline IS NULL, s.deadline, s.title"""
SAVED_METHOD_FOR_OWNER = """
SELECT s.consideration_method
  FROM saved_scholarships ss JOIN scholarships s ON s.scholarship_id = ss.scholarship_id
 WHERE ss.saved_id = %s AND ss.user_id = %s"""
SAVED_UPDATE = """
UPDATE saved_scholarships SET status = %s, notes = %s
 WHERE saved_id = %s AND user_id = %s"""
SAVED_HISTORY = """
SELECT h.saved_id, h.old_status, h.new_status, h.changed_at
  FROM application_status_history h
  JOIN saved_scholarships ss ON ss.saved_id = h.saved_id
 WHERE ss.user_id = %s
 ORDER BY h.saved_id, h.history_id"""
SAVED_DELETE = "DELETE FROM saved_scholarships WHERE saved_id = %s AND user_id = %s"
SAVED_MARK_APPLYING = """
UPDATE saved_scholarships SET status = 'Applying'
 WHERE user_id = %s AND scholarship_id = %s AND status = 'Saved'"""
SAVED_IDS_FOR_USER = "SELECT scholarship_id, status FROM saved_scholarships WHERE user_id = %s"
# When an admin changes how an award works, statuses that no longer fit go back to 'Saved'.
SAVED_NORMALIZE_FOR_LISTING = """
UPDATE saved_scholarships SET status = 'Saved'
 WHERE scholarship_id = %s AND status NOT IN ({placeholders})"""

# ---------------------------------------------------------------------------
# Recommended for you (SQL matching on the student's profile, no probabilities)
#  1. keep open listings for the student's class year (graduate levels also
#     match "Graduate (any program)"), school, program, and incoming/continuing
#  2. rank program matches first, then school matches, then university-wide,
#     then by shared interests, then soonest deadline
# ---------------------------------------------------------------------------
RECOMMENDED = """
SELECT """ + LISTING_COLUMNS + """,
       (u.program_id IS NOT NULL AND EXISTS (SELECT 1 FROM scholarship_programs sp
            WHERE sp.scholarship_id = s.scholarship_id AND sp.program_id = u.program_id)) AS program_match,
       (u.school_id IS NOT NULL AND EXISTS (SELECT 1 FROM scholarship_schools ss
            WHERE ss.scholarship_id = s.scholarship_id AND ss.school_id = u.school_id)) AS school_match,
       (SELECT COUNT(*) FROM scholarship_interests si JOIN user_interests ui
            ON ui.interest_id = si.interest_id AND ui.user_id = u.user_id
         WHERE si.scholarship_id = s.scholarship_id) AS interest_matches
  FROM users u
  JOIN scholarships s
    ON EXISTS (SELECT 1 FROM scholarship_levels sl
                WHERE sl.scholarship_id = s.scholarship_id
                  AND (sl.level_code = u.class_year
                       OR (u.class_year IN ('Masters', 'Professional', 'PhD') AND sl.level_code = 'Graduate')
                       OR (u.class_year = 'Graduate' AND sl.level_code IN ('Masters', 'Professional', 'PhD'))))
 WHERE u.user_id = %(user_id)s
   AND (s.deadline IS NULL OR s.deadline >= CURDATE())
   AND (u.student_status IS NULL OR s.student_status IN (u.student_status, 'Both'))
   AND (u.school_id IS NULL
        OR NOT EXISTS (SELECT 1 FROM scholarship_schools ss WHERE ss.scholarship_id = s.scholarship_id)
        OR EXISTS (SELECT 1 FROM scholarship_schools ss
                    WHERE ss.scholarship_id = s.scholarship_id AND ss.school_id = u.school_id))
   AND (u.program_id IS NULL
        OR NOT EXISTS (SELECT 1 FROM scholarship_programs sp WHERE sp.scholarship_id = s.scholarship_id)
        OR EXISTS (SELECT 1 FROM scholarship_programs sp
                    WHERE sp.scholarship_id = s.scholarship_id AND sp.program_id = u.program_id))
 ORDER BY program_match DESC, school_match DESC, interest_matches DESC,
          s.deadline IS NULL, s.deadline ASC, s.scholarship_id ASC
 LIMIT %(limit)s"""

# ---------------------------------------------------------------------------
# CRUD workflow 2: admins manage scholarship listings
# ---------------------------------------------------------------------------
LISTING_CREATE = """
INSERT INTO scholarships (title, provider, funding_type, description, award_amount, deadline,
                          student_status, consideration_method, admission_trigger, nominator,
                          info_url, application_url, eligibility_status, admin_school_id,
                          is_sample, created_by)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
LISTING_LEVEL_ADD = "INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (%s, %s)"
LISTING_SCHOOL_ADD = "INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) VALUES (%s, %s)"
LISTING_PROGRAM_ADD = "INSERT INTO scholarship_programs (scholarship_id, program_id) VALUES (%s, %s)"
# A program's school is always an eligible school too.
LISTING_PROGRAM_SCHOOL_ADD = """
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id)
SELECT %s, school_id FROM programs WHERE program_id = %s"""
LISTING_INTEREST_ADD = "INSERT INTO scholarship_interests (scholarship_id, interest_id) VALUES (%s, %s)"
LISTING_CRITERION_ADD = """
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order)
VALUES (%s, %s, %s, %s, %s)"""
LISTING_READ_ALL = """
SELECT """ + LISTING_COLUMNS + """,
       (SELECT COUNT(*) FROM saved_scholarships ss WHERE ss.scholarship_id = s.scholarship_id) AS save_count
  FROM scholarships s
 ORDER BY s.is_sample, s.title"""
LISTING_UPDATE = """
UPDATE scholarships
   SET title = %s, provider = %s, funding_type = %s, description = %s, award_amount = %s, deadline = %s,
       student_status = %s, consideration_method = %s, admission_trigger = %s, nominator = %s,
       info_url = %s, application_url = %s, eligibility_status = %s, admin_school_id = %s, is_sample = %s
 WHERE scholarship_id = %s"""
LISTING_LEVELS_CLEAR = "DELETE FROM scholarship_levels WHERE scholarship_id = %s"
LISTING_SCHOOLS_CLEAR = "DELETE FROM scholarship_schools WHERE scholarship_id = %s"
LISTING_PROGRAMS_CLEAR = "DELETE FROM scholarship_programs WHERE scholarship_id = %s"
LISTING_INTERESTS_CLEAR = "DELETE FROM scholarship_interests WHERE scholarship_id = %s"
LISTING_CRITERIA_CLEAR = "DELETE FROM award_criteria WHERE scholarship_id = %s"
LISTING_SAVE_COUNT = "SELECT COUNT(*) AS n FROM saved_scholarships WHERE scholarship_id = %s"
LISTING_DELETE = "DELETE FROM scholarships WHERE scholarship_id = %s"  # links and saves go by ON DELETE CASCADE

INTEREST_FIND = "SELECT interest_id FROM interests WHERE interest_name = %s"
INTEREST_CREATE = "INSERT INTO interests (interest_name) VALUES (%s)"
LISTING_FIND_DUPLICATE = "SELECT scholarship_id, is_sample FROM scholarships WHERE title = %s AND provider = %s"

# Listings an admin should check: a missing detail is flagged instead of guessed.
NEEDS_REVIEW = """
SELECT * FROM (
  SELECT s.scholarship_id, s.title, s.provider, s.is_sample, s.consideration_method,
         CONCAT_WS('; ',
           CASE WHEN s.consideration_method = 'Unconfirmed'
                THEN 'How students are considered is not confirmed' END,
           CASE WHEN s.consideration_method = 'Separate application' AND s.application_url IS NULL AND s.is_sample = 0
                THEN 'No verified application link' END,
           CASE WHEN s.consideration_method = 'Automatic with admission' AND s.admission_trigger IS NULL
                THEN 'Missing which admission application triggers it' END,
           CASE WHEN s.consideration_method = 'Department nomination' AND s.nominator IS NULL
                THEN 'Missing who nominates' END,
           CASE WHEN s.eligibility_status = 'Needs verification'
                THEN 'Eligibility needs verification' END) AS issues
    FROM scholarships s
) t
 WHERE t.issues <> ''
 ORDER BY t.is_sample, t.title"""

# ---------------------------------------------------------------------------
# Analytics
#  - each listing is counted once (EXISTS, not a join on levels)
#  - unknown deadlines are counted in their own column
# ---------------------------------------------------------------------------
ANALYTICS_BY_TYPE = """
SELECT ft.funding_type,
       SUM(CASE WHEN s.scholarship_id IS NOT NULL AND s.deadline IS NOT NULL THEN 1 ELSE 0 END) AS deadline_known,
       SUM(CASE WHEN s.scholarship_id IS NOT NULL AND s.deadline IS NULL THEN 1 ELSE 0 END) AS deadline_unknown
  FROM funding_types ft
  LEFT JOIN scholarships s
    ON s.funding_type = ft.funding_type
   AND (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}
 GROUP BY ft.funding_type
 ORDER BY ft.funding_type"""
ANALYTICS_LEVEL_CONDITION = ("AND EXISTS (SELECT 1 FROM scholarship_levels sl"
                             " WHERE sl.scholarship_id = s.scholarship_id AND sl.level_code IN ({placeholders}))")
ANALYTICS_BY_METHOD = """
SELECT s.consideration_method, COUNT(*) AS listings
  FROM scholarships s
 WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}
 GROUP BY s.consideration_method
 ORDER BY FIELD(s.consideration_method, 'Separate application', 'Automatic with admission',
                'Department nomination', 'Unconfirmed')"""

# ---------------------------------------------------------------------------
# Spreadsheet import
# ---------------------------------------------------------------------------
SAMPLE_SAVE_COUNT = """
SELECT COUNT(*) AS n FROM saved_scholarships ss
  JOIN scholarships s ON s.scholarship_id = ss.scholarship_id WHERE s.is_sample = 1"""
SAMPLE_LISTING_COUNT = "SELECT COUNT(*) AS n FROM scholarships WHERE is_sample = 1"
SAMPLE_DELETE_ALL = "DELETE FROM scholarships WHERE is_sample = 1"  # cascades to sample saves


def placeholders(n):
    return ", ".join(["%s"] * n)


# Shown on the Admin > Demo SQL page.
DEMO_WORKFLOWS = {
    "Student: My Saved Scholarships": [
        ("Create: save a listing", SAVED_CREATE,
         "(user_id from the signed-in session, scholarship_id, 'Saved')"),
        ("Read: list my saved listings", SAVED_READ, "(user_id from the signed-in session)"),
        ("Update: change status or note", SAVED_UPDATE,
         "('Applying', 'Asked Prof. Lee for a letter', saved_id, user_id from session). "
         "The app first checks the status fits the award's consideration method."),
        ("Delete: remove a saved listing", SAVED_DELETE, "(saved_id, user_id from session)"),
    ],
    "Admin: Manage Scholarships": [
        ("Create: add a listing", LISTING_CREATE,
         "(title, provider, funding_type, description, award_amount, deadline, student_status, "
         "consideration_method, admission_trigger, nominator, info_url, application_url, "
         "eligibility_status, admin_school_id, is_sample, admin user_id), then linked rows for levels, "
         "eligible schools, eligible programs, criteria, and tags"),
        ("Read: list all listings", LISTING_READ_ALL, "(no parameters)"),
        ("Update: edit a listing", LISTING_UPDATE, "(new values ..., scholarship_id), then linked rows are rewritten"),
        ("Delete: remove a listing", LISTING_DELETE,
         "(scholarship_id) - linked rows and student saves are removed by ON DELETE CASCADE"),
    ],
}


# ---------------------------------------------------------------------------
# Insights page (public, no sign-in). Every number is counted in MySQL.
#  - only open awards: the deadline is today or later, or not published yet
#  - {level_condition} is "" (everyone) or INSIGHTS_LEVEL_CONDITION (one group of class years)
#  - only totals are shown: never who saved what
# ---------------------------------------------------------------------------
INSIGHTS_LEVEL_CONDITION = ("AND EXISTS (SELECT 1 FROM scholarship_levels sl"
                            " WHERE sl.scholarship_id = s.scholarship_id AND sl.level_code IN ({placeholders}))")
INSIGHTS_SUMMARY = """
SELECT COUNT(*)                                                            AS open_awards,
       COALESCE(SUM(s.award_amount), 0)                                    AS published_total,
       AVG(s.award_amount)                                                 AS average_amount,
       SUM(s.award_amount IS NULL)                                         AS amount_unknown,
       SUM(s.deadline IS NULL)                                             AS deadline_unknown,
       SUM(s.deadline BETWEEN CURDATE() AND CURDATE() + INTERVAL 60 DAY)   AS due_60_days
  FROM scholarships s
 WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}"""
INSIGHTS_BY_LEVEL = """
SELECT cl.level_label, cl.sort_order,
       COUNT(*)                          AS awards,
       COALESCE(SUM(s.award_amount), 0)  AS funding
  FROM class_levels cl
  JOIN scholarship_levels sl ON sl.level_code = cl.level_code
  JOIN scholarships s        ON s.scholarship_id = sl.scholarship_id
 WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}
 GROUP BY cl.level_label, cl.sort_order
 ORDER BY cl.sort_order"""
INSIGHTS_BY_SCHOOL = """
SELECT sc.school_name                    AS school,
       COUNT(*)                          AS awards,
       COALESCE(SUM(s.award_amount), 0)  AS funding
  FROM scholarships s
  JOIN scholarship_schools ss ON ss.scholarship_id = s.scholarship_id
  JOIN schools sc             ON sc.school_id = ss.school_id
 WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}
 GROUP BY sc.school_name
UNION ALL
SELECT 'Open to all SMU schools', COUNT(*), COALESCE(SUM(s.award_amount), 0)
  FROM scholarships s
 WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
   AND NOT EXISTS (SELECT 1 FROM scholarship_schools ss WHERE ss.scholarship_id = s.scholarship_id)
   {level_condition}
ORDER BY awards DESC"""
INSIGHTS_BY_MONTH = """
SELECT YEAR(s.deadline)                  AS deadline_year,
       MONTH(s.deadline)                 AS deadline_month,
       COUNT(*)                          AS awards,
       COALESCE(SUM(s.award_amount), 0)  AS funding
  FROM scholarships s
 WHERE s.deadline >= CURDATE()
   {level_condition}
 GROUP BY YEAR(s.deadline), MONTH(s.deadline)
 ORDER BY deadline_year, deadline_month"""
INSIGHTS_BY_TYPE = """
SELECT s.funding_type,
       COUNT(*)                          AS awards,
       COALESCE(SUM(s.award_amount), 0)  AS funding
  FROM scholarships s
 WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}
 GROUP BY s.funding_type
 ORDER BY awards DESC"""
INSIGHTS_UPCOMING = """
SELECT s.title, s.provider, s.funding_type, s.consideration_method, s.award_amount, s.deadline,
       DATEDIFF(s.deadline, CURDATE())   AS days_left,
       s.saves
  FROM v_listing_engagement s
 WHERE s.deadline BETWEEN CURDATE() AND CURDATE() + INTERVAL 60 DAY
   {level_condition}
 ORDER BY s.deadline, s.title
 LIMIT 10"""
INSIGHTS_MOST_SAVED = """
SELECT s.title, s.funding_type, s.award_amount, s.deadline, s.saves, s.applying, s.applied
  FROM v_listing_engagement s
 WHERE s.saves > 0
   AND (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}
 ORDER BY s.saves DESC, s.title
 LIMIT 10"""
INSIGHTS_FUNNEL = """
SELECT COALESCE(SUM(s.saves), 0)                  AS on_a_list,
       COALESCE(SUM(s.applying + s.applied), 0)   AS started,
       COALESCE(SUM(s.applied), 0)                AS applied
  FROM v_listing_engagement s
 WHERE s.consideration_method = 'Separate application'
   {level_condition}"""
INSIGHTS_MODEL_POINTS = """
SELECT s.scholarship_id, s.title, s.funding_type, s.award_amount, s.deadline,
       DATEDIFF(s.deadline, CURDATE())   AS days_left,
       s.saves
  FROM v_listing_engagement s
 WHERE s.award_amount IS NOT NULL
   AND s.deadline >= CURDATE()
   {level_condition}
 ORDER BY s.deadline"""

# ---------------------------------------------------------------------------
# Change log (filled by the triggers in sql/insights.sql), admin only
# ---------------------------------------------------------------------------
CHANGE_LOG = """
SELECT c.changed_at, c.action, c.scholarship_id, c.title, c.details,
       COALESCE(u.display_name, 'Setup or import script') AS changed_by
  FROM listing_changes c
  LEFT JOIN users u ON u.user_id = c.changed_by
 ORDER BY c.change_id DESC
 LIMIT %s"""

# More Insights: coverage, amounts, process, source, programs, deadlines, completeness
INSIGHTS_COVERAGE = """
SELECT (SELECT COUNT(DISTINCT ss.school_id) FROM scholarship_schools ss
          JOIN scholarships s ON s.scholarship_id = ss.scholarship_id
         WHERE (s.deadline IS NULL OR s.deadline >= CURDATE()) {level_condition})       AS schools_named,
       (SELECT COUNT(DISTINCT sp.program_id) FROM scholarship_programs sp
          JOIN scholarships s ON s.scholarship_id = sp.scholarship_id
         WHERE (s.deadline IS NULL OR s.deadline >= CURDATE()) {level_condition})       AS programs_named,
       (SELECT COUNT(*) FROM scholarships s
         WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
           AND EXISTS (SELECT 1 FROM scholarship_levels x WHERE x.scholarship_id = s.scholarship_id
                          AND x.level_code IN ('Freshman','Sophomore','Junior','Senior'))
           {level_condition})                                                           AS for_undergrads,
       (SELECT COUNT(*) FROM scholarships s
         WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
           AND EXISTS (SELECT 1 FROM scholarship_levels x WHERE x.scholarship_id = s.scholarship_id
                          AND x.level_code IN ('Graduate','Masters','Professional','PhD'))
           {level_condition})                                                           AS for_grads"""
INSIGHTS_AMOUNT_BANDS = """
SELECT CASE WHEN s.award_amount IS NULL   THEN 'Not published'
            WHEN s.award_amount < 1000    THEN 'Under $1,000'
            WHEN s.award_amount < 2500    THEN '$1,000 to $2,499'
            WHEN s.award_amount < 5000    THEN '$2,500 to $4,999'
            WHEN s.award_amount < 10000   THEN '$5,000 to $9,999'
            ELSE '$10,000 or more' END                                  AS band,
       MIN(COALESCE(s.award_amount, 999999999))                         AS sort_key,
       COUNT(*)                                                         AS awards
  FROM scholarships s
 WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}
 GROUP BY band
 ORDER BY sort_key"""
INSIGHTS_BY_METHOD = """
SELECT s.consideration_method, COUNT(*) AS awards, COALESCE(SUM(s.award_amount), 0) AS funding
  FROM scholarships s
 WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}
 GROUP BY s.consideration_method
 ORDER BY awards DESC"""
INSIGHTS_BY_SOURCE = """
SELECT CASE WHEN s.admin_school_id IS NOT NULL THEN 'Run by an SMU school' ELSE 'Outside or university-wide provider' END
                                     AS source,
       COUNT(*)                      AS awards,
       COALESCE(SUM(s.award_amount), 0) AS funding
  FROM scholarships s
 WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}
 GROUP BY source
 ORDER BY awards DESC"""
INSIGHTS_BY_PROGRAM = """
SELECT p.program_name, sc.school_code, COUNT(*) AS awards
  FROM scholarship_programs sp
  JOIN programs p      ON p.program_id = sp.program_id
  JOIN schools sc      ON sc.school_id = p.school_id
  JOIN scholarships s  ON s.scholarship_id = sp.scholarship_id
 WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}
 GROUP BY p.program_name, sc.school_code
 ORDER BY awards DESC, p.program_name
 LIMIT 12"""
INSIGHTS_DEADLINE_WINDOW = """
SELECT s.scholarship_id, s.title, s.funding_type, s.consideration_method, s.award_amount, s.deadline,
       DATEDIFF(s.deadline, CURDATE()) AS days_left, s.is_sample
  FROM scholarships s
 WHERE s.deadline BETWEEN CURDATE() AND CURDATE() + INTERVAL %s DAY
   {level_condition}
 ORDER BY s.deadline, s.title"""
INSIGHTS_BY_WEEK = """
SELECT DATE_SUB(s.deadline, INTERVAL WEEKDAY(s.deadline) DAY) AS week_start,
       COUNT(*)                                               AS awards,
       COALESCE(SUM(s.award_amount), 0)                       AS funding
  FROM scholarships s
 WHERE s.deadline >= CURDATE()
   {level_condition}
 GROUP BY week_start
 ORDER BY week_start"""
# The listings behind any chart bar or stat (click to drill down). Same population as every chart above.
INSIGHTS_LISTINGS = """
SELECT s.scholarship_id, s.title, s.provider, s.funding_type, s.consideration_method, s.award_amount, s.deadline,
       s.admin_school_id, s.eligibility_status, s.info_url, s.is_sample,
       DATEDIFF(s.deadline, CURDATE()) AS days_left,
       (SELECT GROUP_CONCAT(sc.school_name ORDER BY sc.school_name SEPARATOR '|')
          FROM scholarship_schools ss JOIN schools sc ON sc.school_id = ss.school_id
         WHERE ss.scholarship_id = s.scholarship_id)                                  AS schools,
       (SELECT GROUP_CONCAT(lv.level_label ORDER BY lv.sort_order SEPARATOR '|')
          FROM scholarship_levels l2 JOIN class_levels lv ON lv.level_code = l2.level_code
         WHERE l2.scholarship_id = s.scholarship_id)                                  AS levels,
       (SELECT GROUP_CONCAT(l3.level_code SEPARATOR '|')
          FROM scholarship_levels l3 WHERE l3.scholarship_id = s.scholarship_id)      AS level_codes,
       (SELECT GROUP_CONCAT(CONCAT(p.program_name, ' (', sc2.school_code, ')') SEPARATOR '|')
          FROM scholarship_programs sp JOIN programs p ON p.program_id = sp.program_id
          JOIN schools sc2 ON sc2.school_id = p.school_id
         WHERE sp.scholarship_id = s.scholarship_id)                                  AS programs
  FROM scholarships s
 WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}
 ORDER BY s.title"""
INSIGHTS_COMPLETENESS = """
SELECT COUNT(*)                                                    AS total,
       SUM(s.award_amount IS NULL)                                 AS no_amount,
       SUM(s.deadline IS NULL)                                     AS no_deadline,
       SUM(s.eligibility_status = 'Needs verification')            AS needs_verification,
       SUM(s.consideration_method = 'Unconfirmed')                 AS method_unconfirmed,
       SUM(s.info_url IS NULL OR s.info_url = '')                  AS no_official_link,
       SUM(s.is_sample = 1)                                        AS sample_listings
  FROM scholarships s
 WHERE (s.deadline IS NULL OR s.deadline >= CURDATE())
   {level_condition}"""

# ---------------------------------------------------------------------------
# Verified details (source sheet -> listing_details), used by scripts/import_details.py
# ---------------------------------------------------------------------------
DETAILS_ANY = "SELECT 1 FROM listing_details LIMIT 1"
DETAILS_FIND_LISTING = "SELECT scholarship_id FROM scholarships WHERE title = %s AND provider = %s AND is_sample = 0"
DETAILS_UPSERT = """
INSERT INTO listing_details (scholarship_id, source_key, opportunity_type, funding_use, pays_for_category,
                             helps_with_tuition, amount_terms, eligible_levels_source, eligibility_text,
                             masters_eligibility, personal_aid, application_route, cycle, cycle_status, opens_on,
                             cycle_notes, supporting_urls, checked_on, shown_to_students, review_note)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE source_key = VALUES(source_key), opportunity_type = VALUES(opportunity_type),
       funding_use = VALUES(funding_use), pays_for_category = VALUES(pays_for_category),
       helps_with_tuition = VALUES(helps_with_tuition), amount_terms = VALUES(amount_terms),
       eligible_levels_source = VALUES(eligible_levels_source), eligibility_text = VALUES(eligibility_text),
       masters_eligibility = VALUES(masters_eligibility), personal_aid = VALUES(personal_aid),
       application_route = VALUES(application_route), cycle = VALUES(cycle), cycle_status = VALUES(cycle_status),
       opens_on = VALUES(opens_on), cycle_notes = VALUES(cycle_notes), supporting_urls = VALUES(supporting_urls),
       checked_on = VALUES(checked_on), shown_to_students = VALUES(shown_to_students),
       review_note = VALUES(review_note)"""
DETAILS_DELETE_KEY_ELSEWHERE = "DELETE FROM listing_details WHERE source_key = %s AND scholarship_id <> %s"

