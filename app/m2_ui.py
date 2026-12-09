"""M2 screens: the patient's step-by-step Prakriti Intake and the Vaidya Dashboard.

The patient never sees tendencies or a Prakriti label. The Vaidya screens take the PIN that was
entered once in the Vaidya view (VAIDYA_PIN env var; demo: synthetic patients only).
"""
import html
import os
import uuid

import gradio as gr

from agents import prakriti, store
from app.alerts import emergency_banner

PRAKRITI_CHOICES = ["Vata", "Pitta", "Kapha", "Vata-Pitta", "Pitta-Kapha", "Vata-Kapha", "Sama (balanced)"]
AGE_BANDS = ["Under 18", "18-30", "31-45", "46-60", "Over 60"]
DOMAIN_HINT = {"Sharira": "your body, most of your life", "Ahara": "how you eat, most of your life",
               "Agni": "your digestion", "Nidra": "your sleep", "Mala": "bowels and sweat",
               "Manas": "your mind and energy", "Ritu": "seasons and weather"}


def _pin_ok(pin):
    want = os.getenv("VAIDYA_PIN")
    return (not want) or (pin or "").strip() == want


def _progress(step, total, title, hint):
    pct = round(100 * step / total)
    return (f"<div class='ay-step'><div class='ay-step-top'><b>Your answers</b><span>Step {step} of {total}</span></div>"
            f"<div class='ay-bar'><div style='width:{pct}%'></div></div>"
            f"<div class='ay-step-sub'>{html.escape(title)}{' · ' + html.escape(hint) if hint else ''}</div></div>")


def build_intake(route_fn, ref_store):
    """Patient side. route_fn(text) -> M1 route dict (pre-fills the department).
    ref_store: gr.BrowserState that remembers the patient's reference on this device."""
    questions = prakriti.load_questions()
    domains = []
    for q in questions:
        if q["domain"] not in domains:
            domains.append(q["domain"])
    total = len(domains) + 1

    gr.HTML("<div class='ay-sec'><h2>Before your visit</h2><p>Answer for <b>how you have been for most of your "
            "life</b>, not only how you feel now. Choose <i>Not sure</i> if you don't know. Your Vaidya reviews "
            "the answers with you.</p><p class='ay-small'>Demo: please use a made-up name. Do not enter real "
            "patient details.</p></div>")
    progress = gr.HTML(_progress(1, total, "About you", ""))
    steps, radios = [], []

    with gr.Column(visible=True, elem_classes="ay-card") as s0:
        name = gr.Textbox(label="Name (made up for the demo)", placeholder="Demo patient A")
        with gr.Row():
            age = gr.Dropdown(AGE_BANDS, value=None, label="Age band")
            sex = gr.Dropdown(["Female", "Male", "Other / prefer not to say"], value=None, label="Sex")
        complaint = gr.Textbox(label="What brings you in now?", placeholder="Acidity and burning after meals for 2 months")
        alert = gr.HTML()
        dept = gr.Textbox(label="Department (filled in from the Department Finder)", interactive=False)
    steps.append(s0)

    for dom in domains:
        with gr.Column(visible=False, elem_classes="ay-card") as col:
            for q in [q for q in questions if q["domain"] == dom]:
                radios.append(gr.Radio(prakriti.options(q), value=None, label=q["question"], elem_classes="ay-opts"))
        steps.append(col)

    with gr.Row(elem_classes="ay-navbtns"):
        back = gr.Button("Back", visible=False, elem_classes="ay-btn-sec")
        nxt = gr.Button(f"Next: {domains[0]}", variant="primary")
        send = gr.Button("Send to my Vaidya", variant="primary", visible=False)
    thanks = gr.HTML()
    step = gr.State(0)

    def goto(i):
        i = max(0, min(total - 1, i))
        title = "About you" if i == 0 else domains[i - 1]
        hint = "" if i == 0 else DOMAIN_HINT.get(title, "")
        last = i == total - 1
        return ([i, _progress(i + 1, total, title, hint), gr.update(visible=i > 0),
                 gr.update(visible=not last, value=f"Next: {domains[i]}" if not last else "Next"),
                 gr.update(visible=last)] + [gr.update(visible=k == i) for k in range(total)])

    nav_out = [step, progress, back, nxt, send, *steps]
    nxt.click(lambda i: goto(i + 1), step, nav_out, scroll_to_output=True)
    back.click(lambda i: goto(i - 1), step, nav_out, scroll_to_output=True)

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
            return ("<div class='ay-note'>Please answer at least half of the questions (you can pick "
                    "<i>Not sure</i>). Use Back to return to earlier steps.</div>", gr.update())
        pid = "P-" + uuid.uuid4().hex[:6].upper()
        res = prakriti.submit_intake(pid, answers, label=(n or "Demo patient").strip(), age_band=a,
                                     sex=sx, complaint=comp, department=dp)
        return (f"<div class='ay-done'>✅ {html.escape(res['message'])}<br><br>Your reference: <b>{pid}</b>"
                "<br><span class='ay-small'>Saved on this phone for your daily check-ins.</span></div>", pid)

    send.click(on_submit, [name, age, sex, complaint, dept, *radios], [thanks, ref_store], scroll_to_output=True)


def _cards():
    out = []
    for it in store.list_intakes():
        pt = store.get_patient(it["patient_id"]) or {}
        t = it["tendencies"] or {}
        if it["status"] == "awaiting_vaidya":
            badge = "<span class='ay-pill wait'>Awaiting you</span>"
        elif it["status"] == "rejected":
            badge = "<span class='ay-pill rej'>Redo at visit</span>"
        else:
            badge = f"<span class='ay-pill ok'>{html.escape(it.get('vaidya_prakriti') or '')} {it['status']}</span>"
        flags = len(it["flags"] or [])
        bar = (f"<div class='ay-tbar'><div style='flex:{t.get('vata', 0)};background:#9DB8E8'></div>"
               f"<div style='flex:{t.get('pitta', 0)};background:#E8A06A'></div>"
               f"<div style='flex:{t.get('kapha', 0)};background:#9CCB9F'></div></div>")
        out.append(f"<div class='ay-icard'><div class='ay-row'><b>#{it['id']} · {html.escape(pt.get('label') or it['patient_id'])}</b>{badge}</div>"
                   f"<div class='ay-small'>{html.escape(pt.get('complaint') or '-')} · {html.escape(pt.get('department') or '-')}</div>"
                   f"{bar}<div class='ay-small'>Vata {t.get('vata', 0)}% · Pitta {t.get('pitta', 0)}% · Kapha {t.get('kapha', 0)}% · not a diagnosis"
                   f"{f' · {flags} to check' if flags else ''}</div></div>")
    return "".join(out) or "<p class='ay-small'>No intakes yet.</p>"


def build_dashboard(pin_state):
    """Vaidya side. pin_state: the PIN entered once in the Vaidya view."""
    gr.HTML("<div class='ay-sec'><h2>Intakes to review</h2><p>Tendencies come from the patient's answers only. "
            "<b>You decide the Prakriti.</b> Confirm, edit or reject.</p></div>")
    cards = gr.HTML()
    with gr.Row(elem_classes="ay-card"):
        pick = gr.Dropdown([], label="Open an intake", scale=3)
        refresh = gr.Button("Refresh list", scale=1, elem_classes="ay-btn-sec")
    report = gr.Markdown(elem_classes="ay-answer")
    with gr.Column(elem_classes="ay-card"):
        choice = gr.Radio(PRAKRITI_CHOICES, value=None, label="Prakriti (your decision)")
        note = gr.Textbox(label="Note", placeholder="Lifelong Pitta signs; current Vata aggravation from travel")
        with gr.Row():
            b_conf = gr.Button("Confirm", variant="primary")
            b_edit = gr.Button("Edit (different from suggestion)", elem_classes="ay-btn-sec")
            b_rej = gr.Button("Reject (redo at visit)", variant="stop")
    status = gr.Markdown()

    def do_refresh(p):
        if not _pin_ok(p):
            return "", gr.update(choices=[], value=None), "Enter the Vaidya PIN first."
        items = []
        for it in store.list_intakes():
            pt = store.get_patient(it["patient_id"]) or {}
            items.append((f"#{it['id']} · {pt.get('label', it['patient_id'])} · {it['status'].replace('_', ' ')}",
                          it["id"]))
        return _cards(), gr.update(choices=items, value=items[0][1] if items else None), ""

    def show(p, iid):
        if not _pin_ok(p) or not iid:
            return ""
        it = next((x for x in store.list_intakes() if x["id"] == iid), None)
        return prakriti.vaidya_report_md(it, store.get_patient(it["patient_id"])) if it else ""

    def decide(decision):
        def f(p, iid, pk, nt):
            if not _pin_ok(p):
                return "Enter the Vaidya PIN first.", "", ""
            if not iid:
                return "Pick an intake first.", "", gr.update()
            if decision != "rejected" and not pk:
                return "Choose the Prakriti first.", gr.update(), gr.update()
            store.review_intake(iid, decision, pk if decision != "rejected" else None, nt)
            return f"Saved: **{decision}**.", show(p, iid), _cards()
        return f

    refresh.click(do_refresh, pin_state, [cards, pick, status])
    pick.change(show, [pin_state, pick], report)
    for btn, dec in ((b_conf, "confirmed"), (b_edit, "edited"), (b_rej, "rejected")):
        btn.click(decide(dec), [pin_state, pick, choice, note], [status, report, cards])
    return lambda p: do_refresh(p), [cards, pick, status]
