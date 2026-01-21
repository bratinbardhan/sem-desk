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


if __name__ == "__main__":
    app.run(debug=True)
