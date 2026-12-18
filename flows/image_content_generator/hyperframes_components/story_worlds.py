"""Full-Bleed 2D Narrative Story World Engine (High-Detail v2) for HyperFrames.

Builds documentary-grade 1080x1920 2D vector scenes with layered shading,
multi-tone forest canopies, wood-plank & metallic gradients, atmospheric caustics,
accurate smooth continent paths, articulated character rigs, and integrated
measurement widgets (`60 km`, `1500`, `4 m`, `1 min -> 37 min`).
"""

from __future__ import annotations

import json
import re

# High-detail smooth geographic continent silhouettes calibrated to 1080x1920 (center canvas y: 560..1690)
CONTINENT_PATHS: dict[str, dict[str, str]] = {
    "south_america": {
        "viewBox": "0 0 1080 1920",
        "path": (
            "M 118,572 C 138,568 175,585 208,605 C 232,616 258,595 288,588 "
            "C 332,578 395,585 452,612 C 498,635 552,668 608,698 "
            "C 645,716 672,728 708,748 C 755,772 825,798 885,842 "
            "C 938,882 962,938 935,998 C 908,1055 865,1125 812,1198 "
            "C 758,1272 695,1345 635,1412 C 585,1468 548,1535 522,1608 "
            "C 505,1655 488,1695 462,1712 C 435,1725 408,1702 396,1662 "
            "C 385,1620 392,1552 385,1485 C 378,1415 362,1340 348,1268 "
            "C 335,1195 318,1135 288,1082 C 252,1022 208,975 188,918 "
            "C 172,872 178,818 198,765 C 218,712 242,668 240,636 "
            "C 238,614 205,606 168,596 C 142,589 122,582 118,572 Z"
        ),
        "spine": "M 272,625 C 235,730 220,845 258,975 C 295,1095 352,1245 380,1415 C 398,1525 415,1625 445,1695",
        "river": "M 285,845 C 390,842 495,836 602,824 C 668,816 718,805 748,795",
        "tribs": [
            "M 315,780 Q 425,815 515,834",
            "M 345,935 Q 455,895 542,832",
            "M 565,945 Q 602,882 622,822",
            "M 645,942 Q 665,875 685,814",
        ],
    },
    "north_america": {
        "viewBox": "0 0 1080 1920",
        "path": (
            "M 145,700 C 205,650 295,620 385,610 C 485,600 615,625 710,665 "
            "C 795,702 865,755 880,825 C 892,882 815,938 725,985 "
            "C 665,1016 615,1085 580,1155 C 542,1228 498,1292 495,1350 "
            "C 492,1405 552,1465 575,1525 C 585,1552 535,1565 495,1535 "
            "C 435,1485 388,1405 345,1320 C 292,1215 245,1105 185,955 "
            "C 145,855 128,742 145,700 Z"
        ),
        "spine": "M 245,695 C 275,830 305,980 355,1160 C 405,1295 455,1405 510,1495",
        "river": "M 425,845 Q 510,975 545,1135 Q 565,1215 585,1285",
        "tribs": ["M 355,915 Q 455,965 525,1045", "M 645,935 Q 585,1005 545,1095"],
    },
    "africa": {
        "viewBox": "0 0 1080 1920",
        "path": (
            "M 260,670 C 345,642 465,638 560,655 C 655,672 745,728 795,815 "
            "C 842,895 895,945 915,1025 C 928,1080 865,1155 795,1230 "
            "C 745,1285 718,1395 668,1505 C 625,1595 572,1655 515,1638 "
            "C 462,1622 432,1505 415,1375 C 398,1255 362,1165 295,1115 "
            "C 225,1062 175,985 182,895 C 188,805 215,705 260,670 Z"
        ),
        "spine": "M 735,885 C 765,1010 735,1155 685,1320",
        "river": "M 615,1145 Q 635,965 625,795 Q 615,720 600,665",
        "tribs": ["M 525,945 Q 575,925 622,905", "M 715,965 Q 665,940 626,910"],
    },
    "europe": {
        "viewBox": "0 0 1080 1920",
        "path": (
            "M 215,1245 C 255,1175 325,1095 385,1035 C 425,995 465,865 525,765 "
            "C 575,685 685,688 765,735 C 835,778 885,885 885,995 "
            "C 885,1105 815,1215 735,1275 C 655,1332 545,1375 435,1408 "
            "C 345,1435 245,1405 195,1325 C 182,1302 195,1272 215,1245 Z"
        ),
        "spine": "M 425,1185 Q 545,1145 695,1165",
        "river": "M 395,1085 Q 545,1125 765,1175",
        "tribs": ["M 475,975 Q 515,1045 555,1115"],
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
        "tribs": [],
    },
}


def sanitize_svg_fragment(svg_str: str) -> str:
    """Strips unsafe tags/attributes from model-generated SVG layers."""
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
    """Builds detailed 100% full-bleed animated SVG environments inside `worldG`."""
    if theme == "ocean_day":
        return f"""
  const rand = mulberry32({seed});
  const skyG = el("linearGradient", {{ id: "sw_sky", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#1a599c" }}, skyG);
  el("stop", {{ offset: "55%", "stop-color": "#4f9ae0" }}, skyG);
  el("stop", {{ offset: "100%", "stop-color": "#93ccf4" }}, skyG);
  const seaG = el("linearGradient", {{ id: "sw_sea", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#649e96" }}, seaG);
  el("stop", {{ offset: "45%", "stop-color": "#4f8d84" }}, seaG);
  el("stop", {{ offset: "100%", "stop-color": "#2f645c" }}, seaG);

  const bgL = el("g", {{ id: "sw-env" }}, worldG);
  el("rect", {{ x: -120, y: -120, width: 1320, height: 1120, fill: "url(#sw_sky)" }}, bgL);
  // Distant sunlit horizon strip
  el("path", {{ d: "M-80,960 Q140,922 390,956 Q560,964 1160,960 L1160,985 L-80,985 Z", fill: "#285826", opacity: "0.88" }}, bgL);
  // Warm atmospheric sun bloom
  el("circle", {{ cx: 260, cy: 365, r: 230, fill: "#fef9c3", opacity: "0.26", filter: "url(#soft_glow)" }}, bgL);
  // Multi-puff drifting cumulus clouds
  const clouds = [];
  for (let i = 0; i < 6; i++) {{
    const cx = 90 + i * 215, cy = 435 + (i % 3) * 145;
    const cg = el("g", {{ opacity: (0.28 + (i % 3) * 0.14).toFixed(2) }}, bgL);
    el("ellipse", {{ cx, cy, rx: 145 + (i % 2) * 55, ry: 42, fill: "#ffffff", filter: "url(#soft_glow)" }}, cg);
    el("ellipse", {{ cx: cx + 70, cy: cy - 18, rx: 95, ry: 36, fill: "#ffffff", filter: "url(#soft_glow)" }}, cg);
    el("ellipse", {{ cx: cx - 65, cy: cy - 10, rx: 75, ry: 30, fill: "#f8fafc", filter: "url(#soft_glow)" }}, cg);
    clouds.push({{ cg, dx: (i % 2 === 0 ? 78 : -68) }});
  }}
  clouds.forEach(c => tl.fromTo(c.cg, {{ x: 0 }}, {{ x: c.dx, duration: dur, ease: "none" }}, 0));

  // Layered sea surface with fine ripple contours
  el("rect", {{ x: -120, y: 955, width: 1320, height: 1100, fill: "url(#sw_sea)" }}, bgL);
  el("line", {{ x1: -120, y1: 958, x2: 1200, y2: 958, stroke: "#bfe9e2", "stroke-width": 4, opacity: "0.6" }}, bgL);
  const ripples = [];
  for (let r = 0; r < 22; r++) {{
    const ry = 985 + r * 42;
    const rp = el("path", {{
      d: `M-120,${{ry}} Q140,${{ry - 11}} 420,${{ry}} T1200,${{ry}}`,
      fill: "none", stroke: r % 3 === 0 ? "#a7dcd4" : "#3a7068", "stroke-width": 2.2, opacity: (0.38 - r * 0.01).toFixed(2)
    }}, bgL);
    ripples.push({{ rp, dx: r % 2 === 0 ? 52 : -52 }});
  }}
  ripples.forEach((r, idx) => tl.fromTo(r.rp, {{ x: 0 }}, {{ x: r.dx, duration: 2.8, yoyo: true, repeat: 2, ease: "sine.inOut" }}, (idx % 4) * 0.1));
"""

    if theme == "dusk_river":
        return f"""
  const rand = mulberry32({seed});
  const dSky = el("linearGradient", {{ id: "sw_dusk", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#190c3b" }}, dSky);
  el("stop", {{ offset: "48%", "stop-color": "#55236b" }}, dSky);
  el("stop", {{ offset: "82%", "stop-color": "#d66962" }}, dSky);
  el("stop", {{ offset: "100%", "stop-color": "#f9b47f" }}, dSky);
  const dMoon = el("radialGradient", {{ id: "sw_moon", cx: "40%", cy: "36%", r: "65%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#fffef2" }}, dMoon);
  el("stop", {{ offset: "65%", "stop-color": "#dfd4a5" }}, dMoon);
  el("stop", {{ offset: "100%", "stop-color": "#a89c72" }}, dMoon);
  const dWat = el("linearGradient", {{ id: "sw_dwat", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#6f3c4a" }}, dWat);
  el("stop", {{ offset: "52%", "stop-color": "#512b38" }}, dWat);
  el("stop", {{ offset: "100%", "stop-color": "#311923" }}, dWat);

  const bgL = el("g", {{ id: "sw-env" }}, worldG);
  el("rect", {{ x: -120, y: -120, width: 1320, height: 1120, fill: "url(#sw_dusk)" }}, bgL);
  // Textured moon with craters/mare patches + sunset aura
  const moonG = el("g", {{}}, bgL);
  el("circle", {{ cx: 540, cy: 675, r: 245, fill: "#fde68a", opacity: "0.24", filter: "url(#soft_glow)" }}, moonG);
  el("circle", {{ cx: 540, cy: 675, r: 162, fill: "url(#sw_moon)" }}, moonG);
  const marePatches = [[485,620,42,30],[595,645,38,48],[515,725,46,28],[565,590,26,22]];
  marePatches.forEach(([mx,my,rx,ry]) => el("ellipse", {{ cx: mx, cy: my, rx, ry, fill: "#b3a77b", opacity: "0.35", filter: "url(#soft_glow)" }}, moonG));
  tl.fromTo(moonG, {{ y: 12 }}, {{ y: -14, duration: dur, ease: "sine.inOut" }}, 0);

  // Soft dusk cloud streaks crossing horizon
  const c1 = el("ellipse", {{ cx: 790, cy: 525, rx: 340, ry: 22, fill: "#281442", opacity: "0.36" }}, bgL);
  const c2 = el("ellipse", {{ cx: 280, cy: 615, rx: 290, ry: 18, fill: "#281442", opacity: "0.30" }}, bgL);
  tl.fromTo(c1, {{ x: 0 }}, {{ x: -95, duration: dur, ease: "none" }}, 0);
  tl.fromTo(c2, {{ x: 0 }}, {{ x: 90, duration: dur, ease: "none" }}, 0);

  // Detailed scalloped jungle treeline banks framing the river channel
  el("path", {{ d: "M-80,975 L-80,715 Q-15,695 35,730 Q85,705 135,750 Q190,730 225,778 Q275,768 308,822 Q365,830 405,882 Q445,895 470,975 Z", fill: "#1d1433" }}, bgL);
  el("path", {{ d: "M1160,975 L1160,705 Q1085,685 1030,725 Q975,705 925,755 Q870,745 835,795 Q780,790 742,845 Q685,860 650,905 Q615,920 595,975 Z", fill: "#1d1433" }}, bgL);

  // Dusk river surface + shimmering moon reflection bars
  el("rect", {{ x: -120, y: 955, width: 1320, height: 1100, fill: "url(#sw_dwat)" }}, bgL);
  for (let i = 0; i < 10; i++) {{
    const w = 155 - i * 12;
    const rl = el("rect", {{ x: 540 - w / 2, y: 980 + i * 24, width: w, height: 7, rx: 3.5, fill: "#f6c9a5", opacity: (0.44 - i * 0.036).toFixed(2) }}, bgL);
    const dx = (i % 2 === 0 ? 16 : -16);
    tl.fromTo(rl, {{ x: -dx }}, {{ x: dx, duration: 1.6, yoyo: true, repeat: 3, ease: "sine.inOut" }}, i * 0.07);
  }}
"""

    if theme == "topdown_coast_river":
        return f"""
  const rand = mulberry32({seed});
  const seaG = el("linearGradient", {{ id: "sw_topsea", x1: "0%", y1: "0%", x2: "100%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#0d4a7a" }}, seaG);
  el("stop", {{ offset: "55%", "stop-color": "#1d74ad" }}, seaG);
  el("stop", {{ offset: "100%", "stop-color": "#10507d" }}, seaG);

  const bgL = el("g", {{ id: "sw-env" }}, worldG);
  el("rect", {{ x: -120, y: -120, width: 1320, height: 2160, fill: "url(#sw_topsea)" }}, bgL);

  // Organic connected ocean caustics mesh (fine lacy highlights on right sea half)
  const caustics = el("g", {{ opacity: "0.18" }}, bgL);
  for (let i = 0; i < 24; i++) {{
    const cx = 560 + (i % 3) * 185 + rand() * 55;
    const cy = 60 + Math.floor(i / 3) * 245 + rand() * 65;
    el("path", {{
      d: `M${{cx}},${{cy}} C${{cx + 55}},${{cy - 35}} ${{cx + 125}},${{cy - 15}} ${{cx + 145}},${{cy + 45}} C${{cx + 160}},${{cy + 105}} ${{cx + 85}},${{cy + 145}} ${{cx + 25}},${{cy + 118}} C${{cx - 35}},${{cy + 92}} ${{cx - 42}},${{cy + 25}} ${{cx}},${{cy}} Z`,
      fill: "none", stroke: "#bae6fd", "stroke-width": 3.2
    }}, caustics);
  }}
  tl.fromTo(caustics, {{ x: -22, y: 16 }}, {{ x: 22, y: -20, duration: dur, ease: "sine.inOut" }}, 0);

  // Rich coastal landmass base + dark forest depth + 3D multi-layered jungle canopy crowns
  const coastPath = "M-120,-120 L605,-120 C642,90 568,260 638,440 C685,575 580,735 648,895 C710,1045 595,1235 645,1415 C685,1575 572,1750 618,2060 L-120,2060 Z";
  el("path", {{ d: coastPath, fill: "#0e3b14", stroke: "#94c48b", "stroke-width": 6 }}, bgL);
  el("path", {{ d: coastPath, fill: "#144f1c", opacity: "0.75", transform: "translate(-10,0)" }}, bgL);

  const canopy = el("g", {{}}, bgL);
  const darkG = ["#0e3b14", "#154f1c", "#1b6124"];
  const midG = ["#24782e", "#2e8c39", "#3ba346"];
  // Dense 3-layer canopy crowns: shadow + mid crown + bright leaf highlight!
  for (let i = 0; i < 340; i++) {{
    const tx = -20 + rand() * 605;
    const ty = -20 + rand() * 1960;
    const tr = 11 + rand() * 19;
    el("circle", {{ cx: tx + 3, cy: ty + 4, r: tr + 2, fill: darkG[i % 3], opacity: "0.88" }}, canopy);
    el("circle", {{ cx: tx, cy: ty, r: tr, fill: midG[i % 3], opacity: "0.94" }}, canopy);
    if (i % 2 === 0) {{
      el("circle", {{ cx: tx - tr * 0.25, cy: ty - tr * 0.25, r: tr * 0.42, fill: "#65c96f", opacity: "0.52" }}, canopy);
    }}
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
  for (let i = 0; i < 80; i++) {{
    const st = el("circle", {{ cx: rand() * 1080, cy: rand() * 1550, r: 1.5 + rand() * 3.2, fill: i % 6 === 0 ? "#fde047" : "#e2e8f0", opacity: (0.4 + rand() * 0.6).toFixed(2) }}, bgL);
    stars.push({{ st, d: (i % 5) * 0.35 }});
  }}
  stars.forEach(s => tl.fromTo(s.st, {{ opacity: 0.35 }}, {{ opacity: 1, duration: 1.2, yoyo: true, repeat: 3 }}, s.d));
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
  el("rect", {{ x: -120, y: 780, width: 1320, height: 260, fill: "#165c7d" }}, bgL);
  el("rect", {{ x: -120, y: 1040, width: 1320, height: 320, fill: "#0f3f5c" }}, bgL);
  el("rect", {{ x: -120, y: 1360, width: 1320, height: 680, fill: "#071d2e" }}, bgL);
  el("path", {{ d: "M-120,780 Q240,750 540,785 T1200,775", fill: "none", stroke: "#7dd3fc", "stroke-width": 5, opacity: "0.7" }}, bgL);
  for (let i = 0; i < 24; i++) {{
    const p = el("circle", {{ cx: 60 + rand() * 960, cy: 830 + rand() * 980, r: 4 + rand() * 8, fill: i % 3 === 0 ? "{accent}" : "#bae6fd", opacity: "0.48" }}, bgL);
    tl.fromTo(p, {{ y: 0 }}, {{ y: -45 - rand() * 60, duration: 2.2, yoyo: true, repeat: 2, ease: "sine.inOut" }}, (i % 6) * 0.2);
  }}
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
  const grid = el("g", {{ opacity: "0.14" }}, bgL);
  for (let gx = 0; gx <= 1080; gx += 120) el("line", {{ x1: gx, y1: 0, x2: gx, y2: 1920, stroke: "#93c5fd", "stroke-width": 2 }}, grid);
  for (let gy = 0; gy <= 1920; gy += 120) el("line", {{ x1: 0, y1: gy, x2: 1080, y2: gy, stroke: "#93c5fd", "stroke-width": 2 }}, grid);
  tl.fromTo(grid, {{ y: 0 }}, {{ y: 60, duration: dur, ease: "none" }}, 0);
  for (let i = 0; i < 16; i++) {{
    const sp = el("circle", {{ cx: 90 + rand() * 900, cy: 380 + rand() * 1250, r: 6 + rand() * 12, fill: "{accent}", opacity: "0.24", filter: "url(#soft_glow)" }}, bgL);
    tl.fromTo(sp, {{ y: 0 }}, {{ y: -40 - rand() * 40, duration: 2.4, yoyo: true, repeat: 2, ease: "sine.inOut" }}, (i % 5) * 0.2);
  }}
"""

    # Default: continent_map (Deep ocean canvas with organic bathymetric contours)
    return f"""
  const rand = mulberry32({seed});
  const mpG = el("linearGradient", {{ id: "sw_map", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#092140" }}, mpG);
  el("stop", {{ offset: "50%", "stop-color": "#114373" }}, mpG);
  el("stop", {{ offset: "100%", "stop-color": "#071b36" }}, mpG);

  const bgL = el("g", {{ id: "sw-env" }}, worldG);
  el("rect", {{ x: -120, y: -120, width: 1320, height: 2160, fill: "url(#sw_map)" }}, bgL);
  const contours = el("g", {{ opacity: "0.18" }}, bgL);
  for (let i = 0; i < 16; i++) {{
    const cx = rand() * 1080, cy = 200 + rand() * 1600;
    el("path", {{
      d: `M${{cx}},${{cy}} C${{cx + 90}},${{cy - 70}} ${{cx + 210}},${{cy + 40}} ${{cx + 120}},${{cy + 145}} C${{cx + 20}},${{cy + 185}} ${{cx - 60}},${{cy + 75}} ${{cx}},${{cy}} Z`,
      fill: "none", stroke: "#7dd3fc", "stroke-width": 3.2
    }}, contours);
  }}
  tl.fromTo(contours, {{ x: -20, y: 15 }}, {{ x: 20, y: -15, duration: dur, ease: "sine.inOut" }}, 0);
"""


def _prop_rig_js(rig: str, params: dict, accent: str) -> str:
    """Generates high-detail articulated story props & action scenes."""
    if rig == "river_delta_plume":
        show_rings = bool(params.get("show_rings", True))
        return f"""
  // Dark-rimmed brown meandering river tributaries with warm center current highlight
  const tribs = [
    ["M-60,210 Q180,185 335,245 T632,205", 16, 205],
    ["M-60,460 Q140,415 295,495 T638,530", 14, 530],
    ["M-60,1265 Q160,1225 295,1315 T632,1285", 15, 1285],
    ["M-60,1490 Q200,1445 365,1535 T636,1545", 14, 1545],
    ["M-60,1715 Q225,1665 405,1750 T640,1765", 14, 1765]
  ];
  tribs.forEach(([d, w, ry], i) => {{
    el("path", {{ d, fill: "none", stroke: "#26150a", "stroke-width": w + 7, "stroke-linecap": "round", opacity: "0.75" }}, worldG);
    el("path", {{ d, fill: "none", stroke: "#8f5e34", "stroke-width": w, "stroke-linecap": "round" }}, worldG);
    el("path", {{ d, fill: "none", stroke: "#b8824c", "stroke-width": Math.max(4, w * 0.42), "stroke-linecap": "round", opacity: "0.7" }}, worldG);
    if ({'true' if show_rings else 'false'}) {{
      const ring = el("circle", {{ cx: 635, cy: ry, r: 24, fill: "none", stroke: "rgba(255,255,255,0.78)", "stroke-width": 4 }}, worldG);
      tl.fromTo(ring, {{ scale: 0.72, opacity: 0.3, svgOrigin: `635 ${{ry}}` }}, {{ scale: 1.25, opacity: 0.95, duration: 1.4, yoyo: true, repeat: 2 }}, i * 0.22);
    }}
  }});

  // Giant main river channel + flared estuary + lush delta island (Marajó)
  el("path", {{ d: "M-80,885 Q210,910 415,965 Q535,985 658,860 L710,1115 Q545,1095 405,1045 Q205,990 -80,965 Z", fill: "#b57d47", stroke: "#1f1208", "stroke-width": 8 }}, worldG);
  const isl = el("g", {{}}, worldG);
  el("path", {{ d: "M425,962 Q515,905 628,935 Q675,975 615,1032 Q505,1048 425,962 Z", fill: "#1d6324", stroke: "#113d16", "stroke-width": 4 }}, isl);
  for (let k = 0; k < 14; k++) {{
    el("circle", {{ cx: 465 + (k % 5) * 34, cy: 945 + Math.floor(k / 5) * 28, r: 16, fill: k % 2 === 0 ? "#2e8c39" : "#44ad4f", opacity: "0.85" }}, isl);
  }}

  // Broad feathered sediment plume advancing into deep ocean
  const plumeG = el("radialGradient", {{ id: "sw_plume", cx: "5%", cy: "50%", r: "92%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#e0a969", "stop-opacity": "0.96" }}, plumeG);
  el("stop", {{ offset: "45%", "stop-color": "#a88d5c", "stop-opacity": "0.78" }}, plumeG);
  el("stop", {{ offset: "80%", "stop-color": "#4f7d7d", "stop-opacity": "0.42" }}, plumeG);
  el("stop", {{ offset: "100%", "stop-color": "#1d74ad", "stop-opacity": "0" }}, plumeG);
  const plume = el("path", {{ d: "M635,840 C755,500 1015,445 1200,565 L1200,1360 C985,1445 735,1310 635,1105 Z", fill: "url(#sw_plume)" }}, worldG);
  tl.fromTo(plume, {{ scaleX: 0.42, scaleY: 0.72, opacity: 0.55, svgOrigin: "635 960" }}, {{ scaleX: 1.08, scaleY: 1.05, opacity: 1, duration: dur * 0.75, ease: "power2.out" }}, 0);

  // Flowing golden current streaks fanning outward across plume
  for (let i = 0; i < 34; i++) {{
    const sy = 640 + (i % 9) * 84;
    const sx = 665 + Math.floor(i / 9) * 102;
    const dy = (sy - 960) * 0.14;
    const dash = el("line", {{ x1: sx, y1: sy, x2: sx + 44, y2: sy + dy, stroke: "#fae0a7", "stroke-width": 3.5, "stroke-linecap": "round", opacity: "0.7" }}, worldG);
    tl.fromTo(dash, {{ x: 0, opacity: 0.2 }}, {{ x: 95, opacity: 0.9, duration: 1.4, repeat: 3, ease: "power1.out" }}, (i % 6) * 0.15);
  }}
"""

    if rig == "bucket_dip_closeup":
        return """
  // Hero close-up wooden stave bucket suspended over sea surface by taut diagonal rope
  const rope = el("line", { x1: 540, y1: 895, x2: 1120, y2: 520, stroke: "#7a5230", "stroke-width": 8, "stroke-linecap": "round" }, worldG);
  const bkt = el("g", { id: "sw-hero-bucket" }, worldG);
  // Soft water shadow below bucket
  el("ellipse", { cx: 540, cy: 1315, rx: 220, ry: 34, fill: "#1f4741", opacity: "0.48", filter: "url(#soft_glow)" }, bkt);
  // Arch iron handle
  el("path", { d: "M342,960 C355,830 725,830 738,960", fill: "none", stroke: "#333740", "stroke-width": 16, "stroke-linecap": "round" }, bkt);
  // Dark interior bucket wall + teal water inside + glossy meniscus
  el("ellipse", { cx: 540, cy: 960, rx: 196, ry: 48, fill: "#3e200d", stroke: "#2b1407", "stroke-width": 5 }, bkt);
  el("ellipse", { cx: 540, cy: 970, rx: 176, ry: 36, fill: "#7db9b0" }, bkt);
  el("ellipse", { cx: 470, cy: 968, rx: 52, ry: 12, fill: "#d4f2ed", opacity: "0.75" }, bkt);

  // Outer tapered bucket body clipped to individual vertical wood planks!
  const bClip = el("clipPath", { id: "sw_bclip" }, defs);
  el("path", { d: "M342,960 L376,1272 Q540,1308 704,1272 L738,960 Q540,1012 342,960 Z" }, bClip);
  const plankWrap = el("g", { "clip-path": "url(#sw_bclip)" }, bkt);
  const plankCols = ["#6b3916","#8a4e21","#a4612c","#b87439","#c58246","#b56f36","#965424","#784019","#5c2f11"];
  for (let i = 0; i < 9; i++) {
    const px = 340 + i * 44.5;
    el("rect", { x: px, y: 950, width: 45, height: 360, fill: plankCols[i] }, plankWrap);
    el("line", { x1: px, y1: 950, x2: px + (4 - i) * 3, y2: 1300, stroke: "#3b1c08", "stroke-width": 2.5, opacity: "0.65" }, plankWrap);
  }
  // Vertical specular highlight sheen across planks
  const sheenG = el("linearGradient", { id: "sw_sheen", x1: "0%", y1: "0%", x2: "100%", y2: "0%" }, defs);
  el("stop", { offset: "0%", "stop-color": "#000000", "stop-opacity": "0.28" }, sheenG);
  el("stop", { offset: "38%", "stop-color": "#ffffff", "stop-opacity": "0.24" }, sheenG);
  el("stop", { offset: "100%", "stop-color": "#000000", "stop-opacity": "0.32" }, sheenG);
  el("rect", { x: 340, y: 950, width: 405, height: 360, fill: "url(#sw_sheen)" }, plankWrap);

  // Twin curved metallic iron bands with cylindrical metallic gradient
  const hoopG = el("linearGradient", { id: "sw_hoop", x1: "0%", y1: "0%", x2: "100%", y2: "0%" }, defs);
  el("stop", { offset: "0%", "stop-color": "#475569" }, hoopG);
  el("stop", { offset: "38%", "stop-color": "#e2e8f0" }, hoopG);
  el("stop", { offset: "72%", "stop-color": "#94a3b8" }, hoopG);
  el("stop", { offset: "100%", "stop-color": "#334155" }, hoopG);
  el("path", { d: "M348,1035 Q540,1078 732,1035 L728,1068 Q540,1112 352,1068 Z", fill: "url(#sw_hoop)", stroke: "#1e293b", "stroke-width": 2 }, bkt);
  el("path", { d: "M364,1190 Q540,1228 716,1190 L712,1220 Q540,1258 368,1220 Z", fill: "url(#sw_hoop)", stroke: "#1e293b", "stroke-width": 2 }, bkt);

  // Translucent falling water droplets below the dripping bucket base
  [405, 472, 540, 610, 675].forEach((dx, idx) => {
    const drop = el("ellipse", { cx: dx, cy: 1295, rx: 11, ry: 18, fill: "#d8f5ef", opacity: "0.88" }, bkt);
    tl.fromTo(drop, { y: -12, opacity: 0.9 }, { y: 38, opacity: 0.15, duration: 0.85, repeat: 4, ease: "power1.in" }, idx * 0.14);
  });

  tl.fromTo(bkt, { y: 34, rotation: -1.5, svgOrigin: "540 1100" }, { y: -42, rotation: 1.5, duration: dur, ease: "sine.inOut" }, 0);
  tl.fromTo(rope, { attr: { y1: 929 } }, { attr: { y1: 853 }, duration: dur, ease: "sine.inOut" }, 0);
"""

    if rig == "ship_hoist_bucket":
        sail_tag = str(params.get("sail_symbol") or "cross").lower()
        return f"""
  // High-detail Spanish caravel bow, rigging ropes, curved shaded sails, sailor & rising wooden bucket
  const shipG = el("g", {{ id: "sw-ship" }}, worldG);
  const sailG = el("linearGradient", {{ id: "sw_sail", x1: "0%", y1: "0%", x2: "100%", y2: "0%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#c9c0ad" }}, sailG);
  el("stop", {{ offset: "45%", "stop-color": "#f4efe4" }}, sailG);
  el("stop", {{ offset: "100%", "stop-color": "#dfd8c8" }}, sailG);
  const hullG = el("linearGradient", {{ id: "sw_hull", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#a86c39" }}, hullG);
  el("stop", {{ offset: "55%", "stop-color": "#875227" }}, hullG);
  el("stop", {{ offset: "100%", "stop-color": "#5e3616" }}, hullG);

  // Diagonal rigging stays & masts
  [[625,215,345,865],[625,215,825,885],[925,115,675,885],[925,115,1120,885]].forEach(([x1,y1,x2,y2]) =>
    el("line", {{ x1, y1, x2, y2, stroke: "#2b1d12", "stroke-width": 4.2, opacity: "0.75" }}, shipG)
  );
  el("rect", {{ x: 616, y: 205, width: 18, height: 690, fill: "#5e3315" }}, shipG);
  el("rect", {{ x: 916, y: 105, width: 20, height: 790, fill: "#5e3315" }}, shipG);
  // Fluttering red masthead pennants
  el("polygon", {{ points: "625,205 685,220 625,235", fill: "#b91c1c" }}, shipG);
  el("polygon", {{ points: "925,105 1005,122 925,140", fill: "#b91c1c" }}, shipG);

  // Billowing curved sails with Templar/Spanish cross
  el("path", {{ d: "M445,275 Q625,255 805,275 Q818,415 805,545 Q625,565 445,545 Q458,415 445,275 Z", fill: "url(#sw_sail)", stroke: "#b8ae99", "stroke-width": 3 }}, shipG);
  el("path", {{ d: "M735,170 Q925,145 1115,170 Q1128,340 1115,500 Q925,520 735,500 Q748,340 735,170 Z", fill: "url(#sw_sail)", stroke: "#b8ae99", "stroke-width": 3 }}, shipG);
  {"el('path', { d: 'M612,320 L638,320 L638,382 L688,382 L688,408 L638,408 L638,495 L612,495 L612,408 L562,408 L562,382 L612,382 Z', fill: '#9f1222' }, shipG); el('path', { d: 'M910,220 L940,220 L940,295 L1002,295 L1002,325 L940,325 L940,445 L910,445 L910,325 L848,325 L848,295 L910,295 Z', fill: '#9f1222' }, shipG);" if sail_tag == "cross" else ""}

  // Articulated sailor silhouette holding rope at bow
  const sailor = el("g", {{}}, shipG);
  el("circle", {{ cx: 485, cy: 705, r: 28, fill: "#18100a" }}, sailor);
  el("ellipse", {{ cx: 485, cy: 672, rx: 44, ry: 11, fill: "#18100a" }}, sailor);
  el("path", {{ d: "M448,745 Q485,738 522,745 L514,885 L456,885 Z", fill: "#18100a" }}, sailor);
  el("path", {{ d: "M465,775 L410,805", stroke: "#18100a", "stroke-width": 20, "stroke-linecap": "round" }}, sailor);

  // Shaded caravel hull + plank lines + sea shadow + crisp white waterline wake
  el("ellipse", {{ cx: 690, cy: 1315, rx: 430, ry: 42, fill: "#1f4741", opacity: "0.52" }}, shipG);
  el("path", {{ d: "M305,845 L685,845 L692,905 L1145,905 L1145,1315 C740,1340 395,1275 305,845 Z", fill: "url(#sw_hull)", stroke: "#4a270e", "stroke-width": 5 }}, shipG);
  for (let py = 890; py <= 1220; py += 52) {{
    el("line", {{ x1: 345 + (py - 890) * 0.28, y1: py, x2: 1140, y2: py, stroke: "#4a270e", "stroke-width": 3.5, opacity: "0.6" }}, shipG);
  }}
  el("path", {{ d: "M425,1295 Q760,1328 1145,1305", fill: "none", stroke: "#e7f7f4", "stroke-width": 8, "stroke-linecap": "round" }}, shipG);
  tl.fromTo(shipG, {{ y: -9, rotation: -1.1, svgOrigin: "780 1120" }}, {{ y: 12, rotation: 1.2, duration: 2.4, yoyo: true, repeat: 2, ease: "sine.inOut" }}, 0);

  // Rope + Tilted wooden bucket hoisted cleanly to bow deck
  const rope = el("line", {{ x1: 412, y1: 805, x2: 175, y2: 1135, stroke: "#3b2310", "stroke-width": 5 }}, worldG);
  const bucketG = el("g", {{ id: "sw-bucket" }}, worldG);
  el("path", {{ d: "M128,1140 A48,44 0 0,1 224,1140", fill: "none", stroke: "#3f3f46", "stroke-width": 6 }}, bucketG);
  el("polygon", {{ points: "132,1140 220,1140 210,1232 142,1232", fill: "#9e5a26", stroke: "#4a240a", "stroke-width": 4 }}, bucketG);
  el("ellipse", {{ cx: 176, cy: 1142, rx: 42, ry: 12, fill: "#86cbc1" }}, bucketG);
  el("rect", {{ x: 136, y: 1162, width: 80, height: 9, fill: "#cbd5e1" }}, bucketG);
  el("rect", {{ x: 140, y: 1200, width: 72, height: 8, fill: "#cbd5e1" }}, bucketG);
  tl.fromTo(bucketG, {{ x: 0, y: 45 }}, {{ x: 205, y: -325, duration: dur * 0.72, ease: "power2.inOut" }}, 0.15);
  tl.fromTo(rope, {{ attr: {{ x2: 175, y2: 1180 }} }}, {{ attr: {{ x2: 380, y2: 855 }}, duration: dur * 0.72, ease: "power2.inOut" }}, 0.15);
"""

    if rig == "continent_flow_and_mountains":
        continent = str(params.get("continent") or "south_america").lower()
        c_data = CONTINENT_PATHS.get(continent, CONTINENT_PATHS["south_america"])
        reverse_flow = bool(params.get("reverse_flow", True))
        show_mountains = bool(params.get("show_mountains", True))
        tribs = c_data.get("tribs") or []
        return f"""
  const mapG = el("g", {{ id: "sw-continent" }}, worldG);
  const landG = el("linearGradient", {{ id: "sw_land", x1: "0%", y1: "0%", x2: "100%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#39a838" }}, landG);
  el("stop", {{ offset: "50%", "stop-color": "#1e7e24" }}, landG);
  el("stop", {{ offset: "100%", "stop-color": "#125219" }}, landG);

  // Soft interior ocean rim glow + crisp geographic silhouette
  el("path", {{ d: "{c_data['path']}", fill: "none", stroke: "#38bdf8", "stroke-width": 16, opacity: "0.22", filter: "url(#soft_glow)" }}, mapG);
  el("path", {{ d: "{c_data['path']}", fill: "url(#sw_land)", stroke: "#d9f99d", "stroke-width": 4.2 }}, mapG);

  // Soft radial rainforest terrain relief clipped inside continent
  const cClip = el("clipPath", {{ id: "sw_cclip" }}, defs);
  el("path", {{ d: "{c_data['path']}" }}, cClip);
  const relDark = el("radialGradient", {{ id: "sw_reldark", cx: "50%", cy: "50%", r: "50%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#052e16", "stop-opacity": "0.55" }}, relDark);
  el("stop", {{ offset: "100%", "stop-color": "#052e16", "stop-opacity": "0" }}, relDark);
  const relLight = el("radialGradient", {{ id: "sw_rellight", cx: "50%", cy: "50%", r: "50%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#84cc16", "stop-opacity": "0.38" }}, relLight);
  el("stop", {{ offset: "100%", "stop-color": "#84cc16", "stop-opacity": "0" }}, relLight);
  const reliefG = el("g", {{ "clip-path": "url(#sw_cclip)" }}, mapG);
  el("ellipse", {{ cx: 520, cy: 950, rx: 290, ry: 310, fill: "url(#sw_reldark)" }}, reliefG);
  el("ellipse", {{ cx: 690, cy: 1090, rx: 210, ry: 250, fill: "url(#sw_rellight)" }}, reliefG);

  // Fine tributary network feeding main glowing river
  {json.dumps(tribs)}.forEach(td => {{
    el("path", {{ d: td, fill: "none", stroke: "#bae6fd", "stroke-width": 4, "stroke-linecap": "round", opacity: "0.65" }}, mapG);
  }});
  const routeGlow = el("path", {{ d: "{c_data['river']}", fill: "none", stroke: "#5eead4", "stroke-width": 32, "stroke-linecap": "round", opacity: "0.52", filter: "url(#soft_glow)" }}, mapG);
  const routeCore = el("path", {{ d: "{c_data['river']}", fill: "none", stroke: "#f0fdfa", "stroke-width": 14, "stroke-linecap": "round", "stroke-dasharray": "42 20" }}, mapG);
  tl.fromTo(routeCore, {{ attr: {{ "stroke-dashoffset": {"-220" if reverse_flow else "220"} }} }}, {{ attr: {{ "stroke-dashoffset": {"220" if reverse_flow else "-220"} }}, duration: dur, ease: "none" }}, 0);
  tl.fromTo(routeGlow, {{ opacity: 0.32 }}, {{ opacity: 0.72, duration: 1.4, yoyo: true, repeat: 2 }}, 0);

  // Two-tone 3D-shaded mountain cones rising sequentially along ridge
  if ({'true' if show_mountains else 'false'}) {{
    const sp = el("path", {{ d: "{c_data['spine']}", fill: "none" }}, mapG);
    const totalL = sp.getTotalLength ? sp.getTotalLength() : 960;
    const count = 28;
    for (let i = 0; i < count; i++) {{
      const pt = sp.getPointAtLength ? sp.getPointAtLength((i / (count - 1)) * totalL) : {{ x: 280 + i * 5, y: 650 + i * 36 }};
      const pk = el("g", {{}}, mapG);
      el("polygon", {{ points: `${{pt.x}},${{pt.y - 28}} ${{pt.x - 18}},${{pt.y + 8}} ${{pt.x}},${{pt.y + 8}}`, fill: "#543620" }}, pk);
      el("polygon", {{ points: `${{pt.x}},${{pt.y - 28}} ${{pt.x}},${{pt.y + 8}} ${{pt.x + 18}},${{pt.y + 8}}`, fill: "#9c6b45" }}, pk);
      el("polygon", {{ points: `${{pt.x}},${{pt.y - 28}} ${{pt.x - 6}},${{pt.y - 13}} ${{pt.x + 6}},${{pt.y - 13}}`, fill: "#f8fafc", opacity: "0.85" }}, pk);
      tl.fromTo(pk, {{ scale: 0.32, opacity: 0.35, svgOrigin: `${{pt.x}} ${{pt.y}}` }}, {{ scale: 1.15, opacity: 1, duration: 0.55, ease: "back.out(1.7)" }}, (i / count) * (dur * 0.45));
    }}
  }}
"""

    if rig == "dusk_wave_surfer":
        show_surfer = bool(params.get("show_surfer", True))
        return f"""
  // Multi-layered breaking tidal bore wave with shaded trough, vertical ribs, foam & dynamic stick surfer!
  const wGrad = el("linearGradient", {{ id: "sw_wavegrad", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
  el("stop", {{ offset: "0%", "stop-color": "#c99f6d" }}, wGrad);
  el("stop", {{ offset: "38%", "stop-color": "#8f653d" }}, wGrad);
  el("stop", {{ offset: "100%", "stop-color": "#4f321e" }}, wGrad);

  const waveG = el("g", {{ id: "sw-wave" }}, worldG);
  el("path", {{
    d: "M-120,760 Q140,712 415,745 Q745,785 1220,745 L1220,1045 Q840,1012 460,1045 Q140,1022 -120,1050 Z",
    fill: "url(#sw_wavegrad)", stroke: "#e7d4ba", "stroke-width": 5
  }}, waveG);
  // Glossy cylindrical water curl streaks + subtle vertical depth ribs
  el("path", {{ d: "M-80,825 Q320,865 1180,820", fill: "none", stroke: "#f3dec2", "stroke-width": 6, opacity: "0.28", filter: "url(#soft_glow)" }}, waveG);
  el("path", {{ d: "M-80,910 Q380,880 1180,925", fill: "none", stroke: "#f3dec2", "stroke-width": 5, opacity: "0.22" }}, waveG);
  [650, 745, 860, 935].forEach(rx =>
    el("path", {{ d: `M${{rx}},755 Q${{rx + 28}},900 ${{rx + 12}},1038`, fill: "none", stroke: "#f8ebd9", "stroke-width": 2.4, opacity: "0.35" }}, waveG)
  );

  // Feathered white foam cloud crest
  for (let i = 0; i < 24; i++) {{
    const fx = -40 + i * 54;
    const fy = 740 + Math.sin(i * 0.85) * 14;
    const fm = el("circle", {{ cx: fx, cy: fy, r: 22 + (i % 3) * 13, fill: "#f7f1e8", opacity: "0.82", filter: "url(#soft_glow)" }}, waveG);
    tl.fromTo(fm, {{ y: 0, scale: 0.88 }}, {{ y: -15, scale: 1.16, duration: 1.1, yoyo: true, repeat: 3 }}, (i % 5) * 0.14);
  }}
  el("path", {{ d: "M-120,1035 Q120,1005 360,1040 T840,1035 T1220,1040 L1220,1065 L-120,1065 Z", fill: "#efe5dc", opacity: "0.88" }}, waveG);
  tl.fromTo(waveG, {{ scaleY: 0.35, y: 120, svgOrigin: "540 1040" }}, {{ scaleY: 1.04, y: 0, duration: Math.min(2.0, dur * 0.45), ease: "power2.out" }}, 0);

  if ({'true' if show_surfer else 'false'}) {{
    const surfG = el("g", {{ id: "sw-surfer" }}, worldG);
    // Surfboard with shadow + crimson center stripe
    el("ellipse", {{ cx: 642, cy: 768, rx: 122, ry: 22, transform: "rotate(-10 642 768)", fill: "#1f1208", opacity: "0.35" }}, surfG);
    el("ellipse", {{ cx: 640, cy: 758, rx: 122, ry: 21, transform: "rotate(-10 640 758)", fill: "#f8fafc", stroke: "#334155", "stroke-width": 4 }}, surfG);
    el("line", {{ x1: 525, y1: 778, x2: 755, y2: 738, stroke: "#dc2626", "stroke-width": 8, "stroke-linecap": "round" }}, surfG);
    // Dynamic leaning surfer silhouette + subtle top rim light
    el("circle", {{ cx: 642, cy: 522, r: 35, fill: "#111116" }}, surfG);
    el("path", {{ d: "M620,502 A30,30 0 0,1 664,502", fill: "none", stroke: "#94a3b8", "stroke-width": 3, opacity: "0.5" }}, surfG);
    el("path", {{ d: "M644,558 Q638,605 634,655", fill: "none", stroke: "#111116", "stroke-width": 34, "stroke-linecap": "round" }}, surfG);
    el("path", {{ d: "M635,582 Q582,608 510,584", fill: "none", stroke: "#111116", "stroke-width": 21, "stroke-linecap": "round" }}, surfG);
    el("path", {{ d: "M646,576 Q710,556 778,576", fill: "none", stroke: "#111116", "stroke-width": 21, "stroke-linecap": "round" }}, surfG);
    el("path", {{ d: "M626,650 Q602,702 595,755", fill: "none", stroke: "#111116", "stroke-width": 25, "stroke-linecap": "round" }}, surfG);
    el("path", {{ d: "M642,650 Q672,695 684,742", fill: "none", stroke: "#111116", "stroke-width": 25, "stroke-linecap": "round" }}, surfG);
    tl.fromTo(surfG, {{ x: -48, y: 28, rotation: -5, svgOrigin: "640 720" }}, {{ x: 58, y: -12, rotation: 5, duration: 1.9, yoyo: true, repeat: 2, ease: "sine.inOut" }}, 0.1);
  }}
"""

    if rig == "rocket_orbit_arc":
        return f"""
  const arcD = "M130,1240 Q540,560 950,1180";
  el("path", {{ d: arcD, fill: "none", stroke: "{accent}", "stroke-width": 6, "stroke-dasharray": "22 14", opacity: "0.75" }}, worldG);
  const craft = el("g", {{ id: "sw-craft" }}, worldG);
  el("path", {{ d: "M0,-55 C24,-22 24,25 18,45 L-18,45 C-24,25 -24,-22 0,-55 Z", fill: "#f8fafc", stroke: "#cbd5e1", "stroke-width": 3 }}, craft);
  el("path", {{ d: "M0,-55 C14,-35 16,-18 16,-15 L-16,-15 C-16,-18 -14,-35 0,-55 Z", fill: "#ef4444" }}, craft);
  el("circle", {{ cx: 0, cy: 4, r: 10, fill: "#38bdf8" }}, craft);
  el("polygon", {{ points: "-12,45 12,45 0,92", fill: "#fbbf24", filter: "url(#soft_glow)" }}, craft);
  tl.fromTo(craft, {{ x: 185, y: 1120, rotation: 38 }}, {{ x: 870, y: 1060, rotation: 128, duration: dur, ease: "power1.inOut" }}, 0);
  const sat = el("circle", {{ cx: 540, cy: 900, r: 18, fill: "{accent}", filter: "url(#soft_glow)" }}, worldG);
  tl.fromTo(sat, {{ scale: 0.7 }}, {{ scale: 1.35, duration: 1.1, yoyo: true, repeat: 3 }}, 0);
"""

    if rig == "deep_dive_submersible":
        return f"""
  const probe = el("g", {{ id: "sw-probe" }}, worldG);
  el("polygon", {{ points: "540,860 350,1360 730,1360", fill: "#fde047", opacity: "0.22", filter: "url(#soft_glow)" }}, probe);
  el("rect", {{ x: 430, y: 740, width: 220, height: 115, rx: 56, fill: "#f59e0b", stroke: "#78350f", "stroke-width": 5 }}, probe);
  el("circle", {{ cx: 505, cy: 798, r: 28, fill: "#7dd3fc", stroke: "#0f172a", "stroke-width": 6 }}, probe);
  el("rect", {{ x: 480, y: 705, width: 120, height: 42, rx: 14, fill: "#d97706" }}, probe);
  tl.fromTo(probe, {{ y: -150 }}, {{ y: 310, duration: dur * 0.85, ease: "power2.inOut" }}, 0);
  const sn = el("circle", {{ cx: 540, cy: 1120, r: 80, fill: "none", stroke: "{accent}", "stroke-width": 5, opacity: "0.75" }}, worldG);
  tl.fromTo(sn, {{ attr: {{ r: 60 }}, opacity: 0.85 }}, {{ attr: {{ r: 290 }}, opacity: 0, duration: 1.8, repeat: 2 }}, 0.2);
"""

    if rig == "scale_twin_compare":
        left_lbl = str(params.get("left_label") or "ANTES").upper()[:12]
        right_lbl = str(params.get("right_label") or "DESPUÉS").upper()[:12]
        return f"""
  el("rect", {{ x: 185, y: 760, width: 295, height: 520, rx: 32, fill: "rgba(15,23,42,0.78)", stroke: "{accent}", "stroke-width": 4 }}, worldG);
  el("rect", {{ x: 600, y: 640, width: 295, height: 640, rx: 32, fill: "rgba(251,191,36,0.22)", stroke: "#fbbf24", "stroke-width": 4 }}, worldG);
  const bL = el("rect", {{ x: 225, y: 980, width: 215, height: 240, rx: 20, fill: "{accent}", opacity: "0.85" }}, worldG);
  const bR = el("rect", {{ x: 640, y: 720, width: 215, height: 500, rx: 20, fill: "#fbbf24", filter: "url(#soft_glow)" }}, worldG);
  const tL = el("text", {{ x: 332, y: 1345, "text-anchor": "middle", fill: "#ffffff", "font-size": 34, "font-weight": 800, "data-layout-allow-safe-zone": "" }}, worldG);
  tL.textContent = "{left_lbl}";
  const tR = el("text", {{ x: 747, y: 1345, "text-anchor": "middle", fill: "#fde047", "font-size": 34, "font-weight": 800, "data-layout-allow-safe-zone": "" }}, worldG);
  tR.textContent = "{right_lbl}";
  tl.fromTo(bL, {{ scaleY: 0.25, svgOrigin: "332 1220" }}, {{ scaleY: 1, duration: 1.0, ease: "power3.out" }}, 0.05);
  tl.fromTo(bR, {{ scaleY: 0.15, svgOrigin: "747 1220" }}, {{ scaleY: 1, duration: 1.3, ease: "elastic.out(1,0.65)" }}, 0.25);
"""

    return f"""
  const focal = el("circle", {{ cx: 540, cy: 960, r: 220, fill: "url(#glow_accent)", opacity: "0.55" }}, worldG);
  tl.fromTo(focal, {{ scale: 0.85, svgOrigin: "540 960" }}, {{ scale: 1.18, duration: dur, ease: "sine.inOut" }}, 0);
"""


def _callouts_js(callouts: list[dict], cloud_intro: bool) -> str:
    """Renders dashed callout pills, vertical rulers, map tags, animated counters & layered parting clouds."""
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
  el("line", {{ x1: {x + 125}, y1: {y - h // 2}, x2: {x + 125}, y2: {y + h // 2}, stroke: "#fde047", "stroke-width": 5 }}, rG_{ci});
  el("line", {{ x1: {x + 100}, y1: {y - h // 2}, x2: {x + 150}, y2: {y - h // 2}, stroke: "#fde047", "stroke-width": 5 }}, rG_{ci});
  el("line", {{ x1: {x + 100}, y1: {y + h // 2}, x2: {x + 150}, y2: {y + h // 2}, stroke: "#fde047", "stroke-width": 5 }}, rG_{ci});
  el("rect", {{ x: {x - 105}, y: {y - 44}, width: 200, height: 88, rx: 22, fill: "rgba(18,18,24,0.88)", stroke: "rgba(255,255,255,0.18)", "stroke-width": 2.5 }}, rG_{ci});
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
            w = max(175, min(330, 56 + len(text) * 24))
            lines.append(f"""
  const mG_{ci} = el("g", {{ opacity: "0", "data-layout-ignore": "" }}, worldG);
  el("rect", {{ x: {x - w // 2}, y: {y - 34}, width: {w}, height: 68, rx: 20, fill: "rgba(12,26,48,0.92)", stroke: "rgba(125,211,252,0.45)", "stroke-width": 2.5 }}, mG_{ci});
  const mt_{ci} = el("text", {{ x: {x}, y: {y + 12}, "text-anchor": "middle", fill: "#bae6fd", "font-size": 34, "font-weight": 800, "data-layout-allow-safe-zone": "", "data-layout-allow-occlusion": "" }}, mG_{ci});
  mt_{ci}.textContent = {json.dumps(text)};
  tl.fromTo(mG_{ci}, {{ opacity: 0, scale: 0.85, svgOrigin: "{x} {y}" }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "back.out(1.6)" }}, {t_on});
""")
        else:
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
  // Multi-puff soft parting cumulus clouds at t=0
  const clWrap = el("g", { id: "sw-clouds-intro" }, svg);
  const cLeft = el("g", {}, clWrap);
  [[260,440,290,175],[440,540,210,130],[310,980,260,150],[180,760,230,145]].forEach(([cx,cy,rx,ry]) =>
    el("ellipse", { cx, cy, rx, ry, fill: "#f8fafc", opacity: "0.78", filter: "url(#soft_glow)" }, cLeft)
  );
  const cRight = el("g", {}, clWrap);
  [[820,660,280,165],[660,820,210,125],[780,1280,270,155],[580,1110,190,120]].forEach(([cx,cy,rx,ry]) =>
    el("ellipse", { cx, cy, rx, ry, fill: "#ffffff", opacity: "0.76", filter: "url(#soft_glow)" }, cRight)
  );
  tl.fromTo(cLeft, { x: 0, opacity: 0.88 }, { x: -780, opacity: 0, duration: 1.65, ease: "power2.inOut" }, 0);
  tl.fromTo(cRight, { x: 0, opacity: 0.88 }, { x: 780, opacity: 0, duration: 1.65, ease: "power2.inOut" }, 0);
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
