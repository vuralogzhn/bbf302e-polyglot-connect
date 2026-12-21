"""Users, Roles, and Admin Reporting Statistics routes - Ahmet Bozbuğa (FR-01, FR-10, CQ-01).

Raw, parameterized SQL only, executed through db.query() / db.execute().
"""
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from psycopg import errors
from werkzeug.security import check_password_hash, generate_password_hash

import db

users_bp = Blueprint("users", __name__)


@users_bp.before_request
def require_owner():
    if request.path.startswith("/admin/"):
        return None
    owner_id = (request.view_args or {}).get("user_id")
    if owner_id is None:
        return None
    if session.get("user_id") is None:
        flash("Please log in to see this page.", "error")
        return redirect(url_for("users.login"))
    if session.get("role") == "Admin" and request.method == "GET":
        return None
    if session.get("user_id") != owner_id:
        abort(403)
    return None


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
    "Asia/Shanghai",
]

DB_ERRORS = (
    (errors.UniqueViolation, "This username or email is already registered."),
    (errors.ForeignKeyViolation, "Referenced record does not exist or cannot be removed directly."),
    (errors.CheckViolation, "A field value violated a database constraint."),
    (errors.NotNullViolation, "All required fields must be filled."),
    (errors.StringDataRightTruncation, "One of the entered values is too long."),
)

# --------------------------------------------------------------------------- SQL
# CQ-01: Admin reporting statistics
CQ01_STATUS_COUNTS_SQL = """
SELECT
    s.status,
    COUNT(r.report_id) AS report_count
FROM (
    VALUES ('Open'), ('Under Review'), ('Resolved'), ('Dismissed')
) AS s(status)
LEFT JOIN Reports r ON r.status = s.status
GROUP BY s.status
ORDER BY report_count DESC, s.status ASC
"""

CQ01_TOP_REPORTED_USERS_SQL = """
SELECT
    u.user_id,
    u.username,
    u.full_name,
    u.is_active,
    COUNT(rep.report_id) AS report_count,
    COUNT(CASE WHEN rep.status IN ('Open', 'Under Review') THEN 1 END) AS unresolved_reports,
    rev_stats.avg_rating,
    COALESCE(rev_stats.review_count, 0) AS review_count
FROM Users u
JOIN Reports rep ON rep.reported_id = u.user_id
LEFT JOIN (
    SELECT
        reviewee_id,
        ROUND(AVG(rating)::NUMERIC, 2) AS avg_rating,
        COUNT(*) AS review_count
    FROM Reviews
    GROUP BY reviewee_id
) AS rev_stats ON rev_stats.reviewee_id = u.user_id
GROUP BY u.user_id, u.username, u.full_name, u.is_active, rev_stats.avg_rating, rev_stats.review_count
HAVING COUNT(rep.report_id) >= 1
ORDER BY report_count DESC, unresolved_reports DESC, u.username ASC
LIMIT 5
"""


def friendly_error(exc):
    for cls, message in DB_ERRORS:
        if isinstance(exc, cls):
            return message
    return None


def get_user_or_404(user_id):
    rows = db.query(
        """SELECT u.user_id, u.username, u.email, u.full_name, u.bio,
                  u.timezone, u.is_active, u.created_at, r.role_name
           FROM Users u
           JOIN Roles r ON r.role_id = u.role_id
           WHERE u.user_id = %s""",
        (user_id,),
    )
    if not rows:
        abort(404)
    return rows[0]


# ------------------------------------------------------- FR-01: Auth (Register / Login / Logout)
@users_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        full_name = request.form.get("full_name", "").strip()
        bio = request.form.get("bio", "").strip() or None
        timezone = request.form.get("timezone", "Europe/Istanbul").strip() or "UTC"

        if not username or not email or not password or not full_name:
            flash("Username, email, full name, and password are required.", "error")
            return render_template("register.html", timezones=COMMON_TIMEZONES)

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "error")
            return render_template("register.html", timezones=COMMON_TIMEZONES)

        password_hash = generate_password_hash(password)
        try:
            rows = db.execute(
                """INSERT INTO Users (role_id, username, email, password_hash, full_name, bio, timezone)
                   SELECT r.role_id, %(username)s, %(email)s, %(pw)s, %(name)s, %(bio)s, %(tz)s
                   FROM Roles r
                   WHERE r.role_name = 'User'
                   RETURNING user_id, username, full_name""",
                {
                    "username": username,
                    "email": email,
                    "pw": password_hash,
                    "name": full_name,
                    "bio": bio,
                    "tz": timezone,
                },
            )
            if not rows:
                flash("Default 'User' role is missing in Roles table.", "error")
                return render_template("register.html", timezones=COMMON_TIMEZONES)

            new_user = rows[0]
            session["user_id"] = new_user["user_id"]
            session["username"] = new_user["username"]
            session["role"] = "User"
            flash(f"Welcome, {new_user['full_name']}! Your account has been created.", "ok")
            return redirect(url_for("users.user_profile", user_id=new_user["user_id"]))
        except Exception as e:
            msg = friendly_error(e)
            if msg is None:
                raise
            flash(msg, "error")

    return render_template("register.html", timezones=COMMON_TIMEZONES)


@users_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        rows = db.query(
            """SELECT u.user_id, u.username, u.full_name, u.password_hash, u.is_active, r.role_name
               FROM Users u
               JOIN Roles r ON r.role_id = u.role_id
               WHERE LOWER(u.email) = %s""",
            (email,),
        )
        if not rows or not check_password_hash(rows[0]["password_hash"], password):
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        user = rows[0]
        if not user["is_active"]:
            flash("This account has been deactivated. Contact an administrator to reactivate.", "error")
            return render_template("login.html")

        session["user_id"] = user["user_id"]
        session["username"] = user["username"]
        session["role"] = user["role_name"]
        flash(f"Logged in as {user['full_name']} ({user['role_name']}).", "ok")
        return redirect(url_for("users.user_profile", user_id=user["user_id"]))

    return render_template("login.html")


@users_bp.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "ok")
    return redirect(url_for("index"))


# ------------------------------------------------------- FR-01: User Profile (Read / Update)
@users_bp.route("/profile")
def my_profile():
    uid = session.get("user_id")
    if not uid:
        flash("Please log in or select a user profile.", "error")
        return redirect(url_for("users.login"))
    return redirect(url_for("users.user_profile", user_id=uid))


@users_bp.route("/users/<int:user_id>/profile")
def user_profile(user_id):
    user = get_user_or_404(user_id)
    stats = db.query(
        """SELECT
               (SELECT COUNT(*) FROM Sessions WHERE sender_id = %(uid)s OR receiver_id = %(uid)s) AS total_sessions,
               (SELECT COUNT(*) FROM Sessions WHERE (sender_id = %(uid)s OR receiver_id = %(uid)s) AND status = 'Completed') AS completed_sessions,
               (SELECT ROUND(AVG(rating)::NUMERIC, 2) FROM Reviews WHERE reviewee_id = %(uid)s) AS avg_rating
        """,
        {"uid": user_id},
    )[0]

    latest_reviews = db.query(
        """SELECT r.review_id,
                  r.session_id,
                  r.rating,
                  r.comment,
                  r.created_at,
                  CASE WHEN reviewer.is_active THEN reviewer.full_name ELSE 'Deleted User' END AS reviewer_name,
                  reviewer.username AS reviewer_username
           FROM Reviews r
           JOIN Users reviewer ON reviewer.user_id = r.reviewer_id
           WHERE r.reviewee_id = %s
           ORDER BY r.created_at DESC, r.review_id DESC
           LIMIT 3""",
        (user_id,),
    )

    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        latest_reviews=latest_reviews,
        timezones=COMMON_TIMEZONES,
    )


@users_bp.route("/users/<int:user_id>/profile/update", methods=["POST"])
def update_profile(user_id):
    get_user_or_404(user_id)
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    bio = request.form.get("bio", "").strip() or None
    timezone = request.form.get("timezone", "UTC").strip() or "UTC"
    new_password = request.form.get("new_password", "")

    if not full_name or not email:
        flash("Full name and email are required.", "error")
        return redirect(url_for("users.user_profile", user_id=user_id))

    try:
        if new_password:
            if len(new_password) < 6:
                flash("New password must be at least 6 characters.", "error")
                return redirect(url_for("users.user_profile", user_id=user_id))
            db.execute(
                """UPDATE Users
                   SET full_name = %(name)s,
                       email = %(email)s,
                       bio = %(bio)s,
                       timezone = %(tz)s,
                       password_hash = %(pw)s
                   WHERE user_id = %(uid)s
                   RETURNING user_id""",
                {
                    "name": full_name,
                    "email": email,
                    "bio": bio,
                    "tz": timezone,
                    "pw": generate_password_hash(new_password),
                    "uid": user_id,
                },
            )
        else:
            db.execute(
                """UPDATE Users
                   SET full_name = %(name)s,
                       email = %(email)s,
                       bio = %(bio)s,
                       timezone = %(tz)s
                   WHERE user_id = %(uid)s
                   RETURNING user_id""",
                {
                    "name": full_name,
                    "email": email,
                    "bio": bio,
                    "tz": timezone,
                    "uid": user_id,
                },
            )
        flash("Profile updated successfully.", "ok")
    except Exception as e:
        msg = friendly_error(e)
        if msg is None:
            raise
        flash(msg, "error")

    return redirect(url_for("users.user_profile", user_id=user_id))


# ------------------------------------------------------- FR-10 & CQ-01: Admin Users & Stats
@users_bp.route("/admin/users")
def admin_users():
    if session.get("role") != "Admin":
        abort(403)
    search = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "all")

    conditions = []
    params = {}
    if search:
        conditions.append(
            "(u.username ILIKE %(q)s OR u.full_name ILIKE %(q)s OR u.email ILIKE %(q)s)"
        )
        params["q"] = f"%{search}%"
    if status_filter == "active":
        conditions.append("u.is_active = TRUE")
    elif status_filter == "inactive":
        conditions.append("u.is_active = FALSE")

    where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    users = db.query(
        f"""SELECT u.user_id, u.username, u.email, u.full_name, u.timezone,
                   u.is_active, u.created_at, r.role_id, r.role_name
            FROM Users u
            JOIN Roles r ON r.role_id = u.role_id
            {where_clause}
            ORDER BY u.user_id ASC""",
        params,
    )
    roles = db.query("SELECT role_id, role_name FROM Roles ORDER BY role_id")
    status_counts = db.query(CQ01_STATUS_COUNTS_SQL)
    top_reported = db.query(CQ01_TOP_REPORTED_USERS_SQL)

    return render_template(
        "admin_users.html",
        users=users,
        roles=roles,
        search=search,
        status_filter=status_filter,
        status_counts=status_counts,
        top_reported=top_reported,
    )


@users_bp.route("/admin/users/<int:user_id>/role", methods=["POST"])
def admin_update_role(user_id):
    if session.get("role") != "Admin":
        abort(403)
    role_id = request.form.get("role_id", type=int)
    if role_id is None:
        abort(400)
    try:
        rows = db.execute(
            "UPDATE Users SET role_id = %s WHERE user_id = %s RETURNING user_id",
            (role_id, user_id),
        )
    except Exception as e:
        msg = friendly_error(e)
        if msg is None:
            raise
        flash(msg, "error")
        return redirect(url_for("users.admin_users"))
    if not rows:
        abort(404)
    flash("User role updated.", "ok")
    return redirect(url_for("users.admin_users"))


@users_bp.route("/admin/users/<int:user_id>/toggle-active", methods=["POST"])
def admin_toggle_active(user_id):
    if session.get("role") != "Admin":
        abort(403)
    rows = db.execute(
        """UPDATE Users
           SET is_active = NOT is_active
           WHERE user_id = %s
           RETURNING username, is_active""",
        (user_id,),
    )
    if not rows:
        abort(404)
    state = "activated" if rows[0]["is_active"] else "deactivated"
    flash(f"Account '{rows[0]['username']}' has been {state}.", "ok")
    return redirect(url_for("users.admin_users"))


@users_bp.route("/admin/users/<int:user_id>/delete", methods=["POST"])
def admin_delete_user(user_id):
    """Retention policy (M2 V5):
    - If the user has NO history in Sessions, Messages, Reviews, or Reports -> hard DELETE.
    - If history exists (protected by ON DELETE RESTRICT) -> deactivate & anonymize instead.
    """
    if session.get("role") != "Admin":
        abort(403)
    get_user_or_404(user_id)
    has_history = db.query(
        """SELECT (
               EXISTS (SELECT 1 FROM Sessions WHERE sender_id = %(uid)s OR receiver_id = %(uid)s)
            OR EXISTS (SELECT 1 FROM Messages WHERE sender_id = %(uid)s OR receiver_id = %(uid)s)
            OR EXISTS (SELECT 1 FROM Reviews  WHERE reviewer_id = %(uid)s OR reviewee_id = %(uid)s)
            OR EXISTS (SELECT 1 FROM Reports  WHERE reporter_id = %(uid)s OR reported_id = %(uid)s)
        ) AS has_history""",
        {"uid": user_id},
    )[0]["has_history"]

    if not has_history:
        db.execute("DELETE FROM Users WHERE user_id = %s", (user_id,))
        flash("User had no historical records and was permanently deleted.", "ok")
    else:
        db.execute(
            """UPDATE Users
               SET is_active = FALSE,
                   full_name = 'Deleted User',
                   username = 'deleted_user_' || user_id,
                   email = 'deleted_' || user_id || '@anonymized.local',
                   password_hash = 'ACCOUNT_DELETED',
                   bio = NULL
               WHERE user_id = %s""",
            (user_id,),
        )
        flash(
            "User has historical records (sessions, messages, reviews, or reports), "
            "so the account was deactivated and anonymized instead of deleted.",
            "ok",
        )

    return redirect(url_for("users.admin_users"))