-- Sample data: Roles, Users, Sessions (Ahmet Bozbuğa)
-- Demo password for every account: demo1234 (only the hash is stored)

INSERT INTO Roles (role_name, description) VALUES
    ('Admin', 'Platform administrator with moderation privileges'),
    ('User', 'Standard language exchange learner')
ON CONFLICT (role_name) DO NOTHING;

INSERT INTO Users (role_id, username, email, password_hash, full_name, bio, created_at) VALUES
    (1, 'admin_ahmet', 'ahmet@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Ahmet Bozbuğa', 'Platform moderator', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '17 days'),
    (2, 'elif_tr', 'elif@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Elif Kaya', 'Native Turkish speaker learning Spanish', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '34 days'),
    (2, 'carlos_es', 'carlos@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Carlos Ruiz', 'Native Spanish speaker practicing Turkish', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '51 days'),
    (2, 'lucia_fernandez', 'lucia.fernandez@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Lucía Fernández', 'Exchange student from Madrid, learning Turkish', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '68 days'),
    (2, 'mateo_garcia', 'mateo.garcia@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Mateo García', 'Software developer from Valencia, beginner in Turkish', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '85 days'),
    (2, 'hannah_mueller', 'hannah.mueller@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Hannah Müller', 'Lives in Berlin, practices Turkish and Spanish', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '102 days'),
    (2, 'emre_kaya', 'emre.kaya@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Emre Kaya', 'Planning a master''s degree in Germany', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '119 days'),
    (2, 'sophie_martin', 'sophie.martin@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Sophie Martin', 'French teacher interested in Turkish culture', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '136 days'),
    (2, 'james_carter', 'james.carter@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'James Carter', 'Travels a lot, learning Turkish and Spanish', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '153 days'),
    (2, 'wei_zhang', 'wei.zhang@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Wei Zhang', 'Designer from Shanghai improving his English', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '170 days'),
    (2, 'marco_rossi', 'marco.rossi@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Marco Rossi', 'Chef from Bologna, learning English and Turkish', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '187 days'),
    (2, 'ana_souza', 'ana.souza@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Ana Souza', 'Journalist from Lisbon practicing English and Spanish', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '204 days'),
    (2, 'omar_haddad', 'omar.haddad@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Omar Haddad', 'Medical student in Istanbul', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '221 days'),
    (2, 'elena_petrova', 'elena.petrova@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Elena Petrova', 'Data analyst learning English and German', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '238 days'),
    (2, 'can_demir', 'can.demir@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Can Demir', 'Fluent in English, starting Chinese', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '255 days'),
    (2, 'laura_schmidt', 'laura.schmidt@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Laura Schmidt', 'Translator from Munich learning French', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '272 days'),
    (2, 'pierre_dubois', 'pierre.dubois@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Pierre Dubois', 'Engineer from Lyon moving to Germany', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '289 days'),
    (2, 'sofia_lopez', 'sofia.lopez@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Sofía López', 'Architect from Seville learning German', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '6 days'),
    (2, 'mehmet_celik', 'mehmet.celik@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Mehmet Çelik', 'History student learning French and Arabic', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '23 days'),
    (2, 'emily_brown', 'emily.brown@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Emily Brown', 'Musician from London learning French', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '40 days'),
    (1, 'admin_support', 'admin.support@polyglot.example', 'pbkdf2:sha256:1000000$EReHT1pFRSrscDOc$a028d630046befd2ecb8609eeb3d8d8a3fef2a63842199fd21b42f82b3c68694', 'Support Admin', 'Moderation and support account', TIMESTAMPTZ '2026-11-01 12:00+03' - INTERVAL '57 days')
ON CONFLICT (username) DO NOTHING;

-- Sessions between users with complementary languages, mixed statuses
INSERT INTO Sessions (sender_id, receiver_id, status, scheduled_start, scheduled_end, meeting_format) VALUES
    (2, 3, 'Pending', '2026-12-08 18:00+03', '2026-12-08 19:00+03', 'Video'),
    (2, 4, 'Completed', '2026-11-10 19:00+03', '2026-11-10 20:00+03', 'Video'),
    (7, 6, 'Completed', '2026-11-14 18:00+03', '2026-11-14 19:00+03', 'Voice'),
    (13, 19, 'Completed', '2026-11-18 17:00+03', '2026-11-18 18:00+03', 'In-person'),
    (17, 16, 'Completed', '2026-11-20 20:00+03', '2026-11-20 21:00+03', 'Video'),
    (20, 8, 'Completed', '2026-11-22 10:00+03', '2026-11-22 11:00+03', 'In-person'),
    (18, 9, 'Completed', '2026-11-25 18:00+03', '2026-11-25 19:00+03', 'Text'),
    (14, 16, 'Completed', '2026-11-27 19:00+03', '2026-11-27 20:00+03', 'Voice'),
    (5, 2, 'Declined', '2026-11-28 18:00+03', '2026-11-28 19:00+03', 'Video'),
    (11, 20, 'Cancelled', '2026-12-01 20:00+03', '2026-12-01 21:00+03', 'Voice'),
    (9, 15, 'Accepted', '2026-12-06 19:00+03', '2026-12-06 20:00+03', 'Video'),
    (12, 18, 'Accepted', '2026-12-07 15:00+03', '2026-12-07 16:00+03', 'Video'),
    (10, 15, 'Pending', '2026-12-10 10:00+03', '2026-12-10 11:00+03', 'Video');
