-- Owner: Oğuzhan Vural | Seed data for Availabilities and Partner_Matches
-- Recurring weekly slots (1 = Monday ... 7 = Sunday), realistic evening / weekend hours
INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time)
SELECT u.user_id, v.d, v.s::TIME, v.e::TIME
FROM (VALUES
    ('elif.yilmaz', 1, '20:00', '22:00'),
    ('elif.yilmaz', 2, '18:00', '20:00'),
    ('elif.yilmaz', 4, '18:30', '20:30'),
    ('elif.yilmaz', 7, '14:00', '16:00'),
    ('lucia.fernandez', 1, '18:00', '20:00'),
    ('lucia.fernandez', 5, '18:30', '20:30'),
    ('lucia.fernandez', 6, '10:00', '12:00'),
    ('lucia.fernandez', 7, '15:00', '17:30'),
    ('mateo.garcia', 1, '19:00', '21:00'),
    ('mateo.garcia', 5, '20:00', '22:00'),
    ('mateo.garcia', 6, '14:00', '16:00'),
    ('hannah.mueller', 4, '19:00', '21:00'),
    ('hannah.mueller', 5, '18:00', '20:00'),
    ('hannah.mueller', 6, '09:00', '11:00'),
    ('hannah.mueller', 7, '09:00', '11:00'),
    ('emre.kaya', 2, '19:00', '21:00'),
    ('emre.kaya', 3, '18:30', '20:30'),
    ('emre.kaya', 4, '20:00', '22:00'),
    ('emre.kaya', 7, '10:00', '12:00'),
    ('sophie.martin', 1, '17:00', '19:00'),
    ('sophie.martin', 2, '20:00', '22:00'),
    ('sophie.martin', 7, '14:00', '16:00'),
    ('james.carter', 4, '18:00', '20:00'),
    ('james.carter', 5, '19:00', '21:00'),
    ('james.carter', 6, '09:00', '11:00'),
    ('yuki.tanaka', 2, '19:00', '21:00'),
    ('yuki.tanaka', 5, '17:00', '19:00'),
    ('yuki.tanaka', 6, '10:00', '12:00'),
    ('yuki.tanaka', 7, '15:00', '17:30'),
    ('marco.rossi', 4, '18:00', '20:00'),
    ('marco.rossi', 5, '19:00', '21:00'),
    ('marco.rossi', 6, '09:00', '11:00'),
    ('ana.souza', 1, '19:00', '21:00'),
    ('ana.souza', 4, '20:00', '22:00'),
    ('ana.souza', 6, '11:00', '13:00'),
    ('omar.haddad', 3, '20:00', '22:00'),
    ('omar.haddad', 5, '20:00', '22:00'),
    ('omar.haddad', 7, '09:00', '11:00'),
    ('elena.petrova', 3, '20:00', '22:00'),
    ('elena.petrova', 4, '18:00', '20:00'),
    ('elena.petrova', 7, '14:00', '16:00'),
    ('can.demir', 3, '18:30', '20:30'),
    ('can.demir', 4, '18:00', '20:00'),
    ('can.demir', 6, '11:00', '13:00'),
    ('laura.schmidt', 1, '18:30', '20:30'),
    ('laura.schmidt', 4, '20:00', '22:00'),
    ('laura.schmidt', 6, '10:00', '12:00'),
    ('pierre.dubois', 2, '20:00', '22:00'),
    ('pierre.dubois', 3, '17:00', '19:00'),
    ('pierre.dubois', 4, '20:00', '22:00'),
    ('pierre.dubois', 7, '09:00', '11:00'),
    ('sofia.lopez', 1, '18:30', '20:30'),
    ('sofia.lopez', 5, '20:00', '22:00'),
    ('sofia.lopez', 6, '15:00', '17:30'),
    ('sofia.lopez', 7, '11:00', '13:00'),
    ('ahmet.celik', 1, '18:30', '20:30'),
    ('ahmet.celik', 2, '20:00', '22:00'),
    ('ahmet.celik', 4, '18:30', '20:30'),
    ('emily.brown', 2, '19:00', '21:00'),
    ('emily.brown', 3, '20:00', '22:00'),
    ('emily.brown', 5, '20:00', '22:00')
) AS v(uname, d, s, e)
JOIN Users u ON u.username = v.uname;

-- Partner_Matches is filled by running the partner-discovery logic (CQ-03)
-- for ALL users at once: complementary languages + overlapping availability.
INSERT INTO Partner_Matches (user_id, partner_user_id, compatibility_score)
SELECT me.user_id,
       other.user_id,
       ROUND(LEAST(100, 50 + SUM(EXTRACT(EPOCH FROM (LEAST(a.end_time, b.end_time)
                                 - GREATEST(a.start_time, b.start_time))) / 60) / 6.0), 2)
FROM Users me
JOIN Users other ON other.user_id <> me.user_id
JOIN Availabilities a ON a.user_id = me.user_id
JOIN Availabilities b ON b.user_id = other.user_id
                     AND b.day_of_week = a.day_of_week
                     AND a.start_time < b.end_time
                     AND b.start_time < a.end_time
WHERE EXISTS (SELECT 1 FROM User_Languages mt JOIN User_Languages tn ON tn.language_id = mt.language_id
              WHERE mt.user_id = me.user_id AND mt.is_native = FALSE
                AND tn.user_id = other.user_id AND tn.is_native = TRUE)
  AND EXISTS (SELECT 1 FROM User_Languages mn JOIN User_Languages tt ON tt.language_id = mn.language_id
              WHERE mn.user_id = me.user_id AND mn.is_native = TRUE
                AND tt.user_id = other.user_id AND tt.is_native = FALSE)
GROUP BY me.user_id, other.user_id
ON CONFLICT (user_id, partner_user_id) DO NOTHING;

-- Give some recommendations realistic statuses (Viewed / Saved / Dismissed)
UPDATE Partner_Matches SET status = 'Viewed'    WHERE match_id % 4 = 1;
UPDATE Partner_Matches SET status = 'Saved'     WHERE match_id % 4 = 2;
UPDATE Partner_Matches SET status = 'Dismissed' WHERE match_id % 7 = 0;
