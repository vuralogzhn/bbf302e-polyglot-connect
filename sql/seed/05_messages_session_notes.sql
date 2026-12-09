-- Sample data: Messages and Session_Notes (Tahir Bora Ayhan)
-- User and session ids follow the sample data in 01_users_roles_sessions.sql

-- Conversations between users who share a session
INSERT INTO Messages (sender_id, receiver_id, content, sent_at) VALUES
    (2, 4, 'Hola Lucía! Would you like to practice together this week?', '2026-11-05 20:10+03'),
    (4, 2, 'Merhaba Elif! Yes, Tuesday evening works for me.', '2026-11-05 20:25+03'),
    (2, 4, 'Great, I will send a session request for 19:00.', '2026-11-05 20:31+03'),
    (4, 2, 'Perfect. Can we start with Spanish and switch to Turkish after 30 minutes?', '2026-11-05 20:40+03'),
    (2, 4, 'Thanks for the session today, your tips on Spanish verbs helped a lot!', '2026-11-10 20:15+03'),
    (4, 2, 'Gracias! Your Turkish pronunciation practice was very useful too.', '2026-11-10 20:22+03'),
    (2, 3, 'Hi Carlos, I saw we have overlapping evenings. Interested in an exchange?', '2026-12-01 18:05+03'),
    (3, 2, 'Sure! I need help with Turkish suffixes.', '2026-12-01 18:40+03'),
    (2, 3, 'I sent a request for next Tuesday 18:00.', '2026-12-02 09:12+03'),
    (7, 6, 'Hallo Hannah, I am preparing for a master''s in Germany. Can we practice?', '2026-11-11 19:00+03'),
    (6, 7, 'Of course! I would love to practice my Turkish in return.', '2026-11-11 19:30+03'),
    (7, 6, 'Thank you for the session, see you next week!', '2026-11-14 19:10+03'),
    (13, 19, 'Merhaba Mehmet, I can help you with Arabic if you help me with Turkish.', '2026-11-15 16:00+03'),
    (19, 13, 'That sounds great, shall we meet at the library on campus?', '2026-11-15 16:20+03'),
    (13, 19, 'Yes, Tuesday 17:00 at the library entrance.', '2026-11-15 16:25+03'),
    (9, 15, 'Hey Can, ready for our session on Saturday?', '2026-12-02 21:00+03'),
    (15, 9, 'Yes! I prepared some English idioms to ask you about.', '2026-12-02 21:15+03'),
    (17, 16, 'Bonjour Laura, merci for accepting my request.', '2026-11-18 12:00+03'),
    (16, 17, 'Gern geschehen! Let''s focus on German articles this time.', '2026-11-18 12:30+03'),
    (16, 17, 'Great session, see you next week.', '2026-11-20 21:05+03');

-- Private notes written by session participants after the session started
INSERT INTO Session_Notes (session_id, author_id, content, created_at, updated_at) VALUES
    (2, 2, 'Spanish: ser vs estar. Review irregular verbs tener and hacer.', '2026-11-10 20:05+03', NULL),
    (2, 4, 'Turkish vowel harmony: -ler / -lar. Practice possessive suffixes.', '2026-11-10 20:10+03', '2026-11-11 09:00+03'),
    (3, 7, 'German: der/die/das. Hannah suggested learning nouns with their articles.', '2026-11-14 19:05+03', NULL),
    (4, 19, 'Arabic alphabet: first 10 letters, connected forms.', '2026-11-18 18:05+03', NULL),
    (5, 17, 'German cases: Akkusativ after durch, für, gegen, ohne, um.', '2026-11-20 21:10+03', NULL),
    (7, 18, 'English: present perfect vs simple past. James recommended a podcast.', '2026-11-25 19:10+03', NULL),
    (7, 9, 'Spanish: subjunctive after ojalá and quiero que.', '2026-11-25 19:15+03', NULL),
    (8, 14, 'German: separable verbs (anrufen, aufstehen). Practice word order.', '2026-11-27 20:05+03', '2026-11-28 10:30+03');
