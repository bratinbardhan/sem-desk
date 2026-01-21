from flask import Flask, jsonify, render_template, request
from db import DEFAULT_DB, get_conn, init_db

app = Flask(__name__)
init_db()


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/subjects")
def list_subjects():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM subjects ORDER BY code").fetchall()
    return jsonify([dict(r) for r in rows])


@app.post("/api/subjects")
def add_subject():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    name = (data.get("name") or "").strip()
    credits = float(data.get("credits", 3.0))
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO subjects (code, name, credits) VALUES (?, ?, ?)",
            (code, name, credits),
        )
        row = conn.execute("SELECT * FROM subjects WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201


if __name__ == "__main__":
    app.run(debug=True)
