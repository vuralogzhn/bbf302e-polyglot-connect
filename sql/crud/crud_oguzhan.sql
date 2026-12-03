-- =====================================================================
-- PolyGlot Connect - CRUD operations in raw SQL
-- Owner: Oğuzhan Vural | Tables: Availabilities (FR-04), Partner_Matches (FR-11)
-- Demo: user_id = 2 is the logged-in user (elif_tr in the sample data).
-- In Flask the literal values become %s placeholders (parameterized SQL).
-- Every UPDATE / DELETE also filters on user_id, so a user can only
-- change his/her own rows.
-- =====================================================================

-- ------------------------------ AVAILABILITIES ------------------------

-- C: add a weekly slot: Wednesday (3) 19:00-21:00
INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time)
VALUES (2, 3, '19:00', '21:00')
RETURNING availability_id, user_id, day_of_week, start_time, end_time;

-- R: list my slots ordered by day and time
SELECT availability_id, day_of_week, start_time, end_time
FROM Availabilities
WHERE user_id = 2
ORDER BY day_of_week, start_time;

-- U: move the Wednesday slot to 19:30-21:30
UPDATE Availabilities
SET start_time = '19:30', end_time = '21:30'
WHERE user_id = 2 AND day_of_week = 3 AND start_time = '19:00'
RETURNING availability_id, day_of_week, start_time, end_time;

-- D: delete that slot
DELETE FROM Availabilities
WHERE user_id = 2 AND day_of_week = 3 AND start_time = '19:30'
RETURNING availability_id;

-- ------------------------------ PARTNER_MATCHES -----------------------

-- C: store a recommendation (user 2 -> user 11); duplicates are ignored
INSERT INTO Partner_Matches (user_id, partner_user_id, compatibility_score)
VALUES (2, 11, 55.00)
ON CONFLICT (user_id, partner_user_id) DO NOTHING
RETURNING match_id, user_id, partner_user_id, compatibility_score, status;

-- R: my recommendations with partner names (JOIN Users), best first,
--    dismissed ones hidden
SELECT pm.match_id,
       u.username  AS partner_username,
       u.full_name AS partner_name,
       pm.compatibility_score,
       pm.status
FROM Partner_Matches pm
JOIN Users u ON u.user_id = pm.partner_user_id
WHERE pm.user_id = 2
  AND pm.status <> 'Dismissed'
ORDER BY pm.compatibility_score DESC;

-- U: save the recommendation (could also be 'Viewed' or 'Dismissed')
UPDATE Partner_Matches
SET status = 'Saved'
WHERE user_id = 2 AND partner_user_id = 11
RETURNING match_id, partner_user_id, status;

-- D: remove the recommendation
DELETE FROM Partner_Matches
WHERE user_id = 2 AND partner_user_id = 11
RETURNING match_id;

-- ------------------- CONSTRAINT DEMO (each one must FAIL) --------------

-- CHECK (start_time < end_time)
INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time) VALUES (2, 3, '20:00', '18:00');
-- CHECK (day_of_week BETWEEN 1 AND 7)
INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time) VALUES (2, 9, '10:00', '11:00');
-- UNIQUE (user_id, day_of_week, start_time): user 2 already has Tuesday 18:00
INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time) VALUES (2, 2, '18:00', '19:00');
-- FOREIGN KEY: user 999999 does not exist
INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time) VALUES (999999, 1, '10:00', '11:00');
-- CHECK (user_id <> partner_user_id)
INSERT INTO Partner_Matches (user_id, partner_user_id, compatibility_score) VALUES (2, 2, 50);
-- CHECK (compatibility_score BETWEEN 0 AND 100)
INSERT INTO Partner_Matches (user_id, partner_user_id, compatibility_score) VALUES (2, 4, 150);
