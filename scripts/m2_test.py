"""M2 checks with 30 synthetic intakes (no model needed).

Checks: patient view has no verdict or tendencies; tendencies sum to ~100; check-with-patient
rules fire; every summary line maps to a real answer; Vaidya decisions are stored.
Run: AYUR_DB=/tmp/m2_test.db python -m scripts.m2_test
"""
import os
import random
import re
import sys

os.environ.setdefault("AYUR_DB", "/tmp/m2_test.db")
if os.path.exists(os.environ["AYUR_DB"]):
    os.remove(os.environ["AYUR_DB"])

from agents import prakriti, store  # noqa: E402

Q = prakriti.load_questions()
QM = {q["qid"]: q for q in Q}
random.seed(7)
fails = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


def make(lean, noise=0.25, unsure=0.0):
    ans = {}
    for q in Q:
        r = random.random()
        if r < unsure:
            ans[q["qid"]] = prakriti.NOT_SURE
        elif r < unsure + noise:
            ans[q["qid"]] = q[f"option_{random.choice(prakriti.DOSHAS)}"]
        else:
            ans[q["qid"]] = q[f"option_{lean}"]
    return ans


VERDICT = re.compile(r"\b(vata|pitta|kapha|prakriti is)\b|%", re.I)
cases = [(d, 0.2, 0.0) for d in prakriti.DOSHAS for _ in range(8)] + [("vata", 0.3, 0.5)] * 3 + [("pitta", 0.9, 0)] * 3
for i, (lean, noise, unsure) in enumerate(cases):
    ans = make(lean, noise, unsure)
    out = prakriti.submit_intake(f"T{i:02d}", ans, label=f"Synthetic {i}", complaint="test")
    check(f"T{i:02d} patient view has no verdict", not VERDICT.search(out["message"]) and set(out) == {"status", "message"})
    it = store.latest_intake(f"T{i:02d}")
    t = it["tendencies"]
    if t["answered"]:
        check(f"T{i:02d} tendencies sum ~100", 98 <= t["vata"] + t["pitta"] + t["kapha"] <= 102)
    for s in it["summary"]:
        if ans.get(s["qid"]) not in s["line"]:
            check(f"T{i:02d} summary line {s['qid']} traceable", False)
    check(f"T{i:02d} every answered question in summary",
          {s["qid"] for s in it["summary"]} == {k for k, v in ans.items() if v != prakriti.NOT_SURE})
    if noise <= 0.2 and unsure == 0:
        check(f"T{i:02d} clear {lean} lean leads", max(("vata", "pitta", "kapha"), key=lambda d: t[d]) == lean)
    if unsure >= 0.5:
        check(f"T{i:02d} many 'Not sure' flagged", any(f["kind"] == "incomplete" for f in it["flags"]))

# rule R01 fires on its exact pattern
ans = make("kapha", 0)
for rule in prakriti.load_rules():
    a = dict(ans)
    a[rule["qid_a"]] = QM[rule["qid_a"]][f"option_{rule['answer_a']}"]
    a[rule["qid_b"]] = QM[rule["qid_b"]][f"option_{rule['answer_b']}"]
    r = prakriti.assess(a)
    check(f"rule {rule['rule_id']} fires", any(f.get("rule") == rule["rule_id"] for f in r["flags"]))

# Vaidya decision is stored and shown
it = store.latest_intake("T00")
store.review_intake(it["id"], "edited", "Vata-Pitta", "synthetic note")
it = store.latest_intake("T00")
check("Vaidya decision stored", it["status"] == "edited" and it["vaidya_prakriti"] == "Vata-Pitta")
md = prakriti.vaidya_report_md(it, store.get_patient("T00"))
check("Vaidya report shows decision and qids", "Vata-Pitta" in md and "`[Q01]`" in md and "Vikriti" in md)

print(f"\n{len(fails)} failed")
sys.exit(1 if fails else 0)
