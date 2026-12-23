"""Update Commit the cat in README.md when someone opens a 'commit: <action>' issue.

Reads ACTION and USER from environment variables (never from the shell command line),
keeps state in .github/commit_state.json, and rewrites the block between
<!-- COMMIT:START --> and <!-- COMMIT:END --> in README.md.
"""
import json
import os
import re
from datetime import datetime, timezone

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
    state["visitors"] = ([f"[@{user}](https://github.com/{user}) {emoji}"]
                         + state.get("visitors", []))[:5]

    total = state["feed"] + state["pet"] + state["bug"]
    mood = [m for need, m in MOODS if total >= need][-1]
    face, quote = FACES[action]
    when = datetime.now(timezone.utc).strftime("%b %d, %H:%M UTC")

    block = f"""<!-- COMMIT:START -->
<div align="center">

```
   /\\_/\\
  {face}   "{quote}"
   > ^ <
```

**mood:** {mood} &nbsp;·&nbsp; **fed:** {state['feed']} 🐟 &nbsp;·&nbsp; **pets:** {state['pet']} 🤚 &nbsp;·&nbsp; **bugs found:** {state['bug']} 🐞

</div>

**last visitors:** {' · '.join(state['visitors'])} &nbsp;<sub>(updated {when})</sub>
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
