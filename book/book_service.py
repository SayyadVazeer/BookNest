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
    return jsonify({"status": "ok", "service": "books"}), 200


@app.route("/books", methods=["GET"])
def list_books():
    query = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip()

    sql = """
        SELECT b.id, b.title, b.author, b.category, b.description, b.total_copies,
               b.total_copies - COUNT(br.id) AS available
        FROM books b
        LEFT JOIN borrow_records br
               ON br.book_id = b.id AND br.returned_at IS NULL
    """
    conditions = []
    params = []

    if query:
        conditions.append("(b.title LIKE %s OR b.author LIKE %s)")
        like = f"%{query}%"
        params.extend([like, like])
    if category:
        conditions.append("b.category = %s")
        params.append(category)
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)

    sql += " GROUP BY b.id ORDER BY b.title"

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, tuple(params))
        books = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    return jsonify(books), 200


if __name__ == "__main__":
    wait_for_db()
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5002")),
        debug=os.getenv("FLASK_DEBUG") == "1",
    )
