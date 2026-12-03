
-- Owner: Tahir Bora Ayhan | Tables: Messages, Session_Notes (FR-06, FR-07)

CREATE TABLE Messages (
    message_id   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sender_id    INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    receiver_id  INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    content      TEXT NOT NULL CHECK (length(trim(content)) > 0),
    sent_at      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (sender_id <> receiver_id)
);

CREATE TABLE Session_Notes (
    note_id     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id  INTEGER NOT NULL REFERENCES Sessions(session_id) ON DELETE CASCADE,
    author_id   INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    content     TEXT NOT NULL CHECK (length(trim(content)) > 0),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMPTZ -- will make this auto update on content change via trigger function later on
    -- Rule "author must be a participant of the session" -> trigger / transaction check (planned)
);



CREATE INDEX idx_messages_pair
ON Messages(sender_id, receiver_id, sent_at);

CREATE INDEX idx_session_notes_session
ON Session_Notes(session_id);

CREATE INDEX idx_session_notes_author
ON Session_Notes(author_id);
