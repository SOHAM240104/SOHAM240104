#!/usr/bin/env python3
"""Build self-hosted profile graphics for the output branch (no third-party graph hosts)."""

from __future__ import annotations

import json
import os
import urllib.request
from datetime import UTC, date, datetime
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USER", "SOHAM240104")
OUT = Path(os.environ.get("GRAPHICS_OUT", "dist"))
API = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

BG = "#07080d"
GOLD = "#f5c16c"
CYAN = "#7ee0ff"
MUTED = "#9aa4b2"
TEXT = "#f4f1ea"
FONT = "ui-sans-serif, system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


def api_get(path: str) -> dict:
    req = urllib.request.Request(
        f"{API}{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "soham-profile-graphics",
            **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode())


def graphql(query: str, variables: dict | None = None) -> dict:
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    req = urllib.request.Request(
        f"{API}/graphql",
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "soham-profile-graphics",
            **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.loads(resp.read().decode())
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    return payload["data"]


def parse_days(calendar: dict) -> list[tuple[date, int]]:
    days: list[tuple[date, int]] = []
    for week in calendar["weeks"]:
        for d in week["contributionDays"]:
            days.append((date.fromisoformat(d["date"]), int(d["contributionCount"])))
    return days


def weekly_series(days: list[tuple[date, int]], weeks: int = 26) -> list[int]:
    tail = days[-weeks * 7 :]
    out: list[int] = []
    for i in range(0, len(tail), 7):
        chunk = tail[i : i + 7]
        out.append(sum(c for _, c in chunk))
    return out[-weeks:]


def line_path(values: list[int], x0: int, y0: int, w: int, h: int, pad_top: int = 12) -> str:
    if not values:
        return f"M {x0} {y0}"
    vmax = max(values) or 1
    n = len(values)
    pts: list[tuple[float, float]] = []
    for i, v in enumerate(values):
        x = x0 + (i / max(n - 1, 1)) * w
        y = y0 - pad_top - (v / vmax) * (h - pad_top - 8)
        pts.append((x, y))
    d = f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"
    for x, y in pts[1:]:
        d += f" L {x:.1f} {y:.1f}"
    return d


def area_path(line: str, x0: int, y_base: int, w: int, n: int) -> str:
    x1 = x0 + w
    return f"{line} L {x1:.1f} {y_base:.1f} L {x0:.1f} {y_base:.1f} Z"


def svg_activity(values: list[int], total: int) -> str:
    W, H = 1200, 360
    x0, y0, gw, gh = 64, 300, 1080, 220
    line = line_path(values, x0, y0, gw, gh)
    area = area_path(line, x0, y0, gw, len(values))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Commit activity">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{BG}"/>
      <stop offset="1" stop-color="#0b1220"/>
    </linearGradient>
    <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{GOLD}" stop-opacity="0.45"/>
      <stop offset="1" stop-color="{GOLD}" stop-opacity="0.02"/>
    </linearGradient>
    <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="4" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <clipPath id="plot"><rect x="{x0}" y="{y0 - gh}" width="{gw}" height="{gh}" rx="8"/></clipPath>
    <path id="actLine" d="{line}" pathLength="100"/>
  </defs>
  <rect width="{W}" height="{H}" rx="20" fill="url(#bg)"/>
  <rect width="6" height="{H}" fill="{GOLD}"/>
  <text x="56" y="52" fill="{GOLD}" font-family="{MONO}" font-size="16" letter-spacing="4">COMMIT ACTIVITY</text>
  <text x="56" y="92" fill="{TEXT}" font-family="{FONT}" font-size="28" font-weight="650">Last {len(values)} weeks</text>
  <text x="56" y="124" fill="{MUTED}" font-family="{MONO}" font-size="16">{total} contributions this year · refreshed daily</text>
  <g opacity="0.35">
    {"".join(f'<line x1="{x0}" y1="{y0 - i * (gh // 4)}" x2="{x0 + gw}" y2="{y0 - i * (gh // 4)}" stroke="#ffffff" stroke-opacity="0.12"/>' for i in range(1, 5))}
  </g>
  <g clip-path="url(#plot)">
    <path d="{area}" fill="url(#fill)">
      <animate attributeName="opacity" values="0.35;0.85;0.45" dur="4.2s" repeatCount="indefinite"/>
    </path>
    <use href="#actLine" fill="none" stroke="{GOLD}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"
      pathLength="100" stroke-dasharray="100" stroke-dashoffset="0" filter="url(#glow)">
      <animate attributeName="stroke-dashoffset" from="100" to="0" dur="2.4s" repeatCount="indefinite"/>
    </use>
    <line y1="{y0 - gh}" y2="{y0}" stroke="{CYAN}" stroke-opacity="0.35" stroke-width="1.5">
      <animate attributeName="x1" values="{x0};{x0 + gw};{x0}" dur="7s" repeatCount="indefinite"/>
      <animate attributeName="x2" values="{x0};{x0 + gw};{x0}" dur="7s" repeatCount="indefinite"/>
    </line>
    <circle r="5" fill="#fff6e8" filter="url(#glow)">
      <animateMotion dur="6s" repeatCount="indefinite">
        <mpath xlink:href="#actLine"/>
      </animateMotion>
    </circle>
  </g>
</svg>'''


def svg_stats_strip(total: int, repos: int, followers: int) -> str:
    W, H = 1200, 200
    cards = [
        ("CONTRIBUTIONS", str(total), GOLD),
        ("PUBLIC REPOS", str(repos), CYAN),
        ("FOLLOWERS", str(followers), TEXT),
    ]
    blocks = []
    for i, (label, val, color) in enumerate(cards):
        x = 56 + i * 380
        blocks.append(f'''
  <g>
    <rect x="{x}" y="70" width="340" height="100" rx="16" fill="#0d1117" stroke="#1f2a3a" stroke-width="1">
      <animate attributeName="stroke-opacity" values="0.35;0.95;0.35" dur="{3 + i * 0.4}s" repeatCount="indefinite"/>
    </rect>
    <text x="{x + 20}" y="104" fill="{MUTED}" font-family="{MONO}" font-size="13" letter-spacing="2">{label}</text>
    <text x="{x + 20}" y="148" fill="{color}" font-family="{FONT}" font-size="38" font-weight="700">{val}</text>
  </g>''')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Live GitHub stats">
  <rect width="{W}" height="{H}" rx="20" fill="{BG}"/>
  <text x="56" y="48" fill="{GOLD}" font-family="{MONO}" font-size="16" letter-spacing="4">LIVE SIGNAL</text>
  {"".join(blocks)}
</svg>'''


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    user = api_get(f"/users/{USERNAME}")
    g = graphql(
        """
        query($login: String!) {
          user(login: $login) {
            contributionsCollection {
              contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
            }
          }
        }
        """,
        {"login": USERNAME},
    )
    cal = g["user"]["contributionsCollection"]["contributionCalendar"]
    days = parse_days(cal)
    total = int(cal["totalContributions"])
    series = weekly_series(days, 26)
    generated_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")

    (OUT / "commit-activity.svg").write_text(svg_activity(series, total), encoding="utf-8")
    (OUT / "stats-live.svg").write_text(
        svg_stats_strip(total, int(user["public_repos"]), int(user["followers"])),
        encoding="utf-8",
    )
    (OUT / "generated-at.txt").write_text(generated_at, encoding="utf-8")
    print("wrote graphics to", OUT.resolve(), "at", generated_at)


if __name__ == "__main__":
    main()