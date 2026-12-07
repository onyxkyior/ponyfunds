-- =====================================================================
-- Pony Funds: upgrade a version 1 database to version 2
-- Keeps every listing, account, saved record and suggestion.
--
--   1. Back up first:  mysqldump -u <user> -p ponyfunds > backup_v1.sql
--   2. mysql -u <user> -p ponyfunds < sql/migrate_v1_to_v2.sql
--   3. mysql -u <user> -p ponyfunds < sql/reference_data.sql
--   4. (optional) python scripts/import_listings.py data/sample_catalog.csv --sample
--      refreshes the fictional listings in place, so student saves of them stay.
--
-- What happens to version 1 listings:
--   official_url      -> info_url and application_url (v1 links were application pages)
--   consideration     -> 'Separate application'  (v1 always said "apply on the official site")
--   eligibility_notes -> an Eligibility row in award_criteria
--   eligible schools  -> none, so they stay university-wide
--   eligibility       -> 'Needs verification' until an admin checks the source
-- Works on MySQL 8.0.19+ and MariaDB 10.4+. Run it once.
-- =====================================================================

SET NAMES utf8mb4;

-- ---------- new lookup tables ----------
CREATE TABLE schools (
    school_id    INT          NOT NULL AUTO_INCREMENT,
    school_code  VARCHAR(20)  NOT NULL,
    school_name  VARCHAR(120) NOT NULL,
    sort_order   TINYINT      NOT NULL DEFAULT 50,
    PRIMARY KEY (school_id),
    UNIQUE KEY uq_school_code (school_code),
    UNIQUE KEY uq_school_name (school_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE programs (
    program_id    INT          NOT NULL AUTO_INCREMENT,
    school_id     INT          NOT NULL,
    program_code  VARCHAR(30)  NOT NULL,
    program_name  VARCHAR(150) NOT NULL,
    degree_type   ENUM('Bachelor','Masters','Professional','PhD') NOT NULL,
    PRIMARY KEY (program_id),
    UNIQUE KEY uq_program_school_code (school_id, program_code),
    CONSTRAINT fk_prog_school FOREIGN KEY (school_id) REFERENCES schools (school_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- the new Master's level must exist before reference_data.sql relabels the others
INSERT INTO class_levels (level_code, level_label, level_group, sort_order)
VALUES ('Masters', 'Graduate - Master''s', 'Graduate', 6);
UPDATE class_levels SET sort_order = 7 WHERE level_code = 'Professional';
UPDATE class_levels SET sort_order = 8 WHERE level_code = 'PhD';

-- ---------- scholarships: new columns ----------
ALTER TABLE scholarships
    ADD COLUMN student_status ENUM('Incoming','Continuing','Both') NOT NULL DEFAULT 'Both' AFTER deadline,
    ADD COLUMN consideration_method ENUM('Separate application','Automatic with admission',
               'Department nomination','Unconfirmed') NOT NULL DEFAULT 'Unconfirmed' AFTER student_status,
    ADD COLUMN admission_trigger VARCHAR(300) NULL AFTER consideration_method,
    ADD COLUMN nominator VARCHAR(300) NULL AFTER admission_trigger,
    ADD COLUMN info_url VARCHAR(500) NULL AFTER nominator,
    ADD COLUMN application_url VARCHAR(500) NULL AFTER info_url,
    ADD COLUMN eligibility_status ENUM('Confirmed','Needs verification') NOT NULL DEFAULT 'Needs verification' AFTER application_url,
    ADD COLUMN admin_school_id INT NULL AFTER eligibility_status;

UPDATE scholarships
   SET info_url = official_url,
       application_url = official_url,
       consideration_method = 'Separate application',
       student_status = 'Both',
       eligibility_status = 'Needs verification';

-- ---------- criteria table, filled from eligibility_notes ----------
CREATE TABLE award_criteria (
    criterion_id   INT          NOT NULL AUTO_INCREMENT,
    scholarship_id INT          NOT NULL,
    criterion_type ENUM('Eligibility','Selection','Renewal') NOT NULL,
    description    VARCHAR(500) NOT NULL,
    min_gpa        DECIMAL(3,2) NULL,
    sort_order     SMALLINT     NOT NULL DEFAULT 0,
    PRIMARY KEY (criterion_id),
    KEY ix_ac_scholarship (scholarship_id, criterion_type),
    CONSTRAINT fk_ac_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships (scholarship_id) ON DELETE CASCADE,
    CONSTRAINT ck_ac_gpa CHECK (min_gpa IS NULL OR (min_gpa >= 0 AND min_gpa <= 4.00))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO award_criteria (scholarship_id, criterion_type, description, sort_order)
SELECT scholarship_id, 'Eligibility', eligibility_notes, 1
  FROM scholarships
 WHERE eligibility_notes IS NOT NULL AND TRIM(eligibility_notes) <> '';

-- ---------- swap the old URL rule for the new one, then drop old columns ----------
ALTER TABLE scholarships DROP CONSTRAINT ck_sch_real_has_url;
ALTER TABLE scholarships
    DROP COLUMN eligibility_notes,
    DROP COLUMN official_url,
    ADD CONSTRAINT ck_sch_real_has_info_url CHECK (is_sample = 1 OR info_url IS NOT NULL),
    ADD CONSTRAINT fk_sch_admin_school FOREIGN KEY (admin_school_id) REFERENCES schools (school_id) ON DELETE SET NULL;

-- ---------- eligible schools and programs (linked records) ----------
CREATE TABLE scholarship_schools (
    scholarship_id INT NOT NULL,
    school_id      INT NOT NULL,
    PRIMARY KEY (scholarship_id, school_id),
    KEY ix_ss_school (school_id),
    CONSTRAINT fk_ss_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships (scholarship_id) ON DELETE CASCADE,
    CONSTRAINT fk_ss_school FOREIGN KEY (school_id) REFERENCES schools (school_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE scholarship_programs (
    scholarship_id INT NOT NULL,
    program_id     INT NOT NULL,
    PRIMARY KEY (scholarship_id, program_id),
    KEY ix_sp_program (program_id),
    CONSTRAINT fk_sp_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships (scholarship_id) ON DELETE CASCADE,
    CONSTRAINT fk_sp_program FOREIGN KEY (program_id) REFERENCES programs (program_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------- students: school, program, incoming or continuing ----------
ALTER TABLE users
    ADD COLUMN student_status ENUM('Incoming','Continuing') NULL AFTER class_year,
    ADD COLUMN school_id INT NULL AFTER student_status,
    ADD COLUMN program_id INT NULL AFTER school_id,
    ADD CONSTRAINT fk_users_school FOREIGN KEY (school_id) REFERENCES schools (school_id) ON DELETE SET NULL,
    ADD CONSTRAINT fk_users_program FOREIGN KEY (program_id) REFERENCES programs (program_id) ON DELETE SET NULL;

-- ---------- saved records: statuses that fit each consideration method ----------
-- Existing values (Saved, Applying, Applied) are kept as they are.
ALTER TABLE saved_scholarships
    MODIFY COLUMN status ENUM('Saved','Applying','Applied','Applied for admission','Contacted department')
           NOT NULL DEFAULT 'Saved';
