-- =====================================================================
-- Pony Funds: database structure (DDL), version 2
-- Works on MySQL 8.0.16+ and MariaDB 10.4+.
-- Fresh install:  mysql -u <user> -p ponyfunds < sql/schema.sql
--                 mysql -u <user> -p ponyfunds < sql/reference_data.sql
-- Upgrading a version 1 database instead? Run sql/migrate_v1_to_v2.sql.
-- =====================================================================

SET NAMES utf8mb4;

-- Views and the change log from sql/insights.sql (created again after this file runs).
DROP VIEW IF EXISTS v_listing_engagement;
-- The shared academic catalog (sql/academic_catalog.sql) points at users, schools and programs, so it goes first.
DROP VIEW IF EXISTS v_unresolved_program_mappings;
DROP TABLE IF EXISTS student_programs;
DROP TABLE IF EXISTS program_units;
DROP TABLE IF EXISTS program_aliases;
DROP TABLE IF EXISTS academic_programs;
DROP TABLE IF EXISTS credentials;
DROP TABLE IF EXISTS academic_units;
DROP TABLE IF EXISTS listing_conditions;
DROP TABLE IF EXISTS app_meta;
DROP TABLE IF EXISTS academic_reconciliation;
DROP TABLE IF EXISTS listing_changes;
DROP TABLE IF EXISTS application_status_history;
DROP TABLE IF EXISTS saved_scholarships;
DROP TABLE IF EXISTS listing_details;
DROP TABLE IF EXISTS award_criteria;
DROP TABLE IF EXISTS scholarship_programs;
DROP TABLE IF EXISTS scholarship_schools;
DROP TABLE IF EXISTS scholarship_interests;
DROP TABLE IF EXISTS scholarship_levels;
DROP TABLE IF EXISTS user_interests;
DROP TABLE IF EXISTS suggestions;
DROP TABLE IF EXISTS scholarships;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS programs;
DROP TABLE IF EXISTS schools;
DROP TABLE IF EXISTS interests;
DROP TABLE IF EXISTS funding_types;
DROP TABLE IF EXISTS class_levels;

-- ---------------------------------------------------------------------
-- Lookup tables
-- ---------------------------------------------------------------------

-- Who a listing is for. "Graduate" = open to any graduate student.
-- Masters / Professional / PhD narrow it to one kind of graduate degree.
CREATE TABLE class_levels (
    level_code   VARCHAR(20)  NOT NULL,
    level_label  VARCHAR(60)  NOT NULL,
    level_group  ENUM('Undergraduate','Graduate') NOT NULL,
    sort_order   TINYINT      NOT NULL,
    PRIMARY KEY (level_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE funding_types (
    funding_type VARCHAR(30)  NOT NULL,
    description  VARCHAR(200) NOT NULL,
    PRIMARY KEY (funding_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE interests (
    interest_id   INT          NOT NULL AUTO_INCREMENT,
    interest_name VARCHAR(60)  NOT NULL,
    PRIMARY KEY (interest_id),
    UNIQUE KEY uq_interest_name (interest_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE schools (
    school_id    INT          NOT NULL AUTO_INCREMENT,
    school_code  VARCHAR(20)  NOT NULL,          -- short code used in the CSV import, e.g. COX
    school_name  VARCHAR(120) NOT NULL,
    sort_order   TINYINT      NOT NULL DEFAULT 50,
    PRIMARY KEY (school_id),
    UNIQUE KEY uq_school_code (school_code),
    UNIQUE KEY uq_school_name (school_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- A degree program inside one school, e.g. Cox + MSBA.
CREATE TABLE programs (
    program_id    INT          NOT NULL AUTO_INCREMENT,
    school_id     INT          NOT NULL,
    program_code  VARCHAR(30)  NOT NULL,         -- short code used in the CSV import, e.g. MSBA
    program_name  VARCHAR(150) NOT NULL,
    degree_type   ENUM('Bachelor','Masters','Professional','PhD') NOT NULL,
    PRIMARY KEY (program_id),
    UNIQUE KEY uq_program_school_code (school_id, program_code),
    CONSTRAINT fk_prog_school FOREIGN KEY (school_id) REFERENCES schools (school_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- People
-- ---------------------------------------------------------------------

-- Students sign up themselves (role = 'student').
-- Admins are only created with scripts/create_admin.py (role = 'admin').
CREATE TABLE users (
    user_id        INT          NOT NULL AUTO_INCREMENT,
    username       VARCHAR(40)  NOT NULL,
    email          VARCHAR(255) NOT NULL,
    display_name   VARCHAR(100) NOT NULL,
    password_hash  VARCHAR(255) NOT NULL,         -- bcrypt hash, never the password
    role           ENUM('student','admin') NOT NULL DEFAULT 'student',
    class_year     VARCHAR(20)  NULL,             -- students only
    student_status ENUM('Incoming','Continuing') NULL,
    school_id      INT          NULL,
    program_id     INT          NULL,
    created_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    UNIQUE KEY uq_users_username (username),
    UNIQUE KEY uq_users_email (email),
    CONSTRAINT fk_users_class_year FOREIGN KEY (class_year) REFERENCES class_levels (level_code),
    CONSTRAINT fk_users_school FOREIGN KEY (school_id) REFERENCES schools (school_id) ON DELETE SET NULL,
    CONSTRAINT fk_users_program FOREIGN KEY (program_id) REFERENCES programs (program_id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE user_interests (
    user_id     INT NOT NULL,
    interest_id INT NOT NULL,
    PRIMARY KEY (user_id, interest_id),
    CONSTRAINT fk_ui_user FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE,
    CONSTRAINT fk_ui_interest FOREIGN KEY (interest_id) REFERENCES interests (interest_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Catalog
-- ---------------------------------------------------------------------

CREATE TABLE scholarships (
    scholarship_id       INT           NOT NULL AUTO_INCREMENT,
    title                VARCHAR(200)  NOT NULL,
    provider             VARCHAR(200)  NOT NULL,
    funding_type         VARCHAR(30)   NOT NULL,
    description          TEXT          NOT NULL,
    award_amount         DECIMAL(10,2) NULL,      -- NULL = amount not published
    deadline             DATE          NULL,      -- NULL = deadline not published
    student_status       ENUM('Incoming','Continuing','Both') NOT NULL DEFAULT 'Both',
    -- How a student is considered, and the matching next step:
    consideration_method ENUM('Separate application','Automatic with admission',
                              'Department nomination','Unconfirmed') NOT NULL DEFAULT 'Unconfirmed',
    admission_trigger    VARCHAR(300)  NULL,      -- which program application triggers consideration
    nominator            VARCHAR(300)  NULL,      -- who nominates the student
    info_url             VARCHAR(500)  NULL,      -- official information page (required for real listings)
    application_url      VARCHAR(500)  NULL,      -- verified application form, if one exists
    eligibility_status   ENUM('Confirmed','Needs verification') NOT NULL DEFAULT 'Needs verification',  -- Confirmed = an admin checked the official source
    admin_school_id      INT           NULL,      -- school that ADMINISTERS the award (NULL = university-wide office or outside provider)
    is_sample            TINYINT(1)    NOT NULL DEFAULT 0,
    created_by           INT           NULL,
    created_at           TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (scholarship_id),
    UNIQUE KEY uq_scholarship_title_provider (title, provider),
    KEY ix_scholarships_deadline (deadline),
    CONSTRAINT fk_sch_funding_type FOREIGN KEY (funding_type) REFERENCES funding_types (funding_type),
    CONSTRAINT fk_sch_admin_school FOREIGN KEY (admin_school_id) REFERENCES schools (school_id) ON DELETE SET NULL,
    CONSTRAINT fk_sch_created_by FOREIGN KEY (created_by) REFERENCES users (user_id) ON DELETE SET NULL,
    CONSTRAINT ck_sch_award_nonneg CHECK (award_amount IS NULL OR award_amount >= 0),
    CONSTRAINT ck_sch_real_has_info_url CHECK (is_sample = 1 OR info_url IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Which class levels a listing is open to (many-to-many).
CREATE TABLE scholarship_levels (
    scholarship_id INT         NOT NULL,
    level_code     VARCHAR(20) NOT NULL,
    PRIMARY KEY (scholarship_id, level_code),
    KEY ix_sl_level (level_code),
    CONSTRAINT fk_sl_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships (scholarship_id) ON DELETE CASCADE,
    CONSTRAINT fk_sl_level FOREIGN KEY (level_code) REFERENCES class_levels (level_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Schools whose students are ELIGIBLE. No rows = university-wide (all schools).
CREATE TABLE scholarship_schools (
    scholarship_id INT NOT NULL,
    school_id      INT NOT NULL,
    PRIMARY KEY (scholarship_id, school_id),
    KEY ix_ss_school (school_id),
    CONSTRAINT fk_ss_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships (scholarship_id) ON DELETE CASCADE,
    CONSTRAINT fk_ss_school FOREIGN KEY (school_id) REFERENCES schools (school_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Programs whose students are eligible. No rows = any program in the eligible schools.
CREATE TABLE scholarship_programs (
    scholarship_id INT NOT NULL,
    program_id     INT NOT NULL,
    PRIMARY KEY (scholarship_id, program_id),
    KEY ix_sp_program (program_id),
    CONSTRAINT fk_sp_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships (scholarship_id) ON DELETE CASCADE,
    CONSTRAINT fk_sp_program FOREIGN KEY (program_id) REFERENCES programs (program_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Published criteria, kept apart by purpose so a GPA needed to KEEP an award
-- can never be shown as the GPA needed to WIN it.
CREATE TABLE award_criteria (
    criterion_id   INT          NOT NULL AUTO_INCREMENT,
    scholarship_id INT          NOT NULL,
    criterion_type ENUM('Eligibility','Selection','Renewal') NOT NULL,
    description    VARCHAR(500) NOT NULL,
    min_gpa        DECIMAL(3,2) NULL,             -- only when the source publishes a number
    sort_order     SMALLINT     NOT NULL DEFAULT 0,
    PRIMARY KEY (criterion_id),
    KEY ix_ac_scholarship (scholarship_id, criterion_type),
    CONSTRAINT fk_ac_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships (scholarship_id) ON DELETE CASCADE,
    CONSTRAINT ck_ac_gpa CHECK (min_gpa IS NULL OR (min_gpa >= 0 AND min_gpa <= 4.00))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Verified details for a real listing, one row per listing (1:1). Loaded from the team's seed sheet
-- data/pony_funds_smu_seed.csv (scripts/import_seed.py), so every research field is kept as written.
-- The derived columns (pays_for_category, helps_with_tuition, masters_eligibility) are read from the
-- sheet's own words by scripts/convert_seed_csv.py; NULL / 'Not stated' / 'unknown' mean not known.
CREATE TABLE listing_details (
    scholarship_id         INT           NOT NULL,
    source_key             VARCHAR(20)   NOT NULL,      -- opportunity_id in the seed sheet, e.g. PF-003
    opportunity_type       VARCHAR(60)   NOT NULL,      -- the sheet's own type, e.g. "Travel grant"
    funding_use            VARCHAR(150)  NULL,          -- what the money is for, in the sheet's words
    pays_for_category      ENUM('Tuition and fees','Tuition waiver and stipend','General education costs',
                                'Study abroad costs','Future graduate school costs','Wages for work','Stipend',
                                'Travel reimbursement','Research and project expenses','Emergency living costs',
                                'Prize money','Organization project funds','Not stated') NOT NULL DEFAULT 'Not stated',
    helps_with_tuition     ENUM('Yes','No','Not stated') NOT NULL DEFAULT 'Not stated',
    amount_terms           VARCHAR(400)  NULL,
    eligible_levels_source VARCHAR(80)   NOT NULL,      -- as written, e.g. "Undergraduate; Graduate", "Program-specific"
    eligibility_text       VARCHAR(1000) NULL,
    masters_eligibility    ENUM('Names professional/master''s students','Any graduate student','Unclear','Not eligible')
                           NOT NULL DEFAULT 'Unclear',
    personal_aid           TINYINT(1)    NOT NULL DEFAULT 1,  -- 0 = paid to a student organization, not a person
    application_route      VARCHAR(600)  NULL,          -- how to apply
    cycle                  VARCHAR(60)   NULL,          -- e.g. "2027 competition", "Year-round"
    cycle_status           ENUM('open','upcoming','closed','recurring_unconfirmed','unknown') NOT NULL DEFAULT 'unknown',
    opens_on               DATE          NULL,
    cycle_notes            VARCHAR(600)  NULL,          -- eligibility_and_cycle_notes in the sheet
    supporting_urls        VARCHAR(1000) NULL,          -- other official pages, separated by " | "
    checked_on             DATE          NOT NULL,      -- the date the status was checked
    shown_to_students      TINYINT(1)    NOT NULL DEFAULT 1,  -- 0 = kept as a source record but not funding (a job)
    review_note            VARCHAR(300)  NULL,          -- why a record is hidden from student search and chats
    PRIMARY KEY (scholarship_id),
    UNIQUE KEY uq_details_source_key (source_key),
    KEY ix_details_status (cycle_status),
    CONSTRAINT fk_details_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships (scholarship_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Optional interest tags on a listing (many-to-many).
CREATE TABLE scholarship_interests (
    scholarship_id INT NOT NULL,
    interest_id    INT NOT NULL,
    PRIMARY KEY (scholarship_id, interest_id),
    CONSTRAINT fk_si_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships (scholarship_id) ON DELETE CASCADE,
    CONSTRAINT fk_si_interest FOREIGN KEY (interest_id) REFERENCES interests (interest_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Student tracking
-- ---------------------------------------------------------------------

-- One row per student per listing. Deleting a listing removes its saves.
-- Allowed statuses depend on the listing's consideration method (checked in
-- the app): only "Separate application" listings use Applying / Applied.
CREATE TABLE saved_scholarships (
    saved_id       INT          NOT NULL AUTO_INCREMENT,
    user_id        INT          NOT NULL,
    scholarship_id INT          NOT NULL,
    status         ENUM('Saved','Applying','Applied','Applied for admission','Contacted department')
                   NOT NULL DEFAULT 'Saved',
    notes          VARCHAR(500) NULL,
    saved_at       TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (saved_id),
    UNIQUE KEY uq_saved_user_scholarship (user_id, scholarship_id),
    KEY ix_saved_status (status),           -- speeds up the Insights funnel (counts by status)
    CONSTRAINT fk_saved_user FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE,
    CONSTRAINT fk_saved_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships (scholarship_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Public "Did we miss a scholarship?" form (private review queue)
-- ---------------------------------------------------------------------

CREATE TABLE suggestions (
    suggestion_id    INT           NOT NULL AUTO_INCREMENT,
    scholarship_name VARCHAR(200)  NOT NULL,
    source_url       VARCHAR(500)  NOT NULL,
    submitter_role   VARCHAR(60)   NULL,
    affiliation      VARCHAR(150)  NULL,
    notes            VARCHAR(1000) NULL,
    contact_email    VARCHAR(255)  NULL,
    status           ENUM('New','Reviewed','Closed') NOT NULL DEFAULT 'New',
    submitted_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    reviewed_by      INT           NULL,
    reviewed_at      TIMESTAMP     NULL,
    PRIMARY KEY (suggestion_id),
    KEY ix_suggestions_status (status),
    CONSTRAINT fk_sugg_reviewed_by FOREIGN KEY (reviewed_by) REFERENCES users (user_id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
