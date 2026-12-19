#!/usr/bin/env python3
"""Generate README.md and its small SVG assets from live GitHub data.

Outputs:
  README.md
  assets/dots/<language>.svg
  assets/badges/<repo>-<stat>.svg
"""

from __future__ import annotations

import html
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USER = "Voya-rina"
ROOT = Path(__file__).resolve().parents[2]
DOTS_DIR = ROOT / "assets" / "dots"
BADGES_DIR = ROOT / "assets" / "badges"
CARD_TD_WIDTH = 408
GAP_HEIGHT = 34
README = ROOT / "README.md"

TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

SECTIONS = [
    ("Active repositories", ["CaliEdu", "ticket-request", "my-website"]),
    ("Forked repositories", ["ZZUPocket"]),
    ("Docs & Books", ["docs", "the-history-of-human-thought"]),
]

SLUGS = {
    "CaliEdu": "caliedu",
    "ticket-request": "ticket-request",
    "my-website": "my-website",
    "ZZUPocket": "zzupocket",
    "docs": "docs",
    "the-history-of-human-thought": "the-history-of-human-thought",
}

# 截图三连图（浅色 / 深色）
SHOTS = {
    "CaliEdu": ("caliedu-light.jpg", "caliedu-dark.jpg"),
    "ticket-request": ("ticket-light.jpg", "ticket-dark.jpg"),
    "ZZUPocket": ("zzupocket-light.jpg", "zzupocket-dark.jpg"),
}

LANG_COLORS = {
    "Kotlin": "#A97BFF",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6",
    "Python": "#3572A5",
    "Batchfile": "#C1F12E",
    "PowerShell": "#012456",
    "Shell": "#89E051",
    "Markdown": "#7D8EA3",
    "C": "#555555",
    "C++": "#F34B7D",
    "C#": "#178600",
    "Java": "#B07219",
    "Go": "#00ADD8",
    "Rust": "#DEA584",
    "Swift": "#F05138",
    "Dart": "#00B4AB",
    "Ruby": "#701516",
    "PHP": "#4F5D95",
    "Makefile": "#427819",
    "CMake": "#DA3434",
    "Dockerfile": "#384D54",
    "Vue": "#41B883",
    "SCSS": "#C6538C",
    "Jupyter Notebook": "#DA5B0B",
    "Assembly": "#6E4C13",
    "Lua": "#000080",
    "TeX": "#3D6117",
}

BADGE_COLORS = {
    "commits": "#0969da",
    "stars": "#bf8700",
    "PRs": "#8250df",
    "upstream": "#bf8700",
}

FORK_AUTHOR_NAMES = {"voyarina", "voya-rina", "cswarrior9770"}
FORK_AUTHOR_EMAILS = {"voyarina@qq.com", "cswarrior@qq.com"}


def api(path: str):
    url = path if path.startswith("http") else "https://api.github.com" + path
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USER}-profile-readme",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    last_error: Exception | None = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp), resp.headers.get("Link")
        except urllib.error.HTTPError as exc:
            if exc.code == 409:
                return [], None
            detail = exc.read().decode("utf-8", "replace")[:200]
            last_error = RuntimeError(f"GitHub API {exc.code} · {url} · {detail}")
            if exc.code >= 500 and attempt < 2:
                time.sleep(2)
                continue
            raise last_error from exc
        except Exception as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(2)
                continue
            raise
    raise RuntimeError(str(last_error))


def commit_count(full_name: str) -> int:
    data, link = api(f"/repos/{full_name}/commits?per_page=1")
    if not link:
        return len(data)
    for part in link.split(","):
        if 'rel="last"' in part:
            url = part.split(";")[0].strip()[1:-1]
            query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            return int(query.get("page", ["1"])[0])
    return len(data)


def is_mine(commit: dict) -> bool:
    login = ((commit.get("author") or {}).get("login") or "").lower()
    author = commit.get("commit", {}).get("author") or {}
    name = (author.get("name") or "").lower()
    email = (author.get("email") or "").lower()
    return (
        login == USER.lower()
        or name in FORK_AUTHOR_NAMES
        or email in FORK_AUTHOR_EMAILS
    )


def fork_commit_count(full_name: str) -> int:
    branches, _ = api(f"/repos/{full_name}/branches?per_page=100")
    shas: set[str] = set()
    for branch in branches:
        name = urllib.parse.quote(branch["name"])
        commits, _ = api(f"/repos/{full_name}/commits?sha={name}&per_page=100")
        for commit in commits:
            if is_mine(commit):
                shas.add(commit["sha"])
    return len(shas)


def upstream_pr_count(upstream: str) -> int:
    query = urllib.parse.quote(f"repo:{upstream} author:{USER} type:pr")
    data, _ = api(f"/search/issues?q={query}&per_page=100")
    return sum(1 for item in data.get("items", []) if "pull_request" in item)


def fmt_number(n: int) -> str:
    if n >= 10000:
        return f"{n / 10000:.1f}万"
    return str(n)


def lang_slug(name: str) -> str:
    return name.lower().replace("#", "sharp").replace(" ", "-")


def collect(name: str) -> dict:
    detail, _ = api(f"/repos/{USER}/{name}")
    full_name = f"{USER}/{name}"
    if detail.get("fork"):
        parent = detail.get("parent") or {}
        upstream = parent.get("full_name") or full_name
        upstream_stars = int(parent.get("stargazers_count") or 0)
        primary = detail.get("language") or "Markdown"
        stats = [
            ("commits", str(fork_commit_count(full_name))),
            ("PRs", str(upstream_pr_count(upstream))),
            ("upstream", f"★ {fmt_number(upstream_stars)}"),
        ]
        fork = (upstream, f"https://github.com/{upstream}")
    else:
        primary = detail.get("language") or "Markdown"
        stats = [
            ("commits", str(commit_count(full_name))),
            ("stars", str(int(detail.get("stargazers_count") or 0))),
        ]
        fork = None
    return {
        "name": name,
        "slug": SLUGS[name],
        "url": f"https://github.com/{full_name}",
        "desc": (detail.get("description") or "").strip(),
        "lang": primary,
        "lang_color": LANG_COLORS.get(primary, "#8b949e"),
        "stats": stats,
        "fork": fork,
        "shot": SHOTS.get(name),
    }


def blend(fg: str, bg: str, alpha: float) -> str:
    fg_rgb = [int(fg[i : i + 2], 16) for i in (1, 3, 5)]
    bg_rgb = [int(bg[i : i + 2], 16) for i in (1, 3, 5)]
    out = [round(f * alpha + b * (1 - alpha)) for f, b in zip(fg_rgb, bg_rgb)]
    return "#" + "".join(f"{v:02x}" for v in out)


def text_width(text: str, size: float) -> float:
    narrow = set("ilI1.,:;'|!`")
    wide = set("mwMW@")
    total = 0.0
    for ch in text:
        if ch in "★☆✦✓✔" or ord(ch) > 0x2E7F:
            factor = 1.0
        elif ch in narrow:
            factor = 0.3
        elif ch in wide:
            factor = 0.85
        elif ch.isupper():
            factor = 0.66
        elif ch.isdigit():
            factor = 0.58
        elif ch == " ":
            factor = 0.3
        else:
            factor = 0.53
        total += factor * size
    return total


def badge_svg(label: str, value: str, color: str) -> str:
    font = "-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Noto Sans CJK SC','Microsoft YaHei',sans-serif"
    size = 12.0
    height = 24
    w_label = round(text_width(label, size) + 14)
    w_value = round(text_width(value, size) + 16)
    width = w_label + w_value
    light_tint = blend(color, "#ffffff", 0.14)
    dark_tint = blend(color, "#15171b", 0.14)
    lx = w_label / 2
    vx = w_label + w_value / 2
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(label)} {html.escape(value)}">
<style>
  .bd{{fill:#ffffff}}
  .bo{{fill:none;stroke:#000000;stroke-opacity:.1}}
  .lk{{fill:#ededf0}}
  .lv{{fill:{light_tint}}}
  .k{{font-family:{font};font-size:{size}px;font-weight:500;letter-spacing:.01em;fill:#86868b}}
  .v{{font-family:{font};font-size:{size}px;font-weight:600;letter-spacing:.01em;fill:#1d1d1f}}
  @media (prefers-color-scheme: dark) {{
    .bd{{fill:#15171b}}
    .bo{{stroke:#ffffff;stroke-opacity:.09}}
    .lk{{fill:#25282e}}
    .lv{{fill:{dark_tint}}}
    .k{{fill:#868b95}}
    .v{{fill:#f5f5f7}}
  }}
</style>
<clipPath id="r"><rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="5.5"/></clipPath>
<rect class="bd" x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="5.5"/>
<g clip-path="url(#r)">
  <rect class="lk" x="0" y="0" width="{w_label}" height="{height}"/>
  <rect class="lv" x="{w_label}" y="0" width="{w_value}" height="{height}"/>
</g>
<rect class="bo" x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="5.5"/>
<text class="k" x="{lx:g}" y="16.3" text-anchor="middle">{html.escape(label)}</text>
<text class="v" x="{vx:g}" y="16.3" text-anchor="middle">{html.escape(value)}</text>
</svg>
"""


def pill_svg(text: str) -> str:
    font = "-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Noto Sans CJK SC','Microsoft YaHei',sans-serif"
    size = 12.0
    height = 20
    width = round(text_width(text, size) + 14)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(text)}">
<style>
  .bo{{fill:none;stroke:#000000;stroke-opacity:.18}}
  .t{{font-family:{font};font-size:{size}px;font-weight:500;letter-spacing:.005em;fill:#1d1d1f}}
  @media (prefers-color-scheme: dark) {{
    .bo{{stroke:#ffffff;stroke-opacity:.2}}
    .t{{fill:#f5f5f7}}
  }}
</style>
<rect class="bo" x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="5.5"/>
<text class="t" x="{width / 2:g}" y="14.2" text-anchor="middle">{html.escape(text)}</text>
</svg>
"""


def spacer_svg() -> str:
    return '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"></svg>\n'


def gap_svg() -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="{GAP_HEIGHT}"></svg>\n'


def lang_svg(lang: str, color: str) -> str:
    font = "-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Noto Sans CJK SC','Microsoft YaHei',sans-serif"
    size = 12.0
    height = 24
    gap = 6.0
    width = round(12 + gap + text_width(lang, size) + 2)
    tx = 12 + gap
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(lang)}">
<style>
  .o{{fill:{color};stroke:#000000;stroke-opacity:.14;stroke-width:1}}
  .t{{font-family:{font};font-size:{size}px;font-weight:400;letter-spacing:.005em;fill:#59636e}}
  @media (prefers-color-scheme: dark) {{
    .o{{stroke:#ffffff;stroke-opacity:.18}}
    .t{{fill:#9198a1}}
  }}
</style>
<circle class="o" cx="6" cy="12" r="5.5"/>
<text class="t" x="{tx:g}" y="16.3" text-anchor="start">{html.escape(lang)}</text>
</svg>
"""


def card_table(card: dict) -> str:
    name = html.escape(card["name"])
    url = card["url"]
    desc = html.escape(card["desc"])

    if card["fork"]:
        upstream, upstream_url = card["fork"]
        title = (
            f'<strong><a href="{url}">{name}</a></strong> &nbsp;│&nbsp; '
            f'<img src="assets/pill-upstream.svg" height="20" alt="upstream" align="texttop"> '
            f'<a href="{upstream_url}">{html.escape(upstream)}</a>'
        )
    else:
        title = f'<strong><a href="{url}">{name}</a></strong>'

    lines = ['<table align="left">', "<tr>"]
    lines.append(f'<td width="{CARD_TD_WIDTH}" valign="top">')

    dot = f"assets/dots/{lang_slug(card['lang'])}.svg"
    badges = []
    for label, value in card["stats"]:
        badge = f"assets/badges/{card['slug']}-{label.lower()}.svg"
        badges.append(
            f'<img src="{badge}" height="24" alt="{html.escape(label)} {html.escape(value)}" align="middle">'
        )
    stats_line = (
        f'<img src="{dot}" height="24" alt="{html.escape(card["lang"])}" align="middle"> &nbsp; '
        + "&nbsp; ".join(badges)
    )
    gap = f'<img src="assets/gap.svg" width="1" height="{GAP_HEIGHT}" alt="" align="top">'
    lines.append(f"<p>{title}{gap}<br>{desc}{gap}<br>{stats_line}</p>")

    shot = card["shot"]
    if shot:
        lines.append(
            f'<p><a href="{url}"><picture><source media="(prefers-color-scheme: dark)" '
            f'srcset="assets/shots/{shot[1]}"><img src="assets/shots/{shot[0]}" '
            f'alt="{name} 界面截图" width="100%"></picture></a></p>'
        )
    lines.append("</td>")
    lines.append("</tr>")
    lines.append("</table>")
    return "\n".join(lines)


SPACER = (
    '<img src="assets/spacer.svg" width="4" height="1" '
    'align="left" alt="">'
)


def render_cards(cards: list[dict]) -> str:
    blocks: list[str] = []
    for i in range(0, len(cards), 2):
        pair = cards[i : i + 2]
        blocks.append(card_table(pair[0]))
        if len(pair) == 2:
            blocks.append(SPACER)
            blocks.append(card_table(pair[1]))
        blocks.append("<br clear=\"all\">")
    return "\n".join(blocks)


def write_if_changed(path: Path, content: str) -> bool:
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return True


def main() -> None:
    by_name = {name: collect(name) for names in (s[1] for s in SECTIONS) for name in names}

    DOTS_DIR.mkdir(parents=True, exist_ok=True)
    BADGES_DIR.mkdir(parents=True, exist_ok=True)

    parts = ["<!-- generated by .github/scripts/build_profile.py -->", ""]
    for title, names in SECTIONS:
        cards = [by_name[n] for n in names]
        parts.append(f'<h2 align="left">{html.escape(title)}</h2>')
        parts.append("")
        parts.append(render_cards(cards))
        parts.append("")

    readme = "\n".join(parts).rstrip() + "\n"
    changed = []
    if write_if_changed(README, readme):
        changed.append("README.md")

    for card in by_name.values():
        dot_path = DOTS_DIR / f"{lang_slug(card['lang'])}.svg"
        if write_if_changed(dot_path, lang_svg(card["lang"], card["lang_color"])):
            changed.append(str(dot_path.relative_to(ROOT)))
        for label, value in card["stats"]:
            badge_path = BADGES_DIR / f"{card['slug']}-{label.lower()}.svg"
            svg = badge_svg(label, value, BADGE_COLORS[label])
            if write_if_changed(badge_path, svg):
                changed.append(str(badge_path.relative_to(ROOT)))

    pill = ROOT / "assets" / "pill-upstream.svg"
    if write_if_changed(pill, pill_svg("upstream")):
        changed.append(str(pill.relative_to(ROOT)))
    spacer = ROOT / "assets" / "spacer.svg"
    if write_if_changed(spacer, spacer_svg()):
        changed.append(str(spacer.relative_to(ROOT)))
    gap = ROOT / "assets" / "gap.svg"
    if write_if_changed(gap, gap_svg()):
        changed.append(str(gap.relative_to(ROOT)))

    if changed:
        print("更新：" + ", ".join(changed))
    else:
        print("数据未变化，跳过写入。")


if __name__ == "__main__":
    main()
