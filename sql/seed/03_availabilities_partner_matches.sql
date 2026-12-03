-- Owner: Oğuzhan Vural | Seed data for Availabilities and Partner_Matches
-- Recurring weekly slots (1 = Monday ... 7 = Sunday), realistic evening / weekend hours
INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time)
SELECT u.user_id, v.d, v.s::TIME, v.e::TIME
FROM (VALUES
    ('elif_tr', 1, '20:00', '22:00'),
    ('elif_tr', 2, '18:00', '20:00'),
    ('elif_tr', 4, '18:30', '20:30'),
    ('elif_tr', 6, '10:00', '12:00'),
    ('carlos_es', 2, '19:00', '21:00'),
    ('carlos_es', 6, '10:00', '12:00'),
    ('carlos_es', 7, '14:00', '16:00'),
    ('lucia_fernandez', 1, '20:00', '22:00'),
    ('lucia_fernandez', 2, '18:00', '20:00'),
    ('lucia_fernandez', 4, '18:30', '20:30'),
    ('lucia_fernandez', 7, '14:00', '16:00'),
    ('mateo_garcia', 1, '18:00', '20:00'),
    ('mateo_garcia', 5, '18:30', '20:30'),
    ('mateo_garcia', 6, '10:00', '12:00'),
    ('mateo_garcia', 7, '15:00', '17:30'),
    ('hannah_mueller', 1, '19:00', '21:00'),
    ('hannah_mueller', 5, '20:00', '22:00'),
    ('hannah_mueller', 6, '14:00', '16:00'),
    ('emre_kaya', 4, '19:00', '21:00'),
    ('emre_kaya', 5, '18:00', '20:00'),
    ('emre_kaya', 6, '09:00', '11:00'),
    ('emre_kaya', 7, '09:00', '11:00'),
    ('sophie_martin', 2, '19:00', '21:00'),
    ('sophie_martin', 3, '18:30', '20:30'),
    ('sophie_martin', 4, '20:00', '22:00'),
    ('sophie_martin', 7, '10:00', '12:00'),
    ('james_carter', 1, '17:00', '19:00'),
    ('james_carter', 2, '20:00', '22:00'),
    ('james_carter', 7, '14:00', '16:00'),
    ('wei_zhang', 4, '18:00', '20:00'),
    ('wei_zhang', 5, '19:00', '21:00'),
    ('wei_zhang', 6, '09:00', '11:00'),
    ('marco_rossi', 2, '19:00', '21:00'),
    ('marco_rossi', 5, '17:00', '19:00'),
    ('marco_rossi', 6, '10:00', '12:00'),
    ('marco_rossi', 7, '15:00', '17:30'),
    ('ana_souza', 4, '18:00', '20:00'),
    ('ana_souza', 5, '19:00', '21:00'),
    ('ana_souza', 6, '09:00', '11:00'),
    ('omar_haddad', 1, '19:00', '21:00'),
    ('omar_haddad', 4, '20:00', '22:00'),
    ('omar_haddad', 6, '11:00', '13:00'),
    ('elena_petrova', 3, '20:00', '22:00'),
    ('elena_petrova', 5, '20:00', '22:00'),
    ('elena_petrova', 7, '09:00', '11:00'),
    ('can_demir', 3, '20:00', '22:00'),
    ('can_demir', 4, '18:00', '20:00'),
    ('can_demir', 7, '14:00', '16:00'),
    ('laura_schmidt', 3, '18:30', '20:30'),
    ('laura_schmidt', 4, '18:00', '20:00'),
    ('laura_schmidt', 6, '11:00', '13:00'),
    ('pierre_dubois', 1, '18:30', '20:30'),
    ('pierre_dubois', 4, '20:00', '22:00'),
    ('pierre_dubois', 6, '10:00', '12:00'),
    ('sofia_lopez', 2, '20:00', '22:00'),
    ('sofia_lopez', 3, '17:00', '19:00'),
    ('sofia_lopez', 4, '20:00', '22:00'),
    ('sofia_lopez', 7, '09:00', '11:00'),
    ('mehmet_celik', 1, '18:30', '20:30'),
    ('mehmet_celik', 5, '20:00', '22:00'),
    ('mehmet_celik', 6, '15:00', '17:30'),
    ('mehmet_celik', 7, '11:00', '13:00'),
    ('emily_brown', 1, '18:30', '20:30'),
    ('emily_brown', 2, '20:00', '22:00'),
    ('emily_brown', 4, '18:30', '20:30')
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
