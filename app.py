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


@app.post("/api/subjects/<int:sub_id>/attend")
def mark_attendance(sub_id):
    data = request.get_json(silent=True) or {}
    present = bool(data.get("present", True))
    print("debug attend:", sub_id, present)
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM subjects WHERE id = ?", (sub_id,)).fetchone()
        if not row:
            return jsonify({"error": "subject not found"}), 404
        new_att = row["attended"] + (1 if present else 0)
        new_tot = row["total_classes"] + 1
        conn.execute(
            "UPDATE subjects SET attended = ?, total_classes = ? WHERE id = ?",
            (new_att, new_tot, sub_id),
        )
        updated = conn.execute("SELECT * FROM subjects WHERE id = ?", (sub_id,)).fetchone()
    return jsonify(enrich_subject(updated))


@app.delete("/api/subjects/<int:sub_id>")
def delete_subject(sub_id):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM subjects WHERE id = ?", (sub_id,))
    if cur.rowcount == 0:
        return jsonify({"error": "subject not found"}), 404
    return jsonify({"deleted": sub_id})


if __name__ == "__main__":
    app.run(debug=True)
