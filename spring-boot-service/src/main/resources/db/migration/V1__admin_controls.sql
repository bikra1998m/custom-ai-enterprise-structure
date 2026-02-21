ALTER TABLE users
    ADD COLUMN IF NOT EXISTS chat_blocked BOOLEAN DEFAULT FALSE;

UPDATE users
SET chat_blocked = FALSE
WHERE chat_blocked IS NULL;

