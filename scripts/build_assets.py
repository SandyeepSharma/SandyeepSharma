"""Generate the SVG graphics used by the profile README.

The README cannot run CSS or JavaScript, so the portfolio look (dark
background, emerald glow, particle globe, gradient headings, glowing
frames) is drawn into self-contained SVG files with inline CSS animations.

Usage:  python scripts/build_assets.py      (writes into ./assets)
Needs:  Python 3.9+, and Pillow only for the contact photo.
"""
from __future__ import annotations

import base64
import io
import math
import random
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(exist_ok=True)

BG = "#05070d"
GREEN = "#1fe0a0"
TEXT = "#e8ecf5"
MUTED = "#8b93a6"
SOFT = "#c4cad6"
FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace"
W = 1200

# --------------------------------------------------------------------------
# shared pieces
# --------------------------------------------------------------------------
def defs(extra: str = "") -> str:
    return f"""<defs>
  <linearGradient id="hg" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#ffffff"/><stop offset=".5" stop-color="#e8ecf5"/><stop offset="1" stop-color="#7f8796"/>
  </linearGradient>
  <radialGradient id="halo" cx=".5" cy="0" r=".6">
    <stop offset="0" stop-color="{GREEN}" stop-opacity=".28"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="edge" x1="0" x2="1">
    <stop offset="0" stop-color="{GREEN}" stop-opacity="0"/><stop offset=".5" stop-color="#4dffc3"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="framefill" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{GREEN}" stop-opacity=".55"/><stop offset=".3" stop-color="{GREEN}" stop-opacity=".08"/><stop offset="1" stop-color="#ffffff" stop-opacity=".04"/>
  </linearGradient>
  <filter id="blur8" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8"/></filter>
  <filter id="blur20" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="20"/></filter>
  {extra}
</defs>"""


def svg(h: int, body: str, extra_defs: str = "", css: str = "") -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" font-family="{FONT}">
<style>
  text {{ font-family: {FONT}; }}
  .h {{ fill: url(#hg); font-weight: 600; letter-spacing: -1.5px; }}
  .m {{ fill: {MUTED}; }} .s {{ fill: {SOFT}; }} .t {{ fill: {TEXT}; }} .g {{ fill: {GREEN}; }}
  .reduce-ok {{}}
  @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  {css}
</style>
{defs(extra_defs)}
<rect width="{W}" height="{h}" rx="24" fill="{BG}"/>
{body}
</svg>"""


def badge(cx: float, y: float, label: str, icon: str = "bolt", violet: bool = False) -> str:
    w = 52 + len(label) * 9
    x = cx - w / 2
    stroke = "#8b6cff" if violet else "rgba(255,255,255,.16)"
    fill = "rgba(139,108,255,.16)" if violet else "rgba(31,224,160,.07)"
    col = "#8b6cff" if violet else GREEN
    icons = {
        "bolt": f'<path d="M{x+22} {y+8} l-6 9 h5 l-1 6 6 -9 h-5 z" fill="{col}"/>',
        "dot": f'<circle cx="{x+20}" cy="{y+16}" r="5" fill="{col}"/>',
        "star": f'<path d="M{x+20} {y+8} l2.3 5 5.4.6 -4 3.6 1.2 5.3 -4.9-2.8 -4.9 2.8 1.2-5.3 -4-3.6 5.4-.6z" fill="{col}"/>',
        "shield": f'<path d="M{x+20} {y+8} l-6 2.5 v4.5 c0 4 2.8 6.4 6 7.2 3.2-.8 6-3.2 6-7.2 v-4.5z" fill="{col}" fill-opacity=".6"/>',
    }
    return (f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="32" rx="16" fill="{fill}" stroke="{stroke}"/>'
            f'{icons.get(icon, icons["bolt"])}'
            f'<text x="{x+36:.1f}" y="{y+21.5}" font-size="15" class="t">{escape(label)}</text>')


def frame(x: float, y: float, w: float, h: float, inner: str = "#070b0b", violet: bool = False) -> str:
    """Glowing device frame with a bright top edge, like the portfolio."""
    fid = "framefillv" if violet else "framefill"
    edge = "edgev" if violet else "edge"
    glowc = "#8b6cff" if violet else GREEN
    return f"""
<ellipse cx="{x+w/2}" cy="{y-6}" rx="{w*0.38}" ry="34" fill="{glowc}" opacity=".28" filter="url(#blur20)"/>
<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="26" fill="url(#{fid})"/>
<rect x="{x+9}" y="{y+9}" width="{w-18}" height="{h-18}" rx="19" fill="{inner}"/>
<rect x="{x+w*0.08}" y="{y-1}" width="{w*0.84}" height="3" rx="1.5" fill="url(#{edge})"/>
<rect x="{x+w*0.08}" y="{y-3}" width="{w*0.84}" height="7" rx="3" fill="url(#{edge})" opacity=".6" filter="url(#blur8)"/>"""


# --------------------------------------------------------------------------
# particle globe (orthographic projection of a land mask)
# --------------------------------------------------------------------------
MASK = base64.b64decode((ROOT / "scripts" / "landmask.b64").read_text().strip())
MW, MH = 240, 120


def is_land(lat: float, lon: float) -> bool:
    r = min(MH - 1, max(0, int((90 - lat) / 180 * MH)))
    c = min(MW - 1, max(0, int((lon + 180) / 360 * MW)))
    i = r * MW + c
    return bool((MASK[i >> 3] >> (7 - (i & 7))) & 1)


def globe(cx: float, cy: float, R: float, rot: float, tilt: float, n: int = 9000,
          clip_y: float | None = None, seed: int = 7, shell: int = 900) -> str:
    rnd = random.Random(seed)
    golden = math.pi * (3 - math.sqrt(5))
    land, ocean, halo = [], [], []
    ca, sa, ct, st = math.cos(rot), math.sin(rot), math.cos(tilt), math.sin(tilt)
    for i in range(n):
        y = 1 - (i / (n - 1)) * 2
        rad = math.sqrt(max(0.0, 1 - y * y))
        th = golden * i
        x, z = math.cos(th) * rad, math.sin(th) * rad
        lat, lon = math.degrees(math.asin(y)), math.degrees(math.atan2(z, x))
        L = is_land(lat, lon)
        if not L and rnd.random() > 0.07:
            continue
        x2, z2 = x * ca - z * sa, x * sa + z * ca
        y2, z3 = y * ct - z2 * st, y * st + z2 * ct
        if z3 < 0.02:
            continue
        px, py = cx + x2 * R, cy - y2 * R
        if clip_y is not None and py > clip_y:
            continue
        rim = 1 - z3
        (land if L else ocean).append((px, py, rim))
    for _ in range(shell):
        u, t = rnd.uniform(-1, 1), rnd.uniform(0, 2 * math.pi)
        s = math.sqrt(1 - u * u)
        rr = 1.04 + rnd.random() ** 2.2 * 0.2
        px, py = cx + math.cos(t) * s * rr * R, cy - u * rr * R
        if clip_y is not None and py > clip_y:
            continue
        halo.append((px, py, rr))
    r_land = max(1.0, R / 300)
    out = [f'<circle cx="{cx}" cy="{cy}" r="{R*1.35}" fill="url(#atmo)"/>',
           f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="url(#body)"/>']
    # land: two brightness buckets keep the file small
    bright = "".join(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{r_land:.2f}"/>' for p in land if p[2] > 0.45)
    dim = "".join(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{r_land:.2f}"/>' for p in land if p[2] <= 0.45)
    oc = "".join(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{r_land*0.8:.2f}"/>' for p in ocean)
    ha = "".join(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{r_land*0.75:.2f}" opacity="{0.55*(1-(p[2]-1.04)/0.2)+0.05:.2f}"/>' for p in halo)
    out.append(f'<g fill="#3fe9b2" opacity=".75">{dim}</g>')
    out.append(f'<g fill="#7dffd0">{bright}</g>')
    out.append(f'<g fill="{GREEN}" opacity=".3">{oc}</g>')
    out.append(f'<g fill="#78ffc8" class="twinkle">{ha}</g>')
    out.append(f'<path d="M{cx - R*0.98:.1f} {cy - R*0.2:.1f} A{R} {R} 0 0 1 {cx + R*0.98:.1f} {cy - R*0.2:.1f}" fill="none" stroke="{GREEN}" stroke-opacity=".55" stroke-width="2" filter="url(#blur8)"/>')
    return "\n".join(out)


GLOBE_DEFS = f"""
<radialGradient id="atmo"><stop offset=".55" stop-color="{GREEN}" stop-opacity=".12"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>
<radialGradient id="body" cx=".38" cy=".32" r=".75"><stop offset="0" stop-color="#125a40" stop-opacity=".45"/><stop offset=".8" stop-color="#08281e" stop-opacity=".4"/><stop offset="1" stop-color="{GREEN}" stop-opacity=".22"/></radialGradient>
"""
TWINKLE_CSS = ".twinkle { animation: tw 3.5s ease-in-out infinite; } @keyframes tw { 50% { opacity: .45; } }"


# --------------------------------------------------------------------------
# 1. hero
# --------------------------------------------------------------------------
def hero() -> str:
    h = 600
    nav_items = ["About", "Work", "Journey", "Stack", "Contact"]
    nx, parts = 600 - 210, []
    x = nx + 18
    for i, it in enumerate(nav_items):
        wid = len(it) * 8.2 + 26
        if i == 1:
            parts.append(f'<rect x="{x-6}" y="27" width="{wid}" height="30" rx="10" fill="{GREEN}" opacity=".22"/>')
        parts.append(f'<text x="{x+7}" y="47" font-size="14" class="s">{it}</text>')
        x += wid + 6
    nav = (f'<rect x="{nx}" y="20" width="{x-nx+6}" height="44" rx="14" fill="#0e1218" fill-opacity=".85" stroke="rgba(255,255,255,.14)"/>' + "".join(parts))
    taglines = ["Agentic AI  ·  LLMs  ·  RAG  ·  MCP  ·  MLOps",
                "Building AI agents that ship to production",
                "10+ years turning data into decisions"]
    tl = "".join(f'<text x="600" y="330" text-anchor="middle" font-size="19" class="s tag tag{i}">{escape(t)}</text>' for i, t in enumerate(taglines))
    beams = "".join(
        f'<line x1="{bx}" y1="380" x2="{bx}" y2="560" stroke="{GREEN}" stroke-width="2" stroke-dasharray="2 5" class="beam" style="animation-delay:{d}s"/>'
        for bx, d in [(390, 0), (600, 1.1), (810, 2.2)])
    body = f"""
<rect width="{W}" height="420" fill="url(#halo)"/>
<rect x="40" y="24" width="34" height="34" rx="10" fill="url(#mark)"/>
<text x="57" y="47" text-anchor="middle" font-size="16" font-weight="700" fill="#04140e">S</text>
<text x="86" y="47" font-size="14" font-weight="600" letter-spacing="4" class="t">SANDEEP <tspan class="g" font-weight="400">SHARMA</tspan></text>
{nav}
<rect x="1046" y="24" width="114" height="36" rx="18" fill="url(#btn)" stroke="{GREEN}" stroke-opacity=".7"/>
<rect x="1046" y="24" width="114" height="36" rx="18" fill="none" stroke="{GREEN}" stroke-opacity=".5" filter="url(#blur8)"/>
<text x="1103" y="47" text-anchor="middle" font-size="14" font-weight="600" fill="#04140e">Let’s talk</text>
{badge(600, 110, "Building AI agents at OpenText")}
<text x="600" y="232" text-anchor="middle" font-size="86" class="h">AI That Ships</text>
<text x="600" y="282" text-anchor="middle" font-size="26" font-weight="500" class="t">Sandeep Sharma  ·  Principal AI Engineer</text>
{tl}
<g>{globe(600, 800, 420, rot=1.9, tilt=0.38, n=20000, clip_y=h-30, shell=1400)}</g>
{beams}
<rect x="0" y="{h-70}" width="{W}" height="70" fill="url(#fadeb)"/>
<rect x="{W*0.12}" y="{h-26}" width="{W*0.76}" height="3" rx="1.5" fill="url(#edge)"/>
<rect x="{W*0.12}" y="{h-29}" width="{W*0.76}" height="9" rx="4" fill="url(#edge)" opacity=".7" filter="url(#blur8)"/>
"""
    extra = GLOBE_DEFS + f"""
<linearGradient id="mark" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#b9ffe6"/><stop offset=".5" stop-color="{GREEN}"/><stop offset="1" stop-color="#0b7a58"/></linearGradient>
<linearGradient id="btn" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6faf8"/><stop offset="1" stop-color="#c9d6d1"/></linearGradient>
<linearGradient id="fadeb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}"/></linearGradient>"""
    css = TWINKLE_CSS + """
.tag { opacity: 0; animation: cycle 9s infinite; } .tag0 { opacity: 1; } .tag1 { animation-delay: 3s; } .tag2 { animation-delay: 6s; }
@keyframes cycle { 0%, 30% { opacity: 1; } 34%, 100% { opacity: 0; } }
.beam { animation: beam 3.3s ease-in-out infinite; opacity: 0; }
@keyframes beam { 0% { transform: translateY(-40px); opacity: 0; } 30% { opacity: .9; } 100% { transform: translateY(60px); opacity: 0; } }"""
    return svg(h, body, extra, css)


# --------------------------------------------------------------------------
# 2. section header (badge + gradient title)
# --------------------------------------------------------------------------
def header(label: str, title: str, icon: str = "star", violet: bool = False) -> str:
    h = 150
    glow = "#8b6cff" if violet else GREEN
    body = f"""
<ellipse cx="600" cy="0" rx="420" ry="90" fill="{glow}" opacity=".12" filter="url(#blur20)"/>
{badge(600, 22, label, icon, violet)}
<text x="600" y="118" text-anchor="middle" font-size="50" class="h">{escape(title)}</text>"""
    return svg(h, body)


# --------------------------------------------------------------------------
# 3. at a glance: globe + stat list
# --------------------------------------------------------------------------
def glance() -> str:
    h = 460
    stats = [("10+", "Years in data & AI"), ("6", "Companies"), ("15+", "Markets forecast"),
             ("82%", "Forecast accuracy"), ("<2 min", "To cited answers")]
    rows = []
    for i, (num, lab) in enumerate(stats):
        y = 92 + i * 72
        op = [1, 1, 1, .75, .5][i]
        rows.append(f'<g opacity="{op}">'
                    f'<text x="700" y="{y}" font-size="38" font-weight="500" class="t" letter-spacing="-1">{escape(num)}</text>'
                    f'<text x="850" y="{y}" font-size="24" class="g">{escape(lab)}</text>'
                    f'<line x1="700" y1="{y+24}" x2="1150" y2="{y+24}" stroke="rgba(255,255,255,.08)"/></g>')
    body = f"""
<g>{globe(360, 230, 200, rot=0.9, tilt=0.12)}</g>
<rect x="660" y="30" width="520" height="400" fill="url(#shade)"/>
{''.join(rows)}"""
    extra = GLOBE_DEFS + f'<linearGradient id="shade" x1="0" x2="1"><stop offset="0" stop-color="{BG}" stop-opacity="0"/><stop offset=".2" stop-color="{BG}" stop-opacity=".6"/></linearGradient>'
    return h, body, extra, TWINKLE_CSS


# --------------------------------------------------------------------------
# 4. work table
# --------------------------------------------------------------------------
PROJECTS = [
    ("A", "#4dd8ff", "archgen", "Diagram → access plan → Terraform", "Terraform · AWS · GCP", "2026", "Open source", "Cloud & DevOps"),
    ("M", "#1fe0a0", "api-to-mcp", "OpenAPI spec → self-verified MCP server", "LangGraph · MCP", "2026", "Open source", "Agentic AI"),
    ("D", "#5ee08a", "Decarbonisation platform", "Mavarick · ranked, cited recommendations", "GPT-4o · RAG", "2026", "Shipped", "GenAI"),
    ("F", "#3aa0ff", "Demand forecasting", "PepsiCo · 15+ markets", "XGBoost · LSTM", "2025", "Shipped", "Forecasting"),
    ("R", "#ff8a3d", "Fire-safety RAG chatbot", "Johnson Controls · logs & inventory", "Mistral 7B · LoRA", "2023", "Shipped", "RAG"),
    ("S", "#f5c542", "Document summarisation", "Johnson Controls · inspection reports", "BART · BERT", "2023", "Shipped", "NLP"),
    ("C", "#8f7bff", "Customer insight NLP", "Dell · root-cause of dissatisfaction", "BERT · LDA", "2021", "Shipped", "NLP"),
]


def work() -> str:
    rh, top = 76, 70
    h = top + 56 + rh * len(PROJECTS) + 40
    fx, fy, fw, fh = 30, 40, W - 60, h - 60
    cols = [80, 520, 720, 800]
    head = "".join(f'<text x="{x}" y="{fy+52}" font-size="13" letter-spacing="2" class="m">{t}</text>'
                   for x, t in zip(cols, ["PROJECT", "STACK", "YEAR", "STATUS"]))
    head += f'<text x="{W-80}" y="{fy+52}" text-anchor="end" font-size="13" letter-spacing="2" class="m">AREA</text>'
    rows = []
    for i, (ic, col, name, sub, stack, yr, status, area) in enumerate(PROJECTS):
        y = fy + 70 + i * rh
        sw = len(status) * 8.4 + 38
        rows.append(f"""<g>
<line x1="80" y1="{y}" x2="{W-80}" y2="{y}" stroke="rgba(255,255,255,.08)"/>
<circle cx="97" cy="{y+38}" r="18" fill="{col}"/><circle cx="97" cy="{y+38}" r="23" fill="{col}" opacity=".18" filter="url(#blur8)"/>
<text x="97" y="{y+43}" text-anchor="middle" font-size="14" font-weight="700" fill="{BG}">{ic}</text>
<text x="128" y="{y+33}" font-size="20" font-weight="500" class="t">{escape(name)}</text>
<text x="128" y="{y+56}" font-size="15" class="m">{escape(sub)}</text>
<text x="{cols[1]}" y="{y+44}" font-size="17" class="t">{escape(stack)}</text>
<text x="{cols[2]}" y="{y+44}" font-size="17" class="t">{yr}</text>
<rect x="{cols[3]}" y="{y+23}" width="{sw}" height="30" rx="15" fill="rgba(255,255,255,.02)" stroke="rgba(255,255,255,.14)"/>
<circle cx="{cols[3]+15}" cy="{y+38}" r="3.5" fill="{GREEN}"/><text x="{cols[3]+26}" y="{y+43}" font-size="14.5" class="t">{status}</text>
<text x="{W-98}" y="{y+44}" text-anchor="end" font-size="16" class="s">{escape(area)}</text><text x="{W-80}" y="{y+44}" text-anchor="end" font-size="16" class="m">›</text>
</g>""")
    body = frame(fx, fy, fw, fh) + head + "".join(rows)
    css = ".shine { animation: sh 4s ease-in-out infinite; } @keyframes sh { 50% { opacity: .35; } }"
    return h, body, "", css


# --------------------------------------------------------------------------
# 5. journey stepper
# --------------------------------------------------------------------------
JOURNEY = [  # period, mono, organisation, role, chips, kind
    ("2012 – 2016", "BT", "BTech, Electrical Engineering", "Education · India", ["Engineering", "Problem solving"], "edu"),
    ("2016 – 2019", "TCS", "Tata Consultancy Services", "Data Scientist & Analyst", ["Chatbots", "Anomaly detection", "SVM"], "work"),
    ("2019 – 2020", "MTU", "MTU Cork, Ireland", "MSc Data Science & Analytics", ["Machine learning", "Analytics"], "edu"),
    ("2020 – 2022", "D", "Dell Technologies", "Senior Data Analyst & Scientist", ["BERT", "LDA", "BiLSTM"], "work"),
    ("2022 – 2024", "JCI", "Johnson Controls", "Data Scientist & Analyst", ["RAG", "Mistral 7B", "BART"], "work"),
    ("2024 – 2026", "P", "PepsiCo", "Supply Chain Data Scientist", ["Forecasting", "XGBoost", "LoRA"], "work"),
    ("2026", "M", "Mavarick", "Lead AI Engineer", ["GPT-4o", "RAG", "FastAPI"], "work"),
    ("2026 – Now", "OT", "OpenText", "Principal AI Engineer", ["AI agents", "Agentic workflows", "MCP"], "now"),
]
VIOLET = "#8b6cff"


def _tw(text: str, size: float) -> float:
    """Rough text width for the system sans font."""
    return sum((0.33 if c in " .,·'il" else 0.62 if c.isupper() else 0.55) for c in text) * size


def journey() -> tuple:
    cw, chh, gap, top = 500, 134, 88, 40
    cx = W / 2
    h = top + gap * (len(JOURNEY) - 1) + chh + 40
    parts = [
        f'<rect x="{cx-1.5}" y="{top}" width="3" height="{h-top-40}" rx="1.5" fill="url(#spine)"/>',
        f'<rect x="{cx-5}" y="{top}" width="10" height="{h-top-40}" rx="5" fill="url(#spine)" opacity=".35" filter="url(#blur8)"/>',
        f'<rect x="{cx-1.5}" y="{top}" width="3" height="80" rx="1.5" fill="#b9ffe6" class="flow"/>',
    ]
    grads = []
    for i, (period, mono, org, role, chips, kind) in enumerate(JOURNEY):
        left = i % 2 == 0
        y = top + i * gap
        x = cx - 48 - cw if left else cx + 48
        acc = VIOLET if kind == "edu" else GREEN
        gid = f"cg{i}"
        grads.append(
            f'<linearGradient id="{gid}" x1="{1 if left else 0}" y1="0" x2="{0 if left else 1}" y2="1">'
            f'<stop offset="0" stop-color="{acc}" stop-opacity=".75"/><stop offset=".45" stop-color="{acc}" stop-opacity=".12"/>'
            f'<stop offset="1" stop-color="#ffffff" stop-opacity=".06"/></linearGradient>'
            f'<radialGradient id="{gid}f" cx="{1 if left else 0}" cy="0" r="1"><stop offset="0" stop-color="{acc}" stop-opacity=".16"/>'
            f'<stop offset=".6" stop-color="{acc}" stop-opacity="0"/></radialGradient>')
        # connector + node
        nx = cx
        ny = y + 38
        cxs = x + cw if left else x
        parts.append(f'<line x1="{cxs}" y1="{ny}" x2="{nx}" y2="{ny}" stroke="{acc}" stroke-opacity=".45" stroke-dasharray="3 4"/>')
        if kind == "now":
            parts.append(f'<circle cx="{nx}" cy="{ny}" r="16" fill="{GREEN}" opacity=".35" filter="url(#blur8)" class="pulse"/>'
                         f'<circle cx="{nx}" cy="{ny}" r="9" fill="{GREEN}"/><circle cx="{nx}" cy="{ny}" r="4" fill="#eafff6"/>')
        else:
            parts.append(f'<circle cx="{nx}" cy="{ny}" r="8" fill="{BG}" stroke="{acc}" stroke-width="2.5"/>'
                         f'<circle cx="{nx}" cy="{ny}" r="3" fill="{acc}"/>')
        # card
        parts.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{chh}" rx="20" fill="url(#{gid})"/>'
                     f'<rect x="{x+1}" y="{y+1}" width="{cw-2}" height="{chh-2}" rx="19" fill="#090d10"/>'
                     f'<rect x="{x+1}" y="{y+1}" width="{cw-2}" height="{chh-2}" rx="19" fill="url(#{gid}f)"/>')
        # monogram tile
        tx, ty = x + 22, y + 22
        parts.append(f'<rect x="{tx}" y="{ty}" width="48" height="48" rx="13" fill="{acc}" fill-opacity=".16" stroke="{acc}" stroke-opacity=".45"/>'
                     f'<text x="{tx+24}" y="{ty+30}" text-anchor="middle" font-size="{15 if len(mono) < 3 else 13}" font-weight="700" fill="{acc}" letter-spacing=".5">{mono}</text>')
        # titles
        parts.append(f'<text x="{tx+64}" y="{ty+20}" font-size="20" font-weight="600" class="t">{escape(org)}</text>'
                     f'<text x="{tx+64}" y="{ty+43}" font-size="15" fill="{acc}">{escape(role)}</text>')
        # period pill (top-right)
        pw = _tw(period, 12.5) + 24
        px = x + cw - 18 - pw
        if kind == "now":
            parts.append(f'<rect x="{px}" y="{y+18}" width="{pw}" height="26" rx="13" fill="{GREEN}" fill-opacity=".9"/>'
                         f'<text x="{px+pw/2}" y="{y+35.5}" text-anchor="middle" font-size="12.5" font-weight="700" fill="{BG}">{escape(period)}</text>')
        else:
            parts.append(f'<rect x="{px}" y="{y+18}" width="{pw}" height="26" rx="13" fill="rgba(255,255,255,.04)" stroke="rgba(255,255,255,.14)"/>'
                         f'<text x="{px+pw/2}" y="{y+35.5}" text-anchor="middle" font-size="12.5" class="s">{escape(period)}</text>')
        # chips
        chx = x + 22
        for c in chips:
            cwid = _tw(c, 13) + 22
            parts.append(f'<rect x="{chx}" y="{y+chh-46}" width="{cwid}" height="26" rx="13" fill="{acc}" fill-opacity=".07" stroke="{acc}" stroke-opacity=".3"/>'
                         f'<text x="{chx+cwid/2}" y="{y+chh-28.5}" text-anchor="middle" font-size="13" fill="#d9f5ea">{escape(c)}</text>')
            chx += cwid + 8
    extra = "".join(grads) + (f'<linearGradient id="spine" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{VIOLET}" stop-opacity=".7"/>'
                              f'<stop offset=".3" stop-color="{GREEN}" stop-opacity=".5"/><stop offset="1" stop-color="{GREEN}"/></linearGradient>')
    css = f""".pulse {{ animation: p 2.2s ease-in-out infinite; }} @keyframes p {{ 50% {{ opacity: .1; }} }}
.flow {{ opacity: 0; animation: flow 4s linear infinite; }} @keyframes flow {{ 0% {{ opacity: 0; transform: translateY(0); }} 10% {{ opacity: .9; }} 90% {{ opacity: .9; }} 100% {{ opacity: 0; transform: translateY({h-top-160}px); }} }}"""
    return h, "\n".join(parts), extra, css


# --------------------------------------------------------------------------
# 6. bento: what I do
# --------------------------------------------------------------------------
def bento() -> str:
    h = 640
    g = 16
    cards = [  # x, y, w, h, gradient centre (fx, fy), title, text, art
        (20, 20, 470, 290, (1, 1), "GenAI & RAG Pipelines", "LLM reasoning, vector search and grounded citations.", "docs"),
        (20 + 470 + g, 20, W - 40 - 470 - g, 290, (0.3, 1.1), "Agentic Workflows & MCP", "Agents that plan, call tools, verify and self-repair.", "agent"),
        (20, 20 + 290 + g, 574, 290, (0.9, 0), "MLOps & Production", "FastAPI, caching, retries, CI/CD on AWS and Azure.", "bars"),
        (20 + 574 + g, 20 + 290 + g, W - 40 - 574 - g, 290, (0, 0), "Validation & Guardrails", "Rule engines and evals before anything reaches users.", "checks"),
    ]
    grads, parts = [], []
    for i, (x, y, w, hh, (fx, fy), title, text, art) in enumerate(cards):
        grads.append(f'<radialGradient id="bg{i}" cx="{fx}" cy="{fy}" r="1" gradientUnits="objectBoundingBox">'
                     f'<stop offset="0" stop-color="{GREEN}" stop-opacity=".55"/><stop offset=".55" stop-color="{GREEN}" stop-opacity=".06"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>')
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{hh}" rx="22" fill="#070b0c" stroke="rgba(255,255,255,.08)"/>'
                     f'<rect x="{x}" y="{y}" width="{w}" height="{hh}" rx="22" fill="url(#bg{i})"/>'
                     f'<rect x="{x}" y="{y}" width="{w}" height="{hh}" rx="22" fill="url(#dots)" opacity=".35"/>')
        ax, ay = x + w / 2, y + 95
        if art == "docs":
            for k, (dx, rotd) in enumerate([(-55, -10), (0, 0), (55, 10)]):
                parts.append(f'<g transform="rotate({rotd} {ax+dx} {ay})"><rect x="{ax+dx-42}" y="{ay-55}" width="84" height="108" rx="12" fill="{GREEN}" fill-opacity=".14" stroke="{GREEN}" stroke-opacity=".5"/>'
                             + "".join(f'<rect x="{ax+dx-28}" y="{ay-38+j*10}" width="56" height="3" rx="1.5" fill="#b9ffe6" opacity=".5"/>' for j in range(4)) + '</g>')
            parts.append(f'<circle cx="{ax}" cy="{ay-75}" r="4" fill="#fff" class="pulse"/>')
        elif art == "agent":
            sx, sy = x + w - 230, y + 130
            parts.append(f'<rect x="{sx+50}" y="{sy}" width="150" height="104" rx="14" fill="{GREEN}" fill-opacity=".14" stroke="{GREEN}" stroke-opacity=".6"/>'
                         f'<text x="{sx+182}" y="{sy+88}" text-anchor="end" font-size="26" font-weight="700" fill="#dfffee">AI</text>'
                         f'<g class="scan"><circle cx="{sx+40}" cy="{sy+40}" r="28" fill="{BG}" fill-opacity=".7" stroke="{GREEN}" stroke-width="4"/>'
                         f'<text x="{sx+40}" y="{sy+49}" text-anchor="middle" font-size="24" class="t">+</text></g>')
        elif art == "bars":
            hs = [36, 50, 78, 100, 58, 44, 40]
            for k, hp in enumerate(hs):
                bh = 130 * hp / 100
                parts.append(f'<rect x="{ax-95+k*28}" y="{ay+60-bh}" width="20" height="{bh}" rx="4" fill="{GREEN}" fill-opacity=".25" stroke="{GREEN}" stroke-opacity=".6" class="bar" style="animation-delay:{k*0.15:.2f}s;transform-origin:{ax-85+k*28}px {ay+60}px"/>')
            parts.append(f'<rect x="{ax-30}" y="{ay+70}" width="60" height="24" rx="12" fill="{BG}" stroke="{GREEN}" stroke-opacity=".6"/><text x="{ax}" y="{ay+86}" text-anchor="middle" font-size="12" fill="#dfffee">+82%</text>')
        elif art == "checks":
            for k in range(4):
                warn = k == 3
                c = "#f5c542" if warn else GREEN
                parts.append(f'<rect x="{ax-110}" y="{ay-60+k*38}" width="220" height="28" rx="8" fill="{c}" fill-opacity=".12" stroke="{c}" stroke-opacity=".5"/>'
                             f'<text x="{ax+96}" y="{ay-41+k*38}" text-anchor="end" font-size="15" font-weight="700" fill="{c}">{"!" if warn else "✓"}</text>')
        parts.append(f'<text x="{x+26}" y="{y+hh-58}" font-size="28" font-weight="500" class="t">{escape(title)}</text>'
                     f'<text x="{x+26}" y="{y+hh-30}" font-size="17" class="s">{escape(text)}</text>')
    extra = "".join(grads) + '<pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#fff" opacity=".25"/></pattern>'
    css = """.pulse { animation: p 2s infinite; } @keyframes p { 50% { opacity: .3; } }
.scan { animation: scan 5s ease-in-out infinite; } @keyframes scan { 50% { transform: translate(30px, 12px); } }
.bar { animation: grow 3.5s ease-in-out infinite alternate; } @keyframes grow { from { transform: scaleY(.55); } }"""
    return h, "\n".join(parts), extra, css


# --------------------------------------------------------------------------
# 7. contact card (with photo)
# --------------------------------------------------------------------------
def photo_data_uri() -> str:
    from PIL import Image
    src = ROOT.parent / "sandeep_sharma" / "images" / "about.jpeg"
    if not src.exists():
        src = ROOT / "assets" / "photo-source.jpeg"
    im = Image.open(src).convert("RGB")
    w, h = im.size
    side = int(min(w, h) * 0.62)
    cx, cy = int(w * 0.54), int(h * 0.36)
    box = (max(0, cx - side // 2), max(0, cy - side // 2), max(0, cx - side // 2) + side, max(0, cy - side // 2) + side)
    im = im.crop(box).resize((300, 300), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def contact() -> str:
    h = 340
    uri = photo_data_uri()
    body = f"""
<rect x="20" y="20" width="{W-40}" height="{h-40}" rx="28" fill="#070b0c" stroke="rgba(255,255,255,.08)"/>
<rect x="20" y="20" width="{W-40}" height="{h-40}" rx="28" fill="url(#ctag)"/>
<rect x="20" y="20" width="{W-40}" height="{h-40}" rx="28" fill="url(#dots)" opacity=".3"/>
{badge(170, 60, "Open to conversations", "dot")}
<text x="70" y="158" font-size="44" class="h">Let’s build something</text>
<text x="70" y="208" font-size="44" class="h">that ships.</text>
<text x="70" y="250" font-size="16" class="s">Agentic AI, RAG in production, MCP, speaking and consulting. Or cricket.</text>
<circle cx="930" cy="170" r="122" fill="{GREEN}" opacity=".25" filter="url(#blur20)"/>
<image href="{uri}" x="815" y="55" width="230" height="230" clip-path="url(#round)" preserveAspectRatio="xMidYMid slice"/>
<circle cx="930" cy="170" r="115" fill="none" stroke="{GREEN}" stroke-opacity=".55" stroke-width="1.5"/>
<rect x="845" y="268" width="170" height="32" rx="16" fill="{BG}" fill-opacity=".9" stroke="rgba(255,255,255,.14)"/>
<text x="930" y="289" text-anchor="middle" font-size="13" class="t">🏏 Cricket · 🏓 Table tennis</text>"""
    extra = f"""<radialGradient id="ctag" cx="0" cy="0" r="1"><stop offset="0" stop-color="{GREEN}" stop-opacity=".55"/><stop offset=".45" stop-color="{GREEN}" stop-opacity=".08"/><stop offset=".7" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#fff" opacity=".25"/></pattern>
<clipPath id="round"><circle cx="930" cy="170" r="115"/></clipPath>"""
    return h, body, extra, ""


def section(label: str, title: str, icon: str, content: tuple) -> str:
    """Header (badge + gradient title) and content drawn as one image."""
    ch, cbody, cextra, ccss = content
    hh = 150
    glow = GREEN
    head = f"""
<ellipse cx="600" cy="0" rx="420" ry="90" fill="{glow}" opacity=".12" filter="url(#blur20)"/>
{badge(600, 26, label, icon)}
<text x="600" y="122" text-anchor="middle" font-size="50" class="h">{escape(title)}</text>"""
    return svg(hh + ch, head + f'<g transform="translate(0,{hh})">{cbody}</g>', cextra, ccss)


def category(label: str, n: int) -> str:
    """Small pill label for a tech-stack category, e.g. 'GenAI & Agents · 9'."""
    w = 52 + len(label) * 10.2 + 40
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="48" viewBox="0 0 {w:.0f} 48" font-family="{FONT}">
<defs><linearGradient id="b" x1="0" x2="1"><stop offset="0" stop-color="{GREEN}" stop-opacity=".22"/><stop offset="1" stop-color="{GREEN}" stop-opacity=".04"/></linearGradient></defs>
<rect x=".5" y=".5" width="{w-1:.0f}" height="47" rx="23.5" fill="#0a0f12" stroke="{GREEN}" stroke-opacity=".35"/>
<rect x=".5" y=".5" width="{w-1:.0f}" height="47" rx="23.5" fill="url(#b)"/>
<circle cx="26" cy="24" r="5" fill="{GREEN}"/><circle cx="26" cy="24" r="9" fill="{GREEN}" opacity=".25"/>
<text x="44" y="30" font-size="17" font-weight="600" fill="{TEXT}">{escape(label)}</text>
<text x="{w-22:.0f}" y="30" text-anchor="end" font-size="15" fill="{GREEN}">{n}</text>
</svg>"""


def divider() -> str:
    h = 40
    body = f'<rect width="{W}" height="{h}" fill="{BG}"/><rect x="{W*0.15}" y="18" width="{W*0.7}" height="2" rx="1" fill="url(#edge)"/><rect x="{W*0.15}" y="15" width="{W*0.7}" height="8" rx="4" fill="url(#edge)" opacity=".6" filter="url(#blur8)"/>'
    return svg(h, body).replace(f'<rect width="{W}" height="{h}" rx="24" fill="{BG}"/>', "")


def main() -> None:
    files = {
        "hero.svg": hero(),
        "h-about.svg": header("About me", "Agentic AI & GenAI Enthusiast.", "shield"),
        "glance.svg": section("At a glance", "Systems that Outperform the Demo.", "bolt", glance()),
        "work.svg": section("Selected work", "Real Problems. Shipped Systems.", "star", work()),
        "journey.svg": section("My journey", "From Engineering to Agentic AI.", "bolt", journey()),
        "services.svg": section("What I do", "AI Systems Built for Production", "star", bento()),
        "contact.svg": svg(*contact()),
        "divider.svg": divider(),
        "h-stack.svg": header("Tech stack", "My Stack, by Category.", "shield"),
        **{f"cat-{k}.svg": category(lbl, n) for k, lbl, n in [
            ("lang", "Languages & Data", 11), ("ml", "ML & Deep Learning", 5), ("genai", "GenAI & Agents", 9),
            ("cloud", "Cloud & MLOps", 13), ("bi", "Analytics & BI", 3)]},
        "h-stats.svg": header("GitHub analytics", "Shipping, Every Day.", "bolt"),
    }
    for stale in ("about.svg", "bento.svg"):
        (OUT / stale).unlink(missing_ok=True)
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
        print(f"{name:16s} {len(content)/1024:7.1f} KB")


if __name__ == "__main__":
    main()
