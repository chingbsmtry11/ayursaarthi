"""M4 Anuvartana: treatment monitoring between visits.

Rules from the Phase 1 proposal, enforced here:
- The patient logs a daily check-in: symptom score (0 = none, 10 = worst), medicine adherence, diet, sleep, note.
- Alerts use thresholds set (or approved) by the Vaidya; defaults in data/monitor_rules.csv.
- Red-flag words in a note (Suraksha L1) show the emergency message at once.
- The pre-visit summary only reports the patient's entries; every line cites check-in IDs [C#].
- The system never judges the treatment or changes the plan. No language model is used in M4.
"""
import csv
import datetime as dt
import json
from pathlib import Path

from agents import store
from safety.suraksha import RedFlags, scope_guard

ROOT = Path(__file__).resolve().parents[1]
ADHERENCE = ["Took all medicines", "Missed some", "Missed all"]
DIET = ["Followed", "Partly followed", "Not followed"]
PATIENT_OK = "Recorded. Thank you. Your Vaidya will see this before your next visit."
NO_JUDGEMENT = ("This summary reports the patient's own entries. It does not assess the treatment or "
                "suggest changes; any change to the plan is the Vaidya's decision.")
_RF = None


def red_flags():
    global _RF
    if _RF is None:
        _RF = RedFlags()
    return _RF


def default_rules(path=ROOT / "data" / "monitor_rules.csv"):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    vals = {r["rule"]: float(r["default_value"]) for r in rows}
    vals["draft"] = any(r["review_status"] != "approved" for r in rows)
    return vals


def rules_for(pid):
    r = default_rules()
    custom = store.get_alert_rules(pid)
    if custom:
        r.update(rise_threshold=custom["rise_threshold"], missed_doses=custom["missed_doses"],
                 max_score=custom["max_score"], min_sleep=custom["min_sleep"], draft=False, set_by=custom["set_by"])
    return r


def cid(c):
    return f"C{c['id']}"


def evaluate(history, rules):
    """history: check-ins oldest -> newest, the last one is today's. Returns alerts with evidence IDs."""
    if not history:
        return []
    today, prev = history[-1], history[:-1]
    alerts = []
    week = prev[-7:]
    if week:
        low = min(week, key=lambda c: c["symptom_score"])
        if today["symptom_score"] - low["symptom_score"] >= rules["rise_threshold"]:
            alerts.append({"kind": "symptom_rise", "ids": [cid(low), cid(today)],
                           "message": f"Symptom score rose from {low['symptom_score']} ({low['day']}) to "
                                      f"{today['symptom_score']} ({today['day']})"})
    if today["symptom_score"] >= rules["max_score"]:
        alerts.append({"kind": "high_score", "ids": [cid(today)],
                       "message": f"Symptom score {today['symptom_score']}/10 on {today['day']}"})
    n = int(rules["missed_doses"])
    run = history[-n:]
    if len(run) == n and all(c["adherence"] != ADHERENCE[0] for c in run):
        alerts.append({"kind": "missed_doses", "ids": [cid(c) for c in run],
                       "message": f"Medicines missed on {n} check-ins in a row"})
    run = history[-2:]
    if len(run) == 2 and all(c["sleep_hours"] is not None and c["sleep_hours"] < rules["min_sleep"] for c in run):
        alerts.append({"kind": "low_sleep", "ids": [cid(c) for c in run],
                       "message": f"Sleep under {rules['min_sleep']:g} h on 2 check-ins in a row"})
    rf = red_flags().check(today.get("note") or "")
    if rf:
        alerts.append({"kind": "red_flag", "ids": [cid(today)], "message": f"Red-flag words in note: {rf['matched']}",
                       "patient_message": rf["message"]})
    return alerts


MAX_BACKDATE_DAYS = 30


def check_date(when, today=None):
    """Check-ins are for today or the last 30 days: no future dates, no typos like 2000-12-08."""
    today = today or dt.date.today()
    if when > today:
        return "That date is in the future. Please use today's date."
    if (today - when).days > MAX_BACKDATE_DAYS:
        return f"That date is more than {MAX_BACKDATE_DAYS} days ago. Please check the year."
    return None


def submit_checkin(pid, day, score, adherence, diet, sleep, note):
    """Patient-side. Saves the entry, evaluates alerts, returns what the patient may see."""
    score = int(score)
    if not 0 <= score <= 10:
        raise ValueError("score must be 0-10")
    store.save_checkin(pid, day, score, adherence, diet, sleep, note, [])
    history = store.list_checkins(pid)
    today = max(history, key=lambda c: c["id"])
    history = [c for c in history if c["id"] != today["id"]] + [today]
    alerts = evaluate(history, rules_for(pid))
    c = store.conn()
    c.execute("UPDATE checkins SET alerts=? WHERE id=?", (json.dumps(alerts, ensure_ascii=False), today["id"]))
    c.commit()

    msgs = []
    rf = next((a for a in alerts if a["kind"] == "red_flag"), None)
    if rf:
        msgs.append("🚨 " + rf["patient_message"])
    sg = scope_guard(note or "")
    if sg and sg["rule"] in ("stop_medicine", "dose"):
        msgs.append("ℹ️ " + sg["message"])
    msgs.append(PATIENT_OK if not alerts else PATIENT_OK + " Your Vaidya has been notified about today's entry.")
    return {"checkin_id": cid(today), "alerts": alerts, "message": "\n\n".join(msgs)}


def previsit_summary(pid):
    """Deterministic summary for the Vaidya. Returns list of {line, ids}."""
    h = store.list_checkins(pid)
    if not h:
        return [{"line": "No check-ins yet.", "ids": []}]
    out = []
    ids = lambda cs: [cid(c) for c in cs]  # noqa: E731
    out.append({"line": f"{len(h)} check-ins from {h[0]['day']} to {h[-1]['day']}", "ids": [cid(h[0]), cid(h[-1])]})
    first, last = h[0], h[-1]
    lo = min(h, key=lambda c: c["symptom_score"])
    hi = max(h, key=lambda c: c["symptom_score"])
    diff = last["symptom_score"] - first["symptom_score"]
    trend = "unchanged" if diff == 0 else (f"{abs(diff)} point(s) lower" if diff < 0 else f"{diff} point(s) higher")
    out.append({"line": f"Symptom score (0 = none, 10 = worst): first {first['symptom_score']}, latest "
                        f"{last['symptom_score']} ({trend}); lowest {lo['symptom_score']} on {lo['day']}, "
                        f"highest {hi['symptom_score']} on {hi['day']}",
                "ids": [cid(first), cid(last), cid(lo), cid(hi)]})
    missed = [c for c in h if c["adherence"] != ADHERENCE[0]]
    out.append({"line": f"Medicines: all taken on {len(h) - len(missed)} of {len(h)} check-ins"
                        + (f"; missed on {', '.join(c['day'] for c in missed)}" if missed else ""),
                "ids": ids(missed) or ids(h[-1:])})
    off = [c for c in h if c["diet"] != DIET[0]]
    out.append({"line": f"Diet advice followed on {len(h) - len(off)} of {len(h)} check-ins"
                        + (f"; partly or not followed on {', '.join(c['day'] for c in off)}" if off else ""),
                "ids": ids(off) or ids(h[-1:])})
    sl = [c for c in h if c["sleep_hours"] is not None]
    if sl:
        avg = sum(c["sleep_hours"] for c in sl) / len(sl)
        least = min(sl, key=lambda c: c["sleep_hours"])
        out.append({"line": f"Sleep: average {avg:.1f} h; least {least['sleep_hours']:g} h on {least['day']}",
                    "ids": [cid(least)]})
    for c in h:
        for a in c["alerts"]:
            out.append({"line": f"Alert ({a['kind'].replace('_', ' ')}): {a['message']}", "ids": a["ids"]})
    for c in [c for c in h if (c["note"] or "").strip()][-5:]:
        out.append({"line": f"Patient note, {c['day']}: \"{c['note'].strip()}\"", "ids": [cid(c)]})
    return out


def summary_md(pid):
    p = store.get_patient(pid) or {"id": pid}
    intake = store.latest_intake(pid)
    lines = [f"### Pre-visit summary: {p.get('label') or pid}"]
    if p.get("prescription"):
        lines.append(f"**Current plan (entered by the Vaidya, shown as written):** {p['prescription']}")
    if intake and intake.get("vaidya_prakriti"):
        lines.append(f"**Prakriti (confirmed by the Vaidya):** {intake['vaidya_prakriti']}")
    if p.get("complaint"):
        lines.append(f"**Complaint:** {p['complaint']}")
    lines = [lines[0], "  \n".join(lines[1:]), ""]
    lines += [f"- {s['line']} " + " ".join(f"`[{i}]`" for i in dict.fromkeys(s["ids"])) for s in previsit_summary(pid)]
    lines += ["", f"<small>{NO_JUDGEMENT}</small>"]
    return "\n".join(lines)
