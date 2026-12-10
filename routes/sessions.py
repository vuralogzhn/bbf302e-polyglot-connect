"""Sessions routes - Ahmet Bozbuğa (FR-05).

Raw, parameterized SQL only, executed through db.query() / db.execute().
"""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from psycopg import errors

import db

sessions_bp = Blueprint("sessions", __name__)

FORMATS = ["Video", "Voice", "Text", "In-person"]

COMMON_TIMEZONES = [
    "UTC",
    "Europe/Istanbul",
    "Europe/London",
    "Europe/Berlin",
    "Europe/Paris",
    "Europe/Madrid",
    "America/New_York",
    "America/Chicago",
    "America/Los_Angeles",
    "Asia/Tokyo",
]

DB_ERRORS = (
    (errors.UniqueViolation, "You already have an open Pending request with this partner."),
    (errors.ForeignKeyViolation, "Selected user does not exist."),
    (errors.CheckViolation, "Invalid session details: start time must be before end time and participants must differ."),
    (errors.InvalidDatetimeFormat, "Invalid date/time format."),
    (errors.NotNullViolation, "All session fields are required."),
)

# Periodic / on-demand job: expire Pending sessions whose scheduled_start has passed
EXPIRE_OUTDATED_SQL = """
UPDATE Sessions
SET status = 'Expired'
WHERE status = 'Pending'
  AND scheduled_start < CURRENT_TIMESTAMP
RETURNING session_id
"""


def friendly_error(exc):
    for cls, message in DB_ERRORS:
        if isinstance(exc, cls):
            return message
    return None


def get_user_or_404(user_id):
    rows = db.query(
        "SELECT user_id, username, full_name, timezone, is_active FROM Users WHERE user_id = %s",
        (user_id,),
    )
    if not rows:
        abort(404)
    return rows[0]


def expire_outdated_pending():
    """Set status = 'Expired' for Pending sessions whose scheduled_start has passed."""
    rows = db.execute(EXPIRE_OUTDATED_SQL)
    return len(rows)


# ------------------------------------------------------- FR-05: List Sessions
@sessions_bp.route("/users/<int:user_id>/sessions")
def user_sessions(user_id):
    user = get_user_or_404(user_id)
    expired_count = expire_outdated_pending()
    if expired_count > 0:
        flash(f"{expired_count} outdated pending session request(s) automatically marked as Expired.", "ok")

    sessions_list = db.query(
        """SELECT s.session_id,
                  s.sender_id,
                  CASE WHEN sender.is_active THEN sender.full_name ELSE 'Deleted User' END AS sender_name,
                  sender.username AS sender_username,
                  s.receiver_id,
                  CASE WHEN receiver.is_active THEN receiver.full_name ELSE 'Deleted User' END AS receiver_name,
                  receiver.username AS receiver_username,
                  s.status,
                  to_char(s.scheduled_start AT TIME ZONE s.timezone, 'YYYY-MM-DD HH24:MI') AS local_start,
                  to_char(s.scheduled_end   AT TIME ZONE s.timezone, 'YYYY-MM-DD HH24:MI') AS local_end,
                  to_char(s.scheduled_start AT TIME ZONE %(utz)s, 'YYYY-MM-DD HH24:MI') AS my_start,
                  to_char(s.scheduled_end   AT TIME ZONE %(utz)s, 'HH24:MI')            AS my_end,
                  s.timezone,
                  s.meeting_format,
                  s.created_at
           FROM Sessions s
           JOIN Users sender   ON sender.user_id   = s.sender_id
           JOIN Users receiver ON receiver.user_id = s.receiver_id
           WHERE s.sender_id = %(uid)s OR s.receiver_id = %(uid)s
           ORDER BY s.scheduled_start DESC""",
        {"uid": user_id, "utz": user["timezone"]},
    )

    partners = db.query(
        """SELECT user_id, username, full_name, timezone
           FROM Users
           WHERE is_active = TRUE AND user_id <> %s
           ORDER BY full_name""",
        (user_id,),
    )

    return render_template(
        "sessions.html",
        user=user,
        sessions=sessions_list,
        partners=partners,
        formats=FORMATS,
        timezones=COMMON_TIMEZONES,
    )


# ------------------------------------------------------- FR-05: Create Session Request
@sessions_bp.route("/users/<int:user_id>/sessions/create", methods=["POST"])
def create_session(user_id):
    user = get_user_or_404(user_id)
    receiver_id = request.form.get("receiver_id", type=int)
    start_raw = request.form.get("scheduled_start", "").strip()
    end_raw = request.form.get("scheduled_end", "").strip()
    tz = request.form.get("timezone", user["timezone"]).strip() or "UTC"
    meeting_format = request.form.get("meeting_format", "Video")

    if not receiver_id or not start_raw or not end_raw:
        flash("Partner, start time, and end time are required.", "error")
        return redirect(url_for("sessions.user_sessions", user_id=user_id))

    if receiver_id == user_id:
        flash("You cannot schedule a session with yourself.", "error")
        return redirect(url_for("sessions.user_sessions", user_id=user_id))

    conn = db.get_db()
    try:
        with conn.cursor() as cur:
            # Lock both participant rows in deterministic user_id order (M2 V5 concurrency rule)
            cur.execute(
                "SELECT user_id, is_active FROM Users WHERE user_id = ANY(%s) ORDER BY user_id FOR UPDATE",
                ([user_id, receiver_id],),
            )
            locked_users = {row["user_id"]: row["is_active"] for row in cur.fetchall()}
            if len(locked_users) < 2 or not all(locked_users.values()):
                conn.rollback()
                flash("Both participants must be active accounts.", "error")
                return redirect(url_for("sessions.user_sessions", user_id=user_id))

            # Convert local datetime input in chosen IANA zone to TIMESTAMPTZ and check future + overlap
            cur.execute(
                """SELECT
                       (%(start)s::timestamp AT TIME ZONE %(tz)s) AS start_ts,
                       (%(end)s::timestamp   AT TIME ZONE %(tz)s) AS end_ts,
                       ((%(start)s::timestamp AT TIME ZONE %(tz)s) <= CURRENT_TIMESTAMP) AS is_past
                """,
                {"start": start_raw, "end": end_raw, "tz": tz},
            )
            parsed = cur.fetchone()
            if parsed["is_past"]:
                conn.rollback()
                flash("Session start time must be in the future.", "error")
                return redirect(url_for("sessions.user_sessions", user_id=user_id))

            # Check overlapping Accepted sessions for either participant
            cur.execute(
                """SELECT session_id
                   FROM Sessions
                   WHERE status = 'Accepted'
                     AND (sender_id IN (%(u1)s, %(u2)s) OR receiver_id IN (%(u1)s, %(u2)s))
                     AND scheduled_start < %(end_ts)s
                     AND scheduled_end   > %(start_ts)s
                   LIMIT 1""",
                {
                    "u1": user_id,
                    "u2": receiver_id,
                    "start_ts": parsed["start_ts"],
                    "end_ts": parsed["end_ts"],
                },
            )
            if cur.fetchone():
                conn.rollback()
                flash("Booking conflict: one of the participants already has an Accepted session in that time window.", "error")
                return redirect(url_for("sessions.user_sessions", user_id=user_id))

            cur.execute(
                """INSERT INTO Sessions (sender_id, receiver_id, status, scheduled_start, scheduled_end, timezone, meeting_format)
                   VALUES (%(sender)s, %(receiver)s, 'Pending', %(start_ts)s, %(end_ts)s, %(tz)s, %(fmt)s)
                   RETURNING session_id""",
                {
                    "sender": user_id,
                    "receiver": receiver_id,
                    "start_ts": parsed["start_ts"],
                    "end_ts": parsed["end_ts"],
                    "tz": tz,
                    "fmt": meeting_format,
                },
            )
        conn.commit()
        flash("Session request sent.", "ok")
    except Exception as e:
        conn.rollback()
        msg = friendly_error(e)
        if msg is None:
            raise
        flash(msg, "error")

    return redirect(url_for("sessions.user_sessions", user_id=user_id))


# ------------------------------------------------------- FR-05: Accept / Decline / Cancel / Complete / Reschedule
@sessions_bp.route("/users/<int:user_id>/sessions/<int:session_id>/accept", methods=["POST"])
def accept_session(user_id, session_id):
    conn = db.get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT session_id, sender_id, receiver_id, status, scheduled_start, scheduled_end,
                          (scheduled_start < CURRENT_TIMESTAMP) AS is_expired
                   FROM Sessions
                   WHERE session_id = %s
                   FOR UPDATE""",
                (session_id,),
            )
            sess = cur.fetchone()
            if not sess or sess["receiver_id"] != user_id:
                conn.rollback()
                abort(404)

            if sess["status"] != "Pending":
                conn.rollback()
                flash(f"Cannot accept a session with status '{sess['status']}'.", "error")
                return redirect(url_for("sessions.user_sessions", user_id=user_id))

            # M2 V5 Decision 6: outdated Pending requests cannot be accepted and become Expired
            if sess["is_expired"]:
                cur.execute(
                    "UPDATE Sessions SET status = 'Expired' WHERE session_id = %s",
                    (session_id,),
                )
                conn.commit()
                flash("This request's start time has already passed, so it was marked as Expired.", "error")
                return redirect(url_for("sessions.user_sessions", user_id=user_id))

            # Lock participant rows & check Accepted conflicts before accepting
            cur.execute(
                "SELECT user_id FROM Users WHERE user_id = ANY(%s) ORDER BY user_id FOR UPDATE",
                ([sess["sender_id"], sess["receiver_id"]],),
            )
            cur.execute(
                """SELECT session_id
                   FROM Sessions
                   WHERE status = 'Accepted'
                     AND session_id <> %(sid)s
                     AND (sender_id IN (%(u1)s, %(u2)s) OR receiver_id IN (%(u1)s, %(u2)s))
                     AND scheduled_start < %(end_ts)s
                     AND scheduled_end   > %(start_ts)s
                   LIMIT 1""",
                {
                    "sid": session_id,
                    "u1": sess["sender_id"],
                    "u2": sess["receiver_id"],
                    "start_ts": sess["scheduled_start"],
                    "end_ts": sess["scheduled_end"],
                },
            )
            if cur.fetchone():
                conn.rollback()
                flash("Cannot accept: overlapping Accepted session detected for one of the participants.", "error")
                return redirect(url_for("sessions.user_sessions", user_id=user_id))

            cur.execute(
                "UPDATE Sessions SET status = 'Accepted' WHERE session_id = %s",
                (session_id,),
            )
        conn.commit()
        flash("Session request accepted.", "ok")
    except Exception:
        conn.rollback()
        raise

    return redirect(url_for("sessions.user_sessions", user_id=user_id))


@sessions_bp.route("/users/<int:user_id>/sessions/<int:session_id>/decline", methods=["POST"])
def decline_session(user_id, session_id):
    rows = db.execute(
        """UPDATE Sessions
           SET status = 'Declined'
           WHERE session_id = %(sid)s AND receiver_id = %(uid)s AND status = 'Pending'
           RETURNING session_id""",
        {"sid": session_id, "uid": user_id},
    )
    if not rows:
        flash("Session could not be declined (it may no longer be Pending).", "error")
    else:
        flash("Session request declined.", "ok")
    return redirect(url_for("sessions.user_sessions", user_id=user_id))


@sessions_bp.route("/users/<int:user_id>/sessions/<int:session_id>/cancel", methods=["POST"])
def cancel_session(user_id, session_id):
    rows = db.execute(
        """UPDATE Sessions
           SET status = 'Cancelled'
           WHERE session_id = %(sid)s
             AND (sender_id = %(uid)s OR receiver_id = %(uid)s)
             AND status IN ('Pending', 'Accepted')
           RETURNING session_id""",
        {"sid": session_id, "uid": user_id},
    )
    if not rows:
        flash("Only Pending or Accepted sessions can be cancelled.", "error")
    else:
        flash("Session cancelled.", "ok")
    return redirect(url_for("sessions.user_sessions", user_id=user_id))


@sessions_bp.route("/users/<int:user_id>/sessions/<int:session_id>/complete", methods=["POST"])
def complete_session(user_id, session_id):
    rows = db.execute(
        """UPDATE Sessions
           SET status = 'Completed'
           WHERE session_id = %(sid)s
             AND (sender_id = %(uid)s OR receiver_id = %(uid)s)
             AND status = 'Accepted'
           RETURNING session_id""",
        {"sid": session_id, "uid": user_id},
    )
    if not rows:
        flash("Only Accepted sessions can be marked as Completed.", "error")
    else:
        flash("Session marked as Completed. Participants can now leave reviews.", "ok")
    return redirect(url_for("sessions.user_sessions", user_id=user_id))


@sessions_bp.route("/users/<int:user_id>/sessions/<int:session_id>/reschedule", methods=["POST"])
def reschedule_session(user_id, session_id):
    user = get_user_or_404(user_id)
    start_raw = request.form.get("scheduled_start", "").strip()
    end_raw = request.form.get("scheduled_end", "").strip()
    tz = request.form.get("timezone", user["timezone"]).strip() or "UTC"

    if not start_raw or not end_raw:
        flash("New start and end times are required to reschedule.", "error")
        return redirect(url_for("sessions.user_sessions", user_id=user_id))

    conn = db.get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT session_id, sender_id, receiver_id, status
                   FROM Sessions
                   WHERE session_id = %s AND (sender_id = %s OR receiver_id = %s)
                   FOR UPDATE""",
                (session_id, user_id, user_id),
            )
            sess = cur.fetchone()
            if not sess or sess["status"] not in ("Pending", "Accepted"):
                conn.rollback()
                flash("Only Pending or Accepted sessions can be rescheduled.", "error")
                return redirect(url_for("sessions.user_sessions", user_id=user_id))

            cur.execute(
                """SELECT
                       (%(start)s::timestamp AT TIME ZONE %(tz)s) AS start_ts,
                       (%(end)s::timestamp   AT TIME ZONE %(tz)s) AS end_ts,
                       ((%(start)s::timestamp AT TIME ZONE %(tz)s) <= CURRENT_TIMESTAMP) AS is_past
                """,
                {"start": start_raw, "end": end_raw, "tz": tz},
            )
            parsed = cur.fetchone()
            if parsed["is_past"]:
                conn.rollback()
                flash("Rescheduled start time must be in the future.", "error")
                return redirect(url_for("sessions.user_sessions", user_id=user_id))

            cur.execute(
                """SELECT session_id
                   FROM Sessions
                   WHERE status = 'Accepted'
                     AND session_id <> %(sid)s
                     AND (sender_id IN (%(u1)s, %(u2)s) OR receiver_id IN (%(u1)s, %(u2)s))
                     AND scheduled_start < %(end_ts)s
                     AND scheduled_end   > %(start_ts)s
                   LIMIT 1""",
                {
                    "sid": session_id,
                    "u1": sess["sender_id"],
                    "u2": sess["receiver_id"],
                    "start_ts": parsed["start_ts"],
                    "end_ts": parsed["end_ts"],
                },
            )
            if cur.fetchone():
                conn.rollback()
                flash("Reschedule failed: booking conflict with another Accepted session.", "error")
                return redirect(url_for("sessions.user_sessions", user_id=user_id))

            cur.execute(
                """UPDATE Sessions
                   SET scheduled_start = %(start_ts)s,
                       scheduled_end   = %(end_ts)s,
                       timezone        = %(tz)s,
                       status          = 'Pending'
                   WHERE session_id = %(sid)s""",
                {
                    "start_ts": parsed["start_ts"],
                    "end_ts": parsed["end_ts"],
                    "tz": tz,
                    "sid": session_id,
                },
            )
        conn.commit()
        flash("Session rescheduled and set back to Pending confirmation.", "ok")
    except Exception as e:
        conn.rollback()
        msg = friendly_error(e)
        if msg is None:
            raise
        flash(msg, "error")

    return redirect(url_for("sessions.user_sessions", user_id=user_id))


@sessions_bp.route("/sessions/expire-outdated", methods=["POST"])
def run_expire_job():
    user_id = request.form.get("user_id", type=int) or 2
    expired_count = expire_outdated_pending()
    flash(f"Expiry check completed: {expired_count} Pending session(s) marked as Expired.", "ok")
    return redirect(url_for("sessions.user_sessions", user_id=user_id))