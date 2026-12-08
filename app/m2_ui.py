"""Gradio tabs for M2: patient-side Prakriti Intake and the Vaidya Dashboard.

The patient never sees tendencies or a Prakriti label. The Vaidya dashboard is protected by
VAIDYA_PIN when that env var is set (demo: synthetic patients only).
"""
import os
import uuid

import gradio as gr

from agents import prakriti, store
from app.alerts import emergency_banner

PRAKRITI_CHOICES = ["Vata", "Pitta", "Kapha", "Vata-Pitta", "Pitta-Kapha", "Vata-Kapha", "Sama (balanced)"]
AGE_BANDS = ["Under 18", "18-30", "31-45", "46-60", "Over 60"]


def _pin_ok(pin):
    want = os.getenv("VAIDYA_PIN")
    return (not want) or (pin or "").strip() == want


def build_m2_tabs(route_fn=None):
    """Call inside a gr.Blocks(). route_fn(text) -> M1 route dict, used to pre-fill the department."""
    questions = prakriti.load_questions()

    # ---------------- patient side ----------------
    with gr.Tab("Prakriti Intake"):
        gr.Markdown("### Before your visit: a short questionnaire\n"
                    "Answer for **how you have been for most of your life**, not only how you feel now. "
                    "Choose *Not sure* if you don't know. Your Vaidya will review the answers with you.\n\n"
                    "<small>Demo: please use a made-up name. Do not enter real patient details.</small>"
                    + ("\n\n<small>⚠️ Draft questionnaire, pending review by the Ayurveda lead.</small>"
                       if prakriti.is_draft() else ""))
        with gr.Row():
            name = gr.Textbox(label="Name (made up for the demo)", placeholder="Demo patient A")
            age = gr.Dropdown(AGE_BANDS, value=None, label="Age band")
            sex = gr.Dropdown(["Female", "Male", "Other / prefer not to say"], value=None, label="Sex")
        complaint = gr.Textbox(label="What brings you in now? (current problem)",
                               placeholder="Acidity and burning after meals for 2 months")
        alert = gr.Markdown()
        dept = gr.Textbox(label="Department (filled from the Department Finder)", interactive=False)
        radios = []
        domain = None
        for q in questions:
            if q["domain"] != domain:
                domain = q["domain"]
                gr.Markdown(f"#### {domain}")
            radios.append(gr.Radio(prakriti.options(q), label=f"{q['qid']}. {q['question']}"))
        submit = gr.Button("Send to my Vaidya", variant="primary")
        thanks = gr.Markdown()

        def prefill(text):
            if not route_fn or not (text or "").strip():
                return "", ""
            r = route_fn(text)
            if r.get("status") == "emergency":
                return emergency_banner(r["answer"]), "Emergency: please get help first"
            s = r.get("suggestions") or []
            return "", (s[0]["department"] if s else "")

        complaint.blur(prefill, complaint, [alert, dept])  # once when the box loses focus, not on every keystroke

        def on_submit(n, a, sx, comp, dp, *ans):
            answers = {q["qid"]: v for q, v in zip(questions, ans) if v}
            if len(answers) < len(questions) // 2:
                return "Please answer at least half of the questions (you can pick *Not sure*)."
            pid = "P-" + uuid.uuid4().hex[:6].upper()
            res = prakriti.submit_intake(pid, answers, label=(n or "Demo patient").strip(), age_band=a,
                                         sex=sx, complaint=comp, department=dp)
            return f"✅ {res['message']}\n\nYour reference: **{pid}**"

        submit.click(on_submit, [name, age, sex, complaint, dept, *radios], thanks)

    # ---------------- Vaidya side ----------------
    with gr.Tab("Vaidya Dashboard"):
        gr.Markdown("### Vaidya review\nTendencies come from the patient's answers only. "
                    "**You decide the Prakriti.** Confirm, edit or reject.")
        with gr.Row():
            pin = gr.Textbox(label="Vaidya PIN", type="password", visible=bool(os.getenv("VAIDYA_PIN")))
            pick = gr.Dropdown([], label="Intake", scale=3)
            refresh = gr.Button("Refresh list")
        report = gr.Markdown()
        with gr.Row():
            choice = gr.Radio(PRAKRITI_CHOICES, label="Prakriti (your decision)")
            note = gr.Textbox(label="Note", placeholder="Lifelong Pitta signs; current Vata aggravation from travel")
        with gr.Row():
            b_conf = gr.Button("Confirm", variant="primary")
            b_edit = gr.Button("Edit (different from suggestion)")
            b_rej = gr.Button("Reject (redo at visit)", variant="stop")
        status = gr.Markdown()

        def do_refresh(p):
            if not _pin_ok(p):
                return gr.update(choices=[], value=None), "Wrong PIN."
            items = []
            for it in store.list_intakes():
                pt = store.get_patient(it["patient_id"]) or {}
                items.append((f"#{it['id']} · {pt.get('label', it['patient_id'])} · {it['status'].replace('_', ' ')}",
                              it["id"]))
            return gr.update(choices=items, value=items[0][1] if items else None), ""

        def show(p, iid):
            if not _pin_ok(p) or not iid:
                return ""
            it = next((x for x in store.list_intakes() if x["id"] == iid), None)
            return prakriti.vaidya_report_md(it, store.get_patient(it["patient_id"])) if it else ""

        def decide(decision):
            def f(p, iid, pk, nt):
                if not _pin_ok(p):
                    return "Wrong PIN.", ""
                if not iid:
                    return "Pick an intake first.", ""
                if decision != "rejected" and not pk:
                    return "Choose the Prakriti first.", ""
                store.review_intake(iid, decision, pk if decision != "rejected" else None, nt)
                return f"Saved: **{decision}**.", show(p, iid)
            return f

        refresh.click(do_refresh, pin, [pick, status])
        pick.change(show, [pin, pick], report)
        for btn, dec in ((b_conf, "confirmed"), (b_edit, "edited"), (b_rej, "rejected")):
            btn.click(decide(dec), [pin, pick, choice, note], [status, report])
