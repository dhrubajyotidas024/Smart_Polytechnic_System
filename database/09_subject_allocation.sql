-- Smart Polytechnic: term-specific faculty subject allocation (MySQL 8).
-- Stop Flask and take a database backup before running.
-- Existing subjects.faculty_id is retained as the legacy source for importing
-- the two confirmed demo terms. It must not be used as a fallback for future
-- academic terms after the application has been updated.
USE smart_polytechnic;

CREATE TABLE IF NOT EXISTS faculty_subject_allocations (
    term_id INT NOT NULL,
    subject_id INT NOT NULL,
    faculty_id INT DEFAULT NULL,
    assigned_by INT DEFAULT NULL,
    assigned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (term_id, subject_id),
    KEY ix_subject_allocation_faculty (faculty_id, term_id),
    CONSTRAINT fk_subject_allocation_term
        FOREIGN KEY (term_id) REFERENCES academic_terms(term_id),
    CONSTRAINT fk_subject_allocation_subject
        FOREIGN KEY (subject_id) REFERENCES subjects(subject_id),
    CONSTRAINT fk_subject_allocation_faculty
        FOREIGN KEY (faculty_id) REFERENCES faculty(faculty_id)
        ON DELETE SET NULL,
    CONSTRAINT fk_subject_allocation_admin
        FOREIGN KEY (assigned_by) REFERENCES users(user_id)
        ON DELETE SET NULL
) ENGINE=InnoDB;

DROP PROCEDURE IF EXISTS initialize_subject_allocations;
DELIMITER $$

CREATE PROCEDURE initialize_subject_allocations()
BEGIN
    DECLARE v_count INT;
    DECLARE v_expected INT;
    DECLARE v_inserted INT;

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    -- Never overwrite existing term-wise assignments on a rerun.
    SELECT COUNT(*) INTO v_count FROM faculty_subject_allocations;

    IF v_count <> 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Subject allocations already initialized. No changes made.';
    END IF;

    -- Confirm the exact two demo terms shown in the database inspection.
    SELECT COUNT(*) INTO v_count
    FROM academic_terms
    WHERE academic_year = '2026-27'
      AND is_demo = TRUE
      AND (
          (term_id = 1 AND term_kind = 'Odd' AND is_current = TRUE AND term_run = 1)
          OR
          (term_id = 2 AND term_kind = 'Even' AND is_current = FALSE AND term_run = 1)
      );

    IF v_count <> 2 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Expected demo terms have changed. Review before initializing.';
    END IF;

    SELECT COUNT(*) INTO v_count FROM academic_terms;

    IF v_count <> 2 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Additional terms exist. Review historical allocations before importing.';
    END IF;

    SELECT COUNT(*) INTO v_expected
    FROM subjects
    WHERE curriculum_scheme <> 'DEMO';

    IF v_expected <> 172 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Official subject count has changed. Review before importing.';
    END IF;

    -- Existing faculty access is department-restricted. Do not silently
    -- import cross-department assignments that the current portal rejects.
    SELECT COUNT(*) INTO v_count
    FROM subjects s
    JOIN faculty f ON f.faculty_id = s.faculty_id
    WHERE s.curriculum_scheme <> 'DEMO'
      AND f.department_id <> s.department_id;

    IF v_count <> 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Cross-department assignments exist. Review before importing.';
    END IF;

    -- Every official subject belongs to the corresponding odd/even term.
    -- Copy only the original assignment; never copy or alter academic data.
    -- NULL assigned_by identifies assignments imported from the old system.
    INSERT INTO faculty_subject_allocations
        (term_id, subject_id, faculty_id, assigned_by)
    SELECT
        t.term_id,
        s.subject_id,
        s.faculty_id,
        NULL
    FROM academic_terms t
    JOIN subjects s
      ON MOD(s.semester, 2) =
            CASE WHEN t.term_kind = 'Odd' THEN 1 ELSE 0 END
    WHERE t.term_id IN (1, 2)
      AND s.curriculum_scheme <> 'DEMO';

    SET v_inserted = ROW_COUNT();

    IF v_inserted <> v_expected THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Unexpected allocation count. Initialization rolled back.';
    END IF;

    -- Verify the imported allocation against the original legacy assignment.
    SELECT COUNT(*) INTO v_count
    FROM faculty_subject_allocations a
    JOIN subjects s ON s.subject_id = a.subject_id
    JOIN academic_terms t ON t.term_id = a.term_id
    WHERE t.term_id IN (1, 2)
      AND s.curriculum_scheme <> 'DEMO'
      AND (a.faculty_id <=> s.faculty_id)
      AND MOD(s.semester, 2) =
            CASE WHEN t.term_kind = 'Odd' THEN 1 ELSE 0 END;

    IF v_count <> v_expected THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Imported assignment verification failed. Initialization rolled back.';
    END IF;

    COMMIT;
END$$

DELIMITER ;

CALL initialize_subject_allocations();
DROP PROCEDURE initialize_subject_allocations;

-- Expected: 172 imported official-subject allocations across both demo terms.
SELECT
    t.term_id,
    t.academic_year,
    t.term_kind,
    t.is_demo,
    d.department_code,
    COUNT(a.subject_id) AS total_subjects,
    COUNT(a.faculty_id) AS assigned_subjects,
    SUM(a.faculty_id IS NULL) AS unassigned_subjects
FROM faculty_subject_allocations a
JOIN academic_terms t ON t.term_id = a.term_id
JOIN subjects s ON s.subject_id = a.subject_id
JOIN departments d ON d.department_id = s.department_id
GROUP BY t.term_id, t.academic_year, t.term_kind, t.is_demo,
         d.department_code
ORDER BY t.term_id, d.department_code;

SELECT COUNT(*) AS total_imported_allocations
FROM faculty_subject_allocations;

-- Existing academic records remain in their original tables.
SELECT
    (SELECT COUNT(*) FROM class_sessions) AS class_sessions,
    (SELECT COUNT(*) FROM attendance) AS attendance_records,
    (SELECT COUNT(*) FROM marks) AS marks_records,
    (SELECT COUNT(*) FROM feedback) AS feedback_records;

-- Original teaching attribution is authoritative in class_sessions and feedback.
-- Nonzero differences reveal recorded historical instructors different from
-- the imported legacy allocation; the script deliberately does not rewrite them.
SELECT
    (SELECT COUNT(*)
     FROM class_sessions c
     JOIN faculty_subject_allocations a
       ON a.term_id = c.term_id AND a.subject_id = c.subject_id
     WHERE c.faculty_id IS NOT NULL AND NOT (c.faculty_id <=> a.faculty_id))
        AS class_instructor_differences,
    (SELECT COUNT(*)
     FROM feedback fb
     JOIN faculty_subject_allocations a
       ON a.term_id = fb.term_id AND a.subject_id = fb.subject_id
     WHERE fb.faculty_id IS NOT NULL AND NOT (fb.faculty_id <=> a.faculty_id))
        AS feedback_instructor_differences;
