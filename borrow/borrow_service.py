import os
import time

import mysql.connector
from flask import Flask, jsonify, request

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
    return jsonify({"status": "ok", "service": "borrow"}), 200


@app.route("/borrow", methods=["POST"])
def borrow_book():
    data = request.get_json(silent=True) or {}
    try:
        user_id = int(data["user_id"])
        book_id = int(data["book_id"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"message": "user_id and book_id are required"}), 400

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()

        cursor.execute("SELECT total_copies FROM books WHERE id = %s FOR UPDATE", (book_id,))
        book = cursor.fetchone()
        if not book:
            conn.rollback()
            return jsonify({"message": "That book does not exist"}), 404

        cursor.execute(
            "SELECT COUNT(*) AS active FROM borrow_records "
            "WHERE book_id = %s AND returned_at IS NULL",
            (book_id,),
        )
        active = cursor.fetchone()["active"]
        if active >= book["total_copies"]:
            conn.rollback()
            return jsonify({"message": "All copies are currently out"}), 409

        cursor.execute(
            "SELECT id FROM borrow_records "
            "WHERE user_id = %s AND book_id = %s AND returned_at IS NULL",
            (user_id, book_id),
        )
        if cursor.fetchone():
            conn.rollback()
            return jsonify({"message": "You already have this book on your shelf"}), 409

        try:
            cursor.execute(
                "INSERT INTO borrow_records (user_id, book_id) VALUES (%s, %s)",
                (user_id, book_id),
            )
        except mysql.connector.IntegrityError:
            conn.rollback()
            return jsonify({"message": "That user does not exist"}), 400
        record_id = cursor.lastrowid
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    return jsonify({"message": "Book borrowed", "record_id": record_id}), 201


@app.route("/mybooks/<int:user_id>", methods=["GET"])
def my_books(user_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT br.id, b.title, b.author, b.category, br.borrowed_at AS borrowed_on
            FROM borrow_records br
            JOIN books b ON b.id = br.book_id
            WHERE br.user_id = %s AND br.returned_at IS NULL
            ORDER BY br.borrowed_at DESC
            """,
            (user_id,),
        )
        records = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    for record in records:
        borrowed = record.get("borrowed_on")
        record["borrowed_on"] = borrowed.strftime("%Y-%m-%d") if borrowed else None

    return jsonify(records), 200


@app.route("/return/<int:record_id>", methods=["POST"])
def return_book(record_id):
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")

    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE borrow_records SET returned_at = NOW() "
            "WHERE id = %s AND user_id = %s AND returned_at IS NULL",
            (record_id, user_id),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return jsonify({"message": "That loan was not found"}), 404
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    return jsonify({"message": "Book returned"}), 200


if __name__ == "__main__":
    wait_for_db()
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5003")),
        debug=os.getenv("FLASK_DEBUG") == "1",
    )
