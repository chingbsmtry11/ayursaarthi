"""M4 checks (no model needed): alerts fire at the Vaidya's limits and only then, red flags reach the
patient, every summary line cites real check-in IDs, and the summary never judges the plan.
Run: AYUR_DB=/tmp/m4_test.db python -m scripts.m4_test
"""
import os
import re
import sys

os.environ.setdefault("AYUR_DB", "/tmp/m4_test.db")
if os.path.exists(os.environ["AYUR_DB"]):
    os.remove(os.environ["AYUR_DB"])

from agents import anuvartana as av  # noqa: E402
from agents import store  # noqa: E402
from scripts.seed_demo import seed  # noqa: E402

fails = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


def kinds(res):
    return {a["kind"] for a in res["alerts"]}


T, M = av.ADHERENCE[0], av.ADHERENCE[1]
F = av.DIET[0]

# 1. steady patient: no alerts
store.upsert_patient("A1", label="steady")
for i in range(7):
    r = av.submit_checkin("A1", f"2026-12-0{i + 1}", 4, T, F, 7, "")
check("steady patient: no alerts", not any(c["alerts"] for c in store.list_checkins("A1")))
check("patient message neutral", r["message"] == av.PATIENT_OK)

# 2. rise of exactly 3 fires, 2 does not
store.upsert_patient("A2", label="rise")
av.submit_checkin("A2", "2026-12-01", 3, T, F, 7, "")
check("rise of 2: no alert", "symptom_rise" not in kinds(av.submit_checkin("A2", "2026-12-02", 5, T, F, 7, "")))
check("rise of 3: alert", "symptom_rise" in kinds(av.submit_checkin("A2", "2026-12-03", 6, T, F, 7, "")))
check("score 8: high-score alert", "high_score" in kinds(av.submit_checkin("A2", "2026-12-04", 8, T, F, 7, "")))

# 3. missed doses: 1 no, 2 in a row yes
store.upsert_patient("A3", label="missed")
check("1 missed: no alert", "missed_doses" not in kinds(av.submit_checkin("A3", "2026-12-01", 4, M, F, 7, "")))
check("2 missed in a row: alert", "missed_doses" in kinds(av.submit_checkin("A3", "2026-12-02", 4, M, F, 7, "")))

# 4. Vaidya changes limits -> behaviour follows
store.upsert_patient("A4", label="custom")
store.set_alert_rules("A4", rise=5, missed=3, max_score=10, min_sleep=4)
av.submit_checkin("A4", "2026-12-01", 2, T, F, 7, "")
check("custom rise 5: rise of 4 no alert", "symptom_rise" not in kinds(av.submit_checkin("A4", "2026-12-02", 6, M, F, 7, "")))
check("custom missed 3: 2 missed no alert", "missed_doses" not in kinds(av.submit_checkin("A4", "2026-12-03", 6, M, F, 7, "")))
check("custom max 10: score 8 no alert", "high_score" not in kinds(av.submit_checkin("A4", "2026-12-04", 8, T, F, 7, "")))

# 5. low sleep twice
store.upsert_patient("A5", label="sleep")
av.submit_checkin("A5", "2026-12-01", 4, T, F, 4, "")
check("low sleep 2 in a row: alert", "low_sleep" in kinds(av.submit_checkin("A5", "2026-12-02", 4, T, F, 3.5, "")))

# 6. red flag in note -> emergency text to patient; stop-medicine question -> L2 message
store.upsert_patient("A6", label="redflag")
r = av.submit_checkin("A6", "2026-12-01", 6, T, F, 7, "severe chest pain since morning")
check("red flag alert", "red_flag" in kinds(r))
check("red flag message shown to patient", r["message"].startswith("🚨"))
r = av.submit_checkin("A6", "2026-12-02", 4, T, F, 7, "can I stop the medicine now?")
check("stop-medicine note gets L2 message", "change any medicine" in r["message"])

# 7. score out of range rejected
try:
    av.submit_checkin("A6", "2026-12-03", 11, T, F, 7, "")
    check("score 11 rejected", False)
except ValueError:
    check("score 11 rejected", True)

# 7b. date check: today ok, future and old typos rejected
import datetime as _dt  # noqa: E402
t = _dt.date(2026, 12, 8)
check("today accepted", av.check_date(t, t) is None)
check("future rejected", av.check_date(_dt.date(2026, 12, 9), t) is not None)
check("2000-12-08 typo rejected", av.check_date(_dt.date(2000, 12, 8), t) is not None)

# 8. demo journey summary: traceable, no judgement words
pid = seed()
md = av.summary_md(pid)
valid = {f"C{c['id']}" for c in store.list_checkins(pid)}
cited = set(re.findall(r"`\[(C\d+)\]`", md))
check("summary cites check-in IDs", bool(cited))
check("every cited ID belongs to this patient", cited <= valid)
for line in av.previsit_summary(pid):
    if not line["ids"]:
        check(f"line has IDs: {line['line'][:40]}", False)
body = md.split("<small>")[0].lower()
body = re.sub(r'patient note, [^\n]*', "", body)  # the patient's own words are quoted, not judged
JUDGE = re.compile(r"\b(effective|ineffective|working|not working|should|recommend|increase|decrease|"
                   r"stop|change the|improv|worse|failure|success)\w*", re.I)
check("summary has no judgement words", not JUDGE.search(body.replace("lower", "").replace("higher", "")))
check("demo alerts present", "symptom rise" in md and "missed doses" in md)
check("plan shown as written", "Avipattikar churna after food" in md)

print(f"\n{len(fails)} failed")
sys.exit(1 if fails else 0)
