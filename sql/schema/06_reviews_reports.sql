-- Owner: Ali Alp Gözüküçük | Tables: Reviews, Reports 
CREATE TABLE Reviews (
    review_id INT NOT NULL GENERATED ALWAYS AS IDENTITY,
    session_id INT NOT NULL ON DELETE RESTRICT,
    reviewer_id INT NOT NULL ON DELETE RESTRICT,
    reviewee_id INT NOT NULL ON DELETE RESTRICT,
    ratig SMALLINT NOT NULL CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    created_at DATETIME NOT NULL  DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (review_id),
    FOREIGN KEY (session_id) REFERENCES Sessions(session_id),
    FOREIGN KEY (reviewer_id) REFERENCES Users(user_id),
    FOREIGN KEY (reviewer_id) REFERENCES Users(user_id)

    UNIQUE (session_id, reviewer_id),
    CHECK (reviewer_id <> reviewee_id)
)


CREATE TABLE Reports (
    report_id INT NOT NULL GENERATED ALWAYS AS IDENTITY,
    reporter_id INT NOT NULL ON DELETE RESTRICT,
    reported_id INT NOT NULL ON DELETE RESTRICT,
    reason TEXT NOT NULL CHECK (TRIM(body) <> ''),
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('Open', 'Under Review', 'Resolved', 'Dismissed')),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    PRIMARY KEY (report_id),
    FOREIGN KEY (reporter_id) REFERENCES Users(user_id),
    FOREIGN KEY (reported_id) REFERENCES Users(user_id),

    CHECK (reporter_id <> reported_id)
)

CREATE OR REPLACE FUNCTION review_valid() RETURNS TRIGGER AS $$
DECLARE s Sessions%ROWTYPE;
BEGIN
    SELECT * INTO s FROM Sessions WHERE session_id = NEW.session_id;
    IF s.status <> 'Completed' THEN
        RAISE EXCEPTION 'Session is not completed';
    END IF;
    IF NOT ((NEW.reviewer_id = s.sender_id   AND NEW.reviewee_id = s.receiver_id)
         OR (NEW.reviewer_id = s.receiver_id AND NEW.reviewee_id = s.sender_id)) THEN
        RAISE EXCEPTION 'Reviewer/reviewee must be the two session participants';
    END IF;
    RETURN NEW;
END; $$ LANGUAGE plpgsql;

CREATE TRIGGER trg_review_valid BEFORE INSERT ON Reviews
FOR EACH ROW EXECUTE FUNCTION review_valid();