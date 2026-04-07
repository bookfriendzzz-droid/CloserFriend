from flask import Blueprint, render_template, request, redirect, session, url_for
from db import get_db

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "admin":
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated

@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    conn = get_db()
    companions = conn.execute("SELECT * FROM companions").fetchall()
    bookings = conn.execute("SELECT * FROM bookings").fetchall()
    users = conn.execute("SELECT * FROM users").fetchall()
    conn.close()
    return render_template("admin/dashboard.html",
                           companions=companions,
                           bookings=bookings,
                           users=users)

@admin_bp.route("/approve/<int:companion_id>")
@admin_required
def approve(companion_id):
    conn = get_db()
    conn.execute("UPDATE companions SET is_approved = 1 WHERE id = ?", (companion_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("admin.dashboard"))