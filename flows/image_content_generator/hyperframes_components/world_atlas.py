"""World Atlas 3D Globe, Real Natural Earth Silhouettes & Country Landmarks Engine.

Provides 100% offline/CI-deterministic 1080x1920 HyperFrames scenes:
- `atlas_globe_arcs`: Real 3D Three.js Earth globe + curved flight arcs & planes converging on a hub.
- `atlas_country_focus`: Real 3D Three.js Earth flying to real 50m Natural Earth country borders
  with real national SVG flag clipped inside + glowing outline + rank & stat overlays.
- `atlas_bars_3d`: Isometric 3D comparison bars with real flags & animated stat counters.
- `atlas_landmark_scene`: Curated 2D illustrated country landmark stages (Eiffel Tower, Arc de Triomphe
  + crowd, Cappadocia balloons, Fuji + sakura, Mayan pyramid + Cancun coast, Colosseum, Great Wall,
  Statue of Liberty, Sagrada Familia, Tuvalu atoll, Taj Mahal, Christ the Redeemer, or custom).
"""

from __future__ import annotations

import json
import shutil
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
    "fuji_sakura": "Monte Fuji nevado, puerta torii japonesa y pétalos de cerezo",
    "cancun_beach_pyramid": "Playa turquesa del Caribe mexicano, palmeras y pirámide maya",
    "great_wall_china": "Gran Muralla China serpenteando sobre montañas al atardecer",
    "colosseum_rome": "Coliseo Romano iluminado en hora dorada con cipreses",
    "cappadocia_balloons": "Chimeneas de hadas en Capadocia y decenas de globos aerostáticos al amanecer",
    "statue_liberty_ny": "Estatua de la Libertad y rascacielos de Nueva York en la bahía",
    "sagrada_mediterranean": "Basílica de la Sagrada Familia frente al mar Mediterráneo y sol",
    "eiffel_paris": "Torre Eiffel de celosía metálica en París con edificios haussmanianos",
    "arc_crowd_paris": "Avenida de los Campos Elíseos hacia el Arco del Triunfo llena de turistas con maletas",
    "tuvalu_atoll": "Diminuto atolón de coral y palmeras en mitad del océano Pacífico",
    "taj_mahal_india": "Taj Mahal con cúpulas y espejo de agua al amanecer",
    "christ_rio": "Cristo Redentor sobre el Pan de Azúcar en Río de Janeiro",
    "custom_landmark": "Escenario atmosférico del país con bandera real e ilustración SVG personalizada",
}


def load_countries_compact() -> dict:
    global _COUNTRIES_CACHE
    if _COUNTRIES_CACHE is None:
        if COUNTRIES_JSON.exists():
            _COUNTRIES_CACHE = json.loads(COUNTRIES_JSON.read_text(encoding="utf-8"))
        else:
            _COUNTRIES_CACHE = {}
    return _COUNTRIES_CACHE


def stage_world_atlas_assets(proj_dir: Path, scenes: list[dict]) -> None:
    """Copies only Earth texture, referenced SVG flags, and referenced country polygons into proj_dir."""
    countries = load_countries_compact()
    img_dir = proj_dir / "assets" / "img"
    flags_out = proj_dir / "assets" / "flags"
    js_dir = proj_dir / "assets" / "js"
    for d in (img_dir, flags_out, js_dir):
        d.mkdir(parents=True, exist_ok=True)

    if EARTH_TEXTURE.exists():
        shutil.copy2(EARTH_TEXTURE, img_dir / "earth_day.jpg")

    needed_isos: set[str] = set()
    for sc in scenes:
        for key in ("country_iso", "prev_country_iso"):
            val = str(sc.get(key) or "").upper().strip()
            if val:
                needed_isos.add(val)
        for item in sc.get("bars") or []:
            val = str(item.get("country_iso") or "").upper().strip()
            if val:
                needed_isos.add(val)
        for pt in sc.get("arc_origins") or []:
            val = str(pt.get("country_iso") or "").upper().strip()
            if val:
                needed_isos.add(val)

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
    """Includes atlas_countries.js in index.html only when needed."""
    has_atlas = ep.get("style") == "world_atlas" or any(
        str(sc.get("component") or "").startswith("atlas_") for sc in ep.get("scenes", [])
    )
    if has_atlas:
        return '    <script src="assets/js/atlas_countries.js"></script>\n'
    return ""


def get_atlas_scene_extra_html(sc: dict, sid: str) -> str:
    """Returns hidden preload <img> tags (Earth + Flags) + WebGL canvas + Screen-space Rank/Stat overlays."""
    comp = str(sc.get("component") or "").strip()
    countries = load_countries_compact()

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
                f'<span style="font-size:126px;font-weight:900;line-height:0.95;background:linear-gradient(180deg,#fff9c4 0%,#fde047 48%,#d97706 100%);'
                f'-webkit-background-clip:text;-webkit-text-fill-color:transparent;filter:drop-shadow(0 6px 14px rgba(0,0,0,0.85));">{rank}</span>'
                if rank else ""
            )
            rank_html = (
                f'    <div id="{sid}-rank" class="clip" data-layout-ignore data-start="0.18" data-duration="{round(max(0.5, float(sc.get("_dur", 4.0)) - 0.22), 3)}" '
                f'style="position:absolute;left:95px;top:490px;display:flex;align-items:center;gap:24px;pointer-events:none;z-index:18;">'
                f'{rank_span}'
                f'<span style="font-size:64px;font-weight:900;color:#ffffff;letter-spacing:1.5px;text-shadow:0 5px 18px rgba(0,0,0,0.9),0 2px 4px rgba(0,0,0,0.95);">{cname}</span>'
                f'</div>'
            )

        stat_html = ""
        if stat_val:
            stat_html = (
                f'    <div id="{sid}-stat" class="clip" data-layout-ignore data-start="0.45" data-duration="{round(max(0.5, float(sc.get("_dur", 4.0)) - 0.5), 3)}" '
                f'style="position:absolute;left:120px;right:120px;top:1240px;display:flex;justify-content:center;pointer-events:none;z-index:18;">'
                f'<div style="display:inline-flex;align-items:baseline;gap:16px;padding:18px 40px;border-radius:24px;background:rgba(15,23,42,0.78);'
                f'border:2px solid rgba(125,211,252,0.38);box-shadow:0 18px 44px rgba(0,0,0,0.62);">'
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
        if iso and (FLAGS_DIR / f"{iso}.svg").exists():
            return f'    <img id="{sid}-lflag" src="assets/flags/{iso}.svg" alt="" style="position:fixed;left:-9999px;top:-9999px;visibility:hidden;pointer-events:none;" />'
    return ""


def _build_globe_js(sc: dict, sid: str, is_first: bool) -> str:
    """Builds Three.js 3D spinning/flying Earth Globe with real Natural Earth borders + SVG flags + flight arcs."""
    comp = str(sc.get("component") or "atlas_country_focus")
    iso = str(sc.get("country_iso") or "FR").upper().strip()
    prev_iso = str(sc.get("prev_country_iso") or "").upper().strip()
    hl_mode = str(sc.get("highlight_mode") or "flag").strip()
    show_arcs = bool(sc.get("show_arcs", comp == "atlas_globe_arcs"))
    zoom_level = str(sc.get("zoom_level") or ("far" if comp == "atlas_globe_arcs" else "country")).strip()

    ui_anim = ""
    if sc.get("rank") or comp == "atlas_country_focus":
        ui_anim += f'  const rEl = document.getElementById("{sid}-rank"); if (rEl) tl.fromTo(rEl, {{ y: 24, opacity: 0, scale: 0.9 }}, {{ y: 0, opacity: 1, scale: 1, duration: 0.45, ease: "back.out(1.6)" }}, 0.18);\n'
    if sc.get("stat_value"):
        ui_anim += f'  const sEl = document.getElementById("{sid}-stat"); if (sEl) tl.fromTo(sEl, {{ y: 28, opacity: 0, scale: 0.92 }}, {{ y: 0, opacity: 1, scale: 1, duration: 0.45, ease: "back.out(1.5)" }}, 0.42);\n'

    return f"""
  // Starfield backdrop behind Three.js Earth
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
  const pData = cMap[{json.dumps(prev_iso)}] || null;

  function latLonToVec3(lat, lon, radius) {{
    const phi = (lon + 180) * Math.PI / 180;
    const theta = (90 - lat) * Math.PI / 180;
    return new THREE.Vector3(
      -radius * Math.cos(phi) * Math.sin(theta),
       radius * Math.cos(theta),
       radius * Math.sin(phi) * Math.sin(theta)
    );
  }}

  if (window.THREE && glCanvas) {{
    try {{
      const renderer = new THREE.WebGLRenderer({{ canvas: glCanvas, alpha: true, antialias: true, preserveDrawingBuffer: true }});
      renderer.setPixelRatio(1);
      renderer.setSize(1080, 1920, false);
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.15;

      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(40, 1080 / 1920, 0.1, 100);

      const amb = new THREE.AmbientLight(0xffffff, 1.15);
      const sun = new THREE.DirectionalLight(0xfffbeb, 0.85);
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
          eCtx.filter = "contrast(1.18) saturate(1.38) brightness(0.95)";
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

      // Glowing blue atmospheric halo shell
      const atmoGeo = new THREE.SphereGeometry(R * 1.045, 56, 40);
      const atmoMat = new THREE.MeshBasicMaterial({{ color: 0x38bdf8, transparent: true, opacity: 0.20, side: THREE.BackSide }});
      globeGroup.add(new THREE.Mesh(atmoGeo, atmoMat));

      // High-resolution regional Spherical Patch for real 50m country polygon + clipped SVG flag!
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
        // Keep polygons near the country core so distant islands don't stretch the flag/camera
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
          // 1. Soft outer golden/white glow aura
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

          // 2. Clip inside real country borders (mainland + islands) and draw national flag or gold glow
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

          // 3. Crisp top country outline border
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

          // Tiny-island beacon fallback (e.g., Tuvalu TV) so microstates glow unmistakably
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

      // Glowing 3D flight arcs converging onto target hub (when show_arcs is true)
      const targetLat = cData ? cData.cy : 46.7;
      const targetLon = cData ? cData.cx : 2.55;
      const flightPlanes = [];
      if ({'true' if show_arcs else 'false'}) {{
        const origins = [
          [40.7, -74.0], [-23.5, -46.6], [19.4, -99.1], [35.7, 139.7],
          [-33.8, 151.2], [25.2, 55.3], [-1.3, 36.8], [41.9, 12.5]
        ];
        const arcMat = new THREE.MeshBasicMaterial({{ color: 0xbae6fd, transparent: true, opacity: 0.85 }});
        const planeGeo = new THREE.ConeGeometry(0.045, 0.14, 4);
        const planeMat = new THREE.MeshBasicMaterial({{ color: 0xffffff }});
        const hubPt = latLonToVec3(targetLat, targetLon, R * 1.015);
        if ("{comp}" === "atlas_globe_arcs") {{
          const hubBeacon = new THREE.Mesh(new THREE.RingGeometry(0.06, 0.11, 28), new THREE.MeshBasicMaterial({{ color: 0xfde047, side: THREE.DoubleSide }}));
          hubBeacon.position.copy(hubPt);
          hubBeacon.lookAt(hubPt.clone().multiplyScalar(2));
          globeGroup.add(hubBeacon);
        }}

        origins.forEach(([olat, olon], idx) => {{
          if (Math.abs(olat - targetLat) < 6 && Math.abs(olon - targetLon) < 8) return;
          const p0 = latLonToVec3(olat, olon, R * 1.012);
          const mid = p0.clone().add(hubPt).multiplyScalar(0.5);
          const arcDist = p0.distanceTo(hubPt);
          mid.normalize().multiplyScalar(R + 0.25 + arcDist * 0.22);
          const curve = new THREE.QuadraticBezierCurve3(p0, mid, hubPt);
          const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 36, 0.011, 6, false), arcMat);
          globeGroup.add(tube);
          const pl = new THREE.Mesh(planeGeo, planeMat);
          globeGroup.add(pl);
          flightPlanes.push({{ curve, pl, off: idx * 0.12 }});
        }});
      }}

      // Camera flight: rapidly arrive over target country by u=0.45, then gentle hero zoom!
      const startLat = pData ? pData.cy : (targetLat + 12);
      const startLon = pData ? pData.cx : (targetLon - 34);
      const dStart = "{zoom_level}" === "far" ? 7.6 : 6.6;
      const dEnd = "{zoom_level}" === "far" ? 6.1 : ("{zoom_level}" === "wide" ? 5.3 : 4.55);

      const glState = {{ t: 0 }};
      const renderFrame = (t) => {{
        const u = Math.min(1, Math.max(0, t / Math.max(0.1, dur)));
        const uFly = Math.min(1, u / 0.45);
        const ease = 1 - Math.pow(1 - uFly, 3);
        const curLat = startLat + (targetLat - startLat) * ease;
        let dLon = targetLon - startLon;
        while (dLon > 180) dLon -= 360;
        while (dLon < -180) dLon += 360;
        const curLon = startLon + dLon * ease;
        const dist = dStart + (dEnd - dStart) * Math.min(1, u * 1.15);

        const dir = latLonToVec3(curLat - 1.5, curLon, 1).normalize();
        camera.position.copy(dir.clone().multiplyScalar(dist));
        camera.lookAt(0, -0.05, 0);

        // Keep sun lighting illuminating the camera-facing hemisphere gracefully
        sun.position.copy(dir.clone().multiplyScalar(8).add(new THREE.Vector3(2, 4, 2)));
        rim.position.copy(dir.clone().multiplyScalar(-5).add(new THREE.Vector3(-3, 2, 0)));

        if (patchMesh) {{
          patchMesh.material.opacity = Math.min(1, u * 3.5 + 0.45);
        }}
        flightPlanes.forEach(fp => {{
          const p = (u * 1.45 + fp.off) % 1;
          const pos = fp.curve.getPointAt(p);
          const tan = fp.curve.getTangentAt(p);
          fp.pl.position.copy(pos);
          fp.pl.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), tan.normalize());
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


def _build_bars_3d_js(sc: dict, sid: str) -> str:
    """Isometric 3D comparison bars with real national flags and bold outlined numbers."""
    bars = (sc.get("bars") or [])[:3]
    if not bars:
        bars = [
            {"country_iso": "US", "label": "EE.UU.", "value": 37.9, "color": "#38bdf8"},
            {"country_iso": "FR", "label": "FRANCIA", "value": 57, "color": "#fbbf24"},
        ]
    max_v = max(0.001, max(float(b.get("value", 1)) for b in bars))
    n = len(bars)
    bw = 195 if n == 2 else 155
    gap = 75 if n == 2 else 45
    total_w = n * bw + (n - 1) * gap
    x0 = (1080 - total_w) / 2
    base_y = 1480
    max_h = 680

    lines = [
        f'  const rand = mulberry32({850 + n});',
        f'  for (let i = 0; i < 60; i++) {{ el("circle", {{ cx: rand()*1080, cy: rand()*1650, r: 1.5+rand()*2.5, fill: "#e2e8f0", opacity: (0.3+rand()*0.5).toFixed(2) }}, worldG); }}',
        f'  el("ellipse", {{ cx: 540, cy: {base_y + 20}, rx: 380, ry: 42, fill: "#020617", opacity: "0.75", filter: "url(#soft_glow)" }}, worldG);',
    ]
    for bi, b in enumerate(bars):
        val = float(b.get("value", 1))
        val_txt = str(b.get("display") or (int(val) if val.is_integer() else round(val, 1)))
        col = str(b.get("color") or ("#38bdf8" if bi == 0 else "#fbbf24"))
        dark = "#0284c7" if col == "#38bdf8" else ("#b45309" if col == "#fbbf24" else "#1e293b")
        top_c = "#7dd3fc" if col == "#38bdf8" else ("#fde047" if col == "#fbbf24" else col)
        bx = x0 + bi * (bw + gap)
        bh = max(140, round((val / max_v) * max_h))
        by = base_y - bh
        biso = str(b.get("country_iso") or "").upper().strip()
        lbl = str(b.get("label") or biso).upper()[:12]
        delay = bi * 0.28

        lines.append(f"""
  const barG_{bi} = el("g", {{ id: "{sid}-bar-{bi}" }}, worldG);
  // 3D front face, right perspective bevel & top bevel
  el("rect", {{ x: {bx}, y: {by}, width: {bw}, height: {bh}, fill: "{col}", rx: 4 }}, barG_{bi});
  el("polygon", {{ points: "{bx + bw},{by} {bx + bw + 32},{by - 18} {bx + bw + 32},{base_y - 18} {bx + bw},{base_y}", fill: "{dark}" }}, barG_{bi});
  el("polygon", {{ points: "{bx},{by} {bx + 32},{by - 18} {bx + bw + 32},{by - 18} {bx + bw},{by}", fill: "{top_c}" }}, barG_{bi});
  // Value label floating above 3D bar
  const vt_{bi} = el("text", {{ x: {bx + bw / 2 + 12}, y: {by - 48}, "text-anchor": "middle", fill: "{top_c}", stroke: "#020617", "stroke-width": 10, "paint-order": "stroke", "font-size": 76, "font-weight": 900, "data-layout-allow-safe-zone": "" }}, barG_{bi});
  vt_{bi}.textContent = {json.dumps(val_txt)};
  // Country label below
  const bl_{bi} = el("text", {{ x: {bx + bw / 2}, y: {base_y + 62}, "text-anchor": "middle", fill: "#e2e8f0", "font-size": 32, "font-weight": 800, "data-layout-allow-safe-zone": "" }}, worldG);
  bl_{bi}.textContent = {json.dumps(lbl)};
  tl.fromTo(barG_{bi}, {{ scaleY: 0.08, opacity: 0.2, svgOrigin: "{bx + bw / 2} {base_y}" }}, {{ scaleY: 1, opacity: 1, duration: 0.95, ease: "power3.out" }}, {delay});
""")
        if biso:
            lines.append(f"""
  const bf_{bi} = el("image", {{ href: "assets/flags/{biso}.svg", x: {bx + 24}, y: {by + bh * 0.38}, width: {bw - 48}, height: {(bw - 48) * 0.68}, preserveAspectRatio: "xMidYMid slice" }}, barG_{bi});
  el("rect", {{ x: {bx + 24}, y: {by + bh * 0.38}, width: {bw - 48}, height: {(bw - 48) * 0.68}, fill: "none", stroke: "rgba(255,255,255,0.65)", "stroke-width": 3 }}, barG_{bi});
""")
    return "\n".join(lines)


def _build_landmark_scene_js(sc: dict, sid: str, accent: str) -> str:
    """Renders detailed unmistakable country landmarks + optional real country flag crest."""
    lm = str(sc.get("landmark") or "custom_landmark").strip().lower()
    iso = str(sc.get("country_iso") or "").upper().strip()
    custom_svg = sanitize_svg_fragment(str(sc.get("custom_svg") or ""))
    seed = 510 + (abs(hash(sid + lm)) % 900)

    body = ""
    if lm == "eiffel_paris":
        body = """
  // Paris sunset sky + Eiffel Tower steel X-lattice + Haussmann buildings + trees
  const sky = el("linearGradient", { id: "lm_sky", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, defs);
  el("stop", { offset: "0%", "stop-color": "#1e3a8a" }, sky);
  el("stop", { offset: "55%", "stop-color": "#7c5295" }, sky);
  el("stop", { offset: "88%", "stop-color": "#f4978e" }, sky);
  el("stop", { offset: "100%", "stop-color": "#fde68a" }, sky);
  el("rect", { x: -120, y: -120, width: 1320, height: 1750, fill: "url(#lm_sky)" }, worldG);
  el("circle", { cx: 140, cy: 1340, r: 240, fill: "#fef3c7", opacity: "0.55", filter: "url(#soft_glow)" }, worldG);
  el("rect", { x: -120, y: 1510, width: 1320, height: 520, fill: "#80b955" }, worldG);
  // Haussmann apartments in background
  [[40,1410,160,110],[220,1430,140,90],[730,1415,150,105],[900,1395,160,125]].forEach(([bx,by,bw,bh]) => {
    el("rect", { x: bx, y: by, width: bw, height: bh, fill: "#e2e8f0" }, worldG);
    el("polygon", { points: `${bx-6},${by} ${bx+bw+6},${by} ${bx+bw-12},${by-28} ${bx+12},${by-28}`, fill: "#475569" }, worldG);
    for (let r = 0; r < 3; r++) el("rect", { x: bx+14, y: by+16+r*26, width: bw-28, height: 10, fill: "#334155", opacity: "0.6" }, worldG);
  });
  // Detailed Eiffel Tower steel structure (540 center)
  const tw = el("g", { id: "lm-eiffel" }, worldG);
  // Outer sweeping legs + spire
  el("path", { d: "M536,360 L544,360 L546,455 L562,462 L568,785 L622,1085 L775,1525 L710,1525 L595,1160 L540,1160 L485,1160 L370,1525 L305,1525 L458,1085 L512,785 L518,462 L534,455 Z", fill: "none", stroke: "#8f6b47", "stroke-width": 14, "stroke-linejoin": "round" }, tw);
  // Inner arch legs
  el("path", { d: "M370,1525 Q540,1235 710,1525", fill: "none", stroke: "#735334", "stroke-width": 18 }, tw);
  // Programmatic X-lattice truss bracing across all 3 tiers!
  for (let y = 520; y < 1490; y += 52) {
    const t = (y - 520) / 970;
    const hw = 24 + Math.pow(t, 1.55) * 185;
    el("line", { x1: 540 - hw, y1: y, x2: 540 + hw, y2: y + 48, stroke: "#8f6b47", "stroke-width": 4.2, opacity: "0.88" }, tw);
    el("line", { x1: 540 + hw, y1: y, x2: 540 - hw, y2: y + 48, stroke: "#8f6b47", "stroke-width": 4.2, opacity: "0.88" }, tw);
  }
  // 3 observation decks
  el("rect", { x: 422, y: 1230, width: 236, height: 26, rx: 4, fill: "#a47e56" }, tw);
  el("rect", { x: 472, y: 985, width: 136, height: 22, rx: 4, fill: "#a47e56" }, tw);
  el("rect", { x: 512, y: 550, width: 56, height: 18, rx: 4, fill: "#a47e56" }, tw);
  // Park trees flanking foreground
  [60, 145, 225, 855, 935, 1020].forEach((tx, idx) => {
    el("rect", { x: tx-7, y: 1470, width: 14, height: 65, fill: "#5c3317" }, worldG);
    el("circle", { cx: tx, cy: 1445, r: 42 + (idx % 2)*10, fill: "#16a34a" }, worldG);
    el("circle", { cx: tx-12, cy: 1432, r: 24, fill: "#4ade80", opacity: "0.55" }, worldG);
  });
  tl.fromTo(tw, { y: 40, scale: 0.96, svgOrigin: "540 1520" }, { y: 0, scale: 1.03, duration: dur, ease: "sine.inOut" }, 0);
"""
    elif lm == "arc_crowd_paris":
        body = """
  // Champs-Élysées perspective boulevard + Arc de Triomphe + animated tourist crowd
  const sky = el("linearGradient", { id: "lm_arc", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, defs);
  el("stop", { offset: "0%", "stop-color": "#1e295b" }, sky);
  el("stop", { offset: "55%", "stop-color": "#8b6f8e" }, sky);
  el("stop", { offset: "100%", "stop-color": "#f6bd98" }, sky);
  el("rect", { x: -120, y: -120, width: 1320, height: 1200, fill: "url(#lm_arc)" }, worldG);
  el("circle", { cx: 740, cy: 640, r: 85, fill: "#fef3c7", opacity: "0.7", filter: "url(#soft_glow)" }, worldG);
  el("rect", { x: -120, y: 1020, width: 1320, height: 1020, fill: "#64697d" }, worldG);
  // Perspective avenue buildings left & right
  el("polygon", { points: "-40,260 280,580 280,1040 -40,1260", fill: "#3e4663" }, worldG);
  el("polygon", { points: "1120,260 800,580 800,1040 1120,1260", fill: "#3e4663" }, worldG);
  // Arc de Triomphe center landmark
  const arc = el("g", {}, worldG);
  el("rect", { x: 355, y: 690, width: 370, height: 350, fill: "#d6cab8", stroke: "#b8aa96", "stroke-width": 4 }, arc);
  el("rect", { x: 342, y: 675, width: 396, height: 34, fill: "#e7decb" }, arc);
  el("path", { d: "M465,1040 L465,875 A75,75 0 0,1 615,875 L615,1040 Z", fill: "#948aa8" }, arc);
  // Avenue trees
  for (let i = 0; i < 6; i++) {
    const t = i / 5;
    const lx = 330 - t * 290, rx = 750 + t * 290, ty = 980 + t * 140, rr = 22 + t * 38;
    el("circle", { cx: lx, cy: ty, r: rr, fill: "#2e8b3c" }, worldG);
    el("circle", { cx: rx, cy: ty, r: rr, fill: "#2e8b3c" }, worldG);
  }
  // Yellow dashed road center + animated tourist crowd with suitcases
  for (let k = 0; k < 5; k++) el("rect", { x: 528, y: 1120 + k * 150, width: 24, height: 85, fill: "#facc15" }, worldG);
  const packCols = ["#38bdf8","#ef4444","#eab308","#22c55e","#a855f7","#f97316"];
  for (let p = 0; p < 55; p++) {
    const row = p / 55;
    const py = 1050 + row * 790;
    const spread = 140 + row * 410;
    const px = 540 + (rand() - 0.5) * 2 * spread;
    const scP = 0.25 + row * 0.95;
    const pg = el("g", { transform: `translate(${px},${py}) scale(${scP})` }, worldG);
    el("circle", { cx: 0, cy: -52, r: 16, fill: "#1e1b24" }, pg);
    el("rect", { x: -16, y: -32, width: 32, height: 48, rx: 10, fill: packCols[p % 6] }, pg);
    el("rect", { x: 18, y: -12, width: 16, height: 28, rx: 4, fill: packCols[(p + 2) % 6] }, pg);
    tl.fromTo(pg, { y: 18 }, { y: -18, duration: 1.4, yoyo: true, repeat: 2, ease: "sine.inOut" }, (p % 5) * 0.15);
  }
"""
    elif lm == "cappadocia_balloons":
        body = """
  // Cappadocia sunrise + fairy chimney rock cones + 22 colorful rising hot air balloons!
  const sky = el("linearGradient", { id: "lm_cap", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, defs);
  el("stop", { offset: "0%", "stop-color": "#1e3a8a" }, sky);
  el("stop", { offset: "48%", "stop-color": "#9333ea" }, sky);
  el("stop", { offset: "85%", "stop-color": "#fb923c" }, sky);
  el("stop", { offset: "100%", "stop-color": "#fde68a" }, sky);
  el("rect", { x: -120, y: -120, width: 1320, height: 1400, fill: "url(#lm_cap)" }, worldG);
  el("circle", { cx: 540, cy: 1040, r: 220, fill: "#fef3c7", opacity: "0.75", filter: "url(#soft_glow)" }, worldG);
  el("rect", { x: -120, y: 1060, width: 1320, height: 980, fill: "#b08968" }, worldG);
  // Distant rock pillars
  for (let i = 0; i < 12; i++) {
    const rx = 50 + i * 92, rh = 140 + (i % 4) * 55, ry = 1090;
    el("polygon", { points: `${rx-28},${ry} ${rx+28},${ry} ${rx+16},${ry-rh} ${rx-16},${ry-rh}`, fill: "#7f6a56" }, worldG);
    el("polygon", { points: `${rx-22},${ry-rh} ${rx+22},${ry-rh} ${rx},${ry-rh-26}`, fill: "#4a3728" }, worldG);
  }
  // Rising colorful hot-air balloons
  const bCols = [["#ef4444","#fde047"],["#3b82f6","#ffffff"],["#22c55e","#f8fafc"],["#a855f7","#fb923c"]];
  for (let b = 0; b < 20; b++) {
    const bx = 90 + rand() * 900, by = 680 + rand() * 680, br = 22 + (b % 4) * 14;
    const [c1, c2] = bCols[b % 4];
    const bg = el("g", {}, worldG);
    el("circle", { cx: bx, cy: by, r: br, fill: c1 }, bg);
    el("ellipse", { cx: bx, cy: by, rx: br * 0.45, ry: br, fill: c2 }, bg);
    el("rect", { x: bx - br * 0.18, y: by + br + 5, width: br * 0.36, height: br * 0.28, fill: "#451a03" }, bg);
    tl.fromTo(bg, { y: 40 }, { y: -65 - (b % 3) * 30, duration: dur, ease: "sine.inOut" }, 0);
  }
  // Foreground towering fairy chimneys framing sides
  el("polygon", { points: "-40,1880 260,1880 140,860 15,860", fill: "#6e5c4a" }, worldG);
  el("polygon", { points: "-5,865 165,865 75,770", fill: "#3e2723" }, worldG);
  el("polygon", { points: "820,1880 1120,1880 1055,890 935,890", fill: "#6e5c4a" }, worldG);
  el("polygon", { points: "915,895 1080,895 995,795", fill: "#3e2723" }, worldG);
"""
    elif lm == "fuji_sakura":
        body = """
  // Mount Fuji + crimson Torii gate + drifting sakura cherry blossoms
  const sky = el("linearGradient", { id: "lm_fj", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, defs);
  el("stop", { offset: "0%", "stop-color": "#1e3a5f" }, sky);
  el("stop", { offset: "58%", "stop-color": "#f472b6" }, sky);
  el("stop", { offset: "100%", "stop-color": "#fde68a" }, sky);
  el("rect", { x: -120, y: -120, width: 1320, height: 1450, fill: "url(#lm_fj)" }, worldG);
  el("circle", { cx: 540, cy: 840, r: 175, fill: "#ef4444", opacity: "0.88" }, worldG);
  // Mount Fuji silhouette + white snow cap
  el("polygon", { points: "40,1260 440,720 640,720 1040,1260", fill: "#1e293b" }, worldG);
  el("polygon", { points: "440,720 640,720 715,820 640,795 570,835 510,795 445,830 375,808", fill: "#f8fafc" }, worldG);
  // Lake + reflection + foreground bank
  el("rect", { x: -120, y: 1260, width: 1320, height: 760, fill: "#1e3a5f" }, worldG);
  // Crimson Torii gate on foreground shore
  const tor = el("g", {}, worldG);
  el("rect", { x: 380, y: 1120, width: 28, height: 390, fill: "#dc2626" }, tor);
  el("rect", { x: 672, y: 1120, width: 28, height: 390, fill: "#dc2626" }, tor);
  el("path", { d: "M305,1100 Q540,1135 775,1100 L760,1138 Q540,1168 320,1138 Z", fill: "#991b1b" }, tor);
  el("rect", { x: 350, y: 1205, width: 380, height: 22, fill: "#dc2626" }, tor);
  // Drifting pink sakura petals
  for (let i = 0; i < 36; i++) {
    const px = rand() * 1080, py = 320 + rand() * 1100;
    const pt = el("ellipse", { cx: px, cy: py, rx: 12, ry: 7, fill: "#fbcfe8", opacity: "0.88" }, worldG);
    tl.fromTo(pt, { x: -40, y: -30, rotation: 0 }, { x: 75, y: 95, rotation: 160, duration: dur, ease: "none" }, (i % 5) * 0.15);
  }
"""
    elif lm == "cancun_beach_pyramid":
        body = """
  // Caribbean turquoise coastline spit + Mayan stepped Chichen Itza pyramid + coconut palms
  const sky = el("linearGradient", { id: "lm_mx", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, defs);
  el("stop", { offset: "0%", "stop-color": "#1d4ed8" }, sky);
  el("stop", { offset: "100%", "stop-color": "#7dd3fc" }, sky);
  el("rect", { x: -120, y: -120, width: 1320, height: 850, fill: "url(#lm_mx)" }, worldG);
  el("rect", { x: -120, y: 720, width: 1320, height: 1320, fill: "#0284c7" }, worldG);
  // Curved turquoise reef + sandy beach peninsula
  el("path", { d: "M120,1960 Q280,1280 560,960 Q790,780 940,730 L1060,730 Q920,860 770,1120 Q620,1450 560,1960 Z", fill: "#2dd4bf" }, worldG);
  el("path", { d: "M190,1960 Q330,1310 580,995 Q790,810 925,745 L1005,745 Q875,880 735,1140 Q595,1470 510,1960 Z", fill: "#fef08a" }, worldG);
  el("path", { d: "M240,1960 Q365,1345 595,1030 Q790,840 915,760 L965,760 Q845,895 705,1155 Q575,1485 465,1960 Z", fill: "#65a30d" }, worldG);
  // Mayan stepped pyramid (Chichen Itza)
  const pyr = el("g", {}, worldG);
  for (let st = 0; st < 7; st++) {
    const w = 440 - st * 48, h = 44, x = 540 - w / 2, y = 1360 - st * h;
    el("rect", { x, y, width: w, height: h, fill: st % 2 === 0 ? "#d6cbb8" : "#c2b59b", stroke: "#78716c", "stroke-width": 2 }, pyr);
  }
  el("rect", { x: 485, y: 1005, width: 110, height: 52, fill: "#b8aa90" }, pyr);
  el("rect", { x: 520, y: 1022, width: 40, height: 35, fill: "#292524" }, pyr);
  // Center staircase
  el("polygon", { points: "495,1055 585,1055 625,1404 455,1404", fill: "#e7e0cf", stroke: "#78716c", "stroke-width": 2 }, pyr);
  // Palm trees & tourists
  [260, 320, 740, 810].forEach(px => {
    el("path", { d: `M${px},1560 Q${px+12},1440 ${px},1350`, fill: "none", stroke: "#78350f", "stroke-width": 16 }, worldG);
    [-40,-18,18,40].forEach(ang => el("ellipse", { cx: px+ang, cy: 1345, rx: 42, ry: 12, transform: `rotate(${ang*0.7} ${px} 1345)`, fill: "#16a34a" }, worldG));
  });
  tl.fromTo(pyr, { y: 20, scale: 0.96, svgOrigin: "540 1350" }, { y: 0, scale: 1.03, duration: dur, ease: "sine.inOut" }, 0);
"""
    elif lm == "colosseum_rome":
        body = """
  // Roman Colosseum curved arches at golden hour
  const sky = el("linearGradient", { id: "lm_rm", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, defs);
  el("stop", { offset: "0%", "stop-color": "#1e3a8a" }, sky);
  el("stop", { offset: "65%", "stop-color": "#f59e0b" }, sky);
  el("stop", { offset: "100%", "stop-color": "#fef3c7" }, sky);
  el("rect", { x: -120, y: -120, width: 1320, height: 1500, fill: "url(#lm_rm)" }, worldG);
  el("rect", { x: -120, y: 1340, width: 1320, height: 700, fill: "#365314" }, worldG);
  const col = el("g", {}, worldG);
  el("path", { d: "M160,1360 L160,840 Q320,760 540,780 L540,870 Q760,880 920,960 L920,1360 Z", fill: "#d6b88d", stroke: "#785a38", "stroke-width": 4 }, col);
  // 3 tiers of glowing Roman arches
  for (let row = 0; row < 3; row++) {
    const ry = 885 + row * 145;
    for (let c = 0; c < 9; c++) {
      const cx = 205 + c * 82;
      if (row === 0 && c > 4) continue;
      el("path", { d: `M${cx},${ry+110} L${cx},${ry+42} A26,26 0 0,1 ${cx+52},${ry+42} L${cx+52},${ry+110} Z`, fill: "#451a03", opacity: "0.78" }, col);
    }
  }
  tl.fromTo(col, { scale: 0.96, svgOrigin: "540 1320" }, { scale: 1.03, duration: dur, ease: "sine.inOut" }, 0);
"""
    elif lm == "great_wall_china":
        body = """
  // Great Wall of China winding across misty mountain ridges
  const sky = el("linearGradient", { id: "lm_gw", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, defs);
  el("stop", { offset: "0%", "stop-color": "#0f172a" }, sky);
  el("stop", { offset: "60%", "stop-color": "#b45309" }, sky);
  el("stop", { offset: "100%", "stop-color": "#fde68a" }, sky);
  el("rect", { x: -120, y: -120, width: 1320, height: 2160, fill: "url(#lm_gw)" }, worldG);
  el("circle", { cx: 760, cy: 620, r: 165, fill: "#fef3c7", opacity: "0.75", filter: "url(#soft_glow)" }, worldG);
  el("path", { d: "M-80,1260 L260,820 L620,1080 L940,780 L1180,1180 L1180,2020 L-80,2020 Z", fill: "#1e3a2f" }, worldG);
  el("path", { d: "M-80,1480 Q320,1080 620,1260 T1180,1160 L1180,2020 L-80,2020 Z", fill: "#14532d" }, worldG);
  // Winding stone Great Wall with watchtowers
  const wallD = "M-40,1420 Q240,1260 440,1120 Q620,990 790,940 Q940,895 1120,860";
  el("path", { d: wallD, fill: "none", stroke: "#57534e", "stroke-width": 52, "stroke-linecap": "round" }, worldG);
  el("path", { d: wallD, fill: "none", stroke: "#d6d3d1", "stroke-width": 26, "stroke-dasharray": "18 10" }, worldG);
  [[240,1260],[570,1030],[920,900]].forEach(([wx, wy]) => {
    el("rect", { x: wx-42, y: wy-75, width: 84, height: 85, fill: "#a8a29e", stroke: "#44403c", "stroke-width": 4 }, worldG);
    el("polygon", { points: `${wx-52},${wy-75} ${wx+52},${wy-75} ${wx},${wy-108}`, fill: "#57534e" }, worldG);
  });
"""
    elif lm == "statue_liberty_ny":
        body = """
  // NY Manhattan twilight skyline + Statue of Liberty holding glowing torch
  const sky = el("linearGradient", { id: "lm_ny", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, defs);
  el("stop", { offset: "0%", "stop-color": "#09152e" }, sky);
  el("stop", { offset: "65%", "stop-color": "#1d4ed8" }, sky);
  el("stop", { offset: "100%", "stop-color": "#7dd3fc" }, sky);
  el("rect", { x: -120, y: -120, width: 1320, height: 1520, fill: "url(#lm_ny)" }, worldG);
  el("rect", { x: -120, y: 1360, width: 1320, height: 680, fill: "#0f2c59" }, worldG);
  [[60,960,110,410],[185,840,95,530],[295,1020,120,350],[720,900,115,470],[855,780,105,590],[975,980,100,390]].forEach(([x,y,w,h]) => {
    el("rect", { x, y, width: w, height: h, fill: "#1e293b" }, worldG);
  });
  // Statue of Liberty center
  el("polygon", { points: "440,1420 640,1420 605,1180 475,1180", fill: "#64748b" }, worldG);
  el("path", { d: "M485,1180 L595,1180 L570,830 L510,830 Z", fill: "#2dd4bf" }, worldG);
  el("circle", { cx: 540, cy: 790, r: 34, fill: "#2dd4bf" }, worldG);
  // Upraised torch arm + glowing flame
  el("line", { x1: 565, y1: 860, x2: 635, y2: 675, stroke: "#2dd4bf", "stroke-width": 26, "stroke-linecap": "round" }, worldG);
  el("circle", { cx: 640, cy: 645, r: 42, fill: "#fde047", opacity: "0.85", filter: "url(#soft_glow)" }, worldG);
  el("polygon", { points: "624,660 656,660 640,605", fill: "#fbbf24" }, worldG);
"""
    elif lm == "tuvalu_atoll":
        body = """
  // Tiny Tuvalu coral atoll ring in vast deep Pacific Ocean
  el("rect", { x: -120, y: -120, width: 1320, height: 2160, fill: "#0c4a6e" }, worldG);
  el("path", { d: "M240,980 C240,740 840,740 840,980 C840,1240 240,1240 240,980 Z", fill: "#0284c7", stroke: "#38bdf8", "stroke-width": 28 }, worldG);
  el("path", { d: "M250,940 C310,770 760,770 820,940", fill: "none", stroke: "#fef08a", "stroke-width": 22, "stroke-linecap": "round" }, worldG);
  el("path", { d: "M270,940 C330,785 740,785 800,940", fill: "none", stroke: "#22c55e", "stroke-width": 12, "stroke-linecap": "round" }, worldG);
  const pulse = el("circle", { cx: 540, cy: 960, r: 160, fill: "none", stroke: "#fde047", "stroke-width": 6, opacity: "0.85" }, worldG);
  tl.fromTo(pulse, { scale: 0.7, opacity: 0.9, svgOrigin: "540 960" }, { scale: 1.85, opacity: 0, duration: 2.0, repeat: 2 }, 0);
"""
    else:
        # sagrada_mediterranean, taj_mahal_india, christ_rio, or custom_landmark
        body = """
  const sky = el("linearGradient", { id: "lm_gen", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, defs);
  el("stop", { offset: "0%", "stop-color": "#0f294a" }, sky);
  el("stop", { offset: "65%", "stop-color": "#2563eb" }, sky);
  el("stop", { offset: "100%", "stop-color": "#93c5fd" }, sky);
  el("rect", { x: -120, y: -120, width: 1320, height: 1450, fill: "url(#lm_gen)" }, worldG);
  el("rect", { x: -120, y: 1290, width: 1320, height: 750, fill: "#0369a1" }, worldG);
  el("circle", { cx: 540, cy: 980, r: 240, fill: "#fde047", opacity: "0.28", filter: "url(#soft_glow)" }, worldG);
"""
        if lm == "sagrada_mediterranean":
            body += """
  // Sagrada Familia towers & sunny Mediterranean coast
  el("rect", { x: 350, y: 1080, width: 380, height: 260, fill: "#e7d4ba" }, worldG);
  [[385,680],[465,580],[540,510],[615,580],[695,680]].forEach(([tx,ty]) => {
    el("polygon", { points: `${tx-26},1100 ${tx+26},1100 ${tx+10},${ty} ${tx-10},${ty}`, fill: "#d6b88d", stroke: "#92400e", "stroke-width": 2 }, worldG);
    el("circle", { cx: tx, cy: ty-14, r: 14, fill: "#fde047" }, worldG);
  });
"""
        elif lm == "taj_mahal_india":
            body += """
  el("rect", { x: 310, y: 1060, width: 460, height: 240, fill: "#f8fafc" }, worldG);
  el("path", { d: "M420,1060 C420,860 660,860 660,1060 Z", fill: "#ffffff" }, worldG);
  el("rect", { x: 534, y: 805, width: 12, height: 75, fill: "#fde047" }, worldG);
  [255, 825].forEach(mx => el("rect", { x: mx-16, y: 890, width: 32, height: 410, fill: "#e2e8f0" }, worldG));
"""
        elif lm == "christ_rio":
            body += """
  el("polygon", { points: "120,1450 540,940 960,1450", fill: "#14532d" }, worldG);
  el("rect", { x: 518, y: 690, width: 44, height: 260, fill: "#f8fafc" }, worldG);
  el("rect", { x: 405, y: 745, width: 270, height: 34, fill: "#f8fafc" }, worldG);
  el("circle", { cx: 540, cy: 675, r: 24, fill: "#f8fafc" }, worldG);
"""

    custom_inject = ""
    if custom_svg:
        custom_inject = f"""
  const customWrap = el("g", {{ id: "{sid}-lm-custom" }}, worldG);
  try {{
    const tmp = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    tmp.setAttribute("viewBox", "0 0 1080 1920");
    tmp.innerHTML = {json.dumps(custom_svg)};
    while (tmp.firstChild) customWrap.appendChild(tmp.firstChild);
  }} catch (e) {{}}
"""

    flag_badge = ""
    if iso:
        flag_badge = f"""
  const fCrest = el("g", {{ id: "{sid}-fcrest" }}, worldG);
  el("rect", {{ x: 465, y: 1560, width: 150, height: 102, rx: 14, fill: "#0f172a", stroke: "#ffffff", "stroke-width": 4 }}, fCrest);
  el("image", {{ href: "assets/flags/{iso}.svg", x: 470, y: 1565, width: 140, height: 92 }}, fCrest);
"""

    return f"""
  const rand = mulberry32({seed});
  const defs = svg.querySelector("defs");
{body}
{custom_inject}
{flag_badge}
  tl.fromTo(worldG, {{ scale: 1.0, y: 0, svgOrigin: "540 960" }}, {{ scale: 1.05, y: -12, duration: dur, ease: "sine.inOut" }}, 0);
"""


def build_world_atlas_scene_js(sc: dict, sid: str, is_first: bool, accent: str) -> str:
    """Dispatches `atlas_globe_arcs`, `atlas_country_focus`, `atlas_bars_3d`, or `atlas_landmark_scene`."""
    comp = str(sc.get("component") or "").strip()
    if comp in ("atlas_globe_arcs", "atlas_country_focus"):
        return _build_globe_js(sc, sid, is_first)
    if comp == "atlas_bars_3d":
        return _build_bars_3d_js(sc, sid)
    return _build_landmark_scene_js(sc, sid, accent)
