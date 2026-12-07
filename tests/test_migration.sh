#!/bin/bash
# Tests sql/migrate_v1_to_v2.sql on a throwaway database (pf_mig): builds a v1 database with a real
# listing, two student saves and a suggestion, migrates it, and shows that everything survived.
# Run from the project folder. Usage: bash tests/test_migration.sh "mysql -uroot"
# It only touches the pf_mig database, then drops it.
M="$1"
set -e
$M -e "DROP DATABASE IF EXISTS pf_mig; CREATE DATABASE pf_mig CHARACTER SET utf8mb4;"
$M pf_mig < sql/archive/schema_v1.sql
$M pf_mig < sql/archive/seed_sample_v1.sql
$M pf_mig -e "
INSERT INTO scholarships (title, provider, funding_type, description, eligibility_notes, award_amount, deadline, official_url, is_sample)
VALUES ('Real Test Award','Real Provider','Scholarship','A real one','Must be a junior, 3.2 GPA',1500,'2027-03-01','https://www.example.org/real',0);
SET @rid = LAST_INSERT_ID();
INSERT INTO scholarship_levels VALUES (@rid,'Junior');
INSERT INTO users (username,email,display_name,password_hash,role,class_year) VALUES ('stu1','s1@x.edu','Stu One','x','student','Junior'),('stu2','s2@x.edu','Stu Two','x','student','PhD');
INSERT INTO saved_scholarships (user_id, scholarship_id, status, notes) SELECT u.user_id, @rid, 'Applying', 'letter asked' FROM users u WHERE username='stu1';
INSERT INTO saved_scholarships (user_id, scholarship_id, status) SELECT u.user_id, s.scholarship_id, 'Applied' FROM users u, scholarships s WHERE u.username='stu2' AND s.title='PhD Fellowship A';
INSERT INTO suggestions (scholarship_name, source_url) VALUES ('X','https://x.org');"
echo "--- before"
$M pf_mig -e "SELECT (SELECT COUNT(*) FROM scholarships) listings, (SELECT COUNT(*) FROM saved_scholarships) saves, (SELECT COUNT(*) FROM users) users, (SELECT COUNT(*) FROM suggestions) sugg, (SELECT COUNT(*) FROM scholarships WHERE eligibility_notes IS NOT NULL) notes"
$M pf_mig < sql/migrate_v1_to_v2.sql
$M pf_mig < sql/reference_data.sql
echo "--- after"
$M pf_mig -e "SELECT (SELECT COUNT(*) FROM scholarships) listings, (SELECT COUNT(*) FROM saved_scholarships) saves, (SELECT COUNT(*) FROM users) users, (SELECT COUNT(*) FROM suggestions) sugg, (SELECT COUNT(*) FROM award_criteria) criteria, (SELECT COUNT(*) FROM schools) schools, (SELECT COUNT(*) FROM programs) programs, (SELECT COUNT(*) FROM class_levels) levels, (SELECT COUNT(*) FROM interests) interests;
SELECT s.title, s.consideration_method, s.info_url, s.application_url, s.eligibility_status, ac.description FROM scholarships s LEFT JOIN award_criteria ac USING (scholarship_id) WHERE s.is_sample=0;
SELECT u.username, s.title, ss.status, ss.notes FROM saved_scholarships ss JOIN users u USING (user_id) JOIN scholarships s USING (scholarship_id);
SELECT level_code, level_label FROM class_levels ORDER BY sort_order;"
echo "--- check constraint still works (expect error)"
$M pf_mig -e "INSERT INTO scholarships (title, provider, funding_type, description, is_sample) VALUES ('No URL','P','Grant','d',0)" && echo "NO ERROR (bad)" || echo "rejected as expected"
$M -e "DROP DATABASE pf_mig"
