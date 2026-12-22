"""Reviews and Reports routes - Ali Alp Gözüküçük (FR-05, FR-08, FR-09, FR-10, CQ-05, CQ-06).

Raw, parameterized SQL only, executed through db.query() / db.execute().
Review submission is tied to the logged-in participant and a completed session.
"""
import psycopg
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

import db

reviews_bp = Blueprint("reviews", __name__)

# --------------------------------------------------------------------------- SQL
# CQ-05: best-rated users with at least 3 reviews
TOP_RATED_SQL = """
SELECT u.user_id, u.username, u.full_name,
       ROUND(AVG(r.rating), 2) AS avg_rating,
       COUNT(*)                AS review_count
FROM Reviews r
JOIN Users u ON u.user_id = r.reviewee_id
GROUP BY u.user_id, u.username, u.full_name
HAVING COUNT(*) >= 3
ORDER BY avg_rating DESC, review_count DESC, u.username
LIMIT %s
"""

# CQ-06: booking-conflict check (overlapping Accepted sessions + availability)
BOOKING_CONFLICT_SQL = """
SELECT session_id, sender_id, receiver_id, scheduled_start, scheduled_end
FROM Sessions
WHERE status = 'Accepted'
  AND (sender_id IN (%(a)s, %(b)s) OR receiver_id IN (%(a)s, %(b)s))
  AND scheduled_start < %(end)s AND scheduled_end > %(start)s
"""

# Availability slots are local times in each user's own Users.timezone.
UNAVAILABLE_SQL = """
SELECT u.user_id, u.username
FROM Users u
WHERE u.user_id IN (%(a)s, %(b)s)
  AND NOT EXISTS (
      SELECT 1 FROM Availabilities av
      WHERE av.user_id = u.user_id
        AND av.day_of_week = EXTRACT(ISODOW FROM (%(start)s::timestamptz AT TIME ZONE u.timezone))
        AND av.start_time <= (%(start)s::timestamptz AT TIME ZONE u.timezone)::time
        AND av.end_time   >= (%(end)s::timestamptz   AT TIME ZONE u.timezone)::time)
"""

RATING_OPTIONS = [
    (5, "Excellent"),
    (4, "Very good"),
    (3, "Good"),
    (2, "Fair"),
    (1, "Needs improvement"),
]


def get_user_or_404(user_id):
    rows = db.query("SELECT user_id, username, full_name FROM Users WHERE user_id = %s", (user_id,))
    if not rows:
        abort(404)
    return rows[0]


def get_review_session_or_404(session_id, reviewer_id):
    """Return a session only when the logged-in reviewer is one of its participants."""
    rows = db.query(
        """
        SELECT s.session_id, s.sender_id, s.receiver_id, s.status,
               s.meeting_format, s.timezone,
               partner.user_id AS reviewee_id,
               partner.username AS reviewee_username,
               partner.full_name AS reviewee_name,
               to_char(s.scheduled_start AT TIME ZONE s.timezone, 'YYYY-MM-DD HH24:MI') AS local_start,
               to_char(s.scheduled_end AT TIME ZONE s.timezone, 'YYYY-MM-DD HH24:MI') AS local_end
        FROM Sessions s
        JOIN Users partner
          ON partner.user_id = CASE
              WHEN s.sender_id = %(reviewer_id)s THEN s.receiver_id
              ELSE s.sender_id
          END
        WHERE s.session_id = %(session_id)s
          AND (%(reviewer_id)s = s.sender_id OR %(reviewer_id)s = s.receiver_id)
        """,
        {"session_id": session_id, "reviewer_id": reviewer_id},
    )
    if not rows:
        # Do not reveal session details to a non-participant.
        abort(404)
    return rows[0]


def render_review_form(session_record, reviewer_id, existing_review=None,
                       form_rating=None, form_comment=None, status=200):
    return render_template(
        "review_form.html",
        session_record=session_record,
        reviewer_id=reviewer_id,
        existing_review=existing_review,
        rating_options=RATING_OPTIONS,
        form_rating=form_rating,
        form_comment=form_comment,
    ), status


# ----------------------------------------------------------- FR-08: Reviews
@reviews_bp.route("/sessions/<int:session_id>/review", methods=["GET", "POST"])
def submit_review(session_id):
    """Create or update the logged-in participant's review of the other participant."""
    reviewer_id = session.get("user_id")
    if reviewer_id is None:
        flash("Please log in before submitting a review.", "error")
        return redirect(url_for("users.login"))

    session_record = get_review_session_or_404(session_id, reviewer_id)
    if session_record["status"] != "Completed":
        flash("Only completed sessions can be reviewed.", "error")
        return redirect(url_for("sessions.user_sessions", user_id=reviewer_id))

    existing_rows = db.query(
        """
        SELECT review_id, rating, comment, created_at
        FROM Reviews
        WHERE session_id = %s AND reviewer_id = %s
        """,
        (session_id, reviewer_id),
    )
    existing_review = existing_rows[0] if existing_rows else None

    if request.method == "GET":
        return render_review_form(session_record, reviewer_id, existing_review)

    rating_raw = request.form.get("rating", "").strip()
    comment = request.form.get("comment", "").strip() or None
    try:
        rating = int(rating_raw)
    except (TypeError, ValueError):
        rating = None

    if rating not in (1, 2, 3, 4, 5):
        flash("Please choose a rating from 1 to 5.", "error")
        return render_review_form(
            session_record, reviewer_id, existing_review,
            form_rating=rating_raw, form_comment=comment or "", status=400,
        )

    # The UNIQUE(session_id, reviewer_id) constraint permits one review per participant.
    # ON CONFLICT updates only that reviewer's own existing review; the database trigger
    # review_valid() independently verifies completion and both session participants.
    db.execute(
        """
        INSERT INTO Reviews (session_id, reviewer_id, reviewee_id, rating, comment)
        VALUES (%(session_id)s, %(reviewer_id)s, %(reviewee_id)s, %(rating)s, %(comment)s)
        ON CONFLICT (session_id, reviewer_id)
        DO UPDATE SET
            rating = EXCLUDED.rating,
            comment = EXCLUDED.comment
        RETURNING review_id
        """,
        {
            "session_id": session_id,
            "reviewer_id": reviewer_id,
            "reviewee_id": session_record["reviewee_id"],
            "rating": rating,
            "comment": comment,
        },
    )

    flash(f"Your review for {session_record['reviewee_name']} has been saved.", "ok")
    return redirect(url_for("reviews.user_reviews", user_id=session_record["reviewee_id"]))

@reviews_bp.route("/sessions/<int:session_id>/review/delete", methods=["POST"])
def delete_review(session_id):
    uid = session.get("user_id")
    if uid is None:
        return redirect(url_for("users.login"))
    rows = db.execute(
        "DELETE FROM Reviews WHERE session_id = %(sid)s AND reviewer_id = %(uid)s RETURNING review_id",
        {"sid": session_id, "uid": uid},
    )
    if not rows:
        abort(404)
    flash("Your review was deleted.", "ok")
    return redirect(url_for("sessions.user_sessions", user_id=uid))


@reviews_bp.route("/users/<int:user_id>/reviews")
def user_reviews(user_id):
    """Reviews received by a user + their average."""
    user = get_user_or_404(user_id)
    rows = db.query(
        """
        SELECT r.review_id, r.session_id, r.reviewer_id, u.username AS reviewer,
               r.rating, r.comment, r.created_at
        FROM Reviews r
        JOIN Users u ON u.user_id = r.reviewer_id
        WHERE r.reviewee_id = %s
        ORDER BY r.created_at DESC
        """,
        (user_id,),
    )
    summary = db.query(
        "SELECT ROUND(AVG(rating), 2) AS avg_rating, COUNT(*) AS n FROM Reviews WHERE reviewee_id = %s",
        (user_id,),
    )[0]
    return render_template(
        "table.html",
        title=f"Reviews of {user['full_name']}",
        subtitle=f"FR-08 | average {summary['avg_rating']} from {summary['n']} review(s)",
        rows=rows,
        current_user_id=session.get("user_id"),
        show_review_edit=bool(session.get("user_id")),
    )


@reviews_bp.route("/reviews/top")
def top_rated():
    """CQ-05: best-rated users with at least 3 reviews."""
    rows = db.query(TOP_RATED_SQL, (10,))
    return render_template("table.html", title="Top-rated users",
                           subtitle="CQ-05: AVG + COUNT + GROUP BY + HAVING COUNT(*) >= 3",
                           rows=rows)




# ----------------------------------------------------------- FR-09 / FR-10: Reports
REPORT_STATUSES = ("Open", "Under Review", "Resolved", "Dismissed")
MAX_REPORT_REASON_LENGTH = 3000


def require_admin():
    """Require an authenticated Admin account for moderation pages/actions."""
    if session.get("user_id") is None or session.get("role") != "Admin":
        abort(403)


@reviews_bp.route("/users/<int:reported_id>/report", methods=["GET", "POST"])
def submit_report(reported_id):
    """Let a signed-in user submit a report about another active account (FR-09)."""
    reporter_id = session.get("user_id")
    if reporter_id is None:
        flash("Please log in before submitting a report.", "error")
        return redirect(url_for("users.login"))

    if reporter_id == reported_id:
        abort(400, "You cannot report your own account.")

    reported_rows = db.query(
        """SELECT user_id, username, full_name, is_active
           FROM Users
           WHERE user_id = %s""",
        (reported_id,),
    )
    if not reported_rows or not reported_rows[0]["is_active"]:
        flash(
            "This account is no longer active, so a new report cannot be submitted for it.",
            "error",
        )
        return redirect(url_for("reviews.my_reports", user_id=reporter_id))
    reported_user = reported_rows[0]

    if request.method == "GET":
        return render_template(
            "report_form.html",
            reported_user=reported_user,
            reason=request.args.get("reason", ""),
            max_reason_length=MAX_REPORT_REASON_LENGTH,
        )

    reason = request.form.get("reason", "").strip()
    if not reason:
        flash("Please explain why you are reporting this account.", "error")
        return render_template(
            "report_form.html",
            reported_user=reported_user,
            reason=reason,
            max_reason_length=MAX_REPORT_REASON_LENGTH,
        ), 400
    if len(reason) > MAX_REPORT_REASON_LENGTH:
        flash(f"Your report must be {MAX_REPORT_REASON_LENGTH:,} characters or fewer.", "error")
        return render_template(
            "report_form.html",
            reported_user=reported_user,
            reason=reason[:MAX_REPORT_REASON_LENGTH],
            max_reason_length=MAX_REPORT_REASON_LENGTH,
        ), 400

    db.execute(
        """INSERT INTO Reports (reporter_id, reported_id, reason)
           VALUES (%(reporter_id)s, %(reported_id)s, %(reason)s)
           RETURNING report_id""",
        {"reporter_id": reporter_id, "reported_id": reported_id, "reason": reason},
    )
    flash("Your report has been submitted. Thank you for helping keep the community safe.", "ok")
    return redirect(url_for("reviews.my_reports", user_id=reporter_id))


@reviews_bp.route("/users/<int:user_id>/reports")
def my_reports(user_id):
    """Show only the signed-in user's submitted reports (FR-09)."""
    current_user_id = session.get("user_id")
    if current_user_id is None:
        flash("Please log in to view your reports.", "error")
        return redirect(url_for("users.login"))
    if current_user_id != user_id:
        abort(403)

    user = get_user_or_404(user_id)
    rows = db.query(
        """SELECT r.report_id, u.full_name AS reported_name,
                  u.username AS reported_username, r.reason, r.status, r.created_at
           FROM Reports r
           JOIN Users u ON u.user_id = r.reported_id
           WHERE r.reporter_id = %s
           ORDER BY r.created_at DESC, r.report_id DESC""",
        (current_user_id,),
    )
    return render_template("my_reports.html", user=user, reports=rows)


@reviews_bp.route("/admin/reports")
def admin_reports():
    """Admin report queue with CQ-01 status totals and optional status filtering."""
    require_admin()
    status = request.args.get("status", "").strip()
    if status and status not in REPORT_STATUSES:
        abort(400, "Invalid report status.")

    stats = db.query(
        """SELECT s.status, COUNT(r.report_id) AS report_count
           FROM (VALUES ('Open'), ('Under Review'), ('Resolved'), ('Dismissed')) AS s(status)
           LEFT JOIN Reports r ON r.status = s.status
           GROUP BY s.status
           ORDER BY CASE s.status
             WHEN 'Open' THEN 1 WHEN 'Under Review' THEN 2
             WHEN 'Resolved' THEN 3 ELSE 4 END"""
    )
    reports = db.query(
        """SELECT r.report_id,
                  rp.user_id AS reporter_id, rp.full_name AS reporter_name,
                  rp.username AS reporter_username,
                  rd.user_id AS reported_id, rd.full_name AS reported_name,
                  rd.username AS reported_username,
                  r.reason, r.status, r.created_at
           FROM Reports r
           JOIN Users rp ON rp.user_id = r.reporter_id
           JOIN Users rd ON rd.user_id = r.reported_id
           WHERE (%(status)s = '' OR r.status = %(status)s)
           ORDER BY CASE r.status
                      WHEN 'Open' THEN 1 WHEN 'Under Review' THEN 2
                      WHEN 'Resolved' THEN 3 ELSE 4 END,
                    r.created_at DESC, r.report_id DESC
           LIMIT 250""",
        {"status": status},
    )
    return render_template(
        "admin_reports.html",
        reports=reports,
        stats=stats,
        selected_status=status,
        report_statuses=REPORT_STATUSES,
    )


@reviews_bp.route("/admin/reports/<int:report_id>/status", methods=["POST"])
def admin_update_report_status(report_id):
    """Update a report's moderation status (FR-10)."""
    require_admin()
    new_status = request.form.get("status", "").strip()
    if new_status not in REPORT_STATUSES:
        abort(400, "Invalid report status.")

    rows = db.execute(
        """UPDATE Reports
           SET status = %s
           WHERE report_id = %s
           RETURNING report_id""",
        (new_status, report_id),
    )
    if not rows:
        abort(404)
    flash(f"Report #{report_id} moved to {new_status}.", "ok")

    filter_status = request.form.get("filter_status", "").strip()
    if filter_status not in REPORT_STATUSES:
        filter_status = ""
    return redirect(url_for("reviews.admin_reports", status=filter_status))


# ----------------------------------------------------------- FR-05: CQ-06
@reviews_bp.route("/sessions/check-conflict")
def check_conflict():
    """CQ-06 demo: /sessions/check-conflict?user_a=2&user_b=4&start=2026-12-14T10:00+03&end=2026-12-14T11:00+03"""
    p = {"a": request.args.get("user_a", type=int), "b": request.args.get("user_b", type=int),
         "start": request.args.get("start"), "end": request.args.get("end")}
    if None in p.values():
        abort(400, "user_a, user_b, start and end are required")
    try:
        db.query("SELECT user_id FROM Users WHERE user_id IN (%(a)s, %(b)s) ORDER BY user_id FOR UPDATE", p)
        conflicts = db.query(BOOKING_CONFLICT_SQL, p)
        unavailable = db.query(UNAVAILABLE_SQL, p)
    except psycopg.Error:
        abort(400, "invalid date/time")
    rows = [{"problem": "overlapping accepted session", **c} for c in conflicts] + \
           [{"problem": "no availability slot", "user_id": u["user_id"], "username": u["username"]}
            for u in unavailable]
    return render_template("table.html", title="Booking-conflict check",
                           subtitle="CQ-06 | " + ("OK - booking can proceed" if not rows else "CONFLICT"),
                           rows=rows)
