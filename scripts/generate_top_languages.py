#!/usr/bin/env python3
"""Generate a profile README chart from the owner's public repository languages."""

import html
import json
import os
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen

OWNER = "aryamanstha"
API_URL = "https://api.github.com"
OUTPUT = "assets/top-languages.svg"
LANGUAGE_COLORS = {
    "Blade": "#f7523f",
    "C#": "#178600",
    "CSS": "#563d7c",
    "CoffeeScript": "#244776",
    "HTML": "#e34c26",
    "JavaScript": "#f1e05a",
    "Jupyter Notebook": "#da5b0b",
    "PHP": "#4f5d95",
    "Python": "#3572a5",
}


def github_get(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "aryamanstha-profile-languages",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(url, headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response), response.headers.get("Link", "")


def public_repositories():
    url = f"{API_URL}/users/{OWNER}/repos?type=owner&per_page=100"
    repositories = []
    while url:
        page, link_header = github_get(url)
        repositories.extend(page)
        next_link = re.search(r'<([^>]+)>;\\s*rel="next"', link_header)
        url = next_link.group(1) if next_link else None
    return repositories


def language_totals():
    totals = {}
    for repository in public_repositories():
        if repository.get("private") or repository.get("fork"):
            continue
        languages, _ = github_get(repository["languages_url"])
        for name, byte_count in languages.items():
            totals[name] = totals.get(name, 0) + byte_count

    if not totals:
        raise RuntimeError("No language data found for public repositories")
    return sorted(totals.items(), key=lambda item: item[1], reverse=True)[:6]


def render_chart(languages):
    total_bytes = sum(byte_count for _, byte_count in languages)
    width = 495
    height = 68 + 38 * len(languages)
    rows = []
    for index, (name, byte_count) in enumerate(languages):
        y = 52 + 38 * index
        percentage = byte_count / total_bytes * 100
        label = html.escape(name)
        color = LANGUAGE_COLORS.get(name, "#6e7781")
        bar_width = 447 * byte_count / languages[0][1]
        rows.append(
            f'<text x="24" y="{y}" class="label">{label}</text>'
            f'<text x="471" y="{y}" class="value" text-anchor="end">{percentage:.1f}%</text>'
            f'<rect x="24" y="{y + 8}" width="447" height="7" rx="3.5" fill="#eaeef2"/>'
            f'<rect x="24" y="{y + 8}" width="{bar_width:.2f}" height="7" rx="3.5" fill="{color}"/>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">'
        '<title id="title">Top programming languages</title>'
        '<desc id="description">Language byte totals from public, non-fork repositories.</desc>'
        '<rect x="0.5" y="0.5" width="494" height="' + str(height - 1) + '" rx="6" '
        'fill="#ffffff" stroke="#d0d7de"/>'
        '<text x="24" y="29" class="heading">Top languages</text>'
        + "".join(rows)
        + '<style>text{font-family:-apple-system,BlinkMacSystemFont,Segoe UI, sans-serif}'
        '.heading{font-size:16px;font-weight:600;fill:#1f2328}'
        '.label,.value{font-size:12px;fill:#1f2328}.value{fill:#656d76}</style>'
        '</svg>\n'
    )


def main():
    languages = language_totals()
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as chart:
        chart.write(render_chart(languages))
    print(f"Updated {OUTPUT} with {len(languages)} languages")


if __name__ == "__main__":
    main()
