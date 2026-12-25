-- MySQL dump 10.13  Distrib 8.0.45, for Win64 (x86_64)
--
-- Host: localhost    Database: smart_polytechnic
-- ------------------------------------------------------
-- Server version	8.0.45

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `academic_terms`
--

DROP TABLE IF EXISTS `academic_terms`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `academic_terms` (
  `term_id` int NOT NULL AUTO_INCREMENT,
  `academic_year` varchar(9) NOT NULL,
  `term_kind` enum('Odd','Even') NOT NULL,
  `is_demo` tinyint(1) NOT NULL DEFAULT '0',
  `is_current` tinyint(1) NOT NULL DEFAULT '0',
  `current_term_guard` tinyint GENERATED ALWAYS AS ((case when (`is_current` = 1) then 1 else NULL end)) STORED,
  `term_run` int unsigned NOT NULL DEFAULT '1',
  PRIMARY KEY (`term_id`),
  UNIQUE KEY `uq_academic_term` (`academic_year`,`term_kind`,`is_demo`,`term_run`),
  UNIQUE KEY `uq_single_current_term` (`current_term_guard`),
  CONSTRAINT `chk_current_term_flag` CHECK ((`is_current` in (0,1)))
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `admission_applications`
--

DROP TABLE IF EXISTS `admission_applications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `admission_applications` (
  `application_id` int NOT NULL AUTO_INCREMENT,
  `application_reference` varchar(32) NOT NULL,
  `full_name` varchar(100) NOT NULL,
  `date_of_birth` date DEFAULT NULL,
  `email` varchar(254) NOT NULL,
  `phone` varchar(20) DEFAULT NULL,
  `address` text,
  `guardian_name` varchar(100) DEFAULT NULL,
  `department_id` int NOT NULL,
  `previous_institute` varchar(150) DEFAULT NULL,
  `class_10_percentage` decimal(5,2) DEFAULT NULL,
  `class_12_percentage` decimal(5,2) DEFAULT NULL,
  `email_verified_at` datetime DEFAULT NULL,
  `email_otp_digest` char(64) DEFAULT NULL,
  `email_otp_expires_at` datetime DEFAULT NULL,
  `email_otp_attempts` int unsigned DEFAULT '0',
  `email_otp_sent_at` datetime DEFAULT NULL,
  `application_status` enum('pending','approved','rejected','confirmed') NOT NULL DEFAULT 'pending',
  `demo_fee_amount` decimal(10,2) DEFAULT NULL,
  `payment_status` enum('unpaid','paid','reversed') NOT NULL DEFAULT 'unpaid',
  `payment_reference` varchar(100) DEFAULT NULL,
  `paid_at` datetime DEFAULT NULL,
  `admission_number` varchar(30) DEFAULT NULL,
  `member_id` int DEFAULT NULL,
  `reviewed_by` int DEFAULT NULL,
  `reviewed_at` datetime DEFAULT NULL,
  `remarks` text,
  `submitted_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `gender` varchar(30) DEFAULT NULL,
  `father_name` varchar(100) DEFAULT NULL,
  `mother_name` varchar(100) DEFAULT NULL,
  `nationality` varchar(100) DEFAULT NULL,
  `alternate_phone` varchar(16) DEFAULT NULL,
  `alternate_email` varchar(254) DEFAULT NULL,
  `permanent_address` varchar(500) DEFAULT NULL,
  `permanent_state` varchar(100) DEFAULT NULL,
  `permanent_district` varchar(100) DEFAULT NULL,
  `permanent_pin_code` char(6) DEFAULT NULL,
  `present_address` varchar(500) DEFAULT NULL,
  `present_state` varchar(100) DEFAULT NULL,
  `present_district` varchar(100) DEFAULT NULL,
  `present_pin_code` char(6) DEFAULT NULL,
  `same_address` tinyint(1) NOT NULL DEFAULT '0',
  `class_10_board` varchar(100) DEFAULT NULL,
  `class_10_passing_year` smallint unsigned DEFAULT NULL,
  `class_10_roll_number` varchar(50) DEFAULT NULL,
  `class_12_board` varchar(100) DEFAULT NULL,
  `class_12_passing_year` smallint unsigned DEFAULT NULL,
  `additional_qualification` varchar(300) DEFAULT NULL,
  `category` varchar(30) DEFAULT NULL,
  `pwd_status` varchar(30) DEFAULT NULL,
  `disability_type` varchar(100) DEFAULT NULL,
  `assistance_required` varchar(500) DEFAULT NULL,
  PRIMARY KEY (`application_id`),
  UNIQUE KEY `application_reference` (`application_reference`),
  UNIQUE KEY `payment_reference` (`payment_reference`),
  UNIQUE KEY `admission_number` (`admission_number`),
  UNIQUE KEY `member_id` (`member_id`),
  KEY `department_id` (`department_id`),
  KEY `reviewed_by` (`reviewed_by`),
  CONSTRAINT `admission_applications_ibfk_1` FOREIGN KEY (`department_id`) REFERENCES `departments` (`department_id`),
  CONSTRAINT `admission_applications_ibfk_2` FOREIGN KEY (`member_id`) REFERENCES `verified_members` (`member_id`) ON DELETE CASCADE,
  CONSTRAINT `admission_applications_ibfk_3` FOREIGN KEY (`reviewed_by`) REFERENCES `users` (`user_id`) ON DELETE SET NULL,
  CONSTRAINT `admission_applications_chk_1` CHECK ((`class_10_percentage` between 0 and 100)),
  CONSTRAINT `admission_applications_chk_2` CHECK ((`class_12_percentage` between 0 and 100)),
  CONSTRAINT `admission_applications_chk_3` CHECK ((`demo_fee_amount` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `admission_documents`
--

DROP TABLE IF EXISTS `admission_documents`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `admission_documents` (
  `document_id` int NOT NULL AUTO_INCREMENT,
  `application_id` int NOT NULL,
  `document_type` enum('class_10_marksheet','class_12_marksheet','photograph','other','signature','government_id','class_10_certificate','class_12_certificate','category_certificate','disability_certificate','additional_qualification','previous_diploma') NOT NULL,
  `file_name` varchar(255) NOT NULL,
  `mime_type` varchar(100) NOT NULL,
  `file_data` mediumblob NOT NULL,
  `uploaded_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`document_id`),
  KEY `application_id` (`application_id`),
  CONSTRAINT `admission_documents_ibfk_1` FOREIGN KEY (`application_id`) REFERENCES `admission_applications` (`application_id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=48 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `admission_email_verifications`
--

DROP TABLE IF EXISTS `admission_email_verifications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `admission_email_verifications` (
  `email` varchar(254) NOT NULL,
  `challenge` char(64) DEFAULT NULL,
  `otp_digest` char(64) DEFAULT NULL,
  `expires_at` datetime DEFAULT NULL,
  `sent_at` datetime DEFAULT NULL,
  `attempts` int unsigned NOT NULL DEFAULT '0',
  `verified_at` datetime DEFAULT NULL,
  `consumed_at` datetime DEFAULT NULL,
  PRIMARY KEY (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `annual_enrollments`
--

DROP TABLE IF EXISTS `annual_enrollments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `annual_enrollments` (
  `enrollment_id` int NOT NULL AUTO_INCREMENT,
  `member_id` int NOT NULL,
  `study_year` int NOT NULL,
  `fee_amount` decimal(10,2) NOT NULL,
  `payment_status` enum('unpaid','paid') NOT NULL DEFAULT 'unpaid',
  `payment_reference` varchar(100) DEFAULT NULL,
  `paid_at` datetime DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`enrollment_id`),
  UNIQUE KEY `member_id` (`member_id`,`study_year`),
  UNIQUE KEY `payment_reference` (`payment_reference`),
  CONSTRAINT `annual_enrollments_ibfk_1` FOREIGN KEY (`member_id`) REFERENCES `verified_members` (`member_id`) ON DELETE CASCADE,
  CONSTRAINT `annual_enrollments_chk_1` CHECK ((`study_year` between 1 and 3)),
  CONSTRAINT `annual_enrollments_chk_2` CHECK ((`fee_amount` > 0))
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `attendance`
--

DROP TABLE IF EXISTS `attendance`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance` (
  `attendance_id` int NOT NULL AUTO_INCREMENT,
  `student_id` int NOT NULL,
  `subject_id` int NOT NULL,
  `attendance_date` date NOT NULL,
  `status` enum('Present','Absent') NOT NULL,
  `term_id` int NOT NULL,
  `session_id` int NOT NULL,
  PRIMARY KEY (`attendance_id`),
  UNIQUE KEY `uq_attendance_student_session` (`student_id`,`session_id`),
  KEY `subject_id` (`subject_id`),
  KEY `ix_attendance_enrollment` (`student_id`,`subject_id`,`term_id`),
  KEY `ix_attendance_session_ref` (`session_id`,`subject_id`,`term_id`,`attendance_date`),
  CONSTRAINT `attendance_ibfk_1` FOREIGN KEY (`student_id`) REFERENCES `students` (`student_id`),
  CONSTRAINT `attendance_ibfk_2` FOREIGN KEY (`subject_id`) REFERENCES `subjects` (`subject_id`),
  CONSTRAINT `fk_attendance_enrollment` FOREIGN KEY (`student_id`, `subject_id`, `term_id`) REFERENCES `student_subjects` (`student_id`, `subject_id`, `term_id`),
  CONSTRAINT `fk_attendance_session` FOREIGN KEY (`session_id`, `subject_id`, `term_id`, `attendance_date`) REFERENCES `class_sessions` (`session_id`, `subject_id`, `term_id`, `class_date`)
) ENGINE=InnoDB AUTO_INCREMENT=41647 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `class_sessions`
--

DROP TABLE IF EXISTS `class_sessions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `class_sessions` (
  `session_id` int NOT NULL AUTO_INCREMENT,
  `subject_id` int NOT NULL,
  `term_id` int NOT NULL,
  `faculty_id` int DEFAULT NULL,
  `class_date` date NOT NULL,
  `period_no` tinyint unsigned NOT NULL,
  `is_finalized` tinyint(1) NOT NULL DEFAULT '0',
  `is_demo` tinyint(1) NOT NULL DEFAULT '0',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`session_id`),
  UNIQUE KEY `uq_class_slot` (`subject_id`,`term_id`,`class_date`,`period_no`),
  UNIQUE KEY `uq_class_session_ref` (`session_id`,`subject_id`,`term_id`,`class_date`),
  KEY `ix_class_sessions_term` (`term_id`),
  KEY `ix_class_sessions_faculty` (`faculty_id`),
  CONSTRAINT `fk_class_faculty` FOREIGN KEY (`faculty_id`) REFERENCES `faculty` (`faculty_id`) ON DELETE SET NULL,
  CONSTRAINT `fk_class_subject` FOREIGN KEY (`subject_id`) REFERENCES `subjects` (`subject_id`),
  CONSTRAINT `fk_class_term` FOREIGN KEY (`term_id`) REFERENCES `academic_terms` (`term_id`),
  CONSTRAINT `chk_class_period` CHECK ((`period_no` between 1 and 12))
) ENGINE=InnoDB AUTO_INCREMENT=1414 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `department_faculty_sequences`
--

DROP TABLE IF EXISTS `department_faculty_sequences`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `department_faculty_sequences` (
  `department_id` int NOT NULL,
  `last_number` int unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`department_id`),
  CONSTRAINT `fk_faculty_sequence_department` FOREIGN KEY (`department_id`) REFERENCES `departments` (`department_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `department_roll_sequences`
--

DROP TABLE IF EXISTS `department_roll_sequences`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `department_roll_sequences` (
  `department_id` int NOT NULL,
  `last_number` int unsigned NOT NULL DEFAULT '0',
  PRIMARY KEY (`department_id`),
  CONSTRAINT `fk_roll_sequence_department` FOREIGN KEY (`department_id`) REFERENCES `departments` (`department_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `departments`
--

DROP TABLE IF EXISTS `departments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `departments` (
  `department_id` int NOT NULL AUTO_INCREMENT,
  `department_name` varchar(100) NOT NULL,
  `department_code` varchar(10) NOT NULL,
  `annual_demo_fee` decimal(10,2) DEFAULT NULL,
  PRIMARY KEY (`department_id`),
  UNIQUE KEY `department_code` (`department_code`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `email_otps`
--

DROP TABLE IF EXISTS `email_otps`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `email_otps` (
  `otp_id` int NOT NULL AUTO_INCREMENT,
  `user_id` int DEFAULT NULL,
  `request_id` int DEFAULT NULL,
  `email` varchar(254) NOT NULL,
  `purpose` enum('verify_email','activate_account','reset_password') NOT NULL,
  `otp_digest` char(64) NOT NULL,
  `expires_at` datetime NOT NULL,
  `attempts` int unsigned NOT NULL DEFAULT '0',
  `consumed_at` datetime DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`otp_id`),
  KEY `user_id` (`user_id`),
  KEY `request_id` (`request_id`),
  CONSTRAINT `email_otps_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`),
  CONSTRAINT `email_otps_ibfk_2` FOREIGN KEY (`request_id`) REFERENCES `registration_requests` (`request_id`),
  CONSTRAINT `email_otps_chk_1` CHECK (((`user_id` is null) <> (`request_id` is null))),
  CONSTRAINT `email_otps_chk_2` CHECK (((`purpose` <> _cp850'reset_password') or (`user_id` is not null)))
) ENGINE=InnoDB AUTO_INCREMENT=17 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `faculty`
--

DROP TABLE IF EXISTS `faculty`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `faculty` (
  `faculty_id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `full_name` varchar(100) NOT NULL,
  `department_id` int NOT NULL,
  `designation` varchar(100) DEFAULT NULL,
  `employee_id` varchar(30) NOT NULL,
  PRIMARY KEY (`faculty_id`),
  UNIQUE KEY `user_id` (`user_id`),
  UNIQUE KEY `uq_faculty_employee_id` (`employee_id`),
  KEY `department_id` (`department_id`),
  CONSTRAINT `faculty_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`),
  CONSTRAINT `faculty_ibfk_2` FOREIGN KEY (`department_id`) REFERENCES `departments` (`department_id`)
) ENGINE=InnoDB AUTO_INCREMENT=17 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `faculty_subject_allocations`
--

DROP TABLE IF EXISTS `faculty_subject_allocations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `faculty_subject_allocations` (
  `term_id` int NOT NULL,
  `subject_id` int NOT NULL,
  `faculty_id` int DEFAULT NULL,
  `assigned_by` int DEFAULT NULL,
  `assigned_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`term_id`,`subject_id`),
  KEY `ix_subject_allocation_faculty` (`faculty_id`,`term_id`),
  KEY `fk_subject_allocation_subject` (`subject_id`),
  KEY `fk_subject_allocation_admin` (`assigned_by`),
  CONSTRAINT `fk_subject_allocation_admin` FOREIGN KEY (`assigned_by`) REFERENCES `users` (`user_id`) ON DELETE SET NULL,
  CONSTRAINT `fk_subject_allocation_faculty` FOREIGN KEY (`faculty_id`) REFERENCES `faculty` (`faculty_id`) ON DELETE SET NULL,
  CONSTRAINT `fk_subject_allocation_subject` FOREIGN KEY (`subject_id`) REFERENCES `subjects` (`subject_id`),
  CONSTRAINT `fk_subject_allocation_term` FOREIGN KEY (`term_id`) REFERENCES `academic_terms` (`term_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `feedback`
--

DROP TABLE IF EXISTS `feedback`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `feedback` (
  `feedback_id` int NOT NULL AUTO_INCREMENT,
  `student_id` int NOT NULL,
  `subject_id` int NOT NULL,
  `comment` text NOT NULL,
  `sentiment` enum('Positive','Negative','Neutral') DEFAULT NULL,
  `submitted_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `term_id` int NOT NULL,
  `faculty_id` int DEFAULT NULL,
  `is_demo` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`feedback_id`),
  KEY `subject_id` (`subject_id`),
  KEY `ix_feedback_faculty` (`faculty_id`),
  KEY `idx_feedback_student_subject_term` (`student_id`,`subject_id`,`term_id`),
  CONSTRAINT `feedback_ibfk_1` FOREIGN KEY (`student_id`) REFERENCES `students` (`student_id`),
  CONSTRAINT `feedback_ibfk_2` FOREIGN KEY (`subject_id`) REFERENCES `subjects` (`subject_id`),
  CONSTRAINT `fk_feedback_enrollment` FOREIGN KEY (`student_id`, `subject_id`, `term_id`) REFERENCES `student_subjects` (`student_id`, `subject_id`, `term_id`),
  CONSTRAINT `fk_feedback_faculty` FOREIGN KEY (`faculty_id`) REFERENCES `faculty` (`faculty_id`) ON DELETE SET NULL
) ENGINE=InnoDB AUTO_INCREMENT=815 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `marks`
--

DROP TABLE IF EXISTS `marks`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `marks` (
  `mark_id` int NOT NULL AUTO_INCREMENT,
  `student_id` int NOT NULL,
  `subject_id` int NOT NULL,
  `G1` int DEFAULT NULL,
  `G2` int DEFAULT NULL,
  `final_marks` decimal(5,2) DEFAULT NULL,
  `term_id` int NOT NULL,
  `is_demo` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`mark_id`),
  UNIQUE KEY `uq_marks_student_subject_term` (`student_id`,`subject_id`,`term_id`),
  KEY `subject_id` (`subject_id`),
  CONSTRAINT `fk_marks_enrollment` FOREIGN KEY (`student_id`, `subject_id`, `term_id`) REFERENCES `student_subjects` (`student_id`, `subject_id`, `term_id`),
  CONSTRAINT `marks_ibfk_1` FOREIGN KEY (`student_id`) REFERENCES `students` (`student_id`),
  CONSTRAINT `marks_ibfk_2` FOREIGN KEY (`subject_id`) REFERENCES `subjects` (`subject_id`),
  CONSTRAINT `marks_chk_1` CHECK ((`G1` between 0 and 20)),
  CONSTRAINT `marks_chk_2` CHECK ((`G2` between 0 and 20)),
  CONSTRAINT `marks_chk_3` CHECK ((`final_marks` between 0 and 100))
) ENGINE=InnoDB AUTO_INCREMENT=5392 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `member_access_codes`
--

DROP TABLE IF EXISTS `member_access_codes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `member_access_codes` (
  `code_id` int NOT NULL AUTO_INCREMENT,
  `member_id` int NOT NULL,
  `code_digest` char(64) NOT NULL,
  `issued_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `expires_at` datetime NOT NULL,
  `used_at` datetime DEFAULT NULL,
  PRIMARY KEY (`code_id`),
  UNIQUE KEY `member_id` (`member_id`),
  UNIQUE KEY `code_digest` (`code_digest`),
  CONSTRAINT `member_access_codes_ibfk_1` FOREIGN KEY (`member_id`) REFERENCES `verified_members` (`member_id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `registration_requests`
--

DROP TABLE IF EXISTS `registration_requests`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `registration_requests` (
  `request_id` int NOT NULL AUTO_INCREMENT,
  `member_id` int NOT NULL,
  `requested_email` varchar(254) NOT NULL,
  `email_verified_at` datetime DEFAULT NULL,
  `status` enum('pending','approved','rejected','activated') NOT NULL DEFAULT 'pending',
  `approved_by` int DEFAULT NULL,
  `requested_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `decided_at` datetime DEFAULT NULL,
  PRIMARY KEY (`request_id`),
  UNIQUE KEY `uq_member_request` (`member_id`),
  KEY `approved_by` (`approved_by`),
  CONSTRAINT `registration_requests_ibfk_1` FOREIGN KEY (`member_id`) REFERENCES `verified_members` (`member_id`),
  CONSTRAINT `registration_requests_ibfk_2` FOREIGN KEY (`approved_by`) REFERENCES `users` (`user_id`)
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `student_subjects`
--

DROP TABLE IF EXISTS `student_subjects`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `student_subjects` (
  `student_id` int NOT NULL,
  `subject_id` int NOT NULL,
  `term_id` int NOT NULL,
  `enrolled_on` date NOT NULL,
  `withdrawn_on` date DEFAULT NULL,
  PRIMARY KEY (`student_id`,`subject_id`,`term_id`),
  KEY `ix_student_subjects_subject_term` (`subject_id`,`term_id`),
  KEY `ix_student_subjects_term` (`term_id`),
  CONSTRAINT `fk_ss_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`student_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_ss_subject` FOREIGN KEY (`subject_id`) REFERENCES `subjects` (`subject_id`),
  CONSTRAINT `fk_ss_term` FOREIGN KEY (`term_id`) REFERENCES `academic_terms` (`term_id`),
  CONSTRAINT `chk_ss_dates` CHECK (((`withdrawn_on` is null) or (`withdrawn_on` >= `enrolled_on`)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `students`
--

DROP TABLE IF EXISTS `students`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `students` (
  `student_id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `roll_number` varchar(30) NOT NULL,
  `full_name` varchar(100) NOT NULL,
  `department_id` int NOT NULL,
  `semester` int NOT NULL,
  `previous_failures` int DEFAULT NULL,
  `studytime` int DEFAULT NULL,
  `academic_status` enum('Active','On Hold','Completed','Demo Archive') NOT NULL DEFAULT 'Active',
  PRIMARY KEY (`student_id`),
  UNIQUE KEY `user_id` (`user_id`),
  UNIQUE KEY `roll_number` (`roll_number`),
  KEY `department_id` (`department_id`),
  KEY `ix_students_academic_cycle` (`academic_status`,`semester`,`department_id`),
  CONSTRAINT `students_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`),
  CONSTRAINT `students_ibfk_2` FOREIGN KEY (`department_id`) REFERENCES `departments` (`department_id`),
  CONSTRAINT `students_chk_1` CHECK ((`semester` between 1 and 6)),
  CONSTRAINT `students_chk_2` CHECK ((`previous_failures` between 0 and 3)),
  CONSTRAINT `students_chk_3` CHECK ((`studytime` between 1 and 4))
) ENGINE=InnoDB AUTO_INCREMENT=308 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `subjects`
--

DROP TABLE IF EXISTS `subjects`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `subjects` (
  `subject_id` int NOT NULL AUTO_INCREMENT,
  `subject_name` varchar(100) NOT NULL,
  `subject_code` varchar(30) NOT NULL,
  `department_id` int NOT NULL,
  `faculty_id` int DEFAULT NULL,
  `semester` int NOT NULL,
  `official_subject_code` varchar(30) DEFAULT NULL,
  `curriculum_scheme` varchar(20) NOT NULL DEFAULT 'DEMO',
  `course_type` varchar(25) NOT NULL DEFAULT 'unspecified',
  `elective_group` varchar(30) DEFAULT NULL,
  `elective_option` varchar(30) DEFAULT NULL,
  `elective_pick_count` tinyint unsigned DEFAULT NULL,
  PRIMARY KEY (`subject_id`),
  UNIQUE KEY `subject_code` (`subject_code`),
  KEY `department_id` (`department_id`),
  KEY `faculty_id` (`faculty_id`),
  CONSTRAINT `subjects_ibfk_1` FOREIGN KEY (`department_id`) REFERENCES `departments` (`department_id`),
  CONSTRAINT `subjects_ibfk_2` FOREIGN KEY (`faculty_id`) REFERENCES `faculty` (`faculty_id`),
  CONSTRAINT `subjects_chk_1` CHECK ((`semester` between 1 and 6))
) ENGINE=InnoDB AUTO_INCREMENT=227 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `user_id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(100) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `role` enum('admin','faculty','student') NOT NULL,
  `email` varchar(254) DEFAULT NULL,
  `email_verified` tinyint(1) NOT NULL DEFAULT '0',
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `session_version` int NOT NULL DEFAULT '0',
  `demo_email` varchar(254) DEFAULT NULL,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `username` (`username`),
  UNIQUE KEY `uq_users_email` (`email`),
  UNIQUE KEY `uq_users_demo_email` (`demo_email`)
) ENGINE=InnoDB AUTO_INCREMENT=325 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `verified_members`
--

DROP TABLE IF EXISTS `verified_members`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `verified_members` (
  `member_id` int NOT NULL AUTO_INCREMENT,
  `role` enum('faculty','student') NOT NULL,
  `institution_id` varchar(30) NOT NULL,
  `full_name` varchar(100) NOT NULL,
  `department_id` int NOT NULL,
  `semester` int DEFAULT NULL,
  `designation` varchar(100) DEFAULT NULL,
  `email` varchar(254) DEFAULT NULL,
  `user_id` int DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`member_id`),
  UNIQUE KEY `uq_member_identity` (`role`,`institution_id`),
  UNIQUE KEY `uq_member_user` (`user_id`),
  UNIQUE KEY `uq_member_email` (`email`),
  KEY `department_id` (`department_id`),
  CONSTRAINT `verified_members_ibfk_1` FOREIGN KEY (`department_id`) REFERENCES `departments` (`department_id`),
  CONSTRAINT `verified_members_ibfk_2` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`),
  CONSTRAINT `verified_members_chk_1` CHECK ((((`role` = _cp850'student') and (`semester` is not null) and (`semester` between 1 and 6)) or ((`role` = _cp850'faculty') and (`semester` is null))))
) ENGINE=InnoDB AUTO_INCREMENT=536 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-26  4:09:39
