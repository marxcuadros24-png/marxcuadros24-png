"""
Genera un SVG animado de Fuegos Artificiales de Año Nuevo (fireworks-commits.svg)
usando los commits reales de GitHub desde junio en adelante, ampliados al ancho
completo del gráfico como si cubrieran todo el año.
100% SVG + CSS @keyframes (compatible con GitHub README sin JavaScript).
"""
import math
import re
import sys
import urllib.request
from datetime import datetime

USERNAME = sys.argv[1] if len(sys.argv) > 1 else "marxcuadros24-png"
OUTPUT_PATH = sys.argv[2] if len(sys.argv) > 2 else "fireworks-commits.svg"
START_MONTH = int(sys.argv[3]) if len(sys.argv) > 3 else 6  # Desde junio


def fetch_contributions_from_month(username: str, start_month: int = 6):
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "FireworksCommitsBot/1.0"})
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
    all_dates = sorted(day_map.keys())
    if not all_dates:
        return [[0] * 7 for _ in range(30)], total_str, 2026, 0

    latest_year = int(all_dates[-1][:4])
    cutoff = f"{latest_year}-{start_month:02d}-01"
    filtered_dates = [d for d in all_dates if d >= cutoff]
    if len(filtered_dates) < 28:
        # Si estamos a inicios de año (ej. enero-mayo), tomar desde junio del año anterior
        cutoff = f"{latest_year - 1}-{start_month:02d}-01"
        filtered_dates = [d for d in all_dates if d >= cutoff]

    days = [(d, day_map[d]) for d in filtered_dates]

    # Agrupar en semanas (domingo a sábado)
    weeks = []
    week_months = []
    first_dt = datetime.strptime(days[0][0], "%Y-%m-%d")
    pad = (first_dt.weekday() + 1) % 7
    current_week = [0] * pad
    current_month = first_dt.month

    for date_s, lvl in days:
        dt = datetime.strptime(date_s, "%Y-%m-%d")
        if len(current_week) == 0:
            current_month = dt.month
        current_week.append(lvl)
        if len(current_week) == 7:
            weeks.append(current_week)
            week_months.append(current_month)
            current_week = []

    if current_week:
        while len(current_week) < 7:
            current_week.append(0)
        weeks.append(current_week)
        week_months.append(current_month)

    active_days = sum(1 for w in weeks for lvl in w if lvl > 0)
    return weeks, total_str, latest_year, active_days


def generate_fireworks_svg(username: str, output_path: str, start_month: int = 6):
    weeks, total_str, latest_year, active_days = fetch_contributions_from_month(
        username, start_month=start_month
    )
    next_year = latest_year + 1

    W, H = 900, 320
    n_weeks = max(1, len(weeks))

    # Ampliar las semanas desde junio para llenar TODO el ancho (como si fuera el año entero)
    MARGIN_X = 34
    USABLE_W = W - 2 * MARGIN_X
    COL_STEP = USABLE_W / n_weeks
    CELL_W = max(10.0, COL_STEP - 5.0)
    CELL_H = 12.5
    ROW_GAP = 4.0
    ROW_STEP = CELL_H + ROW_GAP  # 16.5px * 7 = 115.5px
    GRID_BOTTOM = 294.0
    GRID_TOP = GRID_BOTTOM - (7 * ROW_STEP) + ROW_GAP  # ~182.5

    # Paleta festiva de fuegos artificiales de Año Nuevo
    palettes = [
        ("#fbbf24", "#fef08a", "#f97316"),  # Dorado + Ámbar
        ("#38bdf8", "#bae6fd", "#0284c7"),  # Cyan eléctrico
        ("#f472b6", "#fbcfe8", "#e11d48"),  # Magenta / Rosa neón
        ("#34d399", "#a7f3d0", "#10b981"),  # Esmeralda brillante
        ("#c084fc", "#e9d5ff", "#7c3aed"),  # Violeta cósmico
        ("#fb923c", "#fed7aa", "#ea580c"),  # Naranja WillAI
    ]

    level_colors = {
        0: "#161b22",
        1: "#0e4429",
        2: "#006d32",
        3: "#26a641",
        4: "#39d353",
    }

    # Identificar semanas activas que lanzarán fuegos artificiales
    active_weeks = []
    for w_idx, w in enumerate(weeks):
        score = sum(w)
        if score > 0:
            active_weeks.append((w_idx, score))

    # Si hubiera muy pocas semanas activas, asegurar al menos 6 lanzamientos distribuidos
    if len(active_weeks) < 4:
        active_weeks = [(int(i * (n_weeks - 1) / 5), 5) for i in range(6)]

    # Mapeo de semana -> parámetros de fuego artificial (delay, ciclo, color)
    fw_by_week = {}
    fw_elements = []
    fw_css_blocks = []

    for idx, (w_idx, score) in enumerate(active_weeks):
        col_cx = MARGIN_X + w_idx * COL_STEP + CELL_W / 2.0
        # Altura de explosión en el cielo nocturno (picos más altos suben más y explotan más grande)
        intensity = min(1.0, score / 13.0)
        # Variación orgánica en Y entre 56 y 134
        y_wave = ((idx * 37) % 3) * 18
        burst_y = max(56.0, min(134.0, 128.0 - intensity * 56.0 - (y_wave * 0.45)))
        burst_x = max(58.0, min(W - 58.0, col_cx + (((idx % 3) - 1) * 8.0)))

        # Radio y número de rayos proporcionales a los commits de esa semana
        radius = 26.0 + intensity * 36.0
        n_rays = 10 + int(intensity * 8)  # 10 a 18 rayos
        c_main, c_core, c_glow = palettes[idx % len(palettes)]

        # Ciclo y desfase escalonado para que el cielo siempre tenga explosiones vivas
        dur = 4.6 + (idx % 4) * 0.55
        delay = (idx * 0.48) % dur
        fw_by_week[w_idx] = (dur, delay, c_main)

        launch_dist = GRID_TOP - burst_y

        # CSS individual para el ascenso del cohete y la explosión radial desde (burst_x, burst_y)
        fw_css_blocks.append(f"""    .rocket-{idx} {{
      animation: rocketUp-{idx} {dur:.2f}s ease-out {delay:.2f}s infinite;
    }}
    @keyframes rocketUp-{idx} {{
      0% {{ transform: translate(0px, {launch_dist:.1f}px); opacity: 0; }}
      4% {{ opacity: 1; }}
      24% {{ transform: translate(0px, 0px); opacity: 1; }}
      28%, 100% {{ transform: translate(0px, -6px); opacity: 0; }}
    }}
    .burst-{idx} {{
      transform-origin: {burst_x:.1f}px {burst_y:.1f}px;
      animation: burstPop-{idx} {dur:.2f}s cubic-bezier(0.16, 1, 0.3, 1) {delay:.2f}s infinite;
    }}
    @keyframes burstPop-{idx} {{
      0%, 23% {{ transform: scale(0.05) translateY(0px); opacity: 0; }}
      27% {{ transform: scale(0.35) translateY(0px); opacity: 1; }}
      52% {{ transform: scale(1.0) translateY(4px); opacity: 1; }}
      78% {{ transform: scale(1.18) translateY(15px); opacity: 0.35; }}
      90%, 100% {{ transform: scale(1.25) translateY(20px); opacity: 0; }}
    }}
    .ring-{idx} {{
      transform-origin: {burst_x:.1f}px {burst_y:.1f}px;
      animation: ringExpand-{idx} {dur:.2f}s ease-out {delay:.2f}s infinite;
    }}
    @keyframes ringExpand-{idx} {{
      0%, 23% {{ transform: scale(0.08); opacity: 0; }}
      28% {{ transform: scale(0.45); opacity: 0.95; }}
      55% {{ transform: scale(1.12); opacity: 0; }}
      100% {{ transform: scale(1.12); opacity: 0; }}
    }}""")

        # Construir rayos, chispas internas y destellos externos de este fuego artificial
        rays_svg = []
        for r_i in range(n_rays):
            ang = (2.0 * math.pi * r_i) / n_rays
            cos_a = math.cos(ang)
            sin_a = math.sin(ang)
            x1 = burst_x + cos_a * (radius * 0.22)
            y1 = burst_y + sin_a * (radius * 0.22)
            x2 = burst_x + cos_a * radius
            y2 = burst_y + sin_a * radius
            xm = burst_x + cos_a * (radius * 0.58)
            ym = burst_y + sin_a * (radius * 0.58)

            rays_svg.append(
                f'        <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c_main}" stroke-width="2.0" stroke-linecap="round" />'
            )
            rays_svg.append(
                f'        <circle cx="{x2:.1f}" cy="{y2:.1f}" r="2.3" fill="{c_core}" />'
            )
            # Anillo interior para semanas con muchos commits
            if intensity >= 0.45 and r_i % 2 == 0:
                rays_svg.append(
                    f'        <circle cx="{xm:.1f}" cy="{ym:.1f}" r="1.6" fill="{c_glow}" />'
                )

        rays_joined = "\n".join(rays_svg)

        fw_elements.append(f"""    <g id="fw-{idx}">
      <!-- Cohete subiendo desde el commit -->
      <g class="rocket-{idx}">
        <line x1="{burst_x:.1f}" y1="{burst_y:.1f}" x2="{burst_x:.1f}" y2="{burst_y + 22:.1f}" stroke="{c_core}" stroke-width="2.2" stroke-linecap="round" opacity="0.9" />
        <circle cx="{burst_x:.1f}" cy="{burst_y:.1f}" r="2.6" fill="#ffffff" />
      </g>
      <!-- Onda expansiva luminosa -->
      <circle cx="{burst_x:.1f}" cy="{burst_y:.1f}" r="{radius * 0.85:.1f}" fill="none" stroke="{c_core}" stroke-width="1.6" stroke-dasharray="4 6" class="ring-{idx}" />
      <!-- Explosión de chispas -->
      <g class="burst-{idx}" filter="url(#fwGlow)">
        <circle cx="{burst_x:.1f}" cy="{burst_y:.1f}" r="{4.5 + intensity * 3.5:.1f}" fill="{c_core}" opacity="0.9" />
{rays_joined}
      </g>
    </g>""")

    # Celdas ampliadas de commits (desde junio, ocupando todo el ancho como un año entero)
    cell_elements = []
    for w_idx, w in enumerate(weeks):
        cx = MARGIN_X + w_idx * COL_STEP
        has_fw = w_idx in fw_by_week
        for d_idx, lvl in enumerate(w):
            cy = GRID_TOP + d_idx * ROW_STEP
            fill = level_colors.get(lvl, "#161b22")
            if lvl > 0 and has_fw:
                dur, delay, _ = fw_by_week[w_idx]
                cls = "commit-ignite"
                style = f'style="animation-duration: {dur:.2f}s; animation-delay: {delay:.2f}s;"'
            elif lvl > 0:
                cls = "commit-glow"
                style = ""
            else:
                cls = "commit-empty"
                style = ""
            cell_elements.append(
                f'    <rect x="{cx:.1f}" y="{cy:.1f}" width="{CELL_W:.1f}" height="{CELL_H:.1f}" rx="3.2" fill="{fill}" class="{cls}" {style} />'
            )

    cells_svg = "\n".join(cell_elements)
    fireworks_svg = "\n".join(fw_elements)
    fw_css = "\n".join(fw_css_blocks)

    # Estrellas parpadeantes en el cielo
    stars = []
    for i in range(42):
        sx = (i * 89 + 23) % (W - 36) + 18
        sy = (i * 47 + 15) % 145 + 18
        sr = 0.9 + (i % 3) * 0.5
        s_delay = (i * 0.31) % 3.5
        s_col = "#fef08a" if i % 4 == 0 else "#bae6fd"
        stars.append(
            f'    <circle cx="{sx}" cy="{sy}" r="{sr:.1f}" fill="{s_col}" class="star" style="animation-delay: {s_delay:.2f}s;" />'
        )
    stars_svg = "\n".join(stars)

    stats_badge = f"{total_str} COMMITS" if total_str else f"{active_days} DIAS ACTIVOS"

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Fuegos artificiales de Año Nuevo {next_year} generados con los commits de {username}">
  <defs>
    <linearGradient id="nightSky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#030712" />
      <stop offset="55%" stop-color="#0b1120" />
      <stop offset="100%" stop-color="#0f172a" />
    </linearGradient>

    <linearGradient id="goldText" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#fde047" />
      <stop offset="50%" stop-color="#fb923c" />
      <stop offset="100%" stop-color="#38bdf8" />
    </linearGradient>

    <linearGradient id="horizonGlow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.16" />
      <stop offset="100%" stop-color="#0b1120" stop-opacity="0" />
    </linearGradient>

    <filter id="fwGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="2.4" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>

    <clipPath id="cardClip">
      <rect x="2" y="2" width="{W - 4}" height="{H - 4}" rx="14" />
    </clipPath>
  </defs>

  <style>
    .hud-title {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12px;
      font-weight: 800;
      fill: #fde047;
      letter-spacing: 1.3px;
    }}
    .hud-sub {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 11px;
      font-weight: 800;
      fill: #38bdf8;
    }}
    .hud-muted {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 10px;
      fill: #94a3b8;
    }}
    .year-banner {{
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      font-size: 46px;
      font-weight: 900;
      letter-spacing: 6px;
      fill: url(#goldText);
      opacity: 0.16;
      animation: yearPulse 4.2s ease-in-out infinite;
    }}
    @keyframes yearPulse {{
      0%, 100% {{ opacity: 0.13; }}
      50% {{ opacity: 0.28; }}
    }}
    .star {{
      animation: twinkle 3.2s ease-in-out infinite;
    }}
    @keyframes twinkle {{
      0%, 100% {{ opacity: 0.22; }}
      50% {{ opacity: 0.92; }}
    }}
    .commit-empty {{
      opacity: 0.42;
    }}
    .commit-glow {{
      opacity: 0.88;
    }}
    .commit-ignite {{
      opacity: 0.86;
      animation-name: cellIgnite;
      animation-timing-function: ease-out;
      animation-iteration-count: infinite;
    }}
    @keyframes cellIgnite {{
      0%, 6% {{ filter: brightness(2.2) drop-shadow(0 0 6px #fde047); opacity: 1; }}
      18%, 100% {{ filter: none; opacity: 0.84; }}
    }}
{fw_css}
  </style>

  <!-- Marco exterior -->
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="url(#nightSky)" stroke="#1e293b" stroke-width="1.5" />

  <g clip-path="url(#cardClip)">
    <!-- Estrellas nocturnas -->
{stars_svg}

    <!-- Destello central de Año Nuevo -->
    <text x="{W / 2}" y="114" text-anchor="middle" class="year-banner">FELIZ {next_year}</text>

    <!-- Silueta andina / horizonte nocturno -->
    <path d="M 0 185 L 110 144 L 210 168 L 345 132 L 470 165 L 605 128 L 745 162 L 900 138 L 900 320 L 0 320 Z"
          fill="#0f172a" opacity="0.65" />
    <rect x="0" y="172" width="{W}" height="32" fill="url(#horizonGlow)" />

    <!-- Fuegos artificiales detonados por cada semana activa de commits -->
    <g id="fireworks-layer">
{fireworks_svg}
    </g>

    <!-- HUD superior -->
    <rect x="16" y="12" width="320" height="25" rx="7" fill="#0f172a" fill-opacity="0.86" stroke="#334155" stroke-width="1" />
    <circle cx="30" cy="24.5" r="4" fill="#fbbf24" />
    <text x="42" y="28.5" class="hud-title">AÑO NUEVO {next_year} // {username}</text>

    <rect x="{W - 216}" y="12" width="200" height="25" rx="7" fill="#0f172a" fill-opacity="0.86" stroke="#334155" stroke-width="1" />
    <text x="{W - 202}" y="28.5" class="hud-sub">{stats_badge} • FUEGOS</text>

    <!-- Base ampliada de commits reales (desde Junio, escalada a todo el ancho) -->
    <rect x="18" y="{GRID_TOP - 10:.1f}" width="{W - 36}" height="{GRID_BOTTOM - GRID_TOP + 20:.1f}" rx="10" fill="#090f1d" fill-opacity="0.82" stroke="#1e293b" stroke-width="1" />
    <g id="commit-grid">
{cells_svg}
    </g>

    <!-- Pie informativo -->
    <text x="26" y="{H - 8}" class="hud-muted">CADA SEMANA DE COMMITS DETONA FUEGOS ARTIFICIALES EN EL CIELO</text>
    <text x="{W - 224}" y="{H - 8}" class="hud-muted">SHOW DE COMMITS • AÑO NUEVO {next_year}</text>
  </g>
</svg>
"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(
        f"Generado {output_path} ({len(svg)} bytes) — {n_weeks} semanas ampliadas, "
        f"{len(active_weeks)} fuegos artificiales activos, año {next_year}"
    )


if __name__ == "__main__":
    generate_fireworks_svg(USERNAME, OUTPUT_PATH, START_MONTH)
