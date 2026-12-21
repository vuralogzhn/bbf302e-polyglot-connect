-- Run this in the SAME PostgreSQL database used by Flask, after the migration.

-- 1. Confirm which database/schema you are inspecting.
SELECT current_database() AS database_name,
       current_schema() AS schema_name;

-- 2. Confirm that the Messages table has the required column.
SELECT column_name,
       data_type,
       is_nullable
FROM information_schema.columns
WHERE table_schema = current_schema()
  AND table_name = 'messages'
  AND column_name IN ('content', 'deleted_at')
ORDER BY column_name;

-- Expected: both content and deleted_at are returned; content is nullable.

-- 3. Confirm the soft-delete invariant and count deleted messages.
SELECT COUNT(*) FILTER (WHERE deleted_at IS NOT NULL) AS deleted_message_count,
       COUNT(*) FILTER (WHERE deleted_at IS NULL AND content IS NULL) AS invalid_null_content_count
FROM Messages;

-- Expected: invalid_null_content_count = 0.
