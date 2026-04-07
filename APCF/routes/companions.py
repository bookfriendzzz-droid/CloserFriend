from flask import Blueprint, render_template, request, redirect, session, url_for
from db import get_db
import os
from werkzeug.utils import secure_filename

companions_bp = Blueprint("companions", __name__)

UPLOAD_FOLDER = "static/images"
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@companions_bp.route("/")
def index():
    return render_template("index.html")

@companions_bp.route("/about")
def about():
    return render_template("about.html")

@companions_bp.route("/companions")
def companions():
    q      = request.args.get("q", "").strip()
    gender = request.args.get("gender", "")
    city   = request.args.get("city", "")
    age    = request.args.get("age", "")

    conn   = get_db()
    query  = "SELECT * FROM companions WHERE is_approved = 1"
    params = []

    # Search by name, city, bio, interests
    if q:
        query += " AND (name LIKE ? OR city LIKE ? OR interests LIKE ? OR bio LIKE ?)"
        like = f"%{q}%"
        params += [like, like, like, like]

    # Gender filter
    if gender:
        query += " AND gender = ?"
        params.append(gender)

    # City filter
    if city:
        query += " AND city = ?"
        params.append(city)

    # Age range filter
    if age:
        age_map = {
            "18-22": (18, 22),
            "23-27": (23, 27),
            "28-35": (28, 35),
            "36+":   (36, 99),
        }
        if age in age_map:
            lo, hi = age_map[age]
            query += " AND age BETWEEN ? AND ?"
            params += [lo, hi]

    companions = conn.execute(query, params).fetchall()
    conn.close()
    return render_template("companions.html", companions=companions)


@companions_bp.route("/profile/<int:companion_id>")
def profile(companion_id):
    conn = get_db()
    companion = conn.execute(
        "SELECT * FROM companions WHERE id = ?", (companion_id,)
    ).fetchone()
    conn.close()
    if not companion:
        return "Companion not found", 404
    return render_template("profile.html", companion=companion)


@companions_bp.route("/become-companion", methods=["GET", "POST"])
def become_companion():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        name      = request.form["name"]
        age       = request.form["age"]
        gender    = request.form["gender"]
        city      = request.form["city"]
        bio       = request.form["bio"]
        interests = request.form["interests"]
        phone     = request.form["phone"]
        image_filename = "default.jpg"

        # Handle photo upload
        if "image" in request.files:
            file = request.files["image"]
            if file and file.filename != "" and allowed_file(file.filename):
                filename = secure_filename(
                    f"companion_{session['user_id']}_{file.filename}"
                )
                os.makedirs(UPLOAD_FOLDER, exist_ok=True)
                file.save(os.path.join(UPLOAD_FOLDER, filename))
                image_filename = filename

        conn = get_db()
        conn.execute("""
            INSERT INTO companions
                (user_id, name, age, gender, city, bio, interests, phone, image, is_approved)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
        """, (session["user_id"], name, age, gender,
              city, bio, interests, phone, image_filename))
        conn.commit()
        conn.close()
        return redirect(url_for("companions.my_profile"))

    return render_template("become_companion.html")


@companions_bp.route("/my-profile")
def my_profile():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db()
    companion = conn.execute(
        "SELECT * FROM companions WHERE user_id = ?", (session["user_id"],)
    ).fetchone()
    conn.close()
    return render_template("my_profile.html", companion=companion)


@companions_bp.route("/delete-profile/<int:companion_id>", methods=["POST"])
def delete_profile(companion_id):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    conn = get_db()
    # Only owner can delete
    companion = conn.execute(
        "SELECT * FROM companions WHERE id = ? AND user_id = ?",
        (companion_id, session["user_id"])
    ).fetchone()

    if companion:
        # Delete image file if not default
        if companion["image"] != "default.jpg":
            img_path = os.path.join(UPLOAD_FOLDER, companion["image"])
            if os.path.exists(img_path):
                os.remove(img_path)

        conn.execute("DELETE FROM companions WHERE id = ?", (companion_id,))
        conn.commit()

    conn.close()
    return redirect(url_for("companions.index"))