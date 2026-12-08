-- 3. RAW SQL CRUD OPERASYONLARI
-- CREATE: Yeni dil değişim oturumu talebi oluşturma
INSERT INTO Sessions (sender_id, receiver_id, status, scheduled_start, scheduled_end, meeting_format)
VALUES (2, 3, 'Pending', '2026-12-05 18:00:00+03', '2026-12-05 19:00:00+03', 'Video')
RETURNING *;

-- READ: Kullanıcının oturumlarını partner isimleriyle listeleme
SELECT s.session_id,
       sender.full_name AS sender_name,
       receiver.full_name AS receiver_name,
       s.status,
       s.scheduled_start,
       s.scheduled_end,
       s.meeting_format
FROM Sessions s
JOIN Users sender ON s.sender_id = sender.user_id
JOIN Users receiver ON s.receiver_id = receiver.user_id
WHERE s.sender_id = 2 OR s.receiver_id = 2
ORDER BY s.scheduled_start;

-- UPDATE: Oturum talebini kabul etme
UPDATE Sessions
SET status = 'Accepted'
WHERE session_id = 1 AND receiver_id = 3
RETURNING *;

-- DELETE (Retention Policy): Geçmişi olan kullanıcıyı silmek yerine pasifleştirme
UPDATE Users
SET is_active = FALSE,
    full_name = 'Deleted User',
    bio = NULL
WHERE user_id = 3
RETURNING user_id, username, full_name, is_active;
