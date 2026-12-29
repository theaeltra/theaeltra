"""Render the live profile cards. Uses only the Python standard library."""

import json
import os
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

LOGIN = os.environ.get("PROFILE_LOGIN", "theaeltra")
ASSETS = Path(__file__).resolve().parent.parent / "assets"
LAUNCH_API = (
    "https://ll.thespacedevs.com/2.3.0/launches/upcoming/"
    "?lsp__name=SpaceX&limit=10&mode=normal"
)
MAKASSAR = timezone(timedelta(hours=8))

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""

STYLE = """<style>
text { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; fill: #f2f4f5 }
.dim { fill: #94a3b8 }
.h { font-size: 20px; font-weight: 600 }
.n { font-size: 30px; font-weight: 600 }
.s { font-size: 14px }
.m { font-size: 16px }
.trace { animation: draw 3s ease-out }
@keyframes draw { from { stroke-dasharray: 1; stroke-dashoffset: 1 } to { stroke-dasharray: 1; stroke-dashoffset: 0 } }
@media (prefers-reduced-motion: reduce) { * { animation: none !important } }
</style>"""


def fetch(url, payload=None, token=None):
    headers = {"User-Agent": f"{LOGIN}-profile", "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode() if payload else None
    request = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(request, timeout=45) as response:
        return json.load(response)


def text(x, y, value, cls, extra=""):
    return f'<text x="{x}" y="{y}" class="{cls}" {extra}>{escape(str(value))}</text>'


def card(height, title, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 {height}" '
        f'role="img" aria-label="{escape(title)}">\n{STYLE}\n'
        f'<rect width="840" height="{height}" rx="10" fill="#040913"/>\n'
        + "\n".join(body)
        + "\n</svg>\n"
    )


def shorten(value, limit):
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def longest_streak(counts):
    best = current = 0
    for count in counts:
        current = current + 1 if count else 0
        best = max(best, current)
    return best


def render_telemetry(user):
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = [
        [day["contributionCount"] for day in week["contributionDays"]]
        for week in calendar["weeks"]
    ]
    days = [count for week in weeks for count in week]
    totals = [sum(week) for week in weeks]
    peak = max(totals) or 1

    body = [text(40, 44, "Telemetry: the last 12 months on GitHub", "h")]
    stats = [
        (calendar["totalContributions"], "contributions"),
        (sum(1 for count in days if count), "active days"),
        (longest_streak(days), "longest streak, days"),
        (user["repositories"]["totalCount"], "public repositories"),
    ]
    for index, (value, label) in enumerate(stats):
        x = 40 + index * 195
        body += [text(x, 94, value, "n"), text(x, 116, label, "s dim")]

    left, right, top, bottom = 40, 800, 172, 292
    step = (right - left) / max(len(totals) - 1, 1)
    points = [
        (left + i * step, bottom - total / peak * (bottom - top))
        for i, total in enumerate(totals)
    ]
    line = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    peak_x, peak_y = points[totals.index(max(totals))]
    anchor = "end" if peak_x > 420 else "start"
    label_x = peak_x + (-12 if anchor == "end" else 12)
    body += [
        f'<path d="M{left} {top}H{right}M{left} {(top + bottom) / 2}H{right}" stroke="#1d2a3b"/>',
        f'<path d="{line}L{right} {bottom}L{left} {bottom}Z" fill="#7dd3fc" opacity=".14"/>',
        f'<path class="trace" pathLength="1" d="{line}" fill="none" stroke="#7dd3fc" '
        'stroke-width="2.5" stroke-linejoin="round"/>',
        f'<path d="M{left} {bottom}H{right}" stroke="#4a5b70"/>',
        f'<circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="5" fill="#f2f4f5"/>',
        text(f"{label_x:.1f}", top - 10, f"Peak: {max(totals)} in one week", "s", f'text-anchor="{anchor}"'),
    ]
    first_day = calendar["weeks"][0]["contributionDays"][0]["date"]
    last_day = calendar["weeks"][-1]["contributionDays"][-1]["date"]
    for x, date, align in ((left, first_day, "start"), (right, last_day, "end")):
        label = datetime.fromisoformat(date).strftime("%b %Y")
        body.append(text(x, bottom + 22, label, "s dim", f'text-anchor="{align}"'))

    sizes = Counter()
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            sizes[edge["node"]["name"]] += edge["size"]
    total = sum(sizes.values())
    if total:
        body.append(text(40, 358, "Languages in public repositories", "m"))
        colors = ["#7dd3fc", "#f2f4f5", "#5b8fc7", "#b48a3e", "#46566b"]
        shares = sizes.most_common(4)
        other = total - sum(size for _, size in shares)
        if other:
            shares.append(("Other", other))
        x = 40.0
        for index, (name, size) in enumerate(shares):
            width = size / total * 760
            body.append(f'<rect x="{x:.1f}" y="374" width="{max(width - 2, 1):.1f}" height="12" fill="{colors[index]}"/>')
            x += width
            legend = 40 + index * 155
            body += [
                f'<rect x="{legend}" y="403" width="10" height="10" fill="{colors[index]}"/>',
                text(legend + 17, 413, f"{name} {size / total:.1%}", "s"),
            ]
    return card(440, "GitHub activity over the last 12 months and languages in public repositories", body)


def launch_time(launch):
    net = datetime.fromisoformat(launch["net"].replace("Z", "+00:00"))
    precision = (launch.get("net_precision") or {}).get("abbrev", "")
    if precision in ("SEC", "MIN", "HR"):
        local = net.astimezone(MAKASSAR)
        return f"{local:%d %b %Y, %H:%M} Makassar", f"{net:%d %b, %H:%M} UTC"
    if precision == "DAY":
        return f"{net:%d %b %Y}", "Time to be confirmed"
    return f"No earlier than {net:%b %Y}", "Date to be confirmed"


def render_launches(launches):
    now = datetime.now(timezone.utc)
    upcoming = [
        launch
        for launch in launches
        if datetime.fromisoformat(launch["net"].replace("Z", "+00:00")) > now
    ][:3]
    if not upcoming:
        raise ValueError("No upcoming launches returned")

    body = [text(40, 44, "Next SpaceX launches", "h")]
    for index, launch in enumerate(upcoming):
        y = 88 + index * 74
        mission = launch.get("mission") or {}
        name = mission.get("name") or launch["name"].split("|")[-1].strip()
        rocket = launch["rocket"]["configuration"]["name"]
        orbit = (mission.get("orbit") or {}).get("name")
        details = ", ".join(filter(None, (rocket, orbit, launch["pad"]["location"]["name"])))
        when, note = launch_time(launch)
        body += [
            f'<path d="M40 {y - 26}H800" stroke="#1d2a3b"/>',
            f'<circle cx="46" cy="{y - 1}" r="5" fill="{"#7dd3fc" if index == 0 else "#4a5b70"}"/>',
            text(64, y + 5, shorten(name, 40), "m", 'font-weight="600"'),
            text(64, y + 28, shorten(details, 62), "s dim"),
            text(800, y + 5, when, "m", 'text-anchor="end"'),
            text(800, y + 28, note, "s dim", 'text-anchor="end"'),
        ]
    return card(286, "The next three scheduled SpaceX launches", body)


def update_telemetry():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN is not set")
    result = fetch(
        "https://api.github.com/graphql",
        {"query": QUERY, "variables": {"login": LOGIN}},
        token,
    )
    if result.get("errors"):
        raise RuntimeError(result["errors"])
    return render_telemetry(result["data"]["user"])


def update_launches():
    return render_launches(fetch(LAUNCH_API)["results"])


def main():
    ASSETS.mkdir(exist_ok=True)
    failed = False
    # Each card is independent: if one source is down, its previous image stays.
    for filename, update in (("telemetry.svg", update_telemetry), ("launches.svg", update_launches)):
        try:
            (ASSETS / filename).write_text(update(), encoding="utf-8")
            print(f"Updated {filename}")
        except Exception as error:
            failed = True
            print(f"::warning::Could not update {filename}: {error}")
    return failed


if __name__ == "__main__":
    sys.exit(main())
