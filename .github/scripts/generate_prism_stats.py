#!/usr/bin/env python3
"""Generate Prism Dusk live GitHub stats SVG using only Python stdlib."""
import datetime
import html
import json
import os
import pathlib
import urllib.request

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER") or os.environ.get("GH_USER") or "Krishna-Ghodake"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = pathlib.Path(os.environ.get("OUT_PATH", "assets/prism-stats.svg"))

LANG_COLORS = ["#7DD3FC", "#D8B4FE", "#FFAA8A", "#FDE68A", "#9FA6BE"]


def gh_get(url):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "prism-stats-bot"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_metrics():
    user = gh_get(f"https://api.github.com/users/{USERNAME}")
    repos = gh_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=pushed&type=owner")
    owned = [r for r in repos if not r.get("fork")]

    total_stars = sum(r.get("stargazers_count", 0) for r in owned)
    total_forks = sum(r.get("forks_count", 0) for r in owned)
    public_repos = user.get("public_repos", len(owned))
    followers = user.get("followers", 0)

    lang_bytes = {}
    for r in owned:
        try:
            langs = gh_get(r["languages_url"])
            for k, v in langs.items():
                lang_bytes[k] = lang_bytes.get(k, 0) + v
        except Exception:
            lg = r.get("language")
            if lg:
                lang_bytes[lg] = lang_bytes.get(lg, 0) + max(r.get("size", 1), 1)

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:5]
    top_langs_pct = [(name, round(val * 100.0 / total_bytes, 1)) for name, val in top_langs]

    # Latest pushed repo (skip self-profile repo if another exists)
    recent = [r for r in owned if r.get("name", "").lower() != USERNAME.lower()] or owned
    latest_name = recent[0]["name"] if recent else USERNAME
    pushed_at = recent[0].get("pushed_at", "") if recent else ""
    pushed_label = pushed_at[:10] if pushed_at else "recently"

    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    updated = datetime.datetime.now(ist).strftime("%d %b %Y · %H:%M IST")

    return {
        "repos": public_repos,
        "stars": total_stars,
        "forks": total_forks,
        "followers": followers,
        "top_langs": top_langs_pct,
        "latest_repo": latest_name,
        "latest_date": pushed_label,
        "updated": updated,
    }


def render_svg(m):
    bars_svg = []
    y = 92
    for idx, (lang, pct) in enumerate(m["top_langs"][:4]):
        color = LANG_COLORS[idx % len(LANG_COLORS)]
        fill_w = max(8, int(round(368 * min(pct, 100) / 100.0)))
        bars_svg.append(
            f'<text x="646" y="{y}" class="mono" font-size="11" font-weight="600" fill="#FFFFFF">{html.escape(lang)}</text>'
            f'<text x="1156" y="{y}" text-anchor="end" class="mono" font-size="10.5" fill="{color}">{pct:.1f}%</text>'
            f'<rect x="646" y="{y + 7}" width="510" height="7" rx="3.5" fill="#FFFFFF" fill-opacity="0.09"/>'
            f'<rect x="646" y="{y + 7}" width="{max(12, int(round(510 * min(pct, 100) / 100.0)))}" height="7" rx="3.5" fill="{color}"/>'
        )
        y += 34

    if not bars_svg:
        bars_svg.append('<text x="646" y="120" class="mono" font-size="11" fill="#9FA6BE">Collecting language telemetry...</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 248" width="1200" height="248" fill="none">
  <defs>
    <linearGradient id="psBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#141626"/>
      <stop offset="50%" stop-color="#1B1B30"/>
      <stop offset="100%" stop-color="#24192E"/>
    </linearGradient>
    <linearGradient id="psRim" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#7DD3FC"/>
      <stop offset="33%" stop-color="#D8B4FE"/>
      <stop offset="66%" stop-color="#FFAA8A"/>
      <stop offset="100%" stop-color="#FDE68A"/>
    </linearGradient>
    <pattern id="psDots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="12" cy="12" r="0.85" fill="#FFFFFF" fill-opacity="0.06"/>
    </pattern>
    <clipPath id="psClip"><rect width="1200" height="248" rx="22"/></clipPath>
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
      .tw {{ animation: twk 2.5s ease-in-out infinite; }}
      @keyframes twk {{ 0%,100%{{opacity:1;}} 50%{{opacity:0.32;}} }}
    </style>
  </defs>

  <g clip-path="url(#psClip)">
    <rect width="1200" height="248" fill="url(#psBg)"/>
    <rect width="1200" height="248" fill="url(#psDots)"/>
    <rect x="0" y="0" width="1200" height="3" fill="url(#psRim)"/>

    <!-- Header bar -->
    <circle cx="34" cy="28" r="4" fill="#7DD3FC" class="tw"/>
    <text x="48" y="32" class="mono" font-size="11.5" font-weight="700" letter-spacing="2.2" fill="#FFFFFF">GITHUB TELEMETRY</text>
    <text x="1162" y="32" text-anchor="end" class="mono" font-size="10.2" letter-spacing="1.2" fill="#9FA6BE">AUTO-UPDATED · {html.escape(m["updated"])}</text>
    <rect x="34" y="46" width="1132" height="1" fill="#FFFFFF" fill-opacity="0.09"/>

    <!-- Left 2x2 Metric Tiles -->
    <rect x="36" y="64" width="268" height="72" rx="14" fill="#7DD3FC" fill-opacity="0.09" stroke="#7DD3FC" stroke-opacity="0.38" stroke-width="1"/>
    <text x="56" y="101" class="sans" font-size="28" font-weight="800" fill="#FFFFFF">{m["repos"]}</text>
    <text x="56" y="121" class="mono" font-size="10" font-weight="700" letter-spacing="1.4" fill="#7DD3FC">PUBLIC REPOSITORIES</text>

    <rect x="320" y="64" width="268" height="72" rx="14" fill="#D8B4FE" fill-opacity="0.09" stroke="#D8B4FE" stroke-opacity="0.38" stroke-width="1"/>
    <text x="340" y="101" class="sans" font-size="28" font-weight="800" fill="#FFFFFF">{m["stars"]}</text>
    <text x="340" y="121" class="mono" font-size="10" font-weight="700" letter-spacing="1.4" fill="#D8B4FE">TOTAL STARS EARNED</text>

    <rect x="36" y="148" width="268" height="72" rx="14" fill="#FFAA8A" fill-opacity="0.09" stroke="#FFAA8A" stroke-opacity="0.38" stroke-width="1"/>
    <text x="56" y="185" class="sans" font-size="28" font-weight="800" fill="#FFFFFF">{m["followers"]}</text>
    <text x="56" y="205" class="mono" font-size="10" font-weight="700" letter-spacing="1.4" fill="#FFAA8A">FOLLOWERS</text>

    <rect x="320" y="148" width="268" height="72" rx="14" fill="#FDE68A" fill-opacity="0.08" stroke="#FDE68A" stroke-opacity="0.38" stroke-width="1"/>
    <text x="340" y="177" class="mono" font-size="10" font-weight="700" letter-spacing="1.3" fill="#FDE68A">LATEST PUSHED REPO</text>
    <text x="340" y="198" class="sans" font-size="13.5" font-weight="700" fill="#FFFFFF">{html.escape(m["latest_repo"][:26])}</text>
    <text x="340" y="212" class="mono" font-size="9.5" fill="#DDE2EE">Updated {html.escape(m["latest_date"])}</text>

    <!-- Center divider -->
    <rect x="614" y="64" width="1" height="156" fill="#FFFFFF" fill-opacity="0.10"/>

    <!-- Right: Top Languages -->
    <text x="646" y="72" class="mono" font-size="10.2" font-weight="700" letter-spacing="1.6" fill="#FFAA8A">TOP LANGUAGES (BY CODE VOLUME)</text>
    {"".join(bars_svg)}

    <rect x="0.75" y="0.75" width="1198.5" height="246.5" rx="21.5" stroke="url(#psRim)" stroke-opacity="0.32" stroke-width="1.3"/>
  </g>
</svg>
'''


def main():
    m = fetch_metrics()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(render_svg(m), encoding="utf-8")
    print("Generated", OUT_PATH, "with", m)


if __name__ == "__main__":
    main()
