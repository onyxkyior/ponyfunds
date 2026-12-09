-- Pony Funds: shared SMU academic catalog (Dec 2026).
-- Built from the 2026-27 registrar catalog (catalog.smu.edu, department program lists), the team's
-- academic reference file, and current school pages. Loaded by pony/academic.py (rerunnable:
-- every table has a natural UNIQUE key and the loader upserts, so a reimport adds zero duplicates).
--
--   academic_units      schools, departments, interdisciplinary and administrative units
--   credentials         degree designations and non-degree credentials (BA, MSBA, PHD, Minor, Certificate ...)
--   academic_programs   one row per program + credential + offering type (major, minor, concentration ...)
--   program_aliases     other names students use (MSAIB, "AI for Business", "Sports Management" ...)
--   program_units       verified relationships between a program and the units that own or offer it,
--                       each with its source; unresolved ones are flagged (verified = 0)
--   student_programs    the programs a signed-in student has chosen (several majors allowed)
-- Funding rules still point at the original 52-program list (programs); academic_programs.legacy_program_id
-- bridges the two, so existing listings keep their program restrictions.

CREATE TABLE IF NOT EXISTS academic_units (
    unit_id       INT AUTO_INCREMENT PRIMARY KEY,
    unit_code     VARCHAR(20)  NOT NULL,
    unit_name     VARCHAR(150) NOT NULL,
    unit_type     ENUM('school','department','interdisciplinary','administrative') NOT NULL,
    school_id     INT          NULL,               -- the SMU school this unit belongs to (schools table)
    source_url    VARCHAR(300) NULL,
    UNIQUE KEY uq_unit_code (unit_code),
    CONSTRAINT fk_unit_school FOREIGN KEY (school_id) REFERENCES schools(school_id)
);

CREATE TABLE IF NOT EXISTS credentials (
    credential_code VARCHAR(20)  NOT NULL PRIMARY KEY,
    credential_name VARCHAR(150) NOT NULL,
    credential_kind ENUM('degree','minor','certificate','graduate_certificate','concentration','track',
                         'pathway','profile_state') NOT NULL,
    degree_level    ENUM('Bachelor','Masters','Professional','Research doctorate','Professional doctorate',
                         'Certificate','None') NOT NULL,
    sort_order      INT NOT NULL DEFAULT 100
);

CREATE TABLE IF NOT EXISTS academic_programs (
    academic_program_id INT AUTO_INCREMENT PRIMARY KEY,
    program_key        VARCHAR(160) NOT NULL,      -- stable natural key, e.g. 'sport management|MSSM|major'
    program_name       VARCHAR(160) NOT NULL,
    credential_code    VARCHAR(20)  NOT NULL,
    offering_type      ENUM('major','minor','concentration','certificate','graduate_certificate','track',
                            'joint_degree','pathway','profile_state') NOT NULL,
    level_group        ENUM('Undergraduate','Graduate','Any') NOT NULL,
    parent_program_id  INT NULL,                   -- a concentration or track belongs to its degree
    legacy_program_id  INT NULL,                   -- bridge to programs (used by funding rules)
    catalog_code       VARCHAR(40)  NULL,          -- registrar plan code when known, e.g. SPMG-MSSM
    display_name       VARCHAR(160) NULL,          -- student-facing name when a school page uses one (MS in AI for Business)
    search_terms       VARCHAR(300) NULL,          -- extra words shown in the picker so typing them finds it
    status_note        VARCHAR(300) NULL,          -- for example a pending name change
    source_url         VARCHAR(300) NULL,
    UNIQUE KEY uq_program_key (program_key),
    KEY ix_program_name (program_name),
    CONSTRAINT fk_ap_credential FOREIGN KEY (credential_code) REFERENCES credentials(credential_code),
    CONSTRAINT fk_ap_parent FOREIGN KEY (parent_program_id) REFERENCES academic_programs(academic_program_id),
    CONSTRAINT fk_ap_legacy FOREIGN KEY (legacy_program_id) REFERENCES programs(program_id)
);

CREATE TABLE IF NOT EXISTS program_aliases (
    alias_id            INT AUTO_INCREMENT PRIMARY KEY,
    academic_program_id INT NOT NULL,
    alias               VARCHAR(120) NOT NULL,
    UNIQUE KEY uq_alias (academic_program_id, alias),
    KEY ix_alias (alias),
    CONSTRAINT fk_alias_program FOREIGN KEY (academic_program_id) REFERENCES academic_programs(academic_program_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS program_units (
    academic_program_id INT NOT NULL,
    unit_id             INT NOT NULL,
    relationship        ENUM('department','owner','joint_owner','offered_with','administered_by') NOT NULL,
    verified            TINYINT(1) NOT NULL DEFAULT 1,
    source_url          VARCHAR(300) NOT NULL,
    note                VARCHAR(300) NULL,
    PRIMARY KEY (academic_program_id, unit_id, relationship),
    CONSTRAINT fk_pu_program FOREIGN KEY (academic_program_id) REFERENCES academic_programs(academic_program_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_pu_unit FOREIGN KEY (unit_id) REFERENCES academic_units(unit_id)
);

CREATE TABLE IF NOT EXISTS student_programs (
    user_id             INT NOT NULL,
    academic_program_id INT NOT NULL,
    PRIMARY KEY (user_id, academic_program_id),
    CONSTRAINT fk_stprog_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_stprog_program FOREIGN KEY (academic_program_id) REFERENCES academic_programs(academic_program_id)
);

CREATE TABLE IF NOT EXISTS app_meta (
    meta_key   VARCHAR(60)  NOT NULL PRIMARY KEY,
    meta_value VARCHAR(200) NOT NULL
);

-- Programs whose school ownership is not confirmed by a verified relationship.
CREATE OR REPLACE VIEW v_unresolved_program_mappings AS
SELECT ap.academic_program_id, ap.program_name, ap.credential_code, ap.offering_type,
       GROUP_CONCAT(DISTINCT CONCAT(u.unit_name, ' (', pu.relationship, ')') ORDER BY u.unit_name SEPARATOR '; ') AS candidate_units,
       MAX(pu.note) AS note
FROM academic_programs ap
LEFT JOIN program_units pu ON pu.academic_program_id = ap.academic_program_id
LEFT JOIN academic_units u ON u.unit_id = pu.unit_id
WHERE ap.offering_type <> 'profile_state'
GROUP BY ap.academic_program_id, ap.program_name, ap.credential_code, ap.offering_type
HAVING SUM(CASE WHEN pu.verified = 1 AND pu.relationship IN ('owner','joint_owner') THEN 1 ELSE 0 END) = 0;

-- The one condition that decides eligibility for each researched listing, shown right under its name.
-- condition_gate = 1 when it depends on something Pony Funds does not ask (study abroad, honors, need ...),
-- so the listing is shown as Conditional, never as a confirmed match.
CREATE TABLE IF NOT EXISTS listing_conditions (
    source_key         VARCHAR(20)  NOT NULL PRIMARY KEY,   -- PF-001 ... (listing_details.source_key)
    decisive_condition VARCHAR(200) NOT NULL,
    condition_gate     TINYINT(1)   NOT NULL DEFAULT 0,
    missing_fact       VARCHAR(120) NULL
);

-- Who can get each researched listing by citizenship or visa status, read from its official page
-- (data/listing_citizenship.csv). Never guessed: "No citizenship rule listed" means the page names none,
-- and evidence keeps the page's own words when it does.
CREATE TABLE IF NOT EXISTS listing_citizenship (
    source_key       VARCHAR(20)  NOT NULL PRIMARY KEY,   -- PF-001 ... (listing_details.source_key)
    intl_access      ENUM('For international applicants','Open to all citizenships',
                          'No citizenship rule listed','U.S. status required') NOT NULL,
    citizenship_rule VARCHAR(120) NULL,                   -- short label, e.g. "U.S. citizens or nationals only"
    evidence         VARCHAR(300) NULL,                   -- the official page's words
    source_url       VARCHAR(500) NOT NULL,
    note             VARCHAR(300) NULL,                   -- advice for international students
    checked_on       DATE         NOT NULL,
    KEY ix_citizenship_access (intl_access)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Reference-file entries (university and graduate directories) that do not line up with the 2026-27
-- registrar lists. Kept, never guessed: a person confirms each one against the school page.
CREATE TABLE IF NOT EXISTS academic_reconciliation (
    reference_program    VARCHAR(160) NOT NULL,
    reference_credential VARCHAR(40)  NOT NULL,
    issue                VARCHAR(300) NOT NULL,
    resolution           VARCHAR(200) NOT NULL,
    source_url           VARCHAR(300) NOT NULL,
    PRIMARY KEY (reference_program, reference_credential)
);
