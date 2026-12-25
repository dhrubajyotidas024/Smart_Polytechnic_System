-- Smart Polytechnic: Gmail-style synthetic display email addresses.
-- Run ONCE in MySQL 8 after making a fresh backup.
-- These are fictional placeholders, NOT created Gmail accounts.
-- Only original synthetic students (student_id 1-300) and original faculty
-- (faculty_id 1-15) without actual or verified membership emails are targeted.
-- The real email and email_verified columns are not modified.
-- Do not use demo_email for SMTP, OTPs, account verification, or login.
-- DDL auto-commits; stop and investigate if any statement fails.

USE smart_polytechnic;

ALTER TABLE users
    ADD COLUMN demo_email VARCHAR(254) DEFAULT NULL,
    ADD UNIQUE KEY uq_users_demo_email (demo_email);

DROP TEMPORARY TABLE IF EXISTS tmp_demo_email_candidates;

CREATE TEMPORARY TABLE tmp_demo_email_candidates (
    user_id INT PRIMARY KEY,
    demo_email VARCHAR(254) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- Use the globally unique user_id, rather than department-specific IDs,
-- as a three-digit suffix. The confirmed original user IDs are below 1000.
INSERT INTO tmp_demo_email_candidates (user_id, demo_email)
SELECT
    candidate.user_id,
    CONCAT(
        LEFT(
            COALESCE(
                NULLIF(REGEXP_REPLACE(LOWER(candidate.full_name), '[^a-z0-9]', ''), ''),
                candidate.role
            ),
            50
        ),
        LPAD(CAST(candidate.user_id AS CHAR), 3, '0'),
        '@gmail.com'
    )
FROM (
    SELECT u.user_id, s.full_name, u.role
    FROM users u
    JOIN students s ON s.user_id = u.user_id
    LEFT JOIN verified_members v ON v.user_id = u.user_id
    WHERE u.role = 'student'
      AND s.student_id BETWEEN 1 AND 300
      AND (u.email IS NULL OR TRIM(u.email) = '')
      AND u.email_verified = FALSE
      AND (v.email IS NULL OR TRIM(v.email) = '')
      AND u.demo_email IS NULL

    UNION ALL

    SELECT u.user_id, f.full_name, u.role
    FROM users u
    JOIN faculty f ON f.user_id = u.user_id
    LEFT JOIN verified_members v ON v.user_id = u.user_id
    WHERE u.role = 'faculty'
      AND f.faculty_id BETWEEN 1 AND 15
      AND (u.email IS NULL OR TRIM(u.email) = '')
      AND u.email_verified = FALSE
      AND (v.email IS NULL OR TRIM(v.email) = '')
      AND u.demo_email IS NULL
) AS candidate
WHERE candidate.user_id BETWEEN 1 AND 999;

-- This transaction only populates the display-only column.
-- If an address already exists in real user or membership records, skip it.
START TRANSACTION;

UPDATE users u
JOIN tmp_demo_email_candidates c ON c.user_id = u.user_id
LEFT JOIN users actual_email ON actual_email.email = c.demo_email
LEFT JOIN verified_members actual_member ON actual_member.email = c.demo_email
SET u.demo_email = c.demo_email
WHERE u.demo_email IS NULL
  AND (u.email IS NULL OR TRIM(u.email) = '')
  AND u.email_verified = FALSE
  AND actual_email.user_id IS NULL
  AND actual_member.member_id IS NULL;

-- Preview total, real registered, verified, and demonstration email counts.
SELECT
    role,
    COUNT(*) AS total_users,
    SUM(CASE WHEN email IS NOT NULL AND TRIM(email) <> '' THEN 1 ELSE 0 END)
        AS registered_emails,
    SUM(CASE WHEN email_verified = TRUE THEN 1 ELSE 0 END)
        AS verified_real_emails,
    SUM(CASE WHEN demo_email IS NOT NULL THEN 1 ELSE 0 END)
        AS demo_emails
FROM users
GROUP BY role
ORDER BY role;

SELECT
    user_id,
    username,
    role,
    demo_email
FROM users
WHERE demo_email IS NOT NULL
ORDER BY role, user_id
LIMIT 15;

-- Expected from the confirmed screenshots: 300 student demo emails,
-- 14 faculty demo emails, zero admin demo emails; 3 real student emails
-- and 2 verified student emails preserved. If counts match and no errors
-- appeared, issue COMMIT. Otherwise issue ROLLBACK and investigate.
-- The new column and index remain after ROLLBACK.
