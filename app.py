import os
from datetime import date, datetime, timedelta

import requests
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-change-me")

AUTH_URL = os.getenv("AUTH_URL", "http://localhost:5001")
BOOK_URL = os.getenv("BOOK_URL", "http://localhost:5002")
BORROW_URL = os.getenv("BORROW_URL", "http://localhost:5003")
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "8"))

CATEGORIES = ["Software", "DevOps", "Productivity", "History", "Psychology", "Fiction"]
LOAN_DAYS = 14


def call(method, url, **kwargs):
    """Call a BookNest service. Returns (response, error_message)."""
    try:
        return requests.request(method, url, timeout=REQUEST_TIMEOUT, **kwargs), None
    except requests.RequestException:
        return None, "BookNest cannot reach its services right now. Please try again in a moment."


def payload(response):
    try:
        return response.json()
    except ValueError:
        return {}


def service_message(response, fallback):
    message = payload(response).get("message")
    return message if isinstance(message, str) and message else fallback


def login_required():
    if not session.get("user_id"):
        flash("Please sign in to continue.", "info")
        return redirect(url_for("signin"))
    return None


def decorate_loans(records):
    """Add display-only due dates to borrow records."""
    today = date.today()
    for record in records:
        try:
            borrowed = datetime.strptime(record["borrowed_on"], "%Y-%m-%d").date()
        except (KeyError, TypeError, ValueError):
            borrowed = today
        due = borrowed + timedelta(days=LOAN_DAYS)
        record["due_on"] = due.strftime("%b %d, %Y")
        record["days_left"] = (due - today).days
        record["overdue"] = record["days_left"] < 0
    return records


@app.route("/")
def home():
    if session.get("user_id"):
        return redirect(url_for("books"))
    return render_template("landing.html")


@app.route("/health")
def health():
    return {"status": "ok", "service": "frontend"}, 200


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if session.get("user_id"):
        return redirect(url_for("books"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in every field.", "error")
        elif len(password) < 6:
            flash("Choose a password with at least 6 characters.", "error")
        else:
            response, error = call(
                "POST",
                f"{AUTH_URL}/signup",
                json={"name": name, "email": email, "password": password},
            )
            if error:
                flash(error, "error")
            elif response.status_code == 201:
                flash("Account created. Sign in to start reading.", "success")
                return redirect(url_for("signin"))
            elif response.status_code == 409:
                flash("That email is already registered. Try signing in instead.", "error")
            else:
                flash(service_message(response, "We could not create your account."), "error")

    return render_template("signup.html")


@app.route("/signin", methods=["GET", "POST"])
def signin():
    if session.get("user_id"):
        return redirect(url_for("books"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Enter your email and password to continue.", "error")
        else:
            response, error = call(
                "POST",
                f"{AUTH_URL}/signin",
                json={"email": email, "password": password},
            )
            if error:
                flash(error, "error")
            elif response.status_code == 200:
                user = payload(response)
                session.clear()
                session["user_id"] = user.get("user_id")
                session["name"] = user.get("name", "Reader")
                flash(f"Welcome back, {session['name'].split()[0]}!", "success")
                return redirect(url_for("books"))
            else:
                flash("Email or password is incorrect.", "error")

    return render_template("signin.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("home"))


@app.route("/books")
def books():
    guard = login_required()
    if guard:
        return guard

    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    response, error = call(
        "GET",
        f"{BOOK_URL}/books",
        params={"q": query, "category": category},
    )

    book_list = []
    if error:
        flash(error, "error")
    elif response.status_code == 200:
        book_list = payload(response)
    else:
        flash("The catalog is unavailable right now.", "error")

    return render_template(
        "books.html",
        books=book_list if isinstance(book_list, list) else [],
        query=query,
        category=category,
        categories=CATEGORIES,
    )


@app.route("/borrow/<int:book_id>", methods=["POST"])
def borrow(book_id):
    guard = login_required()
    if guard:
        return guard

    response, error = call(
        "POST",
        f"{BORROW_URL}/borrow",
        json={"user_id": session["user_id"], "book_id": book_id},
    )
    if error:
        flash(error, "error")
    elif response.status_code == 201:
        flash("Borrowed! It is now on your shelf.", "success")
    else:
        flash(service_message(response, "We could not borrow that book."), "error")
    return redirect(url_for("books"))


@app.route("/return/<int:record_id>", methods=["POST"])
def return_book(record_id):
    guard = login_required()
    if guard:
        return guard

    response, error = call(
        "POST",
        f"{BORROW_URL}/return/{record_id}",
        json={"user_id": session["user_id"]},
    )
    if error:
        flash(error, "error")
    elif response.status_code == 200:
        flash("Returned. Thanks for bringing it back!", "success")
    else:
        flash(service_message(response, "We could not return that book."), "error")
    return redirect(url_for("mybooks"))


@app.route("/mybooks")
def mybooks():
    guard = login_required()
    if guard:
        return guard

    response, error = call("GET", f"{BORROW_URL}/mybooks/{session['user_id']}")
    records = []
    if error:
        flash(error, "error")
    elif response.status_code == 200:
        data = payload(response)
        if isinstance(data, list):
            records = decorate_loans(data)
    else:
        flash("Your shelf could not be loaded right now.", "error")

    return render_template("mybooks.html", records=records)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG") == "1",
    )
