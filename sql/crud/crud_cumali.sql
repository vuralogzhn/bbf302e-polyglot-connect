-- =====================================================================
-- PolyGlot Connect - CRUD operations in raw SQL
-- Owner: Cumali Sarı | Tables: Languages (FR-02), User_Languages (FR-03)
-- Works on the Faker-generated data: the 20 languages and every user's
-- languages already exist, so the demo uses Vietnamese ('vi'), a language
-- the generator never creates. User 1 is the demo user.
-- In Flask (routes/languages.py) the literal values are %(name)s parameters.
-- Run the whole file top to bottom; it can be run again (step 0 cleans up).
-- =====================================================================

-- 0. Clean-up so the file can be re-run
DELETE FROM User_Languages
WHERE language_id IN (SELECT language_id FROM Languages WHERE code = 'vi');
DELETE FROM Languages WHERE code = 'vi';

-- ------------------------------ LANGUAGES (admin) ---------------------

-- C: admin adds a supported language (name and code are UNIQUE)
INSERT INTO Languages (language_name, code)
VALUES ('Vietnamese', 'vi')
RETURNING language_id, language_name, code, is_active;

-- R: list active languages
SELECT language_id, language_name, code
FROM Languages
WHERE is_active = TRUE
ORDER BY language_name;

-- R: usage per language (LEFT JOIN, conditional counts)
SELECT l.language_name, l.code,
       COUNT(ul.user_lang_id)                                 AS total_users,
       COUNT(ul.user_lang_id) FILTER (WHERE ul.is_native)     AS native_speakers,
       COUNT(ul.user_lang_id) FILTER (WHERE NOT ul.is_native) AS learners
FROM Languages l
LEFT JOIN User_Languages ul ON ul.language_id = l.language_id
GROUP BY l.language_id
ORDER BY total_users DESC, l.language_name
LIMIT 10;

-- U: admin renames a language
UPDATE Languages
SET language_name = 'Vietnamese (Tieng Viet)'
WHERE code = 'vi'
RETURNING language_id, language_name, code, is_active;

-- ------------------------------ USER_LANGUAGES (user) -----------------

-- C: user 1 adds Vietnamese as a language to learn (level A2)
INSERT INTO User_Languages (user_id, language_id, proficiency_level, is_native)
VALUES (1, (SELECT language_id FROM Languages WHERE code = 'vi'), 'A2', FALSE)
RETURNING user_lang_id, user_id, language_id, proficiency_level, is_native;

-- R: user 1's languages with level (JOIN Languages), native first
SELECT l.language_name, l.code, ul.proficiency_level, ul.is_native
FROM User_Languages ul
JOIN Languages l ON l.language_id = ul.language_id
WHERE ul.user_id = 1
ORDER BY ul.is_native DESC, l.language_name;

-- U: user 1 improves the level (the WHERE on user_id protects other users' rows)
UPDATE User_Languages
SET proficiency_level = 'B1'
WHERE user_id = 1
  AND language_id = (SELECT language_id FROM Languages WHERE code = 'vi')
RETURNING user_lang_id, proficiency_level, is_native;

-- D: user 1 removes the language from the profile
DELETE FROM User_Languages
WHERE user_id = 1
  AND language_id = (SELECT language_id FROM Languages WHERE code = 'vi')
RETURNING user_lang_id;

-- ------------------------------ LANGUAGES: delete ---------------------

-- D: delete a language only if no user refers to it (otherwise deactivate it)
DELETE FROM Languages
WHERE code = 'vi'
  AND NOT EXISTS (SELECT 1 FROM User_Languages ul
                  WHERE ul.language_id = Languages.language_id)
RETURNING language_id;

-- ------------------- CONSTRAINT DEMO (each one must FAIL) --------------
-- Run one statement at a time (remove the leading "-- ").

-- UNIQUE (user_id, language_id): user 1 already has this language
-- INSERT INTO User_Languages (user_id, language_id, proficiency_level, is_native)
-- SELECT user_id, language_id, 'B1', FALSE FROM User_Languages WHERE user_id = 1 LIMIT 1;

-- CHECK: is_native = TRUE requires proficiency 'Native'
-- INSERT INTO User_Languages (user_id, language_id, proficiency_level, is_native)
-- VALUES (1, (SELECT language_id FROM Languages WHERE code = 'vi'), 'B1', TRUE);

-- CHECK: proficiency 'Native' requires is_native = TRUE
-- INSERT INTO User_Languages (user_id, language_id, proficiency_level, is_native)
-- VALUES (1, (SELECT language_id FROM Languages WHERE code = 'vi'), 'Native', FALSE);

-- CHECK: only A1..C2 and Native are valid levels
-- INSERT INTO User_Languages (user_id, language_id, proficiency_level, is_native)
-- VALUES (1, (SELECT language_id FROM Languages WHERE code = 'vi'), 'Expert', FALSE);

-- FOREIGN KEY: user 999999 does not exist
-- INSERT INTO User_Languages (user_id, language_id, proficiency_level, is_native)
-- VALUES (999999, (SELECT language_id FROM Languages WHERE code = 'en'), 'A1', FALSE);

-- UNIQUE: language code already exists
-- INSERT INTO Languages (language_name, code) VALUES ('Anglais', 'en');

-- ON DELETE RESTRICT: English is used by many users, so it cannot be deleted
-- DELETE FROM Languages WHERE code = 'en';
