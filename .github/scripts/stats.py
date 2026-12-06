#!/usr/bin/env python3
"""Render the live parts of the MIH X01 profile.

  assets/stats.svg                  - telemetry card
  assets/cards/featured-{1,2,3}.svg - top-rated repositories with live stars/forks

Live mode (GitHub Action):  GITHUB_TOKEN=... python .github/scripts/stats.py
Offline seed render:        python .github/scripts/stats.py --from-json snapshot.json

Only public, owned, non-fork repositories are counted. No third-party
stats service is involved, so nothing here can rate-limit or go down.
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from theme import to_light  # noqa: E402
from xml.sax.saxutils import escape as esc

LOGIN = "mizazhaider-ceh"
FEATURED = [
    ("Security-Books", "THE CYBERSECURITY LIBRARY",
     "160+ hand-curated books, guides and resources across ethical hacking, pentesting, bug bounty, red and blue team, OSINT and malware analysis. Free and organized.",
     ["library", "bug bounty", "red / blue team", "OSINT"]),
    ("Ai-Terminal-X", "AI × LINUX TERMINAL",
     "AI-powered Linux terminal assistant: natural language in, executable commands out, via Google Gemini, with safe-execution checks, suggestions and real-time feedback.",
     ["Gemini", "Kali Linux", "NLP", "automation"]),
    ("The-PenTrix-30-Days-of-Practical-Pentesting", "30-DAY PENTEST COURSE",
     "The PenTrix 30-day practical penetration testing course: one hands-on lab a day, from reconnaissance to exploitation and reporting.",
     ["training", "CTF", "ethical hacking", "labs"]),
]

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
        name stargazerCount forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""

BG = "#0D1117"
ACC = {"gold": "#F5C451", "silver": "#D7DEE6", "bronze": "#E2A06B", "cyan": "#22D3EE", "violet": "#A78BFA",
       "amber": "#FBBF24", "crimson": "#FF5C6C", "blue": "#4CA3FF", "green": "#5CFF7E"}
RED, RED2, GOLD, STEEL, MUTED, TEXT, SUB = "#1FC94A", "#5CFF7E", "#ACFFBA", "#2E382F", "#BAC4BD", "#FAFCFA", "#E4EAE6"
MONO = "'JetBrains Mono','Fira Code',Consolas,'DejaVu Sans Mono',monospace"
SANS = "'Segoe UI','Helvetica Neue',Arial,'DejaVu Sans',sans-serif"
DEFS = f'''<defs>
<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".46" stop-color="#E9ECEA"/><stop offset=".54" stop-color="#B9C1BC"/><stop offset="1" stop-color="#F2F4F6"/></linearGradient>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF6D6"/><stop offset=".45" stop-color="#F5C451"/><stop offset=".55" stop-color="#B7791F"/><stop offset="1" stop-color="#FBE3A0"/></linearGradient>
<linearGradient id="panel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#141A16"/><stop offset="1" stop-color="#070A08"/></linearGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{RED}" stop-opacity="0"/><stop offset=".5" stop-color="{RED2}"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>
<linearGradient id="goldedge" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{GOLD}" stop-opacity="0"/><stop offset=".5" stop-color="{GOLD}"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></linearGradient>
<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="bronze" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFE3C9"/><stop offset=".45" stop-color="#E2A06B"/><stop offset=".55" stop-color="#8A4B1C"/><stop offset="1" stop-color="#F2C29A"/></linearGradient>
''' + ''.join(f'<linearGradient id="e-{k}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{v}" stop-opacity="0"/><stop offset=".5" stop-color="{v}"/><stop offset="1" stop-color="{v}" stop-opacity="0"/></linearGradient>' for k, v in ACC.items()) + f'''<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#fff" opacity=".045"/></pattern>
</defs>'''


def frame(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{DEFS}'
            f'<rect width="{w}" height="{h}" fill="{BG}"/><rect width="{w}" height="{h}" fill="url(#dots)"/>{body}</svg>')


def runner(x, y, w, h, rx, dur=9, seg=200, color=RED2):
    per = 2 * (w + h)
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="none" stroke="{color}" stroke-width="1.6" '
            f'stroke-dasharray="{seg} {per}"><animate attributeName="stroke-dashoffset" from="0" to="-{per+seg}" '
            f'dur="{dur}s" repeatCount="indefinite"/></rect>')


def gql(token, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "mih-x01-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload:
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def fetch(login, token):
    stars = forks = 0
    langs, repos = {}, {}
    cursor = user = None
    while True:
        user = gql(token, {"login": login, "cursor": cursor})
        page = user["repositories"]
        for n in page["nodes"]:
            stars += n["stargazerCount"]
            forks += n["forkCount"]
            repos[n["name"]] = {"stars": n["stargazerCount"], "forks": n["forkCount"]}
            for e in n["languages"]["edges"]:
                v = langs.setdefault(e["node"]["name"], {"size": 0, "color": e["node"]["color"] or "#8B949E"})
                v["size"] += e["size"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    return {"stars": stars, "forks": forks, "repos": user["repositories"]["totalCount"],
            "followers": user["followers"]["totalCount"],
            "contributions": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
            "languages": langs, "lang_basis": "BY CODE SIZE", "repo_map": repos}


def fmt(n):
    if n is None:
        return "—"
    return f"{n/1000:.1f}k" if n >= 10000 else f"{n:,}"


def wrap(text, n):
    out, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > n:
            out.append(cur); cur = w
        else:
            cur = f"{cur} {w}".strip()
    return out + ([cur] if cur else [])


def render_stats(d):
    W, H = 1200, 382
    out = [f'<rect x="24" y="8" width="1152" height="{H-32}" rx="18" fill="url(#panel)" stroke="{STEEL}"/>',
           runner(24, 8, 1152, H - 32, 18),
           f'<text x="56" y="52" font-family="{MONO}" font-size="14" font-weight="700" letter-spacing="3" fill="{RED2}">// TELEMETRY.LIVE</text>',
           f'<circle cx="1144" cy="47" r="6" fill="{RED2}"><animate attributeName="opacity" values="1;.2;1" dur="1.6s" repeatCount="indefinite"/></circle>',
           f'<text x="1128" y="52" text-anchor="end" font-family="{MONO}" font-size="13" fill="{MUTED}">auto-synced {esc(d["updated"])}</text>']
    tiles = [("STARS EARNED", d["stars"], "across public repos", "gold"), ("FORKS", d["forks"], "community copies", "cyan"),
             ("PUBLIC REPOS", d["repos"], "tools · labs · guides", "green"), ("CONTRIBUTIONS", d.get("contributions"), "last 12 months", "violet"),
             ("FOLLOWERS", d["followers"], "on GitHub", "blue")]
    tw, gap, x0, y0 = 208, 12, 56, 76
    for i, (label, val, sub, ak) in enumerate(tiles):
        x = x0 + i * (tw + gap)
        b = f"{0.15 + i*0.12:.2f}s"
        out.append(f'''<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{b}" dur=".6s" fill="freeze"/>
<animateTransform attributeName="transform" type="translate" from="0 14" to="0 0" begin="{b}" dur=".6s" fill="freeze"/>
<rect x="{x}" y="{y0}" width="{tw}" height="132" rx="12" fill="#0A0F0B" stroke="{STEEL}"/>
<rect x="{x+20}" y="{y0}" width="{tw-40}" height="3" fill="url(#e-{ak})"/>
<rect x="{x}" y="{y0}" width="{tw}" height="132" rx="12" fill="{ACC[ak]}" opacity=".04"/>
<text x="{x+20}" y="{y0+32}" font-family="{MONO}" font-size="13.5" font-weight="700" letter-spacing="2" fill="{ACC[ak]}">{label}</text>
<text x="{x+20}" y="{y0+88}" font-family="{SANS}" font-size="48" font-weight="900" fill="url(#silver)">{fmt(val)}</text>
<text x="{x+20}" y="{y0+114}" font-family="{MONO}" font-size="13.5" fill="{SUB}">{esc(sub)}</text></g>''')
    langs = sorted(d["languages"].items(), key=lambda kv: -kv[1]["size"])
    top, rest = langs[:7], langs[7:]
    total = sum(v["size"] for _, v in langs) or 1
    if rest:
        top.append(("Other", {"size": sum(v["size"] for _, v in rest), "color": "#4B5260"}))
    by = 254
    out.append(f'<text x="56" y="{by-14}" font-family="{MONO}" font-size="13.5" font-weight="700" letter-spacing="2" fill="{MUTED}">TOP LANGUAGES · {esc(d["lang_basis"])}</text>')
    out.append(f'<clipPath id="barclip"><rect x="56" y="{by}" width="1088" height="14" rx="7"/></clipPath>'
               f'<rect x="56" y="{by}" width="1088" height="14" rx="7" fill="#1A1E25"/><g clip-path="url(#barclip)">')
    x = 56.0
    for i, (name, v) in enumerate(top):
        w = 1088 * v["size"] / total
        out.append(f'<rect x="{x:.1f}" y="{by}" width="0" height="14" fill="{v["color"]}"><animate attributeName="width" from="0" to="{max(w-1.5, .5):.1f}" begin="{0.8+i*0.12:.2f}s" dur=".8s" fill="freeze"/></rect>')
        x += w
    out.append('</g>')
    for i, (name, v) in enumerate(top):
        cx, cy = 56 + (i % 4) * 272, by + 48 + (i // 4) * 30
        out.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{1.2+i*.08:.2f}s" dur=".5s" fill="freeze"/>'
                   f'<circle cx="{cx+7}" cy="{cy-5}" r="7" fill="{v["color"]}"/>'
                   f'<text x="{cx+22}" y="{cy}" font-family="{SANS}" font-size="16" fill="{TEXT}">{esc(name)}'
                   f'<tspan fill="{MUTED}" font-family="{MONO}" font-size="13">  {100*v["size"]/total:.1f}%</tspan></text></g>')
    return frame(W, H, "".join(out))


def render_featured(rank, name, kicker, desc, tags, info):
    W, H = 1200, 262
    x, y, w, h = 24, 8, 1152, 236
    medal = ["gold", "silver", "bronze"][rank - 1]
    acc = ACC[medal]
    fill = f"url(#{medal})"
    edge = f"url(#e-{medal})"
    cy = y + h / 2
    lines = "".join(f'<text x="196" y="{y+122+j*27}" font-family="{SANS}" font-size="18" fill="{SUB}">{esc(l)}</text>'
                    for j, l in enumerate(wrap(desc, 76)[:3]))
    tx, tg = 196, []
    for t in tags:
        tw = len(t) * 8.1 + 26
        tg.append(f'<rect x="{tx:.0f}" y="{y+h-46}" width="{tw:.0f}" height="28" rx="14" fill="#101612" stroke="{STEEL}"/>'
                  f'<text x="{tx+tw/2:.0f}" y="{y+h-27}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="#F0F4F1">{esc(t)}</text>')
        tx += tw + 9
    disp = name.replace("-of-Practical-Pentesting", "")
    body = f'''
<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="url(#panel)" stroke="{STEEL}"/>
<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="url(#sheen)"><animate attributeName="x" values="{x-w};{x+w}" dur="6s" begin="{rank*.8}s" repeatCount="indefinite"/></rect>
<rect x="{x+28}" y="{y}" width="{w-56}" height="3" fill="{edge}"/>
<circle cx="110" cy="{cy}" r="56" fill="#0A0F0B" stroke="{acc}" stroke-opacity=".3" stroke-width="2"/>
<circle cx="110" cy="{cy}" r="56" fill="none" stroke="{acc}" stroke-width="3" stroke-linecap="round" stroke-dasharray="60 292"><animateTransform attributeName="transform" type="rotate" from="0 110 {cy}" to="360 110 {cy}" dur="6s" repeatCount="indefinite"/></circle>
<text x="110" y="{cy+8}" text-anchor="middle" font-family="{SANS}" font-size="46" font-weight="900" fill="{fill}">#{rank}</text>
<text x="110" y="{cy+34}" text-anchor="middle" font-family="{MONO}" font-size="11.5" font-weight="700" letter-spacing="2" fill="{acc}">TOP RATED</text>
<text x="196" y="{y+46}" font-family="{MONO}" font-size="13" font-weight="700" letter-spacing="2.5" fill="{acc}">{esc(kicker)}</text>
<text x="196" y="{y+88}" font-family="{SANS}" font-size="34" font-weight="900" fill="url(#silver)">{esc(disp)}</text>
{lines}{"".join(tg)}
<line x1="944" y1="{y+30}" x2="944" y2="{y+h-30}" stroke="{STEEL}"/>
<text x="1144" y="{y+58}" text-anchor="end" font-family="{MONO}" font-size="13.5" font-weight="700" letter-spacing="2" fill="{MUTED}">STARS · LIVE</text>
<text x="1144" y="{y+118}" text-anchor="end" font-family="{SANS}" font-size="56" font-weight="900" fill="{fill}">★ {fmt(info.get("stars"))}</text>
<text x="1144" y="{y+168}" text-anchor="end" font-family="{MONO}" font-size="13.5" font-weight="700" letter-spacing="2" fill="{MUTED}">FORKS</text>
<text x="1144" y="{y+206}" text-anchor="end" font-family="{SANS}" font-size="32" font-weight="800" fill="url(#silver)">{fmt(info.get("forks"))}</text>
{runner(x, y, w, h, 18, dur=9, seg=240, color=acc)}'''
    return frame(W, H, body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=LOGIN)
    ap.add_argument("--from-json")
    ap.add_argument("--root", default=".")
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
    os.makedirs(f"{a.root}/assets/cards", exist_ok=True)
    outputs = {"stats.svg": render_stats(d)}
    for rank, (name, kicker, desc, tags) in enumerate(FEATURED, start=1):
        outputs[f"cards/featured-{rank}.svg"] = render_featured(rank, name, kicker, desc, tags, d.get("repo_map", {}).get(name, {}))
    for rel, svg in outputs.items():
        for base, content in ((f"{a.root}/assets", svg), (f"{a.root}/assets/light", to_light(svg))):
            os.makedirs(os.path.dirname(f"{base}/{rel}"), exist_ok=True)
            with open(f"{base}/{rel}", "w") as f:
                f.write(content)
    print(f"telemetry: {d['stars']} stars · {d['repos']} repos · {d.get('contributions')} contributions")


if __name__ == "__main__":
    main()
