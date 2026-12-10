-- 1. TABLO OLUŞTURMA (DDL)
CREATE TABLE IF NOT EXISTS Roles (
    role_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    role_name VARCHAR(20) NOT NULL UNIQUE CHECK (role_name IN ('Admin', 'User')),
    description VARCHAR(200)
);

CREATE TABLE IF NOT EXISTS Users (
    user_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    role_id INTEGER NOT NULL REFERENCES Roles(role_id) ON DELETE RESTRICT,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    bio TEXT,
    timezone VARCHAR(50) NOT NULL DEFAULT 'UTC',   -- IANA name, e.g. Europe/Istanbul
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS Sessions (
    session_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sender_id INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE RESTRICT,
    receiver_id INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE RESTRICT,
    status VARCHAR(20) NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending', 'Accepted', 'Declined', 'Cancelled', 'Completed', 'Expired')),
    scheduled_start TIMESTAMPTZ NOT NULL,
    scheduled_end TIMESTAMPTZ NOT NULL,
    timezone VARCHAR(50) NOT NULL DEFAULT 'UTC',   -- IANA zone in which the participants agreed the time
    meeting_format VARCHAR(20) NOT NULL
        CHECK (meeting_format IN ('Video', 'Voice', 'Text', 'In-person')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (sender_id <> receiver_id),
    CHECK (scheduled_start < scheduled_end)
);

-- One open (Pending) request per pair of users
CREATE UNIQUE INDEX one_pending_request_per_pair ON Sessions (sender_id, receiver_id) WHERE status = 'Pending';
