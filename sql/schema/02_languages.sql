-- =====================================================================
-- Tables: Languages, User_Languages (FR-02, FR-03)
-- Owner: Cumali Sarı
-- Needs: Users (01_users_roles_sessions.sql) to exist first.
-- =====================================================================

CREATE TABLE IF NOT EXISTS Languages (
    language_id   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    language_name VARCHAR(50) NOT NULL UNIQUE,
    code          VARCHAR(10) NOT NULL UNIQUE,          -- ISO 639-1, e.g. en, tr
    is_active     BOOLEAN NOT NULL DEFAULT TRUE         -- a language in use is deactivated, not deleted
);

CREATE TABLE IF NOT EXISTS User_Languages (
    user_lang_id      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id           INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    language_id       INTEGER NOT NULL REFERENCES Languages(language_id) ON DELETE RESTRICT,
    proficiency_level VARCHAR(10) NOT NULL
        CHECK (proficiency_level IN ('A1','A2','B1','B2','C1','C2','Native')),
    is_native         BOOLEAN NOT NULL DEFAULT FALSE,   -- FALSE = target / learning language
    UNIQUE (user_id, language_id),                      -- its index also serves lookups by user_id
    CHECK ((is_native AND proficiency_level = 'Native')
        OR (NOT is_native AND proficiency_level <> 'Native'))
);

-- NFR-03: used by CQ-02 (language search) and by partner discovery (CQ-03)
CREATE INDEX IF NOT EXISTS idx_user_languages_language_native
    ON User_Languages (language_id, is_native);
