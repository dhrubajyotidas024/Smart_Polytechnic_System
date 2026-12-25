-- STEP 1: run ONCE in the selected project database after backing it up.
-- This is additive only. Do not rename/delete any existing subject IDs.
-- Existing subjects remain DEMO. Existing attendance, marks, feedback, and faculty links remain intact.
ALTER TABLE subjects
    ADD COLUMN official_subject_code VARCHAR(30) NULL,
    ADD COLUMN curriculum_scheme VARCHAR(20) NOT NULL DEFAULT 'DEMO',
    ADD COLUMN course_type VARCHAR(25) NOT NULL DEFAULT 'unspecified',
    ADD COLUMN elective_group VARCHAR(30) NULL,
    ADD COLUMN elective_option VARCHAR(30) NULL,
    ADD COLUMN elective_pick_count TINYINT UNSIGNED NULL;

SHOW CREATE TABLE subjects;
SELECT curriculum_scheme, COUNT(*) AS subject_count
FROM subjects
GROUP BY curriculum_scheme;
