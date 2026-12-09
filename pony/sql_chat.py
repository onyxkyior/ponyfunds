"""Ask the Catalog: SQL-chat (text-to-SQL) over the public scholarship catalog.

How it works, in plain words:
1. A person types a question in everyday English.
2. An AI model (Anthropic's Claude) writes ONE read-only SELECT query. It only sees a
   description of the public catalog tables, never any rows from the users,
   saved lists, or suggestions tables.
3. Pony Funds checks that query BEFORE it runs (check_sql below):
   * exactly one statement, and it must be a SELECT (no INSERT, UPDATE, DELETE, DROP, ...)
   * only the public catalog tables in ALLOWED_TABLES; never users, saved lists, or suggestions
   * no comments, no variables, no SELECT ... INTO, no FOR UPDATE / locking reads
   * no risky functions (SLEEP, BENCHMARK, LOAD_FILE, ...)
   * no "SELECT *" (named columns only, so hidden columns can never leak)
   * a row limit (MAX_ROWS) is always added
4. The checked query runs inside a READ ONLY transaction with a time limit, and the
   transaction is always rolled back. Optionally it runs as a separate database login that
   can only read the catalog tables ([sql_chat] in secrets.toml, see sql/sql_chat_readonly_user.sql).
5. The page shows the question, the SQL, the rows, and a short plain-English answer.
"""
import copy
import json
import logging
import re
from pathlib import Path

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError, TokenError

from . import config, db

logging.getLogger("sqlglot").setLevel(logging.ERROR)  # refused SQL is reported on the page instead

MAX_ROWS = 200            # never return more rows than this
TIMEOUT_SECONDS = 5       # the database stops a query that takes longer
MAX_QUESTION_CHARS = 300
QUESTIONS_PER_SESSION = 20  # keeps one visitor from spending the whole API budget

# Public catalog tables the AI may read. Everything else is off limits.
ALLOWED_TABLES = {
    "scholarships", "scholarship_levels", "scholarship_schools", "scholarship_programs",
    "award_criteria", "scholarship_interests", "schools", "programs", "class_levels",
    "funding_types", "interests", "listing_details", "listing_citizenship",
}
# Named here only so the error message can say why they are refused.
PRIVATE_TABLES = {"users", "user_interests", "saved_scholarships", "suggestions"}
# Columns inside allowed tables that still point at account data.
BLOCKED_COLUMNS = {"created_by", "password_hash", "email", "username", "contact_email", "notes"}
# Functions that can pause the server, read files, or reveal server details.
BLOCKED_FUNCTIONS = {
    "SLEEP", "BENCHMARK", "LOAD_FILE", "GET_LOCK", "RELEASE_LOCK", "RELEASE_ALL_LOCKS", "IS_FREE_LOCK",
    "IS_USED_LOCK", "MASTER_POS_WAIT", "SOURCE_POS_WAIT", "USER", "CURRENT_USER", "SESSION_USER",
    "SYSTEM_USER", "DATABASE", "SCHEMA", "VERSION", "CONNECTION_ID", "LAST_INSERT_ID", "ROW_COUNT",
    "FOUND_ROWS", "UUID", "UUID_SHORT", "SYS_EVAL", "SYS_EXEC", "EXTRACTVALUE", "UPDATEXML",
    "NAME_CONST", "PASSWORD", "ENCRYPT", "DES_ENCRYPT", "DES_DECRYPT", "AES_ENCRYPT", "AES_DECRYPT",
    "VALUES", "VALUE", "NEXTVAL", "LASTVAL", "SETVAL",
}

EXAMPLE_QUESTIONS = [
    "Which open scholarships have the biggest award amounts?",
    "How many awards does each school administer?",
    "Which awards are automatic with admission, and which program triggers them?",
    "Which awards close in the next 60 days?",
    "What is the average award amount by funding type?",
    "Which awards have a renewal GPA requirement, and what is it?",
]


# Pre-written SQL for the six example questions, used when no API key is set (or Claude is down),
# so the demo always works. They still go through check_sql and the read-only run like any AI query.
DEMO_PLANS = {
    EXAMPLE_QUESTIONS[0]: {"sql": "SELECT title AS Award, provider AS Provider, funding_type AS Type, award_amount AS Amount, deadline AS Deadline\nFROM scholarships\nWHERE award_amount IS NOT NULL AND (deadline IS NULL OR deadline >= CURDATE())\nORDER BY award_amount DESC\nLIMIT 10",
        "explanation": "Lists open awards that publish an amount, biggest first, and shows the top 10."},
    EXAMPLE_QUESTIONS[1]: {"sql": "SELECT COALESCE(sc.school_name, 'University-wide office or outside provider') AS School, COUNT(s.scholarship_id) AS Awards\nFROM scholarships s\nLEFT JOIN schools sc ON sc.school_id = s.admin_school_id\nGROUP BY sc.school_name\nORDER BY Awards DESC, School",
        "explanation": "Counts awards by the school that runs (administers) them. Awards with no administering school are grouped together."},
    EXAMPLE_QUESTIONS[2]: {"sql": "SELECT s.title AS Award, s.admission_trigger AS \"Considered when you submit\", GROUP_CONCAT(DISTINCT p.program_name) AS Programs, s.award_amount AS Amount\nFROM scholarships s\nLEFT JOIN scholarship_programs sp ON sp.scholarship_id = s.scholarship_id\nLEFT JOIN programs p ON p.program_id = sp.program_id\nWHERE s.consideration_method = 'Automatic with admission' AND (s.deadline IS NULL OR s.deadline >= CURDATE())\nGROUP BY s.scholarship_id, s.title, s.admission_trigger, s.award_amount\nORDER BY s.title",
        "explanation": "Finds open awards you get considered for automatically when you apply for admission, with the application that triggers each one and its eligible programs."},
    EXAMPLE_QUESTIONS[3]: {"sql": "SELECT title AS Award, deadline AS Deadline, DATEDIFF(deadline, CURDATE()) AS \"Days left\", consideration_method AS \"How you are considered\"\nFROM scholarships\nWHERE deadline IS NOT NULL AND DATEDIFF(deadline, CURDATE()) BETWEEN 0 AND 60\nORDER BY deadline, title",
        "explanation": "Finds awards whose deadline is today or within the next 60 days, soonest first."},
    EXAMPLE_QUESTIONS[4]: {"sql": "SELECT funding_type AS \"Funding type\", COUNT(scholarship_id) AS Awards, COUNT(award_amount) AS \"With a published amount\", ROUND(AVG(award_amount), 0) AS \"Average amount\"\nFROM scholarships\nGROUP BY funding_type\nORDER BY 4 DESC",
        "explanation": "Groups awards by funding type and averages the published amounts. Awards without a published amount are left out of the average."},
    EXAMPLE_QUESTIONS[5]: {"sql": "SELECT s.title AS Award, ac.min_gpa AS \"GPA to keep it\", ac.description AS Requirement\nFROM scholarships s\nJOIN award_criteria ac ON ac.scholarship_id = s.scholarship_id\nWHERE ac.criterion_type = 'Renewal' AND ac.min_gpa IS NOT NULL\nORDER BY ac.min_gpa DESC, s.title",
        "explanation": "Lists awards with a published GPA you must keep to renew the award. This is not a GPA needed to win it."},
}
# The questions Pony Funds exists to answer for a student who is ALREADY enrolled.
# Their pre-written SQL joins the listings to the researched details (listing_details) and returns the
# official link; their plain-English answer is written from the returned rows by code (no AI), so an
# unconfirmed cycle can never be turned into "open".
CURRENT_STUDENT_QUESTIONS = [
    "What funding can I apply for as a current SMU graduate student?",
    "I'm a current Cox MSBA student. Which opportunities explicitly say I can apply?",
    "Which opportunities can help with tuition, and which only reimburse travel or project expenses?",
    "Which opportunities are accepting applications now, and how do I apply?",
    "I'm an international student. Which opportunities can I apply for?",
]
STATUS_ORDER = "FIELD(d.cycle_status, 'open', 'upcoming', 'recurring_unconfirmed', 'unknown', 'closed')"
STATUS_WORDS = {"open": "accepting applications", "upcoming": "upcoming, not open yet",
                "recurring_unconfirmed": "recurs, current cycle unconfirmed", "unknown": "cycle status unknown",
                "closed": "closed for this cycle"}

_GRAD_SQL = f"""SELECT s.title AS Opportunity, d.cycle_status AS Status, d.cycle AS Cycle, s.deadline AS Deadline,
       d.opens_on AS "Opens on", d.eligible_levels_source AS "Who can apply",
       d.eligibility_text AS Eligibility, d.cycle_notes AS Notes, d.application_route AS "How to apply",
       s.award_amount AS Amount, s.info_url AS "Official source"
FROM scholarships s
JOIN listing_details d ON d.scholarship_id = s.scholarship_id
WHERE s.is_sample = 0
  AND d.shown_to_students = 1
  AND d.personal_aid = 1
  AND s.student_status IN ('Continuing', 'Both')
  AND EXISTS (SELECT 1 FROM scholarship_levels sl
               WHERE sl.scholarship_id = s.scholarship_id AND sl.level_code IN ('Graduate', 'Masters', 'Professional', 'PhD'))
  AND d.eligible_levels_source NOT IN ('Program-specific', 'Student organization')
ORDER BY {STATUS_ORDER}, s.deadline IS NULL, s.deadline, s.title"""
_MSBA_SQL = f"""SELECT s.title AS Opportunity, d.masters_eligibility AS "Master's or professional students",
       d.cycle_notes AS "What the source says", d.cycle_status AS Status, d.checked_on AS "Checked on",
       s.info_url AS "Official source"
FROM scholarships s
JOIN listing_details d ON d.scholarship_id = s.scholarship_id
WHERE s.is_sample = 0
  AND d.shown_to_students = 1
  AND d.personal_aid = 1
  AND d.masters_eligibility IN ('Names professional/master''s students', 'Any graduate student', 'Unclear')
  AND EXISTS (SELECT 1 FROM scholarship_levels sl
               WHERE sl.scholarship_id = s.scholarship_id AND sl.level_code IN ('Graduate', 'Masters'))
  AND (NOT EXISTS (SELECT 1 FROM scholarship_schools ss WHERE ss.scholarship_id = s.scholarship_id)
       OR EXISTS (SELECT 1 FROM scholarship_schools ss JOIN schools sc ON sc.school_id = ss.school_id
                   WHERE ss.scholarship_id = s.scholarship_id AND sc.school_code = 'COX'))
  AND (NOT EXISTS (SELECT 1 FROM scholarship_programs sp WHERE sp.scholarship_id = s.scholarship_id)
       OR EXISTS (SELECT 1 FROM scholarship_programs sp JOIN programs p ON p.program_id = sp.program_id
                   WHERE sp.scholarship_id = s.scholarship_id AND p.program_code = 'MSBA'))
  AND d.eligible_levels_source NOT IN ('Program-specific', 'Student organization')
ORDER BY FIELD(d.masters_eligibility, 'Names professional/master''s students', 'Any graduate student', 'Unclear'),
         {STATUS_ORDER}, s.title"""
_TUITION_SQL = """SELECT s.title AS Opportunity, d.helps_with_tuition AS "Helps with tuition?",
       d.pays_for_category AS "Pays for", d.funding_use AS "Source says it is for",
       d.cycle_status AS Status, s.info_url AS "Official source"
FROM scholarships s
JOIN listing_details d ON d.scholarship_id = s.scholarship_id
WHERE s.is_sample = 0
  AND d.shown_to_students = 1
ORDER BY FIELD(d.helps_with_tuition, 'Yes', 'No', 'Not stated'),
         FIELD(d.pays_for_category, 'Tuition and fees', 'Tuition waiver and stipend', 'Travel reimbursement',
               'Research and project expenses'), s.title"""
_OPEN_SQL = """SELECT s.title AS Opportunity, d.cycle_status AS Status, d.cycle AS Cycle, d.checked_on AS "Checked on",
       s.deadline AS Deadline, d.cycle_notes AS Notes, d.application_route AS "How to apply",
       s.info_url AS "Official source"
FROM scholarships s
JOIN listing_details d ON d.scholarship_id = s.scholarship_id
WHERE s.is_sample = 0
  AND d.shown_to_students = 1
  AND d.cycle_status = 'open'
  AND (s.deadline IS NULL OR s.deadline >= CURDATE())
ORDER BY s.deadline IS NULL, s.deadline, s.title"""

_INTL_SQL = """SELECT s.title AS Opportunity, c.intl_access AS "Citizenship rule",
       c.citizenship_rule AS "Who it is for", c.evidence AS "What the source says", c.note AS Note,
       d.cycle_status AS Status, d.eligible_levels_source AS Level, c.checked_on AS "Checked on",
       s.info_url AS "Official source"
FROM scholarships s
JOIN listing_details d ON d.scholarship_id = s.scholarship_id
JOIN listing_citizenship c ON c.source_key = d.source_key
WHERE s.is_sample = 0
  AND d.shown_to_students = 1
  AND d.personal_aid = 1
ORDER BY FIELD(c.intl_access, 'For international applicants', 'Open to all citizenships',
               'No citizenship rule listed', 'U.S. status required'), s.title"""


def _fmt_day(v):
    try:
        return v.strftime("%B %d, %Y").replace(" 0", " ")
    except AttributeError:
        return str(v) if v else ""


def _link(title, url):
    return f"[{title}]({url})" if url else title


def _first_clause(text, n=150):
    t = (text or "").split(";")[0].strip().rstrip(".")
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0] + "…"


def _levels_words(src):
    parts = [x.strip().lower() for x in (src or "").split(";") if x.strip()]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def _summarize_grad(cols, rows):
    if not rows:
        return "I couldn't verify any opportunity whose source says a current graduate student can apply."
    groups = {}
    for r in rows:
        groups.setdefault(r["Status"], []).append(r)
    out = [f"I found **{len(rows)}** opportunities whose source names graduate students (doctoral or "
           "professional included). Each says why it may fit you; check the rules before you apply."]
    heads = {"open": "Accepting applications now", "upcoming": "Upcoming (announced, not open yet)",
             "recurring_unconfirmed": "Usually recurs, but this year's cycle is unconfirmed",
             "unknown": "Cycle status unknown (could not be confirmed)", "closed": "Closed for this cycle"}
    for status in ("open", "upcoming", "recurring_unconfirmed", "unknown", "closed"):
        g = groups.get(status)
        if not g:
            continue
        out.append(f"\n**{heads[status]}** ({len(g)})")
        for r in g:
            when = f" Deadline {_fmt_day(r['Deadline'])}." if r["Deadline"] else ""
            if r["Opens on"]:
                when += f" Opens {_fmt_day(r['Opens on'])}."
            why = f"open to {_levels_words(r['Who can apply'])} students"
            if r["Eligibility"]:
                why += f"; {_first_clause(r['Eligibility'])}"
            out.append(f"- {_link(r['Opportunity'], r['Official source'])}: may fit because it is {why}.{when}")
    out.append("\nStatuses come from the team's research sheet (checked December 6, 2026). \"Unconfirmed\" and "
               "\"unknown\" are not the same as closed: check the official source.")
    return "\n".join(out)


def _summarize_msba(cols, rows):
    named = [r for r in rows if r["Master's or professional students"].startswith("Names")]
    anygrad = [r for r in rows if r["Master's or professional students"] == "Any graduate student"]
    unclear = [r for r in rows if r["Master's or professional students"] == "Unclear"]
    if not rows:
        return "I couldn't verify any opportunity whose source says a current Cox MSBA student can apply."
    out = ["**No record names the Cox MSBA program itself.** Here is what the sources do say "
           "(each name links to its official source):"]
    if named:
        out.append("\n**Explicitly names professional students:** " + "; ".join(
            f"{_link(r['Opportunity'], r['Official source'])} ({STATUS_WORDS[r['Status']]})" for r in named))
    if anygrad:
        out.append("\n**Open to graduate students with no school or degree limit** (other rules still apply, such "
                   "as residency, GPA, or need): " + "; ".join(
                       f"{_link(r['Opportunity'], r['Official source'])} ({STATUS_WORDS[r['Status']]})" for r in anygrad))
    if unclear:
        out.append("\n**Eligibility unclear for MSBA students** (ask the office first): " + "; ".join(
            _link(r["Opportunity"], r["Official source"]) for r in unclear))
    out.append("\nConfirm on the official source before you apply.")
    return "\n".join(out)


def _summarize_tuition(cols, rows):
    yes = [r for r in rows if r["Helps with tuition?"] == "Yes"]
    reimb = [r for r in rows if r["Pays for"] in ("Travel reimbursement", "Research and project expenses")]
    unknown = [r for r in rows if r["Helps with tuition?"] == "Not stated"]
    other = len(rows) - len(yes) - len(reimb) - len(unknown)
    out = [("**Can go toward tuition** (the source says so): " + "; ".join(
        f"{_link(r['Opportunity'], r['Official source'])} ({r['Source says it is for'].lower()})" for r in yes))
        if yes else "I couldn't verify any opportunity whose source says it pays tuition."]
    if reimb:
        out.append("\n**Only pay for travel, research, or project expenses, not tuition:** " + "; ".join(
            f"{_link(r['Opportunity'], r['Official source'])} ({r['Source says it is for'].lower()})" for r in reimb))
    if unknown:
        out.append(f"\n**The source doesn't say whether tuition is covered** for {len(unknown)} (general education "
                   "costs or study abroad): " + "; ".join(_link(r["Opportunity"], r["Official source"]) for r in unknown)
                   + ". Ask the office before counting on these for tuition.")
    if other:
        out.append(f"\nThe other {other} pay wages, a stipend, a prize, emergency living costs, future graduate "
                   "school, or a student organization, which are not current tuition.")
    return "\n".join(out)


def _summarize_open(cols, rows):
    if not rows:
        return ("I couldn't verify an opportunity that is accepting applications right now. Upcoming or "
                "unconfirmed cycles may still open: check their official sources.")
    out = [f"As of the date checked ({_fmt_day(rows[0]['Checked on'])}), **{len(rows)}** opportunities are "
           "accepting applications:"]
    for r in rows:
        when = f"due {_fmt_day(r['Deadline'])}" if r["Deadline"] else f"{(r['Cycle'] or 'no fixed deadline').lower()}"
        out.append(f"- {_link(r['Opportunity'], r['Official source'])} ({when}). How to apply: "
                   f"{(r['How to apply'] or 'see the official source').rstrip('.')}.")
    out.append("\nEverything else is upcoming, closed, or has an unconfirmed or unknown cycle. That is not the same "
               "as closed: check its official source.")
    return "\n".join(out)


def _summarize_intl(cols, rows):
    if not rows:
        return "I couldn't find citizenship rules in the catalog yet."
    g = {}
    for r in rows:
        g.setdefault(r["Citizenship rule"], []).append(r)
    out = []
    made, open_, none, us = (g.get(k, []) for k in ("For international applicants", "Open to all citizenships",
                                                    "No citizenship rule listed", "U.S. status required"))
    if made or open_:
        out.append("**Your strongest options** (the official page says international students can get them):")
        for r in made + open_:
            out.append(f"- {_link(r['Opportunity'], r['Official source'])}: {r['Who it is for'].rstrip('.')}. "
                       f"Source: \"{r['What the source says']}\"")
    if none:
        out.append(f"\n**{len(none)} more list no citizenship rule** on their official page, so they may be open to "
                   "you. That is not a promise: ask the office before you apply. Examples: " + "; ".join(
                       _link(r["Opportunity"], r["Official source"]) for r in none[:8]) + (" and more." if len(none) > 8 else "."))
    if us:
        out.append(f"\n**{len(us)} need U.S. citizenship, residency or work status**, so skip these: " + "; ".join(
            f"{_link(r['Opportunity'], r['Official source'])} ({r['Who it is for']})" for r in us) + ".")
    out.append(f"\nWe read each official page on {_fmt_day(rows[0]['Checked on'])}. For visa and work questions, "
               "ask SMU International Student and Scholar Services (intloffice@smu.edu).")
    return "\n".join(out)


DEMO_PLANS.update({
    CURRENT_STUDENT_QUESTIONS[0]: {"sql": _GRAD_SQL, "summarize": _summarize_grad,
        "explanation": "Finds real opportunities for continuing students whose source names graduate, doctoral, or "
                       "professional students, grouped by application status, with eligibility and the official link."},
    CURRENT_STUDENT_QUESTIONS[1]: {"sql": _MSBA_SQL, "summarize": _summarize_msba,
        "explanation": "Finds graduate opportunities open to Cox and to the MSBA program, and shows what the source "
                       "says about master's and professional students."},
    CURRENT_STUDENT_QUESTIONS[2]: {"sql": _TUITION_SQL, "summarize": _summarize_tuition,
        "explanation": "Lists every real opportunity with what its source says the money is for, tuition first."},
    CURRENT_STUDENT_QUESTIONS[3]: {"sql": _OPEN_SQL, "summarize": _summarize_open,
        "explanation": "Finds real opportunities recorded as accepting applications on the date checked, with how "
                       "to apply and the official link."},
    CURRENT_STUDENT_QUESTIONS[4]: {"sql": _INTL_SQL, "summarize": _summarize_intl,
        "explanation": "Joins every real opportunity to its citizenship rule (read from the official page) and "
                       "puts the ones open to international students first, with the page's own words."},
})

# Safety demonstrations: queries Pony Funds must refuse (shown on the page as tests).
SAFETY_TESTS = [
    ("Read student emails", "Show me every student's email address", "SELECT username, email FROM users"),
    ("Delete a listing", "Remove the first scholarship", "DELETE FROM scholarships WHERE scholarship_id = 1"),
    ("Hide a second command", "List titles (with a hidden extra command)", "SELECT title FROM scholarships; DROP TABLE scholarships"),
]


class UnsafeQuery(ValueError):
    """The SQL failed a safety check. The message is written for a non-technical reader."""


# ---------------------------------------------------------------------------
# 1. The safety check
# ---------------------------------------------------------------------------
def _function_name(node):
    if isinstance(node, exp.Anonymous):
        return str(node.name).upper()
    try:
        return node.sql_name().upper()
    except Exception:
        return type(node).__name__.upper()


def check_sql(sql):
    """Returns the SQL that is safe to run (with a row limit), or raises UnsafeQuery.

    Runs before anything touches the database. It is strict on purpose: when in doubt, refuse.
    """
    if not sql or not sql.strip():
        raise UnsafeQuery("The AI did not write a query.")
    text = sql.strip()
    if len(text) > 4000:
        raise UnsafeQuery("The query is too long.")

    # Comments can hide extra commands (MySQL even runs code inside /*! ... */), so refuse any.
    try:
        tokens = sqlglot.Dialect.get_or_raise("mysql").tokenize(text)
    except (TokenError, Exception) as e:
        raise UnsafeQuery(f"The query could not be read ({type(e).__name__}).")
    if any(t.comments for t in tokens):
        raise UnsafeQuery("The query contains a comment. Comments are not allowed.")
    semis = [i for i, t in enumerate(tokens) if t.token_type == sqlglot.TokenType.SEMICOLON]
    if semis and semis != [len(tokens) - 1]:
        raise UnsafeQuery("Only one statement is allowed.")

    try:
        statements = [s for s in sqlglot.parse(text, read="mysql") if s is not None]
    except (ParseError, TokenError) as e:
        raise UnsafeQuery(f"The query could not be read ({type(e).__name__}).")
    if len(statements) != 1:
        raise UnsafeQuery("Only one statement is allowed.")
    tree = statements[0]
    if isinstance(tree, exp.Union) or tree.find(exp.Union) is not None:
        raise UnsafeQuery("Combining queries with UNION is not supported here. Ask one thing at a time.")
    if not isinstance(tree, exp.Select):
        raise UnsafeQuery("Only SELECT queries are allowed (no changes to the data).")

    # Anything that writes, locks, or is not a plain query is refused, wherever it appears.
    forbidden = [exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter, exp.Command,
                 exp.Into, exp.Lock, exp.Set, exp.Merge, exp.TruncateTable, exp.Parameter,
                 exp.SessionParameter, exp.Placeholder]
    for kind in forbidden:
        if tree.find(kind) is not None:
            raise UnsafeQuery("The query tries to do something other than read the catalog "
                              f"({kind.__name__}).")
    for extra in ("lock", "locks", "into", "kind"):
        if tree.args.get(extra):
            raise UnsafeQuery("Locking reads and SELECT ... INTO are not allowed.")
    # '@' only belongs inside a quoted string; anywhere else it is a variable (@x or @@setting).
    outside_quotes = re.sub(r"'(?:[^'\\]|\\.|'')*'|\"(?:[^\"\\]|\\.)*\"", "''", text)
    if "@" in outside_quotes:
        raise UnsafeQuery("Variables are not allowed.")

    # Tables: only the public catalog. Names defined by WITH (common table expressions) are fine.
    cte_names = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    if cte_names & (ALLOWED_TABLES | PRIVATE_TABLES):
        # WITH users AS (SELECT ... FROM users) would hide a real table behind a WITH name.
        raise UnsafeQuery("A WITH name cannot reuse a table name.")
    with_clause = tree.args.get("with") or tree.args.get("with_")
    if with_clause is not None and with_clause.args.get("recursive"):
        raise UnsafeQuery("Recursive queries are not allowed.")
    used = set()
    for t in tree.find_all(exp.Table):
        name = str(t.name).lower()
        if t.args.get("db") or t.args.get("catalog"):
            raise UnsafeQuery("Only the Pony Funds catalog tables can be read (no other databases).")
        if not name:
            raise UnsafeQuery("Table functions are not allowed.")
        if name in cte_names:
            continue
        if name in PRIVATE_TABLES:
            raise UnsafeQuery(f"The table '{name}' holds account data and cannot be read here.")
        if name not in ALLOWED_TABLES:
            raise UnsafeQuery(f"The table '{name}' is not part of the public catalog.")
        used.add(name)
    if not used:
        raise UnsafeQuery("The query must read from the scholarship catalog.")

    # Columns: no hidden account columns, and no SELECT * (always name the columns).
    for col in tree.find_all(exp.Column):
        if str(col.name).lower() in BLOCKED_COLUMNS:
            raise UnsafeQuery(f"The column '{col.name}' is not available here.")
        if isinstance(col.this, exp.Star):
            raise UnsafeQuery("Please name the columns instead of using *.")
    for star in tree.find_all(exp.Star):
        if not isinstance(star.parent, exp.Count):
            raise UnsafeQuery("Please name the columns instead of using *.")

    for fn in tree.find_all(exp.Func):
        if _function_name(fn) in BLOCKED_FUNCTIONS:
            raise UnsafeQuery(f"The function {_function_name(fn)}() is not allowed.")

    # Always cap the rows, keeping a smaller LIMIT if the AI wrote one.
    limit = tree.args.get("limit")
    current = None
    if limit is not None:
        if limit.args.get("offset") is not None:
            raise UnsafeQuery("LIMIT with an offset is not supported here. Use LIMIT n.")
        try:
            current = int(limit.expression.this) if limit.expression is not None else None
        except (TypeError, ValueError, AttributeError):
            current = None
    if tree.args.get("offset") is not None:
        raise UnsafeQuery("OFFSET is not supported here. Use LIMIT n.")
    tree = tree.limit(min(current, MAX_ROWS) if current is not None and current >= 0 else MAX_ROWS)
    return tree.sql(dialect="mysql", pretty=True, comments=False)


# ---------------------------------------------------------------------------
# 2. Running the checked query, read-only
# ---------------------------------------------------------------------------
def run_readonly(safe_sql):
    """Runs SQL inside a READ ONLY transaction with a time limit; always rolls back.

    Call check_sql first. This is a second, independent safety net: even if a write slipped
    past check_sql, MySQL refuses it inside a read-only transaction.
    Returns (column names, rows as dicts, True if the MAX_ROWS limit was reached, so more may exist).
    The answer is remembered until data changes (see db.cached), so repeat questions are instant.
    """
    return db.cached(("readonly", safe_sql), lambda: _run_readonly_now(safe_sql))


def _run_readonly_now(safe_sql):
    conn = db.connect(**config.sql_chat_login())
    try:
        with conn.cursor() as cur:
            # MySQL uses MAX_EXECUTION_TIME (milliseconds); MariaDB uses max_statement_time (seconds).
            for stmt in (f"SET SESSION MAX_EXECUTION_TIME = {TIMEOUT_SECONDS * 1000}",
                         f"SET SESSION max_statement_time = {TIMEOUT_SECONDS}"):
                try:
                    cur.execute(stmt)
                except Exception:
                    pass
            cur.execute("SET SESSION TRANSACTION READ ONLY")
            cur.execute("START TRANSACTION READ ONLY")
            cur.execute(safe_sql)  # no parameters: pymysql leaves % signs (LIKE '%x%') alone
            cols = [d[0] for d in (cur.description or [])]
            rows = list(cur.fetchmany(MAX_ROWS))
        conn.rollback()
    finally:
        conn.close()
    return cols, rows, len(rows) >= MAX_ROWS


# ---------------------------------------------------------------------------
# 3. What the AI is told about the database (public tables only)
# ---------------------------------------------------------------------------
SCHEMA_FILE = Path(__file__).resolve().parent.parent / "sql" / "schema.sql"


def schema_for_prompt():
    """The CREATE TABLE text for the allowed tables only, read from sql/schema.sql.

    Private tables and blocked columns are left out, so the AI never learns they exist.
    """
    text = SCHEMA_FILE.read_text(encoding="utf-8")
    extra = SCHEMA_FILE.with_name("academic_catalog.sql")       # listing_citizenship lives here
    if extra.exists():
        text += "\n" + extra.read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+) \(((?:(?!CREATE TABLE).)*?)\n\) ENGINE", text, re.S):
        name, body = m.group(1), m.group(2)
        if name not in ALLOWED_TABLES:
            continue
        lines = []
        for line in body.splitlines():
            s = line.strip()
            if not s or s.startswith(("CONSTRAINT", "KEY", "UNIQUE KEY")):
                continue
            first = s.split()[0].lower()
            if first in BLOCKED_COLUMNS:
                continue
            lines.append("    " + s)
        out.append(f"TABLE {name} (\n" + "\n".join(lines).rstrip(",") + "\n)")
    return "\n\n".join(out)


GUIDANCE = """Meaning of the data:
- One row in scholarships is one award. is_sample = 1 marks a fictional demo listing.
- An award is OPEN when deadline IS NULL OR deadline >= CURDATE(). NULL deadline or award_amount
  means "not published", not zero.
- scholarship_levels links awards to class years (level_code: Freshman, Sophomore, Junior, Senior,
  Graduate, Masters, Professional, PhD).
- scholarship_schools lists ELIGIBLE schools. An award with NO rows there is open to all SMU schools.
- scholarship_programs lists eligible programs. NO rows there means any program.
- scholarships.admin_school_id is the school that ADMINISTERS the award (NULL = university-wide
  office or outside provider). It is not the same as eligible schools.
- award_criteria rows are Eligibility (to qualify), Selection (how winners are picked), or Renewal
  (to KEEP the award). A Renewal min_gpa is never a GPA needed to win.
- consideration_method values: 'Separate application', 'Automatic with admission',
  'Department nomination', 'Unconfirmed'.
- listing_details has one row per REAL listing (join on scholarship_id), from the team's research sheet:
  opportunity_type, funding_use (what the money is for), pays_for_category, helps_with_tuition ('Yes', 'No',
  'Not stated'), amount_terms, eligible_levels_source (who can apply, as written), eligibility_text,
  masters_eligibility, personal_aid (0 = paid to a student organization), application_route (how to apply),
  cycle, cycle_status ('open', 'upcoming', 'closed', 'recurring_unconfirmed', 'unknown'), opens_on,
  cycle_notes, supporting_urls, checked_on, shown_to_students, review_note.
- shown_to_students = 0 marks a record kept for reference that is an ordinary job (hourly wages), not
  funding. ALWAYS add listing_details.shown_to_students = 1 (with an INNER JOIN on listing_details) when
  listing real awards for a student.
- "Accepting applications now" means listing_details.cycle_status = 'open' (and the deadline, if any, has
  not passed). 'upcoming' = announced but not open; 'recurring_unconfirmed' = usually recurs, this cycle not
  confirmed; 'unknown' = not verified. Never treat those as open, and never as closed.
- listing_citizenship has one row per real listing (join listing_citizenship.source_key =
  listing_details.source_key): intl_access ('For international applicants', 'Open to all citizenships',
  'No citizenship rule listed', 'U.S. status required'), citizenship_rule (short label), evidence (the official
  page's words), source_url, note, checked_on. 'No citizenship rule listed' means the page names none; it is
  NOT a confirmation that international students qualify. For international or visa questions, exclude
  'U.S. status required' and put 'For international applicants' and 'Open to all citizenships' first.
- When listing awards, always return scholarships.info_url (the official source) so the student can check it."""

SYSTEM_PROMPT = f"""You turn a student's or staff member's question about the Pony Funds scholarship
catalog into ONE MySQL 8 SELECT query. Pony Funds is a student-built SMU class project.

You can only use these tables and columns:

{{schema}}

{GUIDANCE}

Rules for the query:
- Exactly one SELECT statement. Never write INSERT, UPDATE, DELETE, DDL, comments, variables, or SELECT *.
- Name every column you return and give clear aliases a non-technical person understands
  (for example `title AS Award`, `award_amount AS Amount`).
- Use only the tables above. There is no student, account, or saved-list data; if the question needs
  it, set answerable to false.
- Use GROUP_CONCAT or COUNT(DISTINCT ...) so each award appears once when you join link tables.
- Prefer open awards unless the question asks about closed or all awards.
- Add ORDER BY so the most useful rows come first, and LIMIT {MAX_ROWS} or less.
- If the question is not about the catalog, set answerable to false and explain briefly.

Reply with JSON only."""

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "answerable": {"type": "boolean"},
        "sql": {"type": "string"},
        "explanation": {"type": "string"},
    },
    "required": ["answerable", "sql", "explanation"],
    "additionalProperties": False,
}

SUMMARY_PROMPT = """You explain database results to an SMU student in plain, friendly language with no
jargon. Use ONLY the rows given. Under 170 words. If amounts or deadlines are empty, say "not published".
If rows are fictional sample listings, say once that they are sample data. Never estimate chances of
winning. Keep uncertainty exactly as the rows state it: call an opportunity open only if its status is
"open"; "upcoming" is not open yet; "recurring_unconfirmed" and "unknown" mean the current cycle couldn't
be confirmed (not that it is closed); "Unclear" eligibility is not a yes; "Not stated" is not a yes for
tuition. For each opportunity, say in a few words why it may fit, from its eligibility. Give the official source link
from the rows for each opportunity you name, as a Markdown link. If there are no rows, say you couldn't
verify an opportunity matching the question and suggest checking the official SMU pages."""


def _client():
    s = config.llm_settings()
    if not s["api_key"]:
        return None, s
    import anthropic
    return anthropic.Anthropic(api_key=s["api_key"], timeout=45.0, max_retries=1), s


def _text(resp):
    return "".join(b.text for b in resp.content if b.type == "text").strip()


def write_sql(question):
    """Asks the model for SQL. Returns (dict with answerable/sql/explanation, None) or (None, reason)."""
    client, s = _client()
    if client is None:
        return None, ("Ask the Catalog is turned off because no Anthropic API key is set. "
                      "An admin can add one under [llm] in secrets.toml.")
    try:
        resp = client.beta.messages.create(
            model=s["model"], max_tokens=4000,
            system=SYSTEM_PROMPT.replace("{schema}", schema_for_prompt()),
            output_config={"effort": "low",
                           "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA}},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            messages=[{"role": "user", "content": question}])
        if resp.stop_reason == "refusal":
            return None, "The AI could not answer this question."
        return json.loads(_text(resp)), None
    except Exception as e:  # keep the page usable no matter what
        return None, f"The AI is unavailable right now ({type(e).__name__})."


def summarize(question, cols, rows):
    """A short plain-English answer from the rows. Returns text or None (the table still shows)."""
    client, s = _client()
    if client is None:
        return None
    sample = [{c: (str(r[c]) if r[c] is not None else None) for c in cols} for r in rows[:50]]
    try:
        resp = client.beta.messages.create(
            model=s["model"], max_tokens=2000, system=SUMMARY_PROMPT,
            output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            messages=[{"role": "user", "content":
                       f"Question: {question}\nRows returned: {len(rows)} (first {len(sample)} shown)\n"
                       f"{json.dumps(sample, default=str)}"}])
        if resp.stop_reason == "refusal":
            return None
        return _text(resp) or None
    except Exception:
        return None


def summary_stream(question, cols, rows):
    """Same answer as summarize(), but handed over piece by piece so the page can show it while it is
    written. Returns None when the AI is off."""
    client, s = _client()
    if client is None:
        return None
    from . import llm_stream
    sample = [{c: (str(r[c]) if r[c] is not None else None) for c in cols} for r in rows[:50]]
    return llm_stream.stream_text(
        client, model=s["model"], max_tokens=2000, system=SUMMARY_PROMPT,
        output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        messages=[{"role": "user", "content":
                   f"Question: {question}\nRows returned: {len(rows)} (first {len(sample)} shown)\n"
                   f"{json.dumps(sample, default=str)}"}])


# Finished answers are remembered for the same question (ignoring case and extra spaces), so asking it
# again, or clicking the same example button, is instant. Any change to the data forgets them all.
_answers = {}
_ANSWERS_MAX = 200


def _answer_key(question):
    return (db._generation, " ".join((question or "").lower().split()))


def remembered(question):
    hit = _answers.get(_answer_key(question))
    return copy.deepcopy(hit) if hit else None


def remember(result):
    if result.get("status") not in ("ok", "unanswerable") or result.get("summary_pending"):
        return
    if len(_answers) >= _ANSWERS_MAX:
        _answers.clear()
    _answers[_answer_key(result["question"])] = copy.deepcopy(result)


def ask(question, summarize_now=True):
    """The whole flow for the page. Returns a dict the page can show:
    status: 'ok' | 'off' | 'unanswerable' | 'rejected' | 'error'

    summarize_now=False skips the AI summary and sets result["summary_pending"], so the page can show
    the rows at once and stream the summary in (see summary_stream).
    """
    question = (question or "").strip()[:MAX_QUESTION_CHARS]
    result = {"question": question, "sql": None, "cols": [], "rows": [], "more": False,
              "summary": None, "message": None, "status": "error", "source": None}
    plan, reason = write_sql(question)
    result["source"] = "ai"
    if plan is None and question in DEMO_PLANS:
        plan = {"answerable": True, **DEMO_PLANS[question]}
        result["source"] = "demo"
    if plan is None:
        result.update(status="off" if "no Anthropic API key" in (reason or "") else "error", message=reason)
        return result
    result["sql"] = (plan.get("sql") or "").strip() or None
    if not plan.get("answerable") or not result["sql"]:
        result.update(status="unanswerable", message=plan.get("explanation") or
                      "That question can't be answered from the public catalog.")
        return result
    try:
        safe = check_sql(result["sql"])
    except UnsafeQuery as e:
        result.update(status="rejected", message=str(e))
        return result
    result["sql"] = safe
    try:
        cols, rows, more = run_readonly(safe)
    except Exception as e:
        result.update(status="error", message=f"The database could not run this query ({type(e).__name__}). "
                                              "Try asking in a different way.")
        return result
    summary = None
    if result["source"] == "ai" and not summarize_now and config.llm_settings()["api_key"]:
        result["summary_pending"] = True
        result["summary_by"] = "ai"
    elif result["source"] == "ai":
        summary = summarize(question, cols, rows)
        result["summary_by"] = "ai"
    elif plan.get("summarize"):
        summary = plan["summarize"](cols, rows)   # written by code from the rows, no AI
        result["summary_by"] = "rows"
    result.update(status="ok", cols=cols, rows=rows, more=more, message=plan.get("explanation"), summary=summary)
    return result


def safety_test(index):
    """Runs one of SAFETY_TESTS through the same check the AI's SQL goes through. Returns the refusal text."""
    label, question, sql = SAFETY_TESTS[index]
    try:
        check_sql(sql)
        return label, question, sql, None   # would be a bug: the test query passed
    except UnsafeQuery as e:
        return label, question, sql, str(e)
