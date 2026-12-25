"""Builds README.md + all SVGs from config.json and ascii.txt. Stdlib only: python build.py"""
import json, os, sys, random, base64, datetime as dt, urllib.request
from html import escape as esc

D = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(f"{D}/config.json", encoding="utf8"))
b64 = lambda w: base64.b64encode(open(f"{D}/fonts/jbmono-{w}.woff2", "rb").read()).decode()
FACE = "".join(f"@font-face{{font-family:JBMono;font-style:normal;font-weight:{w};font-display:block;src:url(data:font/woff2;base64,{b64(w)}) format('woff2')}}" for w in (400, 600))
CSS = (FACE + ".d-f{fill:#6e7681}.d-s{stroke:#6e7681}.e-f{fill:#424a53}.m-f{fill:#8c959f}.u-s{stroke:#d8dee4}.r{stroke:#ffffff}.w{fill:#6e7681;opacity:.13}"
       "@media(prefers-color-scheme:dark){.d-f{fill:#c9d1d9}.d-s{stroke:#c9d1d9}.e-f{fill:#f0f6fc}.m-f{fill:#8b949e}.u-s{stroke:#30363d}.r{stroke:#0d1117}.w{fill:#c9d1d9;opacity:.16}}")

def out(name, w, h, body):
    open(f"{D}/{name}", "w", encoding="utf8").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" '
        f"font-family=\"JBMono,ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace\"><style>{CSS}</style>{body}</svg>")

def fade(begin, inner):  # staggered fade-in group
    return f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{begin:.2f}s" dur="0.45s" fill="freeze"/>{inner}</g>'

def heading(name):
    out(f"hd-{name}.svg", 620, 26,
        f'<text x="0" y="18" class="e-f" font-size="16" font-weight="600">{esc(name)}</text>'
        f'<line x1="{len(name) * 9.6 + 18}" y1="12.5" x2="620" y2="12.5" class="u-s" stroke-width="1"/>')

# ---- data
Q = """query($u:String!){user(login:$u){followers{totalCount}
repositories(ownerAffiliations:OWNER,isFork:false,first:100,orderBy:{field:PUSHED_AT,direction:DESC}){totalCount
nodes{stargazerCount primaryLanguage{name color} languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

def fetch():
    tok = os.environ.get("GITHUB_TOKEN")
    if not tok or cfg["username"].startswith("YOUR_"):
        print("no token/username: building with SAMPLE data", file=sys.stderr)
        return sample()
    r = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": Q, "variables": {"u": cfg["username"]}}).encode(),
        {"Authorization": f"bearer {tok}", "User-Agent": "profile-readme"})
    j = json.load(urllib.request.urlopen(r, timeout=30))
    if "errors" in j: sys.exit(j["errors"])
    return j["data"]["user"]

def sample():
    rnd, d0 = random.Random(7), dt.date.today() - dt.timedelta(days=370)
    days = [{"date": str(d0 + dt.timedelta(i)), "contributionCount": 0 if rnd.random() < .35 else int(rnd.random() ** 2 * 14)} for i in range(371)]
    weeks = [{"contributionDays": days[i:i + 7]} for i in range(0, 371, 7)]
    lg = lambda n, c, s: {"size": s, "node": {"name": n, "color": c}}
    repos = [{"stargazerCount": 3, "primaryLanguage": {"name": n, "color": c},
              "languages": {"edges": [lg(n, c, s)]}} for n, c, s in
             [("Python", "#3572A5", 90000), ("TypeScript", "#3178c6", 60000), ("JavaScript", "#f1e05a", 30000), ("HTML", "#e34c26", 9000), ("Python", "#3572A5", 20000)]]
    return {"followers": {"totalCount": 12}, "repositories": {"totalCount": 5, "nodes": repos},
            "contributionsCollection": {"totalCommitContributions": 640, "totalPullRequestContributions": 31, "totalIssueContributions": 8,
                                        "contributionCalendar": {"totalContributions": sum(x["contributionCount"] for x in days), "weeks": weeks}}}

# ---- stat cards (layout copied from the reference profile)
def dlabel(s):
    d = dt.date.fromisoformat(s); return f"{d.strftime('%b').lower()} {d.day}"
def span(a, b): return "–" if not a else dlabel(a) if a == b else f"{dlabel(a)} – {dlabel(b)}"

def streaks(days):
    best, cur, st = (0, None, None), 0, None
    for d in days:
        if d["n"]:
            if not cur: st = d["date"]
            cur += 1
            if cur > best[0]: best = (cur, st, d["date"])
        else: cur = 0
    i = len(days) - 1 - (not days[-1]["n"])  # an empty today doesn't break the streak yet
    c = 0
    while i >= 0 and days[i]["n"]: c, i = c + 1, i - 1
    return (c, days[i + 1]["date"], days[i + c]["date"]) if c else (0, None, None), best

def cards(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"][-53:]
    days = [{"date": x["date"], "n": x["contributionCount"]} for w in cal["weeks"] for x in w["contributionDays"]][-365:]
    wk = [sum(x["contributionCount"] for x in w["contributionDays"]) for w in weeks]

    # stats: big total, side numbers, weekly sparkline
    mx = max(wk) or 1
    ys = [138 - 48 * v / mx for v in wk]
    xs = [i * 620 / (len(wk) - 1) for i in range(len(wk))]
    pts = "L".join(f"{x:.1f} {y:.1f}" for x, y in zip(xs, ys))
    b = (fade(.10, f'<text x="0" y="50" class="e-f" font-size="52" font-weight="600">{cal["totalContributions"]}</text><text x="0" y="72" class="m-f" font-size="12">contributions in the last year</text>')
         + fade(.30, f'<text x="620" y="30" class="e-f" font-size="19" text-anchor="end" font-weight="600">{sum(1 for d in days if d["n"])}</text><text x="620" y="47" class="m-f" font-size="11" text-anchor="end">active days</text>')
         + fade(.42, f'<text x="620" y="70" class="e-f" font-size="19" text-anchor="end" font-weight="600">{max(wk)}</text><text x="620" y="87" class="m-f" font-size="11" text-anchor="end">best week</text>')
         + '<clipPath id="rs"><rect x="0" y="84" height="56" width="0"><animate attributeName="width" from="0" to="620" begin="0.50s" dur="1.3s" fill="freeze"/></rect></clipPath>'
         + f'<g clip-path="url(#rs)"><path d="M0.0 138.0L{pts}L620.0 138.0Z" class="w"/><path d="M{pts}" class="d-s" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/></g>'
         + '<rect y="84" width="2" height="56" class="d-f" opacity="0"><animate attributeName="x" from="0" to="620" begin="0.50s" dur="1.3s" fill="freeze"/><set attributeName="opacity" to="0.55" begin="0.50s"/><set attributeName="opacity" to="0" begin="1.80s"/></rect>'
         + f'<circle cx="618.0" cy="{ys[-1]:.1f}" r="4.5" class="e-f r" stroke-width="2" opacity="0"><animate attributeName="opacity" from="0" to="1" begin="1.80s" dur="0.35s" fill="freeze"/></circle>')
    out("stats.svg", 620, 148, b)

    # streak: two columns
    cur, best = streaks(days)
    b = '<line x1="310" y1="16" x2="310" y2="80" class="u-s" stroke-width="1" opacity="0"><animate attributeName="opacity" from="0" to="1" begin="0.20s" dur="0.45s" fill="freeze"/></line>'
    for i, (n, lab, rng) in enumerate([(cur[0], "current streak", cur[1:]), (best[0], "longest streak", best[1:])]):
        x = 34 + i * 310
        b += fade(.12 + i * .14, f'<text x="{x}" y="44" class="e-f" font-size="34" font-weight="600">{n}</text><text x="{x}" y="64" class="m-f" font-size="11">{lab}</text><text x="{x}" y="80" class="m-f" font-size="10">{span(*rng)}</text>')
    out("streak.svg", 620, 96, b)

    # languages: monochrome pill bars, scan reveal
    by_b, by_r = {}, {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]: by_b[e["node"]["name"]] = by_b.get(e["node"]["name"], 0) + e["size"]
        if r["primaryLanguage"]: k = r["primaryLanguage"]["name"]; by_r[k] = by_r.get(k, 0) + 1
    b = ""
    for c, (title, dct) in enumerate([("BY BYTES", by_b), ("BY REPOS", by_r)]):
        o, t0 = c * 308, .10 + c * .10
        tot, top = sum(dct.values()) or 1, sorted(dct.items(), key=lambda t: -t[1])[:5]
        b += fade(t0, f'<text x="{34 + o}" y="12" class="m-f" font-size="9" letter-spacing="1.3">{title}</text>')
        b += f'<clipPath id="rl{c}"><rect x="{116 + o}" y="20" height="110" width="0"><animate attributeName="width" from="0" to="152" begin="{t0 + .24:.2f}s" dur="0.95s" fill="freeze"/></rect></clipPath>'
        for i, (n, v) in enumerate(top):
            y, wd = 34 + i * 22, max(3, 152 * v / top[0][1])
            b += fade(t0 + .14 + i * .05, f'<text x="{34 + o}" y="{y}" class="e-f" font-size="11">{esc(n.lower()[:14])}</text><text x="{306 + o}" y="{y}" class="m-f" font-size="11" text-anchor="end">{round(100 * v / tot)}%</text>')
            b += f'<g clip-path="url(#rl{c})"><rect x="{116 + o}" y="{y - 8}" width="{wd:.1f}" height="7" rx="3" class="d-f"/></g>'
        b += (f'<rect y="20" width="2" height="110" class="d-f" opacity="0"><animate attributeName="x" from="{116 + o}" to="{268 + o}" begin="{t0 + .24:.2f}s" dur="0.95s" fill="freeze"/>'
              f'<set attributeName="opacity" to="0.55" begin="{t0 + .24:.2f}s"/><set attributeName="opacity" to="0" begin="{t0 + 1.19:.2f}s"/></rect>')
    out("langs.svg", 620, 142, b)

    # year: two chars per day, rows reveal left to right
    top = max((d["n"] for d in days), default=1) or 1
    lvl = lambda n: 0 if not n else min(4, -(-n * 4 // top))
    grid = [[" "] * len(weeks) for _ in range(7)]
    for ci, w in enumerate(weeks):
        for x in w["contributionDays"]:
            grid[dt.date.fromisoformat(x["date"]).isoweekday() % 7][ci] = " :+#@"[lvl(x["contributionCount"])]
    b = fade(.10, f'<text x="34" y="16" class="m-f" font-size="9" letter-spacing="1.3">THE YEAR</text><text x="34" y="32" class="m-f" font-size="11">{sum(1 for d in days if d["n"])} of {len(days)} days had a contribution</text>')
    b += fade(1.30, '<text x="536" y="32" class="m-f" font-size="9" text-anchor="end">less</text><text xml:space="preserve" x="542" y="32" class="d-f" font-size="9.2">: + # @</text><text x="614" y="32" class="m-f" font-size="9" text-anchor="end">more</text>')
    for r, row in enumerate(grid):
        s, y = "".join(c * 2 for c in row), 44 + r * 11
        W = len(s.rstrip()) * 5.52
        b += (f'<clipPath id="ry{r}"><rect x="34" y="{y}" height="11" width="0"><animate attributeName="width" from="0" to="{W:.1f}" begin="{.30 + r * .07:.2f}s" dur="0.40s" fill="freeze"/></rect></clipPath>'
              f'<g clip-path="url(#ry{r})"><text xml:space="preserve" x="34" y="{y + 8.6}" class="d-f" font-size="9.2">{s}</text></g>')
    for r, n in ((1, "mon"), (3, "wed"), (5, "fri")):
        b += f'<text x="27" y="{52.6 + r * 11:.1f}" class="m-f" font-size="9" text-anchor="end">{n}</text>'
    last = -9
    for ci, w in enumerate(weeks):
        d = dt.date.fromisoformat(w["contributionDays"][0]["date"])
        if (ci == 0 or d.day <= 7 and d.month != dt.date.fromisoformat(weeks[ci - 1]["contributionDays"][0]["date"]).month) and ci - last >= 3:
            b += f'<text x="{34 + ci * 11.04:.1f}" y="134" class="m-f" font-size="9">{d.strftime("%b").lower()}</text>'; last = ci
    out("year.svg", 620, 147, b)

def readme():
    c = cfg
    links = " &nbsp;·&nbsp;\n".join(f"[{a}]({b})" for a, b in c["links"])
    img = lambda n, w=620, alt="": f'<img src="./{n}.svg" width="{w}" alt="{alt or n}"/>'
    proj = "\n\n".join(f"**[{p['name']}]({p['url']})** &nbsp;·&nbsp; <samp>{p['tech']}</samp><br>\n{p['desc']}" for p in c["projects"])
    open(f"{D}/README.md", "w", encoding="utf8").write(f"""<div align="center">

{img("stats", alt="Contributions in the last year")}

{links}

</div>

{img("hd-about")}

{c["about"]}

> *{c["thought"]}*

{img("hd-stack")}

<samp>{" &nbsp; ".join(c["stack"])}</samp><br>
<samp>exploring &nbsp;·&nbsp; {" &nbsp; ".join(c["exploring"])}</samp>

{img("hd-skills")}

<samp>{" &nbsp; ".join(c["skills"])}</samp>

{img("hd-projects")}

{proj}

{img("hd-stats")}

<div align="center">

{img("streak", alt="Current and longest streak")}

{img("langs", alt="Top languages by bytes and by repo")}

{img("year", alt="The last year, one character per day")}

</div>
""")

if __name__ == "__main__":
    u = fetch()
    u["contributionCalendar_weeks"] = u["contributionsCollection"]["contributionCalendar"]["weeks"]
    [heading(n) for n in ("about", "stack", "skills", "projects", "stats")]; cards(u); readme()
    print("built")
    # local preview: open preview.html (README is simple enough for a regex md->html)
    import re
    h = open(f"{D}/README.md", encoding="utf8").read()
    h = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', h)
    h = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", h).replace("\n\n", "\n<p>\n")
    open(f"{D}/preview.html", "w", encoding="utf8").write(
        '<meta charset="utf8"><title>preview</title><style>body{font:16px/1.5 -apple-system,Segoe UI,sans-serif;max-width:660px;margin:30px auto;padding:30px;'
        'background:#fff;color:#1f2328;border:1px solid #d0d7de;border-radius:6px}a{color:#0969da}'
        '@media(prefers-color-scheme:dark){html{background:#010409}body{background:#0d1117;color:#e6edf3;border-color:#30363d}a{color:#4493f8}}'
        'p{margin:0 0 14px}</style>' + h)
