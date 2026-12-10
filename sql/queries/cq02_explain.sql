-- =====================================================================
-- NFR-03: query plans of CQ-02 on the generated data set (EXPLAIN ANALYZE)
-- Owner: Cumali Sarı. Run after: python scripts/init_db.py
-- Take a screenshot of each plan for the report.
-- =====================================================================

-- Refresh planner statistics after the bulk load
ANALYZE Users;
ANALYZE Languages;
ANALYZE User_Languages;

-- 1) Plan of CQ-02 (native Spanish AND learning English): relational division
EXPLAIN (ANALYZE, BUFFERS)
WITH wanted (language_id, is_native) AS (
    SELECT l.language_id, w.is_native
    FROM (VALUES ('es', TRUE), ('en', FALSE)) AS w(code, is_native)
    JOIN Languages l ON l.code = w.code
)
SELECT u.user_id, u.username, u.full_name,
       STRING_AGG(l.language_name || ' (' || ul.proficiency_level || ')', ', '
                  ORDER BY ul.is_native DESC, l.language_name) AS user_languages
FROM Users u
JOIN User_Languages ul ON ul.user_id = u.user_id
JOIN Languages l       ON l.language_id = ul.language_id
WHERE u.is_active = TRUE
  AND NOT EXISTS (
        SELECT 1
        FROM wanted w
        WHERE NOT EXISTS (
              SELECT 1
              FROM User_Languages f
              WHERE f.user_id     = u.user_id
                AND f.language_id = w.language_id
                AND f.is_native   = w.is_native))
GROUP BY u.user_id, u.username, u.full_name
ORDER BY u.username;

-- 2) The index idx_user_languages_language_native: speakers of one language.
--    With only ~1,500 rows PostgreSQL may prefer a sequential scan; to show that the
--    index can be used, switch sequential scans off for this session only.
SET enable_seqscan = off;
EXPLAIN (ANALYZE, BUFFERS)
SELECT COUNT(*)
FROM User_Languages
WHERE language_id = (SELECT language_id FROM Languages WHERE code = 'es')
  AND is_native = TRUE;
RESET enable_seqscan;
