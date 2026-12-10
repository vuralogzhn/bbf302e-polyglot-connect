-- =====================================================================
-- PolyGlot Connect - CRUD operations in raw SQL
-- Owner: Oğuzhan Vural | Tables: Availabilities (FR-04), Partner_Matches (FR-11)
-- Demo: user_id = 2 is the logged-in user (Jennifer Dobes, Europe/Istanbul,
-- slots: Tue 17:00-18:00, Wed 18:30-19:30, Sat 10:30-11:30, Sun 14:00-15:30).
-- The same statements run in Flask with %(...)s parameters (routes/matching.py).
-- Every UPDATE / DELETE also filters on user_id, so a user can only
-- change his/her own rows.
-- =====================================================================

-- ------------------------------ AVAILABILITIES ------------------------

-- C: add a weekly slot: Thursday (4) 19:00-21:00
INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time)
VALUES (2, 4, '19:00', '21:00')
RETURNING availability_id, user_id, day_of_week, start_time, end_time;

-- R: list my slots ordered by day and time
SELECT availability_id, day_of_week, start_time, end_time
FROM Availabilities
WHERE user_id = 2
ORDER BY day_of_week, start_time;

-- U: move the Thursday slot to 19:30-21:30
UPDATE Availabilities
SET start_time = '19:30', end_time = '21:30'
WHERE user_id = 2 AND day_of_week = 4 AND start_time = '19:00'
RETURNING availability_id, day_of_week, start_time, end_time;

-- D: delete that slot
DELETE FROM Availabilities
WHERE user_id = 2 AND day_of_week = 4 AND start_time = '19:30'
RETURNING availability_id;

-- ------------------------------ PARTNER_MATCHES -----------------------

-- C: store a recommendation (user 2 -> user 5); an existing pair only gets the new score
INSERT INTO Partner_Matches (user_id, partner_user_id, compatibility_score)
VALUES (2, 5, 55.00)
ON CONFLICT (user_id, partner_user_id)
DO UPDATE SET compatibility_score = EXCLUDED.compatibility_score,
              updated_at = CURRENT_TIMESTAMP
RETURNING match_id, user_id, partner_user_id, compatibility_score, status;

-- R: my active recommendations with partner names (JOIN Users), best first
SELECT pm.match_id,
       u.username  AS partner_username,
       u.full_name AS partner_name,
       u.timezone  AS partner_timezone,
       pm.compatibility_score,
       pm.status
FROM Partner_Matches pm
JOIN Users u ON u.user_id = pm.partner_user_id
WHERE pm.user_id = 2
  AND pm.status NOT IN ('Dismissed', 'Expired')
ORDER BY pm.compatibility_score DESC;

-- U: save the recommendation (could also be 'Viewed' or 'Dismissed')
UPDATE Partner_Matches
SET status = 'Saved', updated_at = CURRENT_TIMESTAMP
WHERE user_id = 2 AND partner_user_id = 5
RETURNING match_id, partner_user_id, status;

-- D: remove the recommendation
DELETE FROM Partner_Matches
WHERE user_id = 2 AND partner_user_id = 5
RETURNING match_id;

-- ------------------- CONSTRAINT DEMO (each one must FAIL) --------------

-- EXCLUDE no_overlapping_slots: Wed 19:00-20:00 overlaps the existing Wed 18:30-19:30
INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time) VALUES (2, 3, '19:00', '20:00');
-- CHECK (start_time < end_time)
INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time) VALUES (2, 4, '20:00', '18:00');
-- CHECK (day_of_week BETWEEN 1 AND 7)
INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time) VALUES (2, 9, '10:00', '11:00');
-- FOREIGN KEY: user 999999 does not exist
INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time) VALUES (999999, 1, '10:00', '11:00');
-- CHECK (user_id <> partner_user_id)
INSERT INTO Partner_Matches (user_id, partner_user_id, compatibility_score) VALUES (2, 2, 50);
-- CHECK (compatibility_score BETWEEN 0 AND 100)
INSERT INTO Partner_Matches (user_id, partner_user_id, compatibility_score) VALUES (2, 4, 150);
-- CHECK (status IN (...))
INSERT INTO Partner_Matches (user_id, partner_user_id, compatibility_score, status) VALUES (2, 4, 50, 'Maybe');
