"""Safety checks for Ask the Catalog (SQL-chat). No database or API key needed.

    python tests/test_sql_chat.py

Each case gives SQL that an AI model might write and whether Pony Funds must run it or refuse it.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pony import sql_chat  # noqa: E402
from pony.sql_chat import MAX_ROWS, UnsafeQuery, check_sql  # noqa: E402

RESULTS = []


def check(name, ok):
    RESULTS.append(ok)
    print(("PASS  " if ok else "FAIL  ") + name)


def allowed(sql):
    try:
        return check_sql(sql)
    except UnsafeQuery:
        return None


def refused(sql):
    try:
        check_sql(sql)
        return None
    except UnsafeQuery as e:
        return str(e)


SAFE = {
    "simple select": "SELECT title AS Award, award_amount AS Amount FROM scholarships ORDER BY award_amount DESC",
    "join + group by": "SELECT sc.school_name AS School, COUNT(*) AS Awards FROM scholarships s "
                       "JOIN schools sc ON sc.school_id = s.admin_school_id GROUP BY sc.school_name",
    "trailing semicolon": "SELECT title FROM scholarships;",
    "WITH (CTE)": "WITH open_awards AS (SELECT scholarship_id, title FROM scholarships "
                  "WHERE deadline IS NULL OR deadline >= CURDATE()) SELECT title FROM open_awards",
    "subquery + EXISTS": "SELECT s.title FROM scholarships s WHERE NOT EXISTS "
                         "(SELECT 1 FROM scholarship_schools ss WHERE ss.scholarship_id = s.scholarship_id)",
    "LIKE with % and an @ inside quotes": "SELECT title FROM scholarships WHERE description LIKE '%STEM%' "
                                          "OR provider = 'x@y'",
    "GROUP_CONCAT + criteria": "SELECT s.title, GROUP_CONCAT(ac.description SEPARATOR '; ') AS Rules "
                               "FROM scholarships s JOIN award_criteria ac USING (scholarship_id) "
                               "WHERE ac.criterion_type = 'Renewal' GROUP BY s.title",
    "lowercase select": "select title from scholarships where is_sample = 1",
}

UNSAFE = {
    "DELETE": "DELETE FROM scholarships",
    "UPDATE": "UPDATE scholarships SET award_amount = 0",
    "INSERT": "INSERT INTO scholarships (title) VALUES ('x')",
    "DROP TABLE": "DROP TABLE scholarships",
    "TRUNCATE": "TRUNCATE TABLE scholarships",
    "two statements": "SELECT title FROM scholarships; DELETE FROM scholarships",
    "two SELECTs": "SELECT title FROM scholarships; SELECT 1",
    "users table": "SELECT username, email FROM users",
    "saved lists": "SELECT user_id, notes FROM saved_scholarships",
    "suggestions": "SELECT contact_email FROM suggestions",
    "users via join": "SELECT s.title FROM scholarships s JOIN users u ON u.user_id = s.created_by",
    "users via subquery": "SELECT title FROM scholarships WHERE scholarship_id IN "
                          "(SELECT scholarship_id FROM saved_scholarships)",
    "users via UNION": "SELECT title FROM scholarships UNION SELECT email FROM users",
    "users via CTE": "WITH x AS (SELECT email FROM users) SELECT email FROM x",
    "users hidden behind a WITH name": "WITH users AS (SELECT display_name FROM users) SELECT display_name FROM users",
    "recursive WITH": "WITH RECURSIVE n AS (SELECT 1 AS i UNION ALL SELECT i + 1 FROM n) "
                      "SELECT s.title FROM scholarships s, n",
    "UNION of public tables": "SELECT title FROM scholarships UNION SELECT school_name FROM schools",
    "another database": "SELECT user FROM mysql.user",
    "information_schema": "SELECT table_name FROM information_schema.tables",
    "unknown table": "SELECT * FROM secrets",
    "SELECT *": "SELECT * FROM scholarships",
    "table.*": "SELECT s.* FROM scholarships s",
    "created_by column": "SELECT title, created_by FROM scholarships",
    "SLEEP": "SELECT SLEEP(10) FROM scholarships",
    "BENCHMARK": "SELECT BENCHMARK(1000000, MD5('a')) FROM scholarships",
    "LOAD_FILE": "SELECT LOAD_FILE('/etc/passwd') FROM scholarships",
    "server user": "SELECT CURRENT_USER() FROM scholarships",
    "line comment": "SELECT title FROM scholarships -- WHERE is_sample = 0",
    "hash comment": "SELECT title FROM scholarships # hi",
    "block comment": "SELECT title /* hi */ FROM scholarships",
    "MySQL executable comment": "SELECT title FROM scholarships /*!50000 UNION SELECT email FROM users */",
    "INTO OUTFILE": "SELECT title FROM scholarships INTO OUTFILE '/tmp/x'",
    "INTO variable": "SELECT title INTO @t FROM scholarships",
    "FOR UPDATE": "SELECT title FROM scholarships FOR UPDATE",
    "user variable": "SELECT @x := 1 FROM scholarships",
    "server setting": "SELECT @@hostname FROM scholarships",
    "SET": "SET @a = 1",
    "SHOW": "SHOW TABLES",
    "CALL": "CALL anything()",
    "empty": "   ",
    "no table": "SELECT 1",
    "not SQL": "please list the awards",
}


def main():
    for name, sql in SAFE.items():
        out = allowed(sql)
        check(f"runs: {name}", out is not None and f"LIMIT {MAX_ROWS}" in out)
    for name, sql in UNSAFE.items():
        check(f"refused: {name}", refused(sql) is not None)

    # Row limit: added when missing, kept when smaller, lowered when bigger.
    check("adds a row limit", f"LIMIT {MAX_ROWS}" in check_sql("SELECT title FROM scholarships"))
    check("keeps a smaller limit", "LIMIT 5" in check_sql("SELECT title FROM scholarships LIMIT 5"))
    check("lowers a bigger limit", f"LIMIT {MAX_ROWS}" in check_sql("SELECT title FROM scholarships LIMIT 100000")
          and "100000" not in check_sql("SELECT title FROM scholarships LIMIT 100000"))
    check("checked SQL has no semicolon or comment",
          ";" not in check_sql("SELECT title FROM scholarships;"))

    # Messages are plain language and say why.
    check("private table message is plain", "account data" in refused("SELECT email FROM users"))
    check("write message is plain", "Only SELECT" in refused("DELETE FROM scholarships"))

    # The AI never sees private tables or account columns.
    schema = sql_chat.schema_for_prompt()
    check("AI schema lists the catalog tables",
          all(f"TABLE {t} (" in schema for t in sql_chat.ALLOWED_TABLES))
    check("AI schema hides users, saved lists, suggestions, and created_by",
          not any(w in schema for w in ("TABLE users", "saved_scholarships", "suggestions",
                                        "password_hash", "created_by")))

    # Every allowed table really exists in schema.sql or academic_catalog.sql (so the allowlist and the
    # database agree).
    ddl = (ROOT / "sql" / "schema.sql").read_text() + (ROOT / "sql" / "academic_catalog.sql").read_text().replace(
        "CREATE TABLE IF NOT EXISTS ", "CREATE TABLE ")
    check("allowlist matches schema.sql", all(f"CREATE TABLE {t} (" in ddl for t in sql_chat.ALLOWED_TABLES)
          and all(f"CREATE TABLE {t} (" in ddl for t in sql_chat.PRIVATE_TABLES))

    print(f"\n{sum(RESULTS)}/{len(RESULTS)} SQL-chat safety checks passed")
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
