#!/usr/bin/env python3
"""Generate profile stat cards from the GitHub GraphQL API (standard library only)."""
import datetime as dt, json, os, sys, time, urllib.request, xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

USER = os.environ.get("GH_USER", "Omkar-1128")
OUT = Path(__file__).resolve().parent.parent / "assets" / "stats"
BG, LINE, BLUE, PURPLE, MINT, TEXT, MUTED = "#0D1117", "#30363D", "#58A6FF", "#A78BFA", "#64FFDA", "#F0F6FC", "#8B949E"

QUERY = """query($login:String!,$cursor:String){user(login:$login){
 followers{totalCount}
 contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions
  contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
 repositories(first:100,after:$cursor,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false){
  totalCount pageInfo{hasNextPage endCursor}
  nodes{stargazerCount languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}"""

def api(cursor):
    body = json.dumps({"query": QUERY, "variables": {"login": USER, "cursor": cursor}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body,
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": USER})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
            if data.get("errors") or not data.get("data", {}).get("user"):
                raise RuntimeError(data.get("errors", "user not found"))
            return data["data"]["user"]
        except Exception:
            if attempt == 2: raise
            time.sleep(10 * (attempt + 1))

def fetch():
    user = api(None); repos = user["repositories"]; nodes = list(repos["nodes"]); page = repos["pageInfo"]
    while page["hasNextPage"]:
        r = api(page["endCursor"])["repositories"]; nodes += r["nodes"]; page = r["pageInfo"]
    return user, nodes

def streaks(days, today):
    """days: sorted [(date, count)]. Today with no activity yet does not break the streak."""
    days = [d for d in days if d[0] <= today]
    longest = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    if days and days[-1][0] == today and not days[-1][1]: days = days[:-1]
    current = 0
    for _, c in reversed(days):
        if not c: break
        current += 1
    return current, longest

def txt(x, y, s, size=14, fill=TEXT, anchor="start", weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(s))}</text>'

def card(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}" '
            f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif"><rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="12" fill="{BG}" stroke="{LINE}"/>'
            f'{txt(20, 32, title, 16, BLUE, weight=600)}{body}</svg>')

def build(user, nodes, today):
    cc = user["contributionsCollection"]; cal = cc["contributionCalendar"]
    days = sorted((d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"])
    days = [d for d in days if d[0] <= today]
    current, longest = streaks(days, today)

    rows = [("Public repositories", user["repositories"]["totalCount"]), ("Stars earned", sum(n["stargazerCount"] for n in nodes)),
            ("Followers", user["followers"]["totalCount"]), ("Commits (past year)", cc["totalCommitContributions"]),
            ("Pull requests (past year)", cc["totalPullRequestContributions"]), ("Issues (past year)", cc["totalIssueContributions"])]
    stats = "".join(txt(20, 62 + i*23, k, fill=MUTED) + txt(390, 62 + i*23, f"{v:,}", anchor="end", weight=600) for i, (k, v) in enumerate(rows))

    streak = "".join(txt(x, 110, v, 34, c, "middle", 700) + txt(x, 138, a, 12, TEXT, "middle") + txt(x, 156, b, 11, MUTED, "middle")
        for x, v, c, a, b in [(75, current, MINT, "Current streak", "days"), (205, longest, PURPLE, "Longest streak", "days, past year"),
                              (335, f'{cal["totalContributions"]:,}', BLUE, "Contributions", "past year")])

    sizes = {}
    for n in nodes:
        for e in n["languages"]["edges"]:
            name = e["node"]["name"]
            old = sizes.get(name, (0, e["node"]["color"] or MUTED))
            sizes[name] = (old[0] + e["size"], old[1])
    total = sum(s for s, _ in sizes.values())
    top = sorted(sizes.items(), key=lambda kv: -kv[1][0])[:6]
    rest = total - sum(v[0] for _, v in top)
    if rest: top.append(("Other", (rest, MUTED)))
    langs = "" if total else txt(20, 70, "No language data in public repositories.", fill=MUTED)
    x = 20.0
    for i, (name, (s, color)) in enumerate(top):
        width = 440 * s / total
        langs += f'<rect x="{x:.2f}" y="48" width="{width:.2f}" height="10" fill="{color}"/>'; x += width
        lx, ly = 20 + (i % 2)*230, 84 + (i // 2)*24
        langs += f'<circle cx="{lx+5}" cy="{ly-4}" r="5" fill="{color}"/>' + txt(lx+18, ly, f"{name}  {100*s/total:.1f}%", 13)

    recent = days[-90:]; peak = max([c for _, c in recent] + [1])
    bars = txt(580, 32, f"peak: {max([c for _, c in recent] + [0])} per day", 12, MUTED, "end")
    for i, (_, c) in enumerate(recent):
        hh = max(2, 120 * c / peak)
        bars += f'<rect x="{21 + i*6.2:.1f}" y="{180-hh:.1f}" width="4" height="{hh:.1f}" rx="1" fill="{MINT if c else LINE}"/>'
    if recent: bars += txt(20, 204, recent[0][0], 12, MUTED) + txt(580, 204, recent[-1][0], 12, MUTED, "end")

    return {"github-stats.svg": card(410, 200, "GitHub stats", stats),
            "streak-stats.svg": card(410, 200, "Contribution streak", streak),
            "top-languages.svg": card(480, 180, "Most used languages", langs),
            "activity-graph.svg": card(600, 220, "Activity, last 90 days", bars)}

def write(files):
    for svg in files.values(): ET.fromstring(svg)  # validate all before touching any
    OUT.mkdir(parents=True, exist_ok=True)
    for name, svg in files.items():
        tmp = OUT / (name + ".tmp"); tmp.write_text(svg, encoding="utf-8"); tmp.replace(OUT / name)

def placeholders():
    specs = {"github-stats.svg": (410, 200, "GitHub stats"), "streak-stats.svg": (410, 200, "Contribution streak"),
             "top-languages.svg": (480, 180, "Most used languages"), "activity-graph.svg": (600, 220, "Activity, last 90 days")}
    write({n: card(w, h, t, txt(w//2, h//2 + 12, "Waiting for the first workflow run", 14, MUTED, "middle")) for n, (w, h, t) in specs.items()})

if __name__ == "__main__":
    if "--placeholder" in sys.argv: placeholders()
    else:
        u, n = fetch()
        write(build(u, n, dt.datetime.now(dt.timezone.utc).date().isoformat()))
