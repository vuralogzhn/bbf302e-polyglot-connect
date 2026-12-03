-- Sample data: Reviews and Reports (Ali Alp Gözüküçük)
-- Reviews only for 'Completed' sessions (ids 2-8), written by a participant about the other participant

INSERT INTO Reviews (session_id, reviewer_id, reviewee_id, rating, comment, created_at) VALUES
    (2, 2, 4, 5, 'Very patient and well prepared, great Spanish practice.', '2026-11-10 21:00+03'),
    (2, 4, 2, 5, 'Elif explained Turkish grammar very clearly.', '2026-11-10 21:30+03'),
    (3, 7, 6, 4, 'Helpful session, would like more speaking time.', '2026-11-14 20:00+03'),
    (3, 6, 7, 5, 'Emre is a fun and motivated partner.', '2026-11-14 20:30+03'),
    (4, 13, 19, 5, 'Great in-person meeting, very friendly.', '2026-11-18 19:00+03'),
    (4, 19, 13, 4, 'Good introduction to Arabic letters.', '2026-11-18 19:20+03'),
    (5, 17, 16, 4, 'Clear explanations of German cases.', '2026-11-20 22:00+03'),
    (6, 20, 8, 5, 'Sophie corrected my French accent kindly.', '2026-11-22 12:00+03'),
    (6, 8, 20, 3, 'Nice session but started late.', '2026-11-22 12:30+03'),
    (7, 18, 9, 4, 'James gave useful tips for English listening.', '2026-11-25 20:00+03'),
    (7, 9, 18, 5, 'Sofía is an excellent Spanish partner.', '2026-11-25 20:10+03'),
    (8, 14, 16, 5, 'Laura is very knowledgeable about German grammar.', '2026-11-27 21:00+03'),
    

-- Moderation reports with mixed statuses
INSERT INTO Reports (reporter_id, reported_id, reason, status, created_at) VALUES
    (4, 11, 'Sends the same promotional message to many users (spam).', 'Open', '2026-11-29 10:00+03'),
    (6, 11, 'Inappropriate content in messages.', 'Under Review', '2026-11-30 14:20+03'),
    (20, 11, 'Spam links in chat.', 'Dismissed', '2026-12-01 09:45+03'),
    (8, 10, 'Rude behaviour during a session request.', 'Resolved', '2026-11-26 18:30+03'),
    
