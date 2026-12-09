-- =====================================================================
-- CQ-03: Partner discovery (FR-04, FR-11, NFR-03)
-- Owner: Oğuzhan Vural
-- Finds partners for a user (here user 2) whose languages complement the
-- user's (their native = my target AND their target = my native) and whose
-- weekly availability overlaps with the user's.
-- Time zones: slots are stored in local time (Users.timezone). Every slot is
-- converted to a UTC range on one reference week (Mon 2026-01-05) before the
-- comparison, so 18:00 in Istanbul and 18:00 in New York do NOT overlap.
-- Partner slots are also compared one week earlier/later, so overlaps that
-- cross the Sunday -> Monday boundary after the conversion are found too.
-- Techniques: CTEs, self-joins (User_Languages x2, slots x2), IN subqueries,
-- range operators (&& overlap, * intersection), SUM + GROUP BY, NOT EXISTS,
-- ORDER BY, LIMIT. In Flask (routes/matching.py) 2 is the %(me)s parameter.
-- =====================================================================

WITH
lang_match AS (
    SELECT DISTINCT their_native.user_id AS partner_id
    FROM User_Languages their_native
    JOIN User_Languages their_target ON their_target.user_id = their_native.user_id
    WHERE their_native.is_native = TRUE
      AND their_target.is_native = FALSE
      AND their_native.language_id IN (SELECT language_id FROM User_Languages
                                       WHERE user_id = 2 AND is_native = FALSE)
      AND their_target.language_id IN (SELECT language_id FROM User_Languages
                                       WHERE user_id = 2 AND is_native = TRUE)
      AND their_native.user_id <> 2
      -- inactive languages are not offered (M2 feedback)
      AND EXISTS (SELECT 1 FROM Languages l WHERE l.language_id = their_native.language_id AND l.is_active)
      AND EXISTS (SELECT 1 FROM Languages l WHERE l.language_id = their_target.language_id AND l.is_active)
),
utc_slots AS (
    SELECT a.user_id,
           tstzrange(
               ((DATE '2026-01-05' + (a.day_of_week - 1)) + a.start_time) AT TIME ZONE u.timezone,
               ((DATE '2026-01-05' + (a.day_of_week - 1)) + a.end_time)   AT TIME ZONE u.timezone
           ) AS slot
    FROM Availabilities a
    JOIN Users u ON u.user_id = a.user_id
),
-- partner slots are also compared one week earlier / later, so an overlap that
-- crosses the Sunday -> Monday boundary after the UTC conversion is not lost
shifted AS (
    SELECT o.user_id,
           tstzrange(lower(o.slot) + w.shift, upper(o.slot) + w.shift) AS slot
    FROM utc_slots o
    CROSS JOIN (VALUES (INTERVAL '-7 days'), (INTERVAL '0 days'), (INTERVAL '7 days')) AS w(shift)
    WHERE o.user_id <> 2
),
overlap AS (
    SELECT other.user_id AS partner_id,
           SUM(EXTRACT(EPOCH FROM upper(mine.slot * other.slot)
                                - lower(mine.slot * other.slot)) / 60) AS overlap_minutes
    FROM utc_slots mine
    JOIN shifted other ON mine.slot && other.slot
    WHERE mine.user_id = 2
    GROUP BY other.user_id
)
SELECT u.user_id,
       u.username,
       u.full_name,
       u.timezone,
       o.overlap_minutes::INT AS overlap_minutes,
       ROUND(LEAST(100, 50 + o.overlap_minutes / 6.0), 2) AS compatibility_score
FROM lang_match l
JOIN overlap o ON o.partner_id = l.partner_id
JOIN Users  u ON u.user_id    = l.partner_id
WHERE u.is_active = TRUE
  AND NOT EXISTS (SELECT 1 FROM Partner_Matches pm
                  WHERE pm.user_id = 2
                    AND pm.partner_user_id = l.partner_id
                    AND pm.status = 'Dismissed')
ORDER BY compatibility_score DESC, u.username
LIMIT 10;
