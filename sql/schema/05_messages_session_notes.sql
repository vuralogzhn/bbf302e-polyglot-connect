CREATE TABLE Messages (
    message_id  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sender_id   INTEGER NOT NULL
                REFERENCES Users(user_id) ON DELETE RESTRICT,
    receiver_id INTEGER NOT NULL
                REFERENCES Users(user_id) ON DELETE RESTRICT,
    content     TEXT,
    deleted_at  TIMESTAMPTZ,
    sent_at     TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_messages_different_users
        CHECK (sender_id <> receiver_id),
    CONSTRAINT chk_messages_content_deletion_state
        CHECK (
            (deleted_at IS NULL
             AND content IS NOT NULL
             AND length(trim(content)) > 0)
            OR
            (deleted_at IS NOT NULL AND content IS NULL)
        )
);

CREATE INDEX idx_messages_sender_receiver_sent
    ON Messages (sender_id, receiver_id, sent_at, message_id);

CREATE INDEX idx_messages_receiver_sender_sent
    ON Messages (receiver_id, sender_id, sent_at, message_id);

CREATE TABLE Conversation_Archives (
    user_id     INTEGER NOT NULL
                REFERENCES Users(user_id) ON DELETE CASCADE,
    partner_id  INTEGER NOT NULL
                REFERENCES Users(user_id) ON DELETE CASCADE,
    archived_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_conversation_archives PRIMARY KEY (user_id, partner_id),
    CONSTRAINT chk_conversation_archive_different_users
        CHECK (user_id <> partner_id)
);

CREATE INDEX idx_conversation_archives_user_archived
    ON Conversation_Archives (user_id, archived_at DESC);

CREATE TABLE Session_Notes (
    note_id     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id  INTEGER NOT NULL
                REFERENCES Sessions(session_id) ON DELETE CASCADE,
    author_id   INTEGER NOT NULL
                REFERENCES Users(user_id) ON DELETE CASCADE,
    content     TEXT NOT NULL
                CHECK (length(trim(content)) > 0),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMPTZ
);

CREATE OR REPLACE FUNCTION enforce_session_note_participant()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_sender_id   INTEGER;
    v_receiver_id INTEGER;
BEGIN
    SELECT s.sender_id, s.receiver_id
      INTO v_sender_id, v_receiver_id
      FROM Sessions AS s
     WHERE s.session_id = NEW.session_id
     FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Session % does not exist', NEW.session_id
            USING ERRCODE = 'foreign_key_violation';
    END IF;

    IF NEW.author_id <> v_sender_id
       AND NEW.author_id <> v_receiver_id THEN
        RAISE EXCEPTION
            'User % is not a participant of session %',
            NEW.author_id, NEW.session_id
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_session_notes_participant
BEFORE INSERT OR UPDATE OF session_id, author_id
ON Session_Notes
FOR EACH ROW
EXECUTE FUNCTION enforce_session_note_participant();

CREATE OR REPLACE FUNCTION set_session_note_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.content IS DISTINCT FROM OLD.content THEN
        NEW.updated_at := CURRENT_TIMESTAMP;
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_session_notes_updated_at
BEFORE UPDATE OF content
ON Session_Notes
FOR EACH ROW
EXECUTE FUNCTION set_session_note_updated_at();

CREATE INDEX idx_session_notes_session
    ON Session_Notes (session_id);

CREATE INDEX idx_session_notes_author_created
    ON Session_Notes (author_id, created_at DESC, note_id DESC);
