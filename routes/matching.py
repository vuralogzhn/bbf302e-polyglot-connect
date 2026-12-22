"""Availabilities and Partner_Matches routes - Oğuzhan Vural (FR-04, FR-11, CQ-03).

Raw, parameterized SQL only, executed through db.query() / db.execute().
"""
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from psycopg import errors

import db

matching_bp = Blueprint("matching", __name__)

DAY_NAMES = {1: "Monday", 2: "Tuesday", 3: "Wednesday", 4: "Thursday",
             5: "Friday", 6: "Saturday", 7: "Sunday"}

DB_ERRORS = (
    (errors.ExclusionViolation, "This slot overlaps another slot on the same day."),
    (errors.UniqueViolation, "A slot starting at this time already exists."),
    (errors.CheckViolation, "Invalid slot: the day must be 1-7 and the start time before the end time."),
    (errors.InvalidDatetimeFormat, "Invalid time format."),
    (errors.NotNullViolation, "Day, start time and end time are required."),
)

# --------------------------------------------------------------------------- SQL
# CQ-03: partner discovery. Each user's weekly slots are stored in local time
# (Users.timezone); they are converted to UTC ranges on one reference week
# before comparing, so 18:00 in Istanbul and 18:00 in New York do not match.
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
      -- inactive languages are not offered (M2 feedback)
      AND EXISTS (SELECT 1 FROM Languages l WHERE l.language_id = their_native.language_id AND l.is_active)
      AND EXISTS (SELECT 1 FROM Languages l WHERE l.language_id = their_target.language_id AND l.is_active)
),
utc_slots AS (
    SELECT a.user_id,
           tstzrange(
               ((DATE '2026-01-05' + (a.day_of_week - 1)) + a.start_time) AT TIME ZONE u.timezone,
               ((DATE '2026-01-05' + (a.day_of_week - 1)) + a.end_time)   AT TIME ZONE u.timezone
           ) AS slot
    FROM Availabilities a
    JOIN Users u ON u.user_id = a.user_id
),
-- partner slots are also compared one week earlier / later, so an overlap that
-- crosses the Sunday -> Monday boundary after the UTC conversion is not lost
shifted AS (
    SELECT o.user_id,
           tstzrange(lower(o.slot) + w.shift, upper(o.slot) + w.shift) AS slot
    FROM utc_slots o
    CROSS JOIN (VALUES (INTERVAL '-7 days'), (INTERVAL '0 days'), (INTERVAL '7 days')) AS w(shift)
    WHERE o.user_id <> %(me)s
),
overlap AS (
    SELECT other.user_id AS partner_id,
           SUM(EXTRACT(EPOCH FROM upper(mine.slot * other.slot)
                                - lower(mine.slot * other.slot)) / 60) AS overlap_minutes
    FROM utc_slots mine
    JOIN shifted other ON mine.slot && other.slot
    WHERE mine.user_id = %(me)s
    GROUP BY other.user_id
)
SELECT u.user_id,
       u.username,
       u.full_name,
       u.timezone,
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

# Stores the CQ-03 result in Partner_Matches:
#  - new partners are inserted as 'Recommended',
#  - existing ones get the new score (Saved / Viewed / Dismissed are kept,
#    a previously 'Expired' match becomes 'Recommended' again),
#  - Recommended / Viewed matches that no longer qualify become 'Expired'.
REFRESH_MATCHES_SQL = f"""
WITH results AS (
{PARTNER_DISCOVERY_SQL}
),
upserted AS (
    INSERT INTO Partner_Matches (user_id, partner_user_id, compatibility_score)
    SELECT %(me)s, user_id, compatibility_score FROM results
    ON CONFLICT (user_id, partner_user_id) DO UPDATE
        SET compatibility_score = EXCLUDED.compatibility_score,
            status = CASE WHEN Partner_Matches.status = 'Expired' THEN 'Recommended'
                          ELSE Partner_Matches.status END,
            updated_at = CURRENT_TIMESTAMP
    RETURNING partner_user_id
)
UPDATE Partner_Matches pm
SET status = 'Expired', updated_at = CURRENT_TIMESTAMP
WHERE pm.user_id = %(me)s
  AND pm.status IN ('Recommended', 'Viewed')
  AND pm.partner_user_id NOT IN (SELECT user_id FROM results)
RETURNING pm.partner_user_id
"""


# ----------------------------------------------------------------------- helpers
def get_user_or_404(user_id):
    rows = db.query("SELECT user_id, username, full_name, timezone FROM Users WHERE user_id = %s",
                    (user_id,))
    if not rows:
        abort(404)
    return rows[0]


def friendly_error(exc):
    for cls, message in DB_ERRORS:
        if isinstance(exc, cls):
            return message
    return None


@matching_bp.before_request
def require_owner():
    """Every page of this blueprint belongs to one user (user_id in the URL).
    Not logged in -> login page. Logged in as somebody else -> 403 Forbidden."""
    owner_id = (request.view_args or {}).get("user_id")
    if owner_id is None:
        return None
    current_id = session.get("user_id")
    if current_id is None:
        flash("Please log in to see this page.", "error")
        return redirect(url_for("users.login"))
    if current_id != owner_id:
        abort(403)
    return None


def refresh_matches(user_id):
    """Re-run CQ-03 for the user and store the result (called after slot changes)."""
    db.execute(REFRESH_MATCHES_SQL, {"me": user_id})


# ------------------------------------------------------ FR-04: Availabilities
@matching_bp.route("/users/<int:user_id>/availability")
def user_availability(user_id):
    user = get_user_or_404(user_id)
    slots = db.query(
        """SELECT availability_id, day_of_week,
                  to_char(start_time, 'HH24:MI') AS start_time,
                  to_char(end_time, 'HH24:MI')   AS end_time
           FROM Availabilities
           WHERE user_id = %s
           ORDER BY day_of_week, start_time""",
        (user_id,),
    )
    return render_template("availability.html", user=user, slots=slots, days=DAY_NAMES)


@matching_bp.route("/users/<int:user_id>/availability/add", methods=["POST"])
def add_availability(user_id):
    get_user_or_404(user_id)
    try:
        db.execute(
            # A slot that crosses midnight (e.g. Mon 22:00-01:00) is stored as two
            # slots: Mon 22:00-24:00 and Tue 00:00-01:00. One statement, so both
            # rows are saved or none of them.
            """INSERT INTO Availabilities (user_id, day_of_week, start_time, end_time)
               SELECT s.uid, s.day, s.start_t,
                      CASE WHEN s.end_t < s.start_t THEN TIME '24:00' ELSE s.end_t END
               FROM (SELECT %(uid)s::INT AS uid, %(day)s::INT AS day,
                            %(start)s::TIME AS start_t, %(end)s::TIME AS end_t) AS s
               UNION ALL
               SELECT s.uid, s.day %% 7 + 1, TIME '00:00', s.end_t
               FROM (SELECT %(uid)s::INT AS uid, %(day)s::INT AS day,
                            %(start)s::TIME AS start_t, %(end)s::TIME AS end_t) AS s
               WHERE s.end_t < s.start_t AND s.end_t > TIME '00:00'
               RETURNING availability_id""",
            {"uid": user_id,
             "day": request.form.get("day_of_week", type=int),
             "start": request.form.get("start_time") or None,
             "end": request.form.get("end_time") or None},
        )
        refresh_matches(user_id)
        flash("Slot added. Partner recommendations were updated.", "ok")
    except Exception as e:
        message = friendly_error(e)
        if message is None:
            raise
        flash(message, "error")
    return redirect(url_for("matching.user_availability", user_id=user_id))


@matching_bp.route("/users/<int:user_id>/availability/<int:availability_id>/update",
                   methods=["POST"])
def update_availability(user_id, availability_id):
    # user_id in the WHERE clause: a user can only change his/her own slot.
    # The CHECK and EXCLUDE constraints are checked again for the new values.
    try:
        rows = db.execute(
            """UPDATE Availabilities
               SET day_of_week = %(day)s, start_time = %(start)s,
                   end_time = CASE WHEN %(end)s::TIME = TIME '00:00' THEN TIME '24:00'
                                   ELSE %(end)s::TIME END
               WHERE availability_id = %(aid)s AND user_id = %(uid)s
               RETURNING availability_id""",
            {"aid": availability_id, "uid": user_id,
             "day": request.form.get("day_of_week", type=int),
             "start": request.form.get("start_time") or None,
             "end": request.form.get("end_time") or None},
        )
    except Exception as e:
        message = friendly_error(e)
        if message is None:
            raise
        flash(message, "error")
        return redirect(url_for("matching.user_availability", user_id=user_id))
    if not rows:
        abort(404)
    refresh_matches(user_id)
    flash("Slot updated. Partner recommendations were updated.", "ok")
    return redirect(url_for("matching.user_availability", user_id=user_id))


@matching_bp.route("/users/<int:user_id>/availability/<int:availability_id>/delete",
                   methods=["POST"])
def delete_availability(user_id, availability_id):
    # user_id in the WHERE clause: a user can only delete his/her own slot
    rows = db.execute(
        """DELETE FROM Availabilities
           WHERE availability_id = %(aid)s AND user_id = %(uid)s
           RETURNING availability_id""",
        {"aid": availability_id, "uid": user_id},
    )
    if not rows:
        abort(404)
    refresh_matches(user_id)
    flash("Slot deleted. Partner recommendations were updated.", "ok")
    return redirect(url_for("matching.user_availability", user_id=user_id))


# ------------------------------------------------- FR-11: Partner_Matches + CQ-03
@matching_bp.route("/users/<int:user_id>/partners")
def partner_discovery(user_id):
    user = get_user_or_404(user_id)
    matches = db.query(
        """SELECT pm.partner_user_id, u.username, u.full_name, u.timezone, u.is_active,
                  pm.compatibility_score, pm.status, pm.updated_at
           FROM Partner_Matches pm
           JOIN Users u ON u.user_id = pm.partner_user_id
           WHERE pm.user_id = %s
             AND pm.status NOT IN ('Dismissed', 'Expired')
           ORDER BY pm.compatibility_score DESC, u.username""",
        (user_id,),
    )
    # Saved partners get their own list; they are not repeated in the other two lists.
    saved = [m for m in matches if m["status"] == "Saved"]
    stored = [m for m in matches if m["status"] != "Saved"]
    saved_ids = {m["partner_user_id"] for m in saved}
    live = [p for p in db.query(PARTNER_DISCOVERY_SQL, {"me": user_id})
            if p["user_id"] not in saved_ids]
    return render_template("partners.html", user=user, live=live,
                           stored=stored, saved=saved)


@matching_bp.route("/users/<int:user_id>/partners/refresh", methods=["POST"])
def refresh_partners(user_id):
    get_user_or_404(user_id)
    refresh_matches(user_id)
    flash("Recommendations recalculated.", "ok")
    return redirect(url_for("matching.partner_discovery", user_id=user_id))


@matching_bp.route("/users/<int:user_id>/partners/<int:partner_id>/status", methods=["POST"])
def set_match_status(user_id, partner_id):
    status = request.form.get("status")
    # "Recommended" is used by the "Remove saved" button: the partner goes back
    # to the normal recommendation list.
    if status not in ("Recommended", "Viewed", "Saved", "Dismissed"):
        abort(400)
    rows = db.execute(
        """UPDATE Partner_Matches
           SET status = %(status)s, updated_at = CURRENT_TIMESTAMP
           WHERE user_id = %(uid)s AND partner_user_id = %(pid)s
           RETURNING match_id""",
        {"status": status, "uid": user_id, "pid": partner_id},
    )
    if not rows:
        abort(404)
    if status == "Recommended":
        flash("Partner removed from your saved list.", "ok")
    else:
        flash(f"Recommendation marked as {status}.", "ok")
    return redirect(url_for("matching.partner_discovery", user_id=user_id))


@matching_bp.route("/users/<int:user_id>/partners/<int:partner_id>")
def partner_detail(user_id, partner_id):
    """Partner detail: languages and common weekly times shown in BOTH users'
    local time. Opening the page marks a 'Recommended' match as 'Viewed'."""
    user = get_user_or_404(user_id)
    partner = db.query(
        "SELECT user_id, username, full_name, bio, timezone, is_active FROM Users WHERE user_id = %s",
        (partner_id,),
    )
    if not partner:
        abort(404)
    partner = partner[0]

    db.execute(
        """UPDATE Partner_Matches
           SET status = 'Viewed', updated_at = CURRENT_TIMESTAMP
           WHERE user_id = %(uid)s AND partner_user_id = %(pid)s AND status = 'Recommended'
           RETURNING match_id""",
        {"uid": user_id, "pid": partner_id},
    )
    match = db.query(
        """SELECT compatibility_score, status FROM Partner_Matches
           WHERE user_id = %(uid)s AND partner_user_id = %(pid)s""",
        {"uid": user_id, "pid": partner_id},
    )
    languages = db.query(
        """SELECT l.language_name, ul.proficiency_level, ul.is_native
           FROM User_Languages ul
           JOIN Languages l ON l.language_id = ul.language_id
           WHERE ul.user_id = %s
           ORDER BY ul.is_native DESC, l.language_name""",
        (partner_id,),
    )
    # Common weekly times: both users' slots converted to UTC ranges, intersected,
    # then shown back in each user's own local time.
    common = db.query(
        """WITH utc_slots AS (
               SELECT a.user_id,
                      tstzrange(
                          ((DATE '2026-01-05' + (a.day_of_week - 1)) + a.start_time) AT TIME ZONE u.timezone,
                          ((DATE '2026-01-05' + (a.day_of_week - 1)) + a.end_time)   AT TIME ZONE u.timezone
                      ) AS slot
               FROM Availabilities a
               JOIN Users u ON u.user_id = a.user_id
               WHERE a.user_id IN (%(uid)s, %(pid)s)
           ),
           shifted AS (
               SELECT tstzrange(lower(p.slot) + w.shift, upper(p.slot) + w.shift) AS slot
               FROM utc_slots p
               CROSS JOIN (VALUES (INTERVAL '-7 days'), (INTERVAL '0 days'), (INTERVAL '7 days')) AS w(shift)
               WHERE p.user_id = %(pid)s
           ),
           common AS (
               SELECT m.slot * p.slot AS r
               FROM utc_slots m
               JOIN shifted p ON m.slot && p.slot
               WHERE m.user_id = %(uid)s
           )
           SELECT to_char(lower(r) AT TIME ZONE %(utz)s, 'Dy HH24:MI') || ' - ' ||
                  to_char(upper(r) AT TIME ZONE %(utz)s, 'HH24:MI')      AS my_time,
                  to_char(lower(r) AT TIME ZONE %(ptz)s, 'Dy HH24:MI') || ' - ' ||
                  to_char(upper(r) AT TIME ZONE %(ptz)s, 'HH24:MI')      AS partner_time,
                  (EXTRACT(EPOCH FROM upper(r) - lower(r)) / 60)::INT  AS minutes
           FROM common
           ORDER BY lower(r)""",
        {"uid": user_id, "pid": partner_id,
         "utz": user["timezone"], "ptz": partner["timezone"]},
    )
    return render_template("partner_detail.html", user=user, partner=partner,
                           match=match[0] if match else None,
                           languages=languages, common=common)
