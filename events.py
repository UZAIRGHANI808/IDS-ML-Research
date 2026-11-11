"""Storage for experimental live predictions, separate from test results."""
from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent / 'live_events.sqlite3'

def initialize_db():
    with sqlite3.connect(DB_PATH, timeout=30) as db:
        db.execute('''CREATE TABLE IF NOT EXISTS live_events (
            id INTEGER PRIMARY KEY, observed_at TEXT NOT NULL, protocol TEXT NOT NULL,
            duration REAL NOT NULL, src_bytes INTEGER NOT NULL, dst_bytes INTEGER NOT NULL,
            prediction TEXT NOT NULL)''')

def save_event(observed_at, protocol, duration, src_bytes, dst_bytes, prediction):
    with sqlite3.connect(DB_PATH, timeout=30) as db:
        db.execute('INSERT INTO live_events (observed_at, protocol, duration, src_bytes, dst_bytes, prediction) VALUES (?, ?, ?, ?, ?, ?)',
                   (observed_at, protocol, duration, src_bytes, dst_bytes, prediction))
