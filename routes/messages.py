from datetime import timezone as datetime_timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import (
    Blueprint,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from psycopg import errors

import db

messages_bp = Blueprint("messages", __name__)

MAX_SESSION_NOTES_PER_USER = 50

INBOX_SQL = """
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
        m.deleted_at,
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
        um.deleted_at,
        um.sent_at,
        ROW_NUMBER() OVER (
            PARTITION BY um.partner_id
            ORDER BY um.sent_at DESC, um.message_id DESC
        ) AS row_num
    FROM user_messages AS um
)
SELECT
    rm.partner_id,
    CASE
        WHEN partner.is_active THEN partner.full_name
        ELSE 'Deactivated User'
    END AS partner_name,
    rm.message_id,
    rm.sender_id,
    rm.receiver_id,
    CASE WHEN rm.deleted_at IS NOT NULL
         THEN 'This message was deleted by the user.'
         ELSE rm.content
    END AS latest_message,
    (rm.deleted_at IS NOT NULL) AS latest_message_is_deleted,
    rm.sent_at AS latest_sent_at,
    partner.is_active AS partner_is_active
FROM ranked_messages AS rm
JOIN Users AS partner
  ON partner.user_id = rm.partner_id
WHERE rm.row_num = 1
  AND (
      (%(archived)s = FALSE AND NOT EXISTS (
          SELECT 1 FROM Conversation_Archives AS ca
          WHERE ca.user_id = %(current_user_id)s
            AND ca.partner_id = rm.partner_id
      ))
      OR
      (%(archived)s = TRUE AND EXISTS (
          SELECT 1 FROM Conversation_Archives AS ca
          WHERE ca.user_id = %(current_user_id)s
            AND ca.partner_id = rm.partner_id
      ))
  )
ORDER BY rm.sent_at DESC, rm.message_id DESC
"""

ARCHIVE_CONVERSATION_SQL = """
INSERT INTO Conversation_Archives (user_id, partner_id)
SELECT %(user_id)s, %(partner_id)s
WHERE EXISTS (
    SELECT 1 FROM Messages AS m
    WHERE (m.sender_id = %(user_id)s AND m.receiver_id = %(partner_id)s)
       OR (m.sender_id = %(partner_id)s AND m.receiver_id = %(user_id)s)
)
ON CONFLICT (user_id, partner_id)
DO UPDATE SET archived_at = CURRENT_TIMESTAMP
RETURNING user_id
"""

RESTORE_CONVERSATION_SQL = """
DELETE FROM Conversation_Archives
WHERE user_id = %(user_id)s AND partner_id = %(partner_id)s
RETURNING user_id
"""

UNARCHIVE_AFTER_SEND_SQL = """
DELETE FROM Conversation_Archives
WHERE (user_id = %(sender_id)s AND partner_id = %(receiver_id)s)
   OR (user_id = %(receiver_id)s AND partner_id = %(sender_id)s)
"""

CONVERSATION_SQL = """
SELECT
    m.message_id,
    m.sender_id,
    CASE
        WHEN sender.is_active THEN sender.full_name
        ELSE 'Deactivated User'
    END AS sender_name,
    m.receiver_id,
    CASE
        WHEN receiver.is_active THEN receiver.full_name
        ELSE 'Deactivated User'
    END AS receiver_name,
    CASE WHEN m.deleted_at IS NOT NULL
         THEN 'This message was deleted by the user.'
         ELSE m.content
    END AS content,
    (m.deleted_at IS NOT NULL) AS is_deleted,
    m.deleted_at,
    m.sent_at
FROM Messages AS m
JOIN Users AS sender
  ON sender.user_id = m.sender_id
JOIN Users AS receiver
  ON receiver.user_id = m.receiver_id
WHERE (
        m.sender_id = %(current_user_id)s
    AND m.receiver_id = %(partner_id)s
)
   OR (
        m.sender_id = %(partner_id)s
    AND m.receiver_id = %(current_user_id)s
)
ORDER BY m.sent_at ASC, m.message_id ASC
"""

CAN_OPEN_CONVERSATION_SQL = """
SELECT
    EXISTS (
        SELECT 1
        FROM Sessions AS s
        WHERE (
                (s.sender_id = %(current_user_id)s
                 AND s.receiver_id = %(partner_id)s)
             OR (s.sender_id = %(partner_id)s
                 AND s.receiver_id = %(current_user_id)s)
        )
          AND s.status IN ('Accepted', 'Completed')
    ) AS has_contact_basis,
    EXISTS (
        SELECT 1
        FROM Messages AS m
        WHERE (m.sender_id = %(current_user_id)s
               AND m.receiver_id = %(partner_id)s)
           OR (m.sender_id = %(partner_id)s
               AND m.receiver_id = %(current_user_id)s)
    ) AS has_message_history
"""

SEND_MESSAGE_SQL = """
INSERT INTO Messages (sender_id, receiver_id, content)
SELECT sender.user_id, receiver.user_id, %(content)s
FROM Users AS sender
JOIN Users AS receiver
  ON receiver.user_id = %(receiver_id)s
WHERE sender.user_id = %(sender_id)s
  AND sender.is_active = TRUE
  AND receiver.is_active = TRUE
  AND sender.user_id <> receiver.user_id
  AND EXISTS (
      SELECT 1
      FROM Sessions AS s
      WHERE (
              (s.sender_id = sender.user_id
               AND s.receiver_id = receiver.user_id)
           OR (s.sender_id = receiver.user_id
               AND s.receiver_id = sender.user_id)
      )
        AND s.status IN ('Accepted', 'Completed')
  )
RETURNING message_id, sender_id, receiver_id, content, sent_at
"""


DELETE_MESSAGE_SQL = """
UPDATE Messages
SET content = NULL,
    deleted_at = CURRENT_TIMESTAMP
WHERE message_id = %(message_id)s
  AND sender_id = %(current_user_id)s
  AND receiver_id = %(partner_id)s
  AND deleted_at IS NULL
RETURNING message_id, deleted_at
"""

OWN_NOTES_SQL = """
SELECT
    n.note_id,
    n.session_id,
    n.author_id,
    n.content,
    n.created_at,
    n.updated_at,
    s.status AS session_status,
    s.scheduled_start,
    s.created_at AS session_created_at,
    CASE
        WHEN partner.is_active THEN partner.full_name
        ELSE 'Deactivated User'
    END AS partner_name
FROM Session_Notes AS n
JOIN Sessions AS s
  ON s.session_id = n.session_id
JOIN Users AS partner
  ON partner.user_id = CASE
      WHEN s.sender_id = %(current_user_id)s THEN s.receiver_id
      ELSE s.sender_id
  END
WHERE n.author_id = %(current_user_id)s
  AND %(current_user_id)s IN (s.sender_id, s.receiver_id)
ORDER BY n.created_at DESC, n.note_id DESC
"""

SESSIONS_WITH_NOTES_SQL = """
SELECT
    s.session_id,
    s.status,
    s.created_at,
    CASE
        WHEN partner.is_active THEN partner.full_name
        ELSE 'Deactivated User'
    END AS partner_name
FROM Sessions AS s
JOIN Users AS partner
  ON partner.user_id = CASE
      WHEN s.sender_id = %(current_user_id)s THEN s.receiver_id
      ELSE s.sender_id
  END
WHERE %(current_user_id)s IN (s.sender_id, s.receiver_id)
  AND EXISTS (
      SELECT 1
      FROM Session_Notes AS n
      WHERE n.session_id = s.session_id
        AND n.author_id = %(current_user_id)s
  )
ORDER BY s.created_at DESC, s.session_id DESC
"""

SESSION_FOR_USER_SQL = """
SELECT
    s.session_id,
    s.sender_id,
    s.receiver_id,
    s.status,
    s.scheduled_start,
    s.scheduled_end,
    s.timezone,
    CASE
        WHEN partner.is_active THEN partner.full_name
        ELSE 'Deactivated User'
    END AS partner_name
FROM Sessions AS s
JOIN Users AS partner
  ON partner.user_id = CASE
      WHEN s.sender_id = %(current_user_id)s THEN s.receiver_id
      ELSE s.sender_id
  END
WHERE s.session_id = %(session_id)s
  AND %(current_user_id)s IN (s.sender_id, s.receiver_id)
"""

NOTES_FOR_SESSION_SQL = """
SELECT
    note_id,
    session_id,
    author_id,
    content,
    created_at,
    updated_at
FROM Session_Notes
WHERE session_id = %(session_id)s
  AND author_id = %(current_user_id)s
ORDER BY created_at DESC, note_id DESC
"""

CREATE_NOTE_SQL = """
WITH locked_session AS (
    -- Serialize note creation for this session so two simultaneous requests
    -- cannot both pass the per-author limit check.
    SELECT s.session_id
    FROM Sessions AS s
    WHERE s.session_id = %(session_id)s
      AND %(current_user_id)s IN (s.sender_id, s.receiver_id)
    FOR UPDATE
), author_note_count AS (
    SELECT COUNT(*) AS note_count
    FROM Session_Notes AS n
    JOIN locked_session AS ls ON ls.session_id = n.session_id
    WHERE n.author_id = %(current_user_id)s
)
INSERT INTO Session_Notes (session_id, author_id, content)
SELECT ls.session_id, %(current_user_id)s, %(content)s
FROM locked_session AS ls
CROSS JOIN author_note_count AS anc
WHERE anc.note_count < %(max_notes)s
RETURNING note_id, session_id, author_id, content, created_at, updated_at
"""

COUNT_AUTHOR_SESSION_NOTES_SQL = """
SELECT COUNT(*) AS note_count
FROM Session_Notes
WHERE session_id = %(session_id)s
  AND author_id = %(current_user_id)s
"""

UPDATE_NOTE_SQL = """
UPDATE Session_Notes AS n
SET content = %(content)s
WHERE n.note_id = %(note_id)s
  AND n.author_id = %(current_user_id)s
  AND EXISTS (
      SELECT 1
      FROM Sessions AS s
      WHERE s.session_id = n.session_id
        AND %(current_user_id)s IN (s.sender_id, s.receiver_id)
  )
RETURNING n.note_id, n.session_id, n.author_id, n.content, n.created_at, n.updated_at
"""

DELETE_NOTE_SQL = """
DELETE FROM Session_Notes AS n
WHERE n.note_id = %(note_id)s
  AND n.author_id = %(current_user_id)s
  AND EXISTS (
      SELECT 1
      FROM Sessions AS s
      WHERE s.session_id = n.session_id
        AND %(current_user_id)s IN (s.sender_id, s.receiver_id)
  )
RETURNING n.note_id, n.session_id
"""

DB_ERRORS = (
    (errors.CheckViolation, "The database rejected the operation because it violates a data rule."),
    (errors.ForeignKeyViolation, "A referenced user or session no longer exists."),
    (errors.NotNullViolation, "A required field is missing."),
    (errors.StringDataRightTruncation, "The submitted value is too long."),
)

def friendly_error(exc):

    for error_type, message in DB_ERRORS:
        if isinstance(exc, error_type):
            return message
    return None

def _timezone_for_user(timezone_name):

    try:
        return ZoneInfo(timezone_name or "UTC")
    except (ZoneInfoNotFoundError, ValueError, TypeError):

        return ZoneInfo("UTC")

def _add_local_timestamp(rows, source_field, local_field, timezone_name):

    local_timezone = _timezone_for_user(timezone_name)
    for row in rows:
        value = row.get(source_field)
        if value is None:
            row[local_field] = None
            continue

        if value.tzinfo is None:
            value = value.replace(tzinfo=datetime_timezone.utc)
        row[local_field] = value.astimezone(local_timezone)
    return rows

def _current_user():

    return g.current_user

def _get_partner_or_404(partner_id):

    if partner_id == _current_user()["user_id"]:
        abort(404)

    rows = db.query(
        """SELECT user_id, username,
                  CASE WHEN is_active THEN full_name ELSE 'Deactivated User' END AS full_name,
                  is_active
           FROM Users
           WHERE user_id = %s""",
        (partner_id,),
    )
    if not rows:
        abort(404)
    return rows[0]

def _get_session_for_current_user(session_id):

    rows = db.query(
        SESSION_FOR_USER_SQL,
        {
            "session_id": session_id,
            "current_user_id": _current_user()["user_id"],
        },
    )
    if not rows:
        abort(404)
    return rows[0]

def _notes_redirect(session_id=None):
    if session_id is None:
        return redirect(url_for("messages.list_session_notes"))
    return redirect(url_for("messages.session_notes", session_id=session_id))

@messages_bp.before_request
def require_active_login():

    user_id = session.get("user_id")
    if user_id is None:
        abort(401)

    rows = db.query(
        """SELECT user_id, username, full_name, timezone, is_active
           FROM Users
           WHERE user_id = %s""",
        (user_id,),
    )
    if not rows:
        session.clear()
        abort(401)

    user = rows[0]
    if not user["is_active"]:
        session.clear()
        abort(403)

    g.current_user = user

def _render_inbox(*, archived=False):
    user = _current_user()
    conversations = db.query(
        INBOX_SQL,
        {"current_user_id": user["user_id"], "archived": archived},
    )
    _add_local_timestamp(
        conversations,
        source_field="latest_sent_at",
        local_field="latest_sent_at_local",
        timezone_name=user["timezone"],
    )
    return render_template(
        "messages.html",
        current_user=user,
        conversations=conversations,
        archived_view=archived,
    )


@messages_bp.route("/messages", methods=["GET"])
def inbox():
    return _render_inbox(archived=False)


@messages_bp.route("/messages/archived", methods=["GET"])
def archived_inbox():
    return _render_inbox(archived=True)


@messages_bp.route("/messages/<int:partner_id>/archive", methods=["POST"])
def archive_conversation(partner_id):
    user = _current_user()
    _get_partner_or_404(partner_id)
    archived = db.execute(
        ARCHIVE_CONVERSATION_SQL,
        {"user_id": user["user_id"], "partner_id": partner_id},
    )
    if not archived:
        abort(404)
    flash("Conversation archived. You can find it in Archived conversations.", "ok")
    return redirect(url_for("messages.inbox"))


@messages_bp.route("/messages/<int:partner_id>/restore", methods=["POST"])
def restore_conversation(partner_id):
    user = _current_user()
    _get_partner_or_404(partner_id)
    db.execute(
        RESTORE_CONVERSATION_SQL,
        {"user_id": user["user_id"], "partner_id": partner_id},
    )
    flash("Conversation restored to your inbox.", "ok")
    return redirect(url_for("messages.archived_inbox"))


@messages_bp.route("/messages/<int:partner_id>", methods=["GET"])
def conversation(partner_id):

    user = _current_user()
    partner = _get_partner_or_404(partner_id)

    access = db.query(
        CAN_OPEN_CONVERSATION_SQL,
        {
            "current_user_id": user["user_id"],
            "partner_id": partner_id,
        },
    )[0]
    if not access["has_contact_basis"] and not access["has_message_history"]:

        abort(404)

    messages = db.query(
        CONVERSATION_SQL,
        {
            "current_user_id": user["user_id"],
            "partner_id": partner_id,
        },
    )
    _add_local_timestamp(
        messages,
        source_field="sent_at",
        local_field="sent_at_local",
        timezone_name=user["timezone"],
    )

    return render_template(
        "conversation.html",
        current_user=user,
        partner=partner,
        messages=messages,
        can_send=bool(access["has_contact_basis"] and partner["is_active"]),
    )

@messages_bp.route("/messages/<int:partner_id>/send", methods=["POST"])
def send_message(partner_id):

    user = _current_user()
    partner = _get_partner_or_404(partner_id)
    content = request.form.get("content", "").strip()

    if not content:
        flash("Message cannot be empty.", "error")
        return redirect(url_for("messages.conversation", partner_id=partner_id))

    if not partner["is_active"]:
        flash("This account is deactivated; new messages cannot be sent.", "error")
        return redirect(url_for("messages.conversation", partner_id=partner_id))

    try:
        inserted = db.execute(
            SEND_MESSAGE_SQL,
            {
                "sender_id": user["user_id"],
                "receiver_id": partner_id,
                "content": content,
            },
        )
    except Exception as exc:
        message = friendly_error(exc)
        if message is None:
            raise
        flash(message, "error")
        return redirect(url_for("messages.conversation", partner_id=partner_id))

    if not inserted:

        flash(
            "Message not sent. You can message this partner only after an Accepted or Completed session.",
            "error",
        )
    else:
        db.execute(
            UNARCHIVE_AFTER_SEND_SQL,
            {"sender_id": user["user_id"], "receiver_id": partner_id},
        )
        flash("Message sent.", "ok")

    return redirect(url_for("messages.conversation", partner_id=partner_id))


@messages_bp.route(
    "/messages/<int:partner_id>/<int:message_id>/delete", methods=["POST"]
)
def delete_message(partner_id, message_id):
    """Soft-delete only the logged-in user's message while retaining its chat record."""
    user = _current_user()
    _get_partner_or_404(partner_id)

    deleted = db.execute(
        DELETE_MESSAGE_SQL,
        {
            "message_id": message_id,
            "current_user_id": user["user_id"],
            "partner_id": partner_id,
        },
    )
    if not deleted:
        # Do not reveal whether an ID exists if it is not the user's message
        # in this exact conversation.
        abort(404)

    flash("Message deleted.", "ok")
    return redirect(url_for("messages.conversation", partner_id=partner_id))


@messages_bp.route("/session-notes", methods=["GET"])
def list_session_notes():
    """List each session once when the current user has at least one private note."""
    user = _current_user()

    # Reuse the same ownership-filtered query that backs the user's private
    # notes. This guarantees the index and the individual session page apply
    # identical author and participant rules.
    owned_notes = db.query(
        OWN_NOTES_SQL,
        {"current_user_id": user["user_id"]},
    )

    sessions_by_id = {}
    for note in owned_notes:
        session_id = note["session_id"]
        if session_id not in sessions_by_id:
            sessions_by_id[session_id] = {
                "session_id": session_id,
                "partner_name": note["partner_name"],
                "status": note["session_status"],
                "created_at": note["session_created_at"],
            }

    # OWN_NOTES_SQL is ordered by note creation time (newest first), so the
    # first occurrence of each session preserves useful recent-note ordering.
    sessions_with_notes = list(sessions_by_id.values())
    _add_local_timestamp(
        sessions_with_notes,
        source_field="created_at",
        local_field="created_at_local",
        timezone_name=user["timezone"],
    )

    return render_template(
        "session_notes.html",
        current_user=user,
        sessions_with_notes=sessions_with_notes,
        selected_session=None,
        notes=[],
    )

@messages_bp.route("/sessions/<int:session_id>/notes", methods=["GET"])
def session_notes(session_id):

    user = _current_user()
    selected_session = _get_session_for_current_user(session_id)
    notes = db.query(
        NOTES_FOR_SESSION_SQL,
        {
            "session_id": session_id,
            "current_user_id": user["user_id"],
        },
    )
    for field in ("created_at", "updated_at"):
        _add_local_timestamp(
            notes,
            source_field=field,
            local_field=f"{field}_local",
            timezone_name=user["timezone"],
        )

    return render_template(
        "session_notes.html",
        current_user=user,
        notes=notes,
        selected_session=selected_session,
    )

@messages_bp.route("/sessions/<int:session_id>/notes/create", methods=["POST"])
def create_session_note(session_id):

    user = _current_user()
    content = request.form.get("content", "").strip()
    if not content:
        flash("Note content cannot be empty.", "error")
        return _notes_redirect(session_id)

    try:
        created = db.execute(
            CREATE_NOTE_SQL,
            {
                "session_id": session_id,
                "current_user_id": user["user_id"],
                "content": content,
                "max_notes": MAX_SESSION_NOTES_PER_USER,
            },
        )
    except Exception as exc:
        message = friendly_error(exc)
        if message is None:
            raise
        flash(message, "error")
        return _notes_redirect(session_id)

    if not created:
        # Distinguish the per-author limit from an invalid/non-participant
        # request without exposing another user's notes.
        note_count = db.query(
            COUNT_AUTHOR_SESSION_NOTES_SQL,
            {
                "session_id": session_id,
                "current_user_id": user["user_id"],
            },
        )
        if note_count and note_count[0]["note_count"] >= MAX_SESSION_NOTES_PER_USER:
            flash(
                f"You have reached the limit of {MAX_SESSION_NOTES_PER_USER} notes for this session. Delete one of your notes to add another.",
                "error",
            )
            return _notes_redirect(session_id)
        abort(404)

    flash("Private session note created.", "ok")
    return _notes_redirect(session_id)

@messages_bp.route("/session-notes/<int:note_id>/edit", methods=["POST"])
def update_session_note(note_id):

    user = _current_user()
    content = request.form.get("content", "").strip()
    if not content:
        flash("Note content cannot be empty.", "error")
        return _notes_redirect()

    try:
        updated = db.execute(
            UPDATE_NOTE_SQL,
            {
                "note_id": note_id,
                "current_user_id": user["user_id"],
                "content": content,
            },
        )
    except Exception as exc:
        message = friendly_error(exc)
        if message is None:
            raise
        flash(message, "error")
        return _notes_redirect()

    if not updated:

        abort(404)

    flash("Your session note was updated.", "ok")
    return _notes_redirect(updated[0]["session_id"])

@messages_bp.route("/session-notes/<int:note_id>/delete", methods=["POST"])
def delete_session_note(note_id):

    user = _current_user()
    deleted = db.execute(
        DELETE_NOTE_SQL,
        {
            "note_id": note_id,
            "current_user_id": user["user_id"],
        },
    )
    if not deleted:

        abort(404)

    flash("Your session note was deleted.", "ok")
    return _notes_redirect(deleted[0]["session_id"])
