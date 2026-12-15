#!/usr/bin/env python3
"""Dynamic Cyberpunk GitHub Profile SVG Generator for MOHDYASIR-315.

Zero external dependencies (Python 3 standard library only).
Fetches live GitHub profile stats, public repositories, language breakdown,
contribution streak, and recent activity heatmap via GitHub GraphQL API
(using GITHUB_TOKEN in GitHub Actions) and renders animated cyberpunk SVGs.
"""

from __future__ import annotations

import base64
import datetime as dt
import html
import json
import math
import os
from pathlib import Path
import re
import sys
import textwrap
import urllib.error
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "MOHDYASIR-315")
ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
README_PATH = ROOT_DIR / "README.md"

# ---------------------------------------------------------------------------
# Color Palette (Obsidian & Neon Crimson Cyberpunk HUD)
# ---------------------------------------------------------------------------
BG_DARK = "#08070b"
PANEL_BG = "#0d0b11"
PANEL_BG_ALT = "#110d14"
CRIMSON = "#ff2a3c"
CRIMSON_BRIGHT = "#ff4d5a"
CRIMSON_DIM = "#8f1422"
CRIMSON_LINE = "#4a0f18"
TEXT_WHITE = "#f3f4f6"
TEXT_MUTED = "#a3a0ad"
CYAN_ACCENT = "#38bdf8"
GREEN_ONLINE = "#22c55e"
GOLD_STAR = "#f59e0b"

LANG_COLORS = {
    "Python": "#3b82f6",
    "HTML": "#f97316",
    "CSS": "#8b5cf6",
    "JavaScript": "#eab308",
    "TypeScript": "#06b6d4",
    "C++": "#ec4899",
    "C": "#64748b",
    "Java": "#ef4444",
    "Shell": "#22c55e",
    "Jupyter Notebook": "#f59e0b",
    "Other": "#6b7280",
}

# ---------------------------------------------------------------------------
# Preserved Real Profile Content (from MOHDYASIR-315/README.md)
# ---------------------------------------------------------------------------
ABOUT_PARAGRAPH = (
    "I'm a Computer Science and Engineering student focused on practical "
    "software development. My current focus is Python programming, backend "
    "technologies, and problem solving. I learn by building projects, "
    "debugging, and improving with every iteration."
)

ABOUT_BULLETS = [
    ("cap", "B.Tech in Computer Science & Engineering"),
    ("python", "Focusing on Python development"),
    ("code", "Building with HTML5 and CSS3"),
    ("flask", "Exploring backend development with Flask"),
    ("rocket", "Planning to learn FastAPI and modern Python tools"),
    ("brain", "Strengthening programming and problem-solving fundamentals"),
]

LEARNING_PROTOCOL = [
    (True, "Python fundamentals and project development"),
    (True, "Git / GitHub / Linux"),
    (False, "FastAPI & Django"),
    (False, "Flask and backend fundamentals"),
    (False, "HTML5 / CSS3 / Vue"),
    (False, "Software dev & data analysis fundamentals"),
    (False, "Testing, debugging & larger documented projects"),
]

CONNECT_TEXT = (
    "Interested in connecting with fellow developers, students, "
    "and people building interesting software."
)

# Real baseline seed data from https://github.com/MOHDYASIR-315
SEED_DATA = {
    "username": "MOHDYASIR-315",
    "followers": 1,
    "total_repos": 4,
    "total_stars": 0,
    "total_commits": 35,
    "current_streak": 4,
    "longest_streak": 12,
    "repos": [
        {
            "name": "Cli_Weather_App",
            "language": "Python",
            "description": (
                "A command-line weather application built with Python that "
                "fetches current weather information for a city using the "
                "Open-Meteo API."
            ),
            "url": "https://github.com/MOHDYASIR-315/Cli_Weather_App",
        },
        {
            "name": "Number-Guessing-Game",
            "language": "Python",
            "description": (
                'I build a mini project on my weekend just for fun and testing '
                'my concept clarity.. "A number guessing game".'
            ),
            "url": "https://github.com/MOHDYASIR-315/Number-Guessing-Game",
        },
        {
            "name": "mini-expense-tracker",
            "language": "Python",
            "description": (
                "A Python CLI expense tracker for recording expenses, "
                "calculating total spending, and generating category-wise "
                "summaries."
            ),
            "url": "https://github.com/MOHDYASIR-315/mini-expense-tracker",
        },
    ],
    "languages": [
        ("Python", 100.0),
    ],
    # 16 cols x 4 rows recent contribution intensities (0..4)
    "heatmap": [
        [0, 1, 0, 2, 1, 0, 3, 2, 1, 0, 2, 3, 1, 2, 4, 3],
        [1, 0, 2, 1, 0, 2, 1, 3, 2, 1, 0, 2, 3, 1, 2, 4],
        [0, 2, 1, 0, 3, 1, 2, 0, 1, 3, 2, 1, 4, 2, 3, 2],
        [1, 1, 0, 2, 1, 0, 1, 2, 0, 1, 3, 2, 1, 3, 2, 4],
    ],
}


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def chamfer_path(x: float, y: float, w: float, h: float, c: float = 14) -> str:
    """Returns an SVG path for an octagonally chamfered cyberpunk panel."""
    return (
        f"M {x + c},{y} L {x + w - c},{y} L {x + w},{y + c} "
        f"L {x + w},{y + h - c} L {x + w - c},{y + h} L {x + c},{y + h} "
        f"L {x},{y + h - c} L {x},{y + c} Z"
    )


def corner_brackets(x: float, y: float, w: float, h: float, c: float = 14, arm: float = 18) -> str:
    """Glowing crimson corner accent ticks."""
    return f"""
    <path d="M {x},{y + c + arm} L {x},{y + c} L {x + c},{y} L {x + c + arm},{y}"
          fill="none" stroke="{CRIMSON}" stroke-width="2.2" stroke-linecap="square"/>
    <path d="M {x + w - c - arm},{y} L {x + w - c},{y} L {x + w},{y + c} L {x + w},{y + c + arm}"
          fill="none" stroke="{CRIMSON}" stroke-width="2.2" stroke-linecap="square"/>
    <path d="M {x},{y + h - c - arm} L {x},{y + h - c} L {x + c},{y + h} L {x + c + arm},{y + h}"
          fill="none" stroke="{CRIMSON}" stroke-width="2.2" stroke-linecap="square"/>
    <path d="M {x + w - c - arm},{y + h} L {x + w - c},{y + h} L {x + w},{y + h - c} L {x + w},{y + h - c - arm}"
          fill="none" stroke="{CRIMSON}" stroke-width="2.2" stroke-linecap="square"/>
    """


def common_defs() -> str:
    return f"""
    <defs>
      <filter id="redGlow" x="-20%" y="-20%" width="140%" height="140%">
        <feGaussianBlur stdDeviation="2.5" result="blur"/>
        <feMerge>
          <feMergeNode in="blur"/>
          <feMergeNode in="SourceGraphic"/>
        </feMerge>
      </filter>
      <pattern id="scanlines" width="4" height="4" patternUnits="userSpaceOnUse">
        <rect width="4" height="1" fill="#ff2a3c" fill-opacity="0.035"/>
      </pattern>
      <linearGradient id="panelGrad" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="#120c14"/>
        <stop offset="50%" stop-color="#0a090e"/>
        <stop offset="100%" stop-color="#14090e"/>
      </linearGradient>
    </defs>
    """


# ---------------------------------------------------------------------------
# GitHub GraphQL Live Data Fetcher
# ---------------------------------------------------------------------------
def fetch_github_data(username: str, token: str) -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
        followers { totalCount }
        repositories(
          first: 100,
          ownerAffiliations: OWNER,
          privacy: PUBLIC,
          orderBy: {field: PUSHED_AT, direction: DESC}
        ) {
          totalCount
          nodes {
            name
            url
            description
            isFork
            stargazerCount
            primaryLanguage { name }
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name }
              }
            }
          }
        }
        contributionsCollection {
          totalCommitContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "MOHDYASIR-315-Profile-Generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = json.loads(resp.read().decode("utf-8"))

    if "errors" in raw:
        raise RuntimeError(f"GraphQL errors: {raw['errors']}")

    user = raw["data"]["user"]
    repos_nodes = user["repositories"]["nodes"]
    total_repos = user["repositories"]["totalCount"]
    followers = user["followers"]["totalCount"]
    total_stars = sum(r.get("stargazerCount", 0) for r in repos_nodes)

    # Filter project archive repos (exclude profile repo itself and forks if non-empty)
    archive_repos = []
    lang_bytes: dict[str, int] = {}
    for r in repos_nodes:
        if r.get("isFork"):
            continue
        for edge in r.get("languages", {}).get("edges", []):
            lname = edge["node"]["name"]
            lang_bytes[lname] = lang_bytes.get(lname, 0) + edge["size"]
        if r["name"].lower() == username.lower():
            continue
        archive_repos.append(
            {
                "name": r["name"],
                "language": (r.get("primaryLanguage") or {}).get("name") or "Code",
                "description": r.get("description") or "Project under active development.",
                "url": r["url"],
            }
        )

    # Top languages percentage
    total_bytes = sum(lang_bytes.values())
    if total_bytes > 0:
        sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)
        top = sorted_langs[:3]
        rest = sum(v for _, v in sorted_langs[3:])
        languages = [(k, round(v * 100.0 / total_bytes, 1)) for k, v in top]
        if rest > 0:
            languages.append(("Other", round(rest * 100.0 / total_bytes, 1)))
    else:
        languages = [("Python", 100.0)]

    # Contributions & streaks
    cc = user["contributionsCollection"]
    total_commits = (
        cc.get("totalCommitContributions", 0)
        + cc.get("restrictedContributionsCount", 0)
    )
    weeks = cc["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]

    # Calculate longest and current streak
    longest = 0
    run = 0
    for d in days:
        if d["contributionCount"] > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0

    current = 0
    for idx in range(len(days) - 1, -1, -1):
        cnt = days[idx]["contributionCount"]
        if cnt > 0:
            current += 1
        elif idx == len(days) - 1:
            # Today may not have a commit yet; allow yesterday to continue streak
            continue
        else:
            break

    # Build 16x4 mini heatmap from last 64 days
    recent = days[-64:] if len(days) >= 64 else ([{"contributionCount": 0}] * (64 - len(days)) + days)
    max_c = max((d["contributionCount"] for d in recent), default=1) or 1
    heatmap = [[0] * 16 for _ in range(4)]
    for i, d in enumerate(recent):
        col = i // 4
        row = i % 4
        c = d["contributionCount"]
        if c == 0:
            lvl = 0
        else:
            lvl = min(4, max(1, math.ceil((c / max_c) * 4)))
        heatmap[row][col] = lvl

    return {
        "username": username,
        "followers": followers,
        "total_repos": total_repos,
        "total_stars": total_stars,
        "total_commits": total_commits,
        "current_streak": current,
        "longest_streak": longest,
        "repos": archive_repos[:5],
        "languages": languages,
        "heatmap": heatmap,
    }


# ---------------------------------------------------------------------------
# SVG Generators
# ---------------------------------------------------------------------------
def build_hero_svg() -> str:
    avatar_path = ASSETS_DIR / "avatar-bg.jpg"
    avatar_b64 = ""
    if avatar_path.exists():
        avatar_b64 = base64.b64encode(avatar_path.read_bytes()).decode("ascii")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="390" viewBox="0 0 1000 390" role="img" aria-label="MOHD YASIR - Python Developer and CSE Student">
  <defs>
    <filter id="glowStrong" x="-25%" y="-25%" width="150%" height="150%">
      <feGaussianBlur stdDeviation="3.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <linearGradient id="avatarFade" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{BG_DARK}" stop-opacity="0"/>
      <stop offset="58%" stop-color="{BG_DARK}" stop-opacity="0.12"/>
      <stop offset="86%" stop-color="{BG_DARK}" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="{BG_DARK}" stop-opacity="1"/>
    </linearGradient>
    <linearGradient id="avatarTopFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{BG_DARK}" stop-opacity="0.72"/>
      <stop offset="22%" stop-color="{BG_DARK}" stop-opacity="0"/>
      <stop offset="82%" stop-color="{BG_DARK}" stop-opacity="0"/>
      <stop offset="100%" stop-color="{BG_DARK}" stop-opacity="0.92"/>
    </linearGradient>
    <pattern id="heroScan" width="4" height="4" patternUnits="userSpaceOnUse">
      <rect width="4" height="1" fill="#ff2a3c" fill-opacity="0.04"/>
    </pattern>
    <clipPath id="heroFrameClip">
      <path d="{chamfer_path(8, 8, 984, 374, 18)}"/>
    </clipPath>
    <clipPath id="nameTypeClip">
      <rect x="445" y="75" width="0" height="82">
        <animate attributeName="width" values="0;455;455;0" keyTimes="0;0.38;0.90;1" dur="7s" repeatCount="indefinite"/>
      </rect>
    </clipPath>
    <style>
      .mono {{ font-family: 'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', monospace; }}
      .display {{ font-family: 'Orbitron', 'Share Tech Mono', 'Segoe UI', 'DejaVu Sans', sans-serif; font-weight: 900; letter-spacing: 5px; }}
      @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
      @keyframes pulseGreen {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
      @keyframes glitchShift {{
        0%, 92%, 100% {{ transform: translate(0px, 0px); opacity: 0; }}
        94% {{ transform: translate(-2px, 1px); opacity: 0.55; }}
        96% {{ transform: translate(2px, -1px); opacity: 0.45; }}
        98% {{ transform: translate(-1px, 0px); opacity: 0.3; }}
      }}
      .cursor-blink {{ animation: blink 1s step-end infinite; }}
      .online-dot {{ animation: pulseGreen 1.8s ease-in-out infinite; }}
      .glitch-ghost {{ animation: glitchShift 4.5s infinite; }}
    </style>
  </defs>

  <!-- Outer Dark Base -->
  <rect width="1000" height="390" fill="{BG_DARK}" rx="6"/>

  <!-- Clipped Hero Canvas -->
  <g clip-path="url(#heroFrameClip)">
    <rect x="8" y="8" width="984" height="374" fill="{BG_DARK}"/>

    <!-- Left Anime Cyberpunk Portrait -->
    <image x="8" y="8" width="445" height="380" preserveAspectRatio="xMidYMin slice"
           href="data:image/jpeg;base64,{avatar_b64}"/>
    <rect x="8" y="8" width="455" height="380" fill="url(#avatarFade)"/>
    <rect x="8" y="8" width="455" height="380" fill="url(#avatarTopFade)"/>

    <!-- Subtle Cyberpunk Grid on Right Half -->
    <g stroke="#ff2a3c" stroke-opacity="0.06" stroke-width="1">
      <line x1="460" y1="60" x2="985" y2="60"/>
      <line x1="460" y1="120" x2="985" y2="120"/>
      <line x1="460" y1="180" x2="985" y2="180"/>
      <line x1="460" y1="240" x2="985" y2="240"/>
      <line x1="460" y1="300" x2="985" y2="300"/>
      <line x1="560" y1="10" x2="560" y2="380"/>
      <line x1="680" y1="10" x2="680" y2="380"/>
      <line x1="800" y1="10" x2="800" y2="380"/>
      <line x1="920" y1="10" x2="920" y2="380"/>
    </g>
    <rect x="8" y="8" width="984" height="374" fill="url(#heroScan)"/>

    <!-- Top-Left Terminal HUD -->
    <text x="28" y="34" class="mono" font-size="13" fill="{TEXT_WHITE}" font-weight="600">
      <tspan fill="{CRIMSON}">mohdyasir@github</tspan><tspan fill="{TEXT_MUTED}">:~$</tspan> whoami
    </text>
    <text x="28" y="56" class="mono" font-size="12" fill="{CRIMSON_BRIGHT}" opacity="0.92">"Dream. Code. Build. Repeat."</text>

    <!-- Top-Right System Status -->
    <text x="970" y="34" text-anchor="end" class="mono" font-size="13" fill="{TEXT_MUTED}">/root/mohdyasir</text>
    <text x="948" y="56" text-anchor="end" class="mono" font-size="13" fill="{CRIMSON_BRIGHT}" font-weight="700">[ Online ]</text>
    <circle cx="962" cy="51" r="4.5" fill="{GREEN_ONLINE}" class="online-dot"/>

    <!-- DYNAMICALLY TYPED MAIN TITLE: MOHD YASIR -->
    <!-- Faint ghost trace so title reads cleanly even during reset -->
    <text x="452" y="138" class="display" font-size="56" fill="#ffffff" fill-opacity="0.09">MOHD YASIR</text>

    <!-- Animated Typewriter Reveal -->
    <g clip-path="url(#nameTypeClip)">
      <!-- Glitch shadow layer -->
      <text x="454" y="138" class="display glitch-ghost" font-size="56" fill="{CRIMSON}" filter="url(#glowStrong)">MOHD YASIR</text>
      <!-- Primary split-color title -->
      <text x="452" y="138" class="display" font-size="56" filter="url(#glowStrong)">
        <tspan fill="{TEXT_WHITE}">MOHD </tspan><tspan fill="{CRIMSON}">YASIR</tspan>
      </text>
    </g>

    <!-- Live Animated Typing Cursor Following MOHD YASIR -->
    <rect x="452" y="90" width="12" height="52" fill="{CRIMSON}" class="cursor-blink">
      <animate attributeName="x" values="452;902;902;452" keyTimes="0;0.38;0.90;1" dur="7s" repeatCount="indefinite"/>
    </rect>

    <!-- Subtitle Bar -->
    <text x="454" y="175" class="mono" font-size="17" font-weight="700" letter-spacing="2">
      <tspan fill="{CRIMSON}">&gt; </tspan><tspan fill="{CRIMSON_BRIGHT}">PYTHON DEVELOPER</tspan><tspan fill="{TEXT_MUTED}">  |  </tspan><tspan fill="{TEXT_WHITE}">CSE STUDENT</tspan>
    </text>

    <!-- Terminal Quote HUD Box -->
    <path d="{chamfer_path(452, 198, 514, 134, 12)}" fill="#0c0910" fill-opacity="0.92" stroke="{CRIMSON_DIM}" stroke-width="1.4"/>
    {corner_brackets(452, 198, 514, 134, 12, 14)}

    <text x="476" y="230" class="mono" font-size="14.5" fill="{TEXT_WHITE}">Building my foundation in Python...</text>
    <text x="476" y="256" class="mono" font-size="14.5" fill="{TEXT_WHITE}">Learning. Building. Improving.</text>
    <text x="476" y="282" class="mono" font-size="14.5" fill="{TEXT_WHITE}">Turning ideas into practical projects.</text>
    <text x="476" y="308" class="mono" font-size="14.5" fill="{TEXT_WHITE}">Exploring software development.</text>
    <rect x="762" y="294" width="9" height="16" fill="{CRIMSON}" class="cursor-blink"/>

    <!-- Bottom Right Hazard Accent Stripes -->
    <g fill="{CRIMSON}" opacity="0.85">
      <polygon points="870,350 880,350 872,366 862,366"/>
      <polygon points="886,350 896,350 888,366 878,366"/>
      <polygon points="902,350 912,350 904,366 894,366"/>
      <polygon points="918,350 928,350 920,366 910,366"/>
      <polygon points="934,350 944,350 936,366 926,366"/>
      <polygon points="950,350 960,350 952,366 942,366"/>
    </g>
    <line x1="452" y1="358" x2="848" y2="358" stroke="{CRIMSON_LINE}" stroke-width="1.2"/>
  </g>

  <!-- Outer Chamfered Frame Border -->
  <path d="{chamfer_path(8, 8, 984, 374, 18)}" fill="none" stroke="{CRIMSON_DIM}" stroke-width="1.6"/>
  {corner_brackets(8, 8, 984, 374, 18, 26)}
</svg>
"""


def build_action_button_svg(kind: str) -> str:
    """Generates a chamfered clickable HUD button SVG (linkedin, email, github)."""
    w, h = 310, 68
    if kind == "linkedin":
        title = "LINKEDIN"
        sub = "Connect →"
        sub_color = CYAN_ACCENT
        icon = """
        <rect x="28" y="16" width="36" height="36" rx="6" fill="#0a66c2"/>
        <text x="46" y="42" text-anchor="middle" font-family="Arial, sans-serif" font-weight="900" font-size="22" fill="#ffffff">in</text>
        """
    elif kind == "email":
        title = "EMAIL"
        sub = "Contact →"
        sub_color = CRIMSON_BRIGHT
        icon = f"""
        <rect x="26" y="18" width="40" height="30" rx="4" fill="{CRIMSON}" fill-opacity="0.18" stroke="{CRIMSON}" stroke-width="2"/>
        <polyline points="28,20 46,35 64,20" fill="none" stroke="{CRIMSON}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
        """
    else:
        title = "GITHUB"
        sub = "Follow →"
        sub_color = TEXT_WHITE
        icon = """
        <circle cx="46" cy="34" r="18" fill="#ffffff" fill-opacity="0.12" stroke="#ffffff" stroke-width="1.8"/>
        <path d="M46 21c-7.2 0-13 5.8-13 13 0 5.7 3.7 10.6 8.9 12.3.6.1.9-.3.9-.6v-2.2c-3.6.8-4.4-1.7-4.4-1.7-.6-1.5-1.4-1.9-1.4-1.9-1.2-.8.1-.8.1-.8 1.3.1 2 1.3 2 1.3 1.1 2 3 1.4 3.7 1.1.1-.8.4-1.4.8-1.7-2.9-.3-5.9-1.4-5.9-6.4 0-1.4.5-2.6 1.3-3.5-.1-.3-.6-1.7.1-3.4 0 0 1.1-.4 3.6 1.3 1-.3 2.1-.4 3.2-.4s2.2.1 3.2.4c2.5-1.7 3.6-1.3 3.6-1.3.7 1.7.2 3.1.1 3.4.8.9 1.3 2.1 1.3 3.5 0 5-3 6.1-5.9 6.4.5.4.9 1.2.9 2.4v3.5c0 .3.2.7.9.6 5.2-1.7 8.9-6.6 8.9-12.3 0-7.2-5.8-13-13-13z" fill="#ffffff"/>
        """

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{title}">
  {common_defs()}
  <rect width="{w}" height="{h}" fill="{BG_DARK}" rx="4"/>
  <path d="{chamfer_path(4, 4, w - 8, h - 8, 12)}" fill="url(#panelGrad)" stroke="{CRIMSON_DIM}" stroke-width="1.5"/>
  {corner_brackets(4, 4, w - 8, h - 8, 12, 12)}
  {icon}
  <text x="84" y="30" font-family="'JetBrains Mono', Consolas, monospace" font-size="14" font-weight="700" fill="{TEXT_WHITE}" letter-spacing="1.5">{title}</text>
  <text x="84" y="51" font-family="'JetBrains Mono', Consolas, monospace" font-size="14.5" font-weight="700" fill="{sub_color}">{sub}</text>
</svg>
"""


def bullet_icon(kind: str, x: float, y: float) -> str:
    if kind == "cap":
        return f"""
        <polygon points="{x+10},{y-5} {x+20},{y} {x+10},{y+5} {x},{y}" fill="{CRIMSON}"/>
        <path d="M{x+4},{y+2} L{x+4},{y+7} Q{x+10},{y+11} {x+16},{y+7} L{x+16},{y+2}" fill="none" stroke="{CRIMSON_BRIGHT}" stroke-width="1.6"/>
        """
    if kind == "python":
        return f"""
        <rect x="{x+2}" y="{y-6}" width="11" height="7" rx="3" fill="#3b82f6"/>
        <rect x="{x+7}" y="{y}" width="11" height="7" rx="3" fill="#facc15"/>
        """
    if kind == "code":
        return f"""
        <text x="{x+10}" y="{y+5}" text-anchor="middle" font-family="monospace" font-size="13" font-weight="800" fill="{CRIMSON}">&lt;/&gt;</text>
        """
    if kind == "flask":
        return f"""
        <path d="M{x+7},{y-7} L{x+13},{y-7} M{x+8},{y-7} L{x+8},{y-1} L{x+3},{y+7} L{x+17},{y+7} L{x+12},{y-1} L{x+12},{y-7}" fill="none" stroke="{CRIMSON_BRIGHT}" stroke-width="1.8" stroke-linejoin="round"/>
        """
    if kind == "rocket":
        return f"""
        <path d="M{x+10},{y-8} C{x+15},{y-3} {x+15},{y+3} {x+10},{y+7} C{x+5},{y+3} {x+5},{y-3} {x+10},{y-8} Z" fill="{CRIMSON}"/>
        <circle cx="{x+10}" cy="{y-1}" r="2" fill="{TEXT_WHITE}"/>
        """
    # brain / gear
    return f"""
    <circle cx="{x+10}" cy="{y}" r="6.5" fill="none" stroke="{CRIMSON}" stroke-width="1.8"/>
    <circle cx="{x+10}" cy="{y}" r="2.2" fill="{CRIMSON_BRIGHT}"/>
    """


def build_about_svg() -> str:
    wrapped = textwrap.wrap(ABOUT_PARAGRAPH, width=50)
    para_lines = "\n".join(
        f'<text x="34" y="{88 + i * 25}" class="mono" font-size="14" fill="{TEXT_WHITE}">{esc(line)}</text>'
        for i, line in enumerate(wrapped)
    )
    bullet_rows = []
    for idx, (icon_kind, label) in enumerate(ABOUT_BULLETS):
        ry = 78 + idx * 29
        bullet_rows.append(
            f"""
            {bullet_icon(icon_kind, 514, ry - 4)}
            <text x="544" y="{ry}" class="mono" font-size="12" fill="{TEXT_WHITE}">{esc(label)}</text>
            """
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="270" viewBox="0 0 1000 270" role="img" aria-label="About Me">
  {common_defs()}
  <style>
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', Consolas, monospace; }}
    .hdr {{ font-family: 'Orbitron', 'JetBrains Mono', Consolas, monospace; font-weight: 800; letter-spacing: 1.5px; }}
  </style>
  <rect width="1000" height="270" fill="{BG_DARK}"/>

  <!-- Section Heading -->
  <text x="16" y="28" class="hdr" font-size="21" fill="{CRIMSON}" filter="url(#redGlow)">&gt; About Me</text>
  <line x1="175" y1="22" x2="986" y2="22" stroke="{CRIMSON_LINE}" stroke-width="1.5"/>

  <!-- Main Chamfered Panel -->
  <path d="{chamfer_path(12, 42, 976, 218, 14)}" fill="url(#panelGrad)" stroke="{CRIMSON_DIM}" stroke-width="1.5"/>
  <path d="{chamfer_path(12, 42, 976, 218, 14)}" fill="url(#scanlines)"/>
  {corner_brackets(12, 42, 976, 218, 14, 18)}

  <!-- Left Column: Real README Bio -->
  {para_lines}
  <text x="34" y="236" class="mono" font-size="12" fill="{CRIMSON_BRIGHT}" opacity="0.85">mohdyasir@github:~$ cat profile.txt</text>

  <!-- Vertical Divider -->
  <line x1="496" y1="62" x2="496" y2="240" stroke="{CRIMSON_LINE}" stroke-width="1.5"/>

  <!-- Right Column: Real README Highlights -->
  {''.join(bullet_rows)}
</svg>
"""


def build_tech_stack_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="202" viewBox="0 0 1000 202" role="img" aria-label="TECH-STACK">
  {common_defs()}
  <defs>
    <linearGradient id="pyBlue" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#387EB8"/>
      <stop offset="100%" stop-color="#366994"/>
    </linearGradient>
    <linearGradient id="pyYellow" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFE052"/>
      <stop offset="100%" stop-color="#FFC331"/>
    </linearGradient>
    <linearGradient id="vscGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#29B6F6"/>
      <stop offset="100%" stop-color="#0277BD"/>
    </linearGradient>
  </defs>
  <style>
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', Consolas, monospace; }}
    .hdr {{ font-family: 'Orbitron', 'JetBrains Mono', Consolas, monospace; font-weight: 800; letter-spacing: 2px; }}
  </style>
  <rect width="1000" height="202" fill="{BG_DARK}"/>

  <!-- Section Header -->
  <text x="16" y="28" class="hdr" font-size="21" fill="{CRIMSON}" filter="url(#redGlow)">&gt; TECH-STACK</text>
  <line x1="215" y1="22" x2="986" y2="22" stroke="{CRIMSON_LINE}" stroke-width="1.5"/>

  <!-- Card 1: Programming (Official Python Vector) -->
  <g>
    <path d="{chamfer_path(12, 44, 198, 146, 12)}" fill="url(#panelGrad)" stroke="{CRIMSON_DIM}" stroke-width="1.4"/>
    {corner_brackets(12, 44, 198, 146, 12, 12)}
    <text x="111" y="70" text-anchor="middle" class="mono" font-size="14" font-weight="700" fill="{TEXT_WHITE}">Programming</text>
    <line x1="28" y1="80" x2="194" y2="80" stroke="{CRIMSON_LINE}" stroke-width="1"/>
    <g transform="translate(86, 93) scale(0.39)">
      <path fill="url(#pyBlue)" d="M63.391 1.988c-4.222.02-8.252.379-11.8 1.007-10.45 1.846-12.346 5.71-12.346 12.837v9.411h24.693v3.137H29.977c-7.176 0-13.46 4.313-15.426 12.521-2.268 9.405-2.368 15.275 0 25.096 1.755 7.311 5.947 12.519 13.124 12.519h8.491V67.234c0-8.151 7.051-15.34 15.426-15.34h24.665c6.866 0 12.346-5.654 12.346-12.548V15.833c0-6.693-5.646-11.72-12.346-12.837-4.244-.706-8.645-1.027-12.866-1.008zM50.037 9.557c2.55 0 4.634 2.117 4.634 4.721 0 2.593-2.083 4.69-4.634 4.69-2.56 0-4.633-2.097-4.633-4.69-.001-2.604 2.073-4.721 4.633-4.721z"/>
      <path fill="url(#pyYellow)" d="M91.682 28.38v10.966c0 8.5-7.208 15.655-15.426 15.655H51.591c-6.756 0-12.346 5.783-12.346 12.549v23.515c0 6.691 5.818 10.628 12.346 12.547 7.816 2.297 15.312 2.713 24.665 0 6.216-1.801 12.346-5.423 12.346-12.547v-9.412H63.938v-3.138h37.012c7.176 0 9.852-5.005 12.348-12.519 2.578-7.735 2.467-15.174 0-25.096-1.774-7.145-5.161-12.521-12.348-12.521h-9.268zM77.809 87.927c2.561 0 4.634 2.097 4.634 4.692 0 2.602-2.074 4.719-4.634 4.719-2.55 0-4.633-2.117-4.633-4.719 0-2.595 2.083-4.692 4.633-4.692z"/>
    </g>
    <text x="111" y="174" text-anchor="middle" class="mono" font-size="13.5" fill="{TEXT_WHITE}">Python</text>
  </g>

  <!-- Card 2: Web Development (Official HTML5 & CSS3 Vectors) -->
  <g>
    <path d="{chamfer_path(224, 44, 240, 146, 12)}" fill="url(#panelGrad)" stroke="{CRIMSON_DIM}" stroke-width="1.4"/>
    {corner_brackets(224, 44, 240, 146, 12, 12)}
    <text x="344" y="70" text-anchor="middle" class="mono" font-size="14" font-weight="700" fill="{TEXT_WHITE}">Web Development</text>
    <line x1="240" y1="80" x2="448" y2="80" stroke="{CRIMSON_LINE}" stroke-width="1"/>
    <!-- Official HTML5 -->
    <g transform="translate(274, 93) scale(0.39)">
      <path fill="#E44D26" d="M19.037 113.876L9.032 1.661h109.936l-10.016 112.198-45.019 12.48z"/>
      <path fill="#F16529" d="M64 116.8l36.378-10.086 8.559-95.878H64z"/>
      <path fill="#EBEBEB" d="M64 52.455H45.788L44.53 38.361H64V24.599H29.489l.33 3.692 3.382 37.927H64zm0 35.743l-.061.017-15.327-4.14-.979-10.975H33.816l1.928 21.609 28.193 7.826.063-.017z"/>
      <path fill="#FFF" d="M63.952 52.455v13.763h16.947l-1.597 17.849-15.35 4.143v14.319l28.215-7.82.207-2.325 3.234-36.233.335-3.696h-3.708zm0-27.856v13.762h33.244l.276-3.092.628-6.978.329-3.692z"/>
    </g>
    <text x="299" y="174" text-anchor="middle" class="mono" font-size="13" fill="{TEXT_WHITE}">HTML5</text>

    <!-- Official CSS3 -->
    <g transform="translate(366, 93) scale(0.39)">
      <path fill="#1572B6" d="M18.814 114.123L8.76 1.352h110.48l-10.064 112.754-45.243 12.543-45.119-12.526z"/>
      <path fill="#33A9DC" d="M64.001 117.062l36.559-10.136 8.601-96.354h-45.16v106.49z"/>
      <path fill="#FFF" d="M64.001 51.429h18.302l1.264-14.163H64.001V23.435h34.682l-.332 3.711-3.4 38.114h-30.95V51.429z"/>
      <path fill="#EBEBEB" d="M64.083 87.349l-.061.018-15.403-4.159-.985-11.031H33.752l1.937 21.717 28.331 7.863.063-.018v-14.39z"/>
      <path fill="#FFF" d="M81.127 64.675l-1.666 18.522-15.426 4.164v14.39l28.354-7.858.208-2.337 2.406-26.881H81.127z"/>
      <path fill="#EBEBEB" d="M64.048 23.435v13.831H30.64l-.277-3.108-.63-7.012-.331-3.711h34.646zm-.047 27.996v13.831H48.792l-.277-3.108-.631-7.012-.33-3.711h16.447z"/>
    </g>
    <text x="391" y="174" text-anchor="middle" class="mono" font-size="13" fill="{TEXT_WHITE}">CSS3</text>
  </g>

  <!-- Card 3: Backend (Official Flask Chili/Horn Vector) -->
  <g>
    <path d="{chamfer_path(478, 44, 178, 146, 12)}" fill="url(#panelGrad)" stroke="{CRIMSON_DIM}" stroke-width="1.4"/>
    {corner_brackets(478, 44, 178, 146, 12, 12)}
    <text x="567" y="70" text-anchor="middle" class="mono" font-size="14" font-weight="700" fill="{TEXT_WHITE}">Backend</text>
    <line x1="494" y1="80" x2="640" y2="80" stroke="{CRIMSON_LINE}" stroke-width="1"/>
    <g transform="translate(541, 93) scale(2.1)">
      <path fill="{TEXT_WHITE}" d="M12.63 2.02c-.26 0-.52.08-.75.23-.24.15-.44.36-.57.6-.13.24-.2.52-.2.8 0 .25.06.5.17.72-.57.33-1.15.69-1.71 1.07-1.69 1.15-3.23 2.53-4.38 4.18-.97 1.38-1.64 2.98-1.88 4.65-.15 1.07-.11 2.18.19 3.22.3 1.04.88 2.01 1.71 2.71.83.71 1.91 1.15 3.01 1.24 1.1.1 2.22-.12 3.23-.56 1.62-.71 2.99-1.88 4.18-3.17 1.35-1.46 2.5-3.11 3.55-4.82.34-.56.67-1.13.99-1.7.15-.27.24-.58.23-.89-.01-.31-.12-.61-.3-.86-.19-.25-.45-.45-.75-.55-.3-.11-.62-.12-.93-.04-.35.09-.66.3-.88.58-.23.29-.44.6-.65.91-.88 1.33-1.81 2.63-2.88 3.81-.74.82-1.56 1.59-2.51 2.16-.57.34-1.22.59-1.89.62-.54.03-1.1-.12-1.52-.46-.43-.34-.7-.86-.78-1.41-.09-.66.04-1.35.29-1.97.45-1.14 1.24-2.12 2.12-2.97 1.05-1.01 2.26-1.86 3.53-2.59.43-.25.87-.48 1.31-.72.24.16.53.24.82.23.3-.01.59-.11.83-.29.24-.18.42-.43.51-.71.09-.29.09-.6 0-.89-.09-.29-.27-.54-.51-.72-.24-.18-.53-.28-.83-.29zm-.02 1.18c.2 0 .39.08.53.22.14.14.22.33.22.53s-.08.39-.22.53c-.14.14-.33.22-.53.22s-.39-.08-.53-.22a.746.746 0 0 1 0-1.06c.14-.14.33-.22.53-.22z"/>
    </g>
    <text x="567" y="174" text-anchor="middle" class="mono" font-size="13.5" fill="{TEXT_WHITE}">Flask</text>
  </g>

  <!-- Card 4: Tools (Official Git, GitHub, VS Code, Linux Vectors) -->
  <g>
    <path d="{chamfer_path(670, 44, 318, 146, 12)}" fill="url(#panelGrad)" stroke="{CRIMSON_DIM}" stroke-width="1.4"/>
    {corner_brackets(670, 44, 318, 146, 12, 12)}
    <text x="829" y="70" text-anchor="middle" class="mono" font-size="14" font-weight="700" fill="{TEXT_WHITE}">Tools</text>
    <line x1="686" y1="80" x2="972" y2="80" stroke="{CRIMSON_LINE}" stroke-width="1"/>

    <!-- Official Git -->
    <g transform="translate(692, 95) scale(0.36)">
      <path fill="#F05032" d="M124.737 58.378L69.621 3.264c-3.172-3.174-8.32-3.174-11.497 0L46.68 14.71l14.518 14.518c3.375-1.139 7.243-.375 9.932 2.314 2.703 2.706 3.461 6.607 2.294 9.993l13.992 13.993c3.385-1.167 7.292-.413 9.994 2.295 3.78 3.777 3.78 9.9 0 13.679a9.673 9.673 0 0 1-13.683 0 9.677 9.677 0 0 1-2.105-10.521L68.574 47.933l-.002 34.341a9.708 9.708 0 0 1 2.559 1.828c3.778 3.777 3.778 9.898 0 13.683-3.779 3.777-9.904 3.777-13.679 0-3.778-3.784-3.778-9.905 0-13.683a9.65 9.65 0 0 1 3.167-2.11V47.333a9.581 9.581 0 0 1-3.167-2.111c-2.862-2.86-3.551-7.06-2.083-10.576L41.056 20.333 3.264 58.123a8.133 8.133 0 0 0 0 11.5l55.117 55.114c3.174 3.174 8.32 3.174 11.499 0l54.858-54.858a8.135 8.135 0 0 0-.001-11.501z"/>
    </g>
    <text x="716" y="174" text-anchor="middle" class="mono" font-size="12.5" fill="{TEXT_WHITE}">Git</text>

    <!-- Official GitHub -->
    <g transform="translate(767, 95) scale(1.92)">
      <path fill="#ffffff" fill-rule="evenodd" clip-rule="evenodd" d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0 0 24 12c0-6.63-5.37-12-12-12z"/>
    </g>
    <text x="790" y="174" text-anchor="middle" class="mono" font-size="12.5" fill="{TEXT_WHITE}">GitHub</text>

    <!-- Official VS Code -->
    <g transform="translate(842, 95) scale(0.36)">
      <path fill="#0065A9" d="M95.7 13.4L122 26.2c3.5 1.7 5.7 5.2 5.7 9.1v57.4c0 3.9-2.2 7.4-5.7 9.1L95.7 114.6c-4.3 2.1-9.4 1.2-12.8-2.2L95.7 96V32L82.9 15.6c3.4-3.4 8.5-4.3 12.8-2.2z"/>
      <path fill="#007ACC" d="M95.7 13.4L11.2 90.2c-2.9 2.6-2.9 7.1 0 9.7l7.9 7.2c2.5 2.3 6.3 2.5 9 .4L95.7 54V13.4z"/>
      <path fill="#1F9CF0" d="M95.7 114.6L11.2 37.8c-2.9-2.6-2.9-7.1 0-9.7l7.9-7.2c2.5-2.3 6.3-2.5 9-.4L95.7 74v40.6z"/>
      <path fill="url(#vscGrad)" d="M95.7 13.4c2.5-1.2 5.4-1.3 7.9-.1L122 22.1c3.5 1.7 5.7 5.2 5.7 9.1v65.6c0 3.9-2.2 7.4-5.7 9.1l-18.4 8.8c-2.5 1.2-5.4 1.1-7.9-.1V13.4z"/>
    </g>
    <text x="866" y="174" text-anchor="middle" class="mono" font-size="12.5" fill="{TEXT_WHITE}">VS Code</text>

    <!-- Official Linux Tux Vector -->
    <g transform="translate(916, 94) scale(1.98)">
      <path fill="#f3f4f6" d="M12.5 1.5c-2.1 0-3.7 1.8-3.7 4.2 0 1 .2 1.9.4 2.7-.9 1.5-2.2 3.4-2.7 5.6-.3 1.4.2 2.9 1.2 3.8-.5.4-1.3.7-1.3 1.4 0 .8 1.2 1.2 2.4 1.2.9 0 1.7-.3 2.2-.7.5.2 1 .3 1.5.3s1-.1 1.5-.3c.5.4 1.3.7 2.2.7 1.2 0 2.4-.4 2.4-1.2 0-.7-.8-1-1.3-1.4 1-.9 1.5-2.4 1.2-3.8-.5-2.2-1.8-4.1-2.7-5.6.2-.8.4-1.7.4-2.7 0-2.4-1.6-4.2-3.7-4.2z"/>
      <path fill="#111827" d="M12.5 1.5c-2.1 0-3.7 1.8-3.7 4.2 0 1 .2 1.9.4 2.7-.9 1.5-2.2 3.4-2.7 5.6-.3 1.4.2 2.9 1.2 3.8.3-.2.7-.4 1-.5-.5-1.1-.6-2.5-.1-3.8.5-1.4 1.5-2.6 2-3.7-.3.1-.7.2-1 .2-.3 0-.5-.1-.7-.2.5 1.3 1.1 2.7 1.1 4.2 0 2.1 1 3.7 2.5 3.7s2.5-1.6 2.5-3.7c0-1.5.6-2.9 1.1-4.2-.2.1-.4.2-.7.2-.3 0-.7-.1-1-.2.5 1.1 1.5 2.3 2 3.7.5 1.3.4 2.7-.1 3.8.3.1.7.3 1 .5 1-.9 1.5-2.4 1.2-3.8-.5-2.2-1.8-4.1-2.7-5.6.2-.8.4-1.7.4-2.7 0-2.4-1.6-4.2-3.7-4.2z"/>
      <ellipse cx="11.2" cy="5.5" rx="0.9" ry="1.2" fill="#ffffff"/>
      <ellipse cx="13.8" cy="5.5" rx="0.9" ry="1.2" fill="#ffffff"/>
      <circle cx="11.4" cy="5.6" r="0.45" fill="#111827"/>
      <circle cx="13.6" cy="5.6" r="0.45" fill="#111827"/>
      <path fill="#f59e0b" d="M10.8 7.3c.8-.5 2.6-.5 3.4 0 .3.2.2.8-.2 1.1-.6.4-1.1.7-1.5.7s-.9-.3-1.5-.7c-.4-.3-.5-.9-.2-1.1z"/>
      <path fill="#f59e0b" d="M7.8 18c-.8.4-1.4.8-1.4 1.3 0 .8 1.2 1.2 2.4 1.2 1.1 0 2-.4 2.2-1 .1-.4-.2-.9-.7-1.2-.8-.4-1.8-.6-2.5-.3zm9.4 0c-.7-.3-1.7-.1-2.5.3-.5.3-.8.8-.7 1.2.2.6 1.1 1 2.2 1 1.2 0 2.4-.4 2.4-1.2 0-.5-.6-.9-1.4-1.3z"/>
    </g>
    <text x="940" y="174" text-anchor="middle" class="mono" font-size="12.5" fill="{TEXT_WHITE}">Linux</text>
  </g>
</svg>
"""


def build_archive_learning_svg(data: dict) -> str:
    repos = data.get("repos", [])[:4]

    # Build dynamic project rows
    row_svg = []
    y_cursor = 148
    for idx, repo in enumerate(repos):
        name = repo["name"]
        lang = repo["language"]
        desc = repo["description"]
        desc_lines = textwrap.wrap(desc, width=38)[:2]
        if len(desc_lines) == 2 and len(desc) > 76:
            desc_lines[1] = desc_lines[1][:35].rstrip() + "..."
        row_h = 46 if len(desc_lines) == 2 else 34
        bg_row = "#130c14" if idx % 2 == 0 else "#0c0a10"
        row_svg.append(
            f'<rect x="24" y="{y_cursor - 18}" width="552" height="{row_h}" fill="{bg_row}" stroke="{CRIMSON_LINE}" stroke-width="0.8"/>'
        )
        row_svg.append(f'<circle cx="38" cy="{y_cursor - 1}" r="4" fill="{CRIMSON}"/>')
        short_name = name if len(name) <= 21 else name[:19] + "…"
        row_svg.append(
            f'<text x="50" y="{y_cursor + 3}" class="mono" font-size="12.5" font-weight="700" fill="{TEXT_WHITE}">{esc(short_name)}</text>'
        )
        row_svg.append(
            f'<text x="214" y="{y_cursor + 3}" class="mono" font-size="12.5" font-weight="600" fill="{CYAN_ACCENT}">{esc(lang)}</text>'
        )
        for li, line in enumerate(desc_lines):
            row_svg.append(
                f'<text x="290" y="{y_cursor + (0 if len(desc_lines)==2 else 3) + li * 16}" class="mono" font-size="11.5" fill="{TEXT_MUTED}">{esc(line)}</text>'
            )
        y_cursor += row_h

    # Build learning protocol rows
    learn_svg = []
    ly = 84
    for active, text in LEARNING_PROTOCOL:
        if active:
            box = f"""
            <rect x="622" y="{ly - 12}" width="15" height="15" rx="2" fill="{CRIMSON}" fill-opacity="0.2" stroke="{CRIMSON}" stroke-width="1.5"/>
            <polyline points="625,{ly-4} 628,{ly-1} 634,{ly-9}" fill="none" stroke="{CRIMSON_BRIGHT}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            """
            tag_color = TEXT_WHITE
        else:
            box = f"""
            <rect x="622" y="{ly - 12}" width="15" height="15" rx="2" fill="none" stroke="{CRIMSON_DIM}" stroke-width="1.4"/>
            <polyline points="627,{ly-8} 631,{ly-4.5} 627,{ly-1}" fill="none" stroke="{CRIMSON_BRIGHT}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
            """
            tag_color = TEXT_MUTED
        learn_svg.append(box)
        learn_svg.append(
            f'<text x="646" y="{ly}" class="mono" font-size="11.2" fill="{tag_color}">{esc(text)}</text>'
        )
        ly += 33

    svg_h = max(335, y_cursor + 24)
    panel_h = svg_h - 54

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{svg_h}" viewBox="0 0 1000 {svg_h}" role="img" aria-label="Live Project Archive and Learning Protocol">
  {common_defs()}
  <style>
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', Consolas, monospace; }}
    .hdr {{ font-family: 'Orbitron', 'JetBrains Mono', Consolas, monospace; font-weight: 800; letter-spacing: 1.5px; }}
  </style>
  <rect width="1000" height="{svg_h}" fill="{BG_DARK}"/>

  <!-- Left Header -->
  <text x="16" y="28" class="hdr" font-size="19" fill="{CRIMSON}" filter="url(#redGlow)">&gt; LIVE_PROJECT_ARCHIVE</text>
  <line x1="315" y1="22" x2="586" y2="22" stroke="{CRIMSON_LINE}" stroke-width="1.4"/>

  <!-- Left Panel -->
  <path d="{chamfer_path(12, 42, 576, panel_h, 14)}" fill="url(#panelGrad)" stroke="{CRIMSON_DIM}" stroke-width="1.5"/>
  {corner_brackets(12, 42, 576, panel_h, 14, 16)}

  <text x="30" y="72" class="mono" font-size="16" font-weight="700" fill="{TEXT_WHITE}">Latest GitHub Projects</text>
  <text x="30" y="94" class="mono" font-size="12" fill="{TEXT_MUTED}">Public repositories synchronized automatically by GitHub Actions.</text>

  <!-- Table Header -->
  <rect x="24" y="106" width="552" height="24" fill="#1b0d14" stroke="{CRIMSON_DIM}" stroke-width="1"/>
  <text x="36" y="122" class="mono" font-size="12" font-weight="700" fill="{CRIMSON_BRIGHT}">PROJECT</text>
  <text x="214" y="122" class="mono" font-size="12" font-weight="700" fill="{CRIMSON_BRIGHT}">LANGUAGE</text>
  <text x="290" y="122" class="mono" font-size="12" font-weight="700" fill="{CRIMSON_BRIGHT}">DESCRIPTION</text>

  {''.join(row_svg)}

  <!-- Right Header -->
  <text x="606" y="28" class="hdr" font-size="18" fill="{CRIMSON}" filter="url(#redGlow)">&gt; 05 // LEARNING_PROTOCOL</text>

  <!-- Right Panel -->
  <path d="{chamfer_path(602, 42, 386, panel_h, 14)}" fill="url(#panelGrad)" stroke="{CRIMSON_DIM}" stroke-width="1.5"/>
  {corner_brackets(602, 42, 386, panel_h, 14, 16)}

  <text x="622" y="62" class="mono" font-size="11" font-weight="700" fill="{CRIMSON_BRIGHT}" letter-spacing="1">[ ACTIVE &amp; NEXT ROADMAP ]</text>
  {''.join(learn_svg)}
</svg>
"""


def build_analytics_svg(data: dict) -> str:
    commits = data.get("total_commits", 0)
    repos_cnt = data.get("total_repos", 0)
    followers = data.get("followers", 0)
    stars = data.get("total_stars", 0)
    streak = data.get("current_streak", 0)
    longest = data.get("longest_streak", 0)
    languages = data.get("languages", [("Python", 100.0)])
    heatmap = data.get("heatmap", [[0] * 16 for _ in range(4)])

    # Donut Chart math (radius 38, circumference ~238.76)
    r = 38.0
    circ = 2 * math.pi * r
    donut_arcs = []
    legend_rows = []
    offset = 0.0
    for idx, (lang, pct) in enumerate(languages[:4]):
        color = LANG_COLORS.get(lang, LANG_COLORS["Other"])
        seg = (pct / 100.0) * circ
        donut_arcs.append(
            f'<circle cx="578" cy="130" r="{r}" fill="none" stroke="{color}" '
            f'stroke-width="15" stroke-dasharray="{seg:.2f} {circ:.2f}" '
            f'stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 578 130)"/>'
        )
        offset += seg
        ly = 104 + idx * 23
        legend_rows.append(
            f'<circle cx="384" cy="{ly - 4}" r="4.5" fill="{color}"/>'
            f'<text x="396" y="{ly}" class="mono" font-size="12.5" fill="{TEXT_WHITE}">{esc(lang)}</text>'
            f'<text x="515" y="{ly}" text-anchor="end" class="mono" font-size="12.5" font-weight="700" fill="{TEXT_MUTED}">{pct:.1f}%</text>'
        )

    # Mini heatmap (16 cols x 4 rows) inside right card
    heat_colors = ["#1b0d12", "#4d0e19", "#8c1424", "#cc1b2e", "#ff2a3c"]
    heat_cells = []
    for row_i, row in enumerate(heatmap[:4]):
        for col_i, lvl in enumerate(row[:16]):
            cx = 678 + col_i * 18.2
            cy = 148 + row_i * 12.5
            fill_c = heat_colors[min(4, max(0, int(lvl)))]
            heat_cells.append(
                f'<rect x="{cx:.1f}" y="{cy:.1f}" width="13.5" height="9" rx="1.5" fill="{fill_c}"/>'
            )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="224" viewBox="0 0 1000 224" role="img" aria-label="GitHub Analytics">
  {common_defs()}
  <style>
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', Consolas, monospace; }}
    .hdr {{ font-family: 'Orbitron', 'JetBrains Mono', Consolas, monospace; font-weight: 800; letter-spacing: 1.5px; }}
  </style>
  <rect width="1000" height="224" fill="{BG_DARK}"/>

  <!-- Section Heading -->
  <text x="16" y="28" class="hdr" font-size="20" fill="{CRIMSON}" filter="url(#redGlow)">&gt; GitHub Analytics</text>
  <line x1="265" y1="22" x2="986" y2="22" stroke="{CRIMSON_LINE}" stroke-width="1.5"/>

  <!-- Card 1: Core GitHub Stats -->
  <g>
    <path d="{chamfer_path(12, 44, 336, 168, 12)}" fill="url(#panelGrad)" stroke="{CRIMSON_DIM}" stroke-width="1.5"/>
    {corner_brackets(12, 44, 336, 168, 12, 14)}
    <!-- Large White GitHub Octocat -->
    <g transform="translate(34, 92) scale(1.65)">
      <path d="M22 8c-7.7 0-14 6.3-14 14 0 6.2 4 11.4 9.6 13.3.7.1 1-.3 1-.7v-2.4c-3.9.8-4.7-1.9-4.7-1.9-.6-1.6-1.6-2-1.6-2-1.3-.9.1-.9.1-.9 1.4.1 2.1 1.4 2.1 1.4 1.2 2.1 3.3 1.5 4.1 1.2.1-.9.5-1.5.9-1.9-3.1-.4-6.4-1.6-6.4-6.9 0-1.5.5-2.8 1.4-3.7-.1-.4-.6-1.8.1-3.7 0 0 1.2-.4 3.9 1.4 1.1-.3 2.3-.5 3.5-.5s2.4.2 3.5.5c2.7-1.8 3.9-1.4 3.9-1.4.7 1.9.3 3.3.1 3.7.9 1 1.4 2.2 1.4 3.7 0 5.3-3.3 6.5-6.4 6.9.5.4 1 1.3 1 2.6v3.8c0 .4.3.8 1 .7C32 33.4 36 28.2 36 22c0-7.7-6.3-14-14-14z" fill="{TEXT_WHITE}"/>
    </g>
    <text x="120" y="92" class="mono" font-size="13" fill="{TEXT_MUTED}">Total Commits</text>
    <text x="326" y="92" text-anchor="end" class="mono" font-size="14" font-weight="800" fill="{TEXT_WHITE}">{commits}</text>

    <text x="120" y="122" class="mono" font-size="13" fill="{TEXT_MUTED}">Total Repositories</text>
    <text x="326" y="122" text-anchor="end" class="mono" font-size="14" font-weight="800" fill="{TEXT_WHITE}">{repos_cnt}</text>

    <text x="120" y="152" class="mono" font-size="13" fill="{TEXT_MUTED}">Followers</text>
    <text x="326" y="152" text-anchor="end" class="mono" font-size="14" font-weight="800" fill="{TEXT_WHITE}">{followers}</text>

    <text x="120" y="182" class="mono" font-size="13" fill="{TEXT_MUTED}">Stars Earned</text>
    <text x="326" y="182" text-anchor="end" class="mono" font-size="14" font-weight="800" fill="{CRIMSON_BRIGHT}">{stars}</text>
  </g>

  <!-- Card 2: Top Languages + Donut Chart -->
  <g>
    <path d="{chamfer_path(362, 44, 284, 168, 12)}" fill="url(#panelGrad)" stroke="{CRIMSON_DIM}" stroke-width="1.5"/>
    {corner_brackets(362, 44, 284, 168, 12, 14)}
    <text x="380" y="72" class="mono" font-size="14.5" font-weight="700" fill="{TEXT_WHITE}">Top Languages</text>
    <circle cx="578" cy="130" r="{r}" fill="none" stroke="#1b1520" stroke-width="15"/>
    {''.join(donut_arcs)}
    {''.join(legend_rows)}
  </g>

  <!-- Card 3: GitHub Streak + Mini Heatmap -->
  <g>
    <path d="{chamfer_path(660, 44, 328, 168, 12)}" fill="url(#panelGrad)" stroke="{CRIMSON_DIM}" stroke-width="1.5"/>
    {corner_brackets(660, 44, 328, 168, 12, 14)}
    <text x="680" y="72" class="mono" font-size="14.5" font-weight="700" fill="{TEXT_WHITE}">GitHub Streak</text>
    <text x="968" y="72" text-anchor="end" class="mono" font-size="11" fill="{TEXT_MUTED}">Best: {longest}d</text>

    <!-- Flame Icon -->
    <g transform="translate(756, 86)">
      <path d="M16 0 C22 10 28 14 28 24 C28 32 22 37 15 37 C8 37 2 31 2 23 C2 16 7 12 9 7 C10 11 12 13 13 13 C12 8 14 3 16 0 Z" fill="{CRIMSON}" filter="url(#redGlow)"/>
      <path d="M15 16 C18 21 21 23 21 28 C21 32 18 34 15 34 C12 34 9 31 9 28 C9 24 12 22 15 16 Z" fill="#fb923c"/>
    </g>
    <text x="802" y="114" class="hdr" font-size="26" fill="{CRIMSON_BRIGHT}" filter="url(#redGlow)">{streak} Days</text>
    <text x="802" y="132" class="mono" font-size="11" fill="{TEXT_MUTED}">CURRENT STREAK</text>

    <!-- Live 16x4 Crimson Mini Heatmap -->
    {''.join(heat_cells)}
  </g>
</svg>
"""


def build_contrib_header_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="40" viewBox="0 0 1000 40" role="img" aria-label="Contribution Graph">
  {common_defs()}
  <style>
    .hdr {{ font-family: 'Orbitron', 'JetBrains Mono', Consolas, monospace; font-weight: 800; letter-spacing: 1.5px; }}
    .mono {{ font-family: 'JetBrains Mono', Consolas, monospace; }}
  </style>
  <rect width="1000" height="40" fill="{BG_DARK}"/>
  <text x="16" y="28" class="hdr" font-size="20" fill="{CRIMSON}" filter="url(#redGlow)">&gt; Contribution Graph</text>
  <line x1="290" y1="22" x2="825" y2="22" stroke="{CRIMSON_LINE}" stroke-width="1.5"/>
  <text x="984" y="26" text-anchor="end" class="mono" font-size="11.5" fill="{TEXT_MUTED}">LIVE SNAKE FEED</text>
</svg>
"""


def build_footer_svg(sync_date: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="160" viewBox="0 0 1000 160" role="img" aria-label="Connect With Me and System Status">
  {common_defs()}
  <style>
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', Consolas, monospace; }}
    .hdr {{ font-family: 'Orbitron', 'JetBrains Mono', Consolas, monospace; font-weight: 800; letter-spacing: 2px; }}
  </style>
  <rect width="1000" height="160" fill="{BG_DARK}"/>

  <!-- Connect Intro Strip -->
  <path d="{chamfer_path(12, 8, 976, 56, 12)}" fill="url(#panelGrad)" stroke="{CRIMSON_DIM}" stroke-width="1.4"/>
  {corner_brackets(12, 8, 976, 56, 12, 12)}
  <text x="34" y="32" class="hdr" font-size="15" fill="{CRIMSON}">&gt; CONNECT WITH ME</text>
  <text x="34" y="52" class="mono" font-size="12.5" fill="{TEXT_MUTED}">{esc(CONNECT_TEXT)}</text>

  <!-- System Status Footer -->
  <path d="{chamfer_path(12, 78, 976, 72, 14)}" fill="#0d080c" stroke="{CRIMSON_DIM}" stroke-width="1.5"/>
  <line x1="26" y1="78" x2="974" y2="78" stroke="{CRIMSON}" stroke-width="1.2" opacity="0.5"/>

  <!-- Left Hazard Stripes -->
  <g fill="{CRIMSON}" opacity="0.85">
    <polygon points="155,96 164,96 172,110 163,110"/>
    <polygon points="170,96 179,96 187,110 178,110"/>
    <polygon points="185,96 194,96 202,110 193,110"/>
    <polygon points="200,96 209,96 217,110 208,110"/>
  </g>
  <!-- Right Hazard Stripes -->
  <g fill="{CRIMSON}" opacity="0.85">
    <polygon points="790,96 799,96 791,110 782,110"/>
    <polygon points="805,96 814,96 806,110 797,110"/>
    <polygon points="820,96 829,96 821,110 812,110"/>
    <polygon points="835,96 844,96 836,110 827,110"/>
  </g>

  <text x="500" y="109" text-anchor="middle" class="hdr" font-size="17">
    <tspan fill="{TEXT_WHITE}">SYSTEM STATUS: </tspan><tspan fill="{CRIMSON}" filter="url(#redGlow)">ALWAYS LEARNING.</tspan>
  </text>
  <text x="500" y="135" text-anchor="middle" class="mono" font-size="13" fill="{TEXT_WHITE}">
    <tspan fill="{GOLD_STAR}">★</tspan>  Thanks for visiting my profile!  <tspan fill="{GOLD_STAR}">★</tspan>
  </text>
  <text x="968" y="140" text-anchor="end" class="mono" font-size="10.5" fill="{TEXT_MUTED}">SYNCED: {esc(sync_date)}</text>
</svg>
"""


def update_readme_repo_links(repos: list[dict]) -> None:
    if not README_PATH.exists():
        return
    content = README_PATH.read_text(encoding="utf-8")
    badges = []
    for r in repos[:5]:
        name = r["name"]
        url = r["url"]
        safe_label = name.replace("-", "--").replace("_", "__")
        badges.append(
            f'<a href="{url}"><img src="https://img.shields.io/badge/%E2%86%97_{safe_label}-0d0b11?style=flat-square&logo=github&logoColor=ff2a3c&labelColor=1a0b10" alt="{name}"/></a>'
        )
    block = "<!-- REPO-LINKS:START -->\n" + "&nbsp;&nbsp;".join(badges) + "\n<!-- REPO-LINKS:END -->"
    updated = re.sub(
        r"<!-- REPO-LINKS:START -->.*?<!-- REPO-LINKS:END -->",
        block,
        content,
        flags=re.DOTALL,
    )
    if updated != content:
        README_PATH.write_text(updated, encoding="utf-8")


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    use_seed = "--seed" in sys.argv or not token

    if use_seed:
        print("Running in seed mode (using verified profile baseline data)...")
        data = SEED_DATA
    else:
        print(f"Fetching live GitHub data for {USERNAME}...")
        try:
            data = fetch_github_data(USERNAME, token)
        except (urllib.error.URLError, RuntimeError, KeyError) as exc:
            print(f"Warning: GitHub API fetch failed ({exc}); falling back to seed data.")
            data = SEED_DATA

    sync_date = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d UTC")

    files = {
        "hero.svg": build_hero_svg(),
        "btn-linkedin.svg": build_action_button_svg("linkedin"),
        "btn-email.svg": build_action_button_svg("email"),
        "btn-github.svg": build_action_button_svg("github"),
        "about.svg": build_about_svg(),
        "tech-stack.svg": build_tech_stack_svg(),
        "archive-learning.svg": build_archive_learning_svg(data),
        "analytics.svg": build_analytics_svg(data),
        "contrib-header.svg": build_contrib_header_svg(),
        "footer.svg": build_footer_svg(sync_date),
    }

    for fname, svg_text in files.items():
        out_path = ASSETS_DIR / fname
        out_path.write_text(svg_text, encoding="utf-8")
        print(f"Generated {out_path} ({len(svg_text)} bytes)")

    update_readme_repo_links(data.get("repos", []))
    print("Done.")


if __name__ == "__main__":
    main()
