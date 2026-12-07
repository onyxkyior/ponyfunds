-- =====================================================================
-- Pony Funds: reference data (lookup rows), version 2
-- Safe to run more than once: existing rows are updated, never duplicated.
-- Run after sql/schema.sql (fresh install) or sql/migrate_v1_to_v2.sql (upgrade).
--
-- The school list is SMU's. The program list is a STARTER list for the demo:
-- please check each name against catalog.smu.edu and add or rename programs here.
-- Moody School of Graduate and Advanced Studies has no programs listed here, because
-- graduate programs are listed under the school that teaches them.
-- =====================================================================

SET NAMES utf8mb4;

INSERT INTO class_levels (level_code, level_label, level_group, sort_order) VALUES
 ('Freshman',     'Freshman',                         'Undergraduate', 1),
 ('Sophomore',    'Sophomore',                        'Undergraduate', 2),
 ('Junior',       'Junior',                           'Undergraduate', 3),
 ('Senior',       'Senior',                           'Undergraduate', 4),
 ('Graduate',     'Graduate (any program)',           'Graduate',      5),
 ('Masters',      'Graduate - Master''s',             'Graduate',      6),
 ('Professional', 'Graduate - Professional degree',   'Graduate',      7),
 ('PhD',          'Graduate - Research doctorate',    'Graduate',      8)
ON DUPLICATE KEY UPDATE level_label = VALUES(level_label), level_group = VALUES(level_group),
                        sort_order = VALUES(sort_order);

INSERT INTO funding_types (funding_type, description) VALUES
 ('Scholarship',   'Money for school that does not need to be repaid'),
 ('Grant',         'Need-based or project-based money that does not need to be repaid'),
 ('Fellowship',    'Funding for advanced study or research, often with a stipend'),
 ('Assistantship', 'Paid teaching or research role that may include tuition support'),
 ('Award',         'Prize or recognition with a cash amount')
ON DUPLICATE KEY UPDATE description = VALUES(description);

INSERT IGNORE INTO interests (interest_name) VALUES
 ('Arts'),('Business'),('Community Service'),('Data Science'),('Education'),
 ('Engineering'),('First-Generation'),('Health'),('Humanities'),('Law'),
 ('Leadership'),('Public Service'),('Research'),('STEM'),
 ('Pre-Law'),('Pre-Health');

INSERT INTO schools (school_code, school_name, sort_order) VALUES
 ('COX',       'Cox School of Business',                           1),
 ('DEDMAN',    'Dedman College of Humanities and Sciences',        2),
 ('LAW',       'Dedman School of Law',                             3),
 ('LYLE',      'Lyle School of Engineering',                       4),
 ('MEADOWS',   'Meadows School of the Arts',                       5),
 ('MOODY',     'Moody School of Graduate and Advanced Studies',    6),
 ('PERKINS',   'Perkins School of Theology',                       7),
 ('SIMMONS',   'Simmons School of Education and Human Development',8),
 ('GUILDHALL', 'SMU Guildhall',                                    9)
ON DUPLICATE KEY UPDATE school_name = VALUES(school_name), sort_order = VALUES(sort_order);

-- program_code is what the CSV import uses (for example COX:MSBA or just MSBA).
INSERT INTO programs (school_id, program_code, program_name, degree_type)
SELECT s.school_id, p.program_code, p.program_name, p.degree_type
  FROM (
        SELECT 'COX' AS school_code, 'BBA' AS program_code, 'Bachelor of Business Administration (BBA)' AS program_name, 'Bachelor' AS degree_type
  UNION ALL SELECT 'COX',       'MSBA',     'Master of Science in Business Analytics (MSBA)',     'Masters'
  UNION ALL SELECT 'COX',       'MSF',      'Master of Science in Finance',                       'Masters'
  UNION ALL SELECT 'COX',       'MSA',      'Master of Science in Accounting',                    'Masters'
  UNION ALL SELECT 'COX',       'MBA',      'Master of Business Administration (MBA)',            'Professional'
  UNION ALL SELECT 'DEDMAN',    'BA-BS',    'B.A. or B.S. in a Dedman College major',             'Bachelor'
  UNION ALL SELECT 'DEDMAN',    'MS-STAT',  'M.S. in Statistical Science',                        'Masters'
  UNION ALL SELECT 'DEDMAN',    'PHD-ECON', 'Ph.D. in Economics',                                 'PhD'
  UNION ALL SELECT 'DEDMAN',    'PHD-STAT', 'Ph.D. in Statistical Science',                       'PhD'
  UNION ALL SELECT 'LAW',       'JD',       'Juris Doctor (J.D.)',                                'Professional'
  UNION ALL SELECT 'LAW',       'LLM',      'Master of Laws (LL.M.)',                             'Masters'
  UNION ALL SELECT 'LAW',       'SJD',      'Doctor of the Science of Law (S.J.D.)',              'PhD'
  UNION ALL SELECT 'LYLE',      'BS-CS',    'B.S. in Computer Science',                           'Bachelor'
  UNION ALL SELECT 'LYLE',      'BS-CPE',   'B.S. in Computer Engineering',                       'Bachelor'
  UNION ALL SELECT 'LYLE',      'MS-CS',    'M.S. in Computer Science',                           'Masters'
  UNION ALL SELECT 'LYLE',      'PHD-CS',   'Ph.D. in Computer Science',                          'PhD'
  UNION ALL SELECT 'MEADOWS',   'BFA',      'Bachelor of Fine Arts (BFA)',                        'Bachelor'
  UNION ALL SELECT 'MEADOWS',   'BM',       'Bachelor of Music (BM)',                             'Bachelor'
  UNION ALL SELECT 'PERKINS',   'MDIV',     'Master of Divinity (M.Div.)',                        'Professional'
  UNION ALL SELECT 'PERKINS',   'MTS',      'Master of Theological Studies (M.T.S.)',             'Masters'
  UNION ALL SELECT 'SIMMONS',   'BS-SPRT',  'B.S. in Sport Management',                           'Bachelor'
  UNION ALL SELECT 'SIMMONS',   'BS-EDST',  'B.S. in Educational Studies',                        'Bachelor'
  UNION ALL SELECT 'GUILDHALL', 'MIT',      'Master of Interactive Technology',                   'Masters'
  UNION ALL SELECT 'COX', 'MSM', 'Master of Science in Management', 'Masters'
  UNION ALL SELECT 'DEDMAN', 'BA-ECON', 'B.A. in Economics', 'Bachelor'
  UNION ALL SELECT 'DEDMAN', 'BS-BIOL', 'B.S. in Biological Sciences', 'Bachelor'
  UNION ALL SELECT 'DEDMAN', 'BS-CHEM', 'B.S. in Chemistry', 'Bachelor'
  UNION ALL SELECT 'DEDMAN', 'BS-MATH', 'B.S. in Mathematics', 'Bachelor'
  UNION ALL SELECT 'DEDMAN', 'BA-PSYC', 'B.A. in Psychology', 'Bachelor'
  UNION ALL SELECT 'DEDMAN', 'BA-PLSC', 'B.A. in Political Science', 'Bachelor'
  UNION ALL SELECT 'DEDMAN', 'BA-ENGL', 'B.A. in English', 'Bachelor'
  UNION ALL SELECT 'DEDMAN', 'PHD-CHEM', 'Ph.D. in Chemistry', 'PhD'
  UNION ALL SELECT 'DEDMAN', 'PHD-BIOL', 'Ph.D. in Biological Sciences', 'PhD'
  UNION ALL SELECT 'DEDMAN', 'PHD-MATH', 'Ph.D. in Mathematics', 'PhD'
  UNION ALL SELECT 'LAW', 'LLM-TAX', 'LL.M. in Taxation', 'Masters'
  UNION ALL SELECT 'LYLE', 'BS-ME', 'B.S. in Mechanical Engineering', 'Bachelor'
  UNION ALL SELECT 'LYLE', 'BS-EE', 'B.S. in Electrical Engineering', 'Bachelor'
  UNION ALL SELECT 'LYLE', 'BS-CE', 'B.S. in Civil Engineering', 'Bachelor'
  UNION ALL SELECT 'LYLE', 'MS-EM', 'M.S. in Engineering Management', 'Masters'
  UNION ALL SELECT 'LYLE', 'MS-ME', 'M.S. in Mechanical Engineering', 'Masters'
  UNION ALL SELECT 'LYLE', 'PHD-ME', 'Ph.D. in Mechanical Engineering', 'PhD'
  UNION ALL SELECT 'LYLE', 'PHD-EE', 'Ph.D. in Electrical Engineering', 'PhD'
  UNION ALL SELECT 'MEADOWS', 'BA-JOUR', 'B.A. in Journalism', 'Bachelor'
  UNION ALL SELECT 'MEADOWS', 'BA-FILM', 'B.A. in Film and Media Arts', 'Bachelor'
  UNION ALL SELECT 'MEADOWS', 'MFA', 'Master of Fine Arts (MFA)', 'Masters'
  UNION ALL SELECT 'MEADOWS', 'MM', 'Master of Music (MM)', 'Masters'
  UNION ALL SELECT 'PERKINS', 'MSM', 'Master of Sacred Music (M.S.M.)', 'Masters'
  UNION ALL SELECT 'PERKINS', 'DMIN', 'Doctor of Ministry (D.Min.)', 'Professional'
  UNION ALL SELECT 'SIMMONS', 'MED', 'Master of Education (M.Ed.)', 'Masters'
  UNION ALL SELECT 'SIMMONS', 'MS-COUN', 'M.S. in Counseling', 'Masters'
  UNION ALL SELECT 'SIMMONS', 'MLS', 'Master of Liberal Studies (M.L.S.)', 'Masters'
  UNION ALL SELECT 'SIMMONS', 'PHD-EDUC', 'Ph.D. in Education', 'PhD'
       ) p
  JOIN schools s ON s.school_code = p.school_code
ON DUPLICATE KEY UPDATE program_name = VALUES(program_name), degree_type = VALUES(degree_type);
