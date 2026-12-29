import json, os, urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GH_USER", "lLexuz")
TOKEN = os.environ.get("GH_TOKEN", "")
OUT_DIR = "output"
os.makedirs(OUT_DIR, exist_ok=True)

def gh_get(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {TOKEN}" if TOKEN else "",
        "User-Agent": "profile-stats",
    })
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode("utf-8"))

def gh_graphql(query, variables):
    data = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request("https://api.github.com/graphql", data=data, headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "profile-stats",
    })
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode("utf-8"))

user = gh_get(f"https://api.github.com/users/{USER}")
followers = user.get("followers", 0)
repos = []
page = 1
endpoint = "https://api.github.com/user/repos?affiliation=owner&per_page=100" if TOKEN else f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100"
while True:
    try:
        batch = gh_get(f"{endpoint}&page={page}")
    except Exception:
        if "api.github.com/user/repos" in endpoint:
            endpoint = f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100"
            batch = gh_get(f"{endpoint}&page={page}")
        else:
            break
    if not batch:
        break
    # Count both public and private owned repos (excluding forks) — never prints names or code
    repos.extend([r for r in batch if not r.get("fork")])
    if len(batch) < 100:
        break
    page += 1

project_count = len(repos)
stars = sum(r.get("stargazers_count", 0) for r in repos)

# Contributions this year via GraphQL
contribs = 0
if TOKEN:
    res = gh_graphql(
        "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions}}}}",
        {"u": USER},
    )
    contribs = (
        res.get("data", {})
           .get("user", {})
           .get("contributionsCollection", {})
           .get("contributionCalendar", {})
           .get("totalContributions", 0)
    )

# Aggregate languages by bytes
lang_bytes = {}
for r in repos:
    try:
        langs = gh_get(r["languages_url"])
        for k, v in langs.items():
            lang_bytes[k] = lang_bytes.get(k, 0) + v
    except Exception:
        pass

total_bytes = sum(lang_bytes.values())
sorted_langs = sorted(lang_bytes.items(), key=lambda kv: -kv[1])
top_langs = sorted_langs[:5]
other_bytes = sum(v for _, v in sorted_langs[5:])
if other_bytes > 0:
    top_langs.append(("Other", other_bytes))

def fmt_num(n):
    if n >= 1000:
        return f"{n/1000:.1f}k".replace(".0k", "k")
    return str(n)

today = datetime.now(timezone.utc).strftime("Updated %d %B %Y")

def render_svg(theme):
    dark = theme == "dark"
    card_bg = "#141414" if dark else "#ffffff"
    stroke = "#262626" if dark else "#e4e4e7"
    title = "#f2f2f2" if dark else "#18181b"
    muted = "#9ca3af" if dark else "#71717a"
    bar_colors = (
        ["#e0525b", "#e8c46a", "#f2f2f2", "#9ca3af", "#52525b", "#3f3f46"]
        if dark else
        ["#e0525b", "#d4a843", "#18181b", "#71717a", "#a1a1aa", "#d4d4d8"]
    )
    W, H = 880, 212
    cw, ch, gap = 211, 90, 12

    cards = [
        ("Stars earned", fmt_num(stars), "M12 2l2.4 4.9 5.4.8-3.9 3.8.9 5.4L12 14.4 7.2 16.9l.9-5.4-3.9-3.8 5.4-.8z"),
        ("Contributions this year", fmt_num(contribs), "M3 12h4l3-6 4 12 3-6h4"),
        ("Followers", fmt_num(followers), "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8m11 10v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"),
        ("Projects", fmt_num(project_count), "M12 2l9 5v10l-9 5-9-5V7zm0 10l9-5m-9 5v10m0-10L3 7"),
    ]

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="GitHub stats">']
    for i, (label, val, icon_d) in enumerate(cards):
        x = i * (cw + gap)
        parts.append(
            f'<rect x="{x+0.5}" y="0.5" width="{cw-1}" height="{ch-1}" rx="12" fill="{card_bg}" stroke="{stroke}"/>'
            f'<g transform="translate({x+18},18) scale(0.62)" fill="none" stroke="{muted}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{icon_d}"/></g>'
            f'<text x="{x+38}" y="29" font-family="Inter,system-ui,sans-serif" font-size="12" fill="{muted}">{label}</text>'
            f'<text x="{x+18}" y="68" font-family="Inter,system-ui,sans-serif" font-size="28" font-weight="600" letter-spacing="-0.8" fill="{title}">{val}</text>'
        )

    # Languages card
    ly, lh = 104, 107
    parts.append(
        f'<rect x="0.5" y="{ly+0.5}" width="{W-1}" height="{lh-1}" rx="12" fill="{card_bg}" stroke="{stroke}"/>'
        f'<text x="20" y="{ly+28}" font-family="Inter,system-ui,sans-serif" font-size="13.5" font-weight="600" fill="{title}">Languages</text>'
        f'<text x="{W-20}" y="{ly+28}" text-anchor="end" font-family="Inter,system-ui,sans-serif" font-size="11.5" fill="{muted}">{today}</text>'
        f'<text x="20" y="{ly+46}" font-family="Inter,system-ui,sans-serif" font-size="12" fill="{muted}">By bytes of code across my projects</text>'
    )

    bx, by, bw, bh = 20, ly + 60, W - 40, 8
    parts.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="4" fill="{stroke}"/>')
    if total_bytes > 0:
        cur_x = bx
        legend_x = 20
        for idx, (lang, b) in enumerate(top_langs):
            pct = b / total_bytes * 100.0
            seg_w = max(2.0, bw * (b / total_bytes))
            col = bar_colors[idx % len(bar_colors)]
            parts.append(f'<rect x="{cur_x:.1f}" y="{by}" width="{seg_w:.1f}" height="{bh}" fill="{col}"/>')
            cur_x += seg_w
            parts.append(
                f'<circle cx="{legend_x+4}" cy="{ly+88}" r="3.5" fill="{col}"/>'
                f'<text x="{legend_x+12}" y="{ly+92}" font-family="Inter,system-ui,sans-serif" font-size="12" fill="{muted}">'
                f'<tspan fill="{title}" font-weight="500">{lang}</tspan> {pct:.1f}%</text>'
            )
            legend_x += 34 + len(lang) * 7.2 + 44
    else:
        parts.append(
            f'<text x="20" y="{ly+92}" font-family="Inter,system-ui,sans-serif" font-size="12" fill="{muted}">No repository code yet.</text>'
        )

    parts.append('</svg>')
    return "\n".join(parts)

for t in ("dark", "light"):
    with open(f"{OUT_DIR}/stats-{t}.svg", "w", encoding="utf-8") as f:
        f.write(render_svg(t))
print("Generated stats-dark.svg and stats-light.svg")
