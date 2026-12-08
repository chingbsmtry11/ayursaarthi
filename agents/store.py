"""Small SQLite store for the demo patient journey (M1 -> M2 -> M3 -> M4).

Synthetic demo patients only: no login, no real patient data. The database lives in
data/runtime/ayursaarthi.db (git-ignored). Delete that file to reset the demo.
"""
import json
import os
import sqlite3
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.getenv("AYUR_DB", ROOT / "data" / "runtime" / "ayursaarthi.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
  id TEXT PRIMARY KEY, label TEXT, age_band TEXT, sex TEXT,
  complaint TEXT, department TEXT, prescription TEXT, created REAL);
CREATE TABLE IF NOT EXISTS intakes (
  id INTEGER PRIMARY KEY AUTOINCREMENT, patient_id TEXT, created REAL,
  answers TEXT, tendencies TEXT, flags TEXT, summary TEXT,
  status TEXT DEFAULT 'awaiting_vaidya', vaidya_prakriti TEXT, vaidya_note TEXT, reviewed REAL);
CREATE TABLE IF NOT EXISTS checkins (
  id INTEGER PRIMARY KEY AUTOINCREMENT, patient_id TEXT, day TEXT, created REAL,
  symptom_score INTEGER, adherence TEXT, diet TEXT, sleep_hours REAL, note TEXT, alerts TEXT);
CREATE TABLE IF NOT EXISTS alert_rules (
  patient_id TEXT PRIMARY KEY, rise_threshold INTEGER, missed_doses INTEGER,
  max_score INTEGER, min_sleep REAL, set_by TEXT, updated REAL);
"""


def conn():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c


def upsert_patient(pid, **fields):
    c = conn()
    row = c.execute("SELECT id FROM patients WHERE id=?", (pid,)).fetchone()
    if row:
        if fields:
            sets = ", ".join(f"{k}=?" for k in fields)
            c.execute(f"UPDATE patients SET {sets} WHERE id=?", (*fields.values(), pid))
    else:
        cols = ["id", "created"] + list(fields)
        c.execute(f"INSERT INTO patients ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                  (pid, time.time(), *fields.values()))
    c.commit()
    return get_patient(pid)


def get_patient(pid):
    r = conn().execute("SELECT * FROM patients WHERE id=?", (pid,)).fetchone()
    return dict(r) if r else None


def list_patients():
    return [dict(r) for r in conn().execute("SELECT * FROM patients ORDER BY created DESC")]


def save_intake(pid, answers, tendencies, flags, summary):
    c = conn()
    cur = c.execute("INSERT INTO intakes (patient_id, created, answers, tendencies, flags, summary) "
                    "VALUES (?,?,?,?,?,?)", (pid, time.time(), json.dumps(answers), json.dumps(tendencies),
                                             json.dumps(flags), json.dumps(summary, ensure_ascii=False)))
    c.commit()
    return cur.lastrowid


def _intake(r):
    d = dict(r)
    for k in ("answers", "tendencies", "flags", "summary"):
        d[k] = json.loads(d[k]) if d[k] else None
    return d


def latest_intake(pid):
    r = conn().execute("SELECT * FROM intakes WHERE patient_id=? ORDER BY id DESC LIMIT 1", (pid,)).fetchone()
    return _intake(r) if r else None


def list_intakes(status=None):
    q = "SELECT * FROM intakes" + (" WHERE status=?" if status else "") + " ORDER BY id DESC"
    return [_intake(r) for r in conn().execute(q, (status,) if status else ())]


def review_intake(intake_id, decision, prakriti, note):
    c = conn()
    c.execute("UPDATE intakes SET status=?, vaidya_prakriti=?, vaidya_note=?, reviewed=? WHERE id=?",
              (decision, prakriti, note, time.time(), intake_id))
    c.commit()


def save_checkin(pid, day, score, adherence, diet, sleep, note, alerts):
    c = conn()
    c.execute("INSERT INTO checkins (patient_id, day, created, symptom_score, adherence, diet, sleep_hours, note, alerts) "
              "VALUES (?,?,?,?,?,?,?,?,?)", (pid, day, time.time(), score, adherence, diet, sleep, note,
                                             json.dumps(alerts, ensure_ascii=False)))
    c.commit()


def list_checkins(pid):
    rows = conn().execute("SELECT * FROM checkins WHERE patient_id=? ORDER BY day, id", (pid,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["alerts"] = json.loads(d["alerts"]) if d["alerts"] else []
        out.append(d)
    return out


def set_alert_rules(pid, rise, missed, max_score, min_sleep, set_by="Vaidya"):
    c = conn()
    c.execute("INSERT OR REPLACE INTO alert_rules VALUES (?,?,?,?,?,?,?)",
              (pid, rise, missed, max_score, min_sleep, set_by, time.time()))
    c.commit()


def get_alert_rules(pid):
    r = conn().execute("SELECT * FROM alert_rules WHERE patient_id=?", (pid,)).fetchone()
    return dict(r) if r else None
