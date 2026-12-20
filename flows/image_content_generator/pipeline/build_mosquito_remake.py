"""Builds, verifies, and renders the local 60fps high-detail Mosquito Magnet remake via HyperFrames."""

from __future__ import annotations

import argparse
import json
import math
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from tools.common.messenger import Messenger
from flows.image_content_generator.hyperframes_components.mosquito_remake_scenes import (
    MOSQUITO_EPISODE_SPEC,
    SHARED_CANVAS_LIB_JS,
    build_mosquito_scene_js,
)
from flows.image_content_generator.pipeline.hyperframes_explainer_engine import (
    FONTS_DIR,
    SFX_SWOOSH,
    _resolve_hyperframes_cmd,
    synthesize_explainer_audio,
)

PROJ_DIR = BASE_DIR / "flows" / "image_content_generator" / "local_projects" / "mosquito_magnet"
OUT_MP4_DEFAULT = Path(r"C:\Users\Vanes\Downloads\Videos_Explainer_HyperFrames\Mosquito_Magnet_60fps.mp4")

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


def _generate_pop_wav(out_path: Path, sample_rate: int = 48000) -> None:
    """Generates a subtle, crisp UI reveal pop/thump WAV locally (zero external deps)."""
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


def _build_clean_captions_html(
    scenes: list[dict], scene_durs: list[float], word_events: list[dict], total_dur: float
) -> str:
    """Clean editorial upper-zone progressive word captions matching 1DRXeP5Bbc style."""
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
            f'    <div id="{gid}" class="clip cap-group" data-layout-allow-occlusion data-layout-allow-safe-zone data-start="{g["start"]}" data-duration="{round(g["end"] - g["start"], 3)}">'
            f'<div id="{gid}-in" class="cap-inner">{" ".join(spans)}</div></div>'
        )
        cap_meta.append([gid, g["start"], g["end"], w_starts])

    return f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; font-family: 'Montserrat', sans-serif; }}
    .cap-group {{ position: absolute; left: 95px; width: 890px; top: 265px; display: flex; justify-content: center; text-align: center; overflow: visible; }}
    .cap-inner {{ display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 10px 15px; font-size: 56px; font-weight: 900; line-height: 1.24; color: rgba(203,213,225,0.68); -webkit-text-stroke: 2.2px rgba(2,6,23,0.90); paint-order: stroke fill; text-shadow: 0 4px 16px rgba(0,0,0,0.92), 0 1px 4px rgba(0,0,0,0.95); }}
    .cw {{ display: inline-block; padding: 1px 3px; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{chr(10).join(cap_divs)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    const CAP_META = {json.dumps(cap_meta)};
    for (const [gid, s, e, ws] of CAP_META) {{
      tl.fromTo("#" + gid + "-in", {{ opacity: 0, y: 10, scale: 0.96 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.11, ease: "power2.out" }}, s);
      ws.forEach((wt, wi) => tl.fromTo("#" + gid + "-w" + wi, {{ color: "rgba(203,213,225,0.68)" }}, {{ color: "#ffffff", duration: 0.05, ease: "none" }}, wt));
      tl.to("#" + gid + "-in", {{ opacity: 0, duration: 0.08, ease: "power2.in" }}, Math.max(s + 0.05, e - 0.08));
      tl.set("#" + gid + "-in", {{ opacity: 0, visibility: "hidden" }}, e);
    }}
    window.__timelines["captions"] = tl;
    tl.seek(0);
  </script>
</template>
"""


def build_project(fps: int = 60) -> Path:
    import hashlib

    work_dir = BASE_DIR / "scratch" / "mosquito_remake_audio"
    work_dir.mkdir(parents=True, exist_ok=True)
    cached_wav = work_dir / "voice_master.wav"
    cached_meta = work_dir / "voice_cache.json"
    script_sig = hashlib.sha256(
        json.dumps([s["narration"] for s in MOSQUITO_EPISODE_SPEC["scenes"]], ensure_ascii=False).encode("utf-8")
    ).hexdigest()

    use_cache = False
    if cached_wav.exists() and cached_meta.exists():
        try:
            cm = json.loads(cached_meta.read_text(encoding="utf-8"))
            if cm.get("sig") == script_sig and cm.get("scene_durs") and cm.get("word_events"):
                scene_durs = cm["scene_durs"]
                total_dur = float(cm["total_dur"])
                word_events = cm["word_events"]
                use_cache = True
        except Exception:
            use_cache = False

    if not use_cache:
        Messenger.info("🎙️ Sintetizando locución neural con timestamps palabra por palabra...")
        scene_durs, total_dur, word_events = synthesize_explainer_audio(
            MOSQUITO_EPISODE_SPEC["scenes"], work_dir, cached_wav
        )
        cached_meta.write_text(
            json.dumps({"sig": script_sig, "scene_durs": scene_durs, "total_dur": total_dur, "word_events": word_events}),
            encoding="utf-8",
        )

    if PROJ_DIR.exists():
        shutil.rmtree(PROJ_DIR, ignore_errors=True)
    comp_dir = PROJ_DIR / "compositions"
    audio_dir = PROJ_DIR / "assets" / "audio"
    sfx_dir = PROJ_DIR / "assets" / "sfx"
    fonts_dir = PROJ_DIR / "assets" / "fonts"
    js_dir = PROJ_DIR / "assets" / "js"
    for d in (comp_dir, audio_dir, sfx_dir, fonts_dir, js_dir):
        d.mkdir(parents=True, exist_ok=True)

    voice_wav = audio_dir / "voice.wav"
    shutil.copy2(cached_wav, voice_wav)
    total_r = round(total_dur, 3)
    Messenger.success(f"🎙️ Audio listo: {total_r}s ({len(scene_durs)} escenas, {len(word_events)} palabras)")

    (js_dir / "mosquito_art.js").write_text(SHARED_CANVAS_LIB_JS.lstrip(), encoding="utf-8")

    for fname in ("Montserrat-Bold.ttf", "Montserrat-Medium.ttf"):
        src = FONTS_DIR / fname
        if src.exists():
            shutil.copy2(src, fonts_dir / fname)

    if LOCAL_GSAP_CANDIDATE.exists():
        shutil.copy2(LOCAL_GSAP_CANDIDATE, js_dir / "gsap.min.js")
        gsap_tag = '<script src="assets/js/gsap.min.js"></script>'
    else:
        gsap_tag = '<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>'

    if SFX_SWOOSH.exists():
        shutil.copy2(SFX_SWOOSH, sfx_dir / "swoosh.mp3")
    _generate_pop_wav(sfx_dir / "pop.wav")

    # Progress bar composition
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
        _build_clean_captions_html(MOSQUITO_EPISODE_SPEC["scenes"], scene_durs, word_events, total_dur),
        encoding="utf-8",
    )

    hosts_html = []
    sfx_html = []
    cursor = 0.0
    sfx_count = 0
    for idx, (sc, dur) in enumerate(zip(MOSQUITO_EPISODE_SPEC["scenes"], scene_durs)):
        sid = sc["id"]
        t_start = round(cursor, 3)
        dur_r = round(dur, 3)
        scene_body_js = build_mosquito_scene_js(sid, dur_r)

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

    (PROJ_DIR / "index.html").write_text(f"""<!doctype html>
<html lang="es">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    {gsap_tag}
    <script src="assets/js/mosquito_art.js"></script>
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

    meta_out = PROJ_DIR / "scene_timings.json"
    meta_out.write_text(json.dumps({
        "total_dur": total_r,
        "scenes": [
            {"id": sc["id"], "start": round(sum(scene_durs[:i]), 2), "dur": round(d, 2)}
            for i, (sc, d) in enumerate(zip(MOSQUITO_EPISODE_SPEC["scenes"], scene_durs))
        ],
    }, indent=2), encoding="utf-8")
    return PROJ_DIR


def main() -> None:
    parser = argparse.ArgumentParser(description="Local 60fps HyperFrames remake builder")
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--quality", type=str, default="looks")
    parser.add_argument("--build-only", action="store_true", help="Only build project & run check without rendering MP4")
    parser.add_argument("--out", type=str, default=str(OUT_MP4_DEFAULT))
    args = parser.parse_args()

    proj = build_project(fps=args.fps)
    hf_cmd = _resolve_hyperframes_cmd()

    Messenger.info("🔍 Ejecutando `hyperframes check --json`...")
    chk = subprocess.run([*hf_cmd, "check", "--json"], cwd=str(proj), capture_output=True, text=True)
    print(chk.stdout)
    if chk.returncode != 0:
        print(chk.stderr)
        sys.exit(chk.returncode)

    if args.build_only:
        return

    out_mp4 = Path(args.out)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    Messenger.info(f"🎬 Renderizando video local ({args.fps} fps, quality={args.quality}) -> {out_mp4}...")
    subprocess.run(
        [*hf_cmd, "render", "--fps", str(args.fps), "--quality", args.quality, "--low-memory-mode", "-o", str(out_mp4)],
        cwd=str(proj),
        check=True,
    )
    sz = out_mp4.stat().st_size / (1024 * 1024)
    Messenger.success(f"🎉 Video local 60fps listo: {out_mp4} ({sz:.1f} MB)")


if __name__ == "__main__":
    main()
