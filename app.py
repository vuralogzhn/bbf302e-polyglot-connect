"""PolyGlot Connect - Flask application (BBF 302E Database Systems, Fall 2026)."""
import os

from flask import Flask, abort, render_template

import db

try:  # load DATABASE_URL / SECRET_KEY from a local .env file if present
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")
app.teardown_appcontext(db.close_db)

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

from routes.users import users_bp
from routes.sessions import sessions_bp

app.register_blueprint(users_bp)
app.register_blueprint(sessions_bp)

if __name__ == "__main__":
    app.run(debug=True)
