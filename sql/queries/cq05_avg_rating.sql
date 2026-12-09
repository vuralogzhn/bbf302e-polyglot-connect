-- Owner : Ali Alp Gözüküçük
SELECT u.user_id, u.username, u.full_name,
       ROUND(AVG(r.rating), 2) AS avg_rating,
       COUNT(*)                AS review_count
FROM Reviews r
JOIN Users u ON u.user_id = r.reviewee_id
GROUP BY u.user_id, u.username, u.full_name
HAVING COUNT(*) >= 3
ORDER BY avg_rating DESC, review_count DESC, u.username
LIMIT 10;
