-- Owner: Ali Alp Gözüküçük
-- Reviews: CREATE
INSERT INTO Reviews (session_id, reviewer_id, reviewee_id, rating, comment, created_at) VALUES 
(8, 16, 14, 4, 'Good practice, Elena is improving fast.', '2026-11-27 21:15+03');
-- Reviews: READ
SELECT r.*, u.username AS reviewer FROM Reviews r JOIN Users u ON u.user_id = r.reviewer_id WHERE r.reviewee_id = 2;
-- Reviews: UPDATE (own review only)
UPDATE Reviews SET rating = 2, comment = 'Sophie was a bit condescending.' WHERE review_id = 8 AND reviewer_id = 10;

-- Reports: CREATE
INSERT INTO Reports (reporter_id, reported_id, reason) VALUES 
(2, 5, 'Did not show up to the session several times.');
-- Reports: READ (own reports / admin all)
SELECT * FROM Reports WHERE reporter_id = 6;
-- Reports: UPDATE (admin)
UPDATE Reports SET status = 'Resolved' WHERE report_id = 2;