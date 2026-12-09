"""PolyGlot Connect - Flask application (BBF 302E Database Systems, Fall 2026)."""
import os

from flask import Flask, abort, render_template
from routes.languages import languages_bp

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


# Availabilities, Partner_Matches and CQ-03 routes - Oğuzhan Vural
from routes.matching import matching_bp  # noqa: E402

app.register_blueprint(matching_bp)


if __name__ == "__main__":
    app.run(debug=True)
