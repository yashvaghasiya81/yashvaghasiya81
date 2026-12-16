import json
import os
import subprocess
import sys

def fetch_recent_days(login: str, count: int = 35):
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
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
    res = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={query}", "-F", f"login={login}"],
        capture_output=True, text=True, check=True
    )
    data = json.loads(res.stdout)
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    return days[-count:]

def render_svg(login: str, days: list, out_path: str):
    w, h = 860, 230
    pad_l, pad_r, pad_t, pad_b = 48, 32, 54, 38
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b

    counts = [d["contributionCount"] for d in days]
    max_c = max(max(counts), 4)
    n = len(days)

    pts = []
    for i, d in enumerate(days):
        x = pad_l + (i / max(n - 1, 1)) * plot_w
        y = pad_t + plot_h - (d["contributionCount"] / max_c) * plot_h
        pts.append((round(x, 1), round(y, 1), d["date"], d["contributionCount"]))

    line_d = "M " + " L ".join(f"{x},{y}" for x, y, _, _ in pts)
    area_d = f"{line_d} L {pts[-1][0]},{pad_t + plot_h} L {pts[0][0]},{pad_t + plot_h} Z"

    grid_lines = []
    for step in range(4):
        gy = round(pad_t + (step / 3) * plot_h, 1)
        val = round(max_c * (1 - step / 3))
        grid_lines.append(
            f'<line x1="{pad_l}" y1="{gy}" x2="{w - pad_r}" y2="{gy}" stroke="#1e293b" stroke-dasharray="3 3" />'
            f'<text x="{pad_l - 10}" y="{gy + 4}" fill="#64748b" font-size="11" text-anchor="end" font-family="monospace">{val}</text>'
        )

    dots = []
    x_labels = []
    for i, (x, y, date_str, c) in enumerate(pts):
        if c > 0:
            dots.append(f'<circle cx="{x}" cy="{y}" r="3.5" fill="#ffffff" stroke="#00f5d4" stroke-width="2" />')
        if i % 6 == 0 or i == n - 1:
            x_labels.append(
                f'<text x="{x}" y="{h - 14}" fill="#64748b" font-size="10" text-anchor="middle" font-family="monospace">{date_str[5:]}</text>'
            )

    total_35 = sum(counts)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#090d16"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </linearGradient>
    <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#00f5d4" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#00f5d4" stop-opacity="0.0"/>
    </linearGradient>
  </defs>
  <rect width="{w}" height="{h}" rx="16" fill="url(#bgGrad)" stroke="#1e293b" stroke-width="1"/>
  <text x="{pad_l}" y="30" fill="#00f5d4" font-size="13" font-weight="bold" font-family="monospace">~/recent-activity</text>
  <text x="{w - pad_r}" y="30" fill="#94a3b8" font-size="12" text-anchor="end" font-family="monospace">{total_35} contributions in last {n} days</text>
  {"".join(grid_lines)}
  <path d="{area_d}" fill="url(#areaGrad)"/>
  <path d="{line_d}" fill="none" stroke="#00f5d4" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>
  {"".join(dots)}
  {"".join(x_labels)}
</svg>'''

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg)

if __name__ == "__main__":
    user = sys.argv[1]
    out = sys.argv[2]
    render_svg(user, fetch_recent_days(user), out)