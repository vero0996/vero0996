"""Update Commit the cat in README.md when someone opens a 'commit: <action>' issue.

Reads ACTION and USER from environment variables (never from the shell command line),
keeps state in .github/commit_state.json, and rewrites the block between
<!-- COMMIT:START --> and <!-- COMMIT:END --> in README.md.
"""
import json
import os
import re
from datetime import datetime, timezone
from urllib.parse import quote


def quote_url(text):
    """Shields.io badge text: '-' must be '--', '_' must be '__', spaces become '_'."""
    text = text.replace("-", "--").replace("_", "__").replace(" ", "_")
    return quote(text, safe="_")

STATE_FILE = ".github/commit_state.json"
README = "README.md"

FACES = {
    "feed": ("( ^o^ )", "nom nom. thank you for the fish!"),
    "pet": ("( =^.^= )", "purrrrr. ok, one more."),
    "bug": ("( o.O )", "a bug! *pounces* ...squashed."),
}
MOODS = [  # (minimum total interactions, mood)
    (0, "😺 content"),
    (10, "😸 happy"),
    (25, "😻 adoring"),
    (50, "🐯 legendary"),
]


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"feed": 0, "pet": 0, "bug": 0, "visitors": []}


def main():
    action = os.environ.get("ACTION", "").strip().lower()
    user = re.sub(r"[^A-Za-z0-9-]", "", os.environ.get("USER_LOGIN", ""))[:39]
    if action not in FACES or not user:
        print("unknown action or user; nothing to do")
        with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as out:
            out.write("valid=false\n")
        return

    state = load_state()
    state[action] = state.get(action, 0) + 1
    emoji = {"feed": "🐟", "pet": "🤚", "bug": "🐞"}[action]
    state["visitors"] = ([f'<a href="https://github.com/{user}">@{user}</a> {emoji}']
                         + state.get("visitors", []))[:5]

    total = state["feed"] + state["pet"] + state["bug"]
    mood = [m for need, m in MOODS if total >= need][-1]
    face, quote = FACES[action]
    when = datetime.now(timezone.utc).strftime("%b %d, %H:%M UTC")

    def badge(label, value, color):
        value = quote_url(value)
        return (f'<img src="https://img.shields.io/badge/{label}-{value}-{color}'
                f'?style=flat-square&labelColor=1A1B27" />')

    block = f"""<!-- COMMIT:START -->
<div align="center">

```
      /\\_/\\
     {face}  ✿   "{quote}"
     /> ♡ <\\
```

{badge('mood', mood, 'C3A6FF')}
{badge('fed', f"{state['feed']} 🐟", 'FFE5A5')}
{badge('pets', f"{state['pet']} 🤚", 'FFB3C6')}
{badge('bugs_found', f"{state['bug']} 🐞", 'A0E7E5')}

<sub><b>last visitors:</b> {' · '.join(state['visitors'])} &nbsp;(updated {when})</sub>

</div>
<!-- COMMIT:END -->"""

    with open(README, encoding="utf-8") as f:
        text = f.read()
    text = re.sub(r"<!-- COMMIT:START -->.*?<!-- COMMIT:END -->", lambda _: block,
                  text, flags=re.S)
    with open(README, "w", encoding="utf-8") as f:
        f.write(text)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as out:
        out.write("valid=true\n")
        out.write(f"reply=Commit says: \"{quote}\" {emoji} Thanks @{user}! "
                  f"Your visit is now on the profile.\n")


if __name__ == "__main__":
    main()
