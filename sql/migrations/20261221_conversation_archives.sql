-- Per-user conversation archive support.
-- Safe to run against an existing database; does not modify or delete Messages.
CREATE TABLE IF NOT EXISTS Conversation_Archives (
    user_id     INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    partner_id  INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    archived_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_conversation_archives PRIMARY KEY (user_id, partner_id),
    CONSTRAINT chk_conversation_archive_different_users CHECK (user_id <> partner_id)
);

CREATE INDEX IF NOT EXISTS idx_conversation_archives_user_archived
    ON Conversation_Archives (user_id, archived_at DESC);
