-- SMART POLYTECHNIC: DEMONSTRATION ACADEMIC DATA
-- Run ONCE after the 03_prepare_academic_structure.sql migration is verified.
-- Keep the MySQL session open. This script starts a transaction but deliberately
-- does not COMMIT. Verify the final reports and COMMIT or ROLLBACK explicitly.
-- The original 300 synthetic accounts (student_id 1-300) are the ONLY
-- recipients of generated attendance, marks and feedback. Other active students
-- get current compulsory enrollment only, with no fabricated academic records.
-- Faculty allocations and elective selections below are DEMO placeholders,
-- not actual faculty qualifications, class schedules or approved student choices.
-- Courses from the available older SCTE 2018 syllabi remain labelled as such.
-- 10 complete past weeks, one demo class per enrolled teaching course per week.
-- Weekend classes, faculty/semester-cohort overlaps and future classes avoided.
-- Audit classes have attendance, but no demonstration result grades.
-- Internship/project/activity/viva courses are enrolled but not simulated as classes.
-- G1/G2 (0-20) and final_marks (0-100) are normalized demonstration marks;
-- they do not replicate each source syllabus's official assessment scheme.
-- Generated feedback sentiments are demonstration labels, not ML predictions.
-- Never run this script against production/genuine student accounts.

USE smart_polytechnic;

DROP TEMPORARY TABLE IF EXISTS tmp_demo_subject_plan;
DROP TEMPORARY TABLE IF EXISTS tmp_demo_weeks;
DROP TEMPORARY TABLE IF EXISTS tmp_demo_scores;

CREATE TEMPORARY TABLE tmp_demo_subject_plan (
    subject_code VARCHAR(30) PRIMARY KEY,
    department_code VARCHAR(10) NOT NULL,
    semester INT NOT NULL,
    demo_faculty_id INT NOT NULL,
    chosen_for_demo BOOLEAN NOT NULL,
    weekday_index TINYINT UNSIGNED NULL,
    period_no TINYINT UNSIGNED NULL
) ENGINE=InnoDB;

INSERT INTO tmp_demo_subject_plan
    (subject_code, department_code, semester, demo_faculty_id, chosen_for_demo, weekday_index, period_no)
VALUES
('CSE-N-01-BS-101', 'CSE', 1, 1, 1, 0, 1),
('CSE-N-01-BS-102', 'CSE', 1, 2, 1, 0, 2),
('CSE-N-01-BS-105', 'CSE', 1, 4, 1, 0, 3),
('CSE-N-01-BS-107', 'CSE', 1, 5, 1, 0, 4),
('CSE-N-01-BS-109', 'CSE', 1, 1, 1, 0, 5),
('CSE-N-01-ES-101', 'CSE', 1, 2, 1, 0, 6),
('CSE-N-01-ES-103', 'CSE', 1, 4, 1, 0, 7),
('CSE-N-01-HS-101', 'CSE', 1, 5, 1, 0, 8),
('CSE-N-01-HS-103', 'CSE', 1, 1, 1, 1, 1),
('CSE-N-01-HS-105', 'CSE', 1, 2, 1, 1, 2),
('CSE-N-02-AU-201', 'CSE', 2, 4, 1, 0, 1),
('CSE-N-02-BS-201', 'CSE', 2, 5, 1, 0, 2),
('CSE-N-02-BS-202', 'CSE', 2, 1, 1, 0, 3),
('CSE-N-02-BS-207', 'CSE', 2, 2, 1, 0, 4),
('CSE-N-02-ES-202', 'CSE', 2, 4, 1, 0, 5),
('CSE-N-02-ES-204', 'CSE', 2, 5, 1, 0, 6),
('CSE-N-02-ES-206', 'CSE', 2, 1, 1, 0, 7),
('CSE-N-02-ES-208', 'CSE', 2, 2, 1, 0, 8),
('CSE-N-02-ES-209', 'CSE', 2, 4, 1, 1, 1),
('CSE-N-02-ES-210', 'CSE', 2, 5, 1, 1, 2),
('CSE-N-03-AU-301', 'CSE', 3, 1, 1, 0, 2),
('CSE-N-03-COPC-301', 'CSE', 3, 2, 1, 0, 1),
('CSE-N-03-COPC-302', 'CSE', 3, 4, 1, 0, 4),
('CSE-N-03-COPC-303', 'CSE', 3, 5, 1, 0, 3),
('CSE-N-03-COPC-304', 'CSE', 3, 1, 1, 0, 6),
('CSE-N-03-COPC-305', 'CSE', 3, 2, 1, 0, 5),
('CSE-N-03-COPC-306', 'CSE', 3, 4, 1, 0, 8),
('CSE-N-03-COPC-307', 'CSE', 3, 5, 1, 0, 7),
('CSE-N-03-COPC-308', 'CSE', 3, 1, 1, 1, 2),
('CSE-N-03-COPC-309', 'CSE', 3, 2, 1, 1, 1),
('CSE-N-03-OE-301', 'CSE', 3, 4, 0, NULL, NULL),
('CSE-N-03-OE-302', 'CSE', 3, 5, 1, 1, 3),
('CSE-N-03-OE-303', 'CSE', 3, 1, 0, NULL, NULL),
('CSE-N-04-COPC-401', 'CSE', 4, 2, 1, 0, 3),
('CSE-N-04-COPC-402', 'CSE', 4, 4, 1, 0, 2),
('CSE-N-04-COPC-403', 'CSE', 4, 5, 1, 0, 1),
('CSE-N-04-COPC-404', 'CSE', 4, 1, 1, 0, 4),
('CSE-N-04-COPC-405', 'CSE', 4, 2, 1, 0, 7),
('CSE-N-04-COPC-406', 'CSE', 4, 4, 1, 0, 6),
('CSE-N-04-COPE-401', 'CSE', 4, 5, 0, NULL, NULL),
('CSE-N-04-COPE-402', 'CSE', 4, 1, 1, 0, 8),
('CSE-N-04-OE-401', 'CSE', 4, 2, 0, NULL, NULL),
('CSE-N-04-OE-402', 'CSE', 4, 4, 1, 1, 2),
('CSE-N-04-PR-01', 'CSE', 4, 5, 1, NULL, NULL),
('CSE-N-04-SE-01', 'CSE', 4, 1, 1, NULL, NULL),
('CSE-N-04-SI-01', 'CSE', 4, 2, 1, NULL, NULL),
('CSE-N-05-AU-501', 'CSE', 5, 4, 1, 1, 3),
('CSE-N-05-COOE-501', 'CSE', 5, 5, 1, 0, 5),
('CSE-N-05-COOE-502', 'CSE', 5, 1, 0, NULL, NULL),
('CSE-N-05-COPC-501', 'CSE', 5, 2, 1, 1, 4),
('CSE-N-05-COPC-502', 'CSE', 5, 4, 1, 1, 5),
('CSE-N-05-COPC-503', 'CSE', 5, 5, 1, 1, 1),
('CSE-N-05-COPC-504', 'CSE', 5, 1, 1, 1, 6),
('CSE-N-05-COPC-505', 'CSE', 5, 2, 1, 1, 7),
('CSE-N-05-COPE-501', 'CSE', 5, 4, 1, 1, 8),
('CSE-N-05-COPE-502', 'CSE', 5, 5, 1, 2, 1),
('CSE-N-05-COPE-503', 'CSE', 5, 1, 1, 2, 2),
('CSE-N-05-COPE-504', 'CSE', 5, 2, 1, 2, 3),
('CSE-N-05-COPE-505', 'CSE', 5, 4, 0, NULL, NULL),
('CSE-N-05-COPE-506', 'CSE', 5, 5, 0, NULL, NULL),
('CSE-N-05-PR-02', 'CSE', 5, 1, 1, NULL, NULL),
('CSE-18-06-CO-601', 'CSE', 6, 2, 1, 1, 3),
('CSE-18-06-CO-602', 'CSE', 6, 4, 1, 1, 4),
('CSE-18-06-CO-603', 'CSE', 6, 5, 1, 1, 5),
('CSE-18-06-CO-604', 'CSE', 6, 1, 0, NULL, NULL),
('CSE-18-06-CO-605', 'CSE', 6, 2, 0, NULL, NULL),
('CSE-18-06-CO-606', 'CSE', 6, 4, 1, 1, 6),
('CSE-18-06-CO-610', 'CSE', 6, 5, 1, NULL, NULL),
('CSE-18-06-CO-611', 'CSE', 6, 1, 1, NULL, NULL),
('CSE-18-06-CO-612', 'CSE', 6, 2, 1, NULL, NULL),
('CSE-18-06-HU-601', 'CSE', 6, 4, 1, 1, 7),
('EE-N-01-BS-101', 'EE', 1, 6, 1, 0, 1),
('EE-N-01-BS-102', 'EE', 1, 7, 1, 0, 2),
('EE-N-01-BS-105', 'EE', 1, 8, 1, 0, 3),
('EE-N-01-BS-107', 'EE', 1, 9, 1, 0, 4),
('EE-N-01-BS-109', 'EE', 1, 10, 1, 0, 5),
('EE-N-01-ES-101', 'EE', 1, 6, 1, 0, 6),
('EE-N-01-ES-103', 'EE', 1, 7, 1, 0, 7),
('EE-N-01-HS-101', 'EE', 1, 8, 1, 0, 8),
('EE-N-01-HS-103', 'EE', 1, 9, 1, 1, 1),
('EE-N-01-HS-105', 'EE', 1, 10, 1, 1, 2),
('EE-N-02-AU-201', 'EE', 2, 6, 1, 0, 2),
('EE-N-02-BS-201', 'EE', 2, 7, 1, 0, 1),
('EE-N-02-BS-202', 'EE', 2, 8, 1, 0, 4),
('EE-N-02-BS-207', 'EE', 2, 9, 1, 0, 3),
('EE-N-02-ES-202', 'EE', 2, 10, 1, 0, 6),
('EE-N-02-ES-204', 'EE', 2, 6, 1, 0, 5),
('EE-N-02-ES-206', 'EE', 2, 7, 1, 0, 8),
('EE-N-02-ES-208', 'EE', 2, 8, 1, 0, 7),
('EE-N-02-ES-209', 'EE', 2, 9, 1, 1, 2),
('EE-N-02-ES-210', 'EE', 2, 10, 1, 1, 1),
('EE-18-03-CO-301', 'EE', 3, 6, 1, 0, 3),
('EE-18-03-EL-301', 'EE', 3, 7, 1, 0, 4),
('EE-18-03-EL-305', 'EE', 3, 8, 1, 0, 1),
('EE-18-03-EL-310', 'EE', 3, 9, 1, NULL, NULL),
('EE-18-03-HU-302', 'EE', 3, 10, 1, 0, 2),
('EE-18-03-ME-304', 'EE', 3, 6, 1, 0, 7),
('EE-18-03-SC-303', 'EE', 3, 7, 1, 0, 5),
('EE-18-04-EL-401', 'EE', 4, 8, 1, 0, 2),
('EE-18-04-EL-402', 'EE', 4, 9, 1, 0, 1),
('EE-18-04-EL-403', 'EE', 4, 10, 1, 0, 3),
('EE-18-04-EL-404', 'EE', 4, 6, 1, 0, 4),
('EE-18-04-EL-405', 'EE', 4, 7, 1, 0, 6),
('EE-18-04-EL-406', 'EE', 4, 8, 1, 0, 5),
('EE-18-04-EL-410', 'EE', 4, 9, 1, NULL, NULL),
('EE-18-05-EL-501', 'EE', 5, 10, 1, 0, 1),
('EE-18-05-EL-502', 'EE', 5, 6, 1, 0, 8),
('EE-18-05-EL-503', 'EE', 5, 7, 1, 0, 3),
('EE-18-05-EL-504', 'EE', 5, 8, 1, 0, 6),
('EE-18-05-EL-506', 'EE', 5, 9, 0, NULL, NULL),
('EE-18-05-EL-510', 'EE', 5, 10, 1, NULL, NULL),
('EE-18-05-EL/ME/AU/IPE-505', 'EE', 5, 6, 1, 1, 1),
('EE-18-05-ET-502', 'EE', 5, 7, 1, 1, 2),
('EE-18-06-EL-601', 'EE', 6, 8, 1, 1, 1),
('EE-18-06-EL-602', 'EE', 6, 9, 1, 0, 2),
('EE-18-06-EL-603', 'EE', 6, 10, 1, 0, 4),
('EE-18-06-EL-604', 'EE', 6, 6, 1, 1, 2),
('EE-18-06-EL-610', 'EE', 6, 7, 1, NULL, NULL),
('EE-18-06-EL-611', 'EE', 6, 8, 1, NULL, NULL),
('EE-18-06-EL-612', 'EE', 6, 9, 1, NULL, NULL),
('EE-18-06-HU-601', 'EE', 6, 10, 1, 0, 7),
('PT-N-01-BS-101', 'PT', 1, 11, 1, 0, 1),
('PT-N-01-BS-102', 'PT', 1, 12, 1, 0, 2),
('PT-N-01-BS-105', 'PT', 1, 13, 1, 0, 3),
('PT-N-01-BS-107', 'PT', 1, 14, 1, 0, 4),
('PT-N-01-BS-109', 'PT', 1, 15, 1, 0, 5),
('PT-N-01-ES-101', 'PT', 1, 11, 1, 0, 6),
('PT-N-01-ES-103', 'PT', 1, 12, 1, 0, 7),
('PT-N-01-HS-101', 'PT', 1, 13, 1, 0, 8),
('PT-N-01-HS-103', 'PT', 1, 14, 1, 1, 1),
('PT-N-01-HS-105', 'PT', 1, 15, 1, 1, 2),
('PT-N-02-AU-201', 'PT', 2, 11, 1, 0, 2),
('PT-N-02-BS-201', 'PT', 2, 12, 1, 0, 1),
('PT-N-02-BS-202', 'PT', 2, 13, 1, 0, 4),
('PT-N-02-BS-207', 'PT', 2, 14, 1, 0, 3),
('PT-N-02-ES-202', 'PT', 2, 15, 1, 0, 6),
('PT-N-02-ES-204', 'PT', 2, 11, 1, 0, 5),
('PT-N-02-ES-206', 'PT', 2, 12, 1, 0, 8),
('PT-N-02-ES-208', 'PT', 2, 13, 1, 0, 7),
('PT-N-02-ES-209', 'PT', 2, 14, 1, 1, 2),
('PT-N-02-ES-210', 'PT', 2, 15, 1, 1, 1),
('PT-18-03-CO-301', 'PT', 3, 11, 1, 0, 3),
('PT-18-03-EL-304', 'PT', 3, 12, 1, 0, 4),
('PT-18-03-ET-304', 'PT', 3, 13, 1, 0, 1),
('PT-18-03-HU-302', 'PT', 3, 14, 1, 0, 2),
('PT-18-03-PT-301', 'PT', 3, 15, 1, 0, 7),
('PT-18-03-PT-302', 'PT', 3, 11, 1, 0, 8),
('PT-18-03-PT-310', 'PT', 3, 12, 1, NULL, NULL),
('PT-18-04-ME-404', 'PT', 4, 13, 1, 0, 2),
('PT-18-04-PT-401', 'PT', 4, 14, 1, 0, 1),
('PT-18-04-PT-402', 'PT', 4, 15, 1, 0, 3),
('PT-18-04-PT-403', 'PT', 4, 11, 1, 0, 4),
('PT-18-04-PT-404', 'PT', 4, 12, 1, 0, 5),
('PT-18-04-PT-405', 'PT', 4, 13, 1, 0, 6),
('PT-18-04-PT-410', 'PT', 4, 14, 1, NULL, NULL),
('PT-18-05-PT-501', 'PT', 5, 15, 1, 0, 1),
('PT-18-05-PT-502', 'PT', 5, 11, 1, 0, 7),
('PT-18-05-PT-503', 'PT', 5, 12, 1, 0, 3),
('PT-18-05-PT-504', 'PT', 5, 13, 1, 0, 5),
('PT-18-05-PT-505', 'PT', 5, 14, 1, 0, 6),
('PT-18-05-PT-506', 'PT', 5, 15, 1, 0, 2),
('PT-18-05-PT-510', 'PT', 5, 11, 1, NULL, NULL),
('PT-18-06-HU-601', 'PT', 6, 12, 1, 0, 6),
('PT-18-06-PT-601', 'PT', 6, 13, 1, 1, 1),
('PT-18-06-PT-602', 'PT', 6, 14, 1, 0, 5),
('PT-18-06-PT-603', 'PT', 6, 15, 1, 0, 4),
('PT-18-06-PT-604', 'PT', 6, 11, 1, 1, 2),
('PT-18-06-PT-605', 'PT', 6, 12, 0, NULL, NULL),
('PT-18-06-PT-606', 'PT', 6, 13, 0, NULL, NULL),
('PT-18-06-PT-610', 'PT', 6, 14, 1, NULL, NULL),
('PT-18-06-PT-611', 'PT', 6, 15, 1, NULL, NULL),
('PT-18-06-PT-612', 'PT', 6, 11, 1, NULL, NULL);

CREATE TEMPORARY TABLE tmp_demo_weeks (
    week_no INT PRIMARY KEY
) ENGINE=InnoDB;
INSERT INTO tmp_demo_weeks VALUES
(0),(1),(2),(3),(4),(5),(6),(7),(8),(9);

-- First Monday of the 10 complete weeks before the current week.
SET @demo_start = DATE_SUB(
    DATE_SUB(CURDATE(), INTERVAL WEEKDAY(CURDATE()) DAY),
    INTERVAL 10 WEEK
);

START TRANSACTION;

-- 1. Assign previously unassigned catalogue subjects to known active demo
-- faculty in the same department, preserving any existing assignments.
UPDATE subjects s
JOIN tmp_demo_subject_plan p ON p.subject_code = s.subject_code
JOIN departments d ON d.department_id = s.department_id
JOIN faculty f ON f.faculty_id = p.demo_faculty_id
              AND f.department_id = s.department_id
JOIN users u ON u.user_id = f.user_id
             AND u.role = 'faculty' AND u.is_active = TRUE
SET s.faculty_id = f.faculty_id
WHERE s.faculty_id IS NULL
  AND s.curriculum_scheme IN ('NEP_2020','SCTE_2018')
  AND d.department_code = p.department_code
  AND s.semester = p.semester;

-- 2. Enroll active students in their own department/current semester.
-- Original demo students receive selected elective options/paired electives.
-- New students receive compulsory courses only; no elective is silently chosen.
INSERT INTO student_subjects
    (student_id, subject_id, term_id, enrolled_on)
SELECT st.student_id, s.subject_id, t.term_id,
       CASE WHEN st.student_id BETWEEN 1 AND 300 THEN @demo_start
            ELSE CURDATE() END
FROM students st
JOIN users u ON u.user_id = st.user_id
             AND u.role = 'student' AND u.is_active = TRUE
JOIN subjects s ON s.department_id = st.department_id
               AND s.semester = st.semester
               AND s.curriculum_scheme IN ('NEP_2020','SCTE_2018')
JOIN tmp_demo_subject_plan p ON p.subject_code = s.subject_code
JOIN departments d ON d.department_id = st.department_id
                  AND d.department_code = p.department_code
JOIN academic_terms t ON t.academic_year = '2026-27'
                     AND t.is_demo = TRUE AND t.is_current = TRUE
                     AND t.term_kind = CASE WHEN MOD(st.semester, 2) = 1 THEN 'Odd' ELSE 'Even' END
LEFT JOIN student_subjects e ON e.student_id = st.student_id
                            AND e.subject_id = s.subject_id
                            AND e.term_id = t.term_id
WHERE p.semester = st.semester
  AND (s.elective_group IS NULL
       OR (st.student_id BETWEEN 1 AND 300 AND p.chosen_for_demo = TRUE))
  AND e.student_id IS NULL;

-- 3. Generate conflict-free, weekday-only demo class sessions.
-- Sessions use the planned faculty only. If an assignment was changed manually,
-- report it in the final checks rather than simulate a class with the wrong faculty.
INSERT INTO class_sessions
    (subject_id, term_id, faculty_id, class_date, period_no, is_finalized, is_demo)
SELECT s.subject_id, t.term_id, s.faculty_id,
       DATE_ADD(@demo_start, INTERVAL (7 * w.week_no + p.weekday_index) DAY),
       p.period_no, TRUE, TRUE
FROM tmp_demo_subject_plan p
JOIN subjects s ON s.subject_code = p.subject_code
               AND s.faculty_id = p.demo_faculty_id
               AND s.semester = p.semester
               AND s.curriculum_scheme IN ('NEP_2020','SCTE_2018')
JOIN faculty f ON f.faculty_id = s.faculty_id AND f.department_id = s.department_id
JOIN users u ON u.user_id = f.user_id AND u.role = 'faculty' AND u.is_active = TRUE
JOIN departments d ON d.department_id = s.department_id AND d.department_code = p.department_code
JOIN academic_terms t ON t.academic_year = '2026-27'
                     AND t.is_demo = TRUE AND t.is_current = TRUE
                     AND t.term_kind = CASE WHEN MOD(s.semester, 2) = 1 THEN 'Odd' ELSE 'Even' END
CROSS JOIN tmp_demo_weeks w
LEFT JOIN class_sessions c ON c.subject_id = s.subject_id
                          AND c.term_id = t.term_id
                          AND c.class_date = DATE_ADD(@demo_start, INTERVAL (7 * w.week_no + p.weekday_index) DAY)
                          AND c.period_no = p.period_no
WHERE p.chosen_for_demo = TRUE AND p.weekday_index IS NOT NULL
  AND EXISTS (
      SELECT 1 FROM student_subjects e
      WHERE e.subject_id = s.subject_id AND e.term_id = t.term_id
        AND e.student_id BETWEEN 1 AND 300
  )
  AND c.session_id IS NULL
  AND DATE_ADD(@demo_start, INTERVAL (7 * w.week_no + p.weekday_index) DAY) < CURDATE();

-- 4. Generate attendance for original demo accounts only.
-- Deterministic synthetic variation across students and class sessions.
INSERT INTO attendance
    (student_id, subject_id, attendance_date, status, term_id, session_id)
SELECT e.student_id, e.subject_id, c.class_date,
       CASE WHEN MOD(CRC32(CONCAT('att:', e.student_id, ':', e.subject_id,
                                  ':', c.class_date, ':', c.period_no)), 100)
           < LEAST(99, GREATEST(48,
                87 + 2 * (COALESCE(st.studytime, 2) - 2)
                - 7 * COALESCE(st.previous_failures, 0)
                + MOD(CRC32(CONCAT('habit:', st.student_id)), 21) - 10))
            THEN 'Present' ELSE 'Absent' END,
       e.term_id, c.session_id
FROM student_subjects e
JOIN students st ON st.student_id = e.student_id
JOIN class_sessions c ON c.subject_id = e.subject_id AND c.term_id = e.term_id
JOIN academic_terms t ON t.term_id = e.term_id AND t.academic_year = '2026-27'
                     AND t.is_demo = TRUE
LEFT JOIN attendance a ON a.student_id = e.student_id AND a.session_id = c.session_id
WHERE e.student_id BETWEEN 1 AND 300
  AND c.is_demo = TRUE AND c.is_finalized = TRUE
  AND c.class_date >= @demo_start AND c.class_date < CURDATE()
  AND c.class_date >= e.enrolled_on
  AND (e.withdrawn_on IS NULL OR c.class_date < e.withdrawn_on)
  AND a.attendance_id IS NULL;

-- 5. Generate normalized demonstration results using lesson attendance,
-- study time, synthetic previous failures and student/subject variation.
-- Keep the initial G1/G2/final_marks schema, as used by the trained ML demo.
CREATE TEMPORARY TABLE tmp_demo_scores AS
SELECT a.student_id, a.subject_id, a.term_id,
       LEAST(95, GREATEST(25,
         35 + 6 * COALESCE(st.studytime, 2)
         - 7 * COALESCE(st.previous_failures, 0)
         + 25.0 * AVG(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END)
         + MOD(CRC32(CONCAT('ability:', a.student_id)), 25) - 12
         + MOD(CRC32(CONCAT('subject:', a.student_id, ':', a.subject_id)), 11) - 5
       )) AS baseline
FROM attendance a
JOIN class_sessions c ON c.session_id = a.session_id AND c.is_demo = TRUE
JOIN students st ON st.student_id = a.student_id
JOIN subjects s ON s.subject_id = a.subject_id
JOIN academic_terms t ON t.term_id = a.term_id AND t.academic_year = '2026-27'
                     AND t.is_demo = TRUE
WHERE a.student_id BETWEEN 1 AND 300
  AND c.class_date >= @demo_start AND c.class_date < CURDATE()
  AND s.course_type IN ('theory','practical','theory_practical')
GROUP BY a.student_id, a.subject_id, a.term_id, st.studytime, st.previous_failures;

INSERT INTO marks
    (student_id, subject_id, G1, G2, final_marks, term_id, is_demo)
SELECT v.student_id, v.subject_id,
       LEAST(20, GREATEST(0, ROUND((v.baseline
          + MOD(CRC32(CONCAT('g1:', v.student_id, ':', v.subject_id)), 15) - 7) / 5))),
       LEAST(20, GREATEST(0, ROUND((v.baseline
          + MOD(CRC32(CONCAT('g2:', v.student_id, ':', v.subject_id)), 15) - 6) / 5))),
       LEAST(100, GREATEST(0, ROUND(v.baseline
          + MOD(CRC32(CONCAT('final:', v.student_id, ':', v.subject_id)), 15) - 7, 2))),
       v.term_id, TRUE
FROM tmp_demo_scores v
LEFT JOIN marks m ON m.student_id = v.student_id AND m.subject_id = v.subject_id
                 AND m.term_id = v.term_id
WHERE m.mark_id IS NULL;

-- 6. One labelled fictional feedback comment per original demo student,
-- for a subject in their registered roster.
INSERT INTO feedback
    (student_id, subject_id, comment, sentiment, term_id, faculty_id, is_demo)
SELECT q.student_id, q.subject_id,
       CASE
           WHEN q.variant < 3 THEN 'The teacher explains the concepts clearly and uses useful examples.'
           WHEN q.variant < 6 THEN 'The classes are helpful and the practical exercises improve understanding.'
           WHEN q.variant < 8 THEN 'The course is progressing normally. More practice examples would be helpful.'
           ELSE 'Some topics are difficult to follow. More revision and slower explanations would help.'
       END,
       CASE WHEN q.variant < 6 THEN 'Positive'
            WHEN q.variant < 8 THEN 'Neutral'
            ELSE 'Negative' END,
       q.term_id, q.faculty_id, TRUE
FROM (
    SELECT e.student_id, e.subject_id, e.term_id, s.faculty_id,
           MOD(CRC32(CONCAT('feedback:', e.student_id)), 10) AS variant,
           ROW_NUMBER() OVER (
               PARTITION BY e.student_id
               ORDER BY CRC32(CONCAT('feedback-subject:', e.student_id, ':', e.subject_id)),
                        e.subject_id
           ) AS rn
    FROM student_subjects e
    JOIN subjects s ON s.subject_id = e.subject_id AND s.faculty_id IS NOT NULL
    JOIN academic_terms t ON t.term_id = e.term_id AND t.academic_year = '2026-27'
                         AND t.is_demo = TRUE AND t.is_current = TRUE
    WHERE e.student_id BETWEEN 1 AND 300
      AND s.course_type IN ('theory','practical','theory_practical')
) q
LEFT JOIN feedback f ON f.student_id = q.student_id AND f.subject_id = q.subject_id
                    AND f.term_id = q.term_id
WHERE q.rn = 1 AND f.feedback_id IS NULL;

-- VERIFICATION. All failure checks must be zero; original counts remain intact.
SELECT
    (SELECT COUNT(*) FROM students) AS students,
    (SELECT COUNT(*) FROM faculty) AS faculty,
    (SELECT COUNT(*) FROM subjects) AS subjects,
    (SELECT COUNT(*) FROM subjects WHERE faculty_id IS NULL) AS unassigned_subjects,
    (SELECT COUNT(*) FROM student_subjects) AS enrolled_subject_rows,
    (SELECT COUNT(DISTINCT student_id) FROM student_subjects) AS students_enrolled,
    (SELECT COUNT(*) FROM class_sessions WHERE is_demo = TRUE) AS demo_class_sessions,
    (SELECT COUNT(*) FROM attendance) AS attendance_records,
    (SELECT COUNT(*) FROM marks WHERE is_demo = TRUE) AS demo_marks,
    (SELECT COUNT(*) FROM feedback WHERE is_demo = TRUE) AS demo_feedback;

-- Expected 0: no generated records on the three newly added IDs.
SELECT
    (SELECT COUNT(*) FROM attendance WHERE student_id > 300) AS new_student_attendance,
    (SELECT COUNT(*) FROM marks WHERE student_id > 300 AND is_demo = TRUE) AS new_student_demo_marks,
    (SELECT COUNT(*) FROM feedback WHERE student_id > 300 AND is_demo = TRUE) AS new_student_demo_feedback;

-- Expected 0: verify all planned assignments and matching course identifiers.
SELECT COUNT(*) AS plan_mismatches
FROM tmp_demo_subject_plan p
LEFT JOIN departments d ON d.department_code = p.department_code
LEFT JOIN subjects s ON s.subject_code = p.subject_code
                    AND s.department_id = d.department_id
                    AND s.semester = p.semester
                    AND s.faculty_id = p.demo_faculty_id
                    AND s.curriculum_scheme IN ('NEP_2020', 'SCTE_2018')
WHERE s.subject_id IS NULL;

-- Expected zero rows: no faculty or cohort timetable overlap.
SELECT faculty_id, class_date, period_no, COUNT(*) AS overlapping_sessions
FROM class_sessions
WHERE is_demo = TRUE
GROUP BY faculty_id, class_date, period_no
HAVING COUNT(*) > 1;

SELECT s.department_id, s.semester, c.class_date, c.period_no, COUNT(*) AS overlapping_sessions
FROM class_sessions c
JOIN subjects s ON s.subject_id = c.subject_id
WHERE c.is_demo = TRUE
GROUP BY s.department_id, s.semester, c.class_date, c.period_no
HAVING COUNT(*) > 1;

-- Check enrollment respects the student's current department and semester.
SELECT COUNT(*) AS wrong_enrollment
FROM student_subjects e
JOIN students st ON st.student_id = e.student_id
JOIN subjects s ON s.subject_id = e.subject_id
WHERE st.department_id <> s.department_id OR st.semester <> s.semester;

-- IMPORTANT: this file deliberately leaves the transaction open.
-- DO NOT run COMMIT until all verification outputs are reviewed.
-- If any error occurred, ROLLBACK instead.
