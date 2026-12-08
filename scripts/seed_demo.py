"""Seed one synthetic patient journey for the demo: M1 complaint -> M2 intake (confirmed) -> plan -> 14 check-ins.

Run: python -m scripts.seed_demo      (safe to re-run: replaces patient DEMO-01)
"""
import datetime as dt

from agents import anuvartana, prakriti, store

PID = "DEMO-01"


def seed():
    c = store.conn()
    for t in ("checkins", "intakes", "alert_rules", "patients"):
        c.execute(f"DELETE FROM {t} WHERE {'id' if t == 'patients' else 'patient_id'}=?", (PID,))
    c.commit()
    qs = prakriti.load_questions()
    lean = {"Sharira": "pitta", "Ahara": "pitta", "Agni": "pitta", "Nidra": "vata", "Mala": "pitta",
            "Manas": "pitta", "Ritu": "pitta"}
    answers = {q["qid"]: q[f"option_{lean.get(q['domain'], 'pitta')}"] for q in qs}
    prakriti.submit_intake(PID, answers, label="Demo patient (synthetic)", age_band="31-45", sex="Female",
                           complaint="Acidity and burning in the chest after meals for 2 months",
                           department="Kayachikitsa")
    it = store.latest_intake(PID)
    store.review_intake(it["id"], "confirmed", "Pitta-Vata", "Synthetic demo record")
    store.upsert_patient(PID, prescription="Avipattikar churna after food; Amalaki at bedtime; avoid spicy, "
                                           "fried and sour food; dinner before 8 pm")
    start = dt.date.today() - dt.timedelta(days=13)
    #       score adherence diet sleep note
    days = [(7, 0, 1, 6.0, "Burning after lunch"), (7, 0, 0, 6.5, ""), (6, 0, 0, 7.0, ""),
            (6, 0, 1, 6.5, "Had a wedding dinner"), (5, 0, 0, 7.0, ""), (5, 0, 0, 7.5, "Feeling lighter"),
            (4, 0, 0, 7.0, ""), (4, 1, 2, 5.5, "Travelling, forgot medicine"), (7, 1, 2, 4.5, "Burning back, ate out"),
            (6, 0, 1, 4.0, "Could not sleep"), (5, 0, 0, 6.5, ""), (4, 0, 0, 7.0, ""), (3, 0, 0, 7.5, ""),
            (3, 0, 0, 7.5, "Much better this week")]
    for i, (s, a, d, sl, note) in enumerate(days):
        anuvartana.submit_checkin(PID, str(start + dt.timedelta(days=i)), s, anuvartana.ADHERENCE[a],
                                  anuvartana.DIET[d], sl, note)
    return PID


if __name__ == "__main__":
    print("seeded", seed())
    print(anuvartana.summary_md(PID))
