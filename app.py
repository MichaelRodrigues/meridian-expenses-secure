"""
Meridian Expenses — staff expense portal.

*** INTENTIONALLY VULNERABLE. TEACHING ARTEFACT. ***
Issued for CCT MSc Cybersecurity, Secure Programming and Scripting, CA1.
Do not deploy. Do not expose beyond localhost. Contains no real data.

There are more than six distinct, independently exploitable defects in this
file and its siblings. They are not marked.
"""
import csv
import hashlib
import hmac
import io
import os
import pickle
import re
import sqlite3

from flask import (Flask, g, redirect, render_template, request, session,
                   send_file, url_for)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

secret_key = os.environ.get("FLASK_SECRET_KEY")
if not secret_key:
    raise RuntimeError("FLASK_SECRET_KEY environment variable is required")
app.secret_key = secret_key
DB = os.path.abspath(
    os.environ.get(
        "DATABASE_PATH",
        os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "expenses.db"
        )
    )
)


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close(_exc):
    d = g.pop("db", None)
    if d is not None:
        d.close()


def verify_password(stored_hash, password):
    if stored_hash.startswith("scrypt:"):
        return check_password_hash(stored_hash, password), False

    # Transitional compatibility: verifies legacy MD5 hashes only.
    # Successful authentication immediately upgrades the stored hash to scrypt.
    # Remove this path after all remaining legacy accounts have migrated.
    legacy_hash = hashlib.md5(password.encode()).hexdigest()  # nosec B324
    return hmac.compare_digest(stored_hash, legacy_hash), True


@app.route("/", methods=["GET"])
def index():
    if "uid" not in session:
        return redirect(url_for("login"))
    rows = db().execute(
        "SELECT * FROM claims WHERE user_id = ? ORDER BY id DESC",
        (session["uid"],)
    ).fetchall()
    return render_template("index.html", claims=rows, user=session.get("name"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        u = request.form.get("username", "")
        p = request.form.get("password", "")
        row = db().execute(
            "SELECT id, name, role, password FROM users WHERE username = ?",
            (u,)
        ).fetchone()
        if row:
            valid, needs_rehash = verify_password(row["password"], p)
            if valid:
                if needs_rehash:
                    new_hash = generate_password_hash(p, method="scrypt")
                    db().execute(
                        "UPDATE users SET password = ? "
                        "WHERE id = ? AND password = ?",
                        (new_hash, row["id"], row["password"])
                    )
                    db().commit()
                session["uid"] = row["id"]
                session["name"] = row["name"]
                session["role"] = row["role"]
                return redirect(url_for("index"))
        error = "Invalid username or password."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/claim/<int:cid>")
def claim(cid):
    if "uid" not in session:
        return redirect(url_for("login"))
    row = db().execute(
        "SELECT * FROM claims WHERE id = ? AND user_id = ?",
        (cid, session["uid"])
    ).fetchone()
    if row is None:
        return "Not found", 404
    return render_template("claim.html", c=row)


@app.route("/claim/new", methods=["POST"])
def new_claim():
    if "uid" not in session:
        return redirect(url_for("login"))
    db().execute(
        "INSERT INTO claims (user_id, merchant, amount, note, status) "
        "VALUES (?,?,?,?,'pending')",
        (session.get("uid"), request.form.get("merchant"),
         request.form.get("amount"), request.form.get("note")))
    db().commit()
    return redirect(url_for("index"))


@app.route("/receipt")
def receipt():
    name = request.args.get("f", "")
    if not re.fullmatch(r"claim-\d+\.txt", name):
        return "Not found", 404
    receipt_dir = os.path.realpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "receipts")
    )
    path = os.path.realpath(os.path.join(receipt_dir, name))
    if os.path.commonpath((receipt_dir, path)) != receipt_dir:
        return "Not found", 404
    if not os.path.isfile(path):
        return "Not found", 404
    return send_file(path)


@app.route("/export")
def export():
    month = request.args.get("month", "2026-09")
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
        return "Invalid month format", 400
    rows = db().execute(
        "SELECT * FROM claims"
    ).fetchall()
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerows(rows)
    csv_data = io.BytesIO(output.getvalue().encode("utf-8"))
    return send_file(
        csv_data,
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"expenses-{month}.csv"
    )


@app.route("/admin/users")
def admin_users():
    if "uid" not in session:
        return redirect(url_for("login"))
    user = db().execute(
        "SELECT role FROM users WHERE id = ?",
        (session["uid"],)
    ).fetchone()
    if user is None:
        session.clear()
        return redirect(url_for("login"))
    if user["role"] != "admin":
        return "Forbidden", 403
    rows = db().execute(
        "SELECT id, username, name, role FROM users"
    ).fetchall()
    return render_template("admin.html", users=rows)


@app.route("/prefs", methods=["POST"])
def prefs():
    blob = request.form.get("prefs", "")
    data = pickle.loads(bytes.fromhex(blob))
    session["prefs"] = data
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
