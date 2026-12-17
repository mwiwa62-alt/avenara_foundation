
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)
from werkzeug.security import check_password_hash
from functools import wraps
import sqlite3
import os

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)
app.config["SECRET_KEY"] = os.environ.get(
    "FLASK_SECRET_KEY",
    "avenara-development-key-change-before-deployment"
)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("FLASK_HTTPS", "0") == "1"
)
# VOLUNTEER APPLICATION DATABASE

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DATABASE_FOLDER = os.path.join(
    BASE_DIR,
    "database"
)

os.makedirs(DATABASE_FOLDER, exist_ok=True)

DATABASE_PATH = os.path.join(
    DATABASE_FOLDER,
    "volunteer_applications.db"
)




def initialize_database():
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS volunteer_applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT,
                interest TEXT NOT NULL,
                message TEXT,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        columns = {
            row[1] for row in connection.execute(
                "PRAGMA table_info(volunteer_applications)"
            ).fetchall()
        }

        if "status" not in columns:
            connection.execute("""
                ALTER TABLE volunteer_applications
                ADD COLUMN status TEXT NOT NULL DEFAULT 'Pending'
            """)

        connection.commit()

    finally:
        connection.close()


initialize_database()

def admin_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please sign in to access the administration area.", "error")
            return redirect(url_for("admin_login"))

        return view_function(*args, **kwargs)

    return wrapped_view
   
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        connection = sqlite3.connect(DATABASE_PATH)
        connection.row_factory = sqlite3.Row

        try:
            admin = connection.execute("""
                SELECT id, username, password_hash
                FROM admins
                WHERE username = ?
            """, (username,)).fetchone()

        finally:
            connection.close()

        if admin and check_password_hash(
            admin["password_hash"],
            password
        ):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]

            flash(
    "Welcome to the administration dashboard.",
    "admin_success"
)

            return redirect(url_for("admin_dashboard"))

        flash("Invalid username or password.", "error")

    return render_template("admin_login.html")

@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
         
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        applications = connection.execute("""
            SELECT *
            FROM volunteer_applications
            ORDER BY submitted_at DESC
        """).fetchall()

    finally:
        connection.close()

    return render_template(
        "admin_dashboard.html",
        applications=applications
    )
   
@app.route("/admin/application/<int:application_id>")
@admin_required
@admin_required
def admin_application(application_id):

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        application = connection.execute("""
            SELECT *
            FROM volunteer_applications
            WHERE id = ?
        """, (application_id,)).fetchone()

    finally:
        connection.close()

    if application is None:
        flash("Application not found.", "error")
        return redirect(url_for("admin_dashboard"))

    return render_template(
        "admin_application.html",
        application=application
    )

@app.route(
    "/admin/application/<int:application_id>/status",
    methods=["POST"]
)
@admin_required
def update_application_status(application_id):

    status = request.form.get("status", "").strip()

    allowed_statuses = {
        "Pending",
        "Under Review",
        "Accepted",
        "Declined"
    }

    if status not in allowed_statuses:
        flash("Invalid application status.", "error")
        return redirect(
            url_for("admin_application", application_id=application_id)
        )

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.execute("""
            UPDATE volunteer_applications
            SET status = ?
            WHERE id = ?
        """, (status, application_id))

        connection.commit()

        if cursor.rowcount == 0:
            flash("Application not found.", "error")
            return redirect(url_for("admin_dashboard"))

    finally:
        connection.close()

    flash("Application status updated successfully.", "success")

    return redirect(
        url_for("admin_application", application_id=application_id)
    )


@app.route("/admin/logout")
@admin_required
def admin_logout():

    session.clear()

    flash("You have been signed out successfully.", "success")

    return redirect(url_for("admin_login"))



@app.route("/")
def home():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/programs")
def programs():
    return render_template("programs.html")


@app.route("/volunteer", methods=["GET", "POST"])
def volunteer():

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        interest = request.form.get("interest", "").strip()
        message = request.form.get("message", "").strip()

        if not full_name or not email or not interest:
            flash("Please complete all required fields.", "error")
            return redirect(url_for("volunteer") + "#volunteer-form")

        if len(full_name) > 120 or len(email) > 254 or len(phone) > 30 or len(message) > 2000:
            flash("Some information is too long. Please review your entries.", "error")
            return redirect(url_for("volunteer") + "#volunteer-form")

        allowed_interests = {
            "healthcare",
            "education",
            "humanitarian",
            "administration",
            "other"
        }

        if interest not in allowed_interests:
            flash("Please select a valid area of interest.", "error")
            return redirect(url_for("volunteer") + "#volunteer-form")

        connection = sqlite3.connect(DATABASE_PATH)

        try:
            connection.execute("""
                INSERT INTO volunteer_applications
                (full_name, email, phone, interest, message)
                VALUES (?, ?, ?, ?, ?)
            """, (full_name, email, phone, interest, message))

            connection.commit()

        finally:
            connection.close()

        flash(
            "Thank you! Your expression of interest has been received.",
            "success"
        )

        return redirect(url_for("volunteer"))

    return render_template("volunteer.html")


@app.route("/donate")
def donate():
    return render_template("donate.html")

print(app.url_map)
if __name__ == "__main__":
    app.run(debug=True, port=5000)
