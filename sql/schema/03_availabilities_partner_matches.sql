-- Owner: Oğuzhan Vural | Tables: Availabilities, Partner_Matches (FR-04, FR-11, NFR-03)
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE Availabilities (
    availability_id  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id          INTEGER  NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    day_of_week      SMALLINT NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),   -- 1 = Monday
    start_time       TIME     NOT NULL,
    end_time         TIME     NOT NULL,
    CHECK (start_time < end_time),
    UNIQUE (user_id, day_of_week, start_time),
    CONSTRAINT no_overlapping_slots EXCLUDE USING gist (
        user_id WITH =,
        day_of_week WITH =,
        tsrange(DATE '2000-01-01' + start_time, DATE '2000-01-01' + end_time) WITH &&
    )
);

CREATE TABLE Partner_Matches (
    match_id             INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id              INTEGER      NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    partner_user_id      INTEGER      NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    compatibility_score  NUMERIC(5,2) NOT NULL CHECK (compatibility_score BETWEEN 0 AND 100),
    status               VARCHAR(20)  NOT NULL DEFAULT 'Recommended'
                         CHECK (status IN ('Recommended', 'Viewed', 'Saved', 'Dismissed', 'Expired')),
    created_at           TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, partner_user_id),
    CHECK (user_id <> partner_user_id)
);

-- Used by partner discovery (NFR-03)
CREATE INDEX idx_availabilities_user_day ON Availabilities(user_id, day_of_week);
CREATE INDEX idx_partner_matches_partner ON Partner_Matches(partner_user_id);
