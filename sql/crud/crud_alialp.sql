-- Owner: Ali Alp Gözüküçük
-- Reviews: CREATE
INSERT INTO Reviews (session_id, reviewer_id, reviewee_id, rating, comment, created_at) VALUES 
NSERT: (4, 276, 147, 3, 'Good practice, was nice knowing them.', '2026-10-10 09:28:00+00');
-- Reviews: READ
SELECT r.*, u.username AS reviewer FROM Reviews r JOIN Users u ON u.user_id = r.reviewer_id WHERE r.reviewee_id = 2;
-- Reviews: UPDATE (own review only)
UPDATE Reviews SET rating = 2, comment = 'They were inconsiderate.' WHERE review_id = 10 AND reviewer_id = 284;

-- Reports: CREATE
INSERT INTO Reports (reporter_id, reported_id, reason) VALUES 
(2, 5, 'Did not show up to the session several times.');
-- Reports: READ (own reports / admin all)
SELECT * FROM Reports WHERE reporter_id = 6;
-- Reports: UPDATE (admin)
UPDATE Reports SET status = 'Resolved' WHERE report_id = 2;