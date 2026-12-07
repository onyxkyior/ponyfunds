-- =====================================================================
-- Pony Funds: database structure (DDL)
-- Works on MySQL 8.0.16+ and MariaDB 10.4+.
-- Run once on an empty database:  mysql -u <user> -p ponyfunds < sql/schema.sql
-- =====================================================================

SET NAMES utf8mb4;

DROP TABLE IF EXISTS saved_scholarships;
DROP TABLE IF EXISTS scholarship_interests;
DROP TABLE IF EXISTS scholarship_levels;
DROP TABLE IF EXISTS user_interests;
DROP TABLE IF EXISTS suggestions;
DROP TABLE IF EXISTS scholarships;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS interests;
DROP TABLE IF EXISTS funding_types;
DROP TABLE IF EXISTS class_levels;

-- ---------------------------------------------------------------------
-- Lookup tables
-- ---------------------------------------------------------------------

-- Who a listing is for. "Graduate" means open to any graduate student;
-- "Professional" and "PhD" narrow it to those programs.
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

-- ---------------------------------------------------------------------
-- People
-- ---------------------------------------------------------------------

-- Students sign up themselves (role = 'student').
-- Admins are only created with scripts/create_admin.py (role = 'admin').
CREATE TABLE users (
    user_id       INT          NOT NULL AUTO_INCREMENT,
    username      VARCHAR(40)  NOT NULL,
    email         VARCHAR(255) NOT NULL,
    display_name  VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,          -- bcrypt hash, never the password
    role          ENUM('student','admin') NOT NULL DEFAULT 'student',
    class_year    VARCHAR(20)  NULL,               -- students only
    created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    UNIQUE KEY uq_users_username (username),
    UNIQUE KEY uq_users_email (email),
    CONSTRAINT fk_users_class_year FOREIGN KEY (class_year)
        REFERENCES class_levels (level_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE user_interests (
    user_id     INT NOT NULL,
    interest_id INT NOT NULL,
    PRIMARY KEY (user_id, interest_id),
    CONSTRAINT fk_ui_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE,
    CONSTRAINT fk_ui_interest FOREIGN KEY (interest_id)
        REFERENCES interests (interest_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Catalog
-- ---------------------------------------------------------------------

CREATE TABLE scholarships (
    scholarship_id    INT           NOT NULL AUTO_INCREMENT,
    title             VARCHAR(200)  NOT NULL,
    provider          VARCHAR(200)  NOT NULL,
    funding_type      VARCHAR(30)   NOT NULL,
    description       TEXT          NOT NULL,
    eligibility_notes VARCHAR(500)  NULL,
    award_amount      DECIMAL(10,2) NULL,          -- NULL = amount not listed / varies
    deadline          DATE          NULL,          -- NULL = deadline not announced
    official_url      VARCHAR(500)  NULL,          -- required for real listings
    is_sample         TINYINT(1)    NOT NULL DEFAULT 0,
    created_by        INT           NULL,
    created_at        TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (scholarship_id),
    UNIQUE KEY uq_scholarship_title_provider (title, provider),
    KEY ix_scholarships_deadline (deadline),
    CONSTRAINT fk_sch_funding_type FOREIGN KEY (funding_type)
        REFERENCES funding_types (funding_type),
    CONSTRAINT fk_sch_created_by FOREIGN KEY (created_by)
        REFERENCES users (user_id) ON DELETE SET NULL,
    CONSTRAINT ck_sch_award_nonneg CHECK (award_amount IS NULL OR award_amount >= 0),
    CONSTRAINT ck_sch_real_has_url CHECK (is_sample = 1 OR official_url IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Which class levels a listing is open to (many-to-many).
CREATE TABLE scholarship_levels (
    scholarship_id INT         NOT NULL,
    level_code     VARCHAR(20) NOT NULL,
    PRIMARY KEY (scholarship_id, level_code),
    KEY ix_sl_level (level_code),
    CONSTRAINT fk_sl_scholarship FOREIGN KEY (scholarship_id)
        REFERENCES scholarships (scholarship_id) ON DELETE CASCADE,
    CONSTRAINT fk_sl_level FOREIGN KEY (level_code)
        REFERENCES class_levels (level_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Optional interest tags on a listing (many-to-many).
CREATE TABLE scholarship_interests (
    scholarship_id INT NOT NULL,
    interest_id    INT NOT NULL,
    PRIMARY KEY (scholarship_id, interest_id),
    CONSTRAINT fk_si_scholarship FOREIGN KEY (scholarship_id)
        REFERENCES scholarships (scholarship_id) ON DELETE CASCADE,
    CONSTRAINT fk_si_interest FOREIGN KEY (interest_id)
        REFERENCES interests (interest_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Student tracking
-- ---------------------------------------------------------------------

-- One row per student per listing. Deleting a listing removes its saves.
CREATE TABLE saved_scholarships (
    saved_id       INT          NOT NULL AUTO_INCREMENT,
    user_id        INT          NOT NULL,
    scholarship_id INT          NOT NULL,
    status         ENUM('Saved','Applying','Applied') NOT NULL DEFAULT 'Saved',
    notes          VARCHAR(500) NULL,
    saved_at       TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (saved_id),
    UNIQUE KEY uq_saved_user_scholarship (user_id, scholarship_id),
    CONSTRAINT fk_saved_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE,
    CONSTRAINT fk_saved_scholarship FOREIGN KEY (scholarship_id)
        REFERENCES scholarships (scholarship_id) ON DELETE CASCADE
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
    CONSTRAINT fk_sugg_reviewed_by FOREIGN KEY (reviewed_by)
        REFERENCES users (user_id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- Reference data (needed for both sample and real catalogs)
-- ---------------------------------------------------------------------

INSERT INTO class_levels (level_code, level_label, level_group, sort_order) VALUES
 ('Freshman',     'Freshman',                       'Undergraduate', 1),
 ('Sophomore',    'Sophomore',                      'Undergraduate', 2),
 ('Junior',       'Junior',                         'Undergraduate', 3),
 ('Senior',       'Senior',                         'Undergraduate', 4),
 ('Graduate',     'Graduate (any program)',         'Graduate',      5),
 ('Professional', 'Graduate - Professional program','Graduate',      6),
 ('PhD',          'Graduate - PhD',                 'Graduate',      7);

INSERT INTO funding_types (funding_type, description) VALUES
 ('Scholarship',   'Money for school that does not need to be repaid'),
 ('Grant',         'Need-based or project-based money that does not need to be repaid'),
 ('Fellowship',    'Funding for advanced study or research, often with a stipend'),
 ('Assistantship', 'Paid teaching or research role that may include tuition support'),
 ('Award',         'Prize or recognition with a cash amount');

INSERT INTO interests (interest_name) VALUES
 ('Arts'),('Business'),('Community Service'),('Data Science'),('Education'),
 ('Engineering'),('First-Generation'),('Health'),('Humanities'),('Law'),
 ('Leadership'),('Public Service'),('Research'),('STEM');
