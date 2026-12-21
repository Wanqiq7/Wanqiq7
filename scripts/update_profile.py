#!/usr/bin/env python3
"""Refresh a GitHub profile from public repository and commit metadata."""

import json
import os
import re
import subprocess
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path
from textwrap import wrap

ROOT = Path(__file__).resolve().parents[1]
USER = "Wanqiq7"
MAIN_PROJECTS = (
    ("Mujoco_Sentry", "MuJoCo simulation for validating RoboMaster Sentry control algorithms."),
    ("SMC_LESO", "Hardware-independent C++ gimbal control with disturbance estimation and benchmarks."),
)
UPDATE_REPOS = (
    "Wanqiq7/Mujoco_Sentry", "GUET-PLDX/ROS2_LIBXR", "Wanqiq7/SMC_LESO",
    "Wanqiq7/2026-PLDX_RMUL_Hero",
)
THEMES = {
    "light": {"bg": "#F2F7FC", "border": "#CADDEE", "ink": "#233D57", "accent": "#235A91",
              "series": ("#235A91", "#688FBA", "#8262A3", "#16727A")},
    "dark": {"bg": "#111C2B", "border": "#2C4259", "ink": "#C9D8E8", "accent": "#A2C9F1",
             "series": ("#A2C9F1", "#5B8AB8", "#CFADF0", "#4DAEB7")},
}
REPO_PATH = "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75H5a2 2 0 0 1-3-1.75V2.5ZM4.5 1.5a1 1 0 0 0-1 1V10A2.7 2.7 0 0 1 5 9.5h7.5v-8Zm0 9.5a1 1 0 1 0 0 2h8v-2Z"


def api(path, **params):
    encoded = urllib.parse.urlencode(params)
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        result = subprocess.run(
            ["gh", "api", "/" + path + ("?" + encoded if encoded else "")],
            capture_output=True, text=True, check=True,
        )
        return json.loads(result.stdout)
    url = f"https://api.github.com/{path}" + ("?" + encoded if encoded else "")
    request = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "wanqiq-profile",
    })
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def public_original_repos():
    repos = []
    page = 1
    while True:
        batch = api(f"users/{USER}/repos", type="owner", per_page=100, page=page)
        repos.extend(repo for repo in batch if not repo["private"] and not repo["fork"]
                     and repo["name"].casefold() != USER.casefold())
        if len(batch) < 100:
            return repos
        page += 1


def line(value, x, y, *, size=14, bold=False, color="var(--ink)"):
    weight = 600 if bold else 400
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(value))}</text>'


def svg(title, width, height, palette, lines):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title, quote=True)}">\n'
        f'<title>{escape(title)}</title>\n'
        f'<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Liberation Sans,sans-serif" '
        f'style="--ink:{palette["ink"]}">\n'
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" '
        f'fill="{palette["bg"]}" stroke="{palette["border"]}" />\n'
        + "\n".join(lines)
        + '\n</g>\n</svg>\n'
    )


def stats_card(stats, palette):
    rows = [line("GitHub Stats", 25, 35, size=18, bold=True, color=palette["accent"])]
    for i, (label, value) in enumerate(stats):
        y = 65 + i * 23
        rows.extend((f'<circle cx="30" cy="{y-4}" r="3" fill="{palette["accent"]}" />',
                     line(label, 45, y, size=13), line(value, 254, y, size=13, bold=True)))
    return svg("Wanqiq7 GitHub Stats", 370, 172, palette, rows)


def language_card(repos, palette):
    languages = Counter(repo["language"] for repo in repos if repo["language"])
    visible = languages.most_common(3)
    if len(languages) > 3:
        visible += [("Other", languages.total() - sum(count for _, count in visible))]
    total = languages.total()
    rows = [line("Top Languages", 25, 35, size=18, bold=True, color=palette["accent"]),
            line("Primary language by public repository", 25, 58, size=12)]
    x = 25
    for i, (name, count) in enumerate(visible):
        color = palette["series"][i]
        width = 291 * count / total
        rows.append(f'<rect x="{x:.2f}" y="76" width="{width:.2f}" height="8" fill="{color}" />')
        x += width
        y = 111 + 24 * (i // 2)
        label_x = 25 + (i % 2) * 151
        rows.append(f'<circle cx="{label_x+5}" cy="{y-4}" r="4.5" fill="{color}" />')
        rows.append(line(f"{name}  {count / total:.1%}", label_x+15, y, size=12))
    if not visible:
        rows.append(line("No repository language data", 25, 98, size=13))
    return svg("Wanqiq7 Top Languages by public repository", 348, 172, palette, rows)


def project_card(repo, description, palette):
    name = repo["full_name"]
    rows = [f'<path transform="translate(24 22)" fill="{palette["accent"]}" d="{REPO_PATH}" />',
            line(name, 49, 36, size=18, bold=True, color=palette["accent"])]
    rows.extend(line(text, 25, 62 + 16 * i, size=13) for i, text in enumerate(wrap(description, 92)))
    marks = [repo["language"] or "Mixed", f'★ {repo["stargazers_count"]}',
             f'{repo["forks_count"]} forks']
    for x, text in zip((25, 137, 227), marks):
        rows.append(line(text, x, 100, size=12))
    return svg(f"{name} · {description}", 738, 120, palette, rows)


def readme_picture(stem, url, alt):
    return (
        f'<p align="left"><a href="{escape(url, quote=True)}"><picture>'
        f'<source media="(prefers-color-scheme: dark)" srcset="./assets/{stem}-dark.svg" />'
        f'<img src="./assets/{stem}-light.svg" alt="{escape(alt, quote=True)}" />'
        "</picture></a></p>"
    )


def replace_section(readme, name, content):
    start, end = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
    if readme.count(start) != 1 or readme.count(end) != 1 or readme.index(start) >= readme.index(end):
        raise ValueError(f"Expected one ordered pair of {name} markers")
    return re.sub(f"({re.escape(start)})[\\s\\S]*?({re.escape(end)})",
                  lambda _: f"{start}\n{content}\n{end}", readme, count=1)


def commit_updates():
    updates = []
    for name in UPDATE_REPOS:
        for item in api(f"repos/{name}/commits", author=USER, per_page=15):
            commit = item["commit"]
            heading = commit["message"].splitlines()[0]
            match = re.match(r"^(feat|fix|perf|docs)(?:\([^)]+\))?!?:\s*(.+)$", heading)
            if match:
                when = commit["committer"]["date"]
                title = match[2]
                updates.append((when, name, title[0].upper() + title[1:], item["html_url"]))
                break
    updates.sort(reverse=True)
    return "\n".join(
        f"- <samp>{date.fromisoformat(when[:10]).isoformat()}</samp> · "
        f'<a href="{escape(url, quote=True)}">{escape(title)}</a> · <samp>{escape(name.split("/")[1])}</samp>'
        for when, name, title, url in updates[:3]
    )


def main():
    readme = (ROOT / "README.md").read_text()
    repos = public_original_repos()
    stars = sum(repo["stargazers_count"] for repo in repos)
    prs = api("search/issues", q=f"is:pr is:public is:merged author:{USER}", per_page=1)
    issues = api("search/issues", q=f"is:issue is:public author:{USER}", per_page=1)
    stats = (("Public non-fork repos", len(repos)), ("Stars on those repos", stars),
             ("Merged public PRs", prs["total_count"]), ("Public issues opened", issues["total_count"]))
    files = {}
    for mode, palette in THEMES.items():
        files[f"stats-{mode}.svg"] = stats_card(stats, palette)
        files[f"languages-{mode}.svg"] = language_card(repos, palette)

    cards = []
    for name, description in MAIN_PROJECTS:
        repo = api(f"repos/{USER}/{name}")
        stem = "project-" + name.lower()
        cards.append(readme_picture(stem, repo["html_url"], f'{repo["full_name"]} · {description}'))
        for mode, palette in THEMES.items():
            files[f"{stem}-{mode}.svg"] = project_card(repo, description, palette)

    readme = replace_section(readme, "PROJECTS", "\n".join(cards))
    readme = replace_section(readme, "UPDATES", commit_updates())
    for name, markup in files.items():
        (ROOT / "assets" / name).write_text(markup)
    (ROOT / "README.md").write_text(readme)


if __name__ == "__main__":
    main()
