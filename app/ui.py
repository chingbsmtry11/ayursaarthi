"""AyurSaarthi web app (Gradio): a patient view (five screens) and a PIN-protected Vaidya view (two screens). Every answer shows its classical citation, warnings and the disclaimer.

Run: python -m app.ui      (serves on 127.0.0.1:7860; put Caddy in front for HTTPS)
"""
import os

import gradio as gr

from agents.pipeline import AyurSaarthi
from app.alerts import CSS as ALERT_CSS, emergency_banner
from app.m2_ui import _pin_ok, build_dashboard, build_intake
from app.m4_ui import _remembered, build_checkin, build_monitor
from app.ocr import read_prescription, sarvam_enabled
from app.theme import CSS as THEME_CSS, FORCE_LIGHT, HEAD, HEADER, HERO, JOURNEY, THEME
from safety.suraksha import DISCLAIMER

E = AyurSaarthi(use_llm=os.getenv("USE_LLM", "1") == "1")
STATUS = {"answered": "", "emergency": "🚨 **Emergency**", "refused": "⚠️ **Outside my scope**",
          "no_source": "📚 **No verified source**", "no_match": "ℹ️"}


def head(r):
    """Status line: emergencies become the big red banner; everything else keeps its small icon."""
    if r["status"] == "emergency":
        return emergency_banner(r["answer"])
    return f"{STATUS.get(r['status'], '')} {r['answer']}"


def fmt_citations(cites):
    if not cites:
        return ""
    out = ["\n\n---\n### 📜 Classical sources"]
    for c in cites:
        tag = " *(draft, pending expert review)*" if c.get("review_status") != "approved" else ""
        out.append(f"<details><summary><b>{c['verse_id']}</b>: {c['source']}, {c['section']} "
                   f"{c['verse']}{tag}</summary>\n\n**{c['sanskrit']}**\n\n*{c['iast']}*\n\n"
                   f"**Meaning:** {c['meaning']}\n\n<small>Edition: {c['edition']}</small></details>")
    return "\n".join(out)


def fmt_warnings(ws):
    if not ws:
        return ""
    icon = {"stop": "⛔", "caution": "⚠️", "info": "ℹ️"}
    return "\n\n" + "\n".join(f"> {icon.get(w['level'], '⚠️')} {w['text']}" for w in ws)


def fmt_profile(profiles):
    out = []
    for p in profiles or []:
        out.append(f"\n\n**{p['name']}** ({p['devanagari']}, {p['hindi']}, *{p['botanical']}*)\n\n"
                   f"| Rasa | Guna | Virya | Vipaka | Pacifies |\n|---|---|---|---|---|\n"
                   f"| {p['rasa']} | {p['guna']} | {p['virya']} | {p['vipaka']} | {p['pacifies']} |")
    return "".join(out)


def ui_ask(q):
    r = E.ask(q)
    md = fmt_warnings(r.get("warnings")).lstrip() + ("\n\n" if r.get("warnings") else "")
    md += head(r)
    md += fmt_profile(r.get("dravya_profiles")) + fmt_citations(r.get("citations"))
    return md + f"\n\n<small>⏱ {r.get('latency_s')} s · {DISCLAIMER}</small>"


def ui_explain(text):
    r = E.explain_prescription(text)
    md = fmt_warnings(r.get("warnings")).lstrip() + ("\n\n" if r.get("warnings") else "")
    md += head(r)
    for t in r.get("terms", []):
        md += f"\n- **{t['term']}**: {t['meaning']}"
    md += fmt_profile(r.get("herbs")) + fmt_citations(r.get("citations"))
    return md + f"\n\n<small>{DISCLAIMER}</small>"


def ui_route(text):
    r = E.route(text)
    md = head(r)
    for s in r.get("suggestions", [])[1:]:
        md += f"\n\nAlso consider: **{s['department']}**: {s['reason']}"
    return md + f"\n\n<small>The department is chosen from an expert-reviewed map, not by AI. {DISCLAIMER}</small>"


def show(fn):
    """Answer cards stay hidden until there is something to show."""
    return lambda text: gr.update(value=fn(text), visible=True)


EXAMPLES = ["What is the virya of Amalaki?", "गिलोय के गुण क्या हैं", "Which herbs pacify Pitta?",
            "What are the qualities of Vata?", "I am pregnant, can I take Haritaki?"]

PATIENT = ["Dravya Kosha", "Prescription Explainer", "Department Finder", "Prakriti Intake", "Daily Check-in"]
VAIDYA = ["Vaidya Dashboard", "Treatment Monitor"]
MODES = ["For patients", "For Vaidya"]

with gr.Blocks(title="AyurSaarthi", delete_cache=(3600, 3600)) as demo:  # uploads older than 1 h are deleted
    ref_store = gr.BrowserState("", storage_key="ayursaarthi_ref")  # the patient's reference, on this device
    pin_state = gr.State("")  # the Vaidya PIN, entered once per visit to the page
    gr.HTML(HEADER)
    mode = gr.Radio(MODES, value=MODES[0], show_label=False, container=False, elem_classes="ay-mode")
    pnav = gr.Radio(PATIENT, value=PATIENT[0], show_label=False, container=False, elem_classes="ay-nav")
    vnav = gr.Radio(VAIDYA, value=VAIDYA[0], show_label=False, container=False, elem_classes="ay-nav", visible=False)
    sec = {}

    with gr.Column(visible=True, elem_classes="ay-page") as sec["Dravya Kosha"]:
        gr.HTML(HERO)
        with gr.Row(elem_classes="ay-search"):
            q = gr.Textbox(show_label=False, container=False, scale=1, lines=1, max_lines=3,
                           placeholder="Ask about a herb or concept…")
            go = gr.Button("➜", variant="primary", elem_classes="ay-go", scale=0)
        with gr.Row(elem_classes="ay-chips"):
            chips = [gr.Button(e, size="sm", elem_classes="ay-chip", scale=0) for e in EXAMPLES]
        out = gr.Markdown(elem_classes="ay-answer", visible=False)
        gr.HTML(JOURNEY)
        q.submit(show(ui_ask), q, out)
        go.click(show(ui_ask), q, out)
        for b, e in zip(chips, EXAMPLES):
            b.click(lambda e=e: (e, gr.update(value=ui_ask(e), visible=True)), None, [q, out])

    with gr.Column(visible=False, elem_classes="ay-page") as sec["Prescription Explainer"]:
        gr.HTML("<div class='ay-sec'><h2>Understand your prescription</h2><p>Upload a photo or PDF, or type "
                "what your Vaidya wrote. AyurSaarthi explains the terms and herbs with their classical sources; "
                "it never changes a dose.</p></div>")
        with gr.Column(elem_classes="ay-card"):
            gr.Markdown("**Photo or PDF of your prescription** (optional)")
            pfile = gr.File(show_label=False, file_count="single",
                            file_types=[".jpg", ".jpeg", ".png", ".webp", ".pdf"], type="filepath")
            pcloud = gr.Checkbox(value=False, visible=sarvam_enabled(),
                                 label="If my prescription is handwritten, I agree to send this file to Sarvam AI "
                                       "(an Indian AI company) to read it. It is not stored by AyurSaarthi.")
            pread = gr.Button("Read from photo / PDF", elem_classes="ay-big")
            pmsg = gr.Markdown(visible=False)
            p = gr.Textbox(lines=4, label="Your Vaidya's prescription",
                           placeholder="Ashwagandha churna with warm water at bedtime; Triphala after food")
            gr.HTML("<small>Your file is read once and deleted straight away; it is not stored. "
                    "This demo is for testing: please do not upload real patient documents.</small>")
        pbtn = gr.Button("Explain", variant="primary", elem_classes="ay-big")

        def do_read(path, cloud):
            text, msg = read_prescription(path, allow_cloud=bool(cloud))
            return (gr.update(value=text) if text else gr.update(),
                    gr.update(value=msg, visible=True), None)

        pread.click(lambda: gr.update(value="Reading your file… this can take up to a minute.", visible=True),
                    None, pmsg, queue=False).then(
            do_read, [pfile, pcloud], [p, pmsg, pfile], concurrency_limit=4)
        pout = gr.Markdown(elem_classes="ay-answer", visible=False)
        pbtn.click(show(ui_explain), p, pout)

    with gr.Column(visible=False, elem_classes="ay-page") as sec["Department Finder"]:
        gr.HTML("<div class='ay-sec'><h2>Which department should you visit?</h2>"
                "<p>Describe the problem in your own words.</p></div>")
        with gr.Column(elem_classes="ay-card"):
            c = gr.Textbox(label="Your problem", placeholder="Knee pain and stiffness for 3 months")
        cbtn = gr.Button("Find department", variant="primary", elem_classes="ay-big")
        cout = gr.Markdown(elem_classes="ay-answer", visible=False)
        cbtn.click(show(ui_route), c, cout)

    with gr.Column(visible=False, elem_classes="ay-page") as sec["Prakriti Intake"]:
        build_intake(E.route, ref_store)

    with gr.Column(visible=False, elem_classes="ay-page") as sec["Daily Check-in"]:
        ref_box, remembered = build_checkin(ui_explain, ref_store)

    with gr.Column(visible=False, elem_classes="ay-page ay-gate") as gate:
        gr.HTML("<div class='ay-sec'><h2>Vaidya sign-in</h2><p>Enter the Vaidya PIN once. "
                "It stays unlocked until you close or reload this page.</p></div>")
        with gr.Column(elem_classes="ay-card"):
            pin_box = gr.Textbox(label="Vaidya PIN", type="password", placeholder="••••")
        unlock = gr.Button("Unlock", variant="primary", elem_classes="ay-big")
        gate_msg = gr.HTML()

    with gr.Column(visible=False, elem_classes="ay-page") as sec["Vaidya Dashboard"]:
        dash_refresh, dash_outs = build_dashboard(pin_state)

    with gr.Column(visible=False, elem_classes="ay-page") as sec["Treatment Monitor"]:
        mon_refresh, mon_outs = build_monitor(pin_state)

    gr.HTML(f"<div class='ay-foot'>{DISCLAIMER}<br>AyurParam © BharatGen, CC-BY-4.0 · Code Apache-2.0 · "
            "<a href='https://github.com/chingbsmtry11/ayursaarthi' target='_blank'>Source code</a> · "
            "<a href='/api/docs' target='_blank'>API</a></div>")

    names = PATIENT + VAIDYA

    def render(m, ps, vs, pin):
        vaidya = m == MODES[1]
        unlocked = bool(pin)
        shown = (vs if unlocked else None) if vaidya else ps
        return ([gr.update(visible=not vaidya), gr.update(visible=vaidya and unlocked),
                 gr.update(visible=vaidya and not unlocked)] + [gr.update(visible=n == shown) for n in names])

    layout = [pnav, vnav, gate] + [sec[n] for n in names]
    for trigger in (mode.change, pnav.change, vnav.change):
        trigger(render, [mode, pnav, vnav, pin_state], layout)

    def do_unlock(pin, vs):
        if not _pin_ok(pin):
            return ["", "<div class='ay-note'>Wrong PIN.</div>"] + [gr.update()] * (len(layout) + 5)
        pin = pin.strip() or "open"  # no VAIDYA_PIN set on this server: any entry opens the demo
        return [pin, ""] + render(MODES[1], PATIENT[0], vs, pin) + [*dash_refresh(pin), *mon_refresh(pin)]

    unlock_out = [pin_state, gate_msg] + layout + dash_outs + mon_outs
    unlock.click(do_unlock, [pin_box, vnav], unlock_out)
    pin_box.submit(do_unlock, [pin_box, vnav], unlock_out)

    demo.load(lambda r: (r or "", _remembered(r)), ref_store, [ref_box, remembered])

if __name__ == "__main__":
    demo.launch(server_name=os.getenv("HOST", "127.0.0.1"), server_port=int(os.getenv("PORT", "7860")),
                theme=THEME, css=ALERT_CSS + THEME_CSS, js=FORCE_LIGHT, head=HEAD, max_file_size="10mb")
