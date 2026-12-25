-- Smart Polytechnic academic structure upgrade.
-- RUN ONCE, after a fresh backup and only after confirming that attendance,
-- marks and feedback are empty (the old demo records have been removed).
-- MySQL DDL auto-commits. Stop on an error. Do not rerun blindly.
-- This file does not change students, users, departments, faculty, subjects,
-- annual_enrollments, admissions, passwords, or existing account workflows.

-- Keep academic teaching periods separate from annual fee/payment enrollment.
CREATE TABLE academic_terms (
    term_id INT NOT NULL AUTO_INCREMENT,
    academic_year VARCHAR(9) NOT NULL,
    term_kind ENUM('Odd', 'Even') NOT NULL,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    is_current BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (term_id),
    UNIQUE KEY uq_academic_term (academic_year, term_kind, is_demo)
) ENGINE=InnoDB;

-- Enroll a student in a specific subject for a specific academic term.
-- One student can retain historical enrollments across different terms.
CREATE TABLE student_subjects (
    student_id INT NOT NULL,
    subject_id INT NOT NULL,
    term_id INT NOT NULL,
    enrolled_on DATE NOT NULL,
    withdrawn_on DATE DEFAULT NULL,
    PRIMARY KEY (student_id, subject_id, term_id),
    KEY ix_student_subjects_subject_term (subject_id, term_id),
    KEY ix_student_subjects_term (term_id),
    CONSTRAINT fk_ss_student
        FOREIGN KEY (student_id) REFERENCES students(student_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_ss_subject
        FOREIGN KEY (subject_id) REFERENCES subjects(subject_id),
    CONSTRAINT fk_ss_term
        FOREIGN KEY (term_id) REFERENCES academic_terms(term_id),
    CONSTRAINT chk_ss_dates
        CHECK (withdrawn_on IS NULL OR withdrawn_on >= enrolled_on)
) ENGINE=InnoDB;

-- One actual class (or a clearly identified demo class) per subject/date/period.
-- Deleting a faculty account unassigns its historical session rather than
-- deleting attendance for other people. New sessions require an assigned faculty.
CREATE TABLE class_sessions (
    session_id INT NOT NULL AUTO_INCREMENT,
    subject_id INT NOT NULL,
    term_id INT NOT NULL,
    faculty_id INT DEFAULT NULL,
    class_date DATE NOT NULL,
    period_no TINYINT UNSIGNED NOT NULL,
    is_finalized BOOLEAN NOT NULL DEFAULT FALSE,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (session_id),
    UNIQUE KEY uq_class_slot (subject_id, term_id, class_date, period_no),
    UNIQUE KEY uq_class_session_ref (session_id, subject_id, term_id, class_date),
    KEY ix_class_sessions_term (term_id),
    KEY ix_class_sessions_faculty (faculty_id),
    CONSTRAINT fk_class_subject
        FOREIGN KEY (subject_id) REFERENCES subjects(subject_id),
    CONSTRAINT fk_class_term
        FOREIGN KEY (term_id) REFERENCES academic_terms(term_id),
    CONSTRAINT fk_class_faculty
        FOREIGN KEY (faculty_id) REFERENCES faculty(faculty_id)
        ON DELETE SET NULL,
    CONSTRAINT chk_class_period CHECK (period_no BETWEEN 1 AND 12)
) ENGINE=InnoDB;

-- Existing attendance is empty. Retain its original columns and FKs.
-- Add term and session; the multi-column FKs enforce matching subject,
-- term, date and enrollment.
ALTER TABLE attendance
    ADD COLUMN term_id INT NOT NULL,
    ADD COLUMN session_id INT NOT NULL,
    ADD UNIQUE KEY uq_attendance_student_session (student_id, session_id),
    ADD KEY ix_attendance_enrollment (student_id, subject_id, term_id),
    ADD KEY ix_attendance_session_ref (session_id, subject_id, term_id, attendance_date),
    ADD CONSTRAINT fk_attendance_enrollment
        FOREIGN KEY (student_id, subject_id, term_id)
        REFERENCES student_subjects(student_id, subject_id, term_id),
    ADD CONSTRAINT fk_attendance_session
        FOREIGN KEY (session_id, subject_id, term_id, attendance_date)
        REFERENCES class_sessions(session_id, subject_id, term_id, class_date);

-- Old uniqueness allowed only one class per student/subject/date.
-- New uniqueness prevents duplicate marks in a session, while allowing
-- separate class periods on the same day. The replacement indexes are in place.
ALTER TABLE attendance DROP INDEX student_id;

-- Keep original G1, G2 and final_marks fields for the demonstration model.
-- These are normalized project marks, not a complete official grading schema.
ALTER TABLE marks
    ADD COLUMN term_id INT NOT NULL,
    ADD COLUMN is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    ADD UNIQUE KEY uq_marks_student_subject_term (student_id, subject_id, term_id),
    ADD CONSTRAINT fk_marks_enrollment
        FOREIGN KEY (student_id, subject_id, term_id)
        REFERENCES student_subjects(student_id, subject_id, term_id);

ALTER TABLE marks DROP INDEX student_id;

-- Each student can provide feedback for an enrolled subject in a term.
-- Store the faculty at the time of submission so later reassignment will
-- not silently attribute historical feedback to a different teacher.
ALTER TABLE feedback
    ADD COLUMN term_id INT NOT NULL,
    ADD COLUMN faculty_id INT DEFAULT NULL,
    ADD COLUMN is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    ADD UNIQUE KEY uq_feedback_student_subject_term (student_id, subject_id, term_id),
    ADD KEY ix_feedback_faculty (faculty_id),
    ADD CONSTRAINT fk_feedback_enrollment
        FOREIGN KEY (student_id, subject_id, term_id)
        REFERENCES student_subjects(student_id, subject_id, term_id),
    ADD CONSTRAINT fk_feedback_faculty
        FOREIGN KEY (faculty_id) REFERENCES faculty(faculty_id)
        ON DELETE SET NULL;

-- Academic prototype only: the demo contains students in all six semesters,
-- so the even and odd demo terms are available simultaneously. These are
-- not assertions about the institute's actual academic calendar.
INSERT INTO academic_terms (academic_year, term_kind, is_demo, is_current)
VALUES ('2026-27', 'Odd', TRUE, TRUE),
       ('2026-27', 'Even', TRUE, TRUE);

-- Verify the new tables and confirm all original records remain intact.
SELECT * FROM academic_terms ORDER BY term_id;

SELECT
    (SELECT COUNT(*) FROM students) AS students,
    (SELECT COUNT(*) FROM faculty) AS faculty,
    (SELECT COUNT(*) FROM subjects) AS subjects,
    (SELECT COUNT(*) FROM student_subjects) AS enrolled_subjects,
    (SELECT COUNT(*) FROM class_sessions) AS class_sessions,
    (SELECT COUNT(*) FROM attendance) AS attendance,
    (SELECT COUNT(*) FROM marks) AS marks,
    (SELECT COUNT(*) FROM feedback) AS feedback;
