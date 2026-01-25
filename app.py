import sqlite3
from flask import Flask, jsonify, render_template, request
from calc import attendance_status
from db import DEFAULT_DB, get_conn, init_db

app = Flask(__name__)
init_db()


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


def enrich_subject(row):
    item = dict(row)
    item.update(attendance_status(item["attended"], item["total_classes"]))
    return item


@app.get("/api/subjects")
def list_subjects():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM subjects ORDER BY code").fetchall()
    return jsonify([enrich_subject(r) for r in rows])


@app.post("/api/subjects")
def add_subject():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    name = (data.get("name") or "").strip()
    if not code or not name:
        return jsonify({"error": "code and name are required"}), 400
    try:
        credits = float(data.get("credits", 3.0))
    except (TypeError, ValueError):
        return jsonify({"error": "credits must be a number"}), 400
    if credits <= 0 or credits > 10:
        return jsonify({"error": "credits must be between 0.5 and 10"}), 400
    try:
        with get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO subjects (code, name, credits) VALUES (?, ?, ?)",
                (code, name, credits),
            )
            row = conn.execute("SELECT * FROM subjects WHERE id = ?", (cur.lastrowid,)).fetchone()
    except sqlite3.IntegrityError:
        return jsonify({"error": "subject code already exists"}), 409
    return jsonify(dict(row)), 201


if __name__ == "__main__":
    app.run(debug=True)
