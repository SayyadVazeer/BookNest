import os
import time

import mysql.connector
from flask import Flask, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "db"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", "root"),
    "database": os.getenv("DB_NAME", "digital_library"),
}


def get_db():
    return mysql.connector.connect(connection_timeout=5, **DB_CONFIG)


def wait_for_db(attempts=30, delay=2):
    for attempt in range(1, attempts + 1):
        try:
            get_db().close()
            print("Database is ready.")
            return
        except mysql.connector.Error as exc:
            print(f"Waiting for database ({attempt}/{attempts}): {exc}")
            time.sleep(delay)
    raise SystemExit("Database did not become ready in time.")


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "auth"}), 200


@app.route("/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or not email or not password:
        return jsonify({"message": "Name, email and password are required"}), 400

    local_part, _, domain = email.partition("@")
    if not local_part or "." not in domain:
        return jsonify({"message": "Enter a valid email address"}), 400

    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            (name, email, generate_password_hash(password)),
        )
        conn.commit()
    except mysql.connector.IntegrityError:
        conn.rollback()
        return jsonify({"message": "Email already registered"}), 409
    finally:
        cursor.close()
        conn.close()

    return jsonify({"message": "User created"}), 201


@app.route("/signin", methods=["POST"])
def signin():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"message": "Email and password are required"}), 400

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, name, password_hash FROM users WHERE email = %s",
            (email,),
        )
        user = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"message": "Invalid credentials"}), 401

    return jsonify({"message": "Login success", "user_id": user["id"], "name": user["name"]}), 200


if __name__ == "__main__":
    wait_for_db()
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5001")),
        debug=os.getenv("FLASK_DEBUG") == "1",
    )
