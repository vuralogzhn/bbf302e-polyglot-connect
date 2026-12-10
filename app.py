"""PolyGlot Connect - Flask application (BBF 302E Database Systems, Fall 2026)."""
import os

from flask import Flask, abort, render_template, request
from routes.languages import languages_bp
import psycopg

import db

try:  # load DATABASE_URL / SECRET_KEY from a local .env file if present
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")
app.teardown_appcontext(db.close_db)

app.register_blueprint(languages_bp)
TABLES = ["Roles", "Users", "Languages", "User_Languages", "Availabilities",
          "Sessions", "Messages", "Session_Notes", "Reviews", "Reports",
          "Partner_Matches"]

DAY_NAMES = {1: "Monday", 2: "Tuesday", 3: "Wednesday", 4: "Thursday",
             5: "Friday", 6: "Saturday", 7: "Sunday"}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/db-check")
def db_check():
    """Proves the Flask -> PostgreSQL connection: server version + row count of every table."""
    version = db.query("SELECT version() AS version")[0]["version"]
    counts_sql = " UNION ALL ".join(
        f"SELECT '{t}' AS table_name, COUNT(*) AS row_count FROM {t}" for t in TABLES
    )
    rows = db.query(counts_sql)
    return render_template("table.html", title="Database connection check",
                           subtitle=version, rows=rows)


# ----------------------------- Oğuzhan Vural -----------------------------
# Availabilities (FR-04), Partner_Matches (FR-11), CQ-03 partner discovery

@app.route("/users/<int:user_id>/availability")
def user_availability(user_id):
    user = db.query("SELECT username, full_name FROM Users WHERE user_id = %s", (user_id,))
    if not user:
        abort(404)
    rows = db.query(
        """
        SELECT availability_id, day_of_week, start_time, end_time
        FROM Availabilities
        WHERE user_id = %s
        ORDER BY day_of_week, start_time
        """,
        (user_id,),
    )
    for r in rows:
        r["day_of_week"] = DAY_NAMES[r["day_of_week"]]
    return render_template("table.html", title=f"Weekly availability of {user[0]['full_name']}",
                           subtitle="Availabilities", rows=rows)


PARTNER_DISCOVERY_SQL = """
WITH
lang_match AS (
    SELECT DISTINCT their_native.user_id AS partner_id
    FROM User_Languages their_native
    JOIN User_Languages their_target ON their_target.user_id = their_native.user_id
    WHERE their_native.is_native = TRUE
      AND their_target.is_native = FALSE
      AND their_native.language_id IN (SELECT language_id FROM User_Languages
                                       WHERE user_id = %(me)s AND is_native = FALSE)
      AND their_target.language_id IN (SELECT language_id FROM User_Languages
                                       WHERE user_id = %(me)s AND is_native = TRUE)
      AND their_native.user_id <> %(me)s
),
overlap AS (
    SELECT other.user_id AS partner_id,
           SUM(EXTRACT(EPOCH FROM (LEAST(mine.end_time, other.end_time)
                                 - GREATEST(mine.start_time, other.start_time))) / 60
              ) AS overlap_minutes
    FROM Availabilities mine
    JOIN Availabilities other
         ON  other.day_of_week = mine.day_of_week
         AND mine.start_time  < other.end_time
         AND other.start_time < mine.end_time
    WHERE mine.user_id = %(me)s
      AND other.user_id <> %(me)s
    GROUP BY other.user_id
)
SELECT u.user_id,
       u.username,
       u.full_name,
       o.overlap_minutes::INT AS overlap_minutes,
       ROUND(LEAST(100, 50 + o.overlap_minutes / 6.0), 2) AS compatibility_score
FROM lang_match l
JOIN overlap o ON o.partner_id = l.partner_id
JOIN Users  u ON u.user_id    = l.partner_id
WHERE u.is_active = TRUE
  AND NOT EXISTS (SELECT 1 FROM Partner_Matches pm
                  WHERE pm.user_id = %(me)s
                    AND pm.partner_user_id = l.partner_id
                    AND pm.status = 'Dismissed')
ORDER BY compatibility_score DESC, u.username
LIMIT 10
"""


@app.route("/users/<int:user_id>/partners")
def partner_discovery(user_id):
    user = db.query("SELECT username, full_name FROM Users WHERE user_id = %s", (user_id,))
    if not user:
        abort(404)
    rows = db.query(PARTNER_DISCOVERY_SQL, {"me": user_id})
    return render_template("table.html", title=f"Recommended partners for {user[0]['full_name']}",
                           subtitle="CQ-03: complementary languages + overlapping weekly availability",
                           rows=rows)



# ------------------------- Ali Alp Gözüküçük -----------------------------
# Reviews (FR-08), Reports (FR-09, FR-10), CQ-05, CQ-06

@app.route("/users/<int:user_id>/reviews")
def user_reviews(user_id):
    """Reviews received by a user + their average (FR-08)."""
    user = db.query("SELECT username, full_name FROM Users WHERE user_id = %s", (user_id,))
    if not user:
        abort(404)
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
    return render_template("table.html", title=f"Reviews of {user[0]['full_name']}",
                           subtitle=f"FR-08 | average {summary['avg_rating']} from {summary['n']} review(s)",
                           rows=rows)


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


@app.route("/reviews/top")
def top_rated():
    """CQ-05: best-rated users with at least 3 reviews."""
    rows = db.query(TOP_RATED_SQL, (10,))
    return render_template("table.html", title="Top-rated users",
                           subtitle="CQ-05: AVG + COUNT + GROUP BY + HAVING COUNT(*) >= 3",
                           rows=rows)


@app.route("/users/<int:user_id>/reports")
def my_reports(user_id):
    """Reports filed by a user (FR-09)."""
    user = db.query("SELECT full_name FROM Users WHERE user_id = %s", (user_id,))
    if not user:
        abort(404)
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
    return render_template("table.html", title=f"Reports filed by {user[0]['full_name']}",
                           subtitle="FR-09", rows=rows)


@app.route("/admin/reports")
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


BOOKING_CONFLICT_SQL = """
SELECT session_id, sender_id, receiver_id, scheduled_start, scheduled_end
FROM Sessions
WHERE status = 'Accepted'
  AND (sender_id IN (%(a)s, %(b)s) OR receiver_id IN (%(a)s, %(b)s))
  AND scheduled_start < %(end)s AND scheduled_end > %(start)s
"""

# Users have no timezone column in the implemented schema, so availability is
# interpreted in a fixed zone (Europe/Istanbul)
UNAVAILABLE_SQL = """
SELECT u.user_id, u.username
FROM Users u
WHERE u.user_id IN (%(a)s, %(b)s)
  AND NOT EXISTS (
      SELECT 1 FROM Availabilities av
      WHERE av.user_id = u.user_id
        AND av.day_of_week = EXTRACT(ISODOW FROM (%(start)s::timestamptz AT TIME ZONE 'Europe/Istanbul'))
        AND av.start_time <= (%(start)s::timestamptz AT TIME ZONE 'Europe/Istanbul')::time
        AND av.end_time   >= (%(end)s::timestamptz   AT TIME ZONE 'Europe/Istanbul')::time)
"""


@app.route("/sessions/check-conflict")
def check_conflict():
    """CQ-06 demo: /sessions/check-conflict?user_a=2&user_b=4&start=2026-12-14T10:00+03&end=2026-12-14T11:00+03
    Session routes should call the same two SQL statements inside their own transaction."""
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



if __name__ == "__main__":
    app.run(debug=True)
