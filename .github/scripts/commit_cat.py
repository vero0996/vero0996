"""Update Commit the cat when someone opens a 'commit: <action>' issue.

Reads ACTION and USER_LOGIN from environment variables (never from the shell command line),
keeps state in .github/commit_state.json, draws assets/commit.svg, and points the
README block between <!-- COMMIT:START --> and <!-- COMMIT:END --> at the new picture.
Run with --render to redraw the picture from the saved state without counting a visit.
"""
import json
import os
import re
import sys
from datetime import datetime, timezone
from xml.sax.saxutils import escape

STATE_FILE = ".github/commit_state.json"
README = "README.md"
SVG = "assets/commit.svg"
RAW = "https://raw.githubusercontent.com/vero0996/vero0996/main/assets/commit.svg"

QUOTES = {
    "feed": "nom nom. thank you for the fish!",
    "pet": "purrrrr. ok, one more.",
    "bug": "a bug! *pounces* ... squashed.",
    "idle": "purr. the build is green.",
}
MOODS = [(0, "content"), (10, "happy"), (25, "adoring"), (50, "legendary")]


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            s = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        s = {}
    s.setdefault("feed", 0); s.setdefault("pet", 0); s.setdefault("bug", 0)
    s.setdefault("log", []); s.setdefault("last", "idle")
    return s


def face(action):
    """Eyes and extras for the cat, drawn around a head centred at (0, 0)."""
    if action == "pet":  # happy closed eyes + hearts
        eyes = ('<path d="M-11 -2 q4 -5 8 0 M3 -2 q4 -5 8 0" stroke="#FFB3C6" stroke-width="2.2" '
                'fill="none" stroke-linecap="round"/>')
        extra = ('<path class="float" d="M34 -34 c-3 -5 -10 -2 -6 4 l6 6 6 -6 c4 -6 -3 -9 -6 -4z" fill="#FFB3C6"/>'
                 '<path class="float d2" d="M48 -14 c-2 -3 -7 -1 -4 3 l4 4 4 -4 c3 -4 -2 -6 -4 -3z" fill="#FFB3C6"/>')
    elif action == "bug":  # wide eyes + a little bug
        eyes = '<circle cx="-7" cy="-2" r="4.5" fill="#A0E7E5"/><circle cx="7" cy="-2" r="4.5" fill="#A0E7E5"/>' \
               '<circle cx="-6" cy="-2" r="1.6" fill="#0D0A1C"/><circle cx="8" cy="-2" r="1.6" fill="#0D0A1C"/>'
        extra = ('<g transform="translate(44,-18)"><g class="float"><ellipse rx="6" ry="4.5" fill="#A0E7E5"/>'
                 '<path d="M-4 -3 l-4 -4 M4 -3 l4 -4 M-6 1 h-5 M6 1 h5" stroke="#A0E7E5" stroke-width="1.2"/></g></g>')
    elif action == "feed":  # eating + fish
        eyes = '<ellipse class="eye" cx="-7" cy="-2" rx="2.6" ry="3.4" fill="#FFE5A5"/>' \
               '<ellipse class="eye" cx="7" cy="-2" rx="2.6" ry="3.4" fill="#FFE5A5"/>'
        extra = ('<g transform="translate(46,-12)"><g class="float"><path d="M-10 0 q10 -9 18 0 q-8 9 -18 0z" fill="#FFE5A5"/>'
                 '<path d="M8 0 l7 -6 v12z" fill="#FFE5A5"/><circle cx="-5" cy="-1" r="1.2" fill="#0D0A1C"/></g></g>')
    else:
        eyes = '<ellipse class="eye" cx="-7" cy="-2" rx="2.4" ry="3.2" fill="#FFB3C6"/>' \
               '<ellipse class="eye" cx="7" cy="-2" rx="2.4" ry="3.2" fill="#FFB3C6"/>'
        extra = ""
    return eyes, extra


def render(state):
    action = state.get("last", "idle")
    total = state["feed"] + state["pet"] + state["bug"]
    mood = [m for need, m in MOODS if total >= need][-1]
    eyes, extra = face(action)
    quote = QUOTES.get(action, QUOTES["idle"])
    visitors = " · ".join(f"@{v['user']} {v['did']}" for v in state["log"][:4]) or "nobody yet, be the first"
    W, H = 900, 230

    def chip(x, label, value, col):
        w = 40 + 7.8 * (len(label) + len(str(value)))
        return (f'<g transform="translate({x},176)"><rect width="{w:.0f}" height="26" rx="13" fill="#FFFFFF" fill-opacity=".05" '
                f'stroke="{col}" stroke-opacity=".6"/><text x="14" y="17" class="k">{label}</text>'
                f'<text x="{w-14:.0f}" y="17" text-anchor="end" class="v" fill="{col}">{escape(str(value))}</text></g>', w)

    chips, cx = [], 300
    for label, value, col in [("mood", mood, "#C3A6FF"), ("fed", state["feed"], "#FFE5A5"),
                              ("pets", state["pet"], "#FFB3C6"), ("bugs found", state["bug"], "#A0E7E5")]:
        s, w = chip(cx, label, value, col)
        chips.append(s)
        cx += w + 10

    stars = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" class="tw" style="animation-delay:{d}s"/>'
                    for x, y, r, d in [(60, 72, 1.2, 0), (120, 60, .8, 1), (250, 96, 1, 2), (520, 30, .9, .5),
                                       (640, 54, 1.3, 1.5), (720, 22, .8, 2.5), (860, 44, 1.1, .8), (470, 70, .7, 3)])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0D0A1F"/><stop offset=".7" stop-color="#2B1C4D"/><stop offset="1" stop-color="#5A3470"/></linearGradient>
    <radialGradient id="moon" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#FFF1D6" stop-opacity=".9"/><stop offset="1" stop-color="#FFF1D6" stop-opacity="0"/></radialGradient>
    <clipPath id="f"><rect width="{W}" height="{H}" rx="18"/></clipPath>
    <style>
      .q {{ font: 500 15px 'JetBrains Mono','Cascadia Code','SF Mono',Consolas,monospace; fill: #FFF1F6; }}
      .k {{ font: 600 11px 'Segoe UI','Helvetica Neue',Arial,sans-serif; fill: #CFC6EE; letter-spacing: 1px; }}
      .v {{ font: 700 12px 'JetBrains Mono',Consolas,monospace; }}
      .m {{ font: 11px 'JetBrains Mono',Consolas,monospace; fill: #A79FC9; letter-spacing: .5px; }}
      .h {{ font: 500 11px 'JetBrains Mono',Consolas,monospace; fill: #A79FC9; letter-spacing: 2px; }}
      .tw {{ animation: tw 3.5s ease-in-out infinite; }} @keyframes tw {{ 0%,100% {{ opacity: .3; }} 50% {{ opacity: 1; }} }}
      .eye {{ animation: blink 5s infinite; transform-box: fill-box; transform-origin: center; }}
      @keyframes blink {{ 0%,94%,100% {{ transform: scaleY(1); }} 97% {{ transform: scaleY(.1); }} }}
      .tail {{ animation: wag 2.2s ease-in-out infinite; transform-box: fill-box; transform-origin: 0% 100%; }}
      @keyframes wag {{ 0%,100% {{ transform: rotate(0); }} 50% {{ transform: rotate(12deg); }} }}
      .float {{ animation: fl 2.4s ease-in-out infinite; }} .d2 {{ animation-delay: .8s; }}
      @keyframes fl {{ 0%,100% {{ transform: translateY(0); opacity: .9; }} 50% {{ transform: translateY(-6px); opacity: 1; }} }}
      .bub {{ animation: pop .6s .3s ease-out both; transform-origin: 300px 90px; }}
      @keyframes pop {{ from {{ transform: scale(.9); opacity: 0; }} to {{ transform: none; opacity: 1; }} }}
    </style>
  </defs>
  <g clip-path="url(#f)">
    <rect width="{W}" height="{H}" fill="url(#sky)"/>
    {stars}
    <circle cx="820" cy="64" r="60" fill="url(#moon)"/><circle cx="820" cy="64" r="20" fill="#FFF1D6"/><circle cx="828" cy="58" r="17" fill="#2B1C4D" opacity=".35"/>
    <!-- rooftops -->
    <path d="M0 {H} V170 H60 L90 146 L120 170 H180 V158 H250 V{H}Z" fill="#140F26"/>
    <path d="M620 {H} V176 H690 L720 150 L750 176 H900 V{H}Z" fill="#140F26"/>
    <rect x="70" y="178" width="8" height="9" fill="#FFE5A5" opacity=".8"/><rect x="200" y="172" width="8" height="9" fill="#FFE5A5" opacity=".6"/>
    <rect x="850" y="188" width="8" height="9" fill="#FFE5A5" opacity=".7"/>
    <!-- Commit -->
    <g transform="translate(150,100) scale(1.5)" fill="#0D0A1C">
      <path class="tail" d="M22 36 q26 -2 24 -30 q0 -8 -7 -6 q3 22 -19 28z"/>
      <ellipse cx="8" cy="30" rx="26" ry="20"/>
      <g transform="translate(0,0)">
        <circle r="18"/><path d="M-16 -8 l2 -18 12 11z M16 -8 l-2 -18 -12 11z"/>
        <path d="M-12 -11 l1 -9 6 6z M12 -11 l-1 -9 -6 6z" fill="#FFB3C6" opacity=".8"/>
        {eyes}
        <path d="M-2 5 l2 2 2 -2z" fill="#FFB3C6"/>
        {extra}
      </g>
    </g>
    <!-- speech bubble -->
    <g class="bub">
      <path d="M300 56 h{24 + 9.1*len(quote):.0f} a14 14 0 0 1 14 14 v20 a14 14 0 0 1 -14 14 h-{24 + 9.1*len(quote):.0f} a14 14 0 0 1 -14 -14 v-8 l-16 -6 l16 -4 v-2 a14 14 0 0 1 14 -14z" fill="#FFFFFF" fill-opacity=".07" stroke="#FFB3C6" stroke-opacity=".5"/>
      <text x="312" y="86" class="q">"{escape(quote)}"</text>
    </g>
    <text x="300" y="148" class="m">last visitors: {escape(visitors)}</text>
    {"".join(chips)}
    <text x="28" y="30" class="h">~/commit · chief bug inspector</text>
  </g>
</svg>
'''


def block(state):
    v = state["feed"] + state["pet"] + state["bug"]
    return (f'<!-- COMMIT:START -->\n<img src="{RAW}?v={v}" width="100%" '
            f'alt="Commit the cat, mood and visit counters" />\n<!-- COMMIT:END -->')


def save(state):
    os.makedirs(os.path.dirname(SVG), exist_ok=True)
    with open(SVG, "w", encoding="utf-8") as f:
        f.write(render(state))
    with open(README, encoding="utf-8") as f:
        text = f.read()
    text = re.sub(r"<!-- COMMIT:START -->.*?<!-- COMMIT:END -->", lambda _: block(state), text, flags=re.S)
    with open(README, "w", encoding="utf-8") as f:
        f.write(text)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def main():
    out_path = os.environ.get("GITHUB_OUTPUT", os.devnull)
    state = load_state()
    if "--render" in sys.argv:
        save(state)
        return
    action = os.environ.get("ACTION", "").strip().lower()
    user = re.sub(r"[^A-Za-z0-9-]", "", os.environ.get("USER_LOGIN", ""))[:39]
    if action not in ("feed", "pet", "bug") or not user:
        print("unknown action or user; nothing to do")
        with open(out_path, "a") as out:
            out.write("valid=false\n")
        return
    state[action] += 1
    state["last"] = action
    did = {"feed": "fed", "pet": "pet", "bug": "bug"}[action]
    state["log"] = ([{"user": user, "did": did, "at": datetime.now(timezone.utc).isoformat(timespec="minutes")}]
                    + state["log"])[:8]
    save(state)
    with open(out_path, "a") as out:
        out.write("valid=true\n")
        out.write(f'reply=Commit says: "{QUOTES[action]}" Thanks @{user}! Your visit is now on the profile.\n')


if __name__ == "__main__":
    main()
