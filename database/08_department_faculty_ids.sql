-- MySQL 8: one-time faculty employee-ID migration.
-- Stop Flask and back up smart_polytechnic before running this script.
-- The mapping below matches the 14 faculty profiles and 15 memberships
-- confirmed in the database screenshots (including the pending EE invitation).
USE smart_polytechnic;

CREATE TABLE IF NOT EXISTS department_faculty_sequences (
    department_id INT NOT NULL,
    last_number INT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (department_id),
    CONSTRAINT fk_faculty_sequence_department
        FOREIGN KEY (department_id) REFERENCES departments(department_id)
) ENGINE=InnoDB;

DROP PROCEDURE IF EXISTS migrate_department_faculty_ids;
DELIMITER $$

CREATE PROCEDURE migrate_department_faculty_ids()
BEGIN
    DECLARE v_matched INT;
    DECLARE v_count INT;

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        DROP TEMPORARY TABLE IF EXISTS tmp_faculty_id_migration;
        RESIGNAL;
    END;

    START TRANSACTION;

    -- Abort rather than overwrite an initialized sequence or renumber
    -- anyone whose ID has already been migrated.
    SELECT COUNT(*) INTO v_count FROM department_faculty_sequences;
    IF v_count <> 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Faculty sequences already initialized. Migration stopped.';
    END IF;

    SELECT COUNT(*) INTO v_count FROM faculty;
    IF v_count <> 14 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Faculty profile count changed. Review before migrating.';
    END IF;

    SELECT COUNT(*) INTO v_count FROM verified_members WHERE role = 'faculty';
    IF v_count <> 15 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Faculty membership count changed. Review before migrating.';
    END IF;

    -- Do not silently modify external references to these identifiers.
    SELECT COUNT(*) INTO v_count
    FROM information_schema.KEY_COLUMN_USAGE
    WHERE REFERENCED_TABLE_SCHEMA = DATABASE()
      AND (
            (REFERENCED_TABLE_NAME = 'faculty'
             AND REFERENCED_COLUMN_NAME = 'employee_id')
            OR
            (REFERENCED_TABLE_NAME = 'verified_members'
             AND REFERENCED_COLUMN_NAME = 'institution_id')
          );

    IF v_count <> 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Incoming identifier references exist. Review before migrating.';
    END IF;

    DROP TEMPORARY TABLE IF EXISTS tmp_faculty_id_migration;
    CREATE TEMPORARY TABLE tmp_faculty_id_migration (
        member_id INT NOT NULL PRIMARY KEY,
        faculty_id INT NULL UNIQUE,
        department_code VARCHAR(10) NOT NULL,
        old_id VARCHAR(30) NOT NULL UNIQUE,
        sequence_number INT UNSIGNED NOT NULL,
        new_id VARCHAR(30) NOT NULL UNIQUE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

    INSERT INTO tmp_faculty_id_migration
        (member_id, faculty_id, department_code, old_id, sequence_number, new_id)
    VALUES
        (512,  1, 'CSE', 'NP-FAC-001', 1, 'NP-FAC-CSE-001'),
        (513,  2, 'CSE', 'NP-FAC-002', 2, 'NP-FAC-CSE-002'),
        (515,  4, 'CSE', 'NP-FAC-004', 3, 'NP-FAC-CSE-003'),
        (516,  5, 'CSE', 'NP-FAC-005', 4, 'NP-FAC-CSE-004'),
        (517,  6, 'EE',  'NP-FAC-006', 1, 'NP-FAC-EE-001'),
        (518,  7, 'EE',  'NP-FAC-007', 2, 'NP-FAC-EE-002'),
        (519,  8, 'EE',  'NP-FAC-008', 3, 'NP-FAC-EE-003'),
        (520,  9, 'EE',  'NP-FAC-009', 4, 'NP-FAC-EE-004'),
        (521, 10, 'EE',  'NP-FAC-010', 5, 'NP-FAC-EE-005'),
        (530, NULL,'EE', 'NP-FAC-023', 6, 'NP-FAC-EE-006'),
        (522, 11, 'PT',  'NP-FAC-011', 1, 'NP-FAC-PT-001'),
        (523, 12, 'PT',  'NP-FAC-012', 2, 'NP-FAC-PT-002'),
        (524, 13, 'PT',  'NP-FAC-013', 3, 'NP-FAC-PT-003'),
        (525, 14, 'PT',  'NP-FAC-014', 4, 'NP-FAC-PT-004'),
        (526, 15, 'PT',  'NP-FAC-015', 5, 'NP-FAC-PT-005');

    -- Verify every old identifier, department and active account linkage.
    SELECT COUNT(*) INTO v_matched
    FROM tmp_faculty_id_migration m
    JOIN verified_members v
      ON v.member_id = m.member_id AND v.role = 'faculty'
     AND v.institution_id = m.old_id
    JOIN departments d
      ON d.department_id = v.department_id
     AND d.department_code = m.department_code
    LEFT JOIN faculty f
      ON f.faculty_id = m.faculty_id
     AND f.user_id = v.user_id
     AND f.department_id = v.department_id
     AND f.employee_id = m.old_id
    WHERE (m.faculty_id IS NULL AND v.user_id IS NULL)
       OR (m.faculty_id IS NOT NULL AND f.faculty_id IS NOT NULL);

    IF v_matched <> 15 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Faculty IDs or account links changed. No ID changes committed.';
    END IF;

    -- Preserve primary keys, usernames, passwords, memberships, and all
    -- attendance, marks, feedback, subject-assignment and invitation records.
    UPDATE faculty f
    JOIN tmp_faculty_id_migration m ON m.faculty_id = f.faculty_id
    SET f.employee_id = m.new_id
    WHERE f.employee_id = m.old_id;

    IF ROW_COUNT() <> 14 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Expected 14 faculty ID updates. Migration rolled back.';
    END IF;

    UPDATE verified_members v
    JOIN tmp_faculty_id_migration m ON m.member_id = v.member_id
    SET v.institution_id = m.new_id
    WHERE v.role = 'faculty' AND v.institution_id = m.old_id;

    IF ROW_COUNT() <> 15 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Expected 15 membership ID updates. Migration rolled back.';
    END IF;

    -- Include reserved IDs even when a faculty member has not activated
    -- their account. New departments receive a counter of zero.
    INSERT INTO department_faculty_sequences (department_id, last_number)
    SELECT d.department_id, COALESCE(MAX(m.sequence_number), 0)
    FROM departments d
    LEFT JOIN tmp_faculty_id_migration m
      ON m.department_code = d.department_code
    GROUP BY d.department_id;

    -- Verify every linked ID before committing.
    SELECT COUNT(*) INTO v_matched
    FROM tmp_faculty_id_migration m
    JOIN verified_members v
      ON v.member_id = m.member_id AND v.role = 'faculty'
     AND v.institution_id = m.new_id
    JOIN departments d
      ON d.department_id = v.department_id
     AND d.department_code = m.department_code
    LEFT JOIN faculty f
      ON f.faculty_id = m.faculty_id
     AND f.user_id = v.user_id
     AND f.department_id = v.department_id
     AND f.employee_id = m.new_id
    WHERE (m.faculty_id IS NULL AND v.user_id IS NULL)
       OR (m.faculty_id IS NOT NULL AND f.faculty_id IS NOT NULL);

    IF v_matched <> 15 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Migrated faculty verification failed. Migration rolled back.';
    END IF;

    COMMIT;

    DROP TEMPORARY TABLE tmp_faculty_id_migration;

END$$

DELIMITER ;

CALL migrate_department_faculty_ids();
DROP PROCEDURE migrate_department_faculty_ids;

-- Verify both activated and pending faculty membership identifiers.
SELECT
    v.member_id,
    v.full_name,
    d.department_code,
    v.institution_id,
    f.employee_id,
    CASE WHEN v.user_id IS NULL THEN 'Not activated'
         ELSE 'Activated' END AS account_status
FROM verified_members v
JOIN departments d ON d.department_id = v.department_id
LEFT JOIN faculty f ON f.user_id = v.user_id
WHERE v.role = 'faculty'
ORDER BY d.department_code, v.institution_id;

-- Verify the next available ID in each department.
SELECT
    d.department_code,
    r.last_number,
    CONCAT('NP-FAC-', d.department_code, '-',
        LPAD(CAST(r.last_number + 1 AS CHAR),
             GREATEST(3, CHAR_LENGTH(CAST(r.last_number + 1 AS CHAR))),
             '0')) AS next_employee_id
FROM department_faculty_sequences r
JOIN departments d ON d.department_id = r.department_id
ORDER BY d.department_code;

SELECT
    (SELECT COUNT(*) FROM faculty
     WHERE employee_id REGEXP '^NP-FAC-[0-9]+$')
        AS legacy_faculty_ids,
    (SELECT COUNT(*) FROM verified_members
     WHERE role = 'faculty' AND institution_id REGEXP '^NP-FAC-[0-9]+$')
        AS legacy_membership_ids;
