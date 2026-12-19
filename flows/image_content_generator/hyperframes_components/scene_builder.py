"""Reusable Pure-Code HyperFrames Scene & Component Library.

Builds high-motion 1080x1920 HyperFrames projects combining:
- 12 procedural SVG+GSAP animated studio components (anatomy, fluid/nerve flow, gauges, cross-sections)
- 42 curated open-source medical & scientific SVGs (`assets_svg/` from Bioicons, Servier CC-BY-3.0, Healthicons CC0)
  rendered via `svg_asset_stage` with dynamic GSAP overlay FX (sparks, pulse rings, scanner, slash, O2 bubbles).
"""

import json
import shutil
from pathlib import Path

try:
    from .story_worlds import build_story_world_scene_js
    from .world_atlas import (
        build_world_atlas_scene_js,
        get_atlas_scene_extra_html,
        get_world_atlas_head_tags,
        stage_world_atlas_assets,
    )
except ImportError:
    from story_worlds import build_story_world_scene_js
    from world_atlas import (
        build_world_atlas_scene_js,
        get_atlas_scene_extra_html,
        get_world_atlas_head_tags,
        stage_world_atlas_assets,
    )

COMP_DIR = Path(__file__).resolve().parent
ASSETS_SVG_DIR = COMP_DIR / "assets_svg"
LIB_THREE_JS = COMP_DIR / "lib" / "three.min.js"
MANIFEST_FILE = COMP_DIR / "manifest.json"
REPO_BASE = COMP_DIR.parents[2]
FONTS_DIR = REPO_BASE / "flows" / "curiosity_image_generator" / "resources" / "fonts"
SFX_SWOOSH = REPO_BASE / "flows" / "image_content_generator" / "resources" / "sfx" / "swoosh.mp3"

# Atmospheric dark-to-warm radial palettes
MOOD_BG = {
    "sleep_night": ("#151428", "#2d2444", "#12101e", "#8b93f8"),
    "cold_blue": ("#0d1b2a", "#183956", "#0b1420", "#67d4ff"),
    "skin_warm": ("#1b1418", "#3d242a", "#181014", "#f6c19e"),
    "medical_red": ("#1f1018", "#481c2b", "#180c12", "#fb7185"),
    "sun_gold": ("#1c140e", "#452d14", "#17100b", "#fbbf24"),
    "tech_navy": ("#0d1829", "#1d3557", "#0a1220", "#38bdf8"),
    "science_teal": ("#0c1e1d", "#14423c", "#091716", "#34d399"),
    "finance_emerald": ("#0c1d15", "#163d2b", "#08140f", "#4ade80"),
}

COMMON_CSS = """
  #root { position: absolute; inset: 0; overflow: hidden; font-family: 'Montserrat', sans-serif; }
  .bg-stage { position: absolute; inset: 0; }
  .hero-svg { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
  .oss-stage { position: absolute; left: 190px; top: 470px; width: 700px; height: 600px; display: flex; align-items: center; justify-content: center; pointer-events: none; }
  .oss-img { width: 520px; height: 470px; object-fit: contain; border-radius: 36px; filter: drop-shadow(0 24px 48px rgba(0, 0, 0, 0.65)); }
  .stat-pill-wrap { position: absolute; left: 140px; right: 140px; top: 1120px; display: flex; justify-content: center; pointer-events: none; z-index: 20; }
  .stat-pill {
    display: inline-flex; align-items: center; gap: 14px; padding: 18px 36px; border-radius: 22px;
    background: rgba(18, 22, 34, 0.88); border: 1.5px solid rgba(255, 255, 255, 0.16);
    box-shadow: 0 18px 42px rgba(0, 0, 0, 0.55); color: #ffffff;
    font-size: 36px; font-weight: 800; letter-spacing: 1.5px; text-transform: uppercase;
  }
  .stat-dot { width: 14px; height: 14px; border-radius: 50%; flex-shrink: 0; }
"""

COMMON_PRNG_JS = """
  function mulberry32(a) {
    return function() {
      var t = a += 0x6D2B79F5;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function el(tag, attrs, parent) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const k in attrs) node.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(node);
    return node;
  }
  function seedBokeh(svg, rand, color, count) {
    const g = el("g", { class: "bokeh-layer", "data-layout-ignore": "" }, svg);
    const orbs = [];
    for (let i = 0; i < count; i++) {
      const cx = 200 + rand() * 680;
      const cy = 340 + rand() * 920;
      const r = 36 + rand() * 92;
      const op = (0.06 + rand() * 0.13).toFixed(3);
      const gid = "bk_" + Math.floor(rand() * 1e7);
      const defs = svg.querySelector("defs");
      const rg = el("radialGradient", { id: gid, cx: "50%", cy: "50%", r: "50%" }, defs);
      el("stop", { offset: "0%", "stop-color": color, "stop-opacity": op }, rg);
      el("stop", { offset: "100%", "stop-color": color, "stop-opacity": "0" }, rg);
      const c = el("circle", { cx, cy, r, fill: `url(#${gid})` }, g);
      orbs.push({ c, dx: (rand() - 0.5) * 90, dy: (rand() - 0.5) * 105, ds: 0.88 + rand() * 0.25 });
    }
    return orbs;
  }
  function addCameraAndBokeh(camIn, worldG, orbs, dur, isFirst) {
    if (!isFirst) {
      tl.fromTo(camIn, { scale: 1.12, y: 32, svgOrigin: "540 800" }, { scale: 1.0, y: 0, duration: 0.44, ease: "power3.out" }, 0);
    }
    tl.fromTo(worldG, { scale: isFirst ? 0.96 : 1.0, y: 0, svgOrigin: "540 800" }, { scale: 1.07, y: -14, duration: dur, ease: "sine.inOut" }, 0);
    orbs.forEach((o, i) => {
      tl.fromTo(o.c, { x: 0, y: 0, scale: 0.92 }, { x: o.dx, y: o.dy, scale: o.ds, duration: dur * 0.5, yoyo: true, repeat: 1, ease: "sine.inOut" }, (i % 3) * 0.1);
    });
  }
"""

SHARED_SVG_DEFS = """
    <defs>
      <radialGradient id="glow_accent" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="{accent}" stop-opacity="0.85"/>
        <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
      </radialGradient>
      <filter id="soft_glow" x="-25%" y="-25%" width="150%" height="150%">
        <feGaussianBlur stdDeviation="8" result="blur"/>
        <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
      <linearGradient id="skin_cyl" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#9e6b52"/><stop offset="35%" stop-color="#e7b698"/><stop offset="75%" stop-color="#c98e70"/><stop offset="100%" stop-color="#7c4e3a"/>
      </linearGradient>
      <radialGradient id="palm_highlight" cx="45%" cy="40%" r="60%">
        <stop offset="0%" stop-color="#fde2d2" stop-opacity="0.75"/><stop offset="100%" stop-color="#c98e70" stop-opacity="0"/>
      </radialGradient>
      <radialGradient id="palm_shadow" cx="50%" cy="50%" r="55%">
        <stop offset="0%" stop-color="#6b3e2b" stop-opacity="0.65"/><stop offset="100%" stop-color="#9e6b52" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="artery_cyl" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#7f1d1d"/><stop offset="40%" stop-color="#be123c"/><stop offset="100%" stop-color="#4c0519"/>
      </linearGradient>
      <linearGradient id="nerve_cyl" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#a16207"/><stop offset="45%" stop-color="#facc15"/><stop offset="100%" stop-color="#78350f"/>
      </linearGradient>
      <radialGradient id="brain_grad" cx="40%" cy="35%" r="65%">
        <stop offset="0%" stop-color="#f9a8d4"/><stop offset="100%" stop-color="#be185d"/>
      </radialGradient>
      <linearGradient id="ceramic_cyl" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#d6d3d1"/><stop offset="30%" stop-color="#fafaf9"/><stop offset="100%" stop-color="#a8a29e"/>
      </linearGradient>
      <linearGradient id="tissue_gold" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#d97706"/><stop offset="100%" stop-color="#451a03"/>
      </linearGradient>
      <radialGradient id="soil_orb" cx="35%" cy="30%" r="65%">
        <stop offset="0%" stop-color="#fde047"/><stop offset="100%" stop-color="#a16207"/>
      </radialGradient>
      <linearGradient id="amber_body" x1="0%" y1="0%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#f59e0b"/><stop offset="35%" stop-color="#fde047"/><stop offset="100%" stop-color="#b45309"/>
      </linearGradient>
      <linearGradient id="amber_ring" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="#fde047"/><stop offset="100%" stop-color="#f97316"/>
      </linearGradient>
      <radialGradient id="earth_grad" cx="35%" cy="30%" r="70%">
        <stop offset="0%" stop-color="#38bdf8"/><stop offset="70%" stop-color="#1d4ed8"/><stop offset="100%" stop-color="#0f172a"/>
      </radialGradient>
      <radialGradient id="sphere_shade" cx="32%" cy="28%" r="72%">
        <stop offset="0%" stop-color="#ffffff" stop-opacity="0.18"/>
        <stop offset="62%" stop-color="#000000" stop-opacity="0"/>
        <stop offset="100%" stop-color="#000000" stop-opacity="0.58"/>
      </radialGradient>
    </defs>
"""

THREEJS_COMPONENTS = {
    "threejs_dna_helix": "True 3D WebGL rotating DNA double helix with PBR nucleotide rungs and ascending camera dive",
    "threejs_neuron_synapse": "True 3D WebGL neuron soma with 7 curved TubeGeometry axons firing glowing neurotransmitter spheres",
    "threejs_cell_membrane": "True 3D WebGL lipid bilayer sphere wall with opening ion-channel gate and interacting 3D pathogens/ions",
    "threejs_blood_tunnel": "True 3D WebGL camera fly-through inside an artery tunnel with tumbling red blood cells and O2 orbs",
}

PROCEDURAL_COMPONENTS = {
    **THREEJS_COMPONENTS,
    "hand_nerve": "Detailed anatomical human hand & forearm with muscle shading, creases, translucent bones & tingling nerve branches",
    "blood_vs_nerve": "Cylindrical red blood vessel with flowing red blood cells contrasted with glowing golden neural cable",
    "nerve_to_brain": "Bundle of 5 curved nerve fibers shooting glowing electrical impulses upward into a pulsing human brain",
    "nerve_compression": "Descending pressure/bone block visibly crushing a nerve cable while signals rebound",
    "oscilloscope_drop": "Live green sine-wave oscilloscope dropping to 0% flat red line with blocked signal packets",
    "tissue_cross_section": "Wavy anatomical skin/tissue cross-section over golden tissue globules with narrowing vessel and O2 bubbles",
    "decompression_burst": "Pinched nerve snapping open elastically with surging voltage flood and radial shockwaves",
    "recovery_dial": "Sweeping emerald-teal circular timer dial with calm harmonic stabilization wave",
    "radial_gauge": "Animated percentage gauge ring (customizable % e.g. 75%) with orbital comet dot & 4 surrounding nodes",
    "cylindrical_container": "3D cylindrical cup/bottle/jar with custom short text band, steam/liquid motion & optional warning slash",
    "price_curve_chart": "Dark glass exponential surge chart curve shooting up to custom badge (e.g. x10) with rising sparks",
    "earth_orbit": "Rotating shaded 3D Earth globe with continents, clouds and orbital halo ring",
    "split_compare": "Side-by-side glowing comparison cards (e.g. ANTES vs DESPUÉS / NORMAL vs ALTERADO) with animated contrast shift",
    "timeline_steps": "3-step vertical causal chain of glowing rings connected by energy tubes with sequential light pulses",
    "cellular_swarm": "Microscopic dark arena with 18 active glowing cells/particles orbiting, colliding & neutralizing targets",
    "wave_spectrum": "Animated 9-bar biological hormone/energy spectrum equalizer with sweeping highlight peak",
    "zoom_anatomy_lens": "Illuminated magnifying reticle sweeping smoothly across a glowing cellular field with scan beams",
}


SVG_CATALOG_DESCRIPTIONS = {
    "human_heart_detailed": "Detailed anatomical human heart with vessels",
    "neuron_pyramidal": "Pyramidal neuron cell",
    "healthy_liver": "Healthy human liver",
    "mitochondria_cc0": "Cell mitochondria",
    "thermometer": "Medical thermometer",
    "magnifying_glass": "Magnifying glass inspection",
    "leaf_plant": "Green plant leaf",
    "brain": "Detailed human brain folds",
    "brain_detailed": "Brain lobes & brainstem",
    "eye": "Anatomical human eye",
    "eye_crosssection": "Eye cross-section lens retina optic nerve",
    "eye_muscles": "Eye muscles and globe",
    "heart_chambers": "Heart cross-section with chambers and valves",
    "heart_conduction": "Heart electrical conduction nodes",
    "lung": "Healthy lungs and trachea",
    "tooth": "Tooth enamel dentin pulp cross-section",
    "stomach": "Stomach and mucosa cross-section",
    "stomach_ulcer": "Stomach inflammation ulcer",
    "kidney": "Human kidney cross-section",
    "liver": "3D shaded human liver",
    "ear": "Inner ear eardrum cochlea",
    "skin_layers": "Skin epidermis dermis follicles cross-section",
    "skin_normal": "Normal skin cellular cross-section",
    "bloodstream": "Bloodstream with red and white cells",
    "aorta": "Body major arteries aorta network",
    "muscle_fiber": "Skeletal muscle fiber striations",
    "fat_cell": "Adipocyte fat cell",
    "retina_cell": "Retina photoreceptor cell",
    "orange_fruit": "Citrus orange fruit",
    "strawberry_fruit": "Fresh strawberry",
    "carrot_veg": "Carrot vegetable",
    "virus_particle": "Detailed virus interior cross-section",
    "receptor_channel": "Cell membrane ion channel gate",
    "bacterium": "Detailed bacterium cell interior",
    "macrophage_cell": "Immune macrophage / dendritic cell engulfing invaders",
    "antibodies_shield": "Antibodies targeting antigens",
    "lymphocyte_cell": "B lymphocyte immune defender",
    "bladder": "Human urinary bladder cross-section",
    "microscope": "Laboratory optical microscope",
    "syringe_dose": "Medical syringe",
    "drug_bottle": "Medicine bottle",
    "blood_flow": "Microscopic blood flow inside vessel",
    "golgi_apparatus": "Cellular Golgi apparatus 3D",
    "enzyme_molecule": "3D metabolic enzyme protein",
    "lemon_citrus": "Fresh citrus lemon",
    "banana_fruit": "Ripe banana potassium source",
    "tomato_veg": "Fresh tomato antioxidant",
    "hi_dna": "DNA double helix",
    "hi_spine": "Human spinal column",
    "hi_skeleton": "Human skeleton",
    "hi_skull": "Human skull",
    "hi_leg": "Human leg",
    "hi_sugar": "Sugar cubes",
    "hi_alcohol": "Alcohol bottle",
    "hi_sleepy": "Sleepy fatigued face",
    "hi_running": "Running human figure",
}


def load_svg_manifest() -> dict:
    if MANIFEST_FILE.exists():
        data = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))
        if data:
            return data
    out = {}
    if ASSETS_SVG_DIR.exists():
        for p in sorted(ASSETS_SVG_DIR.glob("*.svg")):
            out[p.stem] = {
                "file": p.name,
                "description": SVG_CATALOG_DESCRIPTIONS.get(p.stem, p.stem.replace("_", " ")),
            }
    return out


def _build_procedural_js(comp: str, params: dict, scene_idx: int, is_first: bool, accent: str) -> str:
    seed = 101 + scene_idx * 111
    stat_val = str(params.get("stat_value") or "75%").strip()[:10]
    short_label = str(params.get("container_label") or "ENERGÍA").strip().upper()[:10]
    fx_slash = "true" if params.get("warning_slash", True) else "false"
    weight_lbl = str(params.get("weight_label") or "PRESIÓN").strip().upper()[:10]

    if comp == "hand_nerve":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 11);
  const armG = el("g", {{ id: "comp-arm" }}, worldG);
  el("ellipse", {{ cx: 530, cy: 1055, rx: 165, ry: 26, fill: "#04060d", opacity: "0.52" }}, armG);
  el("path", {{
    d: "M425,1045 C422,955 438,875 456,812 C448,790 422,762 390,742 C364,725 358,700 376,690 C395,680 422,704 446,728 " +
       "C452,702 454,670 456,645 L452,556 C452,535 478,533 482,556 L490,636 C496,635 501,635 506,635 L510,522 " +
       "C512,500 540,500 542,524 L544,634 C550,635 555,636 560,638 L572,538 C576,516 602,520 600,544 L594,650 " +
       "C599,654 603,658 607,662 L626,584 C632,564 656,570 650,592 L625,708 C622,756 610,796 592,824 C606,890 612,965 602,1045 Z",
    fill: "url(#skin_cyl)", stroke: "rgba(255,220,198,0.42)", "stroke-width": 2.8, "stroke-linejoin": "round"
  }}, armG);
  el("ellipse", {{ cx: 472, cy: 760, rx: 32, ry: 48, transform: "rotate(-22 472 760)", fill: "url(#palm_highlight)", opacity: "0.55" }}, armG);
  el("ellipse", {{ cx: 582, cy: 745, rx: 22, ry: 52, transform: "rotate(10 582 745)", fill: "url(#palm_shadow)", opacity: "0.42" }}, armG);
  el("ellipse", {{ cx: 530, cy: 718, rx: 38, ry: 34, fill: "url(#palm_shadow)", opacity: "0.38" }}, armG);
  ["M462,812 Q522,822 586,812","M466,826 Q522,834 580,825","M482,782 Q508,742 500,702","M488,710 Q538,705 596,724","M474,686 Q536,680 598,696"].forEach(d =>
    el("path", {{ d, fill: "none", stroke: "rgba(110,55,35,0.38)", "stroke-width": 2.4, "stroke-linecap": "round" }}, armG)
  );
  [[467,578,20],[469,608,22],[472,638,24],[526,548,22],[526,582,24],[526,618,24],[585,565,20],[583,598,22],[580,630,22],[635,606,16],[629,634,18],[622,662,18]].forEach(([jx,jy,jw]) =>
    el("path", {{ d: `M${{jx-jw*0.45}},${{jy}} Q${{jx}},${{jy+4}} ${{jx+jw*0.45}},${{jy}}`, fill: "none", stroke: "rgba(110,55,35,0.36)", "stroke-width": 2.1, "stroke-linecap": "round" }}, armG)
  );
  [[467,556,8],[526,524,9],[586,542,8.5],[638,586,7.5],[385,704,9]].forEach(([fx,fy,fr]) =>
    el("ellipse", {{ cx: fx, cy: fy, rx: fr, ry: fr*1.2, fill: "#fff7ed", opacity: "0.32" }}, armG)
  );
  const boneTint = el("g", {{ opacity: "0.18" }}, armG);
  el("path", {{ d: "M486,1035 L496,825 M550,1035 L556,825", stroke: "#fef3c7", "stroke-width": 13, "stroke-linecap": "round" }}, boneTint);
  el("ellipse", {{ cx: 524, cy: 805, rx: 38, ry: 12, fill: "#fef3c7" }}, boneTint);
  const nervePaths = ["M524,1038 Q522,900 526,775","M526,775 Q468,750 388,708","M526,775 Q482,690 468,562","M526,775 Q526,660 526,530","M526,775 Q568,675 585,548","M526,775 Q604,698 636,592"].map(d =>
    el("path", {{ d, fill: "none", stroke: "#38bdf8", "stroke-width": 4.2, "stroke-linecap": "round", filter: "url(#soft_glow)", opacity: "0.88" }}, armG)
  );
  [[526,775],[388,708],[468,562],[526,530],[585,548],[636,592]].forEach(([nx,ny]) => el("circle", {{ cx: nx, cy: ny, r: 6.5, fill: "#fde047", filter: "url(#soft_glow)" }}, armG));
  const pins = [];
  for (let i = 0; i < 32; i++) {{
    const px = 385 + rand() * 255, py = 525 + rand() * 365, ang = (rand() - 0.5) * 1.5, len = 18 + rand() * 22;
    const ln = el("line", {{ x1: px, y1: py, x2: px + Math.sin(ang)*len, y2: py - Math.cos(ang)*len, stroke: i%2===0?"#fde047":"#67d4ff", "stroke-width": 3.5, "stroke-linecap": "round", opacity: "0" }}, armG);
    pins.push({{ ln, d: (i%8)*0.14, dx: Math.sin(ang)*30, dy: -Math.cos(ang)*30 }});
  }}
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  tl.fromTo(armG, {{ rotation: -3.5, svgOrigin: "515 1030" }}, {{ rotation: 3.5, duration: 1.8, yoyo: true, repeat: 2, ease: "sine.inOut" }}, 0);
  nervePaths.forEach((np, i) => tl.fromTo(np, {{ opacity: 0.4, "stroke-width": 3.8 }}, {{ opacity: 1, "stroke-width": 6.8, duration: 0.55, yoyo: true, repeat: 6, ease: "sine.inOut" }}, i*0.1));
  pins.forEach(p => tl.fromTo(p.ln, {{ opacity: 0, x: 0, y: 0 }}, {{ opacity: 1, x: p.dx, y: p.dy, duration: 0.55, yoyo: true, repeat: 5, ease: "power2.out" }}, p.d));
"""

    if comp == "blood_vs_nerve":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 10);
  const bloodG = el("g", {{ id: "comp-blood" }}, worldG);
  el("rect", {{ x: 160, y: 555, width: 760, height: 150, rx: 75, fill: "url(#artery_cyl)", stroke: "rgba(255,160,180,0.35)", "stroke-width": 3 }}, bloodG);
  el("rect", {{ x: 190, y: 575, width: 700, height: 22, rx: 11, fill: "#ffffff", opacity: "0.22" }}, bloodG);
  const rbcs = [];
  for (let i = 0; i < 8; i++) {{
    const cx = 210 + i * 85, cy = 615 + (i % 2) * 32;
    const rbg = el("g", {{}}, bloodG);
    el("ellipse", {{ cx, cy, rx: 28, ry: 18, fill: "#dc2626", stroke: "#fca5a5", "stroke-width": 2 }}, rbg);
    el("ellipse", {{ cx, cy, rx: 12, ry: 7, fill: "#7f1d1d", opacity: "0.65" }}, rbg);
    rbcs.push({{ rbg, i }});
  }}
  const strike = el("line", {{ x1: 190, y1: 715, x2: 890, y2: 545, stroke: "#ef4444", "stroke-width": 14, "stroke-linecap": "round", "stroke-dasharray": 760, "stroke-dashoffset": 760 }}, bloodG);
  const nerveG = el("g", {{ id: "comp-nerve" }}, worldG);
  el("rect", {{ x: 160, y: 810, width: 760, height: 110, rx: 55, fill: "url(#nerve_cyl)", stroke: "rgba(253,224,71,0.45)", "stroke-width": 3 }}, nerveG);
  const bolt = el("path", {{ d: "M195,865 L320,865 L350,835 L385,895 L420,865 L660,865 L695,830 L730,900 L765,865 L885,865", fill: "none", stroke: "#fef08a", "stroke-width": 6, "stroke-linecap": "round", "stroke-linejoin": "round", filter: "url(#soft_glow)" }}, nerveG);
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  rbcs.forEach(({{ rbg, i }}) => tl.fromTo(rbg, {{ x: -45 }}, {{ x: 95, duration: 2.2, repeat: 1, ease: "none" }}, i * 0.12));
  tl.to(bloodG, {{ opacity: 0.36, duration: 0.8 }}, dur * 0.34);
  tl.fromTo(strike, {{ attr: {{ "stroke-dashoffset": 760 }} }}, {{ attr: {{ "stroke-dashoffset": 0 }}, duration: 0.6, ease: "power3.out" }}, dur * 0.36);
  tl.fromTo(nerveG, {{ opacity: 0.3, scale: 0.94, svgOrigin: "540 865" }}, {{ opacity: 1, scale: 1.04, duration: 0.8, ease: "back.out(1.6)" }}, dur * 0.45);
  tl.fromTo(bolt, {{ opacity: 0.4 }}, {{ opacity: 1, duration: 0.35, yoyo: true, repeat: 6, ease: "sine.inOut" }}, dur * 0.48);
"""

    if comp == "nerve_to_brain":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 11);
  const brainG = el("g", {{ id: "comp-brain" }}, worldG);
  el("circle", {{ cx: 540, cy: 565, r: 120, fill: "url(#glow_accent)", opacity: "0.55" }}, brainG);
  el("path", {{ d: "M440,595 C415,595 405,550 428,528 C425,495 462,468 496,480 C518,458 562,458 584,480 C618,468 655,495 652,528 C675,550 665,595 640,595 C632,625 588,632 540,618 C492,632 448,625 440,595 Z", fill: "url(#brain_grad)", stroke: "#93c5fd", "stroke-width": 3.5 }}, brainG);
  el("path", {{ d: "M475,525 Q510,505 538,530 M542,530 Q575,505 605,525 M470,568 Q505,585 538,562", stroke: "rgba(255,255,255,0.38)", "stroke-width": 4, "stroke-linecap": "round", fill: "none" }}, brainG);
  const impulses = [];
  [-110,-55,0,55,110].forEach((ox, idx) => {{
    const x0 = 540 + ox*1.4, x1 = 540 + ox*0.45;
    el("path", {{ d: `M${{x0}},1040 Q${{540+ox*1.1}},820 ${{x1}},620`, stroke: "rgba(56,189,248,0.38)", "stroke-width": 10, "stroke-linecap": "round", fill: "none" }}, worldG);
    for (let k = 0; k < 3; k++) {{
      const sp = el("circle", {{ cx: x0, cy: 1020, r: 9, fill: k%2===0?"#fde047":"#67d4ff", filter: "url(#soft_glow)" }}, worldG);
      impulses.push({{ sp, dx: x1 - x0, dy: -400, d: idx*0.14 + k*0.65 }});
    }}
  }});
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  tl.fromTo(brainG, {{ scale: 0.94, svgOrigin: "540 555" }}, {{ scale: 1.07, duration: 0.75, yoyo: true, repeat: 6, ease: "sine.inOut" }}, 0);
  impulses.forEach(im => tl.fromTo(im.sp, {{ x: 0, y: 0, opacity: 0.2 }}, {{ x: im.dx, y: im.dy, opacity: 1, duration: 1.2, repeat: 3, ease: "power1.in" }}, im.d));
"""

    if comp == "nerve_compression":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 10);
  el("path", {{ d: "M120,890 L960,890 L960,1040 Q540,1070 120,1040 Z", fill: "rgba(120,53,15,0.45)" }}, worldG);
  el("rect", {{ x: 140, y: 810, width: 290, height: 82, rx: 14, fill: "url(#nerve_cyl)" }}, worldG);
  el("rect", {{ x: 650, y: 810, width: 290, height: 82, rx: 14, fill: "url(#nerve_cyl)" }}, worldG);
  const pinch = el("rect", {{ x: 410, y: 810, width: 260, height: 82, rx: 20, fill: "url(#nerve_cyl)", stroke: "#fde047", "stroke-width": 2.5 }}, worldG);
  const boneG = el("g", {{ id: "comp-bone" }}, worldG);
  el("path", {{ d: "M445,480 L635,480 L615,720 Q650,765 595,785 L485,785 Q430,765 465,720 Z", fill: "url(#ceramic_cyl)", stroke: "#e7e5e4", "stroke-width": 3 }}, boneG);
  const wt = el("text", {{ x: 540, y: 635, "text-anchor": "middle", fill: "#57534e", "font-size": 34, "font-weight": 900 }}, boneG);
  wt.textContent = {json.dumps(weight_lbl)};
  const alertRing = el("circle", {{ cx: 540, cy: 850, r: 45, fill: "none", stroke: "#ef4444", "stroke-width": 7, opacity: "0" }}, worldG);
  const sparks = [0,1,2,3].map(i => el("circle", {{ cx: 180, cy: 850, r: 11, fill: "#67d4ff", filter: "url(#soft_glow)" }}, worldG));
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  tl.fromTo(boneG, {{ y: -110 }}, {{ y: 42, duration: 1.5, ease: "power3.inOut" }}, 0.25);
  tl.fromTo(pinch, {{ scaleY: 1.0, svgOrigin: "540 890" }}, {{ scaleY: 0.26, fill: "#ef4444", duration: 1.2, ease: "power2.inOut" }}, 0.65);
  tl.fromTo(alertRing, {{ attr: {{ r: 40 }}, opacity: 0.95 }}, {{ attr: {{ r: 190 }}, opacity: 0, duration: 1.0, repeat: 3, ease: "power2.out" }}, 1.2);
  sparks.forEach((sp, i) => tl.fromTo(sp, {{ x: 0, opacity: 1 }}, {{ x: 235, opacity: 0.9, duration: 0.65, yoyo: true, repeat: 5, ease: "power1.inOut" }}, i*0.22));
"""

    if comp == "oscilloscope_drop":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 10);
  const cardG = el("g", {{ id: "comp-scope" }}, worldG);
  el("rect", {{ x: 195, y: 540, width: 690, height: 390, rx: 32, fill: "rgba(15,23,42,0.88)", stroke: "rgba(255,255,255,0.16)", "stroke-width": 2.5 }}, cardG);
  const greenWave = el("path", {{ d: "M240,735 Q285,630 330,735 T420,735 T510,735 T600,735 T690,735 T780,735", fill: "none", stroke: "#4ade80", "stroke-width": 8, "stroke-linecap": "round", filter: "url(#soft_glow)" }}, cardG);
  const flatRed = el("line", {{ x1: 240, y1: 735, x2: 840, y2: 735, stroke: "#ef4444", "stroke-width": 8, "stroke-linecap": "round", opacity: "0" }}, cardG);
  const pctTxt = el("text", {{ x: 795, y: 625, "text-anchor": "end", fill: "#4ade80", "font-size": 64, "font-weight": 900 }}, cardG);
  pctTxt.textContent = "100%";
  const barrier = el("rect", {{ x: 528, y: 955, width: 24, height: 105, rx: 10, fill: "#ef4444" }}, worldG);
  const packets = [0,1,2,3,4].map(i => el("circle", {{ cx: 240+i*52, cy: 1008, r: 16, fill: "#fbbf24", filter: "url(#soft_glow)" }}, worldG));
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  const meter = {{ v: 100 }};
  tl.fromTo(greenWave, {{ x: -45, opacity: 1 }}, {{ x: 45, opacity: 0.1, duration: 2.2, ease: "power2.in" }}, 0.2);
  tl.fromTo(flatRed, {{ opacity: 0 }}, {{ opacity: 1, duration: 0.6 }}, 1.8);
  tl.fromTo(meter, {{ v: 100 }}, {{ v: 0, duration: 2.2, ease: "power2.inOut", onUpdate: () => {{ const n = Math.round(meter.v); pctTxt.textContent = n + "%"; if (n < 35) pctTxt.setAttribute("fill", "#f87171"); }} }}, 0.2);
  tl.fromTo(barrier, {{ scaleY: 0.3, svgOrigin: "540 1008" }}, {{ scaleY: 1.08, duration: 0.5, ease: "back.out(1.8)" }}, 0.9);
  packets.forEach((pk, i) => tl.fromTo(pk, {{ x: -30 }}, {{ x: 42, duration: 0.55, yoyo: true, repeat: 7, ease: "sine.inOut" }}, i*0.1));
"""

    if comp == "tissue_cross_section":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 10);
  const tissueG = el("g", {{ id: "comp-tissue" }}, worldG);
  el("path", {{ d: "M0,745 Q180,700 360,745 T720,745 T1080,745 L1080,1920 L0,1920 Z", fill: "url(#tissue_gold)" }}, tissueG);
  el("path", {{ d: "M0,745 Q180,700 360,745 T720,745 T1080,745", fill: "none", stroke: "#f4a29e", "stroke-width": 28, "stroke-linecap": "round" }}, tissueG);
  const globules = [];
  for (let i = 0; i < 24; i++) {{
    const gx = 75 + rand()*930, gy = 840 + rand()*440, gr = 24 + rand()*34;
    const c = el("circle", {{ cx: gx, cy: gy, r: gr, fill: "url(#soil_orb)", opacity: "0.82" }}, tissueG);
    globules.push({{ c, dx: (rand()-0.5)*34, dy: (rand()-0.5)*34 }});
  }}
  const capTop = el("path", {{ d: "M120,625 Q540,635 960,625", stroke: "#e11d48", "stroke-width": 20, "stroke-linecap": "round", fill: "none" }}, worldG);
  const capBot = el("path", {{ d: "M120,755 Q540,745 960,755", stroke: "#e11d48", "stroke-width": 20, "stroke-linecap": "round", fill: "none" }}, worldG);
  const o2List = [0,1,2,3,4,5].map(i => {{
    const o2 = el("g", {{}}, worldG);
    el("circle", {{ cx: 210 + i*115, cy: 690, r: 22, fill: "#38bdf8", stroke: "#e0f2fe", "stroke-width": 2.5 }}, o2);
    return o2;
  }});
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  globules.forEach((g, i) => tl.fromTo(g.c, {{ x: 0, y: 0 }}, {{ x: g.dx, y: g.dy, duration: 2.2, yoyo: true, repeat: 1, ease: "sine.inOut" }}, (i%4)*0.2));
  tl.fromTo(capTop, {{ y: 0 }}, {{ y: 42, duration: 1.8, ease: "power2.inOut" }}, 0.4);
  tl.fromTo(capBot, {{ y: 0 }}, {{ y: -42, duration: 1.8, ease: "power2.inOut" }}, 0.4);
  o2List.forEach((o2, i) => tl.fromTo(o2, {{ x: -40, opacity: 1, scale: 1 }}, {{ x: 110, opacity: 0.16, scale: 0.45, duration: 2.8, ease: "power2.out" }}, i*0.16));
"""

    if comp == "decompression_burst":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 12);
  const channel = el("rect", {{ x: 110, y: 745, width: 860, height: 110, rx: 55, fill: "url(#nerve_cyl)", stroke: "#fde047", "stroke-width": 3.5 }}, worldG);
  const burst1 = el("circle", {{ cx: 540, cy: 800, r: 40, fill: "none", stroke: "#38bdf8", "stroke-width": 9, opacity: "0" }}, worldG);
  const burst2 = el("circle", {{ cx: 540, cy: 800, r: 40, fill: "none", stroke: "#fde047", "stroke-width": 7, opacity: "0" }}, worldG);
  const flood = [];
  for (let i = 0; i < 20; i++) {{
    const f = el("circle", {{ cx: 160+(i%5)*45, cy: 775+(i%4)*16, r: 8+(i%3)*3, fill: i%2===0?"#67d4ff":"#fde047", filter: "url(#soft_glow)", opacity: "0" }}, worldG);
    flood.push({{ f, d: i*0.11 }});
  }}
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  tl.fromTo(channel, {{ scaleY: 0.28, svgOrigin: "540 800" }}, {{ scaleY: 1.08, duration: 0.75, ease: "elastic.out(1, 0.45)" }}, 0.45);
  tl.fromTo(burst1, {{ attr: {{ r: 40 }}, opacity: 0.95 }}, {{ attr: {{ r: 300 }}, opacity: 0, duration: 1.2, repeat: 2, ease: "power2.out" }}, 0.55);
  tl.fromTo(burst2, {{ attr: {{ r: 40 }}, opacity: 0.95 }}, {{ attr: {{ r: 240 }}, opacity: 0, duration: 1.0, repeat: 2, ease: "power2.out" }}, 0.75);
  flood.forEach(fl => tl.fromTo(fl.f, {{ x: 0, opacity: 0 }}, {{ x: 640, opacity: 1, duration: 0.85, repeat: 3, ease: "power2.inOut" }}, 0.4+fl.d));
"""

    if comp == "recovery_dial":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 10);
  const dialG = el("g", {{ id: "comp-dial" }}, worldG);
  const R = 195, C = 2 * Math.PI * R;
  el("circle", {{ cx: 540, cy: 760, r: R+30, fill: "rgba(10,20,24,0.68)", stroke: "rgba(255,255,255,0.12)", "stroke-width": 2.5 }}, dialG);
  el("circle", {{ cx: 540, cy: 760, r: R, fill: "none", stroke: "rgba(255,255,255,0.10)", "stroke-width": 28 }}, dialG);
  const ring = el("circle", {{ cx: 540, cy: 760, r: R, fill: "none", stroke: "#34d399", "stroke-width": 28, "stroke-linecap": "round", "stroke-dasharray": C.toFixed(1), "stroke-dashoffset": C.toFixed(1), transform: "rotate(-90 540 760)", filter: "url(#soft_glow)" }}, dialG);
  const tNum = el("text", {{ x: 540, y: 745, "text-anchor": "middle", fill: "#ffffff", "font-size": 74, "font-weight": 900 }}, dialG);
  tNum.textContent = {json.dumps(stat_val)};
  const tSub = el("text", {{ x: 540, y: 798, "text-anchor": "middle", fill: "#6ee7b7", "font-size": 28, "font-weight": 800, "letter-spacing": 3 }}, dialG);
  tSub.textContent = {json.dumps(short_label)};
  const smoothWave = el("path", {{ d: "M240,995 Q340,945 440,995 T640,995 T840,995", fill: "none", stroke: "#34d399", "stroke-width": 8, "stroke-linecap": "round", filter: "url(#soft_glow)" }}, worldG);
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  tl.fromTo(ring, {{ attr: {{ "stroke-dashoffset": C }} }}, {{ attr: {{ "stroke-dashoffset": 0 }}, duration: 2.6, ease: "power2.out" }}, 0.25);
  tl.fromTo(smoothWave, {{ x: -35, scaleY: 0.25, svgOrigin: "540 995" }}, {{ x: 35, scaleY: 1.0, duration: 1.6, yoyo: true, repeat: 2, ease: "sine.inOut" }}, 0.2);
"""

    if comp == "radial_gauge":
        num_str = "".join(ch for ch in stat_val if ch.isdigit()) or "75"
        target_num = min(100, max(5, int(num_str)))
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 11);
  const gaugeG = el("g", {{ id: "comp-gauge" }}, worldG);
  const cx = 540, cy = 790, R = 215, C = 2 * Math.PI * R, tgtPct = {target_num};
  el("circle", {{ cx, cy, r: R+34, fill: "rgba(10,16,28,0.62)", stroke: "rgba(255,255,255,0.10)", "stroke-width": 2.5 }}, gaugeG);
  el("circle", {{ cx, cy, r: R, fill: "none", stroke: "rgba(255,255,255,0.12)", "stroke-width": 36 }}, gaugeG);
  const arc = el("circle", {{ cx, cy, r: R, fill: "none", stroke: "url(#amber_ring)", "stroke-width": 36, "stroke-linecap": "round", "stroke-dasharray": C.toFixed(1), "stroke-dashoffset": C.toFixed(1), transform: `rotate(-90 ${{cx}} ${{cy}})`, filter: "url(#soft_glow)" }}, gaugeG);
  const cometArm = el("g", {{}}, gaugeG);
  el("circle", {{ cx: 540, cy: 790-R, r: 16, fill: "#fef08a", filter: "url(#soft_glow)" }}, cometArm);
  el("circle", {{ cx: 540, cy: 785, r: 92, fill: "rgba(10,16,28,0.90)", stroke: "rgba(255,255,255,0.22)", "stroke-width": 2.5 }}, gaugeG);
  const pct = el("text", {{ x: 540, y: 810, "text-anchor": "middle", fill: "#ffffff", "font-size": 84, "font-weight": 900 }}, gaugeG);
  pct.textContent = "0%";
  const nodes = [[245,615,"#ef4444"],[835,615,"#f43f5e"],[245,975,"#84cc16"],[835,975,"#eab308"]].map(([nx,ny,nc]) => {{
    const fg = el("g", {{}}, worldG);
    el("circle", {{ cx: nx, cy: ny, r: 54, fill: "rgba(15,23,42,0.82)", stroke: nc, "stroke-width": 3.5 }}, fg);
    el("circle", {{ cx: nx, cy: ny, r: 24, fill: nc }}, fg);
    return {{ fg, nx, ny }};
  }});
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  const counter = {{ v: 0 }};
  tl.fromTo(counter, {{ v: 0 }}, {{ v: tgtPct, duration: 2.3, ease: "power3.out", onUpdate: () => {{ pct.textContent = Math.round(counter.v) + "%"; }} }}, 0.2);
  tl.fromTo(arc, {{ attr: {{ "stroke-dashoffset": C }} }}, {{ attr: {{ "stroke-dashoffset": C*(1 - tgtPct/100) }}, duration: 2.3, ease: "power3.out" }}, 0.2);
  tl.fromTo(cometArm, {{ rotation: 0, svgOrigin: "540 790" }}, {{ rotation: tgtPct*3.6, duration: 2.3, ease: "power3.out" }}, 0.2);
  nodes.forEach((n, i) => tl.fromTo(n.fg, {{ scale: 0.75, svgOrigin: `${{n.nx}} ${{n.ny}}` }}, {{ scale: 1.08, duration: 0.9, yoyo: true, repeat: 3, ease: "sine.inOut" }}, i*0.15));
"""

    if comp == "cylindrical_container":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 10);
  el("ellipse", {{ cx: 540, cy: 990, rx: 280, ry: 44, fill: "#070403", opacity: "0.55" }}, worldG);
  const cupG = el("g", {{ id: "comp-cup" }}, worldG);
  el("path", {{ d: "M655,755 C735,755 735,885 650,885", fill: "none", stroke: "#d6d3d1", "stroke-width": 22, "stroke-linecap": "round" }}, cupG);
  el("path", {{ d: "M425,720 L445,920 Q540,962 635,920 L655,720 Z", fill: "url(#ceramic_cyl)" }}, cupG);
  el("ellipse", {{ cx: 540, cy: 720, rx: 115, ry: 34, fill: "#f5f5f4" }}, cupG);
  el("ellipse", {{ cx: 540, cy: 724, rx: 96, ry: 25, fill: "#29140a" }}, cupG);
  el("rect", {{ x: 462, y: 745, width: 22, height: 165, rx: 11, fill: "#ffffff", opacity: "0.35" }}, cupG);
  el("path", {{ d: "M434,795 Q540,830 646,795 L641,865 Q540,900 439,865 Z", fill: "#451a03" }}, cupG);
  const lbl = el("text", {{ x: 540, y: 856, "text-anchor": "middle", fill: "#fef3c7", "font-size": 30, "font-weight": 900, "letter-spacing": 2 }}, cupG);
  lbl.textContent = {json.dumps(short_label)};
  const steams = [495,540,585].map(sx => el("path", {{ d: `M${{sx}},685 Q${{sx-22}},625 ${{sx+12}},575 Q${{sx+32}},525 ${{sx}},480`, stroke: "rgba(255,255,255,0.48)", "stroke-width": 8.5, "stroke-linecap": "round", fill: "none" }}, worldG));
  const slash = el("line", {{ x1: 270, y1: 980, x2: 810, y2: 610, stroke: "#ef4444", "stroke-width": 16, "stroke-linecap": "round", "stroke-dasharray": 750, "stroke-dashoffset": 750, opacity: {fx_slash} ? "1" : "0" }}, worldG);
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  tl.fromTo(cupG, {{ y: -85, scale: 0.78, opacity: 0, svgOrigin: "540 830" }}, {{ y: 0, scale: 1, opacity: 1, duration: 0.65, ease: "bounce.out" }}, 0.1);
  steams.forEach((st, idx) => tl.fromTo(st, {{ y: 24, x: -12, opacity: 0.15 }}, {{ y: -42, x: 14, opacity: 0.85, duration: 1.4, yoyo: true, repeat: 3, ease: "sine.inOut" }}, idx*0.25));
  if ({fx_slash}) tl.fromTo(slash, {{ attr: {{ "stroke-dashoffset": 750 }} }}, {{ attr: {{ "stroke-dashoffset": 0 }}, duration: 0.55, ease: "power4.out" }}, dur*0.48);
"""

    if comp == "price_curve_chart":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 10);
  const cardG = el("g", {{ id: "comp-chart" }}, worldG);
  el("rect", {{ x: 220, y: 550, width: 640, height: 410, rx: 32, fill: "rgba(15,23,42,0.88)", stroke: "rgba(255,255,255,0.16)", "stroke-width": 2.5 }}, cardG);
  [660,760,860].forEach(gy => el("line", {{ x1: 270, y1: gy, x2: 810, y2: gy, stroke: "rgba(255,255,255,0.08)", "stroke-width": 2 }}, cardG));
  const curve = el("path", {{ d: "M290,890 Q480,880 600,785 T795,605", fill: "none", stroke: "#f87171", "stroke-width": 13, "stroke-linecap": "round", "stroke-dasharray": 780, "stroke-dashoffset": 780, filter: "url(#soft_glow)" }}, cardG);
  const tag = el("text", {{ x: 765, y: 632, "text-anchor": "end", fill: "#fca5a5", "font-size": 68, "font-weight": 900 }}, cardG);
  tag.textContent = {json.dumps(stat_val)};
  const sparks = [0,1,2,3,4,5].map(i => el("circle", {{ cx: 310+i*85, cy: 870, r: 9, fill: "#fca5a5", opacity: "0" }}, cardG));
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  tl.fromTo(curve, {{ attr: {{ "stroke-dashoffset": 780 }} }}, {{ attr: {{ "stroke-dashoffset": 0 }}, duration: 2.1, ease: "power3.out" }}, 0.25);
  tl.fromTo(tag, {{ scale: 0.7, opacity: 0.3, svgOrigin: "700 600" }}, {{ scale: 1.14, opacity: 1, duration: 0.55, yoyo: true, repeat: 4, ease: "sine.inOut" }}, 1.0);
  sparks.forEach((sp, i) => tl.fromTo(sp, {{ y: 0, opacity: 0 }}, {{ y: -190, opacity: 0.85, duration: 1.2, repeat: 2, ease: "power1.out" }}, 0.5+i*0.25));
"""

    if comp == "split_compare":
        left_t = str(params.get("left_label") or "ANTES").strip().upper()[:10]
        right_t = str(params.get("right_label") or "DESPUÉS").strip().upper()[:10]
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 10);
  const leftCard = el("g", {{}}, worldG);
  el("rect", {{ x: 165, y: 585, width: 345, height: 390, rx: 30, fill: "rgba(15,23,42,0.86)", stroke: "#34d399", "stroke-width": 3.5 }}, leftCard);
  const lt = el("text", {{ x: 337, y: 650, "text-anchor": "middle", fill: "#6ee7b7", "font-size": 34, "font-weight": 900 }}, leftCard);
  lt.textContent = {json.dumps(left_t)};
  el("circle", {{ cx: 337, cy: 795, r: 78, fill: "rgba(52,211,153,0.18)", stroke: "#34d399", "stroke-width": 5 }}, leftCard);
  el("path", {{ d: "M300,795 L328,822 L378,765", fill: "none", stroke: "#4ade80", "stroke-width": 10, "stroke-linecap": "round", "stroke-linejoin": "round" }}, leftCard);

  const rightCard = el("g", {{}}, worldG);
  el("rect", {{ x: 570, y: 585, width: 345, height: 390, rx: 30, fill: "rgba(30,15,25,0.88)", stroke: "#ef4444", "stroke-width": 3.5 }}, rightCard);
  const rt = el("text", {{ x: 742, y: 650, "text-anchor": "middle", fill: "#fca5a5", "font-size": 34, "font-weight": 900 }}, rightCard);
  rt.textContent = {json.dumps(right_t)};
  el("circle", {{ cx: 742, cy: 795, r: 78, fill: "rgba(239,68,68,0.18)", stroke: "#ef4444", "stroke-width": 5 }}, rightCard);
  el("line", {{ x1: 710, y1: 763, x2: 774, y2: 827, stroke: "#f87171", "stroke-width": 10, "stroke-linecap": "round" }}, rightCard);
  el("line", {{ x1: 774, y1: 763, x2: 710, y2: 827, stroke: "#f87171", "stroke-width": 10, "stroke-linecap": "round" }}, rightCard);

  const vsBadge = el("circle", {{ cx: 540, cy: 780, r: 34, fill: "{accent}", filter: "url(#soft_glow)" }}, worldG);
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  tl.fromTo(leftCard, {{ x: -60, opacity: 0.3, svgOrigin: "337 780" }}, {{ x: 0, opacity: 1, duration: 0.75, ease: "power3.out" }}, 0.1);
  tl.fromTo(rightCard, {{ x: 60, opacity: 0.3, svgOrigin: "742 780" }}, {{ x: 0, opacity: 1, duration: 0.75, ease: "power3.out" }}, 0.35);
  tl.fromTo(leftCard, {{ opacity: 1 }}, {{ opacity: 0.42, duration: 0.9 }}, dur * 0.55);
  tl.fromTo(vsBadge, {{ scale: 0.85, svgOrigin: "540 780" }}, {{ scale: 1.2, duration: 0.7, yoyo: true, repeat: 4, ease: "sine.inOut" }}, 0.2);
"""

    if comp == "timeline_steps":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 10);
  el("line", {{ x1: 540, y1: 590, x2: 540, y2: 960, stroke: "rgba(255,255,255,0.20)", "stroke-width": 8, "stroke-dasharray": "12 10" }}, worldG);
  const pulseDot = el("circle", {{ cx: 540, cy: 590, r: 12, fill: "{accent}", filter: "url(#soft_glow)" }}, worldG);
  const nodes = [[575, "1", "#38bdf8"], [765, "2", "#fbbf24"], [955, "3", "#f43f5e"]].map(([ny, ntxt, nc]) => {{
    const ng = el("g", {{}}, worldG);
    el("circle", {{ cx: 540, cy: ny, r: 68, fill: "rgba(15,23,42,0.88)", stroke: nc, "stroke-width": 4.5 }}, ng);
    const t = el("text", {{ x: 540, y: ny + 18, "text-anchor": "middle", fill: "#ffffff", "font-size": 52, "font-weight": 900 }}, ng);
    t.textContent = ntxt;
    return {{ ng, ny }};
  }});
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  nodes.forEach((n, i) => tl.fromTo(n.ng, {{ scale: 0.65, opacity: 0.35, svgOrigin: `540 ${{n.ny}}` }}, {{ scale: 1.12, opacity: 1, duration: 0.65, ease: "back.out(1.7)" }}, i * 1.1));
  tl.fromTo(pulseDot, {{ y: 0, opacity: 0.9 }}, {{ y: 365, opacity: 1, duration: 2.2, repeat: 1, ease: "power1.inOut" }}, 0.25);
"""

    if comp == "cellular_swarm":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 11);
  el("circle", {{ cx: 540, cy: 780, r: 270, fill: "rgba(10,18,32,0.62)", stroke: "rgba(255,255,255,0.12)", "stroke-width": 3 }}, worldG);
  const swarm = [];
  for (let i = 0; i < 18; i++) {{
    const ang = (i / 18) * Math.PI * 2;
    const rr = 60 + (i % 3) * 65;
    const cx = 540 + Math.cos(ang) * rr, cy = 780 + Math.sin(ang) * rr;
    const c = el("circle", {{ cx, cy, r: 12 + (i % 4) * 5, fill: i % 3 === 0 ? "#f43f5e" : (i % 2 === 0 ? "{accent}" : "#fde047"), filter: "url(#soft_glow)" }}, worldG);
    swarm.push({{ c, dx: Math.cos(ang + 1.2) * 75, dy: Math.sin(ang + 1.2) * 75, d: (i % 5) * 0.16 }});
  }}
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  swarm.forEach(s => tl.fromTo(s.c, {{ x: 0, y: 0, scale: 0.8 }}, {{ x: s.dx, y: s.dy, scale: 1.25, duration: 1.3, yoyo: true, repeat: 3, ease: "sine.inOut" }}, s.d));
"""

    if comp == "wave_spectrum":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 10);
  el("rect", {{ x: 210, y: 560, width: 660, height: 420, rx: 32, fill: "rgba(15,23,42,0.84)", stroke: "rgba(255,255,255,0.14)", "stroke-width": 2.5 }}, worldG);
  const bars = [];
  for (let i = 0; i < 9; i++) {{
    const bx = 275 + i * 62;
    const bh = 90 + (i % 4) * 48;
    const b = el("rect", {{ x: bx, y: 890 - bh, width: 34, height: bh, rx: 17, fill: i > 5 ? "#f43f5e" : "{accent}", filter: "url(#soft_glow)" }}, worldG);
    bars.push({{ b, bx, d: i * 0.11 }});
  }}
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  bars.forEach(item => tl.fromTo(item.b, {{ scaleY: 0.35, svgOrigin: `${{item.bx + 17}} 890` }}, {{ scaleY: 1.35, duration: 0.75, yoyo: true, repeat: 5, ease: "sine.inOut" }}, item.d));
"""

    if comp == "zoom_anatomy_lens":
        return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 10);
  for (let i = 0; i < 14; i++) {{
    el("circle", {{ cx: 260 + rand() * 560, cy: 560 + rand() * 440, r: 16 + rand() * 26, fill: i % 2 === 0 ? "{accent}" : "#fb7185", opacity: "0.45" }}, worldG);
  }}
  const lens = el("g", {{ id: "comp-lens" }}, worldG);
  el("circle", {{ cx: 540, cy: 760, r: 155, fill: "rgba(15,23,42,0.55)", stroke: "#e0f2fe", "stroke-width": 12 }}, lens);
  el("line", {{ x1: 650, y1: 870, x2: 770, y2: 990, stroke: "#cbd5e1", "stroke-width": 26, "stroke-linecap": "round" }}, lens);
  el("line", {{ x1: 420, y1: 760, x2: 660, y2: 760, stroke: "{accent}", "stroke-width": 4, opacity: "0.85" }}, lens);
  el("line", {{ x1: 540, y1: 640, x2: 540, y2: 880, stroke: "{accent}", "stroke-width": 4, opacity: "0.85" }}, lens);
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  tl.fromTo(lens, {{ x: -85, y: -35, rotation: -6, svgOrigin: "540 760" }}, {{ x: 85, y: 35, rotation: 6, duration: 2.2, yoyo: true, repeat: 1, ease: "sine.inOut" }}, 0);
"""

    # Default / earth_orbit
    return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 12);
  const defs = svg.querySelector("defs");
  const cp = el("clipPath", {{ id: "earth_clip" }}, defs);
  el("circle", {{ cx: 540, cy: 790, r: 195 }}, cp);
  const earthG = el("g", {{ id: "comp-earth" }}, worldG);
  el("circle", {{ cx: 540, cy: 790, r: 245, fill: "url(#glow_accent)", opacity: "0.52" }}, earthG);
  el("circle", {{ cx: 540, cy: 790, r: 195, fill: "url(#earth_grad)", stroke: "rgba(125,211,252,0.55)", "stroke-width": 4.5 }}, earthG);
  const spinWrap = el("g", {{ "clip-path": "url(#earth_clip)" }}, earthG);
  const lands = el("g", {{}}, spinWrap);
  el("path", {{ d: "M355,710 Q415,685 450,730 Q485,785 435,845 Q375,835 345,775 Z", fill: "#22c55e", opacity: "0.75" }}, lands);
  el("path", {{ d: "M555,690 Q635,710 655,785 Q615,855 560,835 Q535,775 555,690 Z", fill: "#16a34a", opacity: "0.70" }}, lands);
  el("path", {{ d: "M745,720 Q815,700 845,770 Q815,840 760,820 Z", fill: "#22c55e", opacity: "0.68" }}, lands);
  const clouds = el("g", {{}}, spinWrap);
  el("rect", {{ x: 360, y: 700, width: 140, height: 24, rx: 12, fill: "#ffffff", opacity: "0.35" }}, clouds);
  el("rect", {{ x: 560, y: 810, width: 180, height: 26, rx: 13, fill: "#ffffff", opacity: "0.28" }}, clouds);
  el("circle", {{ cx: 540, cy: 790, r: 195, fill: "url(#sphere_shade)" }}, earthG);
  const orbitWrap = el("g", {{}}, worldG);
  el("ellipse", {{ cx: 540, cy: 790, rx: 280, ry: 95, transform: "rotate(-18 540 790)", fill: "none", stroke: "rgba(251,191,36,0.45)", "stroke-width": 4, "stroke-dasharray": "18 14" }}, orbitWrap);
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  tl.fromTo(lands, {{ x: 40 }}, {{ x: -135, duration: dur, ease: "none" }}, 0);
  tl.fromTo(clouds, {{ x: -40 }}, {{ x: 110, duration: dur, ease: "none" }}, 0);
  tl.fromTo(orbitWrap, {{ rotation: -10, svgOrigin: "540 790" }}, {{ rotation: 22, duration: dur, ease: "sine.inOut" }}, 0);
"""


def _build_threejs_scene_js(comp: str, is_first: bool, accent: str) -> str:
    cam_in_js = (
        'tl.fromTo(camIn, { scale: 1.12, y: 32, svgOrigin: "540 800" }, { scale: 1.0, y: 0, duration: 0.44, ease: "power3.out" }, 0);'
        if not is_first
        else ""
    )
    if comp == "threejs_dna_helix":
        body_js = """
      const group = new THREE.Group();
      scene.add(group);
      const railGeo = new THREE.SphereGeometry(0.16, 20, 20);
      const rungGeo = new THREE.CylinderGeometry(0.055, 0.055, 1.85, 12);
      const matA = new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.35, metalness: 0.25, emissive: 0x0ea5e9, emissiveIntensity: 0.35 });
      const matB = new THREE.MeshStandardMaterial({ color: 0xfbbf24, roughness: 0.35, metalness: 0.25, emissive: 0xd97706, emissiveIntensity: 0.35 });
      const matRung = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.48, metalness: 0.18 });
      const rungs = 18;
      for (let i = 0; i < rungs; i++) {
        const y = (i - rungs / 2) * 0.46;
        const a = i * 0.52;
        const r = 0.95;
        const s1 = new THREE.Mesh(railGeo, matA);
        s1.position.set(Math.cos(a) * r, y, Math.sin(a) * r);
        const s2 = new THREE.Mesh(railGeo, matB);
        s2.position.set(-Math.cos(a) * r, y, -Math.sin(a) * r);
        const rung = new THREE.Mesh(rungGeo, matRung);
        rung.position.set(0, y, 0);
        rung.rotation.z = Math.PI / 2;
        rung.rotation.y = -a;
        group.add(s1, s2, rung);
      }
      const renderFrame = (t) => {
        const u = Math.min(1, Math.max(0, t / Math.max(0.1, dur)));
        group.rotation.y = u * Math.PI * 2.2;
        group.rotation.z = 0.22 * Math.sin(u * Math.PI);
        camera.position.set(0, -0.6 + u * 1.1, 6.4 - u * 1.45);
        camera.lookAt(0, 0, 0);
        renderer.render(scene, camera);
      };
"""
    elif comp == "threejs_neuron_synapse":
        body_js = """
      const group = new THREE.Group();
      scene.add(group);
      const somaMat = new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.35, metalness: 0.2, emissive: 0x0284c7, emissiveIntensity: 0.45 });
      const soma = new THREE.Mesh(new THREE.IcosahedronGeometry(0.92, 3), somaMat);
      group.add(soma);

      const armMat = new THREE.MeshStandardMaterial({ color: 0xfbbf24, roughness: 0.45, metalness: 0.2, emissive: 0xb45309, emissiveIntensity: 0.25 });
      const pulseMat = new THREE.MeshStandardMaterial({ color: 0xfef08a, roughness: 0.2, emissive: 0xfde047, emissiveIntensity: 0.9 });
      const pGeo = new THREE.SphereGeometry(0.13, 16, 16);
      const branches = [];
      const armAngles = [0, 0.9, 1.8, 2.7, 3.6, 4.5, 5.4];
      armAngles.forEach((ang, idx) => {
        const p0 = new THREE.Vector3(0, 0, 0);
        const p1 = new THREE.Vector3(Math.cos(ang) * 1.6, Math.sin(idx) * 0.7, Math.sin(ang) * 1.6);
        const p2 = new THREE.Vector3(Math.cos(ang + 0.3) * 3.1, Math.cos(idx) * 1.1, Math.sin(ang + 0.3) * 3.1);
        const curve = new THREE.CatmullRomCurve3([p0, p1, p2]);
        group.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 24, 0.08, 10, false), armMat));
        const orb = new THREE.Mesh(pGeo, pulseMat);
        group.add(orb);
        branches.push({ curve, orb, off: idx * 0.14 });
      });

      const renderFrame = (t) => {
        const u = Math.min(1, Math.max(0, t / Math.max(0.1, dur)));
        group.rotation.y = -0.4 + u * 1.4;
        group.rotation.x = 0.25 * Math.sin(u * Math.PI * 2);
        soma.scale.setScalar(1 + 0.09 * Math.sin(u * Math.PI * 8));
        branches.forEach(b => {
          const p = (u * 2.4 + b.off) % 1;
          b.curve.getPointAt(p, b.orb.position);
        });
        camera.position.set(0, 0.4, 6.2 - u * 1.3);
        camera.lookAt(0, 0, 0);
        renderer.render(scene, camera);
      };
"""
    elif comp == "threejs_cell_membrane":
        body_js = """
      const group = new THREE.Group();
      scene.add(group);
      const lipGeo = new THREE.SphereGeometry(0.19, 16, 16);
      const lipMat = new THREE.MeshStandardMaterial({ color: 0xf472b6, roughness: 0.42, metalness: 0.15 });
      for (let gx = -5; gx <= 5; gx++) {
        for (let gz = -2; gz <= 2; gz++) {
          if (Math.abs(gx) <= 1 && Math.abs(gz) <= 1) continue;
          const top = new THREE.Mesh(lipGeo, lipMat);
          top.position.set(gx * 0.42, 0.36 + 0.12 * Math.sin(gx * 0.5), gz * 0.42);
          const bot = new THREE.Mesh(lipGeo, lipMat);
          bot.position.set(gx * 0.42, -0.36 + 0.12 * Math.sin(gx * 0.5), gz * 0.42);
          group.add(top, bot);
        }
      }
      const gateMat = new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.35, metalness: 0.3, emissive: 0x0284c7, emissiveIntensity: 0.35 });
      const gateL = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 1.35, 20), gateMat);
      gateL.position.set(-0.36, 0, 0);
      const gateR = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 1.35, 20), gateMat);
      gateR.position.set(0.36, 0, 0);
      group.add(gateL, gateR);

      const ionGeo = new THREE.SphereGeometry(0.16, 18, 18);
      const ionMat = new THREE.MeshStandardMaterial({ color: 0xfde047, roughness: 0.25, emissive: 0xf59e0b, emissiveIntensity: 0.7 });
      const ions = [];
      for (let i = 0; i < 8; i++) {
        const m = new THREE.Mesh(ionGeo, ionMat);
        group.add(m);
        ions.push({ m, off: i * 0.125, x: (i % 2 === 0 ? -0.14 : 0.14) });
      }

      const renderFrame = (t) => {
        const u = Math.min(1, Math.max(0, t / Math.max(0.1, dur)));
        const openAmt = 0.28 + 0.32 * (0.5 - 0.5 * Math.cos(u * Math.PI * 4));
        gateL.position.x = -0.34 - openAmt;
        gateR.position.x = 0.34 + openAmt;
        group.rotation.y = -0.35 + u * 0.75;
        group.rotation.x = 0.42;
        ions.forEach(item => {
          const p = (u * 1.8 + item.off) % 1;
          item.m.position.set(item.x * (1 - p), 2.4 - p * 4.8, 0.1);
        });
        camera.position.set(0, 0.75, 5.8 - u * 0.9);
        camera.lookAt(0, 0, 0);
        renderer.render(scene, camera);
      };
"""
    else:  # threejs_blood_tunnel
        body_js = """
      const group = new THREE.Group();
      scene.add(group);
      const ringMat = new THREE.MeshStandardMaterial({ color: 0x9f1239, roughness: 0.55, metalness: 0.15, emissive: 0x4c0519, emissiveIntensity: 0.45 });
      const rings = [];
      for (let i = 0; i < 16; i++) {
        const rg = new THREE.Mesh(new THREE.TorusGeometry(2.15, 0.24, 14, 36), ringMat);
        rg.position.z = -i * 1.4;
        group.add(rg);
        rings.push({ rg, baseZ: -i * 1.4 });
      }
      const rbcGeo = new THREE.TorusGeometry(0.32, 0.14, 14, 24);
      const rbcMat = new THREE.MeshStandardMaterial({ color: 0xef4444, roughness: 0.4, metalness: 0.15, emissive: 0x991b1b, emissiveIntensity: 0.3 });
      const o2Mat = new THREE.MeshStandardMaterial({ color: 0x67d4ff, roughness: 0.25, emissive: 0x38bdf8, emissiveIntensity: 0.85 });
      const cells = [];
      for (let i = 0; i < 20; i++) {
        const isO2 = i % 4 === 0;
        const m = new THREE.Mesh(isO2 ? new THREE.SphereGeometry(0.16, 14, 14) : rbcGeo, isO2 ? o2Mat : rbcMat);
        const ang = i * 1.3;
        const rad = 0.45 + (i % 3) * 0.42;
        m.position.set(Math.cos(ang) * rad, Math.sin(ang) * rad, -i * 0.9);
        group.add(m);
        cells.push({ m, ang, rad, baseZ: -i * 0.9 });
      }

      const renderFrame = (t) => {
        const u = Math.min(1, Math.max(0, t / Math.max(0.1, dur)));
        rings.forEach(r => {
          let z = r.baseZ + u * 14.0;
          while (z > 2.5) z -= 22.4;
          r.rg.position.z = z;
        });
        cells.forEach((c, idx) => {
          let z = c.baseZ + u * 18.0;
          while (z > 3.5) z -= 18.0;
          c.m.position.z = z;
          c.m.rotation.x = u * 4.5 + idx;
          c.m.rotation.y = u * 3.2 + idx * 0.5;
        });
        camera.position.set(0.22 * Math.sin(u * Math.PI * 2), 0.18 * Math.cos(u * Math.PI * 2), 4.2);
        camera.lookAt(0, 0, -4);
        renderer.render(scene, camera);
      };
"""

    return f"""
  const rand = mulberry32(800);
  const orbs = seedBokeh(svg, rand, "{accent}", 10);
  {cam_in_js}
  orbs.forEach((o, i) => tl.fromTo(o.c, {{ x: 0, y: 0 }}, {{ x: o.dx, y: o.dy, duration: dur * 0.5, yoyo: true, repeat: 1, ease: "sine.inOut" }}, (i % 3) * 0.1));

  const glCanvas = document.getElementById(svg.id.replace("-svg", "-gl"));
  if (window.THREE && glCanvas) {{
    try {{
      const renderer = new THREE.WebGLRenderer({{ canvas: glCanvas, alpha: true, antialias: true, preserveDrawingBuffer: true }});
      renderer.setPixelRatio(1);
      renderer.setSize(1080, 1920, false);
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.18;

      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(44, 1080 / 1920, 0.1, 80);

      const amb = new THREE.AmbientLight(0xdbeafe, 0.65);
      const key = new THREE.DirectionalLight(0xfff1d6, 1.85);
      key.position.set(4, 6, 6);
      const rim = new THREE.DirectionalLight(0x38bdf8, 1.35);
      rim.position.set(-5, -3, 3);
      scene.add(amb, key, rim);
{body_js}
      const glState = {{ t: 0 }};
      tl.fromTo(glState, {{ t: 0 }}, {{ t: dur, duration: dur, ease: "none", onUpdate: () => renderFrame(glState.t) }}, 0);
      renderFrame(0);
    }} catch (err) {{
      console.warn("WebGL fallback:", err);
    }}
  }}
"""


def _build_oss_svg_stage_js(fx: str, stage_style: str, scene_idx: int, is_first: bool, accent: str) -> str:
    seed = 500 + scene_idx * 97
    style = stage_style if stage_style in ("spotlight", "hud_radar", "glass_card", "orbit_ring") else ("spotlight", "hud_radar", "glass_card", "orbit_ring")[scene_idx % 4]

    stage_bg_code = ""
    if style == "hud_radar":
        stage_bg_code = f"""
  const hudRing = el("circle", {{ cx: 540, cy: 770, r: 295, fill: "none", stroke: "{accent}", "stroke-width": 3, "stroke-dasharray": "18 14", opacity: "0.45" }}, worldG);
  tl.fromTo(hudRing, {{ rotation: 0, svgOrigin: "540 770" }}, {{ rotation: 48, duration: dur, ease: "none" }}, 0);
"""
    elif style == "glass_card":
        stage_bg_code = f"""
  const gCard = el("rect", {{ x: 205, y: 495, width: 670, height: 550, rx: 44, fill: "rgba(15,23,42,0.52)", stroke: "rgba(255,255,255,0.16)", "stroke-width": 2.5 }}, worldG);
  tl.fromTo(gCard, {{ scale: 0.94, svgOrigin: "540 770" }}, {{ scale: 1.02, duration: dur, ease: "sine.inOut" }}, 0);
"""
    elif style == "orbit_ring":
        stage_bg_code = f"""
  const orbEll = el("g", {{}}, worldG);
  el("ellipse", {{ cx: 540, cy: 770, rx: 330, ry: 120, transform: "rotate(-18 540 770)", fill: "none", stroke: "{accent}", "stroke-width": 3.5, "stroke-dasharray": "14 10", opacity: "0.55" }}, orbEll);
  tl.fromTo(orbEll, {{ rotation: -12, svgOrigin: "540 770" }}, {{ rotation: 18, duration: dur, ease: "sine.inOut" }}, 0);
"""

    fx_code = ""
    if fx == "warning_slash":
        fx_code = """
  const slash = el("line", { x1: 240, y1: 990, x2: 840, y2: 560, stroke: "#ef4444", "stroke-width": 16, "stroke-linecap": "round", "stroke-dasharray": 780, "stroke-dashoffset": 780 }, worldG);
  tl.fromTo(slash, { attr: { "stroke-dashoffset": 780 } }, { attr: { "stroke-dashoffset": 0 }, duration: 0.65, ease: "power4.out" }, dur * 0.48);
"""
    elif fx == "scanner_beam":
        fx_code = f"""
  const beam = el("line", {{ x1: 240, y1: 520, x2: 840, y2: 520, stroke: "{accent}", "stroke-width": 6, filter: "url(#soft_glow)", opacity: "0.88" }}, worldG);
  tl.fromTo(beam, {{ y: 0 }}, {{ y: 470, duration: 1.8, yoyo: true, repeat: 2, ease: "sine.inOut" }}, 0.15);
"""
    elif fx == "energy_sparks":
        fx_code = f"""
  const spList = [];
  for (let i = 0; i < 20; i++) {{
    const cx = 320 + rand()*440, cy = 540 + rand()*420;
    const sp = el("circle", {{ cx, cy, r: 6+rand()*6, fill: i%2===0?"{accent}":"#fde047", filter: "url(#soft_glow)", opacity: "0" }}, worldG);
    spList.push({{ sp, dy: -45 - rand()*65, dx: (rand()-0.5)*70, d: (i%6)*0.18 }});
  }}
  spList.forEach(s => tl.fromTo(s.sp, {{ opacity: 0, x: 0, y: 0 }}, {{ opacity: 0.95, x: s.dx, y: s.dy, duration: 1.1, yoyo: true, repeat: 3, ease: "power1.out" }}, s.d));
"""
    else:  # pulse_ring / heartbeat
        fx_code = f"""
  const rings = [0, 1].map(i => el("circle", {{ cx: 540, cy: 770, r: 120, fill: "none", stroke: "{accent}", "stroke-width": 5, opacity: "0" }}, worldG));
  rings.forEach((rg, i) => tl.fromTo(rg, {{ attr: {{ r: 120 }}, opacity: 0.85 }}, {{ attr: {{ r: 340 }}, opacity: 0, duration: 1.8, repeat: 2, ease: "power2.out" }}, i * 0.7));
"""

    return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 11);
  el("circle", {{ cx: 540, cy: 770, r: 280, fill: "url(#glow_accent)", opacity: "0.45" }}, worldG);
{stage_bg_code}
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if is_first else "false"});
  const ossImg = document.getElementById(svg.id.replace("-svg", "-oss-img"));
  if (ossImg) {{
    tl.fromTo(ossImg, {{ scale: 0.86, y: 24 }}, {{ scale: 1.04, y: -8, duration: 1.8, yoyo: true, repeat: 1, ease: "sine.inOut" }}, 0);
  }}
{fx_code}
"""


def build_component_hyperframes_project(
    ep: dict,
    scene_durs: list[float],
    total_dur: float,
    word_events: list[dict],
    voice_wav: Path,
    proj_dir: Path,
    fps: int = 30,
) -> Path:
    """Writes a complete, zero-warning HyperFrames project using curated SVGs + procedural components."""
    manifest = load_svg_manifest()

    comp_dir = proj_dir / "compositions"
    audio_dir = proj_dir / "assets" / "audio"
    sfx_dir = proj_dir / "assets" / "sfx"
    svg_dir = proj_dir / "assets" / "svg"
    fonts_dir = proj_dir / "assets" / "fonts"
    for d in (comp_dir, audio_dir, sfx_dir, svg_dir, fonts_dir):
        d.mkdir(parents=True, exist_ok=True)

    if voice_wav.resolve() != (audio_dir / "voice.wav").resolve():
        shutil.copy2(voice_wav, audio_dir / "voice.wav")
    if SFX_SWOOSH.exists():
        shutil.copy2(SFX_SWOOSH, sfx_dir / "swoosh.mp3")
    if LIB_THREE_JS.exists():
        js_dir = proj_dir / "assets" / "js"
        js_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(LIB_THREE_JS, js_dir / "three.min.js")
    for fnt in FONTS_DIR.glob("Montserrat-*.ttf"):
        shutil.copy2(fnt, fonts_dir / fnt.name)

    scenes = ep["scenes"]
    total_r = round(total_dur, 3)

    if ep.get("style") == "world_atlas" or any(str(s.get("component") or "").startswith("atlas_") for s in scenes):
        stage_world_atlas_assets(proj_dir, scenes)

    # Calculate non-overlapping caption chunks scoped strictly inside each scene
    cursor = 0.0
    scene_windows: list[tuple[float, float]] = []
    for d in scene_durs:
        scene_windows.append((round(cursor, 3), round(cursor + d, 3)))
        cursor += d

    def _scene_of(t_sec: float) -> int:
        for si, (s0, s1) in enumerate(scene_windows):
            if t_sec < s1 - 0.02:
                return si
        return len(scene_windows) - 1

    highlight_words = set()
    for sc in scenes:
        for hw in sc.get("highlight", []):
            highlight_words.add(str(hw).upper().strip(".,;:!?¿¡\"'()—-"))

    groups = []
    cur = []
    for idx, w in enumerate(word_events):
        cur.append(w)
        is_last = idx == len(word_events) - 1
        cur_sc = _scene_of(w["start"])
        next_sc = _scene_of(word_events[idx + 1]["start"]) if not is_last else -1
        next_gap = (word_events[idx + 1]["start"] - w["end"]) if not is_last else 9.9
        if len(cur) >= 3 or next_gap >= 0.22 or next_sc != cur_sc or is_last:
            sc_start, sc_end = scene_windows[cur_sc]
            g_start = max(0.12 if idx < 3 else sc_start + 0.02, cur[0]["start"] - 0.03)
            g_end = cur[-1]["end"] + (0.14 if is_last else min(0.16, max(0.04, next_gap * 0.55)))
            if not is_last:
                g_end = min(g_end, word_events[idx + 1]["start"] - 0.03)
            g_end = min(sc_end - 0.02, total_r - 0.02, g_end)
            if g_end <= g_start + 0.06:
                g_end = g_start + 0.08
            groups.append({"start": round(g_start, 3), "end": round(g_end, 3), "words": cur})
            cur = []

    for i in range(len(groups) - 1):
        if groups[i]["end"] > groups[i + 1]["start"] - 0.015:
            groups[i]["end"] = round(max(groups[i]["start"] + 0.06, groups[i + 1]["start"] - 0.015), 3)

    cap_divs = []
    cap_meta = []
    for gi, g in enumerate(groups):
        gid = f"cg-{gi:03d}"
        spans = []
        w_starts = []
        for wi, w in enumerate(g["words"]):
            wid = f"{gid}-w{wi}"
            txt_up = w["word"].upper().strip(".,;:!?¿¡\"'()—-")
            cls = "cw kw-focus" if txt_up in highlight_words else "cw"
            spans.append(f'<span id="{wid}" class="{cls}">{w["word"]}</span>')
            w_starts.append(round(max(g["start"], w["start"]), 3))
        cap_divs.append(
            f'    <div id="{gid}" class="clip cap-group" data-layout-allow-occlusion data-start="{g["start"]}" data-duration="{round(g["end"] - g["start"], 3)}">'
            f'<div id="{gid}-in" class="cap-inner">{" ".join(spans)}</div></div>'
        )
        cap_meta.append([gid, g["start"], g["end"], w_starts])

    captions_html = f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; font-family: 'Montserrat', sans-serif; }}
    .cap-group {{ position: absolute; left: 95px; width: 890px; top: 235px; display: flex; justify-content: center; text-align: center; overflow: visible; }}
    .cap-inner {{ display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 10px 14px; font-size: 54px; font-weight: 900; line-height: 1.24; color: rgba(226,232,240,0.82); -webkit-text-stroke: 2.2px rgba(2,6,23,0.92); paint-order: stroke fill; text-shadow: 0 4px 16px rgba(0,0,0,0.95), 0 1px 4px rgba(0,0,0,0.95); }}
    .cw {{ display: inline-block; padding: 2px 6px; }}
    .kw-focus {{ position: relative; border: 2.5px solid #3b82f6; background: rgba(15,23,42,0.48); border-radius: 4px; padding: 2px 10px; box-shadow: 0 0 16px rgba(59,130,246,0.45); }}
    .kw-focus::before, .kw-focus::after {{ content: ""; position: absolute; width: 10px; height: 10px; background: #ffffff; border: 2px solid #2563eb; border-radius: 50%; }}
    .kw-focus::before {{ top: -6px; left: -6px; }}
    .kw-focus::after {{ bottom: -6px; right: -6px; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{chr(10).join(cap_divs)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    const CAP_META = {json.dumps(cap_meta)};
    for (const [gid, s, e, ws] of CAP_META) {{
      tl.fromTo("#" + gid + "-in", {{ opacity: 0, y: 12, scale: 0.96 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.12, ease: "power2.out" }}, s);
      ws.forEach((wt, wi) => tl.fromTo("#" + gid + "-w" + wi, {{ color: "rgba(226,232,240,0.82)" }}, {{ color: "#ffffff", duration: 0.06, ease: "none" }}, wt));
      tl.to("#" + gid + "-in", {{ opacity: 0, duration: 0.09, ease: "power2.in" }}, Math.max(s + 0.06, e - 0.09));
      tl.set("#" + gid + "-in", {{ opacity: 0, visibility: "hidden" }}, e);
    }}
    window.__timelines["captions"] = tl;
    tl.seek(0);
  </script>
</template>
"""
    (comp_dir / "captions.html").write_text(captions_html, encoding="utf-8")

    progress_html = f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; }}
    #progress-wrap {{ position: absolute; left: 0; top: 0; width: 1080px; height: 8px; background: rgba(255,255,255,0.14); overflow: hidden; }}
    #progress-bar {{ width: 1080px; height: 8px; background: linear-gradient(90deg, #38bdf8, #fbbf24); transform-origin: left center; }}
  </style>
  <div id="root" data-composition-id="progress" data-width="1080" data-height="1920">
    <div id="progress-wrap" class="clip" data-start="0" data-duration="{total_r}" data-layout-ignore>
      <div id="progress-bar"></div>
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#progress-bar", {{ scaleX: 0.01 }}, {{ scaleX: 1, duration: {round(max(0.2, total_r - 0.04), 3)}, ease: "none" }}, 0);
    window.__timelines["progress"] = tl;
    tl.seek(0);
  </script>
</template>
"""
    (comp_dir / "progress.html").write_text(progress_html, encoding="utf-8")

    hosts_html = []
    for idx, (sc, d) in enumerate(zip(scenes, scene_durs)):
        sid = f"sc{idx+1:02d}"
        dur = round(d, 3)
        t_start = scene_windows[idx][0]
        c1, c2, c3, accent = MOOD_BG.get(sc.get("mood", "tech_navy"), MOOD_BG["tech_navy"])
        pill = str(sc.get("label") or sc.get("pill") or "").strip().upper()

        comp = str(sc.get("component") or "svg_asset_stage").strip()
        asset_id = str(sc.get("asset_id") or "").strip()
        params = sc.get("params") or {}
        fx = str(sc.get("fx") or "pulse_ring").strip()
        stage_style = str(sc.get("stage_style") or "").strip()

        oss_html = ""
        gl_html = ""
        svg_z = ""
        is_atlas = comp.startswith("atlas_")
        if is_atlas:
            sc["_dur"] = dur
            gl_html = get_atlas_scene_extra_html(sc, sid)
            scene_js = build_world_atlas_scene_js(sc, sid, idx == 0, accent)
            if comp in ("atlas_globe_arcs", "atlas_country_focus"):
                svg_z = ' style="z-index: 2;"'
        elif comp == "story_world":
            scene_js = build_story_world_scene_js(sc, idx, idx == 0, accent)
        elif comp in THREEJS_COMPONENTS:
            gl_html = f'    <canvas id="{sid}-gl" width="1080" height="1920" style="position:absolute;inset:0;width:1080px;height:1920px;pointer-events:none;z-index:5;"></canvas>'
            scene_js = _build_threejs_scene_js(comp, idx == 0, accent)
        elif comp == "svg_asset_stage" or (comp not in PROCEDURAL_COMPONENTS and asset_id in manifest):
            if asset_id not in manifest:
                asset_id = next(iter(manifest.keys()), "")
            if asset_id:
                src_svg = ASSETS_SVG_DIR / manifest[asset_id]["file"]
                shutil.copy2(src_svg, svg_dir / manifest[asset_id]["file"])
                oss_html = f'<div class="oss-stage"><img id="{sid}-oss-img" class="oss-img" src="assets/svg/{manifest[asset_id]["file"]}" alt="{asset_id}" /></div>'
            scene_js = _build_oss_svg_stage_js(fx, stage_style, idx, idx == 0, accent)
        else:
            scene_js = _build_procedural_js(comp, params, idx, idx == 0, accent)

        show_pill = bool(pill) and not is_atlas and not (comp == "story_world" and sc.get("callouts"))
        pill_top_style = ' style="top: 1520px;"' if comp == "story_world" else ""
        pill_start = 0.0 if idx == 0 else 0.28
        pill_dur = round(max(0.5, dur - pill_start - 0.1), 3)
        pill_html = (
            f'    <div id="{sid}-pill-wrap" class="clip stat-pill-wrap"{pill_top_style} data-start="{pill_start}" data-duration="{pill_dur}">\n'
            f'      <div id="{sid}-pill" class="stat-pill"><span class="stat-dot" style="background: {accent}; box-shadow: 0 0 12px {accent};"></span><span>{pill}</span></div>\n'
            f'    </div>'
            if show_pill else ""
        )
        pill_js = (
            f'    tl.fromTo("#{sid}-pill", {{ y: 28, opacity: 0, scale: 0.90 }}, {{ y: 0, opacity: 1, scale: 1, duration: 0.42, ease: "back.out(1.6)" }}, {pill_start});'
            if show_pill else ""
        )

        sc_html = f"""<template>
  <style>
{COMMON_CSS}
    .bg-stage {{ background: radial-gradient(circle at 50% 44%, {c2} 0%, {c1} 58%, {c3} 100%); }}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="1080" data-height="1920">
    <div id="{sid}-bg" class="bg-stage"></div>
{gl_html}
{oss_html}
    <svg id="{sid}-svg" class="hero-svg"{svg_z} viewBox="0 0 1080 1920" data-layout-allow-overflow xmlns="http://www.w3.org/2000/svg">
{SHARED_SVG_DEFS.format(accent=accent)}
      <g id="{sid}-cam"><g id="{sid}-world"></g></g>
    </svg>
{pill_html}
  </div>
  <script>
    const dur = {dur};
    const svg = document.getElementById("{sid}-svg");
    const camIn = document.getElementById("{sid}-cam");
    const worldG = document.getElementById("{sid}-world");
    const tl = gsap.timeline({{ paused: true }});
{COMMON_PRNG_JS}
{scene_js}
{pill_js}
    window.__timelines["{sid}"] = tl;
    tl.seek(0);
  </script>
</template>
"""
        (comp_dir / f"{sid}.html").write_text(sc_html, encoding="utf-8")
        hosts_html.append(
            f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" '
            f'data-start="{t_start}" data-duration="{dur}" data-track-index="0" data-track-kind="graphics" '
            f'data-width="1080" data-height="1920" style="z-index: 10;"></div>'
        )

    sfx_html = []
    if (sfx_dir / "swoosh.mp3").exists():
        for k, s_idx in enumerate([2, 5, 8], start=1):
            if s_idx < len(scene_windows):
                t_sfx = round(scene_windows[s_idx][0] + 0.033, 3)
                sfx_html.append(
                    f'      <audio id="sfx-{k}" src="assets/sfx/swoosh.mp3" class="clip" data-start="{t_sfx}" '
                    f'data-duration="0.45" data-volume="0.18" data-track-index="4"></audio>'
                )

    index_html = f"""<!doctype html>
<html lang="es">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <script src="assets/js/three.min.js"></script>
{get_world_atlas_head_tags(ep)}    <style>
      @font-face {{ font-family: 'Montserrat'; src: url('assets/fonts/Montserrat-Bold.ttf') format('truetype'); font-weight: 700 900; font-style: normal; }}
      @font-face {{ font-family: 'Montserrat'; src: url('assets/fonts/Montserrat-Medium.ttf') format('truetype'); font-weight: 400 600; font-style: normal; }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #0d101b; font-family: 'Montserrat', sans-serif; }}
      #root {{ position: relative; width: 1080px; height: 1920px; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total_r}" data-width="1080" data-height="1920" data-fps="{fps}">
{chr(10).join(hosts_html)}
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{total_r}" data-track-index="1" data-track-kind="captions" data-width="1080" data-height="1920" style="z-index: 25;"></div>
      <div id="progress" data-composition-id="progress" data-composition-src="compositions/progress.html" data-start="0" data-duration="{total_r}" data-track-index="2" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index: 40;"></div>
      <audio id="voice" src="assets/audio/voice.wav" class="clip" data-start="0" data-duration="{total_r}" data-volume="1" data-track-index="3"></audio>
{chr(10).join(sfx_html)}
    </div>
    <script>
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""
    (proj_dir / "index.html").write_text(index_html, encoding="utf-8")
    return proj_dir
