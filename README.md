# sem-desk

Local-first semester planner built with Flask, SQLite, and vanilla JavaScript.

Features:
- Subject attendance tracker with 75% recovery / safe-skip calculations and single-click undo
- Slide-over syllabus unit checklist per subject (cascades cleanly on delete)
- Deadline tracker with pending/done filters and overdue highlights
- Credit-weighted SGPA estimator (O/E/A/B/C/D/F scale)
- CSV attendance export, JSON backup, keyboard shortcuts (`/` search, `Esc` close), and print view

Run locally:
    pip install -r requirements.txt
    python seed.py
    python run.py

Run tests:
    python -m unittest discover -s tests -v
