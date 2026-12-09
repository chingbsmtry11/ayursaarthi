"""M4 Anuvartana screens: the patient's Daily Check-in and the Vaidya's Treatment Monitor."""
import datetime as dt
import html

import gradio as gr
import pandas as pd

from agents import anuvartana as av
from agents import store
from app.alerts import emergency_banner
from app.m2_ui import _pin_ok

SERIES = ["Symptom score (0-10)", "Sleep (hours)", "Missed medicine"]
ADH_CHOICES = [("Yes, all", av.ADHERENCE[0]), ("Some", av.ADHERENCE[1]), ("None", av.ADHERENCE[2])]
DIET_CHOICES = [("Yes", av.DIET[0]), ("Partly", av.DIET[1]), ("No", av.DIET[2])]


def _timeline(pid):
    h = store.list_checkins(pid) if pid else []
    rows = []
    for c in h:
        rows.append({"day": c["day"], "value": c["symptom_score"], "series": "Symptom score (0-10)"})
        if c["sleep_hours"] is not None:
            rows.append({"day": c["day"], "value": c["sleep_hours"], "series": "Sleep (hours)"})
        if c["adherence"] != av.ADHERENCE[0]:
            rows.append({"day": c["day"], "value": 0, "series": "Missed medicine"})
    if not rows:  # empty chart still declares every series so the legend and colours stay fixed
        today = str(dt.date.today())
        rows = [{"day": today, "value": 0, "series": s} for s in SERIES]
    return pd.DataFrame(rows)


def _remembered(r):
    r = (r or "").strip()
    if not r:
        return ""
    return (f"<div class='ay-remember'><div>Reference <b>{html.escape(r)}</b> · remembered on this phone</div>"
            "<span>You can change it below</span></div>")


def build_checkin(explain_fn, ref_store):
    """Patient side. ref_store: gr.BrowserState holding the patient's reference on this device."""
    gr.HTML("<div class='ay-sec'><h2>How are you today?</h2><p>Takes a minute. Your Vaidya sees these entries "
            "before your next visit. This does not change your treatment.</p>"
            "<p class='ay-small'>Demo: use the reference from the Prakriti Intake, or <code>DEMO-01</code>.</p></div>")
    remembered = gr.HTML()
    with gr.Column(elem_classes="ay-card"):
        ref = gr.Textbox(label="Your reference", placeholder="P-3F9A1C or DEMO-01")
    with gr.Column(elem_classes="ay-card"):
        score = gr.Radio([str(i) for i in range(11)], value=None, elem_classes="ay-scale",
                         label="How bad is your main problem today?")
        gr.HTML("<div class='ay-scale-lbl'><span>None</span><span>Moderate</span><span>Worst</span></div>")
    with gr.Column(elem_classes="ay-card"):
        adh = gr.Radio(ADH_CHOICES, value=None, label="Did you take your medicines today?", elem_classes="ay-three")
    with gr.Column(elem_classes="ay-card"):
        diet = gr.Radio(DIET_CHOICES, value=None, label="Did you follow the diet advice today?", elem_classes="ay-three")
    with gr.Column(elem_classes="ay-card"):
        sleep = gr.Textbox(label="Hours of sleep last night", placeholder="for example 7 or 6.5")
        note = gr.Textbox(label="Anything else? (optional)", placeholder="Burning after lunch")
        with gr.Accordion("Filling in a missed day? Change the date", open=False):
            day = gr.Textbox(label="Check-in date (today is filled in; not your date of birth)",
                             value=lambda: str(dt.date.today()))
    save = gr.Button("Save today's check-in", variant="primary", elem_classes="ay-big")
    out = gr.Markdown(elem_classes="ay-answer", visible=False)

    def on_submit(r, d, s, a, di, sl, n):
        def msg(t, keep=gr.update()):
            return gr.update(value=t, visible=True), keep
        missing = [name for name, v in (("today's score", s), ("medicines", a), ("diet", di),
                                        ("hours of sleep", sl)) if v in (None, "")]
        if missing:
            return msg("Please answer: " + ", ".join(missing) + ".")
        try:
            sl = float(str(sl).strip())
        except ValueError:
            return msg("Please write hours of sleep as a number, for example 7 or 6.5.")
        if not 0 <= sl <= 16:
            return msg("Hours of sleep should be between 0 and 16.")
        r = (r or "").strip().upper()
        if not store.get_patient(r):
            return msg("Reference not found. Please check it, or fill the Prakriti Intake first.")
        try:
            when = dt.date.fromisoformat(d.strip())
        except ValueError:
            return msg("Please write the date as YYYY-MM-DD.")
        err = av.check_date(when)
        if err:
            return msg(err)
        res = av.submit_checkin(r, d.strip(), s, a, di, sl, n)
        rf = next((x for x in res["alerts"] if x["kind"] == "red_flag"), None)
        text = res["message"]
        if rf:  # the big red banner goes first; drop the small 🚨 line it replaces
            text = emergency_banner(rf["patient_message"]) + text.split("\n\n", 1)[-1]
        return msg(text + f"\n\n<small>Entry {res['checkin_id']}</small>", r)

    save.click(on_submit, [ref, day, score, adh, diet, sleep, note], [out, ref_store], scroll_to_output=True)

    def my_plan(r):
        p = store.get_patient((r or "").strip().upper())
        if not p:
            t = "Reference not found."
        elif not p.get("prescription"):
            t = "Your Vaidya has not added a plan yet."
        else:
            t = f"**Your plan, as your Vaidya wrote it:** {p['prescription']}"
            t += ("\n\n---\n" + explain_fn(p["prescription"])) if explain_fn else ""
        return gr.update(value=t, visible=True)

    plan_btn = gr.Button("Explain my plan", elem_classes="ay-btn-sec")
    plan_out = gr.Markdown(elem_classes="ay-answer", visible=False)
    plan_btn.click(my_plan, ref, plan_out)
    return ref, remembered


def build_monitor(pin_state):
    """Vaidya side. pin_state: the PIN entered once in the Vaidya view."""
    gr.HTML("<div class='ay-sec'><h2>Anuvartana: between-visit monitoring</h2><p>The timeline and summary only "
            "report the patient's entries. <b>Alert limits and the plan are yours to set.</b></p></div>")
    with gr.Row(elem_classes="ay-card"):
        pick = gr.Dropdown([], label="Patient", scale=3)
        refresh = gr.Button("Refresh list", scale=1, elem_classes="ay-btn-sec")
        seed = gr.Button("Load demo patient", scale=1, elem_classes="ay-btn-sec")
    plot = gr.LinePlot(_timeline(None), x="day", y="value", color="series", title="Timeline",
                       color_map={"Symptom score (0-10)": "#c2410c", "Sleep (hours)": "#2563eb",
                                  "Missed medicine": "#6b7280"},
                       x_title="Day", y_title="Score / hours", x_label_angle=-45,
                       y_lim=[0, 12], height=320)
    summary = gr.Markdown(elem_classes="ay-answer")
    with gr.Accordion("Plan and alert limits (Vaidya only)", open=False):
        plan = gr.Textbox(label="Current plan (stored exactly as you write it; AyurSaarthi never edits it)", lines=2)
        d = av.default_rules()
        with gr.Row():
            rise = gr.Number(d["rise_threshold"], label="Alert: score rise ≥ (points in 7 days)", precision=0)
            missed = gr.Number(d["missed_doses"], label="Alert: missed medicine, check-ins in a row", precision=0)
            mx = gr.Number(d["max_score"], label="Alert: score ≥", precision=0)
            msl = gr.Number(d["min_sleep"], label="Alert: sleep < hours (2 in a row)")
        save = gr.Button("Save plan and limits", variant="primary")
    status = gr.Markdown()

    def items():
        return [(f"{x.get('label') or x['id']} · {x['id']}", x["id"]) for x in store.list_patients()]

    def do_refresh(p):
        if not _pin_ok(p):
            return gr.update(choices=[], value=None), "Enter the Vaidya PIN first."
        it = items()
        return gr.update(choices=it, value=it[0][1] if it else None), ""

    def show(p, pid):
        if not _pin_ok(p) or not pid:
            return _timeline(None), "", "", *[gr.update()] * 4
        r = av.rules_for(pid)
        pt = store.get_patient(pid) or {}
        note = "" if not r.get("draft") else "\n\n<small>⚠️ Default alert limits, pending Vaidya approval.</small>"
        return (_timeline(pid), av.summary_md(pid) + note, pt.get("prescription") or "",
                r["rise_threshold"], r["missed_doses"], r["max_score"], r["min_sleep"])

    def do_save(p, pid, pl, a, b, c, e):
        if not _pin_ok(p) or not pid:
            return "Enter the Vaidya PIN and pick a patient first."
        store.upsert_patient(pid, prescription=pl)
        store.set_alert_rules(pid, int(a), int(b), int(c), float(e))
        return "Saved. New limits apply to future check-ins."

    def do_seed(p):
        if not _pin_ok(p):
            return gr.update(), "Enter the Vaidya PIN first."
        from scripts.seed_demo import seed as _seed
        pid = _seed()
        return gr.update(choices=items(), value=pid), "Demo patient DEMO-01 loaded (14 synthetic check-ins)."

    outs = [plot, summary, plan, rise, missed, mx, msl]
    refresh.click(do_refresh, pin_state, [pick, status])
    seed.click(do_seed, pin_state, [pick, status])
    pick.change(show, [pin_state, pick], outs)
    save.click(do_save, [pin_state, pick, plan, rise, missed, mx, msl], status).then(show, [pin_state, pick], outs)
    return do_refresh, [pick, status]
