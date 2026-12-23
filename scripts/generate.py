#!/usr/bin/env python3
"""
Generate theme-adaptive SVG telemetry cards and update dynamic sections in README.md.
Uses only Python 3.12 standard library. Reads token from PROFILE_TOKEN / GITHUB_TOKEN,
or falls back to the local `gh` CLI when run interactively.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from html import escape
from pathlib import Path

OWNER = "Ayash13"
ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
README_PATH = ROOT / "README.md"
CACHE_PATH = ROOT / "data" / "telemetry_cache.json"

GRAPHQL_PAGE1 = """
query($login: String!) {
  user(login: $login) {
    login
    name
    bio
    company
    location
    createdAt
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name
          description
          url
          stargazerCount
          forkCount
          pushedAt
          primaryLanguage { name color }
          repositoryTopics(first: 3) {
            nodes {
              topic { name }
            }
          }
          readme: object(expression: "HEAD:README.md") {
            ... on Blob { text }
          }
        }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        description
        url
        isPrivate
        stargazerCount
        pushedAt
        primaryLanguage { name color }
      }
    }
  }
}
"""

GRAPHQL_PAGE_NEXT = """
query($login: String!, $cursor: String!) {
  user(login: $login) {
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        description
        url
        isPrivate
        stargazerCount
        pushedAt
        primaryLanguage { name color }
      }
    }
  }
}
"""

LANG_COLORS = {
    "TypeScript": "#3178c6",
    "Python": "#3572A5",
    "JavaScript": "#eab308",
    "Go": "#00ADD8",
    "Dart": "#00B4AB",
    "PHP": "#777BB4",
    "Kotlin": "#A97BFF",
    "C#": "#7355dd",
    "Nix": "#5277C3",
    "MQL5": "#f97316",
    "Other": "#8b949e",
}

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "card": "#161b22",
        "border": "#262c36",
        "grid": "#21262d",
        "text": "#f0f6fc",
        "muted": "#8b949e",
        "dim": "#6e7681",
        "accent": "#3fb950",
        "accent_soft": "#196c2e",
        "accent_bg": "#0f291a",
        "cyan": "#58a6ff",
        "pill_bg": "#1c2128",
        "track": "#21262d",
        "heat": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
        "spark_fill_top": "#3fb950",
        "spark_fill_opacity": "0.24",
    },
    "light": {
        "bg": "#ffffff",
        "card": "#f6f8fa",
        "border": "#d0d7de",
        "grid": "#eaeef2",
        "text": "#1f2328",
        "muted": "#59636e",
        "dim": "#6e7781",
        "accent": "#1a7f37",
        "accent_soft": "#2da44e",
        "accent_bg": "#dafbe1",
        "cyan": "#0969da",
        "pill_bg": "#eaeef2",
        "track": "#e1e4e8",
        "heat": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
        "spark_fill_top": "#1a7f37",
        "spark_fill_opacity": "0.18",
    },
}


def run_graphql(query: str, variables: dict) -> dict:
    token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "Ayash13-profile-generator",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if "errors" in data:
            raise RuntimeError(f"GraphQL error: {data['errors']}")
        return data

    cmd = ["gh", "api", "graphql", "-f", f"query={query}"]
    for k, v in variables.items():
        cmd.extend(["-f", f"{k}={v}"])
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def fetch_telemetry() -> dict:
    p1 = run_graphql(GRAPHQL_PAGE1, {"login": OWNER})
    user = p1["data"]["user"]
    repos = list(user["repositories"]["nodes"])
    page_info = user["repositories"]["pageInfo"]
    while page_info["hasNextPage"]:
        nxt = run_graphql(
            GRAPHQL_PAGE_NEXT,
            {"login": OWNER, "cursor": page_info["endCursor"]},
        )
        rblock = nxt["data"]["user"]["repositories"]
        repos.extend(rblock["nodes"])
        page_info = rblock["pageInfo"]

    cal = user["contributionsCollection"]["contributionCalendar"]
    total_contribs = cal["totalContributions"]
    restricted = user["contributionsCollection"]["restrictedContributionsCount"]
    public_contribs = max(0, total_contribs - restricted)

    has_private_repo_scope = any(r["isPrivate"] for r in repos)
    has_private_contrib_scope = restricted > 0

    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    active_days = sum(1 for d in days if d["contributionCount"] > 0)
    peak_day = max((d["contributionCount"] for d in days), default=0)
    weekly_counts = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]

    # Active 2025-2026 primary languages (excluding markup/boilerplate-only tags)
    cutoff = "2025-01-01"
    active_repos = [r for r in repos if (r.get("pushedAt") or "") >= cutoff]
    if not active_repos:
        active_repos = repos

    lang_counter: Counter[str] = Counter()
    for r in active_repos:
        lang = (r.get("primaryLanguage") or {}).get("name")
        if not lang or lang in {"HTML", "CSS", "Makefile"}:
            continue
        if lang == "Jupyter Notebook":
            lang = "Python"
        lang_counter[lang] += 1

    pub_repos = [r for r in repos if not r["isPrivate"]]
    priv_count = sum(1 for r in repos if r["isPrivate"])
    total_stars = sum(r["stargazerCount"] for r in repos)

    pinned_repos = []
    for r in (user.get("pinnedItems") or {}).get("nodes", []):
        if not r or not r.get("name"):
            continue
        topics = [
            n["topic"]["name"]
            for n in (r.get("repositoryTopics") or {}).get("nodes", [])
            if n and n.get("topic")
        ]
        lang_obj = r.get("primaryLanguage") or {}
        pinned_repos.append(
            {
                "name": r["name"],
                "url": r["url"],
                "lang": lang_obj.get("name") or "Other",
                "lang_color": lang_obj.get("color") or "",
                "stars": r.get("stargazerCount", 0),
                "forks": r.get("forkCount", 0),
                "pushed": (r.get("pushedAt") or "")[:10],
                "desc": (r.get("description") or "").strip(),
                "topics": topics,
                "readme_text": ((r.get("readme") or {}).get("text") or ""),
            }
        )

    data = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "login": user["login"],
        "name": user["name"] or user["login"],
        "bio": user["bio"] or "",
        "company": user["company"] or "",
        "location": user["location"] or "Indonesia",
        "since_year": (user["createdAt"] or "2021")[:4],
        "followers": user["followers"]["totalCount"],
        "total_repos": len(repos),
        "public_repos": len(pub_repos),
        "private_repos": priv_count,
        "total_stars": total_stars,
        "total_contributions": total_contribs,
        "public_contributions": public_contribs,
        "private_contributions": restricted,
        "active_days": active_days,
        "total_days": len(days),
        "peak_day": peak_day,
        "weekly_counts": weekly_counts,
        "weeks": weeks,
        "active_repo_count": len(active_repos),
        "active_languages": lang_counter.most_common(),
        "pinned_repos": pinned_repos,
        "has_private_repo_scope": has_private_repo_scope,
        "has_private_contrib_scope": has_private_contrib_scope,
    }

    cached = json.loads(CACHE_PATH.read_text(encoding="utf-8")) if CACHE_PATH.exists() else {}

    if not has_private_repo_scope and cached:
        for k in ("private_repos", "active_repo_count", "active_languages"):
            if k in cached:
                data[k] = cached[k]
        data["total_repos"] = data["public_repos"] + data["private_repos"]

    if not has_private_contrib_scope and cached:
        for k in (
            "total_contributions",
            "private_contributions",
            "active_days",
            "peak_day",
            "weekly_counts",
            "weeks",
        ):
            if k in cached:
                data[k] = cached[k]

    if has_private_repo_scope and has_private_contrib_scope:
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

    return data


def heat_level(count: int, peak: int) -> int:
    if count <= 0:
        return 0
    if peak <= 4:
        return min(4, count)
    ratio = count / max(peak, 1)
    if count <= 2:
        return 1
    if ratio < 0.25:
        return 2
    if ratio < 0.55:
        return 3
    return 4


def build_banner_svg(data: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    weeks = data["weeks"][-53:]
    peak = data["peak_day"] or 1

    # Heatmap cells inside x=506..845 (53 cols * 6.4 = 339.2px), y=52..97
    heat_cells = []
    cell = 4.8
    step = 6.4
    hx0, hy0 = 506, 54
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week["contributionDays"]):
            lvl = heat_level(day["contributionCount"], peak)
            cx = hx0 + wi * step
            cy = hy0 + di * step
            heat_cells.append(
                f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" '
                f'rx="1.2" fill="{t["heat"][lvl]}"/>'
            )

    # 26-week sparkline inside x=506..844, y=126..178
    spark_vals = data["weekly_counts"][-26:]
    max_w = max(spark_vals) if spark_vals else 1
    max_w = max(max_w, 1)
    sx0, sx1 = 506.0, 843.0
    sy_top, sy_bot = 128.0, 176.0
    pts = []
    n = len(spark_vals)
    for i, val in enumerate(spark_vals):
        px = sx0 + (i / max(n - 1, 1)) * (sx1 - sx0)
        py = sy_bot - (val / max_w) * (sy_bot - sy_top)
        pts.append((px, py, val))

    line_d = " ".join(
        f"{'M' if i == 0 else 'L'} {px:.1f} {py:.1f}" for i, (px, py, _) in enumerate(pts)
    )
    area_d = f"{line_d} L {pts[-1][0]:.1f} {sy_bot:.1f} L {pts[0][0]:.1f} {sy_bot:.1f} Z"
    peak_pt = max(pts, key=lambda p: p[2])
    last_pt = pts[-1]

    name = escape(data["name"])
    bio_line = "Software Engineer (Banking) · Go, Microservices &amp; Backend Systems"
    meta_line = f'{escape(data["location"])} (UTC+7)  ·  {escape(data["company"])}  ·  since {data["since_year"]}'
    pill1 = f'{data["total_contributions"]:,} contributions / 12m'
    pill2 = f'{data["total_repos"]} repos ({data["public_repos"]} pub · {data["private_repos"]} priv)'
    pill3 = f'{data["active_days"]} active days'
    p1_w = max(180, round(len(pill1) * 6.7 + 36))
    p2_w = max(190, round(len(pill2) * 6.7 + 24))
    p2_x = p1_w + 10

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="216" viewBox="0 0 880 216" role="img" aria-label="Ayash13 Engineering Profile Header">
  <defs>
    <linearGradient id="sparkGrad-{theme_name}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t["spark_fill_top"]}" stop-opacity="{t["spark_fill_opacity"]}"/>
      <stop offset="100%" stop-color="{t["spark_fill_top"]}" stop-opacity="0"/>
    </linearGradient>
    <pattern id="dots-{theme_name}" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="0.8" fill="{t["grid"]}"/>
    </pattern>
  </defs>

  <rect x="0.5" y="0.5" width="879" height="215" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>
  <rect x="1" y="1" width="878" height="214" rx="12" fill="url(#dots-{theme_name})" opacity="0.65"/>

  <!-- Left panel -->
  <text x="30" y="38" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11.5" fill="{t["muted"]}">
    <tspan fill="{t["accent"]}" font-weight="600">ayash13@github</tspan><tspan>:~$</tspan><tspan fill="{t["text"]}"> whoami --telemetry</tspan>
  </text>

  <text x="30" y="76" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="25" font-weight="700" letter-spacing="-0.4" fill="{t["text"]}">{name}</text>
  <text x="30" y="102" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="13.5" fill="{t["muted"]}">{bio_line}</text>
  <text x="30" y="126" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" fill="{t["dim"]}">{meta_line}</text>

  <!-- Status pills -->
  <g transform="translate(30, 148)">
    <rect x="0" y="0" width="{p1_w}" height="28" rx="6" fill="{t["accent_bg"]}" stroke="{t["accent_soft"]}" stroke-opacity="0.45"/>
    <circle cx="14" cy="14" r="3.5" fill="{t["accent"]}">
      <animate attributeName="opacity" values="1;0.35;1" dur="2.4s" repeatCount="indefinite"/>
    </circle>
    <text x="25" y="18" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="600" fill="{t["text"]}">{pill1}</text>

    <rect x="{p2_x}" y="0" width="{p2_w}" height="28" rx="6" fill="{t["pill_bg"]}" stroke="{t["border"]}"/>
    <text x="{p2_x + 12}" y="18" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" fill="{t["muted"]}">{pill2}</text>
  </g>
  <text x="30" y="196" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["dim"]}">{pill3} / yr  ·  {data["public_contributions"]} public + {data["private_contributions"]:,} private contributions</text>

  <!-- Divider -->
  <line x1="484" y1="22" x2="484" y2="194" stroke="{t["border"]}" stroke-dasharray="3 3"/>

  <!-- Right panel: 52w heatmap + 26w velocity -->
  <text x="506" y="38" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" font-weight="600" letter-spacing="0.6" fill="{t["muted"]}">52W MATRIX (PUB + PRIV)</text>
  <text x="845" y="38" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" fill="{t["dim"]}">PEAK {peak}/DAY</text>

  <g>{''.join(heat_cells)}</g>

  <text x="506" y="118" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" letter-spacing="0.5" fill="{t["dim"]}">26W VELOCITY</text>
  <text x="845" y="118" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["dim"]}">MAX {max_w}/WK</text>

  <line x1="506" y1="176" x2="844" y2="176" stroke="{t["border"]}"/>
  <path d="{area_d}" fill="url(#sparkGrad-{theme_name})"/>
  <path d="{line_d}" fill="none" stroke="{t["accent"]}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>
  <circle cx="{peak_pt[0]:.1f}" cy="{peak_pt[1]:.1f}" r="2.8" fill="{t["bg"]}" stroke="{t["cyan"]}" stroke-width="1.6"/>
  <circle cx="{last_pt[0]:.1f}" cy="{last_pt[1]:.1f}" r="2.8" fill="{t["accent"]}"/>

  <text x="506" y="196" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["dim"]}">updated {escape(data["generated_at"][:10])}</text>
  <text x="845" y="196" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["dim"]}">last week: {last_pt[2]}</text>
</svg>
'''


def build_telemetry_svg(data: dict, theme_name: str) -> str:
    t = THEMES[theme_name]

    # Top 5 languages + Other across active 2025-2026 code repos
    raw_langs = data["active_languages"]
    total_lang_repos = sum(c for _, c in raw_langs) or 1
    top_langs = raw_langs[:5]
    other_count = sum(c for _, c in raw_langs[5:])
    if other_count > 0:
        top_langs.append(("Other", other_count))

    # Stacked horizontal bar at x=28, y=58, w=376, h=10
    bar_x, bar_y, bar_w, bar_h = 28, 58, 376, 10
    segments = []
    cur_x = float(bar_x)
    for idx, (lang, cnt) in enumerate(top_langs):
        w = (cnt / total_lang_repos) * bar_w
        if idx == len(top_langs) - 1:
            w = (bar_x + bar_w) - cur_x
        color = LANG_COLORS.get(lang, LANG_COLORS["Other"])
        segments.append(
            f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{max(w - 1.5, 2):.1f}" height="{bar_h}" rx="2" fill="{color}"/>'
        )
        cur_x += w

    # Language rows
    lang_rows = []
    row_y0 = 88
    for idx, (lang, cnt) in enumerate(top_langs):
        ry = row_y0 + idx * 25
        pct = round((cnt / total_lang_repos) * 100)
        color = LANG_COLORS.get(lang, LANG_COLORS["Other"])
        track_w = 118
        fill_w = max(4, round((cnt / total_lang_repos) * track_w))
        lang_rows.append(
            f'<circle cx="33" cy="{ry}" r="4" fill="{color}"/>'
            f'<text x="45" y="{ry + 4}" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" font-size="12" font-weight="600" fill="{t["text"]}">{escape(lang)}</text>'
            f'<rect x="164" y="{ry - 3}" width="{track_w}" height="6" rx="3" fill="{t["track"]}"/>'
            f'<rect x="164" y="{ry - 3}" width="{fill_w}" height="6" rx="3" fill="{color}"/>'
            f'<text x="404" y="{ry + 4}" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" fill="{t["muted"]}">{cnt:2d} repos ({pct:2d}%)</text>'
        )

    # Right panel: 16-week bar chart
    w16 = data["weekly_counts"][-16:]
    max16 = max(w16) if w16 else 1
    max16 = max(max16, 1)
    chart_x0 = 476
    chart_y_bot = 138
    chart_h = 72
    bw = 16
    bgap = 8
    bars = []
    for i, val in enumerate(w16):
        bx = chart_x0 + i * (bw + bgap)
        bh = max(3, round((val / max16) * chart_h)) if val > 0 else 2
        by = chart_y_bot - bh
        is_recent = i >= len(w16) - 2
        is_max = val == max16
        fill = t["cyan"] if is_max else (t["accent"] if is_recent else t["accent_soft"])
        opacity = "1" if (is_recent or is_max or val > 0) else "0.35"
        bars.append(
            f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="3" fill="{fill}" fill-opacity="{opacity}"/>'
        )
        if is_max:
            bars.append(
                f'<text x="{bx + bw / 2:.1f}" y="{by - 5}" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" font-weight="600" fill="{t["cyan"]}">{val}</text>'
            )

    cadence_pct = round((data["active_days"] / max(data["total_days"], 1)) * 100)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="268" viewBox="0 0 880 268" role="img" aria-label="Ayash13 Stack and Activity Telemetry">
  <!-- Left Card: Active Stack -->
  <rect x="0.5" y="0.5" width="431" height="267" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>
  <text x="28" y="34" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="700" letter-spacing="0.6" fill="{t["text"]}">STACK (PUB + PRIV) · 2025–2026</text>
  <text x="404" y="34" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" fill="{t["muted"]}">{total_lang_repos} code repos</text>

  <g>{''.join(segments)}</g>
  <g>{''.join(lang_rows)}</g>

  <line x1="28" y1="234" x2="404" y2="234" stroke="{t["border"]}"/>
  <text x="28" y="252" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["dim"]}">Public + private repo totals (private names omitted)</text>

  <!-- Right Card: Output & Ledger -->
  <rect x="448.5" y="0.5" width="431" height="267" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>
  <text x="476" y="34" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="700" letter-spacing="0.6" fill="{t["text"]}">OUTPUT (PUB + PRIV) · 16W</text>
  <text x="852" y="34" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" fill="{t["muted"]}">peak {max16}/wk</text>

  <line x1="476" y1="138" x2="852" y2="138" stroke="{t["border"]}"/>
  <g>{''.join(bars)}</g>

  <!-- 2x2 Ledger -->
  <g transform="translate(476, 156)">
    <rect x="0" y="0" width="182" height="42" rx="7" fill="{t["card"]}" stroke="{t["border"]}"/>
    <text x="12" y="16" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" fill="{t["dim"]}">CONTRIBUTIONS (12M)</text>
    <text x="12" y="33" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" font-weight="700" fill="{t["text"]}">{data["total_contributions"]:,}</text>
    <text x="170" y="33" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["muted"]}">{data["public_contributions"]}p / {data["private_contributions"]:,}pr</text>

    <rect x="194" y="0" width="182" height="42" rx="7" fill="{t["card"]}" stroke="{t["border"]}"/>
    <text x="206" y="16" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" fill="{t["dim"]}">OWNED REPOSITORIES</text>
    <text x="206" y="33" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" font-weight="700" fill="{t["text"]}">{data["total_repos"]}</text>
    <text x="364" y="33" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["muted"]}">{data["public_repos"]}p / {data["private_repos"]}pr</text>

    <rect x="0" y="50" width="182" height="42" rx="7" fill="{t["card"]}" stroke="{t["border"]}"/>
    <text x="12" y="66" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" fill="{t["dim"]}">ACTIVE CADENCE</text>
    <text x="12" y="83" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" font-weight="700" fill="{t["text"]}">{data["active_days"]} days</text>
    <text x="170" y="83" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["accent"]}">{cadence_pct}% of yr</text>

    <rect x="194" y="50" width="182" height="42" rx="7" fill="{t["card"]}" stroke="{t["border"]}"/>
    <text x="206" y="66" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" fill="{t["dim"]}">SIGNAL</text>
    <text x="206" y="83" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" font-weight="700" fill="{t["text"]}">{data["followers"]} followers</text>
    <text x="364" y="83" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["muted"]}">{data["total_stars"]} stars</text>
  </g>
</svg>
'''


def replace_block(text: str, tag: str, replacement: str) -> str:
    pattern = re.compile(
        rf"(<!-- {tag}:START -->).*?(<!-- {tag}:END -->)",
        re.DOTALL,
    )
    if not pattern.search(text):
        return text
    return pattern.sub(rf"\1\n{replacement}\n\2", text, count=1)


def clean_markdown(text: str) -> str:
    # Strip markdown links, inline code, emphasis, blockquotes, and HTML tags
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[`*_~]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_readme_summary(readme_text: str) -> str:
    if not readme_text:
        return ""
    in_code = False
    para: list[str] = []
    for raw_line in readme_text.splitlines():
        line = raw_line.strip()
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if not line:
            if para:
                joined = clean_markdown(" ".join(para))
                if len(joined) >= 12:
                    return joined
                para = []
            continue
        if (
            line.startswith("#")
            or line.startswith("---")
            or line.startswith("===")
            or line.startswith("|")
            or line.startswith("<")
            or line.startswith("[![")
        ):
            if para:
                joined = clean_markdown(" ".join(para))
                if len(joined) >= 12:
                    return joined
                para = []
            continue
        if line.startswith(">"):
            line = line.lstrip(">").strip()
            if not line:
                continue
        if line.startswith(("- ", "* ")):
            if para:
                joined = clean_markdown(" ".join(para))
                if len(joined) >= 12:
                    return joined
                para = []
            continue
        para.append(line)
    if para:
        return clean_markdown(" ".join(para))
    return ""


def wrap_two_lines(text: str, width: int = 54) -> tuple[str, str]:
    words = text.split()
    if not words:
        return ("", "")
    line1: list[str] = []
    line2: list[str] = []
    cur = 0
    on_second = False
    truncated = False
    for w in words:
        need = len(w) + (1 if (line2 if on_second else line1) else 0)
        if not on_second:
            if cur + need <= width or not line1:
                line1.append(w)
                cur += need
            else:
                on_second = True
                line2.append(w)
                cur = len(w)
        else:
            if cur + need <= width - 3:
                line2.append(w)
                cur += need
            else:
                truncated = True
                break
    if truncated:
        while len(line2) > 1 and line2[-1].lower().strip(".,—-") in {
            "a", "an", "the", "or", "and", "of", "to", "in", "for", "with", "via", "—"
        }:
            line2.pop()
    l1 = " ".join(line1)
    l2 = (" ".join(line2) + ("..." if truncated else "")).strip()
    if len(l1) > width:
        l1 = l1[: width - 3].rstrip() + "..."
    return (l1, l2)


def build_pinned_card_svg(repo: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    name = repo["name"]
    lang = repo["lang"]
    # Keep high-contrast JS gold on light mode; otherwise use GitHub's live language color
    if lang == "JavaScript":
        color = LANG_COLORS["JavaScript"]
    else:
        color = repo.get("lang_color") or LANG_COLORS.get(lang, LANG_COLORS["Other"])

    raw_summary = repo.get("desc") or extract_readme_summary(repo.get("readme_text", "")) or "Public repository"
    line1, line2 = wrap_two_lines(raw_summary, width=54)

    topics = repo.get("topics") or []
    parts = [lang]
    for tp in topics[:2]:
        candidate = " · ".join(parts + [tp])
        if len(candidate) <= 36:
            parts.append(tp)
    footer_left = " · ".join(parts)

    stars = repo.get("stars", 0)
    forks = repo.get("forks", 0)
    star_color = "#e3b341" if theme_name == "dark" else "#9a6700"
    metrics = []
    if stars > 0:
        metrics.append(f'<tspan fill="{star_color}" font-weight="600">★ {stars}</tspan>')
    if forks > 0:
        metrics.append(f'<tspan fill="{t["muted"]}">⑂ {forks}</tspan>')
    metrics.append(f'<tspan fill="{t["dim"]}">↗</tspan>')
    right_top = "  ".join(metrics)

    desc_svg = f'<text x="22" y="58" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" font-size="12" fill="{t["muted"]}">{escape(line1)}</text>'
    if line2:
        desc_svg += f'\n  <text x="22" y="75" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" font-size="12" fill="{t["muted"]}">{escape(line2)}</text>'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="434" height="122" viewBox="0 0 434 122" role="img" aria-label="{escape(name)}">
  <rect x="0.5" y="0.5" width="433" height="121" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>
  <rect x="0.5" y="18" width="3" height="22" rx="1.5" fill="{color}"/>

  <circle cx="22" cy="29" r="4.5" fill="{color}"/>
  <text x="34" y="33.5" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="14" font-weight="700" fill="{t["text"]}">{escape(name)}</text>
  <text x="412" y="33" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11">{right_top}</text>

  {desc_svg}

  <line x1="22" y1="90" x2="412" y2="90" stroke="{t["border"]}" stroke-opacity="0.7"/>
  <text x="22" y="107" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" fill="{t["dim"]}">{escape(footer_left)}</text>
  <text x="412" y="107" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" fill="{t["dim"]}">{escape(repo["pushed"])}</text>
</svg>
'''


def render_pinned_cards(data: dict) -> str:
    # Preserve exact live order from GitHub profile's pinnedItems
    repos = data.get("pinned_repos", [])
    lines = ['<p align="center">']
    for idx, r in enumerate(repos, start=1):
        slug = re.sub(r"[^a-zA-Z0-9_-]", "-", r["name"]).lower()
        dark_path = f"./assets/pin-{slug}-dark.svg"
        light_path = f"./assets/pin-{slug}-light.svg"
        card = (
            f'  <a href="{r["url"]}">'
            f'<picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="{dark_path}" />'
            f'<source media="(prefers-color-scheme: light)" srcset="{light_path}" />'
            f'<img alt="{r["name"]}" src="{dark_path}" width="49%" />'
            f"</picture></a>"
        )
        lines.append(card)
        if idx % 2 == 0 and idx < len(repos):
            lines.append("  <br />")
    lines.append("</p>")
    return "\n".join(lines)


def build_craft_svg(data: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    bull = t["accent"]
    bear = "#f85149" if theme_name == "dark" else "#cf222e"

    # Left card: 26W Commit OHLC Candlestick Chart derived from real 7-day weeks
    weeks26 = data["weeks"][-26:]
    candles = []
    all_highs = []
    means = []
    for w in weeks26:
        days = [d["contributionCount"] for d in w["contributionDays"]]
        if not days:
            days = [0]
        hi = max(days)
        lo = min(days)
        mid = max(1, len(days) // 2)
        op = sum(days[:mid]) / mid
        cl = sum(days[mid:]) / max(1, len(days) - mid)
        avg = sum(days) / len(days)
        candles.append((op, hi, lo, cl, sum(days)))
        all_highs.append(hi)
        means.append(avg)

    max_y = max(max(all_highs), 1)
    cx0, cw = 26.0, 444.0
    cy_top, cy_bot = 58.0, 192.0
    span_y = cy_bot - cy_top

    def y_pos(val: float) -> float:
        return cy_bot - (val / max_y) * span_y

    # Subtle horizontal reference grid
    grid_lines = []
    for frac in (0.0, 0.5, 1.0):
        gy = cy_bot - frac * span_y
        gval = round(frac * max_y)
        grid_lines.append(
            f'<line x1="24" y1="{gy:.1f}" x2="474" y2="{gy:.1f}" stroke="{t["border"]}" stroke-dasharray="2 3" stroke-opacity="0.7"/>'
            f'<text x="500" y="{gy + 3:.1f}" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" fill="{t["dim"]}">{gval}</text>'
        )

    step_x = cw / max(len(candles), 1)
    body_w = max(7.0, step_x * 0.54)
    candle_svg = []
    for i, (op, hi, lo, cl, _) in enumerate(candles):
        mx = cx0 + (i + 0.5) * step_x
        y_hi = y_pos(hi)
        y_lo = y_pos(lo)
        y_op = y_pos(op)
        y_cl = y_pos(cl)
        is_bull = cl >= op
        col = bull if is_bull else bear
        top_b = min(y_op, y_cl)
        bot_b = max(y_op, y_cl)
        bh = max(2.2, bot_b - top_b)
        candle_svg.append(
            f'<line x1="{mx:.1f}" y1="{y_hi:.1f}" x2="{mx:.1f}" y2="{y_lo:.1f}" stroke="{col}" stroke-width="1.3" stroke-opacity="0.85"/>'
            f'<rect x="{mx - body_w / 2:.1f}" y="{top_b:.1f}" width="{body_w:.1f}" height="{bh:.1f}" rx="1.5" fill="{col}"/>'
        )

    # MA(6) overlay of weekly daily-mean
    ma_pts = []
    for i in range(len(means)):
        win = means[max(0, i - 5) : i + 1]
        ma_val = sum(win) / len(win)
        mx = cx0 + (i + 0.5) * step_x
        ma_pts.append((mx, y_pos(ma_val)))
    ma_d = " ".join(
        f"{'M' if i == 0 else 'L'} {px:.1f} {py:.1f}" for i, (px, py) in enumerate(ma_pts)
    )

    sum_26w = sum(c[4] for c in candles)
    avg_day = round(sum_26w / max(sum(len(w["contributionDays"]) for w in weeks26), 1), 1)
    peak_26w = max(all_highs)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="244" viewBox="0 0 880 244" role="img" aria-label="Ayash13 Commit OHLC and System Topology">
  <!-- Left Card: 26W Commit OHLC -->
  <rect x="0.5" y="0.5" width="523" height="243" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>
  <text x="24" y="32" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="700" letter-spacing="0.6" fill="{t["text"]}">COMMIT OHLC · 26W</text>
  <text x="500" y="32" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" fill="{t["muted"]}">HIGH {peak_26w}/D · AVG {avg_day}/D</text>

  <g>{''.join(grid_lines)}</g>
  <g>{''.join(candle_svg)}</g>
  <path d="{ma_d}" fill="none" stroke="{t["cyan"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" stroke-opacity="0.9"/>
  <circle cx="{ma_pts[-1][0]:.1f}" cy="{ma_pts[-1][1]:.1f}" r="2.8" fill="{t["cyan"]}"/>

  <line x1="24" y1="208" x2="500" y2="208" stroke="{t["border"]}"/>
  <text x="24" y="226" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["dim"]}">Early/late-week momentum · MA(6) line</text>
  <text x="500" y="226" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["muted"]}">26w total: {sum_26w:,}</text>

  <!-- Right Card: Animated Go Microservice Topology -->
  <rect x="538.5" y="0.5" width="341" height="243" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>
  <text x="562" y="32" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="700" letter-spacing="0.6" fill="{t["text"]}">RUNTIME TOPOLOGY</text>
  <text x="856" y="32" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" fill="{t["cyan"]}">GO · BANKING</text>

  <!-- Bus paths -->
  <path id="route-auth" d="M 709 88 L 709 101 L 628 101 L 628 164" fill="none" stroke="{t["border"]}" stroke-width="1.4"/>
  <path id="route-core" d="M 709 88 L 709 101 L 790 101 L 790 164" fill="none" stroke="{t["border"]}" stroke-width="1.4"/>
  <path id="route-cross" d="M 694 129 L 724 129" fill="none" stroke="{t["border"]}" stroke-width="1.4" stroke-dasharray="3 2"/>

  <!-- Nodes -->
  <rect x="639" y="56" width="140" height="32" rx="7" fill="{t["card"]}" stroke="{t["border"]}"/>
  <circle cx="653" cy="72" r="3" fill="{t["accent"]}"/>
  <text x="663" y="76" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="600" fill="{t["text"]}">API Gateway</text>

  <rect x="562" y="113" width="132" height="32" rx="7" fill="{t["card"]}" stroke="{t["border"]}"/>
  <circle cx="576" cy="129" r="3" fill="{t["cyan"]}"/>
  <text x="586" y="133" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="600" fill="{t["text"]}">Go Auth / RBAC</text>

  <rect x="724" y="113" width="132" height="32" rx="7" fill="{t["card"]}" stroke="{t["border"]}"/>
  <circle cx="738" cy="129" r="3" fill="{t["cyan"]}"/>
  <text x="748" y="133" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="600" fill="{t["text"]}">Core Ledger</text>

  <rect x="562" y="164" width="132" height="30" rx="7" fill="{t["card"]}" stroke="{t["border"]}"/>
  <text x="628" y="183" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" fill="{t["muted"]}">Event Bus</text>

  <rect x="724" y="164" width="132" height="30" rx="7" fill="{t["card"]}" stroke="{t["border"]}"/>
  <text x="790" y="183" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" fill="{t["muted"]}">Async Workers</text>

  <!-- Animated request packets -->
  <circle r="2.8" fill="{t["accent"]}">
    <animateMotion dur="2.6s" repeatCount="indefinite">
      <mpath href="#route-auth"/>
    </animateMotion>
  </circle>
  <circle r="2.8" fill="{t["cyan"]}">
    <animateMotion dur="3.0s" begin="0.9s" repeatCount="indefinite">
      <mpath href="#route-core"/>
    </animateMotion>
  </circle>

  <line x1="562" y1="208" x2="856" y2="208" stroke="{t["border"]}"/>
  <text x="562" y="226" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["dim"]}">fail-closed · event-driven</text>
  <circle cx="803" cy="222" r="2.8" fill="{t["accent"]}">
    <animate attributeName="opacity" values="1;0.3;1" dur="2.2s" repeatCount="indefinite"/>
  </circle>
  <text x="856" y="226" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="{t["accent"]}">nominal</text>
</svg>
'''


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    data = fetch_telemetry()
    pinned = data.get("pinned_repos", [])

    for stale in ASSETS_DIR.glob("pin-*.svg"):
        stale.unlink()

    for theme in ("dark", "light"):
        (ASSETS_DIR / f"banner-{theme}.svg").write_text(
            build_banner_svg(data, theme), encoding="utf-8"
        )
        (ASSETS_DIR / f"telemetry-{theme}.svg").write_text(
            build_telemetry_svg(data, theme), encoding="utf-8"
        )
        (ASSETS_DIR / f"craft-{theme}.svg").write_text(
            build_craft_svg(data, theme), encoding="utf-8"
        )
        for r in pinned:
            slug = re.sub(r"[^a-zA-Z0-9_-]", "-", r["name"]).lower()
            (ASSETS_DIR / f"pin-{slug}-{theme}.svg").write_text(
                build_pinned_card_svg(r, theme), encoding="utf-8"
            )

    if README_PATH.exists():
        readme = README_PATH.read_text(encoding="utf-8")
        readme = replace_block(readme, "PINNED_CARDS", render_pinned_cards(data))
        readme = replace_block(
            readme,
            "UPDATED_AT",
            f"<sub>Telemetry synced `{data['generated_at']}`</sub>",
        )
        README_PATH.write_text(readme, encoding="utf-8")

    print("Generated SVGs and updated README markers successfully.")


if __name__ == "__main__":
    main()
