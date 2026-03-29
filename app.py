import csv
import io
import sqlite3
from flask import Flask, Response, jsonify, render_template, request
from calc import GRADE_POINTS, attendance_status, compute_sgpa, required_avg_for_target
from db import DEFAULT_DB, get_conn, init_db


def enrich_subject(row):
    item = dict(row)
    item.update(attendance_status(item["attended"], item["total_classes"]))
    return item


def create_app(db_path=DEFAULT_DB):
    app = Flask(__name__)
    init_db(db_path)

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/api/subjects")
    def list_subjects():
        with get_conn(db_path) as conn:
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
            with get_conn(db_path) as conn:
                cur = conn.execute(
                    "INSERT INTO subjects (code, name, credits) VALUES (?, ?, ?)",
                    (code, name, credits),
                )
                row = conn.execute("SELECT * FROM subjects WHERE id = ?", (cur.lastrowid,)).fetchone()
        except sqlite3.IntegrityError:
            return jsonify({"error": "subject code already exists"}), 409
        return jsonify(enrich_subject(row)), 201

    @app.delete("/api/subjects/<int:sub_id>")
    def delete_subject(sub_id):
        with get_conn(db_path) as conn:
            cur = conn.execute("DELETE FROM subjects WHERE id = ?", (sub_id,))
        if cur.rowcount == 0:
            return jsonify({"error": "subject not found"}), 404
        return jsonify({"deleted": sub_id})

    @app.post("/api/subjects/<int:sub_id>/attend")
    def mark_attendance(sub_id):
        data = request.get_json(silent=True) or {}
        present = bool(data.get("present", True))
        with get_conn(db_path) as conn:
            row = conn.execute("SELECT * FROM subjects WHERE id = ?", (sub_id,)).fetchone()
            if not row:
                return jsonify({"error": "subject not found"}), 404
            new_att = row["attended"] + (1 if present else 0)
            new_tot = row["total_classes"] + 1
            conn.execute(
                "UPDATE subjects SET attended = ?, total_classes = ? WHERE id = ?",
                (new_att, new_tot, sub_id),
            )
            conn.execute(
                "INSERT INTO attendance_log (subject_id, present) VALUES (?, ?)",
                (sub_id, 1 if present else 0),
            )
            updated = conn.execute("SELECT * FROM subjects WHERE id = ?", (sub_id,)).fetchone()
        return jsonify(enrich_subject(updated))

    @app.post("/api/subjects/<int:sub_id>/undo")
    def undo_attendance(sub_id):
        with get_conn(db_path) as conn:
            last = conn.execute(
                "SELECT * FROM attendance_log WHERE subject_id = ? ORDER BY id DESC LIMIT 1",
                (sub_id,),
            ).fetchone()
            if not last:
                return jsonify({"error": "nothing to undo"}), 400
            row = conn.execute("SELECT * FROM subjects WHERE id = ?", (sub_id,)).fetchone()
            new_att = max(0, row["attended"] - (1 if last["present"] else 0))
            new_tot = max(0, row["total_classes"] - 1)
            conn.execute("DELETE FROM attendance_log WHERE id = ?", (last["id"],))
            conn.execute(
                "UPDATE subjects SET attended = ?, total_classes = ? WHERE id = ?",
                (new_att, new_tot, sub_id),
            )
            updated = conn.execute("SELECT * FROM subjects WHERE id = ?", (sub_id,)).fetchone()
        return jsonify(enrich_subject(updated))

    @app.patch("/api/subjects/<int:sub_id>/grade")
    def set_grade(sub_id):
        data = request.get_json(silent=True) or {}
        grade = (data.get("grade") or "").strip().upper()
        if grade and grade not in GRADE_POINTS:
            return jsonify({"error": "invalid grade"}), 400
        with get_conn(db_path) as conn:
            cur = conn.execute("UPDATE subjects SET grade = ? WHERE id = ?", (grade, sub_id))
            if cur.rowcount == 0:
                return jsonify({"error": "subject not found"}), 404
            updated = conn.execute("SELECT * FROM subjects WHERE id = ?", (sub_id,)).fetchone()
        return jsonify(enrich_subject(updated))

    @app.get("/api/sgpa")
    def get_sgpa():
        with get_conn(db_path) as conn:
            rows = [dict(r) for r in conn.execute("SELECT credits, grade FROM subjects").fetchall()]
        return jsonify(compute_sgpa(rows))

    @app.get("/api/sgpa/target")
    def estimate_target_sgpa():
        try:
            target = float(request.args.get("target", "9.0"))
            rem_cr = float(request.args.get("remaining_credits", "0"))
        except ValueError:
            return jsonify({"error": "invalid numbers"}), 400
        with get_conn(db_path) as conn:
            rows = [dict(r) for r in conn.execute("SELECT credits, grade FROM subjects").fetchall()]
        cur = compute_sgpa(rows)
        return jsonify({"current": cur, "estimate": required_avg_for_target(cur["sgpa"], cur["graded_credits"], rem_cr, target)})

    @app.get("/api/subjects/<int:sub_id>/units")
    def list_units(sub_id):
        with get_conn(db_path) as conn:
            rows = conn.execute("SELECT * FROM syllabus_units WHERE subject_id = ? ORDER BY id", (sub_id,)).fetchall()
        return jsonify([dict(r) for r in rows])

    @app.post("/api/subjects/<int:sub_id>/units")
    def add_unit(sub_id):
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        if not title:
            return jsonify({"error": "unit title is required"}), 400
        with get_conn(db_path) as conn:
            if not conn.execute("SELECT id FROM subjects WHERE id = ?", (sub_id,)).fetchone():
                return jsonify({"error": "subject not found"}), 404
            cur = conn.execute("INSERT INTO syllabus_units (subject_id, title) VALUES (?, ?)", (sub_id, title))
            row = conn.execute("SELECT * FROM syllabus_units WHERE id = ?", (cur.lastrowid,)).fetchone()
        return jsonify(dict(row)), 201

    @app.patch("/api/units/<int:unit_id>")
    def toggle_unit(unit_id):
        with get_conn(db_path) as conn:
            row = conn.execute("SELECT * FROM syllabus_units WHERE id = ?", (unit_id,)).fetchone()
            if not row:
                return jsonify({"error": "unit not found"}), 404
            conn.execute("UPDATE syllabus_units SET done = ? WHERE id = ?", (0 if row["done"] else 1, unit_id))
            updated = conn.execute("SELECT * FROM syllabus_units WHERE id = ?", (unit_id,)).fetchone()
        return jsonify(dict(updated))

    @app.delete("/api/units/<int:unit_id>")
    def delete_unit(unit_id):
        with get_conn(db_path) as conn:
            cur = conn.execute("DELETE FROM syllabus_units WHERE id = ?", (unit_id,))
        if cur.rowcount == 0:
            return jsonify({"error": "unit not found"}), 404
        return jsonify({"deleted": unit_id})

    @app.get("/api/deadlines")
    def list_deadlines():
        with get_conn(db_path) as conn:
            rows = conn.execute("SELECT * FROM deadlines ORDER BY done ASC, due_date ASC, id DESC").fetchall()
        return jsonify([dict(r) for r in rows])

    @app.post("/api/deadlines")
    def create_deadline():
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        due_date = (data.get("due_date") or "").strip()
        subject_code = (data.get("subject_code") or "GEN").strip().upper()
        kind = (data.get("kind") or "assignment").strip().lower()
        if not title or not due_date:
            return jsonify({"error": "title and due_date required"}), 400
        with get_conn(db_path) as conn:
            cur = conn.execute(
                "INSERT INTO deadlines (subject_code, title, due_date, kind) VALUES (?, ?, ?, ?)",
                (subject_code, title, due_date, kind),
            )
            row = conn.execute("SELECT * FROM deadlines WHERE id = ?", (cur.lastrowid,)).fetchone()
        return jsonify(dict(row)), 201

    @app.patch("/api/deadlines/<int:dl_id>")
    def toggle_deadline(dl_id):
        with get_conn(db_path) as conn:
            row = conn.execute("SELECT * FROM deadlines WHERE id = ?", (dl_id,)).fetchone()
            if not row:
                return jsonify({"error": "deadline not found"}), 404
            conn.execute("UPDATE deadlines SET done = ? WHERE id = ?", (0 if row["done"] else 1, dl_id))
            updated = conn.execute("SELECT * FROM deadlines WHERE id = ?", (dl_id,)).fetchone()
        return jsonify(dict(updated))

    @app.delete("/api/deadlines/<int:dl_id>")
    def delete_deadline(dl_id):
        with get_conn(db_path) as conn:
            cur = conn.execute("DELETE FROM deadlines WHERE id = ?", (dl_id,))
        if cur.rowcount == 0:
            return jsonify({"error": "deadline not found"}), 404
        return jsonify({"deleted": dl_id})

    @app.get("/api/export/csv")
    def export_csv():
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["code", "name", "credits", "attended", "total_classes", "pct", "grade"])
        with get_conn(db_path) as conn:
            for r in conn.execute("SELECT * FROM subjects ORDER BY code").fetchall():
                item = enrich_subject(r)
                w.writerow([item["code"], item["name"], item["credits"], item["attended"], item["total_classes"], item["pct"], item["grade"]])
        return Response(
            buf.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=semdesk-attendance.csv"},
        )

    @app.get("/api/export/json")
    def export_json():
        with get_conn(db_path) as conn:
            payload = {
                "subjects": [dict(r) for r in conn.execute("SELECT * FROM subjects ORDER BY id").fetchall()],
                "syllabus_units": [dict(r) for r in conn.execute("SELECT * FROM syllabus_units ORDER BY id").fetchall()],
                "deadlines": [dict(r) for r in conn.execute("SELECT * FROM deadlines ORDER BY id").fetchall()],
            }
        return jsonify(payload)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
