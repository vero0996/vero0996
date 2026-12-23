"""Build dist/dashboard.svg: a clean stats dashboard in the sunset theme.

Runs in GitHub Actions with GITHUB_TOKEN. Uses only public data.
Run with --demo to render sample numbers without network access.
"""
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timezone
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "vero0996")
EXCLUDE = {  # class labs that would skew the language mix
    "lab_5_tc2007b", "lab_6_tc2007b", "lab_9_tc2007b", "practica_10_imagenes_fastapi_docker",
    "practica_11", "practica_13_ai", "tc2007b_lab_2_kotlin-", "familias_que_suman_E4",
    "tc2005b_2026_193", "tc2005b_2026_CSS_Flexbox", "tc2007b_lab_12", "tc2007b_practica_11",
    "lab_6_anexo_docker", "lab_6_fast_api_tc2007b", "assignment_6", "assignment_6_a01199193",
}
PALETTE = ["#C3A6FF", "#FFB3C6", "#A0E7E5", "#FFE5A5", "#FFC8B0", "#B8C0FF"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    pullRequests { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes { name stargazerCount languages(first: 8, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } }
    }
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
  }
}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def demo():
    import random
    random.seed(4)
    weeks = []
    d0 = date(2025, 12, 21).toordinal()
    for w in range(53):
        weeks.append({"contributionDays": [
            {"date": date.fromordinal(d0 + w * 7 + i).isoformat(),
             "contributionCount": random.choice([0, 0, 0, 1, 2, 3, 5, 8]) if w > 18 else random.choice([0, 0, 1])}
            for i in range(7)]})
    return {
        "followers": {"totalCount": 1}, "pullRequests": {"totalCount": 9},
        "repositories": {"totalCount": 28, "nodes": [
            {"name": "Cyberpath_FULLSTACK_2", "stargazerCount": 0, "languages": {"edges": [
                {"size": 90000, "node": {"name": "JavaScript"}}, {"size": 20000, "node": {"name": "CSS"}}]}},
            {"name": "neetcode-submissions", "stargazerCount": 0, "languages": {"edges": [{"size": 70000, "node": {"name": "Python"}}]}},
            {"name": "hack_sentinela_del_norte", "stargazerCount": 0, "languages": {"edges": [{"size": 30000, "node": {"name": "C++"}}]}},
            {"name": "HACK-MIT-Sloan", "stargazerCount": 0, "languages": {"edges": [{"size": 40000, "node": {"name": "TypeScript"}}]}},
            {"name": "Cyberpath", "stargazerCount": 0, "languages": {"edges": [{"size": 25000, "node": {"name": "C#"}}]}},
        ]},
        "contributionsCollection": {"contributionCalendar": {"totalContributions": 435, "weeks": weeks}},
    }


def streaks(days):
    today = date.today().isoformat()
    counts = [(d["date"], d["contributionCount"]) for d in days if d["date"] <= today]
    longest = run = 0
    for _, c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    cur = 0
    for i, (d, c) in enumerate(reversed(counts)):
        if c:
            cur += 1
        elif i == 0:  # today can still be empty
            continue
        else:
            break
    return cur, longest


def build(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    cur, longest = streaks(days)
    weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]
    active_days = sum(1 for d in days if d["contributionCount"])

    langs = {}
    for repo in u["repositories"]["nodes"]:
        if repo["name"] in EXCLUDE:
            continue
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:6]

    W, H = 900, 300
    o = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#1A1530"/><stop offset="1" stop-color="#231A3D"/>
    </linearGradient>
    <linearGradient id="spark" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#FFB3C6" stop-opacity=".55"/><stop offset="1" stop-color="#C3A6FF" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="line" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#C3A6FF"/><stop offset=".6" stop-color="#FFB3C6"/><stop offset="1" stop-color="#FFD6A5"/>
    </linearGradient>
    <style>
      .k  {{ font: 600 11px 'Segoe UI','Helvetica Neue',Arial,sans-serif; fill: #A79FC9; letter-spacing: 1.6px; }}
      .v  {{ font: 300 34px 'Segoe UI Light','Helvetica Neue',Arial,sans-serif; fill: #FFFFFF; }}
      .s  {{ font: 12px 'Segoe UI','Helvetica Neue',Arial,sans-serif; fill: #CFC6EE; }}
      .m  {{ font: 11px 'JetBrains Mono','Cascadia Code',Consolas,monospace; fill: #8B86A8; }}
      .card {{ fill: #FFFFFF; fill-opacity: .04; stroke: #FFFFFF; stroke-opacity: .08; }}
      .in {{ animation: in .9s ease-out both; }}
      @keyframes in {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
      .draw {{ stroke-dasharray: 2000; stroke-dashoffset: 2000; animation: draw 2.2s .4s ease-out forwards; }}
      @keyframes draw {{ to {{ stroke-dashoffset: 0; }} }}
    </style>
  </defs>
  <rect width="{W}" height="{H}" rx="18" fill="url(#bg)" stroke="#3A2F5C"/>
''']
    kpis = [
        ("CONTRIBUTIONS", f"{cal['totalContributions']:,}", "last 12 months"),
        ("CURRENT STREAK", f"{cur}", "days in a row" if cur != 1 else "day"),
        ("LONGEST STREAK", f"{longest}", "days"),
        ("ACTIVE DAYS", f"{active_days}", "this year"),
        ("PULL REQUESTS", f"{u['pullRequests']['totalCount']}", f"{u['repositories']['totalCount']} public repos"),
    ]
    cw, gap, x0 = 160, 12, 24
    for i, (k, v, s) in enumerate(kpis):
        x = x0 + i * (cw + gap)
        o.append(f'''  <g class="in" style="animation-delay:{i*0.12:.2f}s">
    <rect x="{x}" y="22" width="{cw}" height="92" rx="12" class="card"/>
    <rect x="{x+14}" y="36" width="18" height="3" rx="1.5" fill="{PALETTE[i % len(PALETTE)]}"/>
    <text x="{x+14}" y="56" class="k">{k}</text>
    <text x="{x+14}" y="90" class="v">{escape(v)}</text>
    <text x="{x+14}" y="106" class="s">{escape(s)}</text>
  </g>''')

    # weekly activity sparkline
    sx, sy, sw, sh = 24, 132, 520, 140
    o.append(f'  <rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="12" class="card"/>')
    o.append(f'  <text x="{sx+16}" y="{sy+24}" class="k">WEEKLY ACTIVITY</text>')
    top_w = max(weekly) or 1
    px0, py0, pw, ph = sx + 16, sy + 40, sw - 32, sh - 62
    pts = [(px0 + i * pw / max(len(weekly) - 1, 1), py0 + ph - (w / top_w) * ph) for i, w in enumerate(weekly)]
    path = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    o.append(f'  <path d="{path} L{pts[-1][0]:.1f} {py0+ph} L{pts[0][0]:.1f} {py0+ph}Z" fill="url(#spark)" class="in" style="animation-delay:.5s"/>')
    o.append(f'  <path d="{path}" fill="none" stroke="url(#line)" stroke-width="2" stroke-linejoin="round" class="draw"/>')
    bx, by = pts[weekly.index(top_w)]
    o.append(f'  <circle cx="{bx:.1f}" cy="{by:.1f}" r="4" fill="#FFE5A5"/><text x="{bx:.1f}" y="{by-9:.1f}" text-anchor="middle" class="m" style="fill:#FFE5A5">{top_w}</text>')
    first = cal["weeks"][0]["contributionDays"][0]["date"]
    o.append(f'  <text x="{px0}" y="{sy+sh-8}" class="m">{datetime.fromisoformat(first).strftime("%b %Y")}</text>')
    o.append(f'  <text x="{px0+pw}" y="{sy+sh-8}" text-anchor="end" class="m">now</text>')

    # languages
    lx, ly, lw, lh = 556, 132, 320, 140
    o.append(f'  <rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="12" class="card"/>')
    o.append(f'  <text x="{lx+16}" y="{ly+24}" class="k">LANGUAGES</text>')
    bx0, bw = lx + 16, lw - 32
    cx = bx0
    for i, (name, size) in enumerate(top):
        w = bw * size / sum(s for _, s in top)
        o.append(f'  <rect x="{cx:.1f}" y="{ly+38}" width="{max(w-2,1):.1f}" height="10" rx="5" fill="{PALETTE[i]}" class="in" style="animation-delay:{0.3+i*0.08:.2f}s"/>')
        cx += w
    for i, (name, size) in enumerate(top):
        col, row = i % 2, i // 2
        x, y = bx0 + col * 150, ly + 72 + row * 22
        pct = 100 * size / total
        o.append(f'  <circle cx="{x+5}" cy="{y-4}" r="4.5" fill="{PALETTE[i]}"/><text x="{x+16}" y="{y}" class="s">{escape(name)} <tspan class="m">{pct:.0f}%</tspan></text>')

    stamp = datetime.now(timezone.utc).strftime("%b %d, %Y")
    o.append(f'  <text x="{W-24}" y="{H-10}" text-anchor="end" class="m">✿ auto-updated {stamp} · github actions</text>')
    o.append("</svg>\n")
    return "\n".join(o)


if __name__ == "__main__":
    user = demo() if "--demo" in sys.argv else fetch()
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "dist/dashboard.svg"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "w", encoding="utf-8").write(build(user))
    print("wrote", out)
