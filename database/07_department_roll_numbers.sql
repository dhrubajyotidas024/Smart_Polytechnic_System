-- MySQL 8: initialize persistent roll counters and migrate the two verified
-- legacy CSE admissions. Stop Flask and take a database backup first.
-- Run once. This changes identifiers, never student/member/application IDs.
USE smart_polytechnic;

CREATE TABLE IF NOT EXISTS department_roll_sequences (
    department_id INT NOT NULL,
    last_number INT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (department_id),
    CONSTRAINT fk_roll_sequence_department
        FOREIGN KEY (department_id) REFERENCES departments(department_id)
) ENGINE=InnoDB;

DROP PROCEDURE IF EXISTS migrate_legacy_department_rolls;
DELIMITER $$

CREATE PROCEDURE migrate_legacy_department_rolls()
BEGIN
    DECLARE v_cse_id INT;
    DECLARE v_last INT UNSIGNED;
    DECLARE v_matched INT;
    DECLARE v_roll_303 VARCHAR(30);
    DECLARE v_roll_304 VARCHAR(30);

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    -- Include both activated and reserved student numbers. Never reset an
    -- existing counter downward, even if a student has been deleted.
    INSERT INTO department_roll_sequences (department_id, last_number)
    SELECT d.department_id,
           COALESCE(MAX(CAST(SUBSTRING_INDEX(i.issued_number, '-', -1)
                            AS UNSIGNED)), 0)
    FROM departments d
    LEFT JOIN (
        SELECT department_id, roll_number AS issued_number
        FROM students
        UNION ALL
        SELECT department_id, institution_id
        FROM verified_members
        WHERE role = 'student'
        UNION ALL
        SELECT department_id, admission_number
        FROM admission_applications
        WHERE admission_number IS NOT NULL
    ) i ON i.department_id = d.department_id
       AND i.issued_number REGEXP CONCAT('^NP-', d.department_code, '-[0-9]+$')
    GROUP BY d.department_id
    ON DUPLICATE KEY UPDATE
        last_number = GREATEST(department_roll_sequences.last_number, VALUES(last_number));

    SELECT department_id INTO v_cse_id
    FROM departments WHERE department_code = 'CSE';

    IF v_cse_id IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'CSE department not found.';
    END IF;

    SELECT last_number INTO v_last
    FROM department_roll_sequences WHERE department_id = v_cse_id
    FOR UPDATE;

    -- Match the exact records verified in the database screenshots.
    SELECT COUNT(*) INTO v_matched
    FROM students s
    JOIN verified_members v
      ON v.user_id = s.user_id AND v.role = 'student'
     AND v.department_id = s.department_id
    JOIN admission_applications a
      ON a.member_id = v.member_id AND a.department_id = s.department_id
    WHERE s.department_id = v_cse_id
      AND s.roll_number = v.institution_id
      AND s.roll_number = a.admission_number
      AND (
          (s.student_id = 303 AND v.member_id = 529 AND s.roll_number = 'NP-ADM-000006')
          OR
          (s.student_id = 304 AND v.member_id = 531 AND s.roll_number = 'NP-ADM-000007')
      );

    IF v_matched <> 2 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Expected two matching legacy admissions. No record changes committed.';
    END IF;

    IF v_last > 4294967293 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Department roll counter exhausted.';
    END IF;

    SET v_roll_303 = CONCAT('NP-CSE-',
        LPAD(CAST(v_last + 1 AS CHAR), GREATEST(3, CHAR_LENGTH(CAST(v_last + 1 AS CHAR))), '0'));
    SET v_roll_304 = CONCAT('NP-CSE-',
        LPAD(CAST(v_last + 2 AS CHAR), GREATEST(3, CHAR_LENGTH(CAST(v_last + 2 AS CHAR))), '0'));

    UPDATE students s
    JOIN verified_members v
      ON v.user_id = s.user_id AND v.role = 'student'
     AND v.department_id = s.department_id
    JOIN admission_applications a
      ON a.member_id = v.member_id AND a.department_id = s.department_id
    SET s.roll_number = IF(s.student_id = 303, v_roll_303, v_roll_304),
        v.institution_id = IF(s.student_id = 303, v_roll_303, v_roll_304),
        a.admission_number = IF(s.student_id = 303, v_roll_303, v_roll_304)
    WHERE s.department_id = v_cse_id
      AND s.roll_number = v.institution_id
      AND s.roll_number = a.admission_number
      AND (
          (s.student_id = 303 AND v.member_id = 529 AND s.roll_number = 'NP-ADM-000006')
          OR
          (s.student_id = 304 AND v.member_id = 531 AND s.roll_number = 'NP-ADM-000007')
      );

    SELECT COUNT(*) INTO v_matched
    FROM students s
    JOIN verified_members v ON v.user_id = s.user_id AND v.role = 'student'
    JOIN admission_applications a ON a.member_id = v.member_id
    WHERE s.department_id = v_cse_id
      AND s.roll_number = v.institution_id
      AND s.roll_number = a.admission_number
      AND (
          (s.student_id = 303 AND v.member_id = 529 AND s.roll_number = v_roll_303)
          OR
          (s.student_id = 304 AND v.member_id = 531 AND s.roll_number = v_roll_304)
      );

    IF v_matched <> 2 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Roll number verification failed. No record changes committed.';
    END IF;

    UPDATE department_roll_sequences
    SET last_number = v_last + 2
    WHERE department_id = v_cse_id;

    COMMIT;
END$$

DELIMITER ;

CALL migrate_legacy_department_rolls();
DROP PROCEDURE migrate_legacy_department_rolls;

-- Verify linked records and next available numbers.
SELECT s.student_id, v.member_id, d.department_code,
       s.roll_number, v.institution_id, a.admission_number
FROM students s
JOIN departments d ON d.department_id = s.department_id
JOIN verified_members v ON v.user_id = s.user_id AND v.role = 'student'
JOIN admission_applications a ON a.member_id = v.member_id
WHERE s.student_id IN (303, 304)
ORDER BY s.student_id;

SELECT d.department_code, r.last_number,
       CONCAT('NP-', d.department_code, '-',
           LPAD(CAST(r.last_number + 1 AS CHAR),
                GREATEST(3, CHAR_LENGTH(CAST(r.last_number + 1 AS CHAR))), '0')) AS next_roll_number
FROM department_roll_sequences r
JOIN departments d ON d.department_id = r.department_id
ORDER BY d.department_code;
