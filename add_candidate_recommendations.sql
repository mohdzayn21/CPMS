-- BEGINNER NOTE:
-- File: add_candidate_recommendations.sql
-- Purpose: SQL schema/data script used by the placement system.
-- How it works: Statements run in order; create/alter tables first, then insert/update data.

-- Add missing candidate_recommendations table
USE placement_system;

-- Candidate recommendations (for companies to view recommended candidates per job)
CREATE TABLE IF NOT EXISTS candidate_recommendations (
    recommendation_id INT AUTO_INCREMENT PRIMARY KEY,
    job_id INT NOT NULL,
    student_id INT NOT NULL,
    match_score DECIMAL(5,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (job_id) REFERENCES job_postings(job_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES student_profiles(profile_id) ON DELETE CASCADE
);