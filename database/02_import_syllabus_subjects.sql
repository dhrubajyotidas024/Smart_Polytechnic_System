-- STEP 2: run after 01_prepare_subjects.sql succeeds, in the SAME project database.
-- Syllabus-based catalogue: 172 rows. 60 common first-year rows (20 x 3 departments).
-- No DELETE, UPDATE, TRUNCATE or reassignment of existing subject IDs.
-- Internal subject_code is globally unique, e.g. CSE-N-01-BS-101.
-- official_subject_code is the code from the syllabus, e.g. BS-101.
-- Course codes/names have normalized casing/spacing/obvious typos.
-- For electives, select elective_pick_count distinct elective_option values within
-- the department+semester+curriculum+elective_group. Include all rows of a selected option.
-- CSE 5 programme: choose two PAIRS (theory + lab) of three pairs, not any two individual rows.
-- EE 3 interdisciplinary courses intended for other branches are omitted from the EE roster.
-- Older 2018 EE/PT 3-6 and CSE 6 are not a verified NEP syllabus.
-- New faculty_id is NULL; existing demo assignments are untouched.
-- This script can be re-run to insert missing catalogue rows only.
DROP TEMPORARY TABLE IF EXISTS tmp_syllabus_subjects;
CREATE TEMPORARY TABLE tmp_syllabus_subjects (
department_code VARCHAR(10) NOT NULL,
semester INT NOT NULL,
curriculum_scheme VARCHAR(20) NOT NULL,
subject_code VARCHAR(30) NOT NULL PRIMARY KEY,
official_subject_code VARCHAR(30) NOT NULL,
subject_name VARCHAR(100) NOT NULL,
course_type VARCHAR(25) NOT NULL,
elective_group VARCHAR(30) NULL,
elective_option VARCHAR(30) NULL,
elective_pick_count TINYINT UNSIGNED NULL
) ENGINE=InnoDB;

INSERT INTO tmp_syllabus_subjects (department_code, semester, curriculum_scheme, subject_code, official_subject_code, subject_name, course_type, elective_group, elective_option, elective_pick_count) VALUES
('CSE', 1, 'NEP_2020', 'CSE-N-01-BS-101', 'BS-101', 'Mathematics-I', 'theory', NULL, NULL, NULL),
('CSE', 1, 'NEP_2020', 'CSE-N-01-BS-102', 'BS-102', 'Applied Physics-I', 'theory', NULL, NULL, NULL),
('CSE', 1, 'NEP_2020', 'CSE-N-01-BS-105', 'BS-105', 'Applied Chemistry', 'theory', NULL, NULL, NULL),
('CSE', 1, 'NEP_2020', 'CSE-N-01-HS-101', 'HS-101', 'Communication Skills in English', 'theory', NULL, NULL, NULL),
('CSE', 1, 'NEP_2020', 'CSE-N-01-ES-101', 'ES-101', 'Engineering Graphics', 'practical', NULL, NULL, NULL),
('CSE', 1, 'NEP_2020', 'CSE-N-01-ES-103', 'ES-103', 'Engineering Workshop Practice', 'practical', NULL, NULL, NULL),
('CSE', 1, 'NEP_2020', 'CSE-N-01-BS-107', 'BS-107', 'Applied Physics Lab-I', 'practical', NULL, NULL, NULL),
('CSE', 1, 'NEP_2020', 'CSE-N-01-BS-109', 'BS-109', 'Applied Chemistry Lab-I', 'practical', NULL, NULL, NULL),
('CSE', 1, 'NEP_2020', 'CSE-N-01-HS-103', 'HS-103', 'Sports and Yoga', 'practical', NULL, NULL, NULL),
('CSE', 1, 'NEP_2020', 'CSE-N-01-HS-105', 'HS-105', 'Communication Skills in English Lab', 'practical', NULL, NULL, NULL),
('CSE', 2, 'NEP_2020', 'CSE-N-02-BS-201', 'BS-201', 'Mathematics-II', 'theory', NULL, NULL, NULL),
('CSE', 2, 'NEP_2020', 'CSE-N-02-BS-202', 'BS-202', 'Applied Physics-II', 'theory', NULL, NULL, NULL),
('CSE', 2, 'NEP_2020', 'CSE-N-02-ES-202', 'ES-202', 'Introduction to IT Systems', 'theory', NULL, NULL, NULL),
('CSE', 2, 'NEP_2020', 'CSE-N-02-ES-204', 'ES-204', 'Fundamentals of Electrical and Electronics Engineering', 'theory', NULL, NULL, NULL),
('CSE', 2, 'NEP_2020', 'CSE-N-02-ES-206', 'ES-206', 'Engineering Mechanics', 'theory', NULL, NULL, NULL),
('CSE', 2, 'NEP_2020', 'CSE-N-02-BS-207', 'BS-207', 'Applied Physics Lab-II', 'practical', NULL, NULL, NULL),
('CSE', 2, 'NEP_2020', 'CSE-N-02-ES-208', 'ES-208', 'Introduction to IT Systems Lab', 'practical', NULL, NULL, NULL),
('CSE', 2, 'NEP_2020', 'CSE-N-02-ES-209', 'ES-209', 'Fundamentals of Electrical and Electronics Engineering Lab', 'practical', NULL, NULL, NULL),
('CSE', 2, 'NEP_2020', 'CSE-N-02-ES-210', 'ES-210', 'Engineering Mechanics Lab', 'practical', NULL, NULL, NULL),
('CSE', 2, 'NEP_2020', 'CSE-N-02-AU-201', 'AU-201', 'Environmental Science', 'audit', NULL, NULL, NULL),
('CSE', 3, 'NEP_2020', 'CSE-N-03-COPC-301', 'COPC-301', 'Programming in C and C++ (OOP)', 'theory', NULL, NULL, NULL),
('CSE', 3, 'NEP_2020', 'CSE-N-03-COPC-302', 'COPC-302', 'Software Engineering', 'theory', NULL, NULL, NULL),
('CSE', 3, 'NEP_2020', 'CSE-N-03-COPC-303', 'COPC-303', 'Computer Hardware and Networking', 'theory', NULL, NULL, NULL),
('CSE', 3, 'NEP_2020', 'CSE-N-03-COPC-304', 'COPC-304', 'Database Management System', 'theory', NULL, NULL, NULL),
('CSE', 3, 'NEP_2020', 'CSE-N-03-COPC-305', 'COPC-305', 'Programming in C and C++ Lab (OOP)', 'practical', NULL, NULL, NULL),
('CSE', 3, 'NEP_2020', 'CSE-N-03-COPC-306', 'COPC-306', 'Computer Hardware and Networking Lab', 'practical', NULL, NULL, NULL),
('CSE', 3, 'NEP_2020', 'CSE-N-03-COPC-307', 'COPC-307', 'Database Management System Lab', 'practical', NULL, NULL, NULL),
('CSE', 3, 'NEP_2020', 'CSE-N-03-COPC-308', 'COPC-308', 'Internet and Web Technology', 'theory', NULL, NULL, NULL),
('CSE', 3, 'NEP_2020', 'CSE-N-03-COPC-309', 'COPC-309', 'Internet and Web Technology Lab', 'practical', NULL, NULL, NULL),
('CSE', 3, 'NEP_2020', 'CSE-N-03-OE-301', 'OE-301', 'Engineering Economics and Accountancy', 'theory', 'open', 'economics', 1),
('CSE', 3, 'NEP_2020', 'CSE-N-03-OE-302', 'OE-302', 'Data Visualization and Analysis with Excel (IS)', 'practical', 'open', 'excel', 1),
('CSE', 3, 'NEP_2020', 'CSE-N-03-OE-303', 'OE-303', 'Fundamental of Innovation and Design Thinking', 'practical', 'open', 'innovation', 1),
('CSE', 3, 'NEP_2020', 'CSE-N-03-AU-301', 'AU-301', 'Essence of Indian Knowledge and Tradition', 'audit', NULL, NULL, NULL),
('CSE', 4, 'NEP_2020', 'CSE-N-04-COPC-401', 'COPC-401', 'Operating System', 'theory', NULL, NULL, NULL),
('CSE', 4, 'NEP_2020', 'CSE-N-04-COPC-402', 'COPC-402', 'Computer Architecture and Organization', 'theory', NULL, NULL, NULL),
('CSE', 4, 'NEP_2020', 'CSE-N-04-COPC-403', 'COPC-403', 'Data Structure', 'theory', NULL, NULL, NULL),
('CSE', 4, 'NEP_2020', 'CSE-N-04-COPC-404', 'COPC-404', 'Digital Electronics', 'theory', NULL, NULL, NULL),
('CSE', 4, 'NEP_2020', 'CSE-N-04-COPC-405', 'COPC-405', 'Operating System Lab', 'practical', NULL, NULL, NULL),
('CSE', 4, 'NEP_2020', 'CSE-N-04-COPC-406', 'COPC-406', 'Data Structure Lab', 'practical', NULL, NULL, NULL),
('CSE', 4, 'NEP_2020', 'CSE-N-04-COPE-401', 'COPE-401', 'Multimedia Lab', 'practical', 'programme', 'multimedia', 1),
('CSE', 4, 'NEP_2020', 'CSE-N-04-COPE-402', 'COPE-402', 'Scripting Language (Python) Lab', 'practical', 'programme', 'python', 1),
('CSE', 4, 'NEP_2020', 'CSE-N-04-OE-401', 'OE-401', 'Visual Programming Lab', 'practical', 'open', 'visual', 1),
('CSE', 4, 'NEP_2020', 'CSE-N-04-OE-402', 'OE-402', 'Fundamentals of Data Analysis and Cloud Computing (IS)', 'theory', 'open', 'data_cloud', 1),
('CSE', 4, 'NEP_2020', 'CSE-N-04-SI-01', 'SI-01', 'Internship', 'internship', NULL, NULL, NULL),
('CSE', 4, 'NEP_2020', 'CSE-N-04-PR-01', 'PR-01', 'Minor Project', 'project', NULL, NULL, NULL),
('CSE', 4, 'NEP_2020', 'CSE-N-04-SE-01', 'SE-01', 'Seminar/Guest Lecture/Remedial', 'activity', NULL, NULL, NULL),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COPC-501', 'COPC-501', 'Computer Communication and Networking', 'theory', NULL, NULL, NULL),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COPC-502', 'COPC-502', 'Basics of Cloud Computing', 'theory', NULL, NULL, NULL),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COPC-503', 'COPC-503', 'Java Programming', 'theory', NULL, NULL, NULL),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COPC-504', 'COPC-504', 'Java Programming Lab', 'practical', NULL, NULL, NULL),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COPC-505', 'COPC-505', 'Mobile Computing', 'theory', NULL, NULL, NULL),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COPE-501', 'COPE-501', 'Data Warehousing and Data Mining', 'theory', 'programme', 'data_mining', 2),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COPE-502', 'COPE-502', 'Data Warehousing and Data Mining Lab', 'practical', 'programme', 'data_mining', 2),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COPE-503', 'COPE-503', 'Microprocessor and Interfacing', 'theory', 'programme', 'microprocessor', 2),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COPE-504', 'COPE-504', 'Microprocessor and Interfacing Lab', 'practical', 'programme', 'microprocessor', 2),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COPE-505', 'COPE-505', 'Applied Mathematics', 'theory', 'programme', 'mathematics', 2),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COPE-506', 'COPE-506', 'Computer Oriented Numerical Methods Lab', 'practical', 'programme', 'mathematics', 2),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COOE-501', 'COOE-501', 'Android Programming Lab', 'practical', 'open', 'android', 1),
('CSE', 5, 'NEP_2020', 'CSE-N-05-COOE-502', 'COOE-502', 'IoT (TATA Course)', 'theory_practical', 'open', 'iot', 1),
('CSE', 5, 'NEP_2020', 'CSE-N-05-PR-02', 'PR-02', 'Major Project', 'project', NULL, NULL, NULL),
('CSE', 5, 'NEP_2020', 'CSE-N-05-AU-501', 'AU-501', 'Indian Constitution', 'audit', NULL, NULL, NULL),
('CSE', 6, 'SCTE_2018', 'CSE-18-06-HU-601', 'HU-601', 'Industrial Management and Entrepreneurship', 'theory', NULL, NULL, NULL),
('CSE', 6, 'SCTE_2018', 'CSE-18-06-CO-601', 'CO-601', 'Mobile Computing', 'theory_practical', NULL, NULL, NULL),
('CSE', 6, 'SCTE_2018', 'CSE-18-06-CO-602', 'CO-602', 'Cryptography and Network Security', 'theory_practical', NULL, NULL, NULL),
('CSE', 6, 'SCTE_2018', 'CSE-18-06-CO-603', 'CO-603', 'Software Engineering', 'theory', NULL, NULL, NULL),
('CSE', 6, 'SCTE_2018', 'CSE-18-06-CO-611', 'CO-611', 'Project and Seminar', 'project', NULL, NULL, NULL),
('CSE', 6, 'SCTE_2018', 'CSE-18-06-CO-612', 'CO-612', 'General Viva', 'viva', NULL, NULL, NULL),
('CSE', 6, 'SCTE_2018', 'CSE-18-06-CO-610', 'CO-610', 'Professional Practice-IV', 'activity', NULL, NULL, NULL),
('CSE', 6, 'SCTE_2018', 'CSE-18-06-CO-604', 'CO-604', 'Parallel Processing', 'theory', 'optional', 'parallel', 1),
('CSE', 6, 'SCTE_2018', 'CSE-18-06-CO-605', 'CO-605', 'Graph Theory and Combinatorics', 'theory', 'optional', 'graph', 1),
('CSE', 6, 'SCTE_2018', 'CSE-18-06-CO-606', 'CO-606', 'Artificial Intelligence', 'theory', 'optional', 'ai', 1),
('EE', 1, 'NEP_2020', 'EE-N-01-BS-101', 'BS-101', 'Mathematics-I', 'theory', NULL, NULL, NULL),
('EE', 1, 'NEP_2020', 'EE-N-01-BS-102', 'BS-102', 'Applied Physics-I', 'theory', NULL, NULL, NULL),
('EE', 1, 'NEP_2020', 'EE-N-01-BS-105', 'BS-105', 'Applied Chemistry', 'theory', NULL, NULL, NULL),
('EE', 1, 'NEP_2020', 'EE-N-01-HS-101', 'HS-101', 'Communication Skills in English', 'theory', NULL, NULL, NULL),
('EE', 1, 'NEP_2020', 'EE-N-01-ES-101', 'ES-101', 'Engineering Graphics', 'practical', NULL, NULL, NULL),
('EE', 1, 'NEP_2020', 'EE-N-01-ES-103', 'ES-103', 'Engineering Workshop Practice', 'practical', NULL, NULL, NULL),
('EE', 1, 'NEP_2020', 'EE-N-01-BS-107', 'BS-107', 'Applied Physics Lab-I', 'practical', NULL, NULL, NULL),
('EE', 1, 'NEP_2020', 'EE-N-01-BS-109', 'BS-109', 'Applied Chemistry Lab-I', 'practical', NULL, NULL, NULL),
('EE', 1, 'NEP_2020', 'EE-N-01-HS-103', 'HS-103', 'Sports and Yoga', 'practical', NULL, NULL, NULL),
('EE', 1, 'NEP_2020', 'EE-N-01-HS-105', 'HS-105', 'Communication Skills in English Lab', 'practical', NULL, NULL, NULL),
('EE', 2, 'NEP_2020', 'EE-N-02-BS-201', 'BS-201', 'Mathematics-II', 'theory', NULL, NULL, NULL),
('EE', 2, 'NEP_2020', 'EE-N-02-BS-202', 'BS-202', 'Applied Physics-II', 'theory', NULL, NULL, NULL),
('EE', 2, 'NEP_2020', 'EE-N-02-ES-202', 'ES-202', 'Introduction to IT Systems', 'theory', NULL, NULL, NULL),
('EE', 2, 'NEP_2020', 'EE-N-02-ES-204', 'ES-204', 'Fundamentals of Electrical and Electronics Engineering', 'theory', NULL, NULL, NULL),
('EE', 2, 'NEP_2020', 'EE-N-02-ES-206', 'ES-206', 'Engineering Mechanics', 'theory', NULL, NULL, NULL),
('EE', 2, 'NEP_2020', 'EE-N-02-BS-207', 'BS-207', 'Applied Physics Lab-II', 'practical', NULL, NULL, NULL),
('EE', 2, 'NEP_2020', 'EE-N-02-ES-208', 'ES-208', 'Introduction to IT Systems Lab', 'practical', NULL, NULL, NULL),
('EE', 2, 'NEP_2020', 'EE-N-02-ES-209', 'ES-209', 'Fundamentals of Electrical and Electronics Engineering Lab', 'practical', NULL, NULL, NULL),
('EE', 2, 'NEP_2020', 'EE-N-02-ES-210', 'ES-210', 'Engineering Mechanics Lab', 'practical', NULL, NULL, NULL),
('EE', 2, 'NEP_2020', 'EE-N-02-AU-201', 'AU-201', 'Environmental Science', 'audit', NULL, NULL, NULL),
('EE', 3, 'SCTE_2018', 'EE-18-03-CO-301', 'CO-301', 'Computer Application and Programming', 'theory_practical', NULL, NULL, NULL),
('EE', 3, 'SCTE_2018', 'EE-18-03-HU-302', 'HU-302', 'Engineering Economics and Accountancy', 'theory', NULL, NULL, NULL),
('EE', 3, 'SCTE_2018', 'EE-18-03-SC-303', 'SC-303', 'Mathematics-III', 'theory', NULL, NULL, NULL),
('EE', 3, 'SCTE_2018', 'EE-18-03-EL-305', 'EL-305', 'Elements of Electronics and Devices', 'theory_practical', NULL, NULL, NULL),
('EE', 3, 'SCTE_2018', 'EE-18-03-EL-301', 'EL-301', 'Principles of Electrical Engineering', 'theory_practical', NULL, NULL, NULL),
('EE', 3, 'SCTE_2018', 'EE-18-03-ME-304', 'ME-304', 'Elements of Mechanical Engineering', 'theory_practical', NULL, NULL, NULL),
('EE', 3, 'SCTE_2018', 'EE-18-03-EL-310', 'EL-310', 'Professional Practice-I', 'activity', NULL, NULL, NULL),
('EE', 4, 'SCTE_2018', 'EE-18-04-EL-401', 'EL-401', 'Electrical Circuit and Network', 'theory_practical', NULL, NULL, NULL),
('EE', 4, 'SCTE_2018', 'EE-18-04-EL-402', 'EL-402', 'Electrical and Electronics Drawing and Design', 'practical', NULL, NULL, NULL),
('EE', 4, 'SCTE_2018', 'EE-18-04-EL-403', 'EL-403', 'Electrical Measurement and Measuring Instruments-I', 'theory_practical', NULL, NULL, NULL),
('EE', 4, 'SCTE_2018', 'EE-18-04-EL-404', 'EL-404', 'Electrical Machine-I', 'theory_practical', NULL, NULL, NULL),
('EE', 4, 'SCTE_2018', 'EE-18-04-EL-405', 'EL-405', 'Electrical Engineering Material', 'theory', NULL, NULL, NULL),
('EE', 4, 'SCTE_2018', 'EE-18-04-EL-406', 'EL-406', 'Digital Electronics', 'theory', NULL, NULL, NULL),
('EE', 4, 'SCTE_2018', 'EE-18-04-EL-410', 'EL-410', 'Professional Practice-II', 'activity', NULL, NULL, NULL),
('EE', 5, 'SCTE_2018', 'EE-18-05-EL-501', 'EL-501', 'Electrical Power', 'theory_practical', NULL, NULL, NULL),
('EE', 5, 'SCTE_2018', 'EE-18-05-EL-503', 'EL-503', 'Electrical Measurement and Measuring Instruments-II', 'theory_practical', NULL, NULL, NULL),
('EE', 5, 'SCTE_2018', 'EE-18-05-EL-504', 'EL-504', 'Electrical Machine-II', 'theory_practical', NULL, NULL, NULL),
('EE', 5, 'SCTE_2018', 'EE-18-05-EL/ME/AU/IPE-505', 'EL/ME/AU/IPE-505', 'Non-Conventional Energy Sources', 'theory', NULL, NULL, NULL),
('EE', 5, 'SCTE_2018', 'EE-18-05-ET-502', 'ET-502', 'Microprocessor', 'theory_practical', NULL, NULL, NULL),
('EE', 5, 'SCTE_2018', 'EE-18-05-EL-510', 'EL-510', 'Professional Practice-III', 'activity', NULL, NULL, NULL),
('EE', 5, 'SCTE_2018', 'EE-18-05-EL-502', 'EL-502', 'Control System', 'theory', 'optional', 'control', 1),
('EE', 5, 'SCTE_2018', 'EE-18-05-EL-506', 'EL-506', 'Power Electronics', 'theory', 'optional', 'power', 1),
('EE', 6, 'SCTE_2018', 'EE-18-06-HU-601', 'HU-601', 'Industrial Management and Entrepreneurship', 'theory', NULL, NULL, NULL),
('EE', 6, 'SCTE_2018', 'EE-18-06-EL-601', 'EL-601', 'Electrical Estimating, Costing and Contracting', 'theory_practical', NULL, NULL, NULL),
('EE', 6, 'SCTE_2018', 'EE-18-06-EL-602', 'EL-602', 'AC Distribution and Utilization', 'theory', NULL, NULL, NULL),
('EE', 6, 'SCTE_2018', 'EE-18-06-EL-603', 'EL-603', 'Switchgear and Protection', 'theory', NULL, NULL, NULL),
('EE', 6, 'SCTE_2018', 'EE-18-06-EL-604', 'EL-604', 'Installation and Maintenance', 'theory', NULL, NULL, NULL),
('EE', 6, 'SCTE_2018', 'EE-18-06-EL-611', 'EL-611', 'Project and Seminar', 'project', NULL, NULL, NULL),
('EE', 6, 'SCTE_2018', 'EE-18-06-EL-612', 'EL-612', 'General Viva', 'viva', NULL, NULL, NULL),
('EE', 6, 'SCTE_2018', 'EE-18-06-EL-610', 'EL-610', 'Professional Practice-IV', 'activity', NULL, NULL, NULL),
('PT', 1, 'NEP_2020', 'PT-N-01-BS-101', 'BS-101', 'Mathematics-I', 'theory', NULL, NULL, NULL),
('PT', 1, 'NEP_2020', 'PT-N-01-BS-102', 'BS-102', 'Applied Physics-I', 'theory', NULL, NULL, NULL),
('PT', 1, 'NEP_2020', 'PT-N-01-BS-105', 'BS-105', 'Applied Chemistry', 'theory', NULL, NULL, NULL),
('PT', 1, 'NEP_2020', 'PT-N-01-HS-101', 'HS-101', 'Communication Skills in English', 'theory', NULL, NULL, NULL),
('PT', 1, 'NEP_2020', 'PT-N-01-ES-101', 'ES-101', 'Engineering Graphics', 'practical', NULL, NULL, NULL),
('PT', 1, 'NEP_2020', 'PT-N-01-ES-103', 'ES-103', 'Engineering Workshop Practice', 'practical', NULL, NULL, NULL),
('PT', 1, 'NEP_2020', 'PT-N-01-BS-107', 'BS-107', 'Applied Physics Lab-I', 'practical', NULL, NULL, NULL),
('PT', 1, 'NEP_2020', 'PT-N-01-BS-109', 'BS-109', 'Applied Chemistry Lab-I', 'practical', NULL, NULL, NULL),
('PT', 1, 'NEP_2020', 'PT-N-01-HS-103', 'HS-103', 'Sports and Yoga', 'practical', NULL, NULL, NULL),
('PT', 1, 'NEP_2020', 'PT-N-01-HS-105', 'HS-105', 'Communication Skills in English Lab', 'practical', NULL, NULL, NULL),
('PT', 2, 'NEP_2020', 'PT-N-02-BS-201', 'BS-201', 'Mathematics-II', 'theory', NULL, NULL, NULL),
('PT', 2, 'NEP_2020', 'PT-N-02-BS-202', 'BS-202', 'Applied Physics-II', 'theory', NULL, NULL, NULL),
('PT', 2, 'NEP_2020', 'PT-N-02-ES-202', 'ES-202', 'Introduction to IT Systems', 'theory', NULL, NULL, NULL),
('PT', 2, 'NEP_2020', 'PT-N-02-ES-204', 'ES-204', 'Fundamentals of Electrical and Electronics Engineering', 'theory', NULL, NULL, NULL),
('PT', 2, 'NEP_2020', 'PT-N-02-ES-206', 'ES-206', 'Engineering Mechanics', 'theory', NULL, NULL, NULL),
('PT', 2, 'NEP_2020', 'PT-N-02-BS-207', 'BS-207', 'Applied Physics Lab-II', 'practical', NULL, NULL, NULL),
('PT', 2, 'NEP_2020', 'PT-N-02-ES-208', 'ES-208', 'Introduction to IT Systems Lab', 'practical', NULL, NULL, NULL),
('PT', 2, 'NEP_2020', 'PT-N-02-ES-209', 'ES-209', 'Fundamentals of Electrical and Electronics Engineering Lab', 'practical', NULL, NULL, NULL),
('PT', 2, 'NEP_2020', 'PT-N-02-ES-210', 'ES-210', 'Engineering Mechanics Lab', 'practical', NULL, NULL, NULL),
('PT', 2, 'NEP_2020', 'PT-N-02-AU-201', 'AU-201', 'Environmental Science', 'audit', NULL, NULL, NULL),
('PT', 3, 'SCTE_2018', 'PT-18-03-CO-301', 'CO-301', 'Computer Application and Programming', 'theory_practical', NULL, NULL, NULL),
('PT', 3, 'SCTE_2018', 'PT-18-03-HU-302', 'HU-302', 'Engineering Economics and Accountancy', 'theory', NULL, NULL, NULL),
('PT', 3, 'SCTE_2018', 'PT-18-03-EL-304', 'EL-304', 'Elements of Electrical Engineering', 'theory_practical', NULL, NULL, NULL),
('PT', 3, 'SCTE_2018', 'PT-18-03-ET-304', 'ET-304', 'Elements of Electronics Engineering', 'theory_practical', NULL, NULL, NULL),
('PT', 3, 'SCTE_2018', 'PT-18-03-PT-301', 'PT-301', 'Printing Process', 'theory_practical', NULL, NULL, NULL),
('PT', 3, 'SCTE_2018', 'PT-18-03-PT-302', 'PT-302', 'Prepress Reprotechnique', 'theory', NULL, NULL, NULL),
('PT', 3, 'SCTE_2018', 'PT-18-03-PT-310', 'PT-310', 'Professional Practice-I', 'activity', NULL, NULL, NULL),
('PT', 4, 'SCTE_2018', 'PT-18-04-PT-401', 'PT-401', 'Visual Design and DTP', 'theory_practical', NULL, NULL, NULL),
('PT', 4, 'SCTE_2018', 'PT-18-04-PT-402', 'PT-402', 'Image Processing', 'theory_practical', NULL, NULL, NULL),
('PT', 4, 'SCTE_2018', 'PT-18-04-PT-403', 'PT-403', 'Printers Material Science-I', 'theory', NULL, NULL, NULL),
('PT', 4, 'SCTE_2018', 'PT-18-04-PT-404', 'PT-404', 'Gravure, Flexography and Screen Printing', 'theory', NULL, NULL, NULL),
('PT', 4, 'SCTE_2018', 'PT-18-04-PT-405', 'PT-405', 'Typesetting and Composition', 'theory_practical', NULL, NULL, NULL),
('PT', 4, 'SCTE_2018', 'PT-18-04-ME-404', 'ME-404', 'Theory of Machines', 'theory_practical', NULL, NULL, NULL),
('PT', 4, 'SCTE_2018', 'PT-18-04-PT-410', 'PT-410', 'Professional Practice-II', 'activity', NULL, NULL, NULL),
('PT', 5, 'SCTE_2018', 'PT-18-05-PT-501', 'PT-501', 'Digital Prepress', 'theory_practical', NULL, NULL, NULL),
('PT', 5, 'SCTE_2018', 'PT-18-05-PT-502', 'PT-502', 'Offset Printing Technology', 'theory_practical', NULL, NULL, NULL),
('PT', 5, 'SCTE_2018', 'PT-18-05-PT-503', 'PT-503', 'Printers Material Science-II', 'theory', NULL, NULL, NULL),
('PT', 5, 'SCTE_2018', 'PT-18-05-PT-504', 'PT-504', 'Planographic Printing Technique-I', 'theory_practical', NULL, NULL, NULL),
('PT', 5, 'SCTE_2018', 'PT-18-05-PT-505', 'PT-505', 'Press Work', 'theory_practical', NULL, NULL, NULL),
('PT', 5, 'SCTE_2018', 'PT-18-05-PT-506', 'PT-506', 'Printing Machine Maintenance', 'theory', NULL, NULL, NULL),
('PT', 5, 'SCTE_2018', 'PT-18-05-PT-510', 'PT-510', 'Professional Practice-III', 'activity', NULL, NULL, NULL),
('PT', 6, 'SCTE_2018', 'PT-18-06-HU-601', 'HU-601', 'Industrial Management and Entrepreneurship', 'theory', NULL, NULL, NULL),
('PT', 6, 'SCTE_2018', 'PT-18-06-PT-601', 'PT-601', 'Binding and Finishing', 'theory_practical', NULL, NULL, NULL),
('PT', 6, 'SCTE_2018', 'PT-18-06-PT-602', 'PT-602', 'Estimating and Costing', 'theory', NULL, NULL, NULL),
('PT', 6, 'SCTE_2018', 'PT-18-06-PT-603', 'PT-603', 'Planographic Printing Technique-II', 'theory', NULL, NULL, NULL),
('PT', 6, 'SCTE_2018', 'PT-18-06-PT-611', 'PT-611', 'Project and Seminar', 'project', NULL, NULL, NULL),
('PT', 6, 'SCTE_2018', 'PT-18-06-PT-612', 'PT-612', 'General Viva', 'viva', NULL, NULL, NULL),
('PT', 6, 'SCTE_2018', 'PT-18-06-PT-610', 'PT-610', 'Professional Practice-IV', 'activity', NULL, NULL, NULL),
('PT', 6, 'SCTE_2018', 'PT-18-06-PT-604', 'PT-604', 'Printing Machine', 'theory_practical', 'optional', 'machine', 1),
('PT', 6, 'SCTE_2018', 'PT-18-06-PT-605', 'PT-605', 'Surface Preparation', 'theory_practical', 'optional', 'surface', 1),
('PT', 6, 'SCTE_2018', 'PT-18-06-PT-606', 'PT-606', 'Graphic Design', 'theory_practical', 'optional', 'graphic', 1);

-- Check this is 172 and missing_departments is zero before using results.
SELECT COUNT(*) AS staged_catalogue_rows FROM tmp_syllabus_subjects;
SELECT COUNT(*) AS missing_departments FROM tmp_syllabus_subjects t LEFT JOIN departments d ON d.department_code=t.department_code WHERE d.department_id IS NULL;

START TRANSACTION;
INSERT INTO subjects (
    subject_name, subject_code, department_id, faculty_id, semester,
    official_subject_code, curriculum_scheme, course_type,
    elective_group, elective_option, elective_pick_count
)
SELECT
    t.subject_name, t.subject_code, d.department_id, NULL, t.semester,
    t.official_subject_code, t.curriculum_scheme, t.course_type,
    t.elective_group, t.elective_option, t.elective_pick_count
FROM tmp_syllabus_subjects t
JOIN departments d ON d.department_code = t.department_code
LEFT JOIN subjects s ON s.subject_code = t.subject_code
WHERE s.subject_id IS NULL
ORDER BY d.department_id, t.semester, t.official_subject_code;
COMMIT;

SELECT d.department_code, s.semester, s.curriculum_scheme, COUNT(*) AS subject_count
FROM subjects s
JOIN departments d ON d.department_id = s.department_id
WHERE s.curriculum_scheme IN ('NEP_2020','SCTE_2018')
GROUP BY d.department_code, s.semester, s.curriculum_scheme
ORDER BY d.department_code, s.semester;

SELECT curriculum_scheme, COUNT(*) AS subject_count
FROM subjects
GROUP BY curriculum_scheme;

SELECT COUNT(*) AS staged_subjects_without_match
FROM tmp_syllabus_subjects t
LEFT JOIN subjects s ON s.subject_code=t.subject_code
WHERE s.subject_id IS NULL;

SELECT COUNT(*) AS staged_subjects_with_mismatched_catalogue_fields
FROM tmp_syllabus_subjects t
JOIN departments d ON d.department_code=t.department_code
JOIN subjects s ON s.subject_code=t.subject_code
WHERE s.department_id<>d.department_id
   OR s.semester<>t.semester
   OR s.curriculum_scheme<>t.curriculum_scheme
   OR NOT (s.official_subject_code <=> t.official_subject_code);

DROP TEMPORARY TABLE tmp_syllabus_subjects;
