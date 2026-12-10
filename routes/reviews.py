"""Reviews and Reports routes - Ali Alp Gözüküçük (FR-05, FR-08, FR-09, FR-10, CQ-05, CQ-06).

Raw, parameterized SQL only, executed through db.query() / db.execute().
"""
import psycopg
from flask import Blueprint, abort, render_template, request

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


def get_user_or_404(user_id):
    rows = db.query("SELECT user_id, username, full_name FROM Users WHERE user_id = %s", (user_id,))
    if not rows:
        abort(404)
    return rows[0]


# ----------------------------------------------------------- FR-08: Reviews
@reviews_bp.route("/users/<int:user_id>/reviews")
def user_reviews(user_id):
    """Reviews received by a user + their average."""
    user = get_user_or_404(user_id)
    rows = db.query(
        """
        SELECT r.review_id, r.session_id, u.username AS reviewer,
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
    return render_template("table.html", title=f"Reviews of {user['full_name']}",
                           subtitle=f"FR-08 | average {summary['avg_rating']} from {summary['n']} review(s)",
                           rows=rows)


@reviews_bp.route("/reviews/top")
def top_rated():
    """CQ-05: best-rated users with at least 3 reviews."""
    rows = db.query(TOP_RATED_SQL, (10,))
    return render_template("table.html", title="Top-rated users",
                           subtitle="CQ-05: AVG + COUNT + GROUP BY + HAVING COUNT(*) >= 3",
                           rows=rows)


# ----------------------------------------------------------- FR-09 / FR-10: Reports
@reviews_bp.route("/users/<int:user_id>/reports")
def my_reports(user_id):
    """Reports filed by a user (FR-09)."""
    user = get_user_or_404(user_id)
    rows = db.query(
        """
        SELECT r.report_id, u.username AS reported_user, r.reason, r.status, r.created_at
        FROM Reports r
        JOIN Users u ON u.user_id = r.reported_id
        WHERE r.reporter_id = %s
        ORDER BY r.created_at DESC
        """,
        (user_id,),
    )
    return render_template("table.html", title=f"Reports filed by {user['full_name']}",
                           subtitle="FR-09", rows=rows)


# TODO (Milestone 4): restrict to Admin once login/roles are integrated.
@reviews_bp.route("/admin/reports")
def admin_reports():
    """All reports with reporter/reported names (FR-10). Optional ?status=Open"""
    status = request.args.get("status")
    rows = db.query(
        """
        SELECT r.report_id, rp.username AS reporter, rd.username AS reported,
               r.reason, r.status, r.created_at
        FROM Reports r
        JOIN Users rp ON rp.user_id = r.reporter_id
        JOIN Users rd ON rd.user_id = r.reported_id
        WHERE (%(s)s::text IS NULL OR r.status = %(s)s)
        ORDER BY r.created_at DESC
        LIMIT 200
        """,
        {"s": status},
    )
    return render_template("table.html", title="All reports (admin)",
                           subtitle="FR-10" + (f" | status = {status}" if status else ""),
                           rows=rows)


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