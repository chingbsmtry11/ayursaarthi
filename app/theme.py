"""Look and feel: soft green, centred search, pill tabs. Light mode only, so the demo looks the same
on every laptop and projector."""
import gradio as gr

THEME = gr.themes.Soft(
    primary_hue=gr.themes.colors.green,
    neutral_hue=gr.themes.colors.stone,
    font=[gr.themes.GoogleFont("Plus Jakarta Sans"), "Segoe UI", "Arial", "sans-serif"],
).set(
    body_background_fill="linear-gradient(180deg, #F3F8F2 0%, #F8FAF6 45%, #FBFBF8 100%)",
    block_border_width="0px",
    block_shadow="none",
    button_primary_background_fill="#1F7A4D",
    button_primary_background_fill_hover="#18663F",
    button_primary_text_color="#FFFFFF",
    block_title_background_fill="transparent",
    block_title_text_color="#1E3528",
    block_title_text_weight="700",
    block_title_text_size="15px",
    block_title_padding="0 0 6px 0",
    block_label_background_fill="transparent",
    block_label_text_color="#1E3528",
    block_label_text_weight="700",
    block_label_text_size="15px",
    block_label_padding="0 0 6px 0",
    checkbox_label_background_fill_selected="#1F7A4D",
    checkbox_label_text_color_selected="#FFFFFF",
    slider_color="#1F7A4D",
)

# Gradio follows the computer's dark mode; keep the demo light everywhere.
FORCE_LIGHT = """() => { document.body.classList.remove('dark');
  new MutationObserver(() => document.body.classList.remove('dark'))
    .observe(document.body, {attributes: true, attributeFilter: ['class']}); }"""

LEAF = ("<svg width='30' height='30' viewBox='0 0 24 24' fill='none' aria-hidden='true'>"
        "<path d='M12 21c0-6 3-11 9-13-1 7-4 11-9 13z' fill='#3FA66B'/>"
        "<path d='M12 21C12 15 9 10 3 8c1 7 4 11 9 13z' fill='#2E8B57'/>"
        "<path d='M12 21V9' stroke='#1F5E3B' stroke-width='1.4' stroke-linecap='round'/></svg>")

HEADER = f"""<div class='ay-header'>
  <div class='ay-brand'>{LEAF}<span class='ay-name'>AyurSaarthi</span><span class='ay-badge'>by AyurParam</span></div>
  <div class='ay-links'><a href='https://github.com/chingbsmtry11/ayursaarthi' target='_blank'>Source code</a>
  <a href='/api/docs' target='_blank'>API</a></div>
</div>"""

HERO = """<div class='ay-hero'><h1>Where should we start?</h1>
<p>Ask about Ayurvedic herbs, classical verses and concepts in English, हिन्दी or Hinglish.<br>Every answer cites a verse, or says it has none.</p></div>"""

JOURNEY = """<p class='ay-journey'><b>Patient journey:</b> Department Finder (M1) → Prakriti Intake (M2) →
Vaidya Dashboard → Prescription Explainer (M3) → Daily Check-in and Treatment Monitor (M4) · Dravya Kosha (M5) any time.
Vaidya screens: switch to <b>For Vaidya</b> at the top. Demo patient <code>DEMO-01</code>.</p>"""

CSS = """
.gradio-container { max-width: 1180px !important; margin: 0 auto !important; }
footer { opacity: .7; }
.ay-header { display:flex; justify-content:space-between; align-items:center; padding:14px 4px 16px;
  border-bottom:1px solid #E3EADF; margin-bottom:8px; }
.ay-brand { display:flex; align-items:center; gap:10px; }
.ay-name { font-size:26px; font-weight:700; color:#173B2A; letter-spacing:-.3px; }
.ay-badge { font-size:13px; color:#4B5F53; border:1px solid #D6E2D3; background:#F4F8F2; padding:3px 9px; border-radius:8px; }
.ay-links a { color:#4B5F53 !important; text-decoration:none; font-size:14px; margin-left:18px; }
.ay-links a:hover { color:#1F7A4D !important; }
.ay-hero { text-align:center; padding:48px 12px 18px; }
.ay-hero h1 { font-size:44px !important; font-weight:700 !important; color:#14281D !important; margin:0 0 10px !important; letter-spacing:-.6px; }
.ay-hero p { font-size:17px; color:#4B5F53; margin:0; }
.ay-journey { text-align:center; font-size:13px; color:#5B6B61; margin:6px 0 4px; }

/* pill tabs */
.ay-tabs > div[role=tablist], .ay-tabs .tab-wrapper, .ay-tabs .tab-container { justify-content:center !important; border:none !important; gap:6px; flex-wrap:wrap; }
.ay-tabs button[role=tab] { border-radius:999px !important; padding:7px 16px !important; font-size:15px !important;
  color:#3D5246 !important; border:none !important; background:transparent !important; }
.ay-tabs button[role=tab][aria-selected=true] { background:#DCEFDF !important; color:#16502F !important; font-weight:600 !important; }
.ay-tabs button[role=tab]::after, .ay-tabs button[role=tab][aria-selected=true]::after { display:none !important; }

/* search pill */
.ay-search { max-width:820px; margin:8px auto 4px !important; background:#FFFFFF; border:1px solid #DCE6D8 !important;
  border-radius:999px !important; box-shadow:0 8px 30px rgba(31,90,55,.10); padding:6px 8px 6px 20px !important;
  align-items:center !important; flex-wrap:nowrap !important; }
.ay-search textarea, .ay-search input { border:none !important; box-shadow:none !important; background:transparent !important;
  font-size:17px !important; padding:10px 4px !important; }
.ay-search .block, .ay-search label, .ay-search .wrap { border:none !important; background:transparent !important; box-shadow:none !important; }
.ay-go { min-width:48px !important; max-width:48px !important; height:48px !important; border-radius:999px !important;
  font-size:20px !important; padding:0 !important; }
.ay-chips { justify-content:center !important; gap:8px !important; margin:10px auto 6px !important; flex-wrap:wrap !important; }
.ay-chip { flex:0 0 auto !important; min-width:0 !important; border-radius:999px !important; background:#FFFFFF !important;
  border:1px solid #D6E2D3 !important; color:#2B4234 !important; font-size:13.5px !important; font-weight:500 !important;
  padding:6px 14px !important; box-shadow:none !important; }
.ay-chip:hover { border-color:#3FA66B !important; background:#F1F8F1 !important; }
.ay-answer { max-width:900px; margin:18px auto 0 !important; background:#FFFFFF; border:1px solid #E3EADF !important;
  border-radius:18px !important; padding:6px 22px !important; box-shadow:0 4px 18px rgba(31,90,55,.06); }
.ay-answer > div, .ay-answer .prose, .ay-answer .md { border:none !important; box-shadow:none !important; background:transparent !important; }
.ay-answer table { border-collapse:collapse; }
.ay-answer th, .ay-answer td { border:1px solid #E3EADF !important; }
.ay-answer th { background:#F4F8F2; }
.ay-panel { max-width:980px; margin:14px auto 0 !important; }
.ay-panel h3 { color:#14281D; }
.ay-foot { text-align:center; font-size:13px; color:#5B6B61; border-top:1px solid #E3EADF; padding-top:16px; margin-top:28px; }
.ay-foot a { color:#3D5246 !important; }

/* "more tabs" menu (narrow screens) */
.ay-tabs .overflow-menu > button::before { content:"More"; font-size:14px; margin-right:6px; }
.ay-tabs .overflow-menu > button { display:inline-flex !important; align-items:center; border:1px solid #D6E2D3 !important; border-radius:999px !important; background:#FFFFFF !important;
  padding:6px 12px !important; color:#2B4234 !important; }
.ay-tabs .overflow-dropdown { right:0 !important; left:auto !important; border-radius:14px !important; border:1px solid #E3EADF !important;
  box-shadow:0 12px 32px rgba(20,40,29,.12) !important; padding:6px !important; background:#FFFFFF !important; max-width:calc(100vw - 32px); }
.ay-tabs .overflow-dropdown button { border-radius:10px !important; padding:10px 14px !important; text-align:left !important; }


/* patient / Vaidya switch */
.ay-mode { max-width:460px; margin:4px auto 10px !important; background:#E4EDE2 !important; border-radius:999px !important; padding:4px !important; }
.ay-mode .wrap { display:flex !important; flex-wrap:nowrap !important; gap:0 !important; }
.ay-mode label { flex:1 1 0 !important; justify-content:center !important; border:none !important; background:transparent !important;
  border-radius:999px !important; padding:9px 0 !important; font-weight:600 !important; color:#4B5F53 !important; box-shadow:none !important; }
.ay-mode label.selected { background:#FFFFFF !important; color:#16502F !important; box-shadow:0 2px 8px rgba(0,0,0,.08) !important; }
.ay-mode input, .ay-nav input, .ay-three input, .ay-scale input { display:none !important; }

/* section menu (original names) */
.ay-nav { margin:0 auto 6px !important; border-bottom:1px solid #E3EADF !important; padding-bottom:8px !important; }
.ay-nav .wrap { display:flex !important; justify-content:safe center !important; gap:6px !important; }
.ay-nav label { border:none !important; background:transparent !important; box-shadow:none !important; border-radius:999px !important;
  padding:7px 14px !important; color:#3D5246 !important; font-size:15px !important; white-space:nowrap !important; }
.ay-nav label.selected { background:#DCEFDF !important; color:#16502F !important; font-weight:700 !important; }

/* pages, cards, headings */
.ay-page { max-width:860px; margin:0 auto !important; }
.ay-card { background:#FFFFFF !important; border:1px solid #E3EADF !important; border-radius:18px !important; padding:16px !important; }
.ay-sec h2 { font-size:22px; color:#14281D; margin:14px 0 6px; }
.ay-sec p { color:#4B5F53; font-size:15px; line-height:1.5; margin:0 0 6px; }
.ay-small { font-size:13px; color:#5B6B61; }
.ay-big { min-height:52px !important; font-size:16px !important; border-radius:14px !important; }
.ay-btn-sec { background:#FFFFFF !important; border:1px solid #D6E2D3 !important; color:#2B4234 !important; }
.ay-note { background:#FFF7E6; border:1px solid #F2DDB0; color:#6B4A00; border-radius:12px; padding:10px 14px; margin-top:10px; }
.ay-done { background:#EEF7EF; border:1px solid #CFE6D3; color:#16502F; border-radius:14px; padding:14px 16px; margin-top:10px; }

/* step-by-step questionnaire */
.ay-step-top { display:flex; justify-content:space-between; font-size:15px; color:#1E3528; }
.ay-step-top span { color:#5B6B61; font-size:14px; }
.ay-bar { height:8px; background:#E4EDE2; border-radius:99px; overflow:hidden; margin:8px 0 6px; }
.ay-bar div { height:100%; background:#1F7A4D; border-radius:99px; }
.ay-step-sub { font-size:13.5px; color:#5B6B61; margin-bottom:6px; }
.ay-opts .wrap { display:flex !important; flex-direction:column !important; gap:8px !important; }
.ay-opts label { width:100% !important; border:1.5px solid #DCE6D8 !important; border-radius:14px !important; padding:12px 14px !important;
  background:#FFFFFF !important; box-shadow:none !important; font-size:15px !important; }
.ay-opts label.selected { border-color:#1F7A4D !important; background:#EEF7EF !important; font-weight:600 !important; color:#14281D !important; }
.ay-navbtns { gap:10px !important; }

/* check-in: colour scale and big three-way buttons */
.ay-scale .wrap { display:grid !important; grid-template-columns:repeat(11, 1fr) !important; gap:4px !important; }
.ay-scale label { justify-content:center !important; border:none !important; border-radius:10px !important; padding:10px 0 !important;
  font-weight:700 !important; color:#14281D !important; box-shadow:none !important; min-width:0 !important; }
.ay-scale label:nth-child(1){background:#CFEBD6 !important} .ay-scale label:nth-child(2){background:#D9EFD2 !important}
.ay-scale label:nth-child(3){background:#E3F0C9 !important} .ay-scale label:nth-child(4){background:#EEF0C0 !important}
.ay-scale label:nth-child(5){background:#F6EAB5 !important} .ay-scale label:nth-child(6){background:#F9DFA8 !important}
.ay-scale label:nth-child(7){background:#F9D19C !important} .ay-scale label:nth-child(8){background:#F7C090 !important}
.ay-scale label:nth-child(9){background:#F3AC86 !important} .ay-scale label:nth-child(10){background:#EE987F !important}
.ay-scale label:nth-child(11){background:#E8857A !important}
.ay-scale label.selected { outline:3px solid #14281D !important; outline-offset:1px; }
.ay-scale-lbl { display:flex; justify-content:space-between; font-size:12.5px; color:#5B6B61; margin-top:-2px; }
.ay-three .wrap { display:grid !important; grid-template-columns:repeat(3, 1fr) !important; gap:8px !important; }
.ay-three label { justify-content:center !important; border:1.5px solid #DCE6D8 !important; border-radius:14px !important; padding:12px 4px !important;
  background:#FFFFFF !important; font-weight:600 !important; box-shadow:none !important; min-width:0 !important; }
.ay-three label.selected { border-color:#1F7A4D !important; background:#EEF7EF !important; color:#16502F !important; }
.ay-remember { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:4px 10px; background:#EEF7EF; border:1px solid #CFE6D3;
  border-radius:14px; padding:10px 14px; font-size:14px; color:#1E3528; }
.ay-remember b { color:#16502F; } .ay-remember span { font-size:12.5px; color:#5B6B61; }

/* Vaidya intake cards */
.ay-icard { background:#FFFFFF; border:1px solid #E3EADF; border-radius:16px; padding:14px 16px; margin-bottom:10px; }
.ay-row { display:flex; justify-content:space-between; align-items:center; gap:8px; }
.ay-pill { font-size:12px; font-weight:700; padding:4px 10px; border-radius:99px; white-space:nowrap; }
.ay-pill.wait { background:#FFF3D6; color:#8A5A00; } .ay-pill.ok { background:#DCEFDF; color:#16502F; } .ay-pill.rej { background:#FDE2DE; color:#8A2A1C; }
.ay-tbar { display:flex; gap:4px; height:9px; margin:10px 0 6px; } .ay-tbar div { border-radius:99px; }
"""

# Phone rules go straight into <head>: Gradio scopes custom CSS inside its container, which would stop
# these from reaching the outer page padding.
HEAD = """<style>
@media (max-width: 640px) {
  .gradio-container { min-width:0 !important; width:100% !important; max-width:100vw !important; overflow-x:hidden !important; }
  .gradio-container .main, .gradio-container .main > .wrap, .gradio-container main.contain, .ay-tabs, .ay-tabs .tab-wrapper,
  .ay-tabs .tab-container, .ay-tabs .tabitem, .ay-search, .ay-chips, .ay-answer, .ay-panel {
    min-width:0 !important; max-width:100% !important; }
  .app { padding-left:12px !important; padding-right:12px !important; }
  .app > .wrap, main.contain { padding-left:0 !important; padding-right:0 !important; margin-left:0 !important; margin-right:0 !important; }
  .ay-header { padding:8px 0 12px; }
  .ay-brand { gap:8px; }
  .ay-brand svg { width:24px; height:24px; }
  .ay-name { font-size:21px; }
  .ay-badge { font-size:11px; padding:2px 7px; white-space:nowrap; }
  .ay-links { display:none; }
  .ay-tabs button[role=tab] { font-size:13.5px !important; padding:6px 10px !important; }
  .ay-mode { margin:2px 0 8px !important; max-width:100% !important; }
  .gradio-container .ay-nav .wrap { flex-wrap:nowrap !important; overflow-x:auto !important; justify-content:flex-start !important;
    scrollbar-width:none; -webkit-overflow-scrolling:touch; }
  .ay-nav .wrap::-webkit-scrollbar { display:none; }
  .ay-nav label { font-size:14px !important; padding:7px 12px !important; }
  .ay-nav, .ay-mode, .ay-page, .ay-card { min-width:0 !important; max-width:100% !important; }
  .ay-sec h2 { font-size:20px; }
  .ay-scale label { padding:9px 0 !important; font-size:13px !important; }
  .ay-card { padding:14px !important; }
  .ay-tabs .tab-wrapper { flex-wrap:nowrap !important; justify-content:space-between !important; align-items:center !important; }
  .ay-tabs div[role=tablist] { flex-wrap:nowrap !important; justify-content:flex-start !important; }
  .ay-hero { padding:16px 2px 8px; }
  html body .gradio-container .contain .ay-hero h1 { font-size:27px !important; line-height:1.2 !important; margin-bottom:8px !important; }
  html body .gradio-container .contain .ay-hero p { font-size:14.5px !important; line-height:1.5 !important; }
  html body .gradio-container .contain .ay-hero { padding:14px 2px 6px !important; }
  .ay-chips > button:nth-child(n+4) { display:none !important; }
  .ay-journey { display:none !important; }
  .ay-hero p { font-size:15px; line-height:1.5; }
  .ay-search { max-width:100%; padding:4px 4px 4px 14px !important; margin:6px 0 2px !important; }
  .ay-search > div:first-child { min-width:0 !important; }
  .ay-search textarea, .ay-search input { font-size:16px !important; }
  .ay-go { min-width:42px !important; max-width:42px !important; height:42px !important; }
  .ay-chips { gap:6px !important; margin:8px 0 2px !important; }
  .ay-chip { font-size:12.5px !important; padding:5px 11px !important; }
  .ay-answer { padding:2px 12px !important; border-radius:14px !important; margin-top:12px !important; }
  .ay-answer table { display:block; overflow-x:auto; }
  .ay-panel { margin-top:6px !important; }
  .ay-tabs .tabitem .row:not(.ay-search):not(.ay-chips) { flex-direction:column !important; }
  .ay-tabs .tabitem .row:not(.ay-search):not(.ay-chips) { align-items:stretch !important; }
  .ay-tabs .tabitem .row:not(.ay-search):not(.ay-chips) > * { width:auto !important; min-width:0 !important; max-width:100% !important;
    flex:0 0 auto !important; box-sizing:border-box !important; }
  .ay-tabs .tabitem, .ay-tabs .tabitem .column, .ay-tabs .tabitem .block { min-width:0 !important; max-width:100% !important; box-sizing:border-box !important; }
  .ay-tabs .tab-wrapper { max-width:100% !important; box-sizing:border-box !important; }
  .ay-journey { font-size:12px; }
  .ay-foot { font-size:12px; }
}
</style>"""
