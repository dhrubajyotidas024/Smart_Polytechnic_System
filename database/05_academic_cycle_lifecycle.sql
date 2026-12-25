-- Smart Polytechnic academic lifecycle upgrade (MySQL 8).
-- Run ONCE after a fresh backup. Stop the Flask application while migrating.
-- Verify that term 1 (2026-27 Odd, demo) is the ONLY active term and term 2
-- (2026-27 Even, demo) is inactive. The single-current-term guard must already
-- have been installed. DDL auto-commits: stop on any error; do not rerun blindly.
USE smart_polytechnic;

-- Keep login activation independent of academic progression.
ALTER TABLE students
    ADD COLUMN academic_status ENUM('Active','On Hold','Completed','Demo Archive')
        NOT NULL DEFAULT 'Active',
    ADD KEY ix_students_academic_cycle (academic_status, semester, department_id);

-- Allow a clean new term instead of reactivating an old populated demo term.
-- Existing term IDs and all their dependent records remain unchanged.
ALTER TABLE academic_terms
    ADD COLUMN term_run INT UNSIGNED NOT NULL DEFAULT 1,
    DROP INDEX uq_academic_term,
    ADD UNIQUE KEY uq_academic_term (academic_year, term_kind, is_demo, term_run);

-- The previously generated separate even-semester demo cohort is retained as
-- a read-only archive. Only original synthetic accounts 1-300 whose existing
-- enrollment matches the old inactive demo Even term can be archived here.
-- No real/new account is archived. No student, term or academic record deleted.
START TRANSACTION;

UPDATE students st
SET st.academic_status = 'Demo Archive'
WHERE st.student_id BETWEEN 1 AND 300
  AND MOD(st.semester, 2) = 0
  AND st.academic_status = 'Active'
  AND EXISTS (
      SELECT 1
      FROM student_subjects e
      JOIN subjects s ON s.subject_id = e.subject_id
      JOIN academic_terms t ON t.term_id = e.term_id
      WHERE e.student_id = st.student_id
        AND s.semester = st.semester
        AND t.term_id = 2
        AND t.academic_year = '2026-27'
        AND t.term_kind = 'Even'
        AND t.is_demo = TRUE
        AND t.is_current = FALSE
  );

SELECT academic_status, COUNT(*) AS students
FROM students
GROUP BY academic_status;

SELECT term_id, academic_year, term_kind, is_demo, is_current, term_run
FROM academic_terms ORDER BY term_id;

SELECT
    (SELECT COUNT(*) FROM students) AS total_students,
    (SELECT COUNT(*) FROM student_subjects) AS enrolled_subjects,
    (SELECT COUNT(*) FROM class_sessions) AS class_sessions,
    (SELECT COUNT(*) FROM attendance) AS attendance,
    (SELECT COUNT(*) FROM marks) AS marks,
    (SELECT COUNT(*) FROM feedback) AS feedback;

-- Expected for the confirmed starting database: Active 153, Demo Archive 150,
-- total students 303, term 1 active, term 2 inactive, original academic data
-- unchanged. If counts match, issue COMMIT in MySQL. Otherwise ROLLBACK the
-- archive UPDATE and investigate. The schema columns remain after ROLLBACK.
