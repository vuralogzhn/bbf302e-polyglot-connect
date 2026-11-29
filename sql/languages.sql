-- Tables: Languages, User_Languages (FR-02, FR-03)

-- 1. Tables
CREATE TABLE IF NOT EXISTS Languages (
    language_id   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    language_name VARCHAR(50) NOT NULL UNIQUE,
    code          VARCHAR(10) NOT NULL UNIQUE,
    is_active     BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS User_Languages (
    user_lang_id      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id           INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    language_id       INTEGER NOT NULL REFERENCES Languages(language_id) ON DELETE RESTRICT,
    proficiency_level VARCHAR(10) NOT NULL
        CHECK (proficiency_level IN ('A1','A2','B1','B2','C1','C2','Native')),
    is_native         BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (user_id, language_id),
    CHECK ((is_native AND proficiency_level = 'Native')
        OR (NOT is_native AND proficiency_level <> 'Native'))
);

-- 2. Sample data
INSERT INTO Languages (language_name, code) VALUES
 ('English','en'),('Turkish','tr'),('Spanish','es'),('French','fr'),('German','de'),
 ('Italian','it'),('Portuguese','pt'),('Russian','ru'),('Arabic','ar'),('Chinese','zh')
ON CONFLICT (code) DO NOTHING;

-- 3. Check
SELECT * FROM Languages;

-- 4. CRUD (Languages)

-- Create
INSERT INTO Languages (language_name, code) VALUES ('Japanese','ja') RETURNING *;

-- Read
SELECT language_id, language_name, code FROM Languages ORDER BY language_name;

-- Update
UPDATE Languages SET is_active = FALSE WHERE code = 'ja' RETURNING *;

-- Delete
DELETE FROM Languages WHERE code = 'ja' RETURNING *;

-- 5. Sample data (User_Languages)
INSERT INTO User_Languages (user_id, language_id, proficiency_level, is_native) VALUES
 (1, (SELECT language_id FROM Languages WHERE code='tr'), 'Native', TRUE),
 (1, (SELECT language_id FROM Languages WHERE code='en'), 'B1', FALSE),
 (2, (SELECT language_id FROM Languages WHERE code='es'), 'Native', TRUE),
 (2, (SELECT language_id FROM Languages WHERE code='en'), 'A2', FALSE),
 (3, (SELECT language_id FROM Languages WHERE code='en'), 'Native', TRUE),
 (3, (SELECT language_id FROM Languages WHERE code='tr'), 'B2', FALSE)
ON CONFLICT (user_id, language_id) DO NOTHING;

-- 6. Check
SELECT * FROM User_Languages;

-- 7. CRUD (User_Languages)

-- Create
INSERT INTO User_Languages (user_id, language_id, proficiency_level, is_native)
VALUES (1, (SELECT language_id FROM Languages WHERE code='de'), 'A2', FALSE) RETURNING *;

-- Read
SELECT l.language_name, ul.proficiency_level, ul.is_native
FROM User_Languages ul
JOIN Languages l ON l.language_id = ul.language_id
WHERE ul.user_id = 1
ORDER BY ul.is_native DESC;

-- Update
UPDATE User_Languages SET proficiency_level = 'B1'
WHERE user_id = 1 AND language_id = (SELECT language_id FROM Languages WHERE code='de')
RETURNING *;

-- Delete
DELETE FROM User_Languages
WHERE user_id = 1 AND language_id = (SELECT language_id FROM Languages WHERE code='de')
RETURNING *;