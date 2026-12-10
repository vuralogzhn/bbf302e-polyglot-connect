-- =====================================================================
-- CQ-02: Find users by multiple languages (FR-03)
-- Owner: Cumali Sarı
-- Relational division: returns the active users for whom there is NO
-- wanted (language, native/learning) condition that they fail to satisfy,
-- i.e. users that have ALL wanted conditions.
--   Dividend : User_Languages(user_id, language_id, is_native)
--   Divisor  : wanted(language_id, is_native)
--   Pattern  : NOT EXISTS (wanted w WHERE NOT EXISTS (matching user row))
-- Example: native Spanish AND learning English.
-- Techniques: CTE, double NOT EXISTS (division), JOINs, GROUP BY, STRING_AGG.
-- In Flask (routes/languages.py) the VALUES list becomes two array
-- parameters: %(ids)s and %(flags)s.
-- =====================================================================
WITH wanted (language_id, is_native) AS (
    SELECT l.language_id, w.is_native
    FROM (VALUES ('es', TRUE), ('en', FALSE)) AS w(code, is_native)
    JOIN Languages l ON l.code = w.code
)
SELECT u.user_id,
       u.username,
       u.full_name,
       STRING_AGG(l.language_name || ' (' || ul.proficiency_level || ')', ', '
                  ORDER BY ul.is_native DESC, l.language_name) AS user_languages
FROM Users u
JOIN User_Languages ul ON ul.user_id = u.user_id
JOIN Languages l       ON l.language_id = ul.language_id
WHERE u.is_active = TRUE
  AND NOT EXISTS (                              -- no wanted condition ...
        SELECT 1
        FROM wanted w
        WHERE NOT EXISTS (                      -- ... that the user fails to have
              SELECT 1
              FROM User_Languages f
              WHERE f.user_id     = u.user_id
                AND f.language_id = w.language_id
                AND f.is_native   = w.is_native))
GROUP BY u.user_id, u.username, u.full_name
ORDER BY u.username;
