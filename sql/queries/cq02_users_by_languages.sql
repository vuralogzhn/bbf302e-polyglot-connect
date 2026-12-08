-- =====================================================================
-- CQ-02: Find users by multiple languages (FR-03)
-- Owner: Cumali Sarı
-- Finds active users who match ALL given (language, native/learning)
-- conditions, e.g. native Spanish AND learning English.
-- Techniques: CTE, JOINs, subquery (IN), GROUP BY + HAVING COUNT(DISTINCT),
-- STRING_AGG, ORDER BY.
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
  AND u.user_id IN (
        SELECT f.user_id
        FROM User_Languages f
        JOIN wanted w ON w.language_id = f.language_id
                     AND w.is_native   = f.is_native
        GROUP BY f.user_id
        HAVING COUNT(DISTINCT f.language_id) = (SELECT COUNT(*) FROM wanted))
GROUP BY u.user_id, u.username, u.full_name
ORDER BY u.username;
