from flask import Blueprint, render_template, request, redirect, session, url_for
from db import get_db

booking_bp = Blueprint("booking", __name__)

@booking_bp.route("/booking/<int:companion_id>", methods=["GET", "POST"])
def booking(companion_id):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        conn = get_db()
        conn.execute("""
            INSERT INTO bookings (user_id, companion_id, date, time, location, message)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"], companion_id,
            request.form["date"], request.form["time"],
            request.form["location"], request.form["message"]
        ))
        conn.commit()
        conn.close()
        return redirect(url_for("companions.companions"))

    conn = get_db()
    companion = conn.execute(
        "SELECT * FROM companions WHERE id = ?", (companion_id,)
    ).fetchone()
    conn.close()
    return render_template("booking.html", companion=companion)