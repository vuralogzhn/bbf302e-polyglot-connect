"""Languages and User_Languages routes - Cumali Sarı (FR-02, FR-03, CQ-02).

Raw, parameterized SQL only, executed through db.query() / db.execute().


"""
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from psycopg import errors

import db

languages_bp = Blueprint("languages", __name__)

@languages_bp.before_request
def require_owner():
    owner_id = (request.view_args or {}).get("user_id")
    if owner_id is None:
        return None
    if session.get("user_id") is None:
        flash("Please log in to see this page.", "error")
        return redirect(url_for("users.login"))
    if session.get("user_id") != owner_id:
        abort(403)
    return None
LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2", "Native"]

DB_ERRORS = (
    (errors.UniqueViolation, "This value already exists."),
    (errors.ForeignKeyViolation, "The referenced record does not exist or is still in use."),
    (errors.CheckViolation, "The value was rejected by a database rule."),
    (errors.NotNullViolation, "A required field is empty."),
    (errors.StringDataRightTruncation, "A value is too long."),
)


def friendly_error(exc):
    """Message for an integrity error, or None if the error is unexpected."""
    for cls, message in DB_ERRORS:
        if isinstance(exc, cls):
            return message
    return None


def require_admin():
    """Only Admin accounts can manage the supported language catalogue."""
    if session.get("user_id") is None or session.get("role") != "Admin":
        abort(403)


def get_user_or_404(user_id):
    rows = db.query("SELECT user_id, username, full_name FROM Users WHERE user_id = %s", (user_id,))
    if not rows:
        abort(404)
    return rows[0]


# ----------------------------------------------------------- FR-02: Languages (admin)
# FR-02: language catalogue management is restricted to Admin accounts.
@languages_bp.route("/languages")
def list_languages():
    require_admin()
    languages = db.query(
        """
        SELECT l.language_id, l.language_name, l.code, l.is_active,
               COUNT(ul.user_lang_id)                                 AS total_users,
               COUNT(ul.user_lang_id) FILTER (WHERE ul.is_native)     AS native_speakers,
               COUNT(ul.user_lang_id) FILTER (WHERE NOT ul.is_native) AS learners
        FROM Languages l
        LEFT JOIN User_Languages ul ON ul.language_id = l.language_id
        GROUP BY l.language_id
        ORDER BY l.language_name
        """
    )
    return render_template("languages.html", languages=languages)


@languages_bp.route("/languages/add", methods=["POST"])
def add_language():
    require_admin()
    name = request.form.get("language_name", "").strip()
    code = request.form.get("code", "").strip().lower()
    if not name or not code:
        flash("Language name and code are required.", "error")
        return redirect(url_for("languages.list_languages"))
    try:
        db.execute(
            """INSERT INTO Languages (language_name, code)
               VALUES (%(name)s, %(code)s)
               RETURNING language_id""",
            {"name": name, "code": code},
        )
        flash(f"Language '{name}' added.", "ok")
    except Exception as e:
        message = friendly_error(e)
        if message is None:
            raise
        flash(message, "error")
    return redirect(url_for("languages.list_languages"))


@languages_bp.route("/languages/<int:language_id>/update", methods=["POST"])
def update_language(language_id):
    require_admin()
    name = request.form.get("language_name", "").strip()
    code = request.form.get("code", "").strip().lower()
    active = request.form.get("is_active") == "on"
    try:
        rows = db.execute(
            """UPDATE Languages
               SET language_name = %(name)s, code = %(code)s, is_active = %(active)s
               WHERE language_id = %(id)s
               RETURNING language_id""",
            {"name": name, "code": code, "active": active, "id": language_id},
        )
        if not rows:
            abort(404)
        flash("Language updated.", "ok")
    except Exception as e:
        message = friendly_error(e)
        if message is None:
            raise
        flash(message, "error")
    return redirect(url_for("languages.list_languages"))


@languages_bp.route("/languages/<int:language_id>/delete", methods=["POST"])
def delete_language(language_id):
    require_admin()
    """Delete an unused language; deactivate it if users still refer to it
    (ON DELETE RESTRICT protects used languages)."""
    deleted = db.execute(
        """DELETE FROM Languages
           WHERE language_id = %(id)s
             AND NOT EXISTS (SELECT 1 FROM User_Languages ul WHERE ul.language_id = %(id)s)
           RETURNING language_id""",
        {"id": language_id},
    )
    if deleted:
        flash("Language deleted.", "ok")
    else:
        deactivated = db.execute(
            "UPDATE Languages SET is_active = FALSE WHERE language_id = %(id)s RETURNING language_id",
            {"id": language_id},
        )
        if not deactivated:
            abort(404)
        flash("Language is in use, so it was deactivated instead of deleted.", "ok")
    return redirect(url_for("languages.list_languages"))


# ----------------------------------------------------------- FR-03: User_Languages (user)
@languages_bp.route("/users/<int:user_id>/languages")
def user_languages(user_id):
    user = get_user_or_404(user_id)
    mine = db.query(
        """SELECT l.language_id, l.language_name, l.code, ul.proficiency_level, ul.is_native
           FROM User_Languages ul
           JOIN Languages l ON l.language_id = ul.language_id
           WHERE ul.user_id = %(uid)s
           ORDER BY ul.is_native DESC, l.language_name""",
        {"uid": user_id},
    )
    available = db.query(
        """SELECT l.language_id, l.language_name
           FROM Languages l
           WHERE l.is_active
             AND NOT EXISTS (SELECT 1 FROM User_Languages ul
                             WHERE ul.user_id = %(uid)s AND ul.language_id = l.language_id)
           ORDER BY l.language_name""",
        {"uid": user_id},
    )
    return render_template("user_languages.html", user=user, mine=mine,
                           available=available, levels=LEVELS)


def level_from_form():
    """'Native' level <=> is_native = TRUE (same rule as the CHECK constraint)."""
    level = request.form.get("proficiency_level", "")
    if level not in LEVELS:
        abort(400)
    return level, level == "Native"


@languages_bp.route("/users/<int:user_id>/languages/add", methods=["POST"])
def add_user_language(user_id):
    get_user_or_404(user_id)
    level, is_native = level_from_form()
    try:
        rows = db.execute(
            """INSERT INTO User_Languages (user_id, language_id, proficiency_level, is_native)
               SELECT %(uid)s, l.language_id, %(level)s, %(native)s
               FROM Languages l
               WHERE l.language_id = %(lid)s AND l.is_active
               RETURNING user_lang_id""",
            {"uid": user_id, "lid": request.form.get("language_id", type=int),
             "level": level, "native": is_native},
        )
        if rows:
            flash("Language added to the profile.", "ok")
        else:
            flash("This language is not available.", "error")
    except Exception as e:
        message = friendly_error(e)
        if message is None:
            raise
        flash(message, "error")
    return redirect(url_for("languages.user_languages", user_id=user_id))


@languages_bp.route("/users/<int:user_id>/languages/<int:language_id>/update", methods=["POST"])
def update_user_language(user_id, language_id):
    level, is_native = level_from_form()
    try:
        rows = db.execute(
            """UPDATE User_Languages
               SET proficiency_level = %(level)s, is_native = %(native)s
               WHERE user_id = %(uid)s AND language_id = %(lid)s
               RETURNING user_lang_id""",
            {"uid": user_id, "lid": language_id, "level": level, "native": is_native},
        )
        if not rows:
            abort(404)
        flash("Proficiency updated.", "ok")
    except Exception as e:
        message = friendly_error(e)
        if message is None:
            raise
        flash(message, "error")
    return redirect(url_for("languages.user_languages", user_id=user_id))


@languages_bp.route("/users/<int:user_id>/languages/<int:language_id>/delete", methods=["POST"])
def delete_user_language(user_id, language_id):
    rows = db.execute(
        """DELETE FROM User_Languages
           WHERE user_id = %(uid)s AND language_id = %(lid)s
           RETURNING user_lang_id""",
        {"uid": user_id, "lid": language_id},
    )
    if not rows:
        abort(404)
    flash("Language removed from the profile.", "ok")
    return redirect(url_for("languages.user_languages", user_id=user_id))


# ----------------------------------------------------------- CQ-02
CQ02_SQL = """
-- Relational division: users for whom no wanted (language, is_native) pair is missing
WITH wanted (language_id, is_native) AS (
    SELECT * FROM unnest(%(ids)s::int[], %(flags)s::bool[])
)
SELECT u.user_id, u.username, u.full_name,
       STRING_AGG(l.language_name || ' (' || ul.proficiency_level || ')', ', '
                  ORDER BY ul.is_native DESC, l.language_name) AS user_languages
FROM Users u
JOIN User_Languages ul ON ul.user_id = u.user_id
JOIN Languages l       ON l.language_id = ul.language_id
WHERE u.is_active = TRUE
  AND u.user_id IS DISTINCT FROM %(me)s
  AND u.user_id IS DISTINCT FROM %(path_user)s
  AND NOT EXISTS (
        SELECT 1
        FROM wanted w
        WHERE NOT EXISTS (
              SELECT 1
              FROM User_Languages f
              WHERE f.user_id     = u.user_id
                AND f.language_id = w.language_id
                AND f.is_native   = w.is_native))
GROUP BY u.user_id, u.username, u.full_name
ORDER BY u.username
"""


@languages_bp.route("/search/users")
def search_users():
    """CQ-02. Example: /search/users?native=3&learning=1  (native Spanish + learning English)."""
    native = request.args.getlist("native", type=int)
    learning = request.args.getlist("learning", type=int)
    languages = db.query(
        "SELECT language_id, language_name FROM Languages WHERE is_active ORDER BY language_name"
    )
    results = None
    if native or learning:
        results = db.query(
            CQ02_SQL,
            {
                "ids": native + learning,
                "flags": [True] * len(native) + [False] * len(learning),
                "me": session.get("user_id"),
                "path_user": session.get("user_id"),
            },
        )
    return render_template("search_users.html", languages=languages, results=results,
                           native=native, learning=learning,
                           current_user_id=session.get("user_id"))
