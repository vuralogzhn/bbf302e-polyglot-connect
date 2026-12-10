-- RAW SQL CRUD OPERATIONS: Roles, Users, Sessions (Ahmet Bozbuğa)

-- 1. CREATE: Register a new user with IANA timezone
INSERT INTO Users (role_id, username, email, password_hash, full_name, bio, timezone)
SELECT role_id,
       'zeynep_ist',
       'zeynep@polyglot.example',
       'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694',
       'Zeynep Aydın',
       'Learning Spanish and French from Istanbul',
       'Europe/Istanbul'
FROM Roles
WHERE role_name = 'User'
RETURNING user_id, username, email, timezone, is_active;

-- 2. CREATE: Create a new language-exchange session request
INSERT INTO Sessions (sender_id, receiver_id, status, scheduled_start, scheduled_end, timezone, meeting_format)
VALUES (2, 3, 'Pending', '2026-12-20 18:00:00+03', '2026-12-20 19:00:00+03', 'Europe/Istanbul', 'Video')
RETURNING *;

-- 3. READ: List a user's sessions with partner names and timezone info
SELECT s.session_id,
       sender.user_id AS sender_id,
       CASE WHEN sender.is_active THEN sender.full_name ELSE 'Deleted User' END AS sender_name,
       receiver.user_id AS receiver_id,
       CASE WHEN receiver.is_active THEN receiver.full_name ELSE 'Deleted User' END AS receiver_name,
       s.status,
       s.scheduled_start,
       s.scheduled_end,
       s.timezone,
       s.meeting_format
FROM Sessions s
JOIN Users sender ON s.sender_id = sender.user_id
JOIN Users receiver ON s.receiver_id = receiver.user_id
WHERE s.sender_id = 2 OR s.receiver_id = 2
ORDER BY s.scheduled_start DESC;

-- 4. UPDATE: Accept the pending session request created above (only if not yet expired)
UPDATE Sessions
SET status = 'Accepted'
WHERE session_id = (
    SELECT session_id
    FROM Sessions
    WHERE sender_id = 2
      AND receiver_id = 3
      AND status = 'Pending'
    ORDER BY session_id DESC
    LIMIT 1
)
  AND receiver_id = 3
  AND status = 'Pending'
  AND scheduled_start > CURRENT_TIMESTAMP
RETURNING *;

-- 5. UPDATE (Periodic Expiry Job): Expire outdated Pending requests
UPDATE Sessions
SET status = 'Expired'
WHERE status = 'Pending'
  AND scheduled_start < CURRENT_TIMESTAMP
RETURNING session_id, sender_id, receiver_id, status, scheduled_start;

-- 6. DELETE (Retention Policy): Deactivate & anonymize users who have historical records
UPDATE Users
SET is_active = FALSE,
    full_name = 'Deleted User',
    username = 'deleted_user_' || user_id,
    email = 'deleted_' || user_id || '@anonymized.local',
    password_hash = 'ACCOUNT_DELETED',
    bio = NULL
WHERE user_id = 3
RETURNING user_id, username, email, full_name, is_active;