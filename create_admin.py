
import os
import sqlite3
import getpass

from werkzeug.security import generate_password_hash


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE_FOLDER = os.path.join(BASE_DIR, "database")
DATABASE_PATH = os.path.join(
    DATABASE_FOLDER,
    "volunteer_applications.db"
)


def create_admin():
    os.makedirs(DATABASE_FOLDER, exist_ok=True)

    username = "mulei"

    password = getpass.getpass("Create your admin password: ")
    confirm_password = getpass.getpass("Confirm your password: ")

    if len(password) < 14:
        print("Password must contain at least 14 characters.")
        return

    if password != confirm_password:
        print("Passwords do not match.")
        return

    password_hash = generate_password_hash(password)

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        existing_admin = connection.execute(
            "SELECT id FROM admins WHERE username = ?",
            (username,)
        ).fetchone()

        if existing_admin:
            print("This administrator account already exists.")
            return

        connection.execute("""
            INSERT INTO admins (username, password_hash)
            VALUES (?, ?)
        """, (username, password_hash))

        connection.commit()

        print("Administrator account created successfully.")

    finally:
        connection.close()


if __name__ == "__main__":
    create_admin()
