-- BEGINNER NOTE:
-- File: update_admin.sql
-- Purpose: SQL schema/data script used by the placement system.
-- How it works: Statements run in order; create/alter tables first, then insert/update data.

USE placement_system;
UPDATE users SET password_hash='scrypt:32768:8:1$DkrnElHtMCM23pjz$2a175aab4ac86af8a400a398fd491c5b8ae17d955bed7898b52a44ccba39f453bb2e58649b988690d9281ae8969fcdd5adb418b40a68610e59955aac8ed00056' WHERE email='admin@placement.com';