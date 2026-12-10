-- Owner : Ali Alp Gözüküçük
BEGIN;

-- 1) lock both participants (fixed order, prevents double-booking and deadlocks)
SELECT user_id FROM Users WHERE user_id IN (2, 4) ORDER BY user_id FOR UPDATE;

-- 2) overlapping Accepted sessions of either user (empty result = no conflict)
SELECT session_id, sender_id, receiver_id, scheduled_start, scheduled_end
FROM Sessions
WHERE status = 'Accepted'
  AND (sender_id IN (2, 4) OR receiver_id IN (2, 4))
  AND scheduled_start < '2026-12-14 11:00+03'
  AND scheduled_end   > '2026-12-14 10:00+03';

-- 3) participants with NO availability slot covering the time
--    (Users has no timezone column -> fixed zone Europe/Istanbul)
SELECT u.user_id, u.username
FROM Users u
WHERE u.user_id IN (2, 4)
  AND NOT EXISTS (
      SELECT 1 FROM Availabilities av
      WHERE av.user_id = u.user_id
        AND av.day_of_week = EXTRACT(ISODOW FROM ('2026-12-14 10:00+03'::timestamptz AT TIME ZONE 'Europe/Istanbul'))
        AND av.start_time <= ('2026-12-14 10:00+03'::timestamptz AT TIME ZONE 'Europe/Istanbul')::time
        AND av.end_time   >= ('2026-12-14 11:00+03'::timestamptz AT TIME ZONE 'Europe/Istanbul')::time);

ROLLBACK;