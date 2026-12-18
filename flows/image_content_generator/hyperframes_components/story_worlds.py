"""Full-Bleed 2D Narrative Story World Engine for HyperFrames.

Builds documentary-grade 1080x1920 2D vector scenes inspired by top viral geography,
history, nature, and science explainers:
- Animated full-screen environments (`world_theme`): daylight ocean, dusk moonlit river,
  top-down jungle coastline, continent map canvas, deep space horizon, earth cutaway,
  and daylight editorial stage.
- Curated articulated action props (`prop_rig`) + real continent SVG silhouettes.
- Safe sanitized Gemini-authored custom SVG overlays (`custom_svg_layers`).
- Integrated measurement widgets: dashed callout pills (`60 km`), vertical rulers (`4 m`),
  animated counters (`1 min -> 37 min`), map tags, and parting intro clouds.
"""

from __future__ import annotations

import json
import re

# Simplified clean SVG continent outlines mapped cleanly into 1080x1920 center canvas (x: 110..970, y: 520..1620)
CONTINENT_PATHS: dict[str, dict[str, str]] = {
    "south_america": {
        "viewBox": "0 0 1080 1920",
        "path": (
            "M 275,650 L 345,620 L 420,635 L 495,685 L 590,715 L 705,775 L 835,845 "
            "L 925,920 L 940,1010 L 895,1120 L 820,1215 L 745,1295 L 675,1375 "
            "L 585,1475 L 520,1595 L 485,1680 L 445,1725 L 405,1715 L 385,1625 "
            "L 395,1510 L 365,1395 L 345,1265 L 305,1145 L 245,1035 L 210,945 "
            "L 195,840 L 220,730 L 250,675 Z"
        ),
        "spine": "M 272,675 C 240,810 250,945 315,1115 C 365,1245 385,1425 412,1695",
        "river": "M 285,885 Q 430,875 565,865 Q 720,855 865,850",
    },
    "north_america": {
        "viewBox": "0 0 1080 1920",
        "path": (
            "M 145,700 L 245,645 L 385,610 L 545,625 L 710,665 L 835,735 "
            "L 880,825 L 810,925 L 725,985 L 645,1065 L 580,1155 L 515,1245 "
            "L 495,1350 L 545,1445 L 575,1525 L 520,1555 L 435,1475 L 365,1355 "
            "L 295,1235 L 245,1105 L 185,955 L 135,815 Z"
        ),
        "spine": "M 245,695 C 275,830 305,980 355,1160 C 405,1295 455,1405 510,1495",
        "river": "M 425,845 Q 510,975 545,1135 Q 565,1215 585,1285",
    },
    "africa": {
        "viewBox": "0 0 1080 1920",
        "path": (
            "M 260,670 L 395,640 L 560,655 L 705,710 L 795,815 L 885,935 "
            "L 915,1025 L 845,1135 L 765,1245 L 715,1385 L 645,1535 L 565,1635 "
            "L 485,1625 L 435,1515 L 415,1375 L 395,1235 L 325,1125 L 215,1065 "
            "L 175,955 L 190,820 L 225,720 Z"
        ),
        "spine": "M 735,885 C 765,1010 735,1155 685,1320",
        "river": "M 615,1145 Q 635,965 625,795 Q 615,720 600,665",
    },
    "europe": {
        "viewBox": "0 0 1080 1920",
        "path": (
            "M 215,1245 L 295,1125 L 385,1035 L 445,905 L 525,765 L 635,695 "
            "L 765,735 L 855,845 L 885,995 L 845,1145 L 765,1255 L 655,1305 "
            "L 545,1355 L 455,1395 L 345,1425 L 245,1395 L 195,1325 Z"
        ),
        "spine": "M 425,1185 Q 545,1145 695,1165",
        "river": "M 395,1085 Q 545,1125 765,1175",
    },
    "world_globe": {
        "viewBox": "0 0 1080 1920",
        "path": (
            "M 215,845 L 295,785 L 365,815 L 385,925 L 335,1015 L 265,985 Z "
            "M 345,1045 L 415,1065 L 445,1175 L 395,1325 L 345,1275 L 325,1135 Z "
            "M 515,795 L 655,765 L 835,815 L 915,915 L 855,1045 L 745,1075 L 635,1015 L 545,935 Z "
            "M 525,995 L 625,1025 L 655,1165 L 595,1285 L 535,1235 L 495,1095 Z "
            "M 765,1175 L 865,1185 L 885,1265 L 795,1285 Z"
        ),
        "spine": "M 345,1065 L 375,1295",
        "river": "M 310,910 Q 490,820 695,905",
    },
}


def sanitize_svg_fragment(svg_str: str) -> str:
    """Strips dangerous tags/attributes from model-generated SVG layers."""
    if not isinstance(svg_str, str) or not svg_str.strip():
        return ""
    cleaned = svg_str.strip()
    cleaned = re.sub(r"<\s*script[^>]*>.*?<\s*/\s*script\s*>", "", cleaned, flags=re.I | re.S)
    cleaned = re.sub(r"<\s*foreignObject[^>]*>.*?<\s*/\s*foreignObject\s*>", "", cleaned, flags=re.I | re.S)
    cleaned = re.sub(r"<\s*(iframe|object|embed|link|meta|style)[^>]*>.*?<\s*/\s*\1\s*>", "", cleaned, flags=re.I | re.S)
    cleaned = re.sub(r"\s+on[a-z]+\s*=\s*(['\"]).*?\1", "", cleaned, flags=re.I | re.S)
    cleaned = re.sub(r"(?:javascript|data:text/html)\s*:", "", cleaned, flags=re.I)
    cleaned = re.sub(r"https?://[^\s'\">]+", "", cleaned, flags=re.I)
    if "<" not in cleaned or ">" not in cleaned:
        return ""
    return cleaned


def _world_defs_and_bg_js(theme: str, accent: str, seed: int) -> str:
    """Builds 100% full-bleed animated SVG background environment inside `worldG`."""
    if theme == "ocean_day":
        return f"""
  const rand = mulberry32({seed});
  const skyG = el("linearGradient", {{ id: "sw_sky", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#1d5fa7" }}, skyG);
  el("stop", {{ offset: "55%", "stop-color": "#5aa5e8" }}, skyG);
  el("stop", {{ offset: "100%", "stop-color": "#9cd2f7" }}, skyG);
  const seaG = el("linearGradient", {{ id: "sw_sea", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#4f8d85" }}, seaG);
  el("stop", {{ offset: "45%", "stop-color": "#3d7a72" }}, seaG);
  el("stop", {{ offset: "100%", "stop-color": "#245750" }}, seaG);

  const bgL = el("g", {{ id: "sw-env" }}, worldG);
  el("rect", {{ x: -120, y: -120, width: 1320, height: 1120, fill: "url(#sw_sky)" }}, bgL);
  // Soft distant coast
  el("path", {{ d: "M-80,960 Q180,925 460,955 T1160,960 L1160,985 L-80,985 Z", fill: "#285e2a", opacity: "0.85" }}, bgL);
  // Sun halo
  el("circle", {{ cx: 290, cy: 360, r: 220, fill: "#fef3c7", opacity: "0.22", filter: "url(#soft_glow)" }}, bgL);
  // Drifting fluffy clouds
  const clouds = [];
  for (let i = 0; i < 6; i++) {{
    const cx = 120 + i * 210, cy = 440 + (i % 3) * 145;
    const cg = el("g", {{ opacity: (0.28 + (i % 3) * 0.14).toFixed(2) }}, bgL);
    el("ellipse", {{ cx, cy, rx: 140 + (i % 2) * 55, ry: 48, fill: "#ffffff", filter: "url(#soft_glow)" }}, cg);
    el("ellipse", {{ cx: cx + 65, cy: cy - 18, rx: 95, ry: 40, fill: "#ffffff", filter: "url(#soft_glow)" }}, cg);
    clouds.push({{ cg, dx: (i % 2 === 0 ? 75 : -65) }});
  }}
  clouds.forEach((c, i) => tl.fromTo(c.cg, {{ x: 0 }}, {{ x: c.dx, duration: dur, ease: "none" }}, 0));

  // Full ocean lower half
  el("rect", {{ x: -120, y: 955, width: 1320, height: 1100, fill: "url(#sw_sea)" }}, bgL);
  el("line", {{ x1: -120, y1: 958, x2: 1200, y2: 958, stroke: "#b7e4dc", "stroke-width": 4, opacity: "0.55" }}, bgL);
  const ripples = [];
  for (let r = 0; r < 14; r++) {{
    const ry = 995 + r * 64;
    const rp = el("path", {{
      d: `M-120,${{ry}} Q180,${{ry - 14}} 480,${{ry}} T1200,${{ry}}`,
      fill: "none", stroke: "#86cbc1", "stroke-width": 2.4, opacity: (0.34 - r * 0.012).toFixed(2)
    }}, bgL);
    ripples.push({{ rp, dx: r % 2 === 0 ? 48 : -48 }});
  }}
  ripples.forEach((r, idx) => tl.fromTo(r.rp, {{ x: 0 }}, {{ x: r.dx, duration: 2.8, yoyo: true, repeat: 2, ease: "sine.inOut" }}, (idx % 4) * 0.12));
"""

    if theme == "dusk_river":
        return f"""
  const rand = mulberry32({seed});
  const dSky = el("linearGradient", {{ id: "sw_dusk", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#1a0e3d" }}, dSky);
  el("stop", {{ offset: "52%", "stop-color": "#55256b" }}, dSky);
  el("stop", {{ offset: "85%", "stop-color": "#d46a64" }}, dSky);
  el("stop", {{ offset: "100%", "stop-color": "#f6b07f" }}, dSky);
  const dMoon = el("radialGradient", {{ id: "sw_moon", cx: "42%", cy: "38%", r: "60%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#fffbeb" }}, dMoon);
  el("stop", {{ offset: "70%", "stop-color": "#ded3a6" }}, dMoon);
  el("stop", {{ offset: "100%", "stop-color": "#a89f78" }}, dMoon);
  const dWat = el("linearGradient", {{ id: "sw_dwat", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#6a3a47" }}, dWat);
  el("stop", {{ offset: "55%", "stop-color": "#4f2a36" }}, dWat);
  el("stop", {{ offset: "100%", "stop-color": "#2f1922" }}, dWat);

  const bgL = el("g", {{ id: "sw-env" }}, worldG);
  el("rect", {{ x: -120, y: -120, width: 1320, height: 1120, fill: "url(#sw_dusk)" }}, bgL);
  // Glowing moon
  const moonG = el("g", {{}}, bgL);
  el("circle", {{ cx: 540, cy: 675, r: 240, fill: "#fde68a", opacity: "0.22", filter: "url(#soft_glow)" }}, moonG);
  el("circle", {{ cx: 540, cy: 675, r: 158, fill: "url(#sw_moon)" }}, moonG);
  tl.fromTo(moonG, {{ y: 12 }}, {{ y: -14, duration: dur, ease: "sine.inOut" }}, 0);
  // Dusk cloud wisps
  const c1 = el("ellipse", {{ cx: 790, cy: 520, rx: 320, ry: 28, fill: "#281442", opacity: "0.38" }}, bgL);
  const c2 = el("ellipse", {{ cx: 290, cy: 615, rx: 280, ry: 24, fill: "#281442", opacity: "0.32" }}, bgL);
  tl.fromTo(c1, {{ x: 0 }}, {{ x: -90, duration: dur, ease: "none" }}, 0);
  tl.fromTo(c2, {{ x: 0 }}, {{ x: 85, duration: dur, ease: "none" }}, 0);
  // Riverbank forest silhouettes framing horizon
  el("path", {{ d: "M-80,970 L-80,740 Q55,705 140,765 Q235,760 285,815 Q355,845 415,905 L445,970 Z", fill: "#1d1433" }}, bgL);
  el("path", {{ d: "M1160,970 L1160,720 Q1010,705 925,775 Q835,785 785,845 Q710,875 645,920 L620,970 Z", fill: "#1d1433" }}, bgL);
  // Foreground dusk river
  el("rect", {{ x: -120, y: 955, width: 1320, height: 1100, fill: "url(#sw_dwat)" }}, bgL);
  // Shimmering moon reflection lines
  const refl = [];
  for (let i = 0; i < 8; i++) {{
    const w = 135 - i * 11;
    const rl = el("rect", {{ x: 540 - w / 2, y: 985 + i * 26, width: w, height: 8, rx: 4, fill: "#f6c9a5", opacity: (0.42 - i * 0.04).toFixed(2) }}, bgL);
    refl.push({{ rl, dx: (i % 2 === 0 ? 14 : -14) }});
  }}
  refl.forEach((r, i) => tl.fromTo(r.rl, {{ x: -r.dx }}, {{ x: r.dx, duration: 1.6, yoyo: true, repeat: 3, ease: "sine.inOut" }}, i * 0.08));
"""

    if theme == "topdown_coast_river":
        return f"""
  const rand = mulberry32({seed});
  const seaG = el("linearGradient", {{ id: "sw_topsea", x1: "0%", y1: "0%", x2: "100%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#0e4370" }}, seaG);
  el("stop", {{ offset: "55%", "stop-color": "#1d6ba1" }}, seaG);
  el("stop", {{ offset: "100%", "stop-color": "#124c78" }}, seaG);

  const bgL = el("g", {{ id: "sw-env" }}, worldG);
  el("rect", {{ x: -120, y: -120, width: 1320, height: 2160, fill: "url(#sw_topsea)" }}, bgL);
  // Subtle caustic loops in the ocean
  const caustics = el("g", {{ opacity: "0.22" }}, bgL);
  for (let i = 0; i < 16; i++) {{
    const cx = 560 + rand() * 520, cy = 80 + rand() * 1780;
    el("path", {{
      d: `M${{cx}},${{cy}} Q${{cx + 55}},${{cy - 45}} ${{cx + 105}},${{cy + 15}} T${{cx + 45}},${{cy + 95}} Z`,
      fill: "none", stroke: "#7dd3fc", "stroke-width": 4
    }}, caustics);
  }}
  tl.fromTo(caustics, {{ x: -24, y: 18 }}, {{ x: 24, y: -22, duration: dur, ease: "sine.inOut" }}, 0);

  // Lush jungle landmass on the left half with organic jagged coastline
  const coastPath = "M-120,-120 L610,-120 C655,140 580,310 645,495 C690,635 585,785 655,950 C715,1095 605,1275 645,1445 C685,1610 570,1780 620,2060 L-120,2060 Z";
  el("path", {{ d: coastPath, fill: "#134e1a", stroke: "#3f7d3a", "stroke-width": 7 }}, bgL);
  // Textured tree canopy circles on landmass
  const canopy = el("g", {{}}, bgL);
  const greens = ["#1b5e20", "#2e7d32", "#388e3c", "#43a047", "#144918"];
  for (let i = 0; i < 130; i++) {{
    const tx = -20 + rand() * 585;
    const ty = -20 + rand() * 1960;
    const tr = 22 + rand() * 34;
    el("circle", {{ cx: tx, cy: ty, r: tr, fill: greens[i % greens.length], opacity: "0.86" }}, canopy);
  }}
"""

    if theme == "deep_space_horizon":
        return f"""
  const rand = mulberry32({seed});
  const spG = el("linearGradient", {{ id: "sw_space", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#040714" }}, spG);
  el("stop", {{ offset: "65%", "stop-color": "#0c1736" }}, spG);
  el("stop", {{ offset: "100%", "stop-color": "#142a5c" }}, spG);
  const plG = el("radialGradient", {{ id: "sw_planet", cx: "50%", cy: "15%", r: "65%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#38bdf8" }}, plG);
  el("stop", {{ offset: "28%", "stop-color": "#1d4ed8" }}, plG);
  el("stop", {{ offset: "100%", "stop-color": "#050b1c" }}, plG);

  const bgL = el("g", {{ id: "sw-env" }}, worldG);
  el("rect", {{ x: -120, y: -120, width: 1320, height: 2160, fill: "url(#sw_space)" }}, bgL);
  const stars = [];
  for (let i = 0; i < 75; i++) {{
    const st = el("circle", {{ cx: rand() * 1080, cy: rand() * 1550, r: 1.5 + rand() * 3.2, fill: i % 6 === 0 ? "#fde047" : "#e2e8f0", opacity: (0.4 + rand() * 0.6).toFixed(2) }}, bgL);
    stars.push({{ st, d: (i % 5) * 0.35 }});
  }}
  stars.forEach(s => tl.fromTo(s.st, {{ opacity: 0.35 }}, {{ opacity: 1, duration: 1.2, yoyo: true, repeat: 3 }}, s.d));
  // Curved glowing planetary horizon at bottom
  el("circle", {{ cx: 540, cy: 2380, r: 1080, fill: "url(#sw_planet)", stroke: "#7dd3fc", "stroke-width": 8 }}, bgL);
  el("circle", {{ cx: 540, cy: 2380, r: 1110, fill: "none", stroke: "#38bdf8", "stroke-width": 26, opacity: "0.24", filter: "url(#soft_glow)" }}, bgL);
"""

    if theme == "cross_section_earth":
        return f"""
  const rand = mulberry32({seed});
  const stSky = el("linearGradient", {{ id: "sw_stsky", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#0f294a" }}, stSky);
  el("stop", {{ offset: "100%", "stop-color": "#266094" }}, stSky);

  const bgL = el("g", {{ id: "sw-env" }}, worldG);
  el("rect", {{ x: -120, y: -120, width: 1320, height: 2160, fill: "url(#sw_stsky)" }}, bgL);
  // Geological / Depth horizontal layered cross-section bands
  el("rect", {{ x: -120, y: 780, width: 1320, height: 260, fill: "#165c7d" }}, bgL);
  el("rect", {{ x: -120, y: 1040, width: 1320, height: 320, fill: "#0f3f5c" }}, bgL);
  el("rect", {{ x: -120, y: 1360, width: 1320, height: 680, fill: "#071d2e" }}, bgL);
  el("path", {{ d: "M-120,780 Q240,750 540,785 T1200,775", fill: "none", stroke: "#7dd3fc", "stroke-width": 5, opacity: "0.7" }}, bgL);
  // Flowing depth particles
  const pts = [];
  for (let i = 0; i < 24; i++) {{
    const p = el("circle", {{ cx: 60 + rand() * 960, cy: 830 + rand() * 980, r: 4 + rand() * 8, fill: i % 3 === 0 ? "{accent}" : "#bae6fd", opacity: "0.48" }}, bgL);
    pts.push({{ p, dy: -45 - rand() * 60, d: (i % 6) * 0.2 }});
  }}
  pts.forEach(p => tl.fromTo(p.p, {{ y: 0 }}, {{ y: p.dy, duration: 2.2, yoyo: true, repeat: 2, ease: "sine.inOut" }}, p.d));
"""

    if theme == "editorial_daylight":
        return f"""
  const rand = mulberry32({seed});
  const edG = el("linearGradient", {{ id: "sw_ed", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#102542" }}, edG);
  el("stop", {{ offset: "55%", "stop-color": "#1d3d66" }}, edG);
  el("stop", {{ offset: "100%", "stop-color": "#0d1b30" }}, edG);

  const bgL = el("g", {{ id: "sw-env" }}, worldG);
  el("rect", {{ x: -120, y: -120, width: 1320, height: 2160, fill: "url(#sw_ed)" }}, bgL);
  // Subtle blueprint grid lines
  const grid = el("g", {{ opacity: "0.14" }}, bgL);
  for (let gx = 0; gx <= 1080; gx += 120) el("line", {{ x1: gx, y1: 0, x2: gx, y2: 1920, stroke: "#93c5fd", "stroke-width": 2 }}, grid);
  for (let gy = 0; gy <= 1920; gy += 120) el("line", {{ x1: 0, y1: gy, x2: 1080, y2: gy, stroke: "#93c5fd", "stroke-width": 2 }}, grid);
  tl.fromTo(grid, {{ y: 0 }}, {{ y: 60, duration: dur, ease: "none" }}, 0);
  // Floating light dust
  for (let i = 0; i < 16; i++) {{
    const sp = el("circle", {{ cx: 90 + rand() * 900, cy: 380 + rand() * 1250, r: 6 + rand() * 12, fill: "{accent}", opacity: "0.24", filter: "url(#soft_glow)" }}, bgL);
    tl.fromTo(sp, {{ y: 0 }}, {{ y: -40 - rand() * 40, duration: 2.4, yoyo: true, repeat: 2, ease: "sine.inOut" }}, (i % 5) * 0.2);
  }}
"""

    # Default: continent_map (Deep bathymetric ocean canvas with shimmering current lines)
    return f"""
  const rand = mulberry32({seed});
  const mpG = el("linearGradient", {{ id: "sw_map", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#092140" }}, mpG);
  el("stop", {{ offset: "50%", "stop-color": "#114373" }}, mpG);
  el("stop", {{ offset: "100%", "stop-color": "#071b36" }}, mpG);

  const bgL = el("g", {{ id: "sw-env" }}, worldG);
  el("rect", {{ x: -120, y: -120, width: 1320, height: 2160, fill: "url(#sw_map)" }}, bgL);
  const contours = el("g", {{ opacity: "0.18" }}, bgL);
  for (let i = 0; i < 14; i++) {{
    const cx = rand() * 1080, cy = 220 + rand() * 1580;
    el("path", {{
      d: `M${{cx}},${{cy}} C${{cx + 90}},${{cy - 70}} ${{cx + 210}},${{cy + 40}} ${{cx + 120}},${{cy + 145}} C${{cx + 20}},${{cy + 185}} ${{cx - 60}},${{cy + 75}} ${{cx}},${{cy}} Z`,
      fill: "none", stroke: "#7dd3fc", "stroke-width": 3.5
    }}, contours);
  }}
  tl.fromTo(contours, {{ x: -20, y: 15 }}, {{ x: 20, y: -15, duration: dur, ease: "sine.inOut" }}, 0);
"""


def _prop_rig_js(rig: str, params: dict, accent: str) -> str:
    """Generates full-bleed articulated story rigs matching the scene action."""
    if rig == "river_delta_plume":
        return """
  // Tributary brown rivers winding from the jungle into the ocean
  const tribs = [
    "M-60,340 Q180,310 340,390 T625,360",
    "M-60,515 Q150,455 290,545 T630,575",
    "M-60,1260 Q140,1220 275,1310 T625,1275",
    "M-60,1455 Q190,1410 340,1510 T625,1525",
    "M-60,1680 Q210,1630 390,1715 T635,1735"
  ];
  tribs.forEach((d, i) => {
    el("path", { d, fill: "none", stroke: "#8a5c32", "stroke-width": 13 - (i % 2) * 3, "stroke-linecap": "round" }, worldG);
    const ring = el("circle", { cx: 630, cy: [360, 575, 1275, 1525, 1735][i], r: 22, fill: "none", stroke: "rgba(255,255,255,0.72)", "stroke-width": 3.5 }, worldG);
    tl.fromTo(ring, { scale: 0.75, opacity: 0.35, svgOrigin: `630 ${[360, 575, 1275, 1525, 1735][i]}` }, { scale: 1.25, opacity: 0.9, duration: 1.5, yoyo: true, repeat: 2 }, i * 0.2);
  });

  // Main giant river channel + mouth island
  el("path", { d: "M-80,910 Q240,940 435,980 Q535,995 645,945 L685,1035 Q540,1080 415,1035 Q210,985 -80,980 Z", fill: "#b68049", stroke: "#1f1209", "stroke-width": 7 }, worldG);
  el("path", { d: "M425,955 Q520,910 610,945 Q635,995 555,1020 Q455,1015 425,955 Z", fill: "#2e7d32" }, worldG);

  // Expanding freshwater/sediment plume pushing into the sea
  const plumeG = el("radialGradient", { id: "sw_plume", cx: "8%", cy: "50%", r: "90%" }, defs);
  el("stop", { offset: "0%", "stop-color": "#d69d5e", "stop-opacity": "0.95" }, plumeG);
  el("stop", { offset: "55%", "stop-color": "#8c7d52", "stop-opacity": "0.72" }, plumeG);
  el("stop", { offset: "100%", "stop-color": "#266996", "stop-opacity": "0" }, plumeG);
  const plume = el("path", { d: "M615,870 C740,560 980,530 1160,640 L1160,1260 C950,1360 720,1250 615,1045 Z", fill: "url(#sw_plume)" }, worldG);
  tl.fromTo(plume, { scaleX: 0.45, scaleY: 0.72, opacity: 0.55, svgOrigin: "615 960" }, { scaleX: 1.06, scaleY: 1.04, opacity: 1, duration: dur * 0.75, ease: "power2.out" }, 0);

  // Directional glowing streaks inside plume
  for (let i = 0; i < 22; i++) {
    const sy = 760 + (i % 7) * 68;
    const sx = 665 + Math.floor(i / 7) * 115;
    const dash = el("line", { x1: sx, y1: sy, x2: sx + 42, y2: sy + ((i % 3) - 1) * 18, stroke: "#f7d794", "stroke-width": 3.5, "stroke-linecap": "round", opacity: "0.65" }, worldG);
    tl.fromTo(dash, { x: 0, opacity: 0.25 }, { x: 95, opacity: 0.85, duration: 1.4, repeat: 3, ease: "power1.out" }, (i % 5) * 0.18);
  }
"""

    if rig == "ship_hoist_bucket":
        sail_tag = str(params.get("sail_symbol") or "cross").lower()
        return f"""
  // Wooden vessel bow & sails bobbing gently on ocean
  const shipG = el("g", {{ id: "sw-ship" }}, worldG);
  // Masts
  el("rect", {{ x: 640, y: 310, width: 18, height: 590, fill: "#5c3317" }}, shipG);
  el("rect", {{ x: 905, y: 220, width: 20, height: 690, fill: "#5c3317" }}, shipG);
  // Sails
  el("path", {{ d: "M475,355 Q650,335 815,355 L820,575 Q650,595 475,575 Z", fill: "#ebe5d5", stroke: "#d4ccb8", "stroke-width": 4 }}, shipG);
  el("path", {{ d: "M755,250 Q925,225 1095,250 L1095,525 Q925,545 755,525 Z", fill: "#f2ede0", stroke: "#d4ccb8", "stroke-width": 4 }}, shipG);
  {"el('path', { d: 'M638,385 L662,385 L662,435 L702,435 L702,458 L662,458 L662,535 L638,535 L638,458 L598,458 L598,435 L638,435 Z', fill: '#b91c1c' }, shipG); el('path', { d: 'M905,285 L932,285 L932,345 L978,345 L978,370 L932,370 L932,465 L905,465 L905,370 L859,370 L859,345 L905,345 Z', fill: '#b91c1c' }, shipG);" if sail_tag == "cross" else ""}
  // Sailor silhouette on deck
  const sailor = el("g", {{}}, shipG);
  el("circle", {{ cx: 530, cy: 710, r: 28, fill: "#18110c" }}, sailor);
  el("ellipse", {{ cx: 530, cy: 678, rx: 42, ry: 11, fill: "#18110c" }}, sailor);
  el("path", {{ d: "M492,750 L568,750 L556,870 L504,870 Z", fill: "#18110c" }}, sailor);
  // Wooden ship hull
  el("path", {{ d: "M310,820 L650,820 L655,890 L1140,890 L1140,1265 C750,1290 420,1245 310,820 Z", fill: "#8f592c", stroke: "#4a2a12", "stroke-width": 6 }}, shipG);
  for (let py = 865; py <= 1165; py += 58) {{
    el("line", {{ x1: 355 + (py - 865) * 0.3, y1: py, x2: 1135, y2: py, stroke: "#5c3317", "stroke-width": 4, opacity: "0.7" }}, shipG);
  }}
  el("path", {{ d: "M420,1248 Q750,1275 1140,1255", fill: "none", stroke: "#e2f3f0", "stroke-width": 7, "stroke-linecap": "round" }}, shipG);
  tl.fromTo(shipG, {{ y: -10, rotation: -1.1, svgOrigin: "780 1080" }}, {{ y: 12, rotation: 1.3, duration: 2.4, yoyo: true, repeat: 2, ease: "sine.inOut" }}, 0);

  // Rope + Wooden bucket rising up from ocean surface!
  const rope = el("line", {{ x1: 495, y1: 775, x2: 195, y2: 1145, stroke: "#4a2c14", "stroke-width": 5 }}, worldG);
  const bucketG = el("g", {{ id: "sw-bucket" }}, worldG);
  el("path", {{ d: "M150,1150 A46,42 0 0,1 242,1150", fill: "none", stroke: "#3f3f46", "stroke-width": 6 }}, bucketG);
  el("polygon", {{ points: "154,1150 238,1150 228,1235 164,1235", fill: "#925222", stroke: "#45210a", "stroke-width": 4 }}, bucketG);
  el("ellipse", {{ cx: 196, cy: 1152, rx: 40, ry: 11, fill: "#84c7bd" }}, bucketG);
  el("rect", {{ x: 158, y: 1168, width: 76, height: 9, fill: "#cbd5e1" }}, bucketG);
  el("rect", {{ x: 162, y: 1205, width: 68, height: 8, fill: "#cbd5e1" }}, bucketG);
  tl.fromTo(bucketG, {{ x: 0, y: 45 }}, {{ x: 195, y: -335, duration: dur * 0.72, ease: "power2.inOut" }}, 0.15);
  tl.fromTo(rope, {{ attr: {{ x2: 195, y2: 1190 }} }}, {{ attr: {{ x2: 390, y2: 810 }}, duration: dur * 0.72, ease: "power2.inOut" }}, 0.15);
"""

    if rig == "continent_flow_and_mountains":
        continent = str(params.get("continent") or "south_america").lower()
        c_data = CONTINENT_PATHS.get(continent, CONTINENT_PATHS["south_america"])
        reverse_flow = bool(params.get("reverse_flow", True))
        show_mountains = bool(params.get("show_mountains", True))
        return f"""
  const mapG = el("g", {{ id: "sw-continent" }}, worldG);
  const landG = el("linearGradient", {{ id: "sw_land", x1: "0%", y1: "0%", x2: "100%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#2f9e34" }}, landG);
  el("stop", {{ offset: "55%", "stop-color": "#1e7a25" }}, landG);
  el("stop", {{ offset: "100%", "stop-color": "#125219" }}, landG);

  // Continent silhouette
  el("path", {{ d: "{c_data['path']}", fill: "url(#sw_land)", stroke: "#d9f99d", "stroke-width": 4 }}, mapG);
  // Glowing river / route trace across continent
  const routeShadow = el("path", {{ d: "{c_data['river']}", fill: "none", stroke: "#67e8f9", "stroke-width": 26, "stroke-linecap": "round", opacity: "0.42", filter: "url(#soft_glow)" }}, mapG);
  const routeCore = el("path", {{ d: "{c_data['river']}", fill: "none", stroke: "#ecfeff", "stroke-width": 12, "stroke-linecap": "round", "stroke-dasharray": "48 22" }}, mapG);
  tl.fromTo(routeCore, {{ attr: {{ "stroke-dashoffset": {"-220" if reverse_flow else "220"} }} }}, {{ attr: {{ "stroke-dashoffset": {"220" if reverse_flow else "-220"} }}, duration: dur, ease: "none" }}, 0);
  tl.fromTo(routeShadow, {{ opacity: 0.25 }}, {{ opacity: 0.65, duration: 1.3, yoyo: true, repeat: 2 }}, 0);

  // Animated mountain chain triangles rising along ridge!
  if ({'true' if show_mountains else 'false'}) {{
    const sp = el("path", {{ d: "{c_data['spine']}", fill: "none" }}, mapG);
    const totalL = sp.getTotalLength ? sp.getTotalLength() : 900;
    const count = 24;
    for (let i = 0; i < count; i++) {{
      const pt = sp.getPointAtLength ? sp.getPointAtLength((i / (count - 1)) * totalL) : {{ x: 280 + i * 5, y: 700 + i * 38 }};
      const peak = el("polygon", {{
        points: `${{pt.x}},${{pt.y - 26}} ${{pt.x - 16}},${{pt.y + 8}} ${{pt.x + 16}},${{pt.y + 8}}`,
        fill: "#7c5234", stroke: "#3e2715", "stroke-width": 2
      }}, mapG);
      el("polygon", {{
        points: `${{pt.x}},${{pt.y - 26}} ${{pt.x - 6}},${{pt.y - 12}} ${{pt.x + 6}},${{pt.y - 12}}`,
        fill: "#f8fafc", opacity: "0.75"
      }}, mapG);
      tl.fromTo(peak, {{ scale: 0.35, opacity: 0.4, svgOrigin: `${{pt.x}} ${{pt.y}}` }}, {{ scale: 1.15, opacity: 1, duration: 0.55, ease: "back.out(1.7)" }}, (i / count) * (dur * 0.45));
    }}
  }}
"""

    if rig == "dusk_wave_surfer":
        show_surfer = bool(params.get("show_surfer", True))
        return f"""
  // Towering tidal bore / ocean wave moving right-to-left with foam & surfer!
  const wGrad = el("linearGradient", {{ id: "sw_wavegrad", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#b48a5a" }}, wGrad);
  el("stop", {{ offset: "35%", "stop-color": "#8b633b" }}, wGrad);
  el("stop", {{ offset: "100%", "stop-color": "#4f3422" }}, wGrad);

  const waveG = el("g", {{ id: "sw-wave" }}, worldG);
  el("path", {{
    d: "M-120,760 Q140,715 410,745 Q735,785 1220,750 L1220,1045 Q840,1015 460,1045 Q140,1025 -120,1050 Z",
    fill: "url(#sw_wavegrad)", stroke: "#d9c2a3", "stroke-width": 5
  }}, waveG);
  // White foam crest bubbles along the breaking wave top
  for (let i = 0; i < 18; i++) {{
    const fx = -30 + i * 70;
    const fy = 740 + Math.sin(i * 0.9) * 14;
    const fm = el("circle", {{ cx: fx, cy: fy, r: 22 + (i % 3) * 11, fill: "#f5efe6", opacity: "0.78", filter: "url(#soft_glow)" }}, waveG);
    tl.fromTo(fm, {{ y: 0, scale: 0.9 }}, {{ y: -14, scale: 1.15, duration: 1.1, yoyo: true, repeat: 3 }}, (i % 4) * 0.15);
  }}
  // White wave base collar
  el("path", {{ d: "M-120,1035 Q120,1005 360,1040 T840,1035 T1220,1040 L1220,1065 L-120,1065 Z", fill: "#efe5dc", opacity: "0.85" }}, waveG);
  tl.fromTo(waveG, {{ scaleY: 0.35, y: 120, svgOrigin: "540 1040" }}, {{ scaleY: 1.04, y: 0, duration: Math.min(2.0, dur * 0.45), ease: "power2.out" }}, 0);

  if ({'true' if show_surfer else 'false'}) {{
    const surfG = el("g", {{ id: "sw-surfer" }}, worldG);
    // Surfboard with red racing stripe
    el("ellipse", {{ cx: 640, cy: 760, rx: 118, ry: 20, transform: "rotate(-10 640 760)", fill: "#f8fafc", stroke: "#334155", "stroke-width": 4 }}, surfG);
    el("line", {{ x1: 530, y1: 778, x2: 750, y2: 742, stroke: "#dc2626", "stroke-width": 7, "stroke-linecap": "round" }}, surfG);
    // Stick-figure surfer balancing with arms wide
    el("circle", {{ cx: 645, cy: 520, r: 34, fill: "#111116" }}, surfG);
    el("path", {{ d: "M645,555 L635,655", stroke: "#111116", "stroke-width": 32, "stroke-linecap": "round" }}, surfG);
    el("path", {{ d: "M635,580 L555,605 L495,585", fill: "none", stroke: "#111116", "stroke-width": 20, "stroke-linecap": "round", "stroke-linejoin": "round" }}, surfG);
    el("path", {{ d: "M645,575 L715,560 L775,575", fill: "none", stroke: "#111116", "stroke-width": 20, "stroke-linecap": "round", "stroke-linejoin": "round" }}, surfG);
    el("path", {{ d: "M628,650 L595,755", fill: "none", stroke: "#111116", "stroke-width": 24, "stroke-linecap": "round" }}, surfG);
    el("path", {{ d: "M642,650 L682,742", fill: "none", stroke: "#111116", "stroke-width": 24, "stroke-linecap": "round" }}, surfG);
    tl.fromTo(surfG, {{ x: -45, y: 30, rotation: -5, svgOrigin: "640 720" }}, {{ x: 55, y: -12, rotation: 5, duration: 1.9, yoyo: true, repeat: 2, ease: "sine.inOut" }}, 0.1);
  }}
"""

    if rig == "rocket_orbit_arc":
        return f"""
  // Glowing orbital trajectory across planetary horizon + animated craft
  const arcD = "M130,1240 Q540,560 950,1180";
  el("path", {{ d: arcD, fill: "none", stroke: "{accent}", "stroke-width": 6, "stroke-dasharray": "22 14", opacity: "0.75" }}, worldG);
  const craft = el("g", {{ id: "sw-craft" }}, worldG);
  el("path", {{ d: "M0,-55 C24,-22 24,25 18,45 L-18,45 C-24,25 -24,-22 0,-55 Z", fill: "#f8fafc", stroke: "#cbd5e1", "stroke-width": 3 }}, craft);
  el("path", {{ d: "M0,-55 C14,-35 16,-18 16,-15 L-16,-15 C-16,-18 -14,-35 0,-55 Z", fill: "#ef4444" }}, craft);
  el("circle", {{ cx: 0, cy: 4, r: 10, fill: "#38bdf8" }}, craft);
  el("polygon", {{ points: "-12,45 12,45 0,92", fill: "#fbbf24", filter: "url(#soft_glow)" }}, craft);
  tl.fromTo(craft, {{ x: 185, y: 1120, rotation: 38 }}, {{ x: 870, y: 1060, rotation: 128, duration: dur, ease: "power1.inOut" }}, 0);
  // Subtle mid-arc satellite
  const sat = el("circle", {{ cx: 540, cy: 900, r: 18, fill: "{accent}", filter: "url(#soft_glow)" }}, worldG);
  tl.fromTo(sat, {{ scale: 0.7 }}, {{ scale: 1.35, duration: 1.1, yoyo: true, repeat: 3 }}, 0);
"""

    if rig == "deep_dive_submersible":
        return f"""
  // Bathyscaphe / science probe descending into deep layers with searchlight beam
  const probe = el("g", {{ id: "sw-probe" }}, worldG);
  el("polygon", {{ points: "540,860 350,1360 730,1360", fill: "#fde047", opacity: "0.22", filter: "url(#soft_glow)" }}, probe);
  el("rect", {{ x: 430, y: 740, width: 220, height: 115, rx: 56, fill: "#f59e0b", stroke: "#78350f", "stroke-width": 5 }}, probe);
  el("circle", {{ cx: 505, cy: 798, r: 28, fill: "#7dd3fc", stroke: "#0f172a", "stroke-width": 6 }}, probe);
  el("rect", {{ x: 480, y: 705, width: 120, height: 42, rx: 14, fill: "#d97706" }}, probe);
  tl.fromTo(probe, {{ y: -150 }}, {{ y: 310, duration: dur * 0.85, ease: "power2.inOut" }}, 0);
  // Depth sonar ring
  const sn = el("circle", {{ cx: 540, cy: 1120, r: 80, fill: "none", stroke: "{accent}", "stroke-width": 5, opacity: "0.75" }}, worldG);
  tl.fromTo(sn, {{ attr: {{ r: 60 }}, opacity: 0.85 }}, {{ attr: {{ r: 290 }}, opacity: 0, duration: 1.8, repeat: 2 }}, 0.2);
"""

    if rig == "scale_twin_compare":
        left_lbl = str(params.get("left_label") or "ANTES").upper()[:12]
        right_lbl = str(params.get("right_label") or "DESPUÉS").upper()[:12]
        return f"""
  // High-impact comparative silhouette columns rising dynamically
  const cL = el("rect", {{ x: 185, y: 760, width: 295, height: 520, rx: 32, fill: "rgba(15,23,42,0.78)", stroke: "{accent}", "stroke-width": 4 }}, worldG);
  const cR = el("rect", {{ x: 600, y: 640, width: 295, height: 640, rx: 32, fill: "rgba(251,191,36,0.22)", stroke: "#fbbf24", "stroke-width": 4 }}, worldG);
  const bL = el("rect", {{ x: 225, y: 980, width: 215, height: 240, rx: 20, fill: "{accent}", opacity: "0.85" }}, worldG);
  const bR = el("rect", {{ x: 640, y: 720, width: 215, height: 500, rx: 20, fill: "#fbbf24", filter: "url(#soft_glow)" }}, worldG);
  const tL = el("text", {{ x: 332, y: 1345, "text-anchor": "middle", fill: "#ffffff", "font-size": 34, "font-weight": 800 }}, worldG);
  tL.textContent = "{left_lbl}";
  const tR = el("text", {{ x: 747, y: 1345, "text-anchor": "middle", fill: "#fde047", "font-size": 34, "font-weight": 800 }}, worldG);
  tR.textContent = "{right_lbl}";
  tl.fromTo(bL, {{ scaleY: 0.25, svgOrigin: "332 1220" }}, {{ scaleY: 1, duration: 1.0, ease: "power3.out" }}, 0.05);
  tl.fromTo(bR, {{ scaleY: 0.15, svgOrigin: "747 1220" }}, {{ scaleY: 1, duration: 1.3, ease: "elastic.out(1,0.65)" }}, 0.25);
"""

    # custom_svg_scene or fallback atmospheric focal orb
    return f"""
  const focal = el("circle", {{ cx: 540, cy: 960, r: 220, fill: "url(#glow_accent)", opacity: "0.55" }}, worldG);
  tl.fromTo(focal, {{ scale: 0.85, svgOrigin: "540 960" }}, {{ scale: 1.18, duration: dur, ease: "sine.inOut" }}, 0);
"""


def _callouts_js(callouts: list[dict], cloud_intro: bool) -> str:
    """Renders dashed callout pills, vertical rulers, map tags, animated counters & cloud intro."""
    lines: list[str] = []
    for ci, c in enumerate(callouts[:4]):
        kind = str(c.get("kind") or "pill").lower()
        x = max(175, min(790, int(c.get("x", 600))))
        y = max(480, min(1580, int(c.get("y", 960))))
        ax = max(110, min(900, int(c.get("anchor_x", x - 140))))
        ay = max(480, min(1580, int(c.get("anchor_y", y - 50))))
        text = str(c.get("text") or "").strip()[:18]
        t_on = max(0.0, float(c.get("delay", 0.35 + ci * 0.4)))

        if kind == "ruler":
            h = max(120, min(420, int(c.get("height", 260))))
            lines.append(f"""
  const rG_{ci} = el("g", {{ opacity: "0", "data-layout-ignore": "" }}, worldG);
  el("line", {{ x1: {x + 120}, y1: {y - h // 2}, x2: {x + 120}, y2: {y + h // 2}, stroke: "#fde047", "stroke-width": 5 }}, rG_{ci});
  el("line", {{ x1: {x + 95}, y1: {y - h // 2}, x2: {x + 145}, y2: {y - h // 2}, stroke: "#fde047", "stroke-width": 5 }}, rG_{ci});
  el("line", {{ x1: {x + 95}, y1: {y + h // 2}, x2: {x + 145}, y2: {y + h // 2}, stroke: "#fde047", "stroke-width": 5 }}, rG_{ci});
  el("rect", {{ x: {x - 105}, y: {y - 44}, width: 200, height: 88, rx: 22, fill: "rgba(18,18,24,0.86)", stroke: "rgba(255,255,255,0.16)", "stroke-width": 2 }}, rG_{ci});
  const rt_{ci} = el("text", {{ x: {x - 5}, y: {y + 18}, "text-anchor": "middle", fill: "#fde047", "font-size": 48, "font-weight": 900, "data-layout-allow-safe-zone": "", "data-layout-allow-occlusion": "" }}, rG_{ci});
  rt_{ci}.textContent = {json.dumps(text)};
  tl.fromTo(rG_{ci}, {{ opacity: 0, scale: 0.84, svgOrigin: "{x} {y}" }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "back.out(1.6)" }}, {t_on});
""")
        elif kind == "counter":
            c_start = int(c.get("start", 1))
            c_end = int(c.get("end", 37))
            unit = str(c.get("unit") or "").strip()[:8]
            lines.append(f"""
  const cG_{ci} = el("g", {{ opacity: "0", "data-layout-ignore": "" }}, worldG);
  el("rect", {{ x: {x - 120}, y: {y - 48}, width: 240, height: 96, rx: 24, fill: "rgba(18,18,24,0.88)", stroke: "rgba(255,255,255,0.18)", "stroke-width": 2.5 }}, cG_{ci});
  const ct_{ci} = el("text", {{ x: {x}, y: {y + 18}, "text-anchor": "middle", fill: "#fde047", "font-size": 52, "font-weight": 900, "data-layout-allow-safe-zone": "", "data-layout-allow-occlusion": "" }}, cG_{ci});
  ct_{ci}.textContent = "{c_start} {unit}".trim();
  const cObj_{ci} = {{ v: {c_start} }};
  tl.fromTo(cG_{ci}, {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "power2.out" }}, {t_on});
  tl.to(cObj_{ci}, {{ v: {c_end}, duration: Math.max(1.2, dur - {t_on} - 0.5), ease: "power1.out", onUpdate: () => {{
    ct_{ci}.textContent = Math.round(cObj_{ci}.v) + "{(' ' + unit) if unit else ''}";
  }} }}, {t_on + 0.15});
""")
        elif kind == "map_tag":
            w = max(170, min(330, 56 + len(text) * 24))
            lines.append(f"""
  const mG_{ci} = el("g", {{ opacity: "0", "data-layout-ignore": "" }}, worldG);
  el("rect", {{ x: {x - w // 2}, y: {y - 34}, width: {w}, height: 68, rx: 20, fill: "rgba(12,26,48,0.9)", stroke: "rgba(125,211,252,0.45)", "stroke-width": 2.5 }}, mG_{ci});
  const mt_{ci} = el("text", {{ x: {x}, y: {y + 12}, "text-anchor": "middle", fill: "#bae6fd", "font-size": 34, "font-weight": 800, "data-layout-allow-safe-zone": "", "data-layout-allow-occlusion": "" }}, mG_{ci});
  mt_{ci}.textContent = {json.dumps(text)};
  tl.fromTo(mG_{ci}, {{ opacity: 0, scale: 0.85, svgOrigin: "{x} {y}" }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "back.out(1.6)" }}, {t_on});
""")
        else:  # dashed pointer pill ("60 km", "1500")
            w = max(195, min(340, 74 + len(text) * 28))
            lines.append(f"""
  const pG_{ci} = el("g", {{ opacity: "0", "data-layout-ignore": "" }}, worldG);
  el("line", {{ x1: {ax}, y1: {ay}, x2: {x}, y2: {y}, stroke: "#f8fafc", "stroke-width": 5, "stroke-dasharray": "16 12", "stroke-linecap": "round" }}, pG_{ci});
  el("circle", {{ cx: {ax}, cy: {ay}, r: 9, fill: "#ffffff", filter: "url(#soft_glow)" }}, pG_{ci});
  el("rect", {{ x: {x - w // 2}, y: {y - 46}, width: {w}, height: 92, rx: 22, fill: "rgba(18,18,24,0.88)", stroke: "rgba(255,255,255,0.18)", "stroke-width": 2.5 }}, pG_{ci});
  const pt_{ci} = el("text", {{ x: {x}, y: {y + 18}, "text-anchor": "middle", fill: "#fde047", "font-size": 50, "font-weight": 900, "data-layout-allow-safe-zone": "", "data-layout-allow-occlusion": "" }}, pG_{ci});
  pt_{ci}.textContent = {json.dumps(text)};
  tl.fromTo(pG_{ci}, {{ opacity: 0, scale: 0.85, svgOrigin: "{x} {y}" }}, {{ opacity: 1, scale: 1, duration: 0.42, ease: "back.out(1.7)" }}, {t_on});
""")

    if cloud_intro:
        lines.append("""
  // Signature soft parting clouds at t=0 (keeps visual motion from millisecond 0!)
  const clWrap = el("g", { id: "sw-clouds-intro" }, svg);
  const cLeft = el("g", {}, clWrap);
  el("ellipse", { cx: 310, cy: 520, rx: 380, ry: 220, fill: "#ffffff", opacity: "0.82", filter: "url(#soft_glow)" }, cLeft);
  el("ellipse", { cx: 430, cy: 960, rx: 310, ry: 185, fill: "#f1f5f9", opacity: "0.78", filter: "url(#soft_glow)" }, cLeft);
  const cRight = el("g", {}, clWrap);
  el("ellipse", { cx: 790, cy: 820, rx: 360, ry: 210, fill: "#ffffff", opacity: "0.80", filter: "url(#soft_glow)" }, cRight);
  el("ellipse", { cx: 680, cy: 1320, rx: 330, ry: 190, fill: "#f8fafc", opacity: "0.74", filter: "url(#soft_glow)" }, cRight);
  tl.fromTo(cLeft, { x: 0, opacity: 0.85 }, { x: -720, opacity: 0, duration: 1.55, ease: "power2.inOut" }, 0);
  tl.fromTo(cRight, { x: 0, opacity: 0.85 }, { x: 720, opacity: 0, duration: 1.55, ease: "power2.inOut" }, 0);
""")
    return "\n".join(lines)


def build_story_world_scene_js(sc: dict, scene_idx: int, is_first: bool, accent: str) -> str:
    """Compiles a complete, full-screen 2D illustrated documentary scene into deterministic GSAP JS."""
    seed = 900 + scene_idx * 131
    theme = str(sc.get("world_theme") or "continent_map").strip()
    rig = str(sc.get("prop_rig") or "custom_svg_scene").strip()
    params = sc.get("params") or {}
    callouts = sc.get("callouts") or []
    cloud_intro = bool(sc.get("cloud_intro", is_first))
    custom_svg = sanitize_svg_fragment(str(sc.get("custom_svg") or ""))

    env_js = _world_defs_and_bg_js(theme, accent, seed)
    rig_js = _prop_rig_js(rig, params, accent)
    callouts_js = _callouts_js(callouts, cloud_intro)

    custom_inject_js = ""
    if custom_svg:
        custom_inject_js = f"""
  const customWrap = el("g", {{ id: "sw-custom" }}, worldG);
  try {{
    const tmp = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    tmp.setAttribute("viewBox", "0 0 1080 1920");
    tmp.innerHTML = {json.dumps(custom_svg)};
    while (tmp.firstChild) customWrap.appendChild(tmp.firstChild);
    tl.fromTo(customWrap, {{ y: 18, scale: 0.96, svgOrigin: "540 960" }}, {{ y: -12, scale: 1.03, duration: dur, ease: "sine.inOut" }}, 0);
  }} catch (e) {{}}
"""

    cam_in_js = (
        'tl.fromTo(camIn, { scale: 1.08, y: 24, svgOrigin: "540 960" }, { scale: 1.0, y: 0, duration: 0.45, ease: "power3.out" }, 0);'
        if not is_first
        else ""
    )

    return f"""
  const defs = svg.querySelector("defs");
{env_js}
{rig_js}
{custom_inject_js}
{callouts_js}
  {cam_in_js}
  tl.fromTo(worldG, {{ scale: 1.0, y: 0, svgOrigin: "540 960" }}, {{ scale: 1.05, y: -10, duration: dur, ease: "sine.inOut" }}, 0);
"""
