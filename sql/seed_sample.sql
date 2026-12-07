-- Pony Funds: FICTIONAL sample catalog (DML). Every award here is made up.
-- Run after sql/schema.sql and sql/reference_data.sql.
-- Generated from data/sample_catalog.csv by scripts/make_seed_sql.py

START TRANSACTION;

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (1, 'Freshman Scholarship A', 'Maple Grove Community Fund', 'Scholarship', 'Supports first-year students who are the first in their family to attend college.', 1000, '2027-01-15', 'Incoming', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (1, 'Freshman');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (1, 'Eligibility', 'First in your family to attend a four-year college', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (1, 'Eligibility', 'Minimum GPA to be eligible', 3.0, 2);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (1, 'Selection', 'Short essay about your goals', NULL, 3);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (1, 'Renewal', 'Stay enrolled full time', NULL, 4);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (1, 'Renewal', 'Minimum GPA to keep the award', 3.25, 5);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 1, interest_id FROM interests WHERE interest_name = 'First-Generation';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 1, interest_id FROM interests WHERE interest_name = 'Leadership';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (2, 'Freshman Scholarship B', 'Riverbend Alumni Circle', 'Scholarship', 'Helps new students starting a science, technology, engineering, or math degree.', 2500, '2027-02-01', 'Incoming', 'Automatic with admission', 'your first-year SMU application, when you list an intended STEM major', NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (2, 'Freshman');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 2, school_id FROM schools WHERE school_code = 'LYLE';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 2, school_id FROM schools WHERE school_code = 'DEDMAN';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (2, 'Selection', 'Strength of your high school math and science courses', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (2, 'Renewal', 'Stay in a STEM major', NULL, 2);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (2, 'Renewal', 'Minimum GPA to keep the award', 3.0, 3);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 2, interest_id FROM interests WHERE interest_name = 'STEM';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 2, interest_id FROM interests WHERE interest_name = 'Engineering';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (3, 'Freshman Scholarship C', 'Lantern Arts Society', 'Scholarship', 'For first-year students pursuing visual arts, music, or theater.', 750, '2027-03-10', 'Incoming', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'MEADOWS'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (3, 'Freshman');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 3, school_id FROM schools WHERE school_code = 'MEADOWS';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 3, program_id FROM programs WHERE program_code = 'BFA';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 3, school_id FROM programs WHERE program_code = 'BFA';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 3, program_id FROM programs WHERE program_code = 'BM';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 3, school_id FROM programs WHERE program_code = 'BM';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (3, 'Eligibility', 'Admitted to a BFA or BM program', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (3, 'Selection', 'Portfolio or audition', NULL, 2);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 3, interest_id FROM interests WHERE interest_name = 'Arts';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 3, interest_id FROM interests WHERE interest_name = 'Humanities';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (4, 'Freshman Scholarship D', 'Harbor Light Foundation', 'Scholarship', 'Recognizes incoming students with a strong record of community service. Award amount varies each year.', NULL, '2027-04-01', 'Incoming', 'Unconfirmed', NULL, NULL, NULL, NULL, 'Needs verification', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (4, 'Freshman');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (4, 'Eligibility', 'Volunteer service during high school', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 4, interest_id FROM interests WHERE interest_name = 'Community Service';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (5, 'Freshman Grant A', 'Northfield Education Trust', 'Grant', 'Need-based grant to help with books, fees, and housing in the first year.', 1500, NULL, 'Both', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (5, 'Freshman');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (5, 'Eligibility', 'Shows financial need on the FAFSA', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 5, interest_id FROM interests WHERE interest_name = 'First-Generation';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (6, 'Sophomore Scholarship A', 'Cedar Point Business League', 'Scholarship', 'Supports second-year business students who show leadership on campus.', 2000, '2027-01-31', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'COX'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (6, 'Sophomore');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 6, school_id FROM schools WHERE school_code = 'COX';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 6, program_id FROM programs WHERE program_code = 'BBA';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 6, school_id FROM programs WHERE program_code = 'BBA';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (6, 'Eligibility', 'Declared or intended BBA major', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (6, 'Eligibility', 'Minimum GPA to be eligible', 3.2, 2);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (6, 'Selection', 'Campus leadership and one faculty reference', NULL, 3);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 6, interest_id FROM interests WHERE interest_name = 'Business';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 6, interest_id FROM interests WHERE interest_name = 'Leadership';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (7, 'Sophomore Scholarship B', 'Brightwater Health Partners', 'Scholarship', 'For second-year students preparing for careers in health care.', 3000, '2027-02-28', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (7, 'Sophomore');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (7, 'Eligibility', 'On a pre-health track (any major)', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (7, 'Selection', 'Essay on why you chose health care', NULL, 2);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 7, interest_id FROM interests WHERE interest_name = 'Health';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 7, interest_id FROM interests WHERE interest_name = 'STEM';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 7, interest_id FROM interests WHERE interest_name = 'Pre-Health';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (8, 'Sophomore Scholarship C', 'Summit Data Collective', 'Scholarship', 'Encourages second-year students exploring data science and analytics.', 1200, '2027-03-15', 'Continuing', 'Department nomination', NULL, 'your statistics or computer science instructor', NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (8, 'Sophomore');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 8, school_id FROM schools WHERE school_code = 'DEDMAN';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 8, school_id FROM schools WHERE school_code = 'LYLE';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (8, 'Eligibility', 'Completed one statistics or programming course', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 8, interest_id FROM interests WHERE interest_name = 'Data Science';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 8, interest_id FROM interests WHERE interest_name = 'STEM';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (9, 'Sophomore Scholarship D', 'Old Mill Civic Club', 'Scholarship', 'Small award for students active in local government or civic groups.', 500, '2026-11-01', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (9, 'Sophomore');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (9, 'Eligibility', 'Any major', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 9, interest_id FROM interests WHERE interest_name = 'Public Service';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (10, 'Sophomore Award A', 'Westgate Teaching Guild', 'Award', 'Recognizes second-year students planning to become teachers.', 800, '2027-04-15', 'Continuing', 'Department nomination', NULL, 'Simmons faculty in the teacher preparation courses', NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'SIMMONS'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (10, 'Sophomore');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 10, school_id FROM schools WHERE school_code = 'SIMMONS';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (10, 'Eligibility', 'Education minor or major', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 10, interest_id FROM interests WHERE interest_name = 'Education';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (11, 'Underclass Grant A', 'Northfield Education Trust', 'Grant', 'Need-based grant for freshmen and sophomores who work while in school.', 2000, '2027-02-15', 'Both', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (11, 'Freshman');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (11, 'Sophomore');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (11, 'Eligibility', 'Shows financial need', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (11, 'Eligibility', 'enrolled full time', NULL, 2);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (11, 'Renewal', 'Reapply each year', NULL, 3);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 11, interest_id FROM interests WHERE interest_name = 'First-Generation';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 11, interest_id FROM interests WHERE interest_name = 'Community Service';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (12, 'Underclass Grant B', 'Pinecrest Engineering Society', 'Grant', 'Covers materials for first- and second-year engineering design projects.', 1800, NULL, 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'LYLE'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (12, 'Freshman');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (12, 'Sophomore');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 12, school_id FROM schools WHERE school_code = 'LYLE';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (12, 'Eligibility', 'Member of an engineering project team', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 12, interest_id FROM interests WHERE interest_name = 'Engineering';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 12, interest_id FROM interests WHERE interest_name = 'Research';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (13, 'Underclass Grant C', 'Clearview Family Foundation', 'Grant', 'Flexible grant for underclass students studying history, philosophy, or languages.', NULL, '2027-05-01', 'Both', 'Unconfirmed', NULL, NULL, NULL, NULL, 'Needs verification', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (13, 'Freshman');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (13, 'Sophomore');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 13, school_id FROM schools WHERE school_code = 'DEDMAN';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 13, interest_id FROM interests WHERE interest_name = 'Humanities';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (14, 'Underclass Award A', 'Riverbend Alumni Circle', 'Award', 'Honors early leadership in student clubs and organizations.', 600, '2027-01-20', 'Continuing', 'Department nomination', NULL, 'your student organization''s faculty advisor', NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (14, 'Freshman');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (14, 'Sophomore');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (14, 'Eligibility', 'Holds a student organization officer role', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 14, interest_id FROM interests WHERE interest_name = 'Leadership';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (15, 'Underclass Award B', 'Lantern Arts Society', 'Award', 'Annual creative showcase award for first- and second-year students.', 400, '2027-03-31', 'Both', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (15, 'Freshman');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (15, 'Sophomore');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 15, school_id FROM schools WHERE school_code = 'MEADOWS';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (15, 'Eligibility', 'Submit one original creative piece', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 15, interest_id FROM interests WHERE interest_name = 'Arts';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (16, 'Junior Scholarship A', 'Cedar Point Business League', 'Scholarship', 'Helps third-year business students cover costs during an internship semester.', 3500, '2027-02-10', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'COX'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (16, 'Junior');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 16, school_id FROM schools WHERE school_code = 'COX';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 16, program_id FROM programs WHERE program_code = 'BBA';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 16, school_id FROM programs WHERE program_code = 'BBA';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (16, 'Eligibility', 'BBA major with an internship planned', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (16, 'Eligibility', 'Minimum GPA to be eligible', 3.0, 2);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (16, 'Selection', 'Resume and a short essay', NULL, 3);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 16, interest_id FROM interests WHERE interest_name = 'Business';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (17, 'Junior Scholarship B', 'Brightwater Health Partners', 'Scholarship', 'For juniors doing health research with a faculty mentor.', 4000, '2027-03-01', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (17, 'Junior');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 17, school_id FROM schools WHERE school_code = 'DEDMAN';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (17, 'Eligibility', 'Pre-health or public health research with a mentor', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (17, 'Eligibility', 'Minimum GPA to be eligible', 3.4, 2);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 17, interest_id FROM interests WHERE interest_name = 'Health';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 17, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 17, interest_id FROM interests WHERE interest_name = 'Pre-Health';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (18, 'Junior Scholarship C', 'Harbor Light Foundation', 'Scholarship', 'Supports juniors who organize service projects. Amount and deadline to be announced.', NULL, NULL, 'Both', 'Unconfirmed', NULL, NULL, NULL, NULL, 'Needs verification', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (18, 'Junior');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (18, 'Eligibility', 'Leads a service project', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 18, interest_id FROM interests WHERE interest_name = 'Community Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 18, interest_id FROM interests WHERE interest_name = 'Public Service';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (19, 'Junior Grant A', 'Summit Data Collective', 'Grant', 'Funds a semester-long data project chosen by the student.', 2200, '2027-04-10', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (19, 'Junior');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 19, school_id FROM schools WHERE school_code = 'DEDMAN';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 19, school_id FROM schools WHERE school_code = 'LYLE';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (19, 'Eligibility', 'Undergraduate research proposal', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 19, interest_id FROM interests WHERE interest_name = 'Data Science';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 19, interest_id FROM interests WHERE interest_name = 'Research';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (20, 'Senior Scholarship A', 'Westgate Teaching Guild', 'Scholarship', 'Helps seniors during their unpaid student-teaching semester.', 2500, '2027-01-25', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'SIMMONS'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (20, 'Senior');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 20, school_id FROM schools WHERE school_code = 'SIMMONS';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 20, program_id FROM programs WHERE program_code = 'BS-EDST';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 20, school_id FROM programs WHERE program_code = 'BS-EDST';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (20, 'Eligibility', 'Completing student teaching this year', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 20, interest_id FROM interests WHERE interest_name = 'Education';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (21, 'Senior Scholarship B', 'Pinecrest Engineering Society', 'Scholarship', 'Supports seniors completing an engineering capstone project.', 5000, '2027-02-20', 'Continuing', 'Department nomination', NULL, 'your capstone faculty advisor', NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'LYLE'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (21, 'Senior');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 21, school_id FROM schools WHERE school_code = 'LYLE';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (21, 'Selection', 'Capstone project quality', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 21, interest_id FROM interests WHERE interest_name = 'Engineering';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 21, interest_id FROM interests WHERE interest_name = 'STEM';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (22, 'Senior Scholarship C', 'Old Mill Civic Club', 'Scholarship', 'For seniors heading into law or public service careers.', 1000, '2026-10-15', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (22, 'Senior');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (22, 'Eligibility', 'Plans to attend law school or work in government', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 22, interest_id FROM interests WHERE interest_name = 'Public Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 22, interest_id FROM interests WHERE interest_name = 'Law';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 22, interest_id FROM interests WHERE interest_name = 'Pre-Law';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (23, 'Senior Award A', 'Maple Grove Community Fund', 'Award', 'Celebrates first-generation students finishing their degree.', 1500, '2027-05-15', 'Continuing', 'Department nomination', NULL, 'your academic advisor', NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (23, 'Senior');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (23, 'Eligibility', 'First-generation graduating senior', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 23, interest_id FROM interests WHERE interest_name = 'First-Generation';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 23, interest_id FROM interests WHERE interest_name = 'Leadership';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (24, 'Upperclass Fellowship A', 'Clearview Family Foundation', 'Fellowship', 'Summer research fellowship with a stipend for juniors and seniors.', 6000, '2027-02-05', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (24, 'Junior');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (24, 'Senior');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (24, 'Eligibility', 'A faculty member agrees to mentor you', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (24, 'Selection', 'Research proposal and faculty letter', NULL, 2);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 24, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 24, interest_id FROM interests WHERE interest_name = 'Humanities';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (25, 'Upperclass Fellowship B', 'Summit Data Collective', 'Fellowship', 'Paid summer fellowship working on community data projects.', 7500, NULL, 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (25, 'Junior');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (25, 'Senior');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 25, school_id FROM schools WHERE school_code = 'COX';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 25, school_id FROM schools WHERE school_code = 'DEDMAN';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 25, school_id FROM schools WHERE school_code = 'LYLE';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (25, 'Eligibility', 'Programming experience in Python or R', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 25, interest_id FROM interests WHERE interest_name = 'Data Science';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 25, interest_id FROM interests WHERE interest_name = 'STEM';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 25, interest_id FROM interests WHERE interest_name = 'Research';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (26, 'Upperclass Grant A', 'Riverbend Alumni Circle', 'Grant', 'Seed grant for juniors and seniors launching a venture.', 1200, '2027-03-20', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (26, 'Junior');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (26, 'Senior');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (26, 'Eligibility', 'Starting a student business or nonprofit', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (26, 'Selection', 'Two-page plan and a short pitch', NULL, 2);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 26, interest_id FROM interests WHERE interest_name = 'Business';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 26, interest_id FROM interests WHERE interest_name = 'Leadership';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (27, 'Upperclass Grant B', 'Brightwater Health Partners', 'Grant', 'Travel and supply grant for health-focused service projects.', NULL, '2027-04-30', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (27, 'Junior');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (27, 'Senior');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (27, 'Eligibility', 'Volunteer at a clinic or health nonprofit', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 27, interest_id FROM interests WHERE interest_name = 'Health';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 27, interest_id FROM interests WHERE interest_name = 'Community Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 27, interest_id FROM interests WHERE interest_name = 'Pre-Health';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (28, 'Graduate Fellowship A', 'Northfield Education Trust', 'Fellowship', 'One-year fellowship for graduate students researching education.', 10000, '2027-01-30', 'Both', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (28, 'Graduate');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 28, school_id FROM schools WHERE school_code = 'SIMMONS';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 28, school_id FROM schools WHERE school_code = 'MOODY';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (28, 'Eligibility', 'Full-time graduate student', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (28, 'Selection', 'Research statement', NULL, 2);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (28, 'Renewal', 'One year only', NULL, 3);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (28, 'Renewal', 'not renewable', NULL, 4);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 28, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 28, interest_id FROM interests WHERE interest_name = 'Education';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (29, 'Graduate Fellowship B', 'Clearview Family Foundation', 'Fellowship', 'Supports graduate students writing a thesis or major creative project.', 8000, '2027-03-05', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (29, 'Graduate');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 29, school_id FROM schools WHERE school_code = 'DEDMAN';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 29, school_id FROM schools WHERE school_code = 'MEADOWS';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (29, 'Eligibility', 'Thesis or creative project approved by your program', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 29, interest_id FROM interests WHERE interest_name = 'Humanities';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 29, interest_id FROM interests WHERE interest_name = 'Arts';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (30, 'Graduate Scholarship A', 'Cedar Point Business League', 'Scholarship', 'Tuition help for students entering a Cox specialized master''s program.', 5000, NULL, 'Incoming', 'Automatic with admission', 'your application to the Cox MSBA, MS in Finance, or MS in Accounting program', NULL, NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'COX'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (30, 'Masters');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 30, school_id FROM schools WHERE school_code = 'COX';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 30, program_id FROM programs WHERE program_code = 'MSBA';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 30, school_id FROM programs WHERE program_code = 'MSBA';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 30, program_id FROM programs WHERE program_code = 'MSF';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 30, school_id FROM programs WHERE program_code = 'MSF';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 30, program_id FROM programs WHERE program_code = 'MSA';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 30, school_id FROM programs WHERE program_code = 'MSA';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (30, 'Selection', 'Admission application as a whole', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (30, 'Renewal', 'One-year award', NULL, 2);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 30, interest_id FROM interests WHERE interest_name = 'Business';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 30, interest_id FROM interests WHERE interest_name = 'Data Science';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (31, 'Graduate Assistantship A', 'Summit Data Collective', 'Assistantship', 'Paid research assistant role with partial tuition support.', 12000, '2027-04-01', 'Continuing', 'Department nomination', NULL, 'your graduate program director', NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (31, 'Graduate');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 31, school_id FROM schools WHERE school_code = 'DEDMAN';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 31, school_id FROM schools WHERE school_code = 'LYLE';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (31, 'Eligibility', 'Available for 20 hours per week', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (31, 'Renewal', 'Satisfactory work each semester', NULL, 2);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (31, 'Renewal', 'Minimum GPA to keep the award', 3.0, 3);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 31, interest_id FROM interests WHERE interest_name = 'Data Science';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 31, interest_id FROM interests WHERE interest_name = 'Research';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (32, 'Professional Program Scholarship A', 'Old Mill Civic Club', 'Scholarship', 'Supports law students planning public interest careers.', 7500, '2027-02-15', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'LAW'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (32, 'Professional');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 32, school_id FROM schools WHERE school_code = 'LAW';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 32, program_id FROM programs WHERE program_code = 'JD';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 32, school_id FROM programs WHERE program_code = 'JD';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (32, 'Eligibility', 'Enrolled in the J.D. program', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (32, 'Selection', 'Public interest experience and an essay', NULL, 2);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 32, interest_id FROM interests WHERE interest_name = 'Law';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 32, interest_id FROM interests WHERE interest_name = 'Public Service';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (33, 'Professional Program Scholarship B', 'Brightwater Health Partners', 'Scholarship', 'Supports students preparing for chaplaincy or health-related ministry.', 9000, '2027-03-31', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'PERKINS'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (33, 'Professional');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 33, school_id FROM schools WHERE school_code = 'PERKINS';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 33, program_id FROM programs WHERE program_code = 'MDIV';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 33, school_id FROM programs WHERE program_code = 'MDIV';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (33, 'Eligibility', 'Enrolled in the M.Div. program', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (33, 'Selection', 'Statement about chaplaincy goals', NULL, 2);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 33, interest_id FROM interests WHERE interest_name = 'Health';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 33, interest_id FROM interests WHERE interest_name = 'Community Service';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (34, 'Professional Program Grant A', 'Cedar Point Business League', 'Grant', 'Need-based grant for entering MBA students. Amount varies with need.', NULL, '2027-05-10', 'Incoming', 'Automatic with admission', 'your Cox MBA application plus the financial need form', NULL, NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'COX'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (34, 'Professional');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 34, school_id FROM schools WHERE school_code = 'COX';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 34, program_id FROM programs WHERE program_code = 'MBA';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 34, school_id FROM programs WHERE program_code = 'MBA';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (34, 'Eligibility', 'Shows financial need', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 34, interest_id FROM interests WHERE interest_name = 'Business';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 34, interest_id FROM interests WHERE interest_name = 'Leadership';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (35, 'PhD Fellowship A', 'Pinecrest Engineering Society', 'Fellowship', 'Multi-year fellowship with stipend for new engineering doctoral students.', 30000, '2027-01-10', 'Incoming', 'Automatic with admission', 'your application to a Lyle Ph.D. program', NULL, NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'LYLE'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (35, 'PhD');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 35, school_id FROM schools WHERE school_code = 'LYLE';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (35, 'Selection', 'Research fit and letters in your admission file', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (35, 'Renewal', 'Satisfactory progress each year', NULL, 2);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (35, 'Renewal', 'Minimum GPA to keep the award', 3.0, 3);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 35, interest_id FROM interests WHERE interest_name = 'Engineering';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 35, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 35, interest_id FROM interests WHERE interest_name = 'STEM';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (36, 'PhD Fellowship B', 'Clearview Family Foundation', 'Fellowship', 'Dissertation-year fellowship for Ph.D. students in economics.', 25000, '2027-02-01', 'Continuing', 'Department nomination', NULL, 'your Ph.D. program director', NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'DEDMAN'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (36, 'PhD');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 36, school_id FROM schools WHERE school_code = 'DEDMAN';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 36, program_id FROM programs WHERE program_code = 'PHD-ECON';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 36, school_id FROM programs WHERE program_code = 'PHD-ECON';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (36, 'Eligibility', 'Advanced to candidacy', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 36, interest_id FROM interests WHERE interest_name = 'Humanities';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 36, interest_id FROM interests WHERE interest_name = 'Research';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (37, 'PhD Fellowship C', 'Brightwater Health Partners', 'Fellowship', 'Fellowship for doctoral research on community health.', 28000, NULL, 'Both', 'Unconfirmed', NULL, NULL, NULL, NULL, 'Needs verification', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (37, 'PhD');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 37, school_id FROM schools WHERE school_code = 'DEDMAN';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 37, interest_id FROM interests WHERE interest_name = 'Health';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 37, interest_id FROM interests WHERE interest_name = 'Research';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (38, 'PhD Fellowship D', 'Summit Data Collective', 'Fellowship', 'Fellowship for doctoral students using data for social good.', 32000, '2027-03-15', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (38, 'PhD');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 38, school_id FROM schools WHERE school_code = 'DEDMAN';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 38, school_id FROM schools WHERE school_code = 'LYLE';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 38, program_id FROM programs WHERE program_code = 'PHD-CS';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 38, school_id FROM programs WHERE program_code = 'PHD-CS';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 38, program_id FROM programs WHERE program_code = 'PHD-STAT';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 38, school_id FROM programs WHERE program_code = 'PHD-STAT';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (38, 'Eligibility', 'Ph.D. student in computer science or statistical science', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (38, 'Selection', 'Research proposal and two letters', NULL, 2);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (38, 'Renewal', 'Renewable for a second year', NULL, 3);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (38, 'Renewal', 'Minimum GPA to keep the award', 3.5, 4);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 38, interest_id FROM interests WHERE interest_name = 'Data Science';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 38, interest_id FROM interests WHERE interest_name = 'STEM';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 38, interest_id FROM interests WHERE interest_name = 'Research';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (39, 'PhD Research Grant A', 'Northfield Education Trust', 'Grant', 'Covers research costs such as travel, surveys, or equipment.', 5000, '2027-02-25', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (39, 'PhD');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 39, school_id FROM schools WHERE school_code = 'SIMMONS';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 39, school_id FROM schools WHERE school_code = 'MOODY';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (39, 'Eligibility', 'Approved dissertation proposal', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 39, interest_id FROM interests WHERE interest_name = 'Education';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 39, interest_id FROM interests WHERE interest_name = 'Research';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (40, 'PhD Research Grant B', 'Lantern Arts Society', 'Grant', 'Small grant for archive visits and creative research.', 3000, '2027-04-20', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (40, 'PhD');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 40, school_id FROM schools WHERE school_code = 'MEADOWS';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 40, school_id FROM schools WHERE school_code = 'DEDMAN';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (40, 'Eligibility', 'Doctoral research in the arts or humanities', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 40, interest_id FROM interests WHERE interest_name = 'Arts';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 40, interest_id FROM interests WHERE interest_name = 'Humanities';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (41, 'PhD Assistantship A', 'Maple Grove Community Fund', 'Assistantship', 'Teaching assistantship with tuition waiver for doctoral students.', 22000, '2027-03-01', 'Both', 'Department nomination', NULL, 'the Simmons doctoral program committee', NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (41, 'PhD');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 41, school_id FROM schools WHERE school_code = 'SIMMONS';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (41, 'Eligibility', 'Available for 20 hours per week', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 41, interest_id FROM interests WHERE interest_name = 'Education';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 41, interest_id FROM interests WHERE interest_name = 'Community Service';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (42, 'PhD Assistantship B', 'Pinecrest Engineering Society', 'Assistantship', 'Lab research assistantship with stipend and tuition support.', 24000, NULL, 'Both', 'Department nomination', NULL, 'the faculty director of your lab', NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (42, 'PhD');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 42, school_id FROM schools WHERE school_code = 'LYLE';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 42, program_id FROM programs WHERE program_code = 'PHD-CS';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 42, school_id FROM programs WHERE program_code = 'PHD-CS';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 42, interest_id FROM interests WHERE interest_name = 'Engineering';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 42, interest_id FROM interests WHERE interest_name = 'Research';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (43, 'PhD Dissertation Award A', 'Westgate Teaching Guild', 'Award', 'Recognizes an outstanding dissertation in any field.', 2000, '2027-05-30', 'Continuing', 'Department nomination', NULL, 'your dissertation committee chair', NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'MOODY'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (43, 'PhD');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (43, 'Eligibility', 'Defending your dissertation this academic year', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 43, interest_id FROM interests WHERE interest_name = 'Education';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 43, interest_id FROM interests WHERE interest_name = 'Research';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (44, 'MSBA Incoming Merit Award', 'Hilltop Analytics Alumni Circle', 'Scholarship', 'Merit award for students entering the MSBA program.', 10000, '2027-01-15', 'Incoming', 'Automatic with admission', 'your application to the Cox MSBA program', NULL, NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'COX'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (44, 'Masters');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 44, school_id FROM schools WHERE school_code = 'COX';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 44, program_id FROM programs WHERE program_code = 'MSBA';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 44, school_id FROM programs WHERE program_code = 'MSBA';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (44, 'Eligibility', 'Admitted to the full-time MSBA program', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (44, 'Selection', 'Undergraduate record, work experience, and admission interview', NULL, 2);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (44, 'Renewal', 'Stay enrolled full time in the MSBA', NULL, 3);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (44, 'Renewal', 'Minimum GPA to keep the award', 3.0, 4);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 44, interest_id FROM interests WHERE interest_name = 'Business';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 44, interest_id FROM interests WHERE interest_name = 'Data Science';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (45, 'Mustang All-Class Service Award', 'Hilltop Service Network', 'Award', 'Open to every SMU student, from first year to graduate school.', 1000, '2027-03-01', 'Both', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (45, 'Freshman');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (45, 'Sophomore');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (45, 'Junior');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (45, 'Senior');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (45, 'Graduate');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (45, 'Eligibility', 'Enrolled at SMU in any school or program', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (45, 'Selection', 'Description of a service project you led', NULL, 2);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 45, interest_id FROM interests WHERE interest_name = 'Community Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 45, interest_id FROM interests WHERE interest_name = 'Leadership';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (46, 'Pre-Law Writing Award', 'Old Mill Civic Club', 'Award', 'Essay prize for undergraduates planning to apply to law school.', 750, '2027-02-28', 'Continuing', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (46, 'Junior');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (46, 'Senior');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (46, 'Eligibility', 'Undergraduate planning to attend law school', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (46, 'Selection', 'Essay of up to 1,500 words', NULL, 2);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 46, interest_id FROM interests WHERE interest_name = 'Pre-Law';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 46, interest_id FROM interests WHERE interest_name = 'Law';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 46, interest_id FROM interests WHERE interest_name = 'Humanities';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (47, 'First-Year Pre-Law Scholars Award', 'Riverbend Bar Foundation', 'Scholarship', 'For first- and second-year undergraduates in any major who plan to go to law school.', 1200, '2027-03-15', 'Both', 'Separate application', NULL, NULL, NULL, NULL, 'Confirmed', NULL, 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (47, 'Freshman');
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (47, 'Sophomore');
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (47, 'Eligibility', 'Freshman or sophomore in any SMU school', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (47, 'Selection', 'Short essay on why you want to study law', NULL, 2);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (47, 'Selection', 'One reference', NULL, 3);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 47, interest_id FROM interests WHERE interest_name = 'Pre-Law';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 47, interest_id FROM interests WHERE interest_name = 'Law';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 47, interest_id FROM interests WHERE interest_name = 'Leadership';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (48, 'Guildhall Entering Cohort Fellowship', 'Lone Oak Game Makers Guild', 'Fellowship', 'Helps new Guildhall students with software and equipment costs.', 6000, NULL, 'Incoming', 'Automatic with admission', 'your application to the Guildhall master''s program', NULL, NULL, NULL, 'Confirmed', (SELECT school_id FROM schools WHERE school_code = 'GUILDHALL'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (48, 'Masters');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 48, school_id FROM schools WHERE school_code = 'GUILDHALL';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 48, program_id FROM programs WHERE program_code = 'MIT';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 48, school_id FROM programs WHERE program_code = 'MIT';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (48, 'Selection', 'Portfolio in your admission file', NULL, 1);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 48, interest_id FROM interests WHERE interest_name = 'Arts';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 48, interest_id FROM interests WHERE interest_name = 'STEM';

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, award_amount, deadline, student_status, consideration_method, admission_trigger, nominator, info_url, application_url, eligibility_status, admin_school_id, is_sample) VALUES (49, 'Law Entering Class Scholarship', 'Bluebonnet Bar Foundation', 'Scholarship', 'Scholarship for students entering the J.D. program. Amount not published.', NULL, NULL, 'Incoming', 'Automatic with admission', 'your J.D. application', NULL, NULL, NULL, 'Needs verification', (SELECT school_id FROM schools WHERE school_code = 'LAW'), 1);
INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES (49, 'Professional');
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 49, school_id FROM schools WHERE school_code = 'LAW';
INSERT INTO scholarship_programs (scholarship_id, program_id) SELECT 49, program_id FROM programs WHERE program_code = 'JD';
INSERT IGNORE INTO scholarship_schools (scholarship_id, school_id) SELECT 49, school_id FROM programs WHERE program_code = 'JD';
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (49, 'Selection', 'Admission file as a whole', NULL, 1);
INSERT INTO award_criteria (scholarship_id, criterion_type, description, min_gpa, sort_order) VALUES (49, 'Renewal', 'Good academic standing', NULL, 2);
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 49, interest_id FROM interests WHERE interest_name = 'Law';

COMMIT;
