"""M2 Prakriti Pre-assessment.

Rules from the Phase 1 proposal, enforced here:
- The questionnaire is expert-written (data/prakriti_questions.csv, approved by the Ayurveda lead).
- No Prakriti verdict is shown to the patient. The patient sees only a thank-you and what happens next.
- Only the Vaidya confirms Prakriti (Confirm / Edit / Reject on the Vaidya dashboard).
- Answers describe life-long nature (Prakriti); the current complaint (Vikriti) is kept separate.
- Every summary line is traceable to an answer ID (faithfulness = 100% by construction).
No language model is used in M2: the summary is built from the patient's own answers.
"""
import csv
from pathlib import Path

from agents import store

ROOT = Path(__file__).resolve().parents[1]
DOSHAS = ("vata", "pitta", "kapha")
NOT_SURE = "Not sure"
PATIENT_THANKS = ("Thank you. Your answers have been sent to your Vaidya, who will review them with you "
                  "at your visit. This questionnaire does not decide your Prakriti; only your Vaidya does.")


def _load(path):
    """Approved rows only, once the Ayurveda lead has approved any. Until then the draft is used and
    is_draft() lets the UI say so."""
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    approved = [r for r in rows if r.get("review_status") == "approved"]
    return approved or rows


def load_questions(path=ROOT / "data" / "prakriti_questions.csv"):
    return _load(path)


def load_rules(path=ROOT / "data" / "prakriti_rules.csv"):
    return _load(path)


def is_draft():
    return any(r.get("review_status") != "approved" for r in load_questions())


def options(q):
    return [q["option_vata"], q["option_pitta"], q["option_kapha"], NOT_SURE]


def to_dosha(q, answer_text):
    for d in DOSHAS:
        if answer_text == q[f"option_{d}"]:
            return d
    return None


def assess(answers_text: dict, questions=None, rules=None):
    """answers_text: {qid: chosen option text}. Returns the Vaidya-only assessment."""
    questions = questions or load_questions()
    rules = rules or load_rules()
    qmap = {q["qid"]: q for q in questions}
    coded = {qid: to_dosha(qmap[qid], a) for qid, a in answers_text.items() if qid in qmap}

    counts = {d: sum(1 for v in coded.values() if v == d) for d in DOSHAS}
    answered = sum(counts.values())
    tendencies = {d: round(100 * counts[d] / answered) if answered else 0 for d in DOSHAS}

    flags = []
    missing = [q["qid"] for q in questions if not coded.get(q["qid"])]
    if missing:
        flags.append({"kind": "missing", "qids": missing,
                      "message": f"{len(missing)} question(s) unanswered or 'Not sure': " + ", ".join(missing)})
    if len(missing) > len(questions) // 3:
        flags.append({"kind": "incomplete", "qids": missing,
                      "message": "More than a third of answers missing: tendencies are unreliable; complete at the visit"})
    for r in rules:
        if coded.get(r["qid_a"]) == r["answer_a"] and coded.get(r["qid_b"]) == r["answer_b"]:
            flags.append({"kind": "check", "rule": r["rule_id"], "qids": [r["qid_a"], r["qid_b"]],
                          "message": r["message"]})
    # domains where the patient's answers pull three ways
    by_domain = {}
    for q in questions:
        if coded.get(q["qid"]):
            by_domain.setdefault(q["domain"], []).append(coded[q["qid"]])
    for dom, vals in by_domain.items():
        if len(vals) >= 3 and len(set(vals)) == 3:
            flags.append({"kind": "mixed", "qids": [q["qid"] for q in questions if q["domain"] == dom],
                          "message": f"{dom}: answers point to all three doshas; discuss with the patient"})

    # summary: one line per answered question, grouped by domain, each with its answer ID
    summary = []
    for q in questions:
        a = answers_text.get(q["qid"])
        if a and a != NOT_SURE:
            summary.append({"qid": q["qid"], "domain": q["domain"],
                            "line": f"{q['question']}: {a}", "dosha": coded.get(q["qid"])})

    order = sorted(DOSHAS, key=lambda d: -tendencies[d])
    lead = [d for d in order if tendencies[d] >= 25 and tendencies[d] >= tendencies[order[0]] - 15]
    suggestion = "-".join(d.capitalize() for d in lead[:2]) if answered >= len(questions) // 2 else "Insufficient answers"
    return {"tendencies": tendencies, "counts": counts, "answered": answered, "total": len(questions),
            "flags": flags, "summary": summary, "suggested_for_review": suggestion}


def submit_intake(pid, answers_text, **patient_fields):
    """Patient-side submit. Stores the assessment for the Vaidya; returns only the thank-you."""
    store.upsert_patient(pid, **patient_fields)
    a = assess(answers_text)
    store.save_intake(pid, answers_text, {**a["tendencies"], "suggested": a["suggested_for_review"],
                                          "answered": a["answered"], "total": a["total"]},
                      a["flags"], a["summary"])
    return {"status": "submitted", "message": PATIENT_THANKS}  # no verdict, no tendencies


def vaidya_report_md(intake, patient):
    """Markdown for the Vaidya dashboard."""
    t = intake["tendencies"]
    lines = [f"### Prakriti intake: {patient.get('label') or patient['id']}",
             f"Age band: {patient.get('age_band') or '-'} · Sex: {patient.get('sex') or '-'} · "
             f"Status: **{intake['status'].replace('_', ' ')}**",
             "",
             f"**Current complaint (Vikriti, kept separate):** {patient.get('complaint') or '-'}"
             + (f"  \nDepartment from M1: {patient['department']}" if patient.get("department") else ""),
             "",
             f"**Answer tendencies (not a diagnosis):** Vata {t['vata']}% · Pitta {t['pitta']}% · "
             f"Kapha {t['kapha']}%  ({t['answered']}/{t['total']} answered)",
             f"**Suggested for your review:** {t['suggested']}",
             ""]
    if intake["flags"]:
        lines.append("**Check with the patient**")
        lines += [f"- {f['message']}" for f in intake["flags"]]
        lines.append("")
    lines.append("**Structured intake (each line = the patient's own answer)**")
    dom = None
    for s in intake["summary"]:
        if s["domain"] != dom:
            dom = s["domain"]
            lines.append(f"\n*{dom}*")
        lines.append(f"- {s['line']} `[{s['qid']}]`")
    if intake.get("vaidya_prakriti"):
        lines += ["", f"**Vaidya decision:** {intake['status']} · Prakriti: {intake['vaidya_prakriti']}"
                  + (f" · Note: {intake['vaidya_note']}" if intake.get("vaidya_note") else "")]
    lines += ["", "<small>AI-assisted intake. Prakriti is confirmed only by the Vaidya.</small>"]
    return "\n".join(lines)
