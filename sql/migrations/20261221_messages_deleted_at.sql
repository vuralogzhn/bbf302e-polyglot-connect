-- PolyGlot Connect: proper message soft deletion
-- Run once against an existing database before deploying the updated Flask code.
--
-- Existing marker-based deleted messages are converted to:
--   content = NULL
--   deleted_at = migration execution time
-- The original deletion time cannot be recovered because it was not stored.

BEGIN;

ALTER TABLE Messages
    ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ;

-- The original inline CHECK is normally auto-named messages_content_check.
ALTER TABLE Messages
    DROP CONSTRAINT IF EXISTS messages_content_check;

-- Drop/recreate our invariant so this migration can safely be re-run.
ALTER TABLE Messages
    DROP CONSTRAINT IF EXISTS chk_messages_content_deletion_state;

ALTER TABLE Messages
    ALTER COLUMN content DROP NOT NULL;

UPDATE Messages
SET content = NULL,
    deleted_at = COALESCE(deleted_at, CURRENT_TIMESTAMP)
WHERE content = '__POLYGLOT_CONNECT_MESSAGE_DELETED_V1__'
   OR deleted_at IS NOT NULL;

ALTER TABLE Messages
    ADD CONSTRAINT chk_messages_content_deletion_state
    CHECK (
        (deleted_at IS NULL
         AND content IS NOT NULL
         AND length(trim(content)) > 0)
        OR
        (deleted_at IS NOT NULL AND content IS NULL)
    );

COMMENT ON COLUMN Messages.deleted_at IS
    'Timestamp when the sender soft-deleted the message for both conversation participants.';

COMMIT;
