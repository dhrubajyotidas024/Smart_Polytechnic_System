-- Smart Polytechnic / Academic demonstration.
-- Run ONCE, after backing up the database.
-- Based on the existing admission tables created in the earlier setup.
-- No existing records are deleted. New fields are nullable for old applications.

USE smart_polytechnic;

ALTER TABLE admission_applications
    ADD COLUMN gender VARCHAR(30) NULL,
    ADD COLUMN father_name VARCHAR(100) NULL,
    ADD COLUMN mother_name VARCHAR(100) NULL,
    ADD COLUMN nationality VARCHAR(100) NULL,
    ADD COLUMN alternate_phone VARCHAR(16) NULL,
    ADD COLUMN alternate_email VARCHAR(254) NULL,
    ADD COLUMN permanent_address VARCHAR(500) NULL,
    ADD COLUMN permanent_state VARCHAR(100) NULL,
    ADD COLUMN permanent_district VARCHAR(100) NULL,
    ADD COLUMN permanent_pin_code CHAR(6) NULL,
    ADD COLUMN present_address VARCHAR(500) NULL,
    ADD COLUMN present_state VARCHAR(100) NULL,
    ADD COLUMN present_district VARCHAR(100) NULL,
    ADD COLUMN present_pin_code CHAR(6) NULL,
    ADD COLUMN same_address BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN class_10_board VARCHAR(100) NULL,
    ADD COLUMN class_10_passing_year SMALLINT UNSIGNED NULL,
    ADD COLUMN class_10_roll_number VARCHAR(50) NULL,
    ADD COLUMN class_12_board VARCHAR(100) NULL,
    ADD COLUMN class_12_passing_year SMALLINT UNSIGNED NULL,
    ADD COLUMN additional_qualification VARCHAR(300) NULL,
    ADD COLUMN category VARCHAR(30) NULL,
    ADD COLUMN pwd_status VARCHAR(30) NULL,
    ADD COLUMN disability_type VARCHAR(100) NULL,
    ADD COLUMN assistance_required VARCHAR(500) NULL,
    MODIFY COLUMN payment_status ENUM('unpaid','paid','reversed')
        NOT NULL DEFAULT 'unpaid';

-- Keep all original document types and add the newly required types.
ALTER TABLE admission_documents
    MODIFY COLUMN document_type ENUM(
        'class_10_marksheet',
        'class_12_marksheet',
        'photograph',
        'other',
        'signature',
        'government_id',
        'class_10_certificate',
        'class_12_certificate',
        'category_certificate',
        'disability_certificate',
        'additional_qualification',
        'previous_diploma'
    ) NOT NULL;

-- Temporary, single-use email verification before application submission.
-- Only a keyed OTP digest is stored, never the plaintext OTP.
CREATE TABLE admission_email_verifications (
    email VARCHAR(254) NOT NULL PRIMARY KEY,
    challenge CHAR(64) NULL,
    otp_digest CHAR(64) NULL,
    expires_at DATETIME NULL,
    sent_at DATETIME NULL,
    attempts INT UNSIGNED NOT NULL DEFAULT 0,
    verified_at DATETIME NULL,
    consumed_at DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Verify the new structure after running the migration.
SHOW COLUMNS FROM admission_applications;
SHOW COLUMNS FROM admission_documents;
SHOW CREATE TABLE admission_email_verifications;
