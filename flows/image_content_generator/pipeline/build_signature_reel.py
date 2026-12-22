"""Reusable local 60fps EnigmaIQ Signature Reel builder (any episode spec + JS scenes).

Follows the 7-step blueprint documented in docs/ENIGMAIQ_SIGNATURE_STYLE.md:
- Step 1-2: Load JSON episode spec (`id`, `title`, `description`, `first_comment`, `scenes`).
- Step 3: Neural Edge-TTS audio + word timings with SHA-256 disk cache.
- Step 4: Modular HyperFrames HTML5/Canvas2D project with local GSAP & shared signature_art.js.
- Step 5: Automated `hyperframes check --json` + optional `snapshot`.
- Step 6: Hardware-accelerated 60fps MP4 render + ffprobe stream validation.
- Step 7: Optional immediate or scheduled Facebook Reels publish + auto first-comment.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parents[3]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from tools.common.messenger import Messenger
from tools.social_media.facebook import FacebookTool
from flows.image_content_generator.hyperframes_components.signature_art_lib import SIGNATURE_ART_LIB_JS
from flows.image_content_generator.pipeline.hyperframes_explainer_engine import (
    FONTS_DIR,
    HISTORY_FILE,
    SFX_SWOOSH,
    _resolve_hyperframes_cmd,
    synthesize_explainer_audio,
)

LOCAL_THREE_PATH = (
    BASE_DIR
    / "flows"
    / "image_content_generator"
    / "hyperframes_components"
    / "lib"
    / "three.min.js"
)

LOCAL_GSAP_CANDIDATE = (
    Path.home()
    / "AppData"
    / "Roaming"
    / "npm"
    / "node_modules"
    / "hyperframes"
    / "dist"
    / "vendor"
    / "npm"
    / "gsap@3.14.2"
    / "dist"
    / "gsap.min.js"
)


def generate_pop_wav(out_path: Path, sample_rate: int = 48000) -> None:
    dur_s = 0.14
    n_samples = int(sample_rate * dur_s)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        phase = 0.0
        for i in range(n_samples):
            t = i / sample_rate
            freq = 640.0 * math.exp(-t * 16.0) + 140.0
            phase += 2.0 * math.pi * freq / sample_rate
            env = math.exp(-t * 28.0) * (1.0 - math.exp(-t * 320.0))
            val = max(-1.0, min(1.0, math.sin(phase) * env * 0.72))
            frames.extend(struct.pack("<h", int(val * 32767)))
        wf.writeframes(bytes(frames))


def build_signature_captions_html(
    scene_durs: list[float], word_events: list[dict], total_dur: float
) -> str:
    total_r = round(total_dur, 3)
    cursor = 0.0
    scene_windows: list[tuple[float, float]] = []
    for d in scene_durs:
        scene_windows.append((round(cursor, 3), round(cursor + d, 3)))
        cursor += d

    def _scene_of(t_sec: float) -> int:
        for si, (_, s1) in enumerate(scene_windows):
            if t_sec < s1 - 0.02:
                return si
        return len(scene_windows) - 1

    groups = []
    cur = []
    for idx, w in enumerate(word_events):
        cur.append(w)
        is_last = idx == len(word_events) - 1
        cur_sc = _scene_of(w["start"])
        next_sc = _scene_of(word_events[idx + 1]["start"]) if not is_last else -1
        next_gap = (word_events[idx + 1]["start"] - w["end"]) if not is_last else 9.9
        char_len = sum(len(x["word"]) + 1 for x in cur)
        if len(cur) >= 4 or char_len >= 22 or next_gap >= 0.24 or next_sc != cur_sc or is_last:
            sc_start, sc_end = scene_windows[cur_sc]
            g_start = max(0.08 if idx < 4 else sc_start + 0.02, cur[0]["start"] - 0.03)
            g_end = cur[-1]["end"] + (0.18 if is_last else min(0.16, max(0.04, next_gap * 0.55)))
            if not is_last:
                g_end = min(g_end, word_events[idx + 1]["start"] - 0.025)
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
            spans.append(f'<span id="{wid}" class="cw">{w["word"]}</span>')
            w_starts.append(round(max(g["start"], w["start"]), 3))
        cap_divs.append(
            f'    <div id="{gid}" class="clip cap-group" data-layout-allow-occlusion data-layout-allow-safe-zone '
            f'data-start="{g["start"]}" data-duration="{round(g["end"] - g["start"], 3)}">'
            f'<div id="{gid}-in" class="cap-inner">{" ".join(spans)}</div></div>'
        )
        cap_meta.append([gid, g["start"], g["end"], w_starts])

    return f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; font-family: 'Montserrat', sans-serif; }}
    .cap-group {{ position: absolute; left: 80px; width: 920px; top: 250px; display: flex; justify-content: center; text-align: center; overflow: visible; }}
    .cap-inner {{ display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 12px 24px; font-size: 60px; font-weight: 900; line-height: 1.22; color: rgba(226,232,240,0.68); -webkit-text-stroke: 2.8px rgba(2,6,23,0.96); paint-order: stroke fill; text-shadow: 0 5px 18px rgba(0,0,0,0.95), 0 2px 6px rgba(0,0,0,0.95); }}
    .cw {{ display: inline-block; padding: 1px 5px; transform-origin: center center; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{chr(10).join(cap_divs)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    const CAP_META = {json.dumps(cap_meta)};
    for (const [gid, s, e, ws] of CAP_META) {{
      tl.fromTo("#" + gid + "-in", {{ opacity: 0, y: 12, scale: 0.94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.10, ease: "power3.out" }}, s);
      ws.forEach((wt, wi) => {{
        tl.fromTo("#" + gid + "-w" + wi, {{ color: "rgba(226,232,240,0.68)", scale: 1.0 }}, {{ color: "#EA8DF0", scale: 1.07, duration: 0.06, ease: "back.out(2)" }}, wt);
        tl.to("#" + gid + "-w" + wi, {{ color: "#FFFFFF", scale: 1.0, duration: 0.09, ease: "power2.out" }}, wt + 0.11);
      }});
      tl.to("#" + gid + "-in", {{ opacity: 0, duration: 0.07, ease: "power2.in" }}, Math.max(s + 0.05, e - 0.07));
      tl.set("#" + gid + "-in", {{ opacity: 0, visibility: "hidden" }}, e);
    }}
    window.__timelines["captions"] = tl;
    tl.seek(0);
  </script>
</template>
"""


def build_signature_project(
    spec: dict,
    scene_js_map: dict[str, str],
    proj_dir: Path,
    fps: int = 60,
    extra_shared_js: str = "",
) -> tuple[Path, list[float], float]:
    """Builds a complete editable HyperFrames 60fps Signature Reel project."""
    slug = spec.get("id", "signature_reel").lower()
    work_dir = BASE_DIR / "scratch" / f"{slug}_audio"
    work_dir.mkdir(parents=True, exist_ok=True)
    cached_wav = work_dir / "voice_master.wav"
    cached_meta = work_dir / "voice_cache.json"
    rate_val = spec.get("voice_rate", "+18%")
    pad_val = float(spec.get("inter_pad", 0.04))
    sig = hashlib.sha256(
        json.dumps({"n": [s["narration"] for s in spec["scenes"]], "r": rate_val, "p": pad_val}, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

    use_cache = False
    if cached_wav.exists() and cached_meta.exists():
        try:
            cm = json.loads(cached_meta.read_text(encoding="utf-8"))
            if cm.get("sig") == sig and cm.get("scene_durs") and cm.get("word_events"):
                scene_durs = cm["scene_durs"]
                total_dur = float(cm["total_dur"])
                word_events = cm["word_events"]
                use_cache = True
        except Exception:
            use_cache = False

    if not use_cache:
        scene_durs, total_dur, word_events = synthesize_explainer_audio(
            spec["scenes"], work_dir, cached_wav, rate=rate_val, pitch="-2Hz", inter_pad=pad_val
        )
        cached_meta.write_text(
            json.dumps({"sig": sig, "scene_durs": scene_durs, "total_dur": total_dur, "word_events": word_events}),
            encoding="utf-8",
        )

    if proj_dir.exists():
        shutil.rmtree(proj_dir, ignore_errors=True)
    comp_dir = proj_dir / "compositions"
    audio_dir = proj_dir / "assets" / "audio"
    sfx_dir = proj_dir / "assets" / "sfx"
    fonts_dir = proj_dir / "assets" / "fonts"
    js_dir = proj_dir / "assets" / "js"
    for d in (comp_dir, audio_dir, sfx_dir, fonts_dir, js_dir):
        d.mkdir(parents=True, exist_ok=True)

    shutil.copy2(cached_wav, audio_dir / "voice.wav")
    total_r = round(total_dur, 3)

    (js_dir / "signature_art.js").write_text(
        SIGNATURE_ART_LIB_JS.lstrip() + ("\n" + extra_shared_js.lstrip() if extra_shared_js else ""),
        encoding="utf-8",
    )
    for fname in ("Montserrat-Bold.ttf", "Montserrat-Medium.ttf"):
        src = FONTS_DIR / fname
        if src.exists():
            shutil.copy2(src, fonts_dir / fname)

    if LOCAL_GSAP_CANDIDATE.exists():
        shutil.copy2(LOCAL_GSAP_CANDIDATE, js_dir / "gsap.min.js")
        gsap_tag = '<script src="assets/js/gsap.min.js"></script>'
    else:
        gsap_tag = '<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>'

    three_tag = ""
    if LOCAL_THREE_PATH.exists():
        shutil.copy2(LOCAL_THREE_PATH, js_dir / "three.min.js")
        three_tag = '\n    <script src="assets/js/three.min.js"></script>'

    if SFX_SWOOSH.exists():
        shutil.copy2(SFX_SWOOSH, sfx_dir / "swoosh.mp3")
    generate_pop_wav(sfx_dir / "pop.wav")

    (comp_dir / "progress.html").write_text(f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; }}
    #progress-wrap {{ position: absolute; left: 0; top: 0; width: 1080px; height: 8px; background: rgba(255,255,255,0.14); overflow: hidden; }}
    #progress-bar {{ width: 1080px; height: 8px; background: linear-gradient(90deg, #38bdf8, #a855f7, #f43f5e); transform-origin: left center; }}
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
""", encoding="utf-8")

    (comp_dir / "captions.html").write_text(
        build_signature_captions_html(scene_durs, word_events, total_dur),
        encoding="utf-8",
    )

    hosts_html = []
    sfx_html = []
    cursor = 0.0
    sfx_count = 0
    for idx, (sc, dur) in enumerate(zip(spec["scenes"], scene_durs)):
        sid = sc.get("id") or f"sc{idx+1:02d}"
        t_start = round(cursor, 3)
        dur_r = round(dur, 3)
        scene_body_js = scene_js_map.get(sid, "function drawFrame(t) { drawAtelierBackdrop(ctx, '#070b14', '#111d35', '#070b14', '56, 189, 248', t, 1); drawTopScrim(ctx); }")

        (comp_dir / f"{sid}.html").write_text(f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; background: #070b14; }}
    #{sid}-cv {{ position: absolute; inset: 0; width: 1080px; height: 1920px; display: block; }}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="1080" data-height="1920">
    <canvas id="{sid}-cv" width="1080" height="1920" data-layout-allow-overflow></canvas>
  </div>
  <script>
    const dur = {dur_r};
    const cv = document.getElementById("{sid}-cv");
    const ctx = cv.getContext("2d");
    const state = {{ t: 0 }};
{scene_body_js}
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo(state, {{ t: 0 }}, {{ t: dur, duration: dur, ease: "none", onUpdate: () => drawFrame(state.t) }}, 0);
    drawFrame(0);
    window.__timelines["{sid}"] = tl;
    tl.seek(0);
  </script>
</template>
""", encoding="utf-8")

        hosts_html.append(
            f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" '
            f'data-start="{t_start}" data-duration="{dur_r}" data-track-index="0" data-track-kind="graphics" '
            f'data-width="1080" data-height="1920" style="z-index: 10;"></div>'
        )
        sfx_kind = sc.get("sfx")
        if sfx_kind == "pop":
            sfx_count += 1
            ts = round(t_start + dur_r * float(sc.get("sfx_ratio", 0.25)), 3)
            sfx_html.append(
                f'      <audio id="sfx-{sfx_count}" src="assets/sfx/pop.wav" class="clip" data-start="{ts}" '
                f'data-duration="0.14" data-volume="0.24" data-track-index="4"></audio>'
            )
        elif sfx_kind == "swoosh" and (sfx_dir / "swoosh.mp3").exists():
            sfx_count += 1
            ts = round(t_start + dur_r * float(sc.get("sfx_ratio", 0.05)), 3)
            sfx_html.append(
                f'      <audio id="sfx-{sfx_count}" src="assets/sfx/swoosh.mp3" class="clip" data-start="{ts}" '
                f'data-duration="0.45" data-volume="0.18" data-track-index="4"></audio>'
            )
        cursor += dur

    (proj_dir / "index.html").write_text(f"""<!doctype html>
<html lang="es">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    {gsap_tag}{three_tag}
    <script src="assets/js/signature_art.js"></script>
    <style>
      @font-face {{ font-family: 'Montserrat'; src: url('assets/fonts/Montserrat-Bold.ttf') format('truetype'); font-weight: 700 900; font-style: normal; }}
      @font-face {{ font-family: 'Montserrat'; src: url('assets/fonts/Montserrat-Medium.ttf') format('truetype'); font-weight: 400 600; font-style: normal; }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #070b14; font-family: 'Montserrat', sans-serif; }}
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
""", encoding="utf-8")

    return proj_dir, scene_durs, total_dur


def render_and_publish(
    proj_dir: Path,
    spec: dict,
    out_mp4: Path,
    fps: int = 60,
    quality: str = "looks",
    upload: bool = False,
    schedule_ts: Optional[int] = None,
) -> Path:
    hf_cmd = _resolve_hyperframes_cmd()
    chk = subprocess.run([*hf_cmd, "check", "--json"], cwd=str(proj_dir), capture_output=True, text=True)
    if chk.returncode != 0:
        raise RuntimeError(f"hyperframes check failed:\n{chk.stdout}\n{chk.stderr}")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [*hf_cmd, "render", "--fps", str(fps), "--quality", quality, "--low-memory-mode", "-o", str(out_mp4)],
        cwd=str(proj_dir),
        check=True,
    )

    if upload and out_mp4.exists():
        fb = FacebookTool(
            page_id=os.getenv("FACEBOOK_PAGE_ID", "").strip(),
            access_token=os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "").strip(),
        )
        vid_id = fb.upload_reel(
            file_path=out_mp4,
            title=spec["title"],
            description=(spec.get("description") or spec.get("caption") or "").strip(),
            scheduled_publish_time=schedule_ts,
        )
        first_cmt = (spec.get("first_comment") or "").strip()
        if first_cmt and not schedule_ts:
            try:
                fb.add_comment(vid_id, first_cmt)
            except Exception as ce:
                Messenger.warning(f"⚠️ Auto-comment failed: {ce}")
        today = datetime.date.today().isoformat()
        with open(HISTORY_FILE, "a", encoding="utf-8") as hf:
            hf.write(f"{today},video,{spec['title'].replace(',', ' - ')}\n")
    return out_mp4


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Build/render an EnigmaIQ Signature Reel from a JSON spec + scene JS folder")
    p.add_argument("--spec", required=True, help="Path to episode JSON spec")
    p.add_argument("--scenes-dir", required=True, help="Folder containing <scene_id>.js files")
    p.add_argument("--proj-dir", default="", help="Output HyperFrames project dir")
    p.add_argument("--out", default="", help="Output MP4 path")
    p.add_argument("--fps", type=int, default=60)
    p.add_argument("--quality", default="looks")
    p.add_argument("--build-only", action="store_true")
    p.add_argument("--upload", action="store_true")
    p.add_argument("--schedule", default="", help="Local publish time YYYY-MM-DD HH:MM (converted to Unix timestamp)")
    args = p.parse_args()

    spec_data = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    sdir = Path(args.scenes_dir)
    js_map = {f.stem: f.read_text(encoding="utf-8") for f in sdir.glob("*.js")}
    pdir = Path(args.proj_dir) if args.proj_dir else (BASE_DIR / "flows" / "image_content_generator" / "local_projects" / spec_data["id"].lower())
    proj, durs, tdur = build_signature_project(spec_data, js_map, pdir, fps=args.fps)
    Messenger.success(f"Built {proj} ({len(durs)} scenes, {tdur:.2f}s)")
    if not args.build_only:
        sched_unix = None
        if args.schedule:
            sched_unix = int(datetime.datetime.strptime(args.schedule, "%Y-%m-%d %H:%M").timestamp())
        out_path = Path(args.out) if args.out else Path(rf"C:\Users\Vanes\Downloads\Videos_Explainer_HyperFrames\{spec_data['id']}.mp4")
        render_and_publish(proj, spec_data, out_path, fps=args.fps, quality=args.quality, upload=args.upload, schedule_ts=sched_unix)
