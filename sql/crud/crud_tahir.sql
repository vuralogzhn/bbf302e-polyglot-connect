WITH eligible_pair AS (
    SELECT s.sender_id, s.receiver_id
    FROM Sessions AS s
    JOIN Users AS sender_user
      ON sender_user.user_id = s.sender_id
     AND sender_user.is_active = TRUE
    JOIN Users AS receiver_user
      ON receiver_user.user_id = s.receiver_id
     AND receiver_user.is_active = TRUE
    WHERE s.status IN ('Accepted', 'Completed')
      AND s.sender_id <> s.receiver_id
    ORDER BY s.session_id
    LIMIT 1
)
INSERT INTO Messages (sender_id, receiver_id, content)
SELECT ep.sender_id,
       ep.receiver_id,
       '[Tahir CRUD demo] Hello! This is a test message.'
FROM eligible_pair AS ep
WHERE EXISTS (
    SELECT 1
    FROM Sessions AS allowed_session
    WHERE allowed_session.status IN ('Accepted', 'Completed')
      AND (
          (allowed_session.sender_id = ep.sender_id
           AND allowed_session.receiver_id = ep.receiver_id)
          OR
          (allowed_session.sender_id = ep.receiver_id
           AND allowed_session.receiver_id = ep.sender_id)
      )
)
RETURNING message_id, sender_id, receiver_id, content, sent_at;

WITH eligible_pair AS (
    SELECT s.sender_id, s.receiver_id
    FROM Sessions AS s
    JOIN Users AS sender_user
      ON sender_user.user_id = s.sender_id
     AND sender_user.is_active = TRUE
    JOIN Users AS receiver_user
      ON receiver_user.user_id = s.receiver_id
     AND receiver_user.is_active = TRUE
    WHERE s.status IN ('Accepted', 'Completed')
      AND s.sender_id <> s.receiver_id
    ORDER BY s.session_id
    LIMIT 1
)
SELECT m.message_id,
       m.sender_id,
       sender.full_name AS sender_name,
       m.receiver_id,
       receiver.full_name AS receiver_name,
       CASE
           WHEN m.deleted_at IS NOT NULL
               THEN 'This message was deleted by the user.'
           ELSE m.content
       END AS content,
       (m.deleted_at IS NOT NULL) AS is_deleted,
       m.deleted_at,
       m.sent_at
FROM Messages AS m
JOIN eligible_pair AS ep
  ON (m.sender_id = ep.sender_id AND m.receiver_id = ep.receiver_id)
  OR (m.sender_id = ep.receiver_id AND m.receiver_id = ep.sender_id)
JOIN Users AS sender
  ON sender.user_id = m.sender_id
JOIN Users AS receiver
  ON receiver.user_id = m.receiver_id
ORDER BY m.sent_at ASC, m.message_id ASC;



-- Soft-delete the latest Tahir CRUD demo message.
-- The row remains in the conversation history; the original text is cleared.
WITH demo_message AS (
    SELECT m.message_id, m.sender_id, m.receiver_id
    FROM Messages AS m
    WHERE m.content LIKE '[Tahir CRUD demo]%'
      AND m.deleted_at IS NULL
    ORDER BY m.message_id DESC
    LIMIT 1
)
UPDATE Messages AS m
SET content = NULL,
    deleted_at = CURRENT_TIMESTAMP
FROM demo_message AS dm
WHERE m.message_id = dm.message_id
  AND m.sender_id = dm.sender_id
  AND m.receiver_id = dm.receiver_id
  AND m.deleted_at IS NULL
RETURNING m.message_id, m.sender_id, m.receiver_id,
          m.content, m.deleted_at, m.sent_at;

WITH eligible_session AS (
    SELECT s.session_id,
           s.sender_id AS demo_author_id
    FROM Sessions AS s
    JOIN Users AS sender_user
      ON sender_user.user_id = s.sender_id
     AND sender_user.is_active = TRUE
    JOIN Users AS receiver_user
      ON receiver_user.user_id = s.receiver_id
     AND receiver_user.is_active = TRUE
    WHERE s.scheduled_start <= CURRENT_TIMESTAMP
      AND s.sender_id <> s.receiver_id
    ORDER BY s.scheduled_start DESC, s.session_id DESC
    LIMIT 1
)
INSERT INTO Session_Notes (session_id, author_id, content)
SELECT es.session_id,
       es.demo_author_id,
       '[Tahir CRUD demo] Session note created for CRUD testing.'
FROM eligible_session AS es
WHERE EXISTS (
    SELECT 1
    FROM Sessions AS s
    WHERE s.session_id = es.session_id
      AND es.demo_author_id IN (s.sender_id, s.receiver_id)
)
RETURNING note_id, session_id, author_id, content, created_at, updated_at;

WITH demo_author AS (
    SELECT s.sender_id AS user_id
    FROM Sessions AS s
    JOIN Users AS sender_user
      ON sender_user.user_id = s.sender_id
     AND sender_user.is_active = TRUE
    JOIN Users AS receiver_user
      ON receiver_user.user_id = s.receiver_id
     AND receiver_user.is_active = TRUE
    WHERE s.scheduled_start <= CURRENT_TIMESTAMP
      AND s.sender_id <> s.receiver_id
    ORDER BY s.scheduled_start DESC, s.session_id DESC
    LIMIT 1
)
SELECT n.note_id,
       n.session_id,
       n.author_id,
       n.content,
       n.created_at,
       n.updated_at
FROM Session_Notes AS n
JOIN demo_author AS da
  ON da.user_id = n.author_id
ORDER BY n.created_at DESC, n.note_id DESC;

WITH demo_author AS (
    SELECT s.sender_id AS user_id
    FROM Sessions AS s
    JOIN Users AS sender_user
      ON sender_user.user_id = s.sender_id
     AND sender_user.is_active = TRUE
    JOIN Users AS receiver_user
      ON receiver_user.user_id = s.receiver_id
     AND receiver_user.is_active = TRUE
    WHERE s.scheduled_start <= CURRENT_TIMESTAMP
      AND s.sender_id <> s.receiver_id
    ORDER BY s.scheduled_start DESC, s.session_id DESC
    LIMIT 1
),
demo_note AS (
    SELECT n.note_id, n.author_id
    FROM Session_Notes AS n
    JOIN demo_author AS da
      ON da.user_id = n.author_id
    WHERE n.content LIKE '[Tahir CRUD demo]%'
    ORDER BY n.note_id DESC
    LIMIT 1
)
UPDATE Session_Notes AS n
SET content = '[Tahir CRUD demo] Updated note text for CRUD testing.'
FROM demo_note AS dn
WHERE n.note_id = dn.note_id
  AND n.author_id = dn.author_id
RETURNING n.note_id, n.session_id, n.author_id,
          n.content, n.created_at, n.updated_at;

WITH demo_author AS (
    SELECT s.sender_id AS user_id
    FROM Sessions AS s
    JOIN Users AS sender_user
      ON sender_user.user_id = s.sender_id
     AND sender_user.is_active = TRUE
    JOIN Users AS receiver_user
      ON receiver_user.user_id = s.receiver_id
     AND receiver_user.is_active = TRUE
    WHERE s.scheduled_start <= CURRENT_TIMESTAMP
      AND s.sender_id <> s.receiver_id
    ORDER BY s.scheduled_start DESC, s.session_id DESC
    LIMIT 1
),
demo_note AS (
    SELECT n.note_id, n.author_id
    FROM Session_Notes AS n
    JOIN demo_author AS da
      ON da.user_id = n.author_id
    WHERE n.content LIKE '[Tahir CRUD demo]%'
    ORDER BY n.note_id DESC
    LIMIT 1
)
DELETE FROM Session_Notes AS n
USING demo_note AS dn
WHERE n.note_id = dn.note_id
  AND n.author_id = dn.author_id
RETURNING n.note_id, n.session_id, n.author_id, n.content;
