-- =====================================================================
-- CQ-03: Partner discovery (FR-04, FR-11, NFR-03)
-- Owner: Oğuzhan Vural
-- Finds partners for user 2 whose languages complement user 2's
-- (their native = my target AND their target = my native) and whose
-- weekly availability overlaps with user 2's. Ranked by overlap.
-- Techniques: CTEs, self-joins (User_Languages x2, Availabilities x2),
-- subqueries (IN), NOT EXISTS, SUM + GROUP BY, ORDER BY, LIMIT.
-- In Flask: replace the literal 2 with a %(me)s parameter.
-- =====================================================================

WITH
-- 1) Partners whose languages complement mine
lang_match AS (
    SELECT DISTINCT their_native.user_id AS partner_id
    FROM User_Languages their_native
    JOIN User_Languages their_target
         ON their_target.user_id = their_native.user_id
    WHERE their_native.is_native = TRUE
      AND their_target.is_native = FALSE
      -- their native language is a language I am learning
      AND their_native.language_id IN (SELECT language_id FROM User_Languages
                                       WHERE user_id = 2 AND is_native = FALSE)
      -- their target language is one of my native languages
      AND their_target.language_id IN (SELECT language_id FROM User_Languages
                                       WHERE user_id = 2 AND is_native = TRUE)
      AND their_native.user_id <> 2
),
-- 2) Total weekly overlap (minutes) between my slots and each other user's slots
overlap AS (
    SELECT other.user_id AS partner_id,
           SUM(EXTRACT(EPOCH FROM (LEAST(mine.end_time, other.end_time)
                                 - GREATEST(mine.start_time, other.start_time))) / 60
              ) AS overlap_minutes
    FROM Availabilities mine
    JOIN Availabilities other
         ON  other.day_of_week = mine.day_of_week
         AND mine.start_time  < other.end_time      -- overlap test
         AND other.start_time < mine.end_time
    WHERE mine.user_id = 2
      AND other.user_id <> 2
    GROUP BY other.user_id
)
-- 3) Combine, score, filter and rank
SELECT u.user_id,
       u.username,
       u.full_name,
       o.overlap_minutes::INT AS overlap_minutes,
       -- 50 points for complementary languages + up to 50 for overlap (300+ min = full)
       ROUND(LEAST(100, 50 + o.overlap_minutes / 6.0), 2) AS compatibility_score
FROM lang_match l
JOIN overlap o ON o.partner_id = l.partner_id
JOIN Users  u ON u.user_id    = l.partner_id
WHERE u.is_active = TRUE
  AND NOT EXISTS (                       -- skip partners I already dismissed
        SELECT 1 FROM Partner_Matches pm
        WHERE pm.user_id = 2
          AND pm.partner_user_id = l.partner_id
          AND pm.status = 'Dismissed')
ORDER BY compatibility_score DESC, u.username
LIMIT 10;
