--Owner: Ali Alp Gözüküçük

SELECT username, user_id, review_id, rating
FROM Users, Reviews
WHERE user_id = reviewee_id