"""World Atlas 3D Globe, Real Natural Earth Silhouettes & HD Landmark Engine (v2).

Provides 100% deterministic 1080x1920 HyperFrames scenes:
- `atlas_globe_arcs`: Cloudless 3D Three.js Earth + thin glowing cyan arcs + swept-wing 3D jets.
- `atlas_country_focus`: Rapid 0.55s 3D camera lock-on to real 50m Natural Earth country borders
  with real national SVG flag clipped inside + glowing outline + rank & stat overlays.
- `atlas_bars_3d`: Isometric 3D comparison bars animated via clipPath (zero flag squashing).
- `atlas_landmark_scene`: Real HD landmark photography (Pexels / Wikimedia Commons) staged
  locally with continuous Ken Burns motion, atmospheric scrims, flag crest, and stat HUD.
"""

from __future__ import annotations

import json
import os
import shutil
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional

COMP_DIR = Path(__file__).resolve().parent
LIB_DIR = COMP_DIR / "lib"
COUNTRIES_JSON = LIB_DIR / "countries_compact.json"
EARTH_TEXTURE = LIB_DIR / "earth_day_2048.jpg"
FLAGS_DIR = COMP_DIR / "assets_flags"

try:
    from .story_worlds import sanitize_svg_fragment
except ImportError:
    from story_worlds import sanitize_svg_fragment

_COUNTRIES_CACHE: Optional[dict] = None

LANDMARK_CATALOG = {
    "fuji_sakura": "Monte Fuji nevado, cerezos en flor y arquitectura tradicional en Japón",
    "cancun_beach_pyramid": "Pirámide maya de Chichén Itzá o playa turquesa del Caribe en México",
    "great_wall_china": "Gran Muralla China sobre montañas verdes y atardecer",
    "colosseum_rome": "Coliseo Romano histórico al atardecer en Roma, Italia",
    "cappadocia_balloons": "Globos aerostáticos volando sobre Capadocia al amanecer en Turquía",
    "statue_liberty_ny": "Estatua de la Libertad y rascacielos de Nueva York en Estados Unidos",
    "sagrada_mediterranean": "Basílica de la Sagrada Familia en Barcelona y costa mediterránea de España",
    "eiffel_paris": "Torre Eiffel en París al atardecer en Francia",
    "arc_crowd_paris": "Arco del Triunfo y avenida Campos Elíseos en París, Francia",
    "tuvalu_atoll": "Pequeño atolón tropical de coral rodeado de océano turquesa en Tuvalu",
    "taj_mahal_india": "Taj Mahal reflejado en el agua al amanecer en la India",
    "christ_rio": "Cristo Redentor y bahía de Río de Janeiro en Brasil",
    "custom_landmark": "Paisaje o monumento emblemático real del país narrado",
}

LANDMARK_DEFAULT_QUERIES = {
    "fuji_sakura": "Mount Fuji cherry blossoms Japan landscape",
    "cancun_beach_pyramid": "Chichen Itza pyramid Mexico Cancun turquoise beach",
    "great_wall_china": "Great Wall of China mountains sunset",
    "colosseum_rome": "Colosseum Rome Italy golden hour",
    "cappadocia_balloons": "Cappadocia hot air balloons sunrise Turkey",
    "statue_liberty_ny": "Statue of Liberty New York skyline",
    "sagrada_mediterranean": "Sagrada Familia Barcelona Spain",
    "eiffel_paris": "Eiffel Tower Paris sunset",
    "arc_crowd_paris": "Arc de Triomphe Champs Elysees Paris",
    "tuvalu_atoll": "tropical coral island atoll aerial turquoise ocean",
    "taj_mahal_india": "Taj Mahal sunrise reflection India",
    "christ_rio": "Christ the Redeemer Rio de Janeiro Brazil",
}


def load_countries_compact() -> dict:
    global _COUNTRIES_CACHE
    if _COUNTRIES_CACHE is None:
        if COUNTRIES_JSON.exists():
            _COUNTRIES_CACHE = json.loads(COUNTRIES_JSON.read_text(encoding="utf-8"))
        else:
            _COUNTRIES_CACHE = {}
    return _COUNTRIES_CACHE


def _download_landmark_image(query: str, dest: Path) -> bool:
    """Fetches a real HD vertical/high-res landmark photo from Pexels or Wikimedia Commons."""
    q = (query or "").strip()
    if not q:
        return False

    pexels_key = os.getenv("PEXELS_API_KEY", "").strip()
    if pexels_key:
        for orient in ("portrait", ""):
            try:
                params = {"query": q, "per_page": 6}
                if orient:
                    params["orientation"] = orient
                url = "https://api.pexels.com/v1/search?" + urllib.parse.urlencode(params)
                req = urllib.request.Request(url, headers={"Authorization": pexels_key, "User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=15) as r:
                    data = json.loads(r.read().decode("utf-8"))
                for photo in data.get("photos", []):
                    src = photo.get("src") or {}
                    img_u = src.get("large2x") or src.get("large") or src.get("original")
                    if img_u:
                        ireq = urllib.request.Request(img_u, headers={"User-Agent": "Mozilla/5.0"})
                        with urllib.request.urlopen(ireq, timeout=20) as ir:
                            raw = ir.read()
                        if len(raw) > 25000:
                            dest.write_bytes(raw)
                            return True
            except Exception:
                pass

    # Fallback: Wikimedia Commons API (free, exact landmark search)
    try:
        wparams = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrnamespace": 6,
            "gsrsearch": q,
            "gsrlimit": 6,
            "prop": "imageinfo",
            "iiprop": "url|mime|size",
            "iiurlwidth": 1280,
        }
        wurl = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(wparams)
        req = urllib.request.Request(wurl, headers={"User-Agent": "HyperFramesAtlasBot/1.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            wdata = json.loads(r.read().decode("utf-8"))
        pages = list((wdata.get("query") or {}).get("pages", {}).values())
        for pg in pages:
            ii = (pg.get("imageinfo") or [{}])[0]
            mime = str(ii.get("mime") or "")
            if "jpeg" not in mime and "png" not in mime:
                continue
            img_u = ii.get("thumburl") or ii.get("url")
            if img_u:
                ireq = urllib.request.Request(img_u, headers={"User-Agent": "HyperFramesAtlasBot/1.0"})
                with urllib.request.urlopen(ireq, timeout=20) as ir:
                    raw = ir.read()
                if len(raw) > 25000:
                    dest.write_bytes(raw)
                    return True
    except Exception:
        pass
    return False


def stage_world_atlas_assets(proj_dir: Path, scenes: list[dict]) -> None:
    """Stages Earth texture, referenced SVG flags, country polygons, and real HD landmark photos."""
    countries = load_countries_compact()
    img_dir = proj_dir / "assets" / "img"
    flags_out = proj_dir / "assets" / "flags"
    lm_out = proj_dir / "assets" / "landmarks"
    js_dir = proj_dir / "assets" / "js"
    for d in (img_dir, flags_out, lm_out, js_dir):
        d.mkdir(parents=True, exist_ok=True)

    if EARTH_TEXTURE.exists():
        shutil.copy2(EARTH_TEXTURE, img_dir / "earth_day.jpg")

    needed_isos: set[str] = set()
    for idx, sc in enumerate(scenes):
        sid = f"sc{idx+1:02d}"
        for key in ("country_iso", "prev_country_iso"):
            val = str(sc.get(key) or "").upper().strip()
            if val:
                needed_isos.add(val)
        for item in sc.get("bars") or []:
            val = str(item.get("country_iso") or "").upper().strip()
            if val:
                needed_isos.add(val)

        if str(sc.get("component") or "").strip() == "atlas_landmark_scene":
            lm = str(sc.get("landmark") or "custom_landmark").strip().lower()
            iso = str(sc.get("country_iso") or "").upper().strip()
            cname = str(sc.get("country_name") or countries.get(iso, {}).get("name") or iso).strip()
            query = str(sc.get("media_query") or LANDMARK_DEFAULT_QUERIES.get(lm) or f"{cname} famous landmark").strip()
            dest = lm_out / f"{sid}.jpg"
            if dest.exists() or _download_landmark_image(query, dest):
                sc["_lm_photo"] = f"assets/landmarks/{sid}.jpg"
            elif lm in LANDMARK_DEFAULT_QUERIES and query != LANDMARK_DEFAULT_QUERIES[lm]:
                if _download_landmark_image(LANDMARK_DEFAULT_QUERIES[lm], dest):
                    sc["_lm_photo"] = f"assets/landmarks/{sid}.jpg"

    subset: dict = {}
    for iso in sorted(needed_isos):
        if iso in countries:
            subset[iso] = countries[iso]
        src_flag = FLAGS_DIR / f"{iso}.svg"
        if src_flag.exists():
            shutil.copy2(src_flag, flags_out / f"{iso}.svg")

    (js_dir / "atlas_countries.js").write_text(
        f"window.ATLAS_COUNTRIES = {json.dumps(subset, separators=(',', ':'), ensure_ascii=False)};\n",
        encoding="utf-8",
    )


def get_world_atlas_head_tags(ep: dict) -> str:
    has_atlas = ep.get("style") == "world_atlas" or any(
        str(sc.get("component") or "").startswith("atlas_") for sc in ep.get("scenes", [])
    )
    if has_atlas:
        return '    <script src="assets/js/atlas_countries.js"></script>\n'
    return ""


def get_atlas_scene_extra_html(sc: dict, sid: str) -> str:
    """Returns preload <img> tags, WebGL canvas / HD landmark photo, and Screen-space HUD overlays."""
    comp = str(sc.get("component") or "").strip()
    countries = load_countries_compact()
    dur = float(sc.get("_dur", 4.0))

    if comp in ("atlas_globe_arcs", "atlas_country_focus"):
        iso = str(sc.get("country_iso") or "FR").upper().strip()
        cname = str(sc.get("country_name") or countries.get(iso, {}).get("name") or iso).strip().upper()
        rank = str(sc.get("rank") or "").strip()
        stat_val = str(sc.get("stat_value") or "").strip()
        stat_unit = str(sc.get("stat_unit") or "").strip()

        flag_img = ""
        if comp == "atlas_country_focus" and iso:
            flag_img = f'    <img id="{sid}-flag-img" src="assets/flags/{iso}.svg" alt="" style="position:fixed;left:-9999px;top:-9999px;visibility:hidden;pointer-events:none;" />'

        rank_html = ""
        if rank or (comp == "atlas_country_focus" and cname):
            rank_span = (
                f'<span style="font-size:128px;font-weight:900;line-height:0.95;background:linear-gradient(180deg,#fff9c4 0%,#fde047 48%,#d97706 100%);'
                f'-webkit-background-clip:text;-webkit-text-fill-color:transparent;filter:drop-shadow(0 6px 14px rgba(0,0,0,0.9));">{rank}</span>'
                if rank else ""
            )
            rank_html = (
                f'    <div id="{sid}-rank" class="clip" data-layout-ignore data-start="0.22" data-duration="{round(max(0.5, dur - 0.25), 3)}" '
                f'style="position:absolute;left:90px;top:480px;display:flex;align-items:center;gap:28px;pointer-events:none;z-index:18;">'
                f'{rank_span}'
                f'<span style="font-size:66px;font-weight:900;color:#ffffff;letter-spacing:1.5px;text-shadow:0 5px 18px rgba(0,0,0,0.95),0 2px 6px rgba(0,0,0,0.95);">{cname}</span>'
                f'</div>'
            )

        stat_html = ""
        if stat_val:
            stat_html = (
                f'    <div id="{sid}-stat" class="clip" data-layout-ignore data-start="0.38" data-duration="{round(max(0.5, dur - 0.42), 3)}" '
                f'style="position:absolute;left:120px;right:120px;top:1265px;display:flex;justify-content:center;pointer-events:none;z-index:18;">'
                f'<div style="display:inline-flex;align-items:baseline;gap:16px;padding:18px 42px;border-radius:24px;background:rgba(10,16,32,0.82);'
                f'border:2px solid rgba(125,211,252,0.45);box-shadow:0 18px 44px rgba(0,0,0,0.68);">'
                f'<span style="font-size:74px;font-weight:900;color:#7dd3fc;text-shadow:0 0 22px rgba(56,189,248,0.65);">{stat_val}</span>'
                f'<span style="font-size:38px;font-weight:800;color:#e0f2fe;">{stat_unit}</span>'
                f'</div></div>'
            )

        return (
            f'    <img id="{sid}-earth-img" src="assets/img/earth_day.jpg" alt="" style="position:fixed;left:-9999px;top:-9999px;visibility:hidden;pointer-events:none;" />\n'
            f'{flag_img}\n'
            f'    <canvas id="{sid}-gl" width="1080" height="1920" style="position:absolute;inset:0;width:1080px;height:1920px;pointer-events:none;z-index:5;"></canvas>\n'
            f'{rank_html}\n'
            f'{stat_html}'
        )

    if comp == "atlas_bars_3d":
        bars = (sc.get("bars") or [])[:3]
        flag_tags = []
        for bi, b in enumerate(bars):
            biso = str(b.get("country_iso") or "").upper().strip()
            if biso and (FLAGS_DIR / f"{biso}.svg").exists():
                flag_tags.append(
                    f'    <img id="{sid}-bflag-{bi}" src="assets/flags/{biso}.svg" alt="" style="position:fixed;left:-9999px;top:-9999px;visibility:hidden;pointer-events:none;" />'
                )
        return "\n".join(flag_tags)

    if comp == "atlas_landmark_scene":
        iso = str(sc.get("country_iso") or "").upper().strip()
        cname = str(sc.get("country_name") or countries.get(iso, {}).get("name") or iso).strip().upper()
        lm_photo = sc.get("_lm_photo", "")
        stat_val = str(sc.get("stat_value") or "").strip()
        stat_unit = str(sc.get("stat_unit") or "").strip()

        photo_html = ""
        if lm_photo:
            photo_html = (
                f'    <div style="position:absolute;inset:0;overflow:hidden;z-index:2;pointer-events:none;">\n'
                f'      <img id="{sid}-lm-photo" src="{lm_photo}" alt="" style="position:absolute;left:-70px;top:-90px;width:1220px;height:2100px;object-fit:cover;transform-origin:center center;" />\n'
                f'      <div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(6,10,20,0.72) 0%,rgba(6,10,20,0.12) 28%,rgba(6,10,20,0.10) 68%,rgba(6,10,20,0.88) 100%);"></div>\n'
                f'    </div>'
            )

        flag_pill = ""
        if iso and (FLAGS_DIR / f"{iso}.svg").exists():
            stat_seg = f'<span style="color:#fde047;margin-left:10px;">· {stat_val} {stat_unit}</span>' if stat_val else ""
            flag_pill = (
                f'    <div id="{sid}-lcrest" class="clip" data-layout-ignore data-start="0.18" data-duration="{round(max(0.5, dur - 0.22), 3)}" '
                f'style="position:absolute;left:100px;right:100px;top:1485px;display:flex;justify-content:center;pointer-events:none;z-index:18;">'
                f'<div style="display:inline-flex;align-items:center;gap:18px;padding:16px 34px;border-radius:22px;background:rgba(10,16,32,0.84);border:2px solid rgba(255,255,255,0.22);box-shadow:0 16px 40px rgba(0,0,0,0.65);">'
                f'<img src="assets/flags/{iso}.svg" alt="" style="width:66px;height:46px;object-fit:cover;border-radius:8px;border:2px solid rgba(255,255,255,0.7);" />'
                f'<span style="font-size:38px;font-weight:900;color:#ffffff;letter-spacing:1.2px;">{cname}{stat_seg}</span>'
                f'</div></div>'
            )

        return f'{photo_html}\n{flag_pill}'

    return ""


def _build_globe_js(sc: dict, sid: str, is_first: bool) -> str:
    """Cloudless 3D Earth with swept-wing jets, fast 0.55s country lock-on, and 50m SVG flags."""
    comp = str(sc.get("component") or "atlas_country_focus")
    iso = str(sc.get("country_iso") or "FR").upper().strip()
    hl_mode = str(sc.get("highlight_mode") or "flag").strip()
    show_arcs = bool(sc.get("show_arcs", comp == "atlas_globe_arcs"))
    zoom_level = str(sc.get("zoom_level") or ("far" if comp == "atlas_globe_arcs" else "country")).strip()

    ui_anim = ""
    if sc.get("rank") or comp == "atlas_country_focus":
        ui_anim += f'  const rEl = document.getElementById("{sid}-rank"); if (rEl) tl.fromTo(rEl, {{ y: 20, opacity: 0, scale: 0.92 }}, {{ y: 0, opacity: 1, scale: 1, duration: 0.36, ease: "back.out(1.5)" }}, 0.22);\n'
    if sc.get("stat_value"):
        ui_anim += f'  const sEl = document.getElementById("{sid}-stat"); if (sEl) tl.fromTo(sEl, {{ y: 24, opacity: 0, scale: 0.94 }}, {{ y: 0, opacity: 1, scale: 1, duration: 0.38, ease: "back.out(1.4)" }}, 0.38);\n'

    return f"""
  const rand = mulberry32({700 + (abs(hash(sid + iso)) % 900)});
  for (let i = 0; i < 95; i++) {{
    const st = el("circle", {{ cx: rand() * 1080, cy: rand() * 1920, r: 1.2 + rand() * 2.8, fill: i % 5 === 0 ? "#fde047" : "#e2e8f0", opacity: (0.35 + rand() * 0.65).toFixed(2) }}, worldG);
    tl.fromTo(st, {{ opacity: 0.3 }}, {{ opacity: 1, duration: 1.4, yoyo: true, repeat: 3 }}, (i % 6) * 0.25);
  }}

  const glCanvas = document.getElementById("{sid}-gl");
  const earthImg = document.getElementById("{sid}-earth-img");
  const flagImg = document.getElementById("{sid}-flag-img");
  const cMap = window.ATLAS_COUNTRIES || {{}};
  const cData = cMap[{json.dumps(iso)}] || null;

  function latLonToVec3(lat, lon, radius) {{
    const phi = (lon + 180) * Math.PI / 180;
    const theta = (90 - lat) * Math.PI / 180;
    return new THREE.Vector3(
      -radius * Math.cos(phi) * Math.sin(theta),
       radius * Math.cos(theta),
       radius * Math.sin(phi) * Math.sin(theta)
    );
  }}

  function createJetMesh() {{
    const s = new THREE.Shape();
    s.moveTo(0, 0.085);
    s.lineTo(0.014, 0.032);
    s.lineTo(0.078, -0.018);
    s.lineTo(0.078, -0.034);
    s.lineTo(0.014, -0.012);
    s.lineTo(0.012, -0.056);
    s.lineTo(0.036, -0.074);
    s.lineTo(0.036, -0.084);
    s.lineTo(0, -0.070);
    s.lineTo(-0.036, -0.084);
    s.lineTo(-0.036, -0.074);
    s.lineTo(-0.012, -0.056);
    s.lineTo(-0.014, -0.012);
    s.lineTo(-0.078, -0.034);
    s.lineTo(-0.078, -0.018);
    s.lineTo(-0.014, 0.032);
    s.closePath();
    const g = new THREE.ExtrudeGeometry(s, {{ depth: 0.012, bevelEnabled: false }});
    g.center();
    return new THREE.Mesh(g, new THREE.MeshBasicMaterial({{ color: 0xffffff, side: THREE.DoubleSide }}));
  }}

  if (window.THREE && glCanvas) {{
    try {{
      const renderer = new THREE.WebGLRenderer({{ canvas: glCanvas, alpha: true, antialias: true, preserveDrawingBuffer: true }});
      renderer.setPixelRatio(1);
      renderer.setSize(1080, 1920, false);
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.16;

      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(40, 1080 / 1920, 0.1, 100);

      const amb = new THREE.AmbientLight(0xffffff, 1.22);
      const sun = new THREE.DirectionalLight(0xfffbeb, 0.78);
      const rim = new THREE.DirectionalLight(0x60a5fa, 0.55);
      scene.add(amb, sun, rim);

      const globeGroup = new THREE.Group();
      scene.add(globeGroup);

      const R = 2.0;
      const earthGeo = new THREE.SphereGeometry(R, 72, 54);
      const eCan = document.createElement("canvas");
      eCan.width = 2048;
      eCan.height = 1024;
      const eCtx = eCan.getContext("2d");
      eCtx.fillStyle = "#164e8a";
      eCtx.fillRect(0, 0, 2048, 1024);
      const earthTex = new THREE.CanvasTexture(eCan);
      const syncEarthTex = () => {{
        if (earthImg && earthImg.complete && earthImg.naturalWidth > 0) {{
          eCtx.save();
          eCtx.filter = "contrast(1.26) saturate(1.42) brightness(0.84)";
          eCtx.drawImage(earthImg, 0, 0, 2048, 1024);
          eCtx.restore();
          earthTex.needsUpdate = true;
        }}
      }};
      syncEarthTex();
      const earthMat = new THREE.MeshPhongMaterial({{
        map: earthTex,
        color: 0xffffff,
        specular: new THREE.Color(0x1e3a5f),
        shininess: 8
      }});
      globeGroup.add(new THREE.Mesh(earthGeo, earthMat));

      const atmoGeo = new THREE.SphereGeometry(R * 1.045, 56, 40);
      const atmoMat = new THREE.MeshBasicMaterial({{ color: 0x38bdf8, transparent: true, opacity: 0.22, side: THREE.BackSide }});
      globeGroup.add(new THREE.Mesh(atmoGeo, atmoMat));

      let patchMesh = null;
      let syncPatchTex = null;
      if (cData && cData.polys && cData.polys.length && "{comp}" === "atlas_country_focus") {{
        let minLon = 180, maxLon = -180, minLat = 90, maxLat = -90;
        const cLon = cData.cx || 0;
        const cLat = cData.cy || 0;
        const unwrapLon = (ln) => {{
          let v = ln;
          while (v - cLon > 180) v -= 360;
          while (v - cLon < -180) v += 360;
          return v;
        }};
        const nearPolys = cData.polys.filter(poly => {{
          if (!poly || !poly[0] || !poly[0].length) return false;
          let sumX = 0, sumY = 0;
          poly[0].forEach(([ln, lt]) => {{ sumX += unwrapLon(ln); sumY += lt; }});
          const ax = sumX / poly[0].length, ay = sumY / poly[0].length;
          return Math.abs(ax - cLon) <= 28 && Math.abs(ay - cLat) <= 22;
        }});
        const activePolys = nearPolys.length ? nearPolys : cData.polys;

        activePolys.forEach(poly => poly.forEach(ring => ring.forEach(([ln, lt]) => {{
          const uln = unwrapLon(ln);
          if (uln < minLon) minLon = uln;
          if (uln > maxLon) maxLon = uln;
          if (lt < minLat) minLat = lt;
          if (lt > maxLat) maxLat = lt;
        }})));
        const padLon = Math.max(4.5, (maxLon - minLon) * 0.25);
        const padLat = Math.max(4.5, (maxLat - minLat) * 0.25);
        const lon0 = minLon - padLon, lon1 = maxLon + padLon;
        const lat0 = Math.max(-86, minLat - padLat), lat1 = Math.min(86, maxLat + padLat);

        const pCan = document.createElement("canvas");
        pCan.width = 2048;
        pCan.height = 2048;
        const ctx = pCan.getContext("2d");

        const toPxRaw = (uln, lt) => [
          ((uln - lon0) / Math.max(0.01, lon1 - lon0)) * 2048,
          ((lat1 - lt) / Math.max(0.01, lat1 - lat0)) * 2048
        ];
        const toPx = (ln, lt) => toPxRaw(unwrapLon(ln), lt);

        const patchTex = new THREE.CanvasTexture(pCan);
        syncPatchTex = () => {{
          ctx.clearRect(0, 0, 2048, 2048);
          ctx.save();
          ctx.beginPath();
          activePolys.forEach(poly => poly.forEach(ring => {{
            ring.forEach(([ln, lt], idx) => {{
              const [px, py] = toPx(ln, lt);
              if (idx === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
            }});
            ctx.closePath();
          }}));
          ctx.shadowColor = "{('#fde047' if hl_mode == 'gold_glow' else '#ffffff')}";
          ctx.shadowBlur = 42;
          ctx.strokeStyle = "{('#fef08a' if hl_mode == 'gold_glow' else '#ffffff')}";
          ctx.lineWidth = Math.max(10, Math.min(26, 280 / Math.max(8, lon1 - lon0)));
          ctx.stroke();
          ctx.restore();

          ctx.save();
          ctx.beginPath();
          activePolys.forEach(poly => poly.forEach(ring => {{
            ring.forEach(([ln, lt], idx) => {{
              const [px, py] = toPx(ln, lt);
              if (idx === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
            }});
            ctx.closePath();
          }}));
          ctx.clip();

          if ("{hl_mode}" === "gold_glow") {{
            const grd = ctx.createRadialGradient(1024, 1024, 40, 1024, 1024, 920);
            grd.addColorStop(0, "#ffffff");
            grd.addColorStop(0.45, "#fde047");
            grd.addColorStop(1, "#f59e0b");
            ctx.fillStyle = grd;
            ctx.fillRect(0, 0, 2048, 2048);
          }} else if (flagImg && flagImg.complete && flagImg.naturalWidth > 0) {{
            const [bx0, by0] = toPxRaw(minLon, maxLat);
            const [bx1, by1] = toPxRaw(maxLon, minLat);
            ctx.drawImage(flagImg, bx0, by0, Math.max(60, bx1 - bx0), Math.max(60, by1 - by0));
          }} else {{
            ctx.fillStyle = "#38bdf8";
            ctx.fillRect(0, 0, 2048, 2048);
          }}
          ctx.restore();

          ctx.save();
          ctx.beginPath();
          activePolys.forEach(poly => poly.forEach(ring => {{
            ring.forEach(([ln, lt], idx) => {{
              const [px, py] = toPx(ln, lt);
              if (idx === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
            }});
            ctx.closePath();
          }}));
          ctx.strokeStyle = "#ffffff";
          ctx.lineWidth = Math.max(7, Math.min(18, 190 / Math.max(8, lon1 - lon0)));
          ctx.lineJoin = "round";
          ctx.stroke();
          ctx.restore();

          if ((maxLon - minLon) < 3.0 && (maxLat - minLat) < 3.0) {{
            const [cxp, cyp] = toPx(cData.cx, cData.cy);
            ctx.strokeStyle = "#fde047";
            ctx.lineWidth = 18;
            ctx.beginPath(); ctx.arc(cxp, cyp, 180, 0, Math.PI * 2); ctx.stroke();
            ctx.fillStyle = "rgba(253, 224, 71, 0.35)";
            ctx.beginPath(); ctx.arc(cxp, cyp, 110, 0, Math.PI * 2); ctx.fill();
          }}
          patchTex.needsUpdate = true;
        }};
        syncPatchTex();

        const phiStart = (lon0 + 180) * Math.PI / 180;
        const phiLen = (lon1 - lon0) * Math.PI / 180;
        const thetaStart = (90 - lat1) * Math.PI / 180;
        const thetaLen = (lat1 - lat0) * Math.PI / 180;
        const patchGeo = new THREE.SphereGeometry(R * 1.007, 48, 48, phiStart, phiLen, thetaStart, thetaLen);
        const patchMat = new THREE.MeshBasicMaterial({{ map: patchTex, transparent: true, opacity: 1.0, depthWrite: false }});
        patchMesh = new THREE.Mesh(patchGeo, patchMat);
        globeGroup.add(patchMesh);
      }}

      const targetLat = cData ? cData.cy : 46.7;
      const targetLon = cData ? cData.cx : 2.55;
      const flightPlanes = [];
      if ({'true' if show_arcs else 'false'}) {{
        const origins = [
          [40.7, -74.0], [-23.5, -46.6], [19.4, -99.1], [35.7, 139.7],
          [-33.8, 151.2], [25.2, 55.3], [-1.3, 36.8], [41.9, 12.5]
        ];
        const arcCoreMat = new THREE.MeshBasicMaterial({{ color: 0xe0f2fe, transparent: true, opacity: 0.9 }});
        const arcGlowMat = new THREE.MeshBasicMaterial({{ color: 0x38bdf8, transparent: true, opacity: 0.25 }});
        const hubPt = latLonToVec3(targetLat, targetLon, R * 1.015);
        if ("{comp}" === "atlas_globe_arcs") {{
          const hubBeacon = new THREE.Mesh(new THREE.RingGeometry(0.055, 0.10, 32), new THREE.MeshBasicMaterial({{ color: 0xfde047, side: THREE.DoubleSide }}));
          hubBeacon.position.copy(hubPt);
          hubBeacon.lookAt(hubPt.clone().multiplyScalar(2));
          globeGroup.add(hubBeacon);
        }}

        origins.forEach(([olat, olon], idx) => {{
          if (Math.abs(olat - targetLat) < 6 && Math.abs(olon - targetLon) < 8) return;
          const p0 = latLonToVec3(olat, olon, R * 1.012);
          const mid = p0.clone().add(hubPt).multiplyScalar(0.5);
          const arcDist = p0.distanceTo(hubPt);
          mid.normalize().multiplyScalar(R + 0.22 + arcDist * 0.20);
          const curve = new THREE.QuadraticBezierCurve3(p0, mid, hubPt);
          globeGroup.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 40, 0.0055, 6, false), arcCoreMat));
          globeGroup.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 40, 0.015, 6, false), arcGlowMat));
          const pl = createJetMesh();
          globeGroup.add(pl);
          flightPlanes.push({{ curve, pl, off: idx * 0.12 }});
        }});
      }}

      // Fast 0.55s lock-on onto the target country so camera is ALWAYS synced with narration!
      const startLat = targetLat + ("{zoom_level}" === "far" ? 8 : 4.5);
      const startLon = targetLon - ("{zoom_level}" === "far" ? 28 : 13.0);
      const dStart = "{zoom_level}" === "far" ? 7.4 : 5.35;
      const dEnd = "{zoom_level}" === "far" ? 5.95 : ("{zoom_level}" === "wide" ? 4.95 : 4.30);

      const glState = {{ t: 0 }};
      const renderFrame = (t) => {{
        const u = Math.min(1, Math.max(0, t / Math.max(0.1, dur)));
        const flyDur = "{zoom_level}" === "far" ? dur : Math.min(0.60, dur * 0.25);
        const uFly = Math.min(1, t / Math.max(0.1, flyDur));
        const ease = 1 - Math.pow(1 - uFly, 3);
        const curLat = startLat + (targetLat - startLat) * ease;
        let dLon = targetLon - startLon;
        while (dLon > 180) dLon -= 360;
        while (dLon < -180) dLon += 360;
        const curLon = startLon + dLon * ease;
        const dist = dStart + (dEnd - dStart) * u;

        const dir = latLonToVec3(curLat - 1.5, curLon, 1).normalize();
        camera.position.copy(dir.clone().multiplyScalar(dist));
        camera.lookAt(0, -0.05, 0);

        sun.position.copy(dir.clone().multiplyScalar(8).add(new THREE.Vector3(2, 4, 2)));
        rim.position.copy(dir.clone().multiplyScalar(-5).add(new THREE.Vector3(-3, 2, 0)));

        if (patchMesh) {{
          patchMesh.material.opacity = Math.min(1, u * 4.5 + 0.65);
        }}
        flightPlanes.forEach(fp => {{
          const p = (u * 1.45 + fp.off) % 1;
          const pos = fp.curve.getPointAt(p);
          const tan = fp.curve.getTangentAt(p).normalize();
          const upN = pos.clone().normalize();
          const right = new THREE.Vector3().crossVectors(tan, upN).normalize();
          const mat4 = new THREE.Matrix4().makeBasis(right, tan, upN);
          fp.pl.position.copy(pos);
          fp.pl.quaternion.setFromRotationMatrix(mat4);
        }});

        renderer.render(scene, camera);
      }};

      if (earthImg) earthImg.addEventListener("load", () => {{ syncEarthTex(); renderFrame(glState.t); }});
      if (flagImg && syncPatchTex) flagImg.addEventListener("load", () => {{ syncPatchTex(); renderFrame(glState.t); }});

      tl.fromTo(glState, {{ t: 0 }}, {{ t: dur, duration: dur, ease: "none", onUpdate: () => renderFrame(glState.t) }}, 0);
      renderFrame(0);
    }} catch (err) {{
      console.warn("WebGL globe fallback:", err);
    }}
  }}
{ui_anim}
"""


def _shade_hex(hex_col: str, factor: float) -> str:
    """Scales an #RRGGBB hex color cleanly without channel overflow or hue drift."""
    c = (hex_col or "#38bdf8").strip().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6:
        return "#0284c7" if factor < 1.0 else "#7dd3fc"
    try:
        rgb = [int(c[i:i+2], 16) for i in (0, 2, 4)]
    except ValueError:
        return "#0284c7" if factor < 1.0 else "#7dd3fc"
    if factor >= 1.0:
        out = [min(255, int(round(v + (255 - v) * min(0.85, factor - 1.0)))) for v in rgb]
    else:
        out = [max(0, int(round(v * max(0.15, factor)))) for v in rgb]
    return f"#{out[0]:02x}{out[1]:02x}{out[2]:02x}"


def _build_bars_3d_js(sc: dict, sid: str) -> str:
    """Isometric 3D comparison bars animated via SVG clipPath (never squashes flags!)."""
    bars = (sc.get("bars") or [])[:3]
    if not bars:
        bars = [
            {"country_iso": "US", "label": "EE.UU.", "value": 68.3, "display": "68.3 M", "color": "#38bdf8"},
            {"country_iso": "FR", "label": "FRANCIA", "value": 102, "display": "102 M", "color": "#fbbf24"},
        ]
    vals = [max(0.001, float(b.get("value", 1))) for b in bars]
    max_v = max(vals)
    min_v = min(vals)
    use_power = (max_v / max(0.001, min_v)) > 15.0

    n = len(bars)
    bw = 210 if n == 2 else 170
    gap = 85 if n == 2 else 55
    total_w = n * bw + (n - 1) * gap
    x0 = (1080 - total_w) / 2
    base_y = 1480
    max_h = 680

    lines = [
        f'  const rand = mulberry32({850 + n});',
        f'  const defs = svg.querySelector("defs");',
        f'  for (let i = 0; i < 65; i++) {{ el("circle", {{ cx: rand()*1080, cy: rand()*1680, r: 1.5+rand()*2.5, fill: "#e2e8f0", opacity: (0.3+rand()*0.5).toFixed(2) }}, worldG); }}',
        f'  el("ellipse", {{ cx: 540, cy: {base_y + 22}, rx: 410, ry: 44, fill: "#020617", opacity: "0.78", filter: "url(#soft_glow)" }}, worldG);',
    ]
    for bi, b in enumerate(bars):
        val = float(b.get("value", 1))
        val_txt = str(b.get("display") or (int(val) if val.is_integer() else round(val, 1)))
        col = str(b.get("color") or ("#38bdf8" if bi == 0 else ("#fbbf24" if bi == 1 else "#34d399")))
        dark = _shade_hex(col, 0.62)
        top_c = _shade_hex(col, 1.38)
        bx = x0 + bi * (bw + gap)
        ratio = (val / max_v) ** 0.34 if use_power else (val / max_v)
        bh = max(135, round(ratio * max_h))
        by = base_y - bh
        biso = str(b.get("country_iso") or "").upper().strip()
        lbl = str(b.get("label") or biso).upper()[:12]
        delay = bi * 0.18

        lines.append(f"""
  const bClip_{bi} = el("clipPath", {{ id: "{sid}-bc-{bi}" }}, defs);
  const bClipRect_{bi} = el("rect", {{ x: {bx - 20}, y: {base_y}, width: {bw + 70}, height: 0 }}, bClip_{bi});
  const barG_{bi} = el("g", {{ "clip-path": "url(#{sid}-bc-{bi})" }}, worldG);
  el("rect", {{ x: {bx}, y: {by}, width: {bw}, height: {bh}, fill: "{col}", rx: 4 }}, barG_{bi});
  el("polygon", {{ points: "{bx + bw},{by} {bx + bw + 32},{by - 18} {bx + bw + 32},{base_y - 18} {bx + bw},{base_y}", fill: "{dark}" }}, barG_{bi});
  el("polygon", {{ points: "{bx},{by} {bx + 32},{by - 18} {bx + bw + 32},{by - 18} {bx + bw},{by}", fill: "{top_c}" }}, barG_{bi});
  const bl_{bi} = el("text", {{ x: {bx + bw / 2}, y: {base_y + 64}, "text-anchor": "middle", fill: "#ffffff", "font-size": 34, "font-weight": 900, "data-layout-allow-safe-zone": "" }}, worldG);
  bl_{bi}.textContent = {json.dumps(lbl)};
  const vt_{bi} = el("text", {{ x: {bx + bw / 2 + 10}, y: {by - 44}, "text-anchor": "middle", fill: "{top_c}", stroke: "#020617", "stroke-width": 10, "paint-order": "stroke", "font-size": 66, "font-weight": 900, opacity: "0", "data-layout-allow-safe-zone": "" }}, worldG);
  vt_{bi}.textContent = {json.dumps(val_txt)};
  tl.fromTo(bClipRect_{bi}, {{ attr: {{ y: {base_y}, height: 0 }} }}, {{ attr: {{ y: {by - 28}, height: {bh + 36} }}, duration: 0.65, ease: "power3.out" }}, {delay});
  tl.fromTo(vt_{bi}, {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "back.out(1.6)" }}, {delay + 0.35});
""")
        if biso:
            fw = bw - 48
            fh = round(fw * 0.68)
            fy = round(by + max(18, (bh - fh) * 0.45))
            lines.append(f"""
  el("image", {{ href: "assets/flags/{biso}.svg", x: {bx + 24}, y: {fy}, width: {fw}, height: {fh}, preserveAspectRatio: "xMidYMid slice" }}, barG_{bi});
  el("rect", {{ x: {bx + 24}, y: {fy}, width: {fw}, height: {fh}, fill: "none", stroke: "rgba(255,255,255,0.75)", "stroke-width": 3 }}, barG_{bi});
""")
    return "\n".join(lines)


def _build_landmark_scene_js(sc: dict, sid: str, accent: str) -> str:
    """Animates real HD landmark photography with continuous Ken Burns zoom/pan + flag crest."""
    seed = 510 + (abs(hash(sid)) % 900)
    custom_svg = sanitize_svg_fragment(str(sc.get("custom_svg") or ""))
    has_photo = bool(sc.get("_lm_photo"))
    dx = -34 if (seed % 2 == 0) else 34

    if has_photo:
        kb_js = f"""
  const lmImg = document.getElementById("{sid}-lm-photo");
  if (lmImg) {{
    tl.fromTo(lmImg, {{ scale: 1.02, x: 0, y: 0 }}, {{ scale: 1.13, x: {dx}, y: -26, duration: dur, ease: "none" }}, 0);
  }}
  const lCrest = document.getElementById("{sid}-lcrest");
  if (lCrest) {{
    tl.fromTo(lCrest, {{ y: 26, opacity: 0, scale: 0.94 }}, {{ y: 0, opacity: 1, scale: 1, duration: 0.42, ease: "back.out(1.5)" }}, 0.18);
  }}
"""
        return f"""
  const rand = mulberry32({seed});
{kb_js}
"""

    # Clean fallback atmospheric bokeh if offline
    return f"""
  const rand = mulberry32({seed});
  const orbs = seedBokeh(svg, rand, "{accent}", 12);
  addCameraAndBokeh(camIn, worldG, orbs, dur, {"true" if sid == "sc01" else "false"});
  const lCrest = document.getElementById("{sid}-lcrest");
  if (lCrest) tl.fromTo(lCrest, {{ y: 26, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.4 }}, 0.18);
"""


def build_world_atlas_scene_js(sc: dict, sid: str, is_first: bool, accent: str) -> str:
    comp = str(sc.get("component") or "").strip()
    if comp in ("atlas_globe_arcs", "atlas_country_focus"):
        return _build_globe_js(sc, sid, is_first)
    if comp == "atlas_bars_3d":
        return _build_bars_3d_js(sc, sid)
    return _build_landmark_scene_js(sc, sid, accent)
