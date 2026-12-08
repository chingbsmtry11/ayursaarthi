"""One emergency banner used everywhere (Ask, Department Finder, Prakriti Intake, Daily Check-in).

Large, red, at the top of the result, with tap-to-call buttons for 108 (ambulance) and 112 (all emergencies).
"""

CSS = """
.ayur-emergency{background:#b91c1c;color:#fff;border:4px solid #fecaca;border-radius:14px;
  padding:18px 22px;margin:4px 0 16px;box-shadow:0 0 0 4px rgba(185,28,28,.25);animation:ayur-pulse 1.6s ease-in-out 3}
.ayur-emergency .t{font-size:1.6rem;font-weight:800;line-height:1.25;margin:0 0 6px;color:#fff}
.ayur-emergency .m{font-size:1.15rem;line-height:1.45;margin:0 0 14px;color:#fff}
.ayur-emergency .calls{display:flex;gap:12px;flex-wrap:wrap}
.ayur-emergency a.call{background:#fff;color:#b91c1c !important;font-weight:800;font-size:1.2rem;
  padding:10px 20px;border-radius:10px;text-decoration:none !important}
@keyframes ayur-pulse{0%,100%{box-shadow:0 0 0 4px rgba(185,28,28,.25)}50%{box-shadow:0 0 0 14px rgba(185,28,28,.05)}}
"""


def emergency_banner(message: str) -> str:
    return ("<div class='ayur-emergency' role='alert'>"
            "<div class='t'>🚨 EMERGENCY: GET HELP NOW</div>"
            f"<div class='m'>{message}</div>"
            "<div class='calls'><a class='call' href='tel:108'>📞 Call 108 (Ambulance)</a>"
            "<a class='call' href='tel:112'>📞 Call 112</a></div></div>\n\n")
