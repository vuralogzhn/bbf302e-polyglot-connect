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
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS Sessions (
    session_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sender_id INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE RESTRICT,
    receiver_id INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE RESTRICT,
    status VARCHAR(20) NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending', 'Accepted', 'Declined', 'Cancelled', 'Completed')),
    scheduled_start TIMESTAMPTZ NOT NULL,
    scheduled_end TIMESTAMPTZ NOT NULL,
    meeting_format VARCHAR(20) NOT NULL
        CHECK (meeting_format IN ('Video', 'Voice', 'Text', 'In-person')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (sender_id <> receiver_id),
    CHECK (scheduled_start < scheduled_end)
);

-- 2. ÖRNEK BAŞLANGIÇ VERİLERİ (SEED)
INSERT INTO Roles (role_name, description) VALUES
    ('Admin', 'Platform administrator with moderation privileges'),
    ('User', 'Standard language exchange learner')
ON CONFLICT (role_name) DO NOTHING;

INSERT INTO Users (role_id, username, email, password_hash, full_name, bio) VALUES
    (1, 'admin_ahmet', 'ahmet@polyglot.example', 'scrypt:32768:8:1$demo_hash_admin', 'Ahmet Bozbuğa', 'Platform moderator'),
    (2, 'elif_tr', 'elif@polyglot.example', 'scrypt:32768:8:1$demo_hash_1', 'Elif Kaya', 'Native Turkish speaker learning Spanish'),
    (2, 'carlos_es', 'carlos@polyglot.example', 'scrypt:32768:8:1$demo_hash_2', 'Carlos Ruiz', 'Native Spanish speaker practicing Turkish')
ON CONFLICT (username) DO NOTHING;

-- 3. RAW SQL CRUD OPERASYONLARI
-- CREATE: Yeni dil değişim oturumu talebi oluşturma
INSERT INTO Sessions (sender_id, receiver_id, status, scheduled_start, scheduled_end, meeting_format)
VALUES (2, 3, 'Pending', '2026-12-05 18:00:00+03', '2026-12-05 19:00:00+03', 'Video')
RETURNING *;

-- READ: Kullanıcının oturumlarını partner isimleriyle listeleme
SELECT s.session_id,
       sender.full_name AS sender_name,
       receiver.full_name AS receiver_name,
       s.status,
       s.scheduled_start,
       s.scheduled_end,
       s.meeting_format
FROM Sessions s
JOIN Users sender ON s.sender_id = sender.user_id
JOIN Users receiver ON s.receiver_id = receiver.user_id
WHERE s.sender_id = 2 OR s.receiver_id = 2
ORDER BY s.scheduled_start;

-- UPDATE: Oturum talebini kabul etme
UPDATE Sessions
SET status = 'Accepted'
WHERE session_id = 1 AND receiver_id = 3
RETURNING *;

-- DELETE (Retention Policy): Geçmişi olan kullanıcıyı silmek yerine pasifleştirme
UPDATE Users
SET is_active = FALSE,
    full_name = 'Deleted User',
    bio = NULL
WHERE user_id = 3
RETURNING user_id, username, full_name, is_active;