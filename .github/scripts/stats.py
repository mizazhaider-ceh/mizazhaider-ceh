#!/usr/bin/env python3
"""Render assets/stats.svg for the MIH X01 profile.

Live mode (used by the GitHub Action):
    GITHUB_TOKEN=... python .github/scripts/stats.py --user mizazhaider-ceh
Offline mode (seed render from a JSON snapshot):
    python .github/scripts/stats.py --from-json snapshot.json

Only public, owned, non-fork repositories are counted. No third-party
stats service is involved, so the card never rate-limits or goes down.
"""
import argparse
import datetime as dt
import json
import os
import urllib.request
from xml.sax.saxutils import escape

QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection { contributionCalendar { totalContributions } }
    repositories(first: 100, after: $cursor, privacy: PUBLIC,
                 ownerAffiliations: OWNER, isFork: false) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def gql(token, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "mih-x01-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload:
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def fetch(login, token):
    stars = forks = 0
    langs = {}
    cursor, user = None, None
    while True:
        user = gql(token, {"login": login, "cursor": cursor})
        repos = user["repositories"]
        for n in repos["nodes"]:
            stars += n["stargazerCount"]
            forks += n["forkCount"]
            for e in n["languages"]["edges"]:
                name = e["node"]["name"]
                prev = langs.get(name, {"size": 0, "color": e["node"]["color"] or "#8B949E"})
                prev["size"] += e["size"]
                langs[name] = prev
        if not repos["pageInfo"]["hasNextPage"]:
            break
        cursor = repos["pageInfo"]["endCursor"]
    return {
        "stars": stars,
        "forks": forks,
        "repos": user["repositories"]["totalCount"],
        "followers": user["followers"]["totalCount"],
        "contributions": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "languages": langs,
        "lang_basis": "BY CODE SIZE",
    }


def fmt(n):
    if n is None:
        return "—"
    return f"{n/1000:.1f}k" if n >= 10000 else f"{n:,}"


def render(d):
    W, H = 1200, 330
    mono = "'JetBrains Mono','Fira Code',Consolas,'DejaVu Sans Mono',monospace"
    sans = "'Segoe UI','Helvetica Neue',Arial,'DejaVu Sans',sans-serif"
    tiles = [
        ("STARS EARNED", d["stars"], "across public repositories"),
        ("FORKS", d["forks"], "community copies"),
        ("PUBLIC REPOS", d["repos"], "tools · labs · guides"),
        ("CONTRIBUTIONS", d.get("contributions"), "in the last 12 months"),
        ("FOLLOWERS", d["followers"], "on GitHub"),
    ]
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
  <linearGradient id="silver" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFFFFF"/><stop offset=".48" stop-color="#C9CED6"/>
    <stop offset=".52" stop-color="#8A929C"/><stop offset="1" stop-color="#E9ECF0"/>
  </linearGradient>
  <linearGradient id="panel" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#11141A"/><stop offset="1" stop-color="#07080B"/>
  </linearGradient>
  <linearGradient id="edge" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#E0242F" stop-opacity="0"/><stop offset=".5" stop-color="#FF3B47"/>
    <stop offset="1" stop-color="#E0242F" stop-opacity="0"/>
  </linearGradient>
</defs>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18" fill="url(#panel)" stroke="#2A2F38"/>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18" fill="none" stroke="#E0242F" stroke-width="1.5"
      stroke-dasharray="180 {2*(W+H)}" opacity=".9">
  <animate attributeName="stroke-dashoffset" from="0" to="-{2*(W+H)+180}" dur="9s" repeatCount="indefinite"/>
</rect>
<text x="36" y="46" font-family="{mono}" font-size="13" letter-spacing="3" fill="#E0242F">// TELEMETRY.LIVE</text>
<circle cx="1150" cy="41" r="5" fill="#E0242F"><animate attributeName="opacity" values="1;.2;1" dur="1.6s" repeatCount="indefinite"/></circle>
<text x="1136" y="46" text-anchor="end" font-family="{mono}" font-size="12" fill="#6E7681">synced {escape(d["updated"])}</text>
''']
    tw, gap, x0, y0 = 216, 12, 36, 70
    for i, (label, val, sub) in enumerate(tiles):
        x = x0 + i * (tw + gap)
        b = f"{0.15 + i*0.12:.2f}s"
        out.append(f'''<g opacity="0">
  <animate attributeName="opacity" from="0" to="1" begin="{b}" dur=".6s" fill="freeze"/>
  <animateTransform attributeName="transform" type="translate" from="0 14" to="0 0" begin="{b}" dur=".6s" fill="freeze"/>
  <rect x="{x}" y="{y0}" width="{tw}" height="118" rx="12" fill="#0B0D11" stroke="#2A2F38"/>
  <rect x="{x}" y="{y0}" width="{tw}" height="3" rx="1.5" fill="url(#edge)"/>
  <text x="{x+18}" y="{y0+30}" font-family="{mono}" font-size="11.5" letter-spacing="2" fill="#8B949E">{label}</text>
  <text x="{x+18}" y="{y0+80}" font-family="{sans}" font-size="42" font-weight="800" fill="url(#silver)">{fmt(val)}</text>
  <text x="{x+18}" y="{y0+104}" font-family="{mono}" font-size="11" fill="#6E7681">{escape(sub)}</text>
</g>''')
    # language bar
    langs = sorted(d["languages"].items(), key=lambda kv: -kv[1]["size"])
    top, rest = langs[:7], langs[7:]
    total = sum(v["size"] for _, v in langs) or 1
    if rest:
        top.append(("Other", {"size": sum(v["size"] for _, v in rest), "color": "#4B5260"}))
    by = 232
    out.append(f'<text x="36" y="{by-12}" font-family="{mono}" font-size="11.5" letter-spacing="2" fill="#8B949E">TOP LANGUAGES · {escape(d["lang_basis"])}</text>')
    out.append(f'<clipPath id="barclip"><rect x="36" y="{by}" width="1128" height="14" rx="7"/></clipPath>')
    out.append(f'<rect x="36" y="{by}" width="1128" height="14" rx="7" fill="#1A1E25"/>')
    out.append('<g clip-path="url(#barclip)">')
    x = 36.0
    for i, (name, v) in enumerate(top):
        w = 1128 * v["size"] / total
        out.append(f'<rect x="{x:.1f}" y="{by}" width="0" height="14" fill="{v["color"]}">'
                   f'<animate attributeName="width" from="0" to="{max(w-1.5,0.5):.1f}" begin="{0.8+i*0.12:.2f}s" dur=".8s" fill="freeze"/></rect>')
        x += w
    out.append('</g>')
    lx, ly = 36, by + 46
    for i, (name, v) in enumerate(top):
        pct = 100 * v["size"] / total
        cx = lx + (i % 4) * 282
        cy = ly + (i // 4) * 26
        out.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{1.2+i*0.08:.2f}s" dur=".5s" fill="freeze"/>'
                   f'<circle cx="{cx+6}" cy="{cy-4}" r="6" fill="{v["color"]}"/>'
                   f'<text x="{cx+20}" y="{cy}" font-family="{sans}" font-size="14" fill="#E6E9ED">{escape(name)}'
                   f'<tspan fill="#6E7681" font-family="{mono}" font-size="12">  {pct:.1f}%</tspan></text></g>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="mizazhaider-ceh")
    ap.add_argument("--from-json")
    ap.add_argument("--out", default="assets/stats.svg")
    a = ap.parse_args()
    if a.from_json:
        with open(a.from_json) as f:
            d = json.load(f)
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN is required in live mode")
        d = fetch(a.user, token)
    d.setdefault("updated", dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w") as f:
        f.write(render(d))
    print(f"wrote {a.out}: {d['stars']} stars, {d['repos']} repos")


if __name__ == "__main__":
    main()
