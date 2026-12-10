-- Owner: Ali Alp Gözüküçük
CREATE TABLE Reviews (
    review_id    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id   INTEGER     NOT NULL REFERENCES Sessions(session_id) ON DELETE RESTRICT,
    reviewer_id  INTEGER     NOT NULL REFERENCES Users(user_id) ON DELETE RESTRICT,
    reviewee_id  INTEGER     NOT NULL REFERENCES Users(user_id) ON DELETE RESTRICT,
    rating       SMALLINT    NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment      TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (session_id, reviewer_id),
    CHECK (reviewer_id <> reviewee_id)
);

CREATE TABLE Reports (
    report_id    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reporter_id  INTEGER     NOT NULL REFERENCES Users(user_id) ON DELETE RESTRICT,
    reported_id  INTEGER     NOT NULL REFERENCES Users(user_id) ON DELETE RESTRICT,
    reason       TEXT        NOT NULL CHECK (TRIM(reason) <> ''),
    status       VARCHAR(20) NOT NULL DEFAULT 'Open'
                 CHECK (status IN ('Open', 'Under Review', 'Resolved', 'Dismissed')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (reporter_id <> reported_id)
);



CREATE OR REPLACE FUNCTION review_valid() RETURNS TRIGGER AS $$
DECLARE s Sessions%ROWTYPE;
BEGIN
    SELECT * INTO s FROM Sessions WHERE session_id = NEW.session_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Session does not exist';
    END IF;
    IF s.status <> 'Completed' THEN
        RAISE EXCEPTION 'Session is not completed';
    END IF;
    IF NOT ((NEW.reviewer_id = s.sender_id   AND NEW.reviewee_id = s.receiver_id)
         OR (NEW.reviewer_id = s.receiver_id AND NEW.reviewee_id = s.sender_id)) THEN
        RAISE EXCEPTION 'Reviewer/reviewee must be the two session participants';
    END IF;
    RETURN NEW;
END; $$ LANGUAGE plpgsql;

CREATE TRIGGER trg_review_valid BEFORE INSERT OR UPDATE ON Reviews
FOR EACH ROW EXECUTE FUNCTION review_valid();

CREATE INDEX idx_reviews_reviewee ON Reviews(reviewee_id);
CREATE INDEX idx_reports_reported ON Reports(reported_id);