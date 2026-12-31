"""
Genera un SVG animado (moto-commits.svg) de una moto de acrobacias saltando
sobre los commits reales de GitHub de un usuario.
100% SVG + CSS @keyframes (compatible con GitHub README sin JavaScript).
"""
import math
import re
import sys
import urllib.request
from datetime import datetime

USERNAME = sys.argv[1] if len(sys.argv) > 1 else "marxcuadros24-png"
OUTPUT_PATH = sys.argv[2] if len(sys.argv) > 2 else "moto-commits.svg"


def fetch_contributions(username: str):
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "MotoCommitsBot/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        html = resp.read().decode("utf-8", errors="ignore")

    total_match = re.search(r"([\d,\.]+)\s+contributions?\s+in\s+the\s+last\s+year", html, re.I)
    total_str = total_match.group(1) if total_match else ""

    day_matches = re.findall(
        r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html
    )
    if not day_matches:
        day_matches = re.findall(
            r'data-level="(\d)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', html
        )
        day_matches = [(d, lvl) for lvl, d in day_matches]

    day_map = {date_s: int(lvl_s) for date_s, lvl_s in day_matches}
    sorted_dates = sorted(day_map.keys())
    days = [(d, day_map[d]) for d in sorted_dates]

    weeks = []
    if days:
        first_dt = datetime.strptime(days[0][0], "%Y-%m-%d")
        pad = (first_dt.weekday() + 1) % 7
        current_week = [0] * pad
        for _, lvl in days:
            current_week.append(lvl)
            if len(current_week) == 7:
                weeks.append(current_week)
                current_week = []
        if current_week:
            while len(current_week) < 7:
                current_week.append(0)
            weeks.append(current_week)

    if len(weeks) > 52:
        weeks = weeks[-52:]
    while len(weeks) < 52:
        weeks.insert(0, [0] * 7)

    active_days = sum(1 for w in weeks for lvl in w if lvl > 0)
    return weeks, total_str, active_days


def simulate_moto_trajectory(week_heights, xs, base_y, samples=140):
    n_weeks = len(week_heights)
    x_min = xs[0] - 28.0
    x_max = xs[-1] + 42.0

    def terrain_y_at(x_pos: float) -> float:
        if x_pos <= xs[0]:
            return base_y - week_heights[0]
        if x_pos >= xs[-1]:
            return base_y - week_heights[-1]
        step = xs[1] - xs[0]
        idx_f = (x_pos - xs[0]) / step
        i0 = max(0, min(n_weeks - 2, int(idx_f)))
        frac = idx_f - i0
        h = week_heights[i0] * (1.0 - frac) + week_heights[i0 + 1] * frac
        return base_y - h

    dt = 1.0
    gravity = 1.35
    x_vals = [x_min + (x_max - x_min) * (i / (samples - 1)) for i in range(samples)]

    y = terrain_y_at(x_vals[0])
    vy = 0.0
    in_air = False
    frames = []

    for i, x in enumerate(x_vals):
        g_y = terrain_y_at(x)
        prev_g = terrain_y_at(x - 10.0)
        next_g = terrain_y_at(x + 10.0)
        slope_dy = next_g - prev_g
        spike_h = base_y - g_y

        if not in_air:
            y = g_y
            upcoming_drop = next_g - g_y
            if slope_dy < -4.5 and spike_h >= 9.0:
                in_air = True
                vy = -min(14.5, 5.8 + spike_h * 0.16)
            elif spike_h >= 12.0 and upcoming_drop > 2.0:
                in_air = True
                vy = -min(13.0, 5.2 + spike_h * 0.14)
        else:
            vy += gravity * dt
            y += vy * dt
            if y >= g_y:
                y = g_y
                vy = 0.0
                in_air = False

        if y < 62.0:
            y = 62.0
            vy = max(vy, 0.5)

        if in_air:
            angle = max(-38.0, min(26.0, vy * 2.7 - 6.0))
            boost = True
        else:
            angle = math.degrees(math.atan2(slope_dy, 20.0))
            angle = max(-30.0, min(25.0, angle))
            boost = spike_h >= 8.0

        t_pct = (i / (samples - 1)) * 100.0
        frames.append((t_pct, x, y, angle, boost))

    return frames


def generate_svg(username: str, output_path: str):
    weeks, total_str, active_days = fetch_contributions(username)

    W, H = 880, 230
    GRID_X0 = 46
    CELL = 11
    GAP = 4
    COL_STEP = CELL + GAP
    GROUND_Y = 188
    GRID_TOP = GROUND_Y - (7 * COL_STEP) + GAP

    week_heights = []
    xs = []
    for w_idx, w in enumerate(weeks):
        xs.append(GRID_X0 + w_idx * COL_STEP + CELL / 2.0)
        score = sum(w)
        h = 0.0 if score == 0 else min(78.0, 12.0 + score * 3.4)
        week_heights.append(h)

    smooth_heights = []
    for i in range(len(week_heights)):
        left = week_heights[i - 1] if i > 0 else 0.0
        curr = week_heights[i]
        right = week_heights[i + 1] if i < len(week_heights) - 1 else 0.0
        if curr > 0:
            smooth_heights.append(max(curr, 0.25 * left + 0.65 * curr + 0.25 * right))
        else:
            smooth_heights.append(0.18 * left + 0.18 * right)

    frames = simulate_moto_trajectory(smooth_heights, xs, GROUND_Y, samples=130)

    kf_lines = []
    boost_kf_lines = []
    for t_pct, x, y, angle, boost in frames:
        kf_lines.append(
            f"  {t_pct:.2f}% {{ transform: translate({x:.1f}px, {y:.1f}px) rotate({angle:.1f}deg); }}"
        )
        op = "1" if boost else "0.25"
        sc = "1.3" if boost else "0.65"
        boost_kf_lines.append(
            f"  {t_pct:.2f}% {{ opacity: {op}; transform: scale({sc}); }}"
        )

    moto_keyframes = "\n".join(kf_lines)
    boost_keyframes = "\n".join(boost_kf_lines)

    terrain_pts = [f"{GRID_X0 - 20},{GROUND_Y}"]
    for x, h in zip(xs, smooth_heights):
        terrain_pts.append(f"{x:.1f},{GROUND_Y - h:.1f}")
    terrain_pts.append(f"{xs[-1] + 24},{GROUND_Y}")
    terrain_line = " ".join(terrain_pts)
    terrain_fill = f"{GRID_X0 - 20},{GROUND_Y + 12} " + terrain_line + f" {xs[-1] + 24},{GROUND_Y + 12}"

    level_colors = {
        0: "#161b22",
        1: "#0e4429",
        2: "#006d32",
        3: "#26a641",
        4: "#39d353",
    }

    cell_elements = []
    dur_sec = 13.0
    for w_idx, w in enumerate(weeks):
        cx = GRID_X0 + w_idx * COL_STEP
        pass_delay = (w_idx / 52.0) * dur_sec
        for d_idx, lvl in enumerate(w):
            cy = GRID_TOP + d_idx * COL_STEP
            fill = level_colors.get(lvl, "#161b22")
            if lvl > 0:
                cls = "commit-active"
                style = f'style="animation-delay: {pass_delay:.2f}s;"'
            else:
                cls = "commit-empty"
                style = ""
            cell_elements.append(
                f'    <rect x="{cx}" y="{cy}" width="{CELL}" height="{CELL}" rx="2.5" fill="{fill}" class="{cls}" {style} />'
            )

    cells_svg = "\n".join(cell_elements)

    stars = []
    for i in range(28):
        sx = (i * 97 + 31) % (W - 40) + 20
        sy = (i * 43 + 19) % 72 + 18
        sr = 1.0 + (i % 3) * 0.45
        op = 0.25 + (i % 4) * 0.16
        stars.append(f'    <circle cx="{sx}" cy="{sy}" r="{sr:.1f}" fill="#bae6fd" opacity="{op:.2f}" />')
    stars_svg = "\n".join(stars)

    stats_badge = f"{total_str} COMMITS" if total_str else f"{active_days} DIAS ACTIVOS"

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Juego de moto saltando por los commits de {username}">
  <defs>
    <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#070d19" />
      <stop offset="65%" stop-color="#0d1117" />
      <stop offset="100%" stop-color="#111827" />
    </linearGradient>

    <linearGradient id="terrainGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.30" />
      <stop offset="50%" stop-color="#0284c7" stop-opacity="0.14" />
      <stop offset="100%" stop-color="#0d1117" stop-opacity="0.02" />
    </linearGradient>

    <linearGradient id="rampStroke" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38bdf8" />
      <stop offset="50%" stop-color="#39d353" />
      <stop offset="100%" stop-color="#f97316" />
    </linearGradient>

    <linearGradient id="headlightGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#fef08a" stop-opacity="0.65" />
      <stop offset="100%" stop-color="#fef08a" stop-opacity="0" />
    </linearGradient>

    <linearGradient id="flameGrad" x1="1" y1="0" x2="0" y2="0">
      <stop offset="0%" stop-color="#fef08a" />
      <stop offset="45%" stop-color="#f97316" />
      <stop offset="100%" stop-color="#ef4444" stop-opacity="0" />
    </linearGradient>

    <filter id="neonGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="2.2" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>

    <clipPath id="cardClip">
      <rect x="2" y="2" width="{W - 4}" height="{H - 4}" rx="12" />
    </clipPath>
  </defs>

  <style>
    .hud-title {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12px;
      font-weight: 800;
      fill: #38bdf8;
      letter-spacing: 1.2px;
    }}
    .hud-sub {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 11px;
      font-weight: 700;
      fill: #f97316;
    }}
    .hud-muted {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 10px;
      fill: #94a3b8;
    }}
    .commit-empty {{
      opacity: 0.45;
    }}
    .commit-active {{
      opacity: 0.85;
      animation: commitFlash {dur_sec}s linear infinite;
    }}
    @keyframes commitFlash {{
      0%, 4% {{ filter: brightness(2.1) drop-shadow(0 0 4px #39d353); opacity: 1; }}
      14%, 100% {{ filter: none; opacity: 0.82; }}
    }}
    .moto-rig {{
      transform-origin: 0px 0px;
      animation: motoRide {dur_sec}s linear infinite;
    }}
    @keyframes motoRide {{
{moto_keyframes}
    }}
    .exhaust-flame {{
      transform-origin: -20px -10px;
      animation: flameBoost {dur_sec}s linear infinite;
    }}
    @keyframes flameBoost {{
{boost_keyframes}
    }}
    .road-dash {{
      stroke-dasharray: 14 14;
      animation: roadScroll 0.8s linear infinite;
    }}
    @keyframes roadScroll {{
      from {{ stroke-dashoffset: 0; }}
      to {{ stroke-dashoffset: 28; }}
    }}
  </style>

  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="url(#skyGrad)" stroke="#1e293b" stroke-width="1.5" />

  <g clip-path="url(#cardClip)">
{stars_svg}
    <path d="M 0 185 L 95 128 L 195 162 L 320 112 L 455 156 L 590 105 L 725 148 L 880 118 L 880 230 L 0 230 Z"
          fill="#0f172a" opacity="0.55" />

    <rect x="16" y="12" width="275" height="24" rx="6" fill="#0f172a" stroke="#1e293b" stroke-width="1" />
    <circle cx="29" cy="24" r="4" fill="#f97316" />
    <text x="40" y="28" class="hud-title">MOTO COMMITS // {username}</text>

    <rect x="{W - 196}" y="12" width="180" height="24" rx="6" fill="#0f172a" stroke="#1e293b" stroke-width="1" />
    <text x="{W - 184}" y="28" class="hud-sub">{stats_badge} • LIVE</text>

    <g id="commit-grid">
{cells_svg}
    </g>

    <polygon points="{terrain_fill}" fill="url(#terrainGrad)" />
    <polyline points="{terrain_line}" fill="none" stroke="url(#rampStroke)" stroke-width="2.4" stroke-linejoin="round" filter="url(#neonGlow)" />

    <rect x="0" y="{GROUND_Y + 4}" width="{W}" height="{H - GROUND_Y}" fill="#0b1120" />
    <line x1="0" y1="{GROUND_Y + 4}" x2="{W}" y2="{GROUND_Y + 4}" stroke="#334155" stroke-width="1.5" />
    <line x1="0" y1="{GROUND_Y + 18}" x2="{W}" y2="{GROUND_Y + 18}" stroke="#38bdf8" stroke-width="1.6" opacity="0.45" class="road-dash" />
    <text x="20" y="{H - 8}" class="hud-muted">PISTA GENERADA CON COMMITS REALES DE GITHUB (ULTIMAS 52 SEMANAS)</text>
    <text x="{W - 178}" y="{H - 8}" class="hud-muted">TURBO SALTO EN PICOS</text>

    <g class="moto-rig">
      <polygon points="18,-18 76,-30 76,-4" fill="url(#headlightGrad)" />

      <g class="exhaust-flame">
        <path d="M -20,-10 L -38,-14 L -32,-10 L -42,-7 L -20,-7 Z" fill="url(#flameGrad)" />
        <circle cx="-35" cy="-15" r="1.4" fill="#fef08a" />
        <circle cx="-41" cy="-9" r="1.2" fill="#f97316" />
      </g>

      <g transform="translate(-14, -7)">
        <circle r="7.2" fill="#0f172a" stroke="#e2e8f0" stroke-width="2.2" />
        <circle r="3.2" fill="none" stroke="#38bdf8" stroke-width="1.1" />
        <g>
          <line x1="-5" y1="0" x2="5" y2="0" stroke="#94a3b8" stroke-width="1" />
          <line x1="0" y1="-5" x2="0" y2="5" stroke="#94a3b8" stroke-width="1" />
          <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="0.32s" repeatCount="indefinite" />
        </g>
      </g>

      <g transform="translate(15, -7)">
        <circle r="7.2" fill="#0f172a" stroke="#e2e8f0" stroke-width="2.2" />
        <circle r="3.2" fill="none" stroke="#38bdf8" stroke-width="1.1" />
        <g>
          <line x1="-5" y1="0" x2="5" y2="0" stroke="#94a3b8" stroke-width="1" />
          <line x1="0" y1="-5" x2="0" y2="5" stroke="#94a3b8" stroke-width="1" />
          <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="0.32s" repeatCount="indefinite" />
        </g>
      </g>

      <path d="M -14,-7 L -3,-14 L 11,-17 L 15,-7" fill="none" stroke="#38bdf8" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" />
      <rect x="-5" y="-13" width="9" height="6" rx="1.5" fill="#475569" stroke="#94a3b8" stroke-width="0.9" />
      <path d="M -4,-9 L -20,-10" stroke="#cbd5e1" stroke-width="2" stroke-linecap="round" />
      <path d="M -15,-14 L -4,-17 L 8,-21 L 17,-18 L 12,-14 L -8,-12 Z" fill="#f97316" stroke="#fed7aa" stroke-width="0.8" />
      <line x1="9" y1="-24" x2="15" y2="-7" stroke="#e2e8f0" stroke-width="2" stroke-linecap="round" />
      <line x1="7" y1="-24" x2="12" y2="-25" stroke="#f8fafc" stroke-width="2" stroke-linecap="round" />
      <circle cx="17.5" cy="-18" r="2.2" fill="#fef08a" />

      <path d="M -5,-16 L -1,-26 L 8,-24" fill="none" stroke="#e2e8f0" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" />
      <path d="M -4,-16 L 1,-11 L -2,-7" fill="none" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" />
      <circle cx="2" cy="-31" r="4.6" fill="#f8fafc" stroke="#0284c7" stroke-width="1.2" />
      <path d="M 3,-32 L 7.5,-31 L 6.5,-29 L 3,-29.5 Z" fill="#38bdf8" />
      <path d="M 1,-35.5 L 7,-34.5" stroke="#f97316" stroke-width="1.5" stroke-linecap="round" />
    </g>
  </g>
</svg>
"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generado {output_path} ({len(svg)} bytes) para {username} — {stats_badge}")


if __name__ == "__main__":
    generate_svg(USERNAME, OUTPUT_PATH)
