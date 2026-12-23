"""dist/gitlog.svg: a terminal card with my latest public commits and PRs (GitHub events API)."""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "vero0996")
SKIP = {f"{USER}/{USER}"}  # profile repo: its commits are bots and README edits


def api(path):
    req = urllib.request.Request(f"https://api.github.com/{path}",
                                 headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def fetch():
    return api(f"users/{USER}/events/public?per_page=100")


def head_message(repo, sha):
    """Push events may not list commits any more; look the head commit up instead."""
    try:
        return api(f"repos/{repo}/commits/{sha}")["commit"]["message"].splitlines()[0]
    except Exception:
        return "pushed new commits"


def ago(iso):
    s = (datetime.now(timezone.utc) - datetime.fromisoformat(iso.replace("Z", "+00:00"))).total_seconds()
    for unit, n in (("d", 86400), ("h", 3600), ("m", 60)):
        if s >= n:
            return f"{int(s // n)}{unit} ago"
    return "now"


def rows(events):
    out = []
    for e in events:
        repo = e["repo"]["name"]
        if repo in SKIP:
            continue
        p = e.get("payload", {})
        if e["type"] == "PushEvent":
            commits = p.get("commits") or []
            if commits:
                for c in reversed(commits):
                    out.append((c["sha"][:7], repo.split("/")[-1], c["message"].splitlines()[0],
                                ago(e["created_at"]), "#FFE5A5"))
            elif p.get("head"):
                msg = head_message(repo, p["head"]) if "GITHUB_TOKEN" in os.environ else "pushed new commits"
                out.append((p["head"][:7], repo.split("/")[-1], msg, ago(e["created_at"]), "#FFE5A5"))
        elif e["type"] == "PullRequestEvent" and p.get("action") in ("opened", "closed"):
            pr = p["pull_request"]
            verb = "merged" if pr.get("merged") else p["action"]
            out.append((f"PR#{pr['number']}", repo.split("/")[-1], f"{verb}: {pr['title']}", ago(e["created_at"]), "#FFB3C6"))
        elif e["type"] == "CreateEvent" and p.get("ref_type") == "repository":
            out.append(("new", repo.split("/")[-1], "created repository", ago(e["created_at"]), "#A0E7E5"))
        if len(out) >= 7:
            break
    return out[:7]


def cut(s, n):
    return s if len(s) <= n else s[: n - 1] + "…"


def build(items):
    W, LH, TOP = 900, 26, 70
    H = TOP + LH * max(len(items), 1) + 26
    o = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <defs><style>
    text {{ font: 13px 'JetBrains Mono','Cascadia Code','SF Mono',Consolas,monospace; }}
    .p {{ fill: #FFB3C6; font-weight: 700; }} .a {{ fill: #C3A6FF; }} .c {{ fill: #EDE7FF; }}
    .r {{ fill: #A0E7E5; }} .m {{ fill: #EDE7FF; }} .t {{ fill: #8B86A8; }}
    .row {{ animation: in .5s ease-out both; }} @keyframes in {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
  </style></defs>
  <rect width="{W}" height="{H}" rx="16" fill="#14112A" stroke="#3A2F5C"/>
  <path d="M0 16 a16 16 0 0 1 16 -16 h{W-32} a16 16 0 0 1 16 16 v14 h-{W} z" fill="#2B1C4D"/>
  <circle cx="22" cy="16" r="5" fill="#FFB3C6"/><circle cx="40" cy="16" r="5" fill="#FFE5A5"/><circle cx="58" cy="16" r="5" fill="#A0E7E5"/>
  <text x="28" y="56"><tspan class="p">vero</tspan><tspan class="a">@commit</tspan><tspan class="c"> ~ $ git log --all --oneline -n {len(items) or 0}</tspan></text>
''']
    if not items:
        o.append(f'  <text x="28" y="{TOP+18}" class="t">no public activity in the last 90 days</text>')
    for i, (sha, repo, msg, when, col) in enumerate(items):
        y = TOP + 18 + i * LH
        o.append(f'''  <g class="row" style="animation-delay:{i*.12:.2f}s"><text x="28" y="{y}" style="fill:{col}">{escape(sha)}</text>
    <text x="110" y="{y}" class="r">{escape(cut(repo, 22))}</text><text x="300" y="{y}" class="m">{escape(cut(msg, 52))}</text>
    <text x="{W-28}" y="{y}" class="t" text-anchor="end">{escape(when)}</text></g>''')
    o.append("</svg>\n")
    return "\n".join(o)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "dist/gitlog.svg"
    demo = [{"type": "PushEvent", "repo": {"name": "vero0996/neetcode-submissions"}, "created_at": "2026-12-22T17:00:00Z",
             "payload": {"commits": [{"sha": "a1b2c3d4", "message": "Add kth largest element in a stream"}]}}]
    events = demo if "--demo" in sys.argv else fetch()
    open(out, "w", encoding="utf-8").write(build(rows(events)))
    print("wrote", out)
