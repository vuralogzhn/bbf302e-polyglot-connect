-- CRUD: Languages and User_Languages (Cumali Sarı)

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
