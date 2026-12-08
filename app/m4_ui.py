"""Gradio tabs for M4 Anuvartana: patient Daily Check-in and the Vaidya Treatment Monitor."""
import datetime as dt

import gradio as gr
import pandas as pd

from agents import anuvartana as av
from agents import store
from app.alerts import emergency_banner
from app.m2_ui import _pin_ok


SERIES = ["Symptom score (0-10)", "Sleep (hours)", "Missed medicine"]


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


def build_m4_tabs(explain_fn=None):
    """explain_fn(text) -> markdown: the M3 Prescription Explainer, used for 'Explain my plan'."""
    # ---------------- patient side ----------------
    with gr.Tab("Daily Check-in"):
        gr.Markdown("### How are you today?\nTakes a minute. Your Vaidya sees these entries before your next visit. "
                    "This does not change your treatment.\n\n"
                    "<small>Demo: use the reference from the Prakriti Intake, or `DEMO-01`.</small>")
        with gr.Row():
            ref = gr.Textbox(label="Your reference", placeholder="P-3F9A1C or DEMO-01")
            day = gr.Textbox(label="Check-in date (today, already filled in; not your date of birth)",
                             value=lambda: str(dt.date.today()))
        score = gr.Radio([str(i) for i in range(11)], value=None,
                         label="How bad is your main problem today? (0 = none, 10 = worst)")
        with gr.Row():
            adh = gr.Radio(av.ADHERENCE, value=None, label="Medicines today")
            diet = gr.Radio(av.DIET, value=None, label="Diet advice today")
        sleep = gr.Textbox(label="Hours of sleep last night", placeholder="for example 7 or 6.5")
        note = gr.Textbox(label="Anything else? (optional)", placeholder="Burning after lunch")
        out = gr.Markdown()

        def on_submit(r, d, s, a, di, sl, n):
            missing = [name for name, v in (("today's score", s), ("medicines", a), ("diet", di),
                                            ("hours of sleep", sl)) if v in (None, "")]
            if missing:
                return "Please answer: " + ", ".join(missing) + "."
            try:
                sl = float(str(sl).strip())
            except ValueError:
                return "Please write hours of sleep as a number, for example 7 or 6.5."
            if not 0 <= sl <= 16:
                return "Hours of sleep should be between 0 and 16."
            r = (r or "").strip().upper()
            if not store.get_patient(r):
                return "Reference not found. Please check it, or fill the Prakriti Intake first."
            try:
                when = dt.date.fromisoformat(d.strip())
            except ValueError:
                return "Please write the date as YYYY-MM-DD."
            err = av.check_date(when)
            if err:
                return err
            res = av.submit_checkin(r, d.strip(), s, a, di, sl, n)
            rf = next((x for x in res["alerts"] if x["kind"] == "red_flag"), None)
            msg = res["message"]
            if rf:  # the big red banner goes first; drop the small 🚨 line it replaces
                msg = emergency_banner(rf["patient_message"]) + msg.split("\n\n", 1)[-1]
            return msg + f"\n\n<small>Entry {res['checkin_id']}</small>"

        gr.Button("Save today's check-in", variant="primary").click(on_submit, [ref, day, score, adh, diet, sleep, note], out,
                                                                     scroll_to_output=True)

        def my_plan(r):
            p = store.get_patient((r or "").strip().upper())
            if not p:
                return "Reference not found."
            if not p.get("prescription"):
                return "Your Vaidya has not added a plan yet."
            md = f"**Your plan, as your Vaidya wrote it:** {p['prescription']}"
            return md + ("\n\n---\n" + explain_fn(p["prescription"]) if explain_fn else "")

        plan_btn = gr.Button("Explain my plan")
        plan_out = gr.Markdown()
        plan_btn.click(my_plan, ref, plan_out)

    # ---------------- Vaidya side ----------------
    with gr.Tab("Treatment Monitor"):
        gr.Markdown("### Anuvartana: between-visit monitoring\nThe timeline and summary only report the patient's "
                    "entries. **Alert limits and the plan are yours to set.**")
        with gr.Row():
            pin = gr.Textbox(label="Vaidya PIN", type="password")
            pick = gr.Dropdown([], label="Patient", scale=3)
            refresh = gr.Button("Refresh list")
            seed = gr.Button("Load demo patient")
        plot = gr.LinePlot(_timeline(None), x="day", y="value", color="series", title="Timeline",
                           color_map={"Symptom score (0-10)": "#c2410c", "Sleep (hours)": "#2563eb",
                                      "Missed medicine": "#6b7280"},
                           x_title="Day", y_title="Score / hours", x_label_angle=-45,
                           y_lim=[0, 12], height=320)
        summary = gr.Markdown()
        with gr.Accordion("Plan and alert limits (Vaidya only)", open=False):
            plan = gr.Textbox(label="Current plan (stored exactly as you write it; AyurSaarthi never edits it)", lines=2)
            d = av.default_rules()
            with gr.Row():
                rise = gr.Number(d["rise_threshold"], label="Alert: score rise ≥ (points in 7 days)", precision=0)
                missed = gr.Number(d["missed_doses"], label="Alert: missed medicine, check-ins in a row", precision=0)
                mx = gr.Number(d["max_score"], label="Alert: score ≥", precision=0)
                msl = gr.Number(d["min_sleep"], label="Alert: sleep < hours (2 in a row)")
            save = gr.Button("Save plan and limits")
        status = gr.Markdown()

        def do_refresh(p):
            if not _pin_ok(p):
                return gr.update(choices=[], value=None), "Wrong PIN."
            items = [(f"{x.get('label') or x['id']} · {x['id']}", x["id"]) for x in store.list_patients()]
            return gr.update(choices=items, value=items[0][1] if items else None), ""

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
                return "Wrong PIN or no patient selected."
            store.upsert_patient(pid, prescription=pl)
            store.set_alert_rules(pid, int(a), int(b), int(c), float(e))
            return "Saved. New limits apply to future check-ins."

        def do_seed(p):
            if not _pin_ok(p):
                return gr.update(), "Wrong PIN."
            from scripts.seed_demo import seed as _seed
            pid = _seed()
            items = [(f"{x.get('label') or x['id']} · {x['id']}", x["id"]) for x in store.list_patients()]
            return gr.update(choices=items, value=pid), "Demo patient DEMO-01 loaded (14 synthetic check-ins)."

        outs = [plot, summary, plan, rise, missed, mx, msl]
        refresh.click(do_refresh, pin, [pick, status])
        seed.click(do_seed, pin, [pick, status])
        pick.change(show, [pin, pick], outs)
        save.click(do_save, [pin, pick, plan, rise, missed, mx, msl], status).then(show, [pin, pick], outs)
