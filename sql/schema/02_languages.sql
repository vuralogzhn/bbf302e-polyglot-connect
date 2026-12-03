-- Tables: Languages, User_Languages (FR-02, FR-03)

-- 1. Tables
CREATE TABLE IF NOT EXISTS Languages (
    language_id   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    language_name VARCHAR(50) NOT NULL UNIQUE,
    code          VARCHAR(10) NOT NULL UNIQUE,
    is_active     BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS User_Languages (
    user_lang_id      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id           INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    language_id       INTEGER NOT NULL REFERENCES Languages(language_id) ON DELETE RESTRICT,
    proficiency_level VARCHAR(10) NOT NULL
        CHECK (proficiency_level IN ('A1','A2','B1','B2','C1','C2','Native')),
    is_native         BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (user_id, language_id),
    CHECK ((is_native AND proficiency_level = 'Native')
        OR (NOT is_native AND proficiency_level <> 'Native'))
);
