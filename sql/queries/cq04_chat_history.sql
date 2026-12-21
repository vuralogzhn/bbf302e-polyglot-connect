SELECT
    m.message_id,
    m.sender_id,
    sender.full_name AS sender_name,
    m.receiver_id,
    receiver.full_name AS receiver_name,
    m.content,
    m.sent_at
FROM Messages AS m
JOIN Users AS sender
  ON sender.user_id = m.sender_id
JOIN Users AS receiver
  ON receiver.user_id = m.receiver_id
WHERE (
        m.sender_id = %(user_a_id)s
    AND m.receiver_id = %(user_b_id)s
)
   OR (
        m.sender_id = %(user_b_id)s
    AND m.receiver_id = %(user_a_id)s
)
ORDER BY m.sent_at ASC, m.message_id ASC;

WITH user_messages AS (
    SELECT
        m.message_id,
        CASE
            WHEN m.sender_id = %(current_user_id)s THEN m.receiver_id
            ELSE m.sender_id
        END AS partner_id,
        m.sender_id,
        m.receiver_id,
        m.content,
        m.sent_at
    FROM Messages AS m
    WHERE m.sender_id = %(current_user_id)s
       OR m.receiver_id = %(current_user_id)s
), ranked_messages AS (
    SELECT
        um.message_id,
        um.partner_id,
        um.sender_id,
        um.receiver_id,
        um.content,
        um.sent_at,
        ROW_NUMBER() OVER (
            PARTITION BY um.partner_id
            ORDER BY um.sent_at DESC, um.message_id DESC
        ) AS row_num
    FROM user_messages AS um
)
SELECT
    rm.partner_id,
    partner.full_name AS partner_name,
    rm.message_id,
    rm.sender_id,
    rm.receiver_id,
    rm.content AS latest_message,
    rm.sent_at AS latest_sent_at
FROM ranked_messages AS rm
JOIN Users AS partner
  ON partner.user_id = rm.partner_id
WHERE rm.row_num = 1
ORDER BY rm.sent_at DESC, rm.message_id DESC;
