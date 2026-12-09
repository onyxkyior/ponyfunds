-- =====================================================================
-- Pony Funds: optional read-only login for Ask the Catalog (SQL-chat)
--
-- Ask the Catalog already checks every AI-written query and runs it in a
-- read-only transaction. This login is an extra lock on the door: it can
-- only READ the public catalog tables, so even a query that slipped past
-- every check could not change anything or see account data.
--
-- 1. Change the password below (and the database name if yours is not ponyfunds).
-- 2. Run it as an admin MySQL user:  mysql -u root -p < sql/sql_chat_readonly_user.sql
--    ('%' means the app may connect from any address, which cloud hosting needs.)
-- 3. Add to secrets.toml:
--        [sql_chat]
--        user = "ponyfunds_reader"
--        password = "the password you chose"
-- Works on MySQL 8 and MariaDB 10.4+.
-- =====================================================================

CREATE USER IF NOT EXISTS 'ponyfunds_reader'@'%' IDENTIFIED BY 'CHANGE-ME-reader-password';

-- Public catalog tables only. No users, user_interests, saved_scholarships, or suggestions.
GRANT SELECT ON ponyfunds.class_levels          TO 'ponyfunds_reader'@'%';
GRANT SELECT ON ponyfunds.funding_types         TO 'ponyfunds_reader'@'%';
GRANT SELECT ON ponyfunds.interests             TO 'ponyfunds_reader'@'%';
GRANT SELECT ON ponyfunds.schools               TO 'ponyfunds_reader'@'%';
GRANT SELECT ON ponyfunds.programs              TO 'ponyfunds_reader'@'%';
GRANT SELECT ON ponyfunds.scholarship_levels    TO 'ponyfunds_reader'@'%';
GRANT SELECT ON ponyfunds.scholarship_schools   TO 'ponyfunds_reader'@'%';
GRANT SELECT ON ponyfunds.scholarship_programs  TO 'ponyfunds_reader'@'%';
GRANT SELECT ON ponyfunds.scholarship_interests TO 'ponyfunds_reader'@'%';
GRANT SELECT ON ponyfunds.award_criteria        TO 'ponyfunds_reader'@'%';
GRANT SELECT ON ponyfunds.listing_details       TO 'ponyfunds_reader'@'%';
GRANT SELECT ON ponyfunds.listing_citizenship   TO 'ponyfunds_reader'@'%';

-- Every scholarships column except created_by (which admin added the listing).
GRANT SELECT (scholarship_id, title, provider, funding_type, description, award_amount, deadline,
              student_status, consideration_method, admission_trigger, nominator, info_url,
              application_url, eligibility_status, admin_school_id, is_sample, created_at, updated_at)
      ON ponyfunds.scholarships TO 'ponyfunds_reader'@'%';
