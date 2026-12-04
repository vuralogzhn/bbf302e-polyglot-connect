-- =====================================================================
-- PolyGlot Connect - CRUD operations in raw SQL
-- Owner: Tahir Bora Ayhan
-- Tables: Messages (FR-06), Session_Notes (FR-07)
-- Demo IDs: user 2 = Elif, user 4 = Lucia; session 2 is completed
-- and includes user 2 as a participant (per the shared sample data).
-- This script uses a unique marker so UPDATE and DELETE affect only
-- the test rows inserted by this script. It leaves seed data unchanged.
-- =====================================================================


-- ------------------------------- MESSAGES -----------------------------

-- C: Elif (user 2) sends Lucia (user 4) a direct message.
INSERT INTO Messages (sender_id, receiver_id, content)
VALUES (2, 4, '[TAHIR CRUD DEMO] Original test message')
RETURNING message_id, sender_id, receiver_id, content, sent_at;

-- R: Read the complete conversation in both directions, oldest first.
SELECT message_id, sender_id, receiver_id, content, sent_at
FROM Messages
WHERE (sender_id = 2 AND receiver_id = 4)
   OR (sender_id = 4 AND receiver_id = 2)
ORDER BY sent_at, message_id;

-- D: Remove the temporary test message so the seed conversation is
-- restored after the demo. User-facing message editing is not in the
-- initial project scope; UPDATE is demonstrated on Session_Notes below.
DELETE FROM Messages
WHERE sender_id = 2
  AND receiver_id = 4
  AND content = '[TAHIR CRUD DEMO] Original test message'
RETURNING message_id;

-- ---------------------------- SESSION_NOTES ---------------------------

-- C: Elif (user 2), a participant in completed session 2, writes a note.
INSERT INTO Session_Notes (session_id, author_id, content)
VALUES (2, 2, '[TAHIR CRUD DEMO] Original private session note')
RETURNING note_id, session_id, author_id, content, created_at, updated_at;

-- R: Read Elif's notes for session 2.
SELECT note_id, session_id, author_id, content, created_at, updated_at
FROM Session_Notes
WHERE session_id = 2
  AND author_id = 2
ORDER BY created_at DESC, note_id DESC;

-- U: Edit only the note inserted above and record its edit timestamp.
UPDATE Session_Notes
SET content = '[TAHIR CRUD DEMO] Updated private session note',
    updated_at = CURRENT_TIMESTAMP
WHERE note_id = (
    SELECT note_id
    FROM Session_Notes
    WHERE session_id = 2
      AND author_id = 2
      AND content = '[TAHIR CRUD DEMO] Original private session note'
    ORDER BY note_id DESC
    LIMIT 1
)
RETURNING note_id, session_id, author_id, content, created_at, updated_at;

-- D: Remove the temporary test note.
DELETE FROM Session_Notes
WHERE session_id = 2
  AND author_id = 2
  AND content = '[TAHIR CRUD DEMO] Updated private session note'
RETURNING note_id;
