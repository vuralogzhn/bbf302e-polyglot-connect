-- CQ-01: Admin Reporting Statistics (Owner: Ahmet Bozbuğa)
-- Related FRs: FR-09, FR-10
-- Tables: Reports, Users, Reviews

-- Part 1: Number of reports per status
SELECT
    s.status,
    COUNT(r.report_id) AS report_count
FROM (
    VALUES ('Open'), ('Under Review'), ('Resolved'), ('Dismissed')
) AS s(status)
LEFT JOIN Reports r ON r.status = s.status
GROUP BY s.status
ORDER BY report_count DESC, s.status ASC;

-- Part 2: Top 5 most reported users with their report count and average rating
SELECT
    u.user_id,
    u.username,
    u.full_name,
    u.is_active,
    COUNT(rep.report_id) AS report_count,
    COUNT(CASE WHEN rep.status IN ('Open', 'Under Review') THEN 1 END) AS unresolved_reports,
    rev_stats.avg_rating,
    COALESCE(rev_stats.review_count, 0) AS review_count
FROM Users u
JOIN Reports rep ON rep.reported_id = u.user_id
LEFT JOIN (
    SELECT
        reviewee_id,
        ROUND(AVG(rating)::NUMERIC, 2) AS avg_rating,
        COUNT(*) AS review_count
    FROM Reviews
    GROUP BY reviewee_id
) AS rev_stats ON rev_stats.reviewee_id = u.user_id
GROUP BY u.user_id, u.username, u.full_name, u.is_active, rev_stats.avg_rating, rev_stats.review_count
HAVING COUNT(rep.report_id) >= 1
ORDER BY report_count DESC, unresolved_reports DESC, u.username ASC
LIMIT 5;