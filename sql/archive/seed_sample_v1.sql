-- Pony Funds: FICTIONAL sample catalog (DML). Every listing here is made up.
-- Run after sql/schema.sql:  mysql -u <user> -p ponyfunds < sql/seed_sample.sql
-- Generated from data/sample_catalog.csv by scripts/make_seed_sql.py

START TRANSACTION;

INSERT INTO scholarships (scholarship_id, title, provider, funding_type, description, eligibility_notes, award_amount, deadline, official_url, is_sample) VALUES
 (1, 'Freshman Scholarship A', 'Maple Grove Community Fund', 'Scholarship', 'Supports first-year students who are the first in their family to attend college.', 'First-year students with a 3.0 GPA or higher', 1000, '2027-01-15', NULL, 1),
 (2, 'Freshman Scholarship B', 'Riverbend Alumni Circle', 'Scholarship', 'Helps new students starting a science, technology, engineering, or math degree.', 'Declared or intended STEM major', 2500, '2027-02-01', NULL, 1),
 (3, 'Freshman Scholarship C', 'Lantern Arts Society', 'Scholarship', 'For first-year students pursuing visual arts, music, theater, or creative writing.', 'Portfolio or writing sample required', 750, '2027-03-10', NULL, 1),
 (4, 'Freshman Scholarship D', 'Harbor Light Foundation', 'Scholarship', 'Recognizes incoming students with a strong record of community service. Award amount varies each year.', 'At least 40 hours of volunteer work in high school', NULL, '2027-04-01', NULL, 1),
 (5, 'Freshman Grant A', 'Northfield Education Trust', 'Grant', 'Need-based grant to help with books, fees, and housing in the first year.', 'Shows financial need on the FAFSA', 1500, NULL, NULL, 1),
 (6, 'Sophomore Scholarship A', 'Cedar Point Business League', 'Scholarship', 'Supports second-year business students who show leadership on campus.', 'Business or economics major, 3.2 GPA', 2000, '2027-01-31', NULL, 1),
 (7, 'Sophomore Scholarship B', 'Brightwater Health Partners', 'Scholarship', 'For second-year students preparing for careers in health care.', 'Pre-health or nursing track', 3000, '2027-02-28', NULL, 1),
 (8, 'Sophomore Scholarship C', 'Summit Data Collective', 'Scholarship', 'Encourages second-year students exploring data science and analytics.', 'Completed one statistics or programming course', 1200, '2027-03-15', NULL, 1),
 (9, 'Sophomore Scholarship D', 'Old Mill Civic Club', 'Scholarship', 'Small award for students active in local government or civic groups.', 'Any major', 500, '2026-11-01', NULL, 1),
 (10, 'Sophomore Award A', 'Westgate Teaching Guild', 'Award', 'Recognizes second-year students planning to become teachers.', 'Education minor or major', 800, '2027-04-15', NULL, 1),
 (11, 'Underclass Grant A', 'Northfield Education Trust', 'Grant', 'Need-based grant for freshmen and sophomores who work while in school.', 'Shows financial need; full-time enrollment', 2000, '2027-02-15', NULL, 1),
 (12, 'Underclass Grant B', 'Pinecrest Engineering Society', 'Grant', 'Covers materials for first- and second-year engineering design projects.', 'Engineering students joining a project team', 1800, NULL, NULL, 1),
 (13, 'Underclass Grant C', 'Clearview Family Foundation', 'Grant', 'Flexible grant for underclass students studying history, philosophy, or languages.', 'Humanities or social science courses', NULL, '2027-05-01', NULL, 1),
 (14, 'Underclass Award A', 'Riverbend Alumni Circle', 'Award', 'Honors early leadership in student clubs and organizations.', 'Holds a student organization officer role', 600, '2027-01-20', NULL, 1),
 (15, 'Underclass Award B', 'Lantern Arts Society', 'Award', 'Annual creative showcase award for first- and second-year students.', 'Submit one original creative piece', 400, '2027-03-31', NULL, 1),
 (16, 'Junior Scholarship A', 'Cedar Point Business League', 'Scholarship', 'Helps third-year business students cover costs during an internship semester.', 'Business major with an internship planned', 3500, '2027-02-10', NULL, 1),
 (17, 'Junior Scholarship B', 'Brightwater Health Partners', 'Scholarship', 'For juniors doing health research with a faculty mentor.', 'Pre-med or public health, 3.4 GPA', 4000, '2027-03-01', NULL, 1),
 (18, 'Junior Scholarship C', 'Harbor Light Foundation', 'Scholarship', 'Supports juniors who organize service projects. Amount and deadline to be announced.', 'Leads a service project', NULL, NULL, NULL, 1),
 (19, 'Junior Grant A', 'Summit Data Collective', 'Grant', 'Funds a semester-long data project chosen by the student.', 'Undergraduate research proposal', 2200, '2027-04-10', NULL, 1),
 (20, 'Senior Scholarship A', 'Westgate Teaching Guild', 'Scholarship', 'Helps seniors during their unpaid student-teaching semester.', 'Completing student teaching this year', 2500, '2027-01-25', NULL, 1),
 (21, 'Senior Scholarship B', 'Pinecrest Engineering Society', 'Scholarship', 'Supports seniors completing an engineering capstone project.', 'Senior capstone in engineering', 5000, '2027-02-20', NULL, 1),
 (22, 'Senior Scholarship C', 'Old Mill Civic Club', 'Scholarship', 'For seniors heading into law or public service careers.', 'Plans to attend law school or work in government', 1000, '2026-10-15', NULL, 1),
 (23, 'Senior Award A', 'Maple Grove Community Fund', 'Award', 'Celebrates first-generation students finishing their degree.', 'First-generation graduating senior', 1500, '2027-05-15', NULL, 1),
 (24, 'Upperclass Fellowship A', 'Clearview Family Foundation', 'Fellowship', 'Summer research fellowship with a stipend for juniors and seniors.', 'Faculty recommendation letter', 6000, '2027-02-05', NULL, 1),
 (25, 'Upperclass Fellowship B', 'Summit Data Collective', 'Fellowship', 'Paid summer fellowship working on community data projects.', 'Programming experience in Python or R', 7500, NULL, NULL, 1),
 (26, 'Upperclass Grant A', 'Riverbend Alumni Circle', 'Grant', 'Seed grant for juniors and seniors launching a venture.', 'Starting a student business or nonprofit', 1200, '2027-03-20', NULL, 1),
 (27, 'Upperclass Grant B', 'Brightwater Health Partners', 'Grant', 'Travel and supply grant for health-focused service projects.', 'Volunteer at a clinic or health nonprofit', NULL, '2027-04-30', NULL, 1),
 (28, 'Graduate Fellowship A', 'Northfield Education Trust', 'Fellowship', 'One-year fellowship for graduate students researching education.', 'Full-time graduate student in any program', 10000, '2027-01-30', NULL, 1),
 (29, 'Graduate Fellowship B', 'Clearview Family Foundation', 'Fellowship', 'Supports graduate students writing a thesis or major creative project.', 'Graduate study in humanities or the arts', 8000, '2027-03-05', NULL, 1),
 (30, 'Graduate Scholarship A', 'Cedar Point Business League', 'Scholarship', 'Tuition help for master''s students in analytics programs.', 'Master''s students in business analytics or related fields', 5000, NULL, NULL, 1),
 (31, 'Graduate Assistantship A', 'Summit Data Collective', 'Assistantship', 'Paid research assistant role with partial tuition support.', '20 hours per week research assistant role', 12000, '2027-04-01', NULL, 1),
 (32, 'Professional Program Scholarship A', 'Old Mill Civic Club', 'Scholarship', 'Supports law students planning public interest careers.', 'Enrolled in a law (JD) program', 7500, '2027-02-15', NULL, 1),
 (33, 'Professional Program Scholarship B', 'Brightwater Health Partners', 'Scholarship', 'Tuition support for students in health professional programs.', 'Enrolled in a medical, nursing, or pharmacy program', 9000, '2027-03-31', NULL, 1),
 (34, 'Professional Program Grant A', 'Cedar Point Business League', 'Grant', 'Need-based grant for MBA students. Amount varies with need.', 'Enrolled in an MBA program', NULL, '2027-05-10', NULL, 1),
 (35, 'PhD Fellowship A', 'Pinecrest Engineering Society', 'Fellowship', 'Multi-year fellowship with stipend for engineering doctoral students.', 'First- or second-year PhD students', 30000, '2027-01-10', NULL, 1),
 (36, 'PhD Fellowship B', 'Clearview Family Foundation', 'Fellowship', 'Dissertation-year fellowship for humanities PhD students.', 'PhD in humanities or social sciences', 25000, '2027-02-01', NULL, 1),
 (37, 'PhD Fellowship C', 'Brightwater Health Partners', 'Fellowship', 'Fellowship for doctoral research on community health.', 'PhD in public health or biomedical science', 28000, NULL, NULL, 1),
 (38, 'PhD Fellowship D', 'Summit Data Collective', 'Fellowship', 'Fellowship for doctoral students using data for social good.', 'PhD in statistics, computer science, or related field', 32000, '2027-03-15', NULL, 1),
 (39, 'PhD Research Grant A', 'Northfield Education Trust', 'Grant', 'Covers research costs such as travel, surveys, or equipment.', 'Approved dissertation proposal', 5000, '2027-02-25', NULL, 1),
 (40, 'PhD Research Grant B', 'Lantern Arts Society', 'Grant', 'Small grant for archive visits and creative research.', 'PhD in art history, music, or performance studies', 3000, '2027-04-20', NULL, 1),
 (41, 'PhD Assistantship A', 'Maple Grove Community Fund', 'Assistantship', 'Teaching assistantship with tuition waiver for doctoral students.', 'Teaching assistant role, 20 hours per week', 22000, '2027-03-01', NULL, 1),
 (42, 'PhD Assistantship B', 'Pinecrest Engineering Society', 'Assistantship', 'Lab research assistantship with stipend and tuition support.', 'Research assistant in an engineering lab', 24000, NULL, NULL, 1),
 (43, 'PhD Dissertation Award A', 'Westgate Teaching Guild', 'Award', 'Recognizes an outstanding dissertation in education.', 'Defended or defending dissertation this year', 2000, '2027-05-30', NULL, 1);

INSERT INTO scholarship_levels (scholarship_id, level_code) VALUES
 (1, 'Freshman'),
 (2, 'Freshman'),
 (3, 'Freshman'),
 (4, 'Freshman'),
 (5, 'Freshman'),
 (6, 'Sophomore'),
 (7, 'Sophomore'),
 (8, 'Sophomore'),
 (9, 'Sophomore'),
 (10, 'Sophomore'),
 (11, 'Freshman'),
 (11, 'Sophomore'),
 (12, 'Freshman'),
 (12, 'Sophomore'),
 (13, 'Freshman'),
 (13, 'Sophomore'),
 (14, 'Freshman'),
 (14, 'Sophomore'),
 (15, 'Freshman'),
 (15, 'Sophomore'),
 (16, 'Junior'),
 (17, 'Junior'),
 (18, 'Junior'),
 (19, 'Junior'),
 (20, 'Senior'),
 (21, 'Senior'),
 (22, 'Senior'),
 (23, 'Senior'),
 (24, 'Junior'),
 (24, 'Senior'),
 (25, 'Junior'),
 (25, 'Senior'),
 (26, 'Junior'),
 (26, 'Senior'),
 (27, 'Junior'),
 (27, 'Senior'),
 (28, 'Graduate'),
 (29, 'Graduate'),
 (30, 'Graduate'),
 (31, 'Graduate'),
 (32, 'Professional'),
 (33, 'Professional'),
 (34, 'Professional'),
 (35, 'PhD'),
 (36, 'PhD'),
 (37, 'PhD'),
 (38, 'PhD'),
 (39, 'PhD'),
 (40, 'PhD'),
 (41, 'PhD'),
 (42, 'PhD'),
 (43, 'PhD');

-- interest tags are looked up by name so the ids never need to match
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 1, interest_id FROM interests WHERE interest_name = 'First-Generation';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 1, interest_id FROM interests WHERE interest_name = 'Leadership';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 2, interest_id FROM interests WHERE interest_name = 'STEM';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 2, interest_id FROM interests WHERE interest_name = 'Engineering';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 3, interest_id FROM interests WHERE interest_name = 'Arts';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 3, interest_id FROM interests WHERE interest_name = 'Humanities';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 4, interest_id FROM interests WHERE interest_name = 'Community Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 5, interest_id FROM interests WHERE interest_name = 'First-Generation';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 6, interest_id FROM interests WHERE interest_name = 'Business';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 6, interest_id FROM interests WHERE interest_name = 'Leadership';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 7, interest_id FROM interests WHERE interest_name = 'Health';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 7, interest_id FROM interests WHERE interest_name = 'STEM';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 8, interest_id FROM interests WHERE interest_name = 'Data Science';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 8, interest_id FROM interests WHERE interest_name = 'STEM';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 9, interest_id FROM interests WHERE interest_name = 'Public Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 10, interest_id FROM interests WHERE interest_name = 'Education';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 11, interest_id FROM interests WHERE interest_name = 'First-Generation';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 11, interest_id FROM interests WHERE interest_name = 'Community Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 12, interest_id FROM interests WHERE interest_name = 'Engineering';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 12, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 13, interest_id FROM interests WHERE interest_name = 'Humanities';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 14, interest_id FROM interests WHERE interest_name = 'Leadership';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 15, interest_id FROM interests WHERE interest_name = 'Arts';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 16, interest_id FROM interests WHERE interest_name = 'Business';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 17, interest_id FROM interests WHERE interest_name = 'Health';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 17, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 18, interest_id FROM interests WHERE interest_name = 'Community Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 18, interest_id FROM interests WHERE interest_name = 'Public Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 19, interest_id FROM interests WHERE interest_name = 'Data Science';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 19, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 20, interest_id FROM interests WHERE interest_name = 'Education';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 21, interest_id FROM interests WHERE interest_name = 'Engineering';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 21, interest_id FROM interests WHERE interest_name = 'STEM';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 22, interest_id FROM interests WHERE interest_name = 'Public Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 22, interest_id FROM interests WHERE interest_name = 'Law';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 23, interest_id FROM interests WHERE interest_name = 'First-Generation';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 23, interest_id FROM interests WHERE interest_name = 'Leadership';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 24, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 24, interest_id FROM interests WHERE interest_name = 'Humanities';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 25, interest_id FROM interests WHERE interest_name = 'Data Science';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 25, interest_id FROM interests WHERE interest_name = 'STEM';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 25, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 26, interest_id FROM interests WHERE interest_name = 'Business';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 26, interest_id FROM interests WHERE interest_name = 'Leadership';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 27, interest_id FROM interests WHERE interest_name = 'Health';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 27, interest_id FROM interests WHERE interest_name = 'Community Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 28, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 28, interest_id FROM interests WHERE interest_name = 'Education';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 29, interest_id FROM interests WHERE interest_name = 'Humanities';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 29, interest_id FROM interests WHERE interest_name = 'Arts';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 30, interest_id FROM interests WHERE interest_name = 'Business';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 30, interest_id FROM interests WHERE interest_name = 'Data Science';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 31, interest_id FROM interests WHERE interest_name = 'Data Science';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 31, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 32, interest_id FROM interests WHERE interest_name = 'Law';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 32, interest_id FROM interests WHERE interest_name = 'Public Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 33, interest_id FROM interests WHERE interest_name = 'Health';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 34, interest_id FROM interests WHERE interest_name = 'Business';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 34, interest_id FROM interests WHERE interest_name = 'Leadership';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 35, interest_id FROM interests WHERE interest_name = 'Engineering';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 35, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 35, interest_id FROM interests WHERE interest_name = 'STEM';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 36, interest_id FROM interests WHERE interest_name = 'Humanities';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 36, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 37, interest_id FROM interests WHERE interest_name = 'Health';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 37, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 38, interest_id FROM interests WHERE interest_name = 'Data Science';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 38, interest_id FROM interests WHERE interest_name = 'STEM';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 38, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 39, interest_id FROM interests WHERE interest_name = 'Education';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 39, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 40, interest_id FROM interests WHERE interest_name = 'Arts';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 40, interest_id FROM interests WHERE interest_name = 'Humanities';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 41, interest_id FROM interests WHERE interest_name = 'Education';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 41, interest_id FROM interests WHERE interest_name = 'Community Service';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 42, interest_id FROM interests WHERE interest_name = 'Engineering';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 42, interest_id FROM interests WHERE interest_name = 'Research';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 43, interest_id FROM interests WHERE interest_name = 'Education';
INSERT INTO scholarship_interests (scholarship_id, interest_id) SELECT 43, interest_id FROM interests WHERE interest_name = 'Research';

COMMIT;
