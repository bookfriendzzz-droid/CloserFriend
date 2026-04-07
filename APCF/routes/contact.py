from flask import Blueprint, render_template, request, redirect, url_for
from db import get_db

contact_bp = Blueprint("contact", __name__)

@contact_bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        conn = get_db()
        conn.execute(
            "INSERT INTO contacts (name, email, message) VALUES (?, ?, ?)",
            (request.form["name"], request.form["email"], request.form["message"])
        )
        conn.commit()
        conn.close()
        return redirect(url_for("contact.contact"))
    return render_template("contact.html")