"""Collect GitHub repository traffic and render a self-contained SVG."""
import argparse
from datetime import date, datetime, timedelta, timezone
from html import escape
from json import dump, load
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen


METRICS = (
    ("views", "count", "Page views", "#93c5fd"),
    ("views", "uniques", "Unique visitors", "#c4b5fd"),
    ("clones", "count", "Full clones", "#6ee7b7"),
    ("clones", "uniques", "Unique cloners", "#fcd34d"),
)


def collect(repo, token, archive, today):
    snapshot = {}
    for endpoint in ("views", "clones", "popular/referrers", "popular/paths"):
        request = Request(f"https://api.github.com/repos/{repo}/traffic/{endpoint}", headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
        })
        with urlopen(request, timeout=30) as response:
            snapshot[endpoint] = load(response)
    for endpoint in ("views", "clones"):
        rows = {date.fromisoformat(row["timestamp"][:10]): row for row in snapshot[endpoint][endpoint]}
        history = archive.setdefault(endpoint, {})
        for offset in range(14):
            day = today - timedelta(days=offset)
            row = rows.get(day)
            if row:
                history[day.isoformat()] = {key: row[key] for key in ("count", "uniques")}
            else:
                history.setdefault(day.isoformat(), {"count": 0, "uniques": 0})
    archive["totals"] = {endpoint: {key: snapshot[endpoint][key] for key in ("count", "uniques")}
                         for endpoint in ("views", "clones")}
    archive["referrers"] = snapshot["popular/referrers"]
    archive["paths"] = snapshot["popular/paths"]
    return archive


def label(x, y, value, size=15, color="#e2e8f0"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{escape(str(value))}</text>'


def chart(repo, archive, today, demo=False):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 630" role="img" aria-labelledby="title desc">',
             '<title id="title">Repository traffic dashboard</title>',
             '<desc id="desc">Four daily line charts and lists of top referrers and popular pages.</desc>',
             '<rect width="960" height="630" rx="22" fill="#0b1120"/>',
             '<g font-family="system-ui, sans-serif">',
             label(28, 43, "Repository traffic", 29, "#f8fafc"),
             label(28, 71, f"{repo}  ·  14-day window ending {today} UTC" + ("  ·  SAMPLE DATA" if demo else ""), 15, "#94a3b8")]
    days = [(today - timedelta(days=offset)).isoformat() for offset in range(13, -1, -1)]
    for index, (source, key, title, color) in enumerate(METRICS):
        x = 28 + (index % 2) * 460
        y = 94 + (index // 2) * 170
        values = [archive.get(source, {}).get(day, {}).get(key, 0) for day in days]
        limit = max(1, max(values))
        parts.extend([f'<rect x="{x}" y="{y}" width="444" height="154" rx="12" fill="#151f33"/>',
                      label(x+16, y+27, title, 16, color),
                      label(x+16, y+57, f"{archive['totals'][source][key]:,}", 25, "#f8fafc"),
                      label(x+310, y+26, f"Daily peak {max(values):,}", 13, "#aab9ce")])
        points = " ".join(f"{x+16+i*31.6:.1f},{y+117-value/limit*47:.1f}" for i, value in enumerate(values))
        parts.append(f'<path d="M{x+16} {y+117}h411" stroke="#44546d"/>')
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
        parts.extend([label(x+16, y+140, days[0][5:], 12, "#aab9ce"),
                      label(x+390, y+140, days[-1][5:], 12, "#aab9ce")])
    for x, heading, rows, key in ((28, "Top referrers", archive["referrers"], "referrer"),
                                  (488, "Popular pages", archive["paths"], "path")):
        parts.append(f'<rect x="{x}" y="434" width="444" height="146" rx="12" fill="#151f33"/>')
        parts.append(label(x+16, 462, heading, 17))
        if not rows:
            parts.append(label(x+16, 494, "No results reported by GitHub", 14, "#aab9ce"))
        for index, row in enumerate(rows[:3]):
            name = row[key]
            if len(name) > 37:
                name = name[:36] + "…"
            y = 492 + index * 30
            parts.extend([label(x+16, y, name, 14), label(x+313, y, f"{row['count']:,} views", 14, "#aab9ce")])
    parts.append(label(28, 609, "Headline totals use GitHub’s window-level counts. Daily points use UTC.", 13, "#94a3b8"))
    return "\n".join(parts + ["</g></svg>\n"])


def sample(today):
    rows = {"views": {}, "clones": {}}
    for offset in range(14):
        day = (today - timedelta(days=13-offset)).isoformat()
        lift = [4, 9, 5, 17, 19, 8, 10, 12, 23, 11, 8, 30, 22, 13][offset]
        rows["views"][day] = {"count": lift*5, "uniques": lift*2}
        rows["clones"][day] = {"count": lift+offset%4, "uniques": lift//2+1}
    rows["totals"] = {"views": {"count": 955, "uniques": 281}, "clones": {"count": 210, "uniques": 86}}
    rows["referrers"] = [{"referrer": "github.com", "count": 311}, {"referrer": "uniqueoss.com", "count": 106}]
    rows["paths"] = [{"path": "/example/tool", "count": 408}, {"path": "/example/tool/releases", "count": 188}]
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    repo = "example/tool" if args.demo else os.environ["GITHUB_REPOSITORY"]
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        parser.error("expected an owner/repository name")
    today = date(2026, 11, 30) if args.demo else datetime.now(timezone.utc).date()
    args.output.mkdir(parents=True, exist_ok=True)
    history = args.output / "history.json"
    if args.demo:
        archive = sample(today)
    else:
        archive = {}
        if history.exists():
            with history.open(encoding="utf-8") as file:
                archive = load(file)
        if archive and archive.get("repository") != repo:
            parser.error("archive belongs to a different repository")
        archive = collect(repo, os.environ["TRAFFIC_TOKEN"], archive, today)
        archive["repository"] = repo
    svg = chart(repo, archive, today, args.demo)
    (args.output / "dashboard.svg").write_text(svg, encoding="utf-8")
    if not args.demo:
        with history.open("w", encoding="utf-8") as file:
            dump(archive, file, indent=2, sort_keys=True)
            file.write("\n")


if __name__ == "__main__":
    main()
