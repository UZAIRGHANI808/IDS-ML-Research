from pathlib import Path
import json
import sqlite3
from flask import Flask, render_template
from events import DB_PATH, initialize_db

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)

@app.route('/')
def home():
    initialize_db()
    with sqlite3.connect(DB_PATH) as db:
        counts = dict(db.execute('SELECT prediction, COUNT(*) FROM live_events GROUP BY prediction'))
        events = db.execute('SELECT observed_at, protocol, duration, src_bytes, dst_bytes, prediction FROM live_events ORDER BY id DESC LIMIT 25').fetchall()
    report_file = BASE_DIR / 'model_report.json'
    report = json.loads(report_file.read_text(encoding='utf-8')) if report_file.exists() else None
    return render_template('index.html', counts=counts, events=events, report=report)

if __name__ == '__main__':
    app.run()
