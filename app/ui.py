"""AyurSaarthi web app (Gradio): seven tabs covering the five modules. Every answer shows its classical citation, warnings and the disclaimer.

Run: python -m app.ui      (serves on 127.0.0.1:7860; put Caddy in front for HTTPS)
"""
import os

import gradio as gr

from agents.pipeline import AyurSaarthi
from app.alerts import CSS as ALERT_CSS, emergency_banner
from app.m2_ui import build_m2_tabs
from app.m4_ui import build_m4_tabs
from app.theme import CSS as THEME_CSS, FORCE_LIGHT, HEADER, HERO, JOURNEY, THEME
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

with gr.Blocks(title="AyurSaarthi") as demo:
    gr.HTML(HEADER)
    with gr.Tabs(elem_classes="ay-tabs"):
        with gr.Tab("Dravya Kosha"):
            gr.HTML(HERO)
            with gr.Row(elem_classes="ay-search"):
                q = gr.Textbox(show_label=False, container=False, scale=1, lines=1, max_lines=3,
                               placeholder="Ask about a herb or concept (English / हिन्दी / Hinglish)…")
                go = gr.Button("➜", variant="primary", elem_classes="ay-go", scale=0)
            with gr.Row(elem_classes="ay-chips"):
                chips = [gr.Button(e, size="sm", elem_classes="ay-chip", scale=0) for e in EXAMPLES]
            out = gr.Markdown(elem_classes="ay-answer", visible=False)
            gr.HTML(JOURNEY)
            q.submit(show(ui_ask), q, out)
            go.click(show(ui_ask), q, out)
            for b, e in zip(chips, EXAMPLES):
                b.click(lambda e=e: (e, gr.update(value=ui_ask(e), visible=True)), None, [q, out])
        with gr.Tab("Prescription Explainer"):
            with gr.Column(elem_classes="ay-panel"):
                gr.Markdown("### Understand your prescription\nPaste what your Vaidya wrote. AyurSaarthi explains "
                            "the terms and herbs with their classical sources; it never changes a dose.")
                p = gr.Textbox(lines=4, label="Your Vaidya's prescription",
                               placeholder="Ashwagandha churna with warm water at bedtime; Triphala after food")
                pbtn = gr.Button("Explain", variant="primary")
                pout = gr.Markdown(elem_classes="ay-answer", visible=False)
                pbtn.click(show(ui_explain), p, pout)
        with gr.Tab("Department Finder"):
            with gr.Column(elem_classes="ay-panel"):
                gr.Markdown("### Which department should you visit?\nDescribe the problem in your own words.")
                c = gr.Textbox(label="Your problem", placeholder="Knee pain and stiffness for 3 months")
                cout = gr.Markdown(elem_classes="ay-answer", visible=False)
                gr.Button("Find department", variant="primary").click(show(ui_route), c, cout)
        build_m2_tabs(E.route)
        build_m4_tabs(ui_explain)
    gr.HTML(f"<div class='ay-foot'>{DISCLAIMER}<br>AyurParam © BharatGen, CC-BY-4.0 · Code Apache-2.0 · "
            "<a href='https://github.com/chingbsmtry11/ayursaarthi' target='_blank'>Source code</a> · "
            "<a href='/api/docs' target='_blank'>API</a></div>")

if __name__ == "__main__":
    demo.launch(server_name=os.getenv("HOST", "127.0.0.1"), server_port=int(os.getenv("PORT", "7860")),
                theme=THEME, css=ALERT_CSS + THEME_CSS, js=FORCE_LIGHT)
