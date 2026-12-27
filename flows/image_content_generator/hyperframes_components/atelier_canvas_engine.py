"""EnigmaIQ Atelier Canvas2D Engine — Cloud-Ready 100% Original Viral Reel Generator.

Built for zero-cost GitHub Actions & local HyperFrames rendering:
- 3 proven viral archetypes (52-66s, 7-9 scenes):
  1. `macro_anatomy`      — Macro 2.5D biological cutaway (inspired by 5.2M-view wound format)
  2. `inside_diorama`     — Architectural cross-section wildlife/nature/engineering diorama (932K-view polar bear format)
  3. `paradox_experiment` — Everyday human paradox + real cited experiment + practical hack + binary CTA
- 2-Pass Gemini Generation (Pass 1: Viral Director & Script Gate; Pass 2: Parallel Senior Canvas2D Illustrator).
- Automated Node.js sandbox syntax/runtime/visual-density validator + targeted Gemini auto-repair.
- Procedural tactile WAV SFX pack (`pop`, `slice`, `drip`, `weave`, `crunch`, `stitch`, `wind`, `dig`, `ice`) generated at runtime (0 MB repo bloat).
- Master ALL-CAPS karaoke captions (#FFFFFF + #EA8DF0 pop + thick dark stroke) in upper safe zone.
"""

from __future__ import annotations

import json
import math
import os
import random
import re
import shutil
import struct
import subprocess
import tempfile
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional

from tools.common.messenger import Messenger
from tools.common.topic_validator import TopicValidator
from flows.image_content_generator.hyperframes_components.signature_art_lib import SIGNATURE_ART_LIB_JS

BASE_DIR = Path(__file__).resolve().parents[3]
LIB_DIR = Path(__file__).resolve().parent / "lib"
FONTS_DIR = BASE_DIR / "flows" / "curiosity_image_generator" / "resources" / "fonts"
SFX_SWOOSH = BASE_DIR / "flows" / "image_content_generator" / "resources" / "sfx" / "swoosh.mp3"

ATELIER_ARCHETYPES = ("macro_anatomy", "inside_diorama", "paradox_experiment")

ATELIER_EXTRA_ART_JS = r"""
function drawAtelierBackdrop(ctx, cTop, cMid, cBot, glowRgb, t, seed) {
  const rand = mulberry32(seed || 101);
  const bg = ctx.createLinearGradient(0, 0, 0, 1920);
  bg.addColorStop(0, cTop || "#060b18");
  bg.addColorStop(0.55, cMid || "#131f3b");
  bg.addColorStop(1, cBot || "#050814");
  ctx.fillStyle = bg;
  ctx.fillRect(-350, -200, 1780, 2320);

  const gx = 540 + Math.sin(t * 0.7 + (seed || 1)) * 90;
  const gy = 1040 + Math.cos(t * 0.55 + (seed || 1)) * 70;
  const rg = ctx.createRadialGradient(gx, gy, 40, gx, gy, 680);
  rg.addColorStop(0, `rgba(${glowRgb || "56, 189, 248"}, 0.28)`);
  rg.addColorStop(0.55, `rgba(${glowRgb || "56, 189, 248"}, 0.08)`);
  rg.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = rg;
  ctx.fillRect(-350, -200, 1780, 2320);

  for (let i = 0; i < 20; i++) {
    const bx = (rand() * 1080 + t * (12 + rand() * 16) * (i % 2 === 0 ? 1 : -1) + 2160) % 1080;
    const by = 430 + ((rand() * 1450 - t * (12 + rand() * 18) + 2900) % 1450);
    const r = 4 + rand() * 10;
    const a = 0.09 + 0.14 * Math.abs(Math.sin(t * 1.4 + i));
    ctx.fillStyle = `rgba(${glowRgb || "56, 189, 248"}, ${a})`;
    ctx.beginPath();
    ctx.arc(bx, by, r, 0, Math.PI * 2);
    ctx.fill();
  }
}

function drawBokehBg(ctx, t, seed, palette) {
  const rand = mulberry32(seed || 101);
  const cols = palette || ["#7c6552", "#4d3828", "#261911"];
  const bg = ctx.createLinearGradient(0, 0, 0, 1920);
  bg.addColorStop(0, cols[0]);
  bg.addColorStop(0.48, cols[1]);
  bg.addColorStop(1, cols[2]);
  ctx.fillStyle = bg;
  ctx.fillRect(-350, -200, 1780, 2320);

  for (let i = 0; i < 16; i++) {
    const bx = rand() * 1080 + Math.sin(t * 0.4 + i) * 24;
    const by = rand() * 980 + Math.cos(t * 0.35 + i * 1.3) * 20;
    const r = 65 + rand() * 140;
    const col = i % 3 === 0 ? "245, 222, 195" : (i % 3 === 1 ? "198, 152, 112" : "140, 105, 78");
    const a = 0.14 + rand() * 0.15;
    const g = ctx.createRadialGradient(bx, by, 4, bx, by, r);
    g.addColorStop(0, `rgba(${col}, ${a})`);
    g.addColorStop(0.7, `rgba(${col}, ${a * 0.42})`);
    g.addColorStop(1, `rgba(${col}, 0)`);
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(bx, by, r, 0, Math.PI * 2); ctx.fill();
  }
}

function drawCalloutPill(ctx, cx, cy, text, accentCol, prog, arrowDir) {
  if (prog <= 0.01) return;
  const sc = easeOutBack(clamp01(prog * 2.8));
  ctx.save();
  ctx.globalAlpha = 1;
  ctx.translate(cx, cy);
  ctx.scale(sc, sc);
  ctx.font = "900 36px Montserrat, sans-serif";
  const tw = ctx.measureText(String(text || "")).width;
  const pw = Math.min(920, Math.max(220, tw + 74));
  const ph = 78;
  ctx.fillStyle = "rgba(10, 16, 28, 0.90)";
  ctx.strokeStyle = accentCol || "#38bdf8";
  ctx.lineWidth = 4;
  ctx.beginPath(); ctx.roundRect(-pw / 2, -ph / 2, pw, ph, 22); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#ffffff";
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.fillText(String(text || ""), 0, 2);

  if (arrowDir === "down") {
    ctx.strokeStyle = accentCol || "#38bdf8"; ctx.lineWidth = 6; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(0, ph / 2 + 6); ctx.lineTo(0, ph / 2 + 44); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-14, ph / 2 + 30); ctx.lineTo(0, ph / 2 + 46); ctx.lineTo(14, ph / 2 + 30); ctx.stroke();
  } else if (arrowDir === "up") {
    ctx.strokeStyle = accentCol || "#38bdf8"; ctx.lineWidth = 6; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(0, -ph / 2 - 6); ctx.lineTo(0, -ph / 2 - 44); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-14, -ph / 2 - 30); ctx.lineTo(0, -ph / 2 - 46); ctx.lineTo(14, -ph / 2 - 30); ctx.stroke();
  }
  ctx.restore();
}

const _origDrawFloatingPill = typeof drawFloatingPill === "function" ? drawFloatingPill : null;
if (_origDrawFloatingPill) {
  drawFloatingPill = function(ctx, cx, cy, text, subText, accentHex, prog) {
    if (prog <= 0.01) return;
    ctx.save();
    ctx.globalAlpha = 1;
    _origDrawFloatingPill(ctx, cx, cy, text, subText, accentHex, clamp01(prog * 2.8));
    ctx.restore();
  };
}

function drawStrengthMeter(ctx, cx, cy, targetPct, prog, accentHex) {
  if (prog <= 0.01) return;
  const sc = easeOutBack(clamp01(prog * 2.2));
  const fillU = easeOutCubic(clamp01((prog - 0.1) / 0.65));
  const pct = Math.round(fillU * targetPct);
  const w = 780, h = 74;
  ctx.save();
  ctx.translate(cx, cy); ctx.scale(sc, sc);
  ctx.font = "900 66px Montserrat, sans-serif";
  ctx.textAlign = "right"; ctx.textBaseline = "bottom";
  ctx.lineWidth = 10; ctx.strokeStyle = "rgba(8, 12, 24, 0.9)";
  ctx.strokeText(`${pct}%`, w / 2 - 4, -h / 2 - 12);
  ctx.fillStyle = "#ffffff";
  ctx.fillText(`${pct}%`, w / 2 - 4, -h / 2 - 12);
  ctx.fillStyle = "rgba(15, 23, 42, 0.92)";
  ctx.strokeStyle = accentHex || "#38bdf8"; ctx.lineWidth = 5;
  ctx.beginPath(); ctx.roundRect(-w / 2, -h / 2, w, h, 20); ctx.fill(); ctx.stroke();
  ctx.save();
  ctx.beginPath(); ctx.roundRect(-w / 2 + 6, -h / 2 + 6, w - 12, h - 12, 15); ctx.clip();
  ctx.strokeStyle = "rgba(148, 163, 184, 0.25)"; ctx.lineWidth = 8;
  for (let x = -w / 2 - 80; x < w / 2 + 80; x += 24) {
    ctx.beginPath(); ctx.moveTo(x, h / 2); ctx.lineTo(x + 65, -h / 2); ctx.stroke();
  }
  const fillW = (w - 12) * clamp01(fillU * targetPct / 100);
  const fg = ctx.createLinearGradient(-w / 2, 0, -w / 2 + fillW, 0);
  fg.addColorStop(0, accentHex || "#38bdf8"); fg.addColorStop(1, "#f08dea");
  ctx.fillStyle = fg;
  ctx.fillRect(-w / 2 + 6, -h / 2 + 6, fillW, h - 12);
  ctx.restore();
  ctx.restore();
}

function drawRBC(ctx, x, y, r, rot, tilt) {
  ctx.save();
  ctx.translate(x, y); ctx.rotate(rot || 0); ctx.scale(1, tilt || 0.72);
  const g = ctx.createRadialGradient(-r * 0.3, -r * 0.3, r * 0.1, 0, 0, r);
  g.addColorStop(0, "#f87171"); g.addColorStop(0.55, "#dc2626"); g.addColorStop(1, "#7f1d1d");
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.fill();
  const dg = ctx.createRadialGradient(0, 0, 2, 0, 0, r * 0.56);
  dg.addColorStop(0, "#5c090e"); dg.addColorStop(1, "rgba(185, 28, 28, 0)");
  ctx.fillStyle = dg; ctx.beginPath(); ctx.arc(0, 0, r * 0.56, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = "rgba(255, 228, 228, 0.72)"; ctx.lineWidth = Math.max(2, r * 0.14); ctx.lineCap = "round";
  ctx.beginPath(); ctx.arc(0, 0, r * 0.72, -2.5, -1.2); ctx.stroke();
  ctx.restore();
}

function drawWhiteBloodCell(ctx, x, y, r, t, seed) {
  ctx.save();
  ctx.translate(x, y);
  const pts = 24;
  ctx.beginPath();
  for (let i = 0; i <= pts; i++) {
    const ang = (i / pts) * Math.PI * 2;
    const wob = 1 + Math.sin(ang * 4 + t * 4.5 + (seed || 1)) * 0.09 + Math.cos(ang * 3 - t * 3 + (seed || 1)) * 0.06;
    const px = Math.cos(ang) * r * wob, py = Math.sin(ang) * r * wob;
    if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
  }
  ctx.closePath();
  const mg = ctx.createRadialGradient(-r * 0.2, -r * 0.2, r * 0.1, 0, 0, r * 1.1);
  mg.addColorStop(0, "rgba(248, 250, 252, 0.88)");
  mg.addColorStop(0.65, "rgba(191, 219, 254, 0.72)");
  mg.addColorStop(1, "rgba(147, 197, 253, 0.55)");
  ctx.fillStyle = mg; ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 4.5;
  ctx.fill(); ctx.stroke();
  for (const [lx, ly] of [[-r * 0.24, -r * 0.12], [r * 0.24, -r * 0.08], [0, r * 0.24]]) {
    const ng = ctx.createRadialGradient(lx - 5, ly - 5, 2, lx, ly, r * 0.25);
    ng.addColorStop(0, "#c084fc"); ng.addColorStop(0.6, "#7c3aed"); ng.addColorStop(1, "#4c1d95");
    ctx.fillStyle = ng; ctx.beginPath(); ctx.arc(lx, ly, r * 0.23, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();
}

function drawQuestionBurst(ctx, cx, cy, t, prog) {
  if (prog <= 0.01) return;
  const sc = easeOutBack(prog);
  ctx.save();
  ctx.translate(cx, cy); ctx.scale(sc, sc);
  for (const [x, y, r, sz, col, i] of [[-105, -55, -0.25, 62, "#38bdf8", 0], [0, -98, 0.04, 84, "#f08dea", 1], [105, -50, 0.24, 62, "#fde047", 2]]) {
    ctx.save();
    ctx.translate(x, y + Math.sin(t * 6 + i * 1.4) * 9); ctx.rotate(r);
    ctx.font = `900 ${sz}px Montserrat, sans-serif`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.lineWidth = 10; ctx.strokeStyle = "rgba(2, 6, 23, 0.9)"; ctx.strokeText("?", 0, 0);
    ctx.fillStyle = col; ctx.fillText("?", 0, 0);
    ctx.restore();
  }
  ctx.restore();
}

function drawLightbulbGlow(ctx, cx, cy, scale, prog, t) {
  if (prog <= 0.01) return;
  const sc = easeOutBack(prog);
  const pulse = 0.8 + 0.2 * Math.sin(t * 7);
  ctx.save();
  ctx.translate(cx, cy); ctx.scale(sc * (scale || 1), sc * (scale || 1));
  const rg = ctx.createRadialGradient(0, -10, 8, 0, -10, 145);
  rg.addColorStop(0, `rgba(253, 224, 71, ${0.75 * pulse})`); rg.addColorStop(1, "rgba(253, 224, 71, 0)");
  ctx.fillStyle = rg; ctx.beginPath(); ctx.arc(0, -10, 145, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = "#fef08a"; ctx.lineWidth = 6; ctx.lineCap = "round";
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    ctx.beginPath(); ctx.moveTo(Math.cos(a) * 58, -10 + Math.sin(a) * 58); ctx.lineTo(Math.cos(a) * 82, -10 + Math.sin(a) * 82); ctx.stroke();
  }
  ctx.fillStyle = "#fde047"; ctx.beginPath(); ctx.arc(0, -14, 42, 0, Math.PI * 2); ctx.fill();
  ctx.fillRect(-18, 18, 36, 20);
  ctx.fillStyle = "#94a3b8"; ctx.beginPath(); ctx.roundRect(-16, 38, 32, 22, 6); ctx.fill();
  ctx.restore();
}
"""

ATELIER_MASTER_ART_JS = SIGNATURE_ART_LIB_JS.lstrip() + "\n" + ATELIER_EXTRA_ART_JS.lstrip()

SFX_DURATIONS = {
    "pop": 0.14,
    "slice": 0.24,
    "drip": 0.18,
    "weave": 0.42,
    "crunch": 0.36,
    "stitch": 0.88,
    "wind": 1.40,
    "dig": 0.72,
    "ice": 0.55,
    "swoosh": 0.45,
}


def _write_wav(path: Path, samples: list[float], sr: int = 48000) -> None:
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for s in samples:
            v = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(v * 32767)))
        wf.writeframes(bytes(frames))


def generate_tactile_sfx_pack(sfx_dir: Path) -> None:
    """Procedurally synthesizes crisp tactile WAV SFX (0 MB bloat in Git)."""
    sfx_dir.mkdir(parents=True, exist_ok=True)
    sr = 48000
    rng = random.Random(42)

    # pop.wav
    n = int(sr * 0.14)
    samples, phase = [], 0.0
    for i in range(n):
        t = i / sr
        freq = 640.0 * math.exp(-t * 16.0) + 140.0
        phase += 2.0 * math.pi * freq / sr
        env = math.exp(-t * 28.0) * (1.0 - math.exp(-t * 320.0))
        samples.append(math.sin(phase) * env * 0.72)
    _write_wav(sfx_dir / "pop.wav", samples, sr)

    # slice.wav
    n = int(sr * 0.24)
    samples, phase = [], 0.0
    for i in range(n):
        t = i / sr
        env = math.sin(math.pi * (t / 0.24)) ** 1.3 * math.exp(-t * 8.0)
        phase += 2.0 * math.pi * max(900.0, 3600.0 - t * 9000.0) / sr
        samples.append((math.sin(phase) * 0.45 + (rng.random() * 2 - 1) * 0.35) * env * 0.7)
    _write_wav(sfx_dir / "slice.wav", samples, sr)

    # drip.wav
    n = int(sr * 0.18)
    samples, phase = [], 0.0
    for i in range(n):
        t = i / sr
        phase += 2.0 * math.pi * (280.0 + 780.0 * (1.0 - math.exp(-t * 24.0))) / sr
        env = math.exp(-t * 22.0) * (1.0 - math.exp(-t * 320.0))
        samples.append(math.sin(phase) * env * 0.8)
    _write_wav(sfx_dir / "drip.wav", samples, sr)

    # weave.wav
    n = int(sr * 0.42)
    samples = [0.0] * n
    for k in range(4):
        start = int(k * 0.095 * sr)
        for j in range(int(0.06 * sr)):
            idx = start + j
            if idx >= n:
                break
            tj = j / sr
            samples[idx] += (math.sin(2 * math.pi * (820 + k * 140) * tj) * 0.5 + (rng.random() * 2 - 1) * 0.25) * math.exp(-tj * 55.0) * 0.65
    _write_wav(sfx_dir / "weave.wav", samples, sr)

    # crunch.wav
    n = int(sr * 0.36)
    samples, prev = [], 0.0
    for i in range(n):
        t = i / sr
        raw = rng.random() * 2 - 1
        hp = raw - prev * 0.72
        prev = raw
        samples.append(hp * math.exp(-t * 6.5) * (0.5 + 0.5 * math.sin(t * 70.0)) * 0.55)
    _write_wav(sfx_dir / "crunch.wav", samples, sr)

    # stitch.wav
    n = int(sr * 0.88)
    samples = [0.0] * n
    for k in range(6):
        start = int(k * 0.13 * sr)
        for j in range(int(0.07 * sr)):
            idx = start + j
            if idx >= n:
                break
            tj = j / sr
            samples[idx] += math.sin(2 * math.pi * (540 + k * 45) * tj) * math.exp(-tj * 62.0) * (1.0 - math.exp(-tj * 400.0)) * 0.75
    _write_wav(sfx_dir / "stitch.wav", samples, sr)

    # wind.wav
    n = int(sr * 1.40)
    samples, lp1, lp2 = [], 0.0, 0.0
    for i in range(n):
        t = i / sr
        env = math.sin(math.pi * t / 1.40) ** 1.4
        raw = rng.random() * 2 - 1
        lp1 = lp1 * 0.92 + raw * 0.08
        lp2 = lp2 * 0.85 + lp1 * 0.15
        whistle = math.sin(2 * math.pi * (420 + 90 * math.sin(t * 2.5)) * t) * 0.12
        samples.append((lp2 * 2.8 + whistle) * env * 0.45)
    _write_wav(sfx_dir / "wind.wav", samples, sr)

    # dig.wav
    n = int(sr * 0.72)
    samples = [0.0] * n
    for k in range(3):
        start = int(k * 0.22 * sr)
        prev = 0.0
        for j in range(int(0.16 * sr)):
            idx = start + j
            if idx >= n:
                break
            tj = j / sr
            raw = rng.random() * 2 - 1
            hp = raw - prev * 0.65
            prev = raw
            samples[idx] += hp * math.sin(math.pi * tj / 0.16) * math.exp(-tj * 5.0) * 0.55
    _write_wav(sfx_dir / "dig.wav", samples, sr)

    # ice.wav
    n = int(sr * 0.55)
    samples = []
    for i in range(n):
        t = i / sr
        env = math.exp(-t * 5.5) * (1.0 - math.exp(-t * 180.0))
        chime = (
            math.sin(2 * math.pi * 2400 * t) * 0.35
            + math.sin(2 * math.pi * 3720 * t) * 0.25
            + (rng.random() * 2 - 1) * 0.28 * math.exp(-t * 14.0)
        )
        samples.append(chime * env * 0.55)
    _write_wav(sfx_dir / "ice.wav", samples, sr)

    if SFX_SWOOSH.exists():
        shutil.copy2(SFX_SWOOSH, sfx_dir / "swoosh.mp3")


def _clean_js_code(raw: str) -> str:
    s = (raw or "").strip()
    s = re.sub(r"^```(?:javascript|js)?\s*|\s*```$", "", s, flags=re.S).strip()
    # Prevent shadowing real audio duration `dur` inside drawFrame
    s = re.sub(r"^\s*(?:const|let|var)\s+dur\s*=\s*[^;\n]+;?\s*$", "", s, flags=re.M)
    # Determinism guardrails: auto-replace accidental Math.random() with deterministic mulberry32
    if "Math.random(" in s:
        s = "const _detRand = mulberry32(9137);\n" + s.replace("Math.random()", "_detRand()")
    return s


def validate_scene_js(js_code: str, dur: float = 6.5) -> tuple[bool, str, int]:
    """Validates generated Canvas2D scene JS in Node: syntax, runtime safety at 3 timestamps, and visual richness."""
    code = _clean_js_code(js_code)
    if "function drawFrame" not in code:
        return False, "Missing `function drawFrame(t)` declaration.", 0
    for forbidden in ("http://", "https://", "fetch(", "document.", "window.", "Date.now(", "performance.now(", "eval(", "Function("):
        if forbidden in code:
            return False, f"Forbidden token in scene JS: {forbidden}", 0

    harness = r"""
const fs = require("fs");
const art = fs.readFileSync(process.argv[2], "utf8");
const scene = fs.readFileSync(process.argv[3], "utf8");
const dur = parseFloat(process.argv[4]) || 6.5;

let drawOps = 0;
const noop = () => {};
const gradMock = { addColorStop: noop };
const ctx = new Proxy({
  createLinearGradient: () => gradMock,
  createRadialGradient: () => gradMock,
  createConicGradient: () => gradMock,
  measureText: (t) => ({ width: String(t || "").length * 22 }),
  save: noop, restore: noop, translate: noop, scale: noop, rotate: noop,
  transform: noop, setTransform: noop, resetTransform: noop,
  beginPath: noop, closePath: noop, clip: noop, setLineDash: noop,
  moveTo: noop, lineTo: noop, quadraticCurveTo: noop, bezierCurveTo: noop,
  arc: () => { drawOps++; }, ellipse: () => { drawOps++; }, rect: () => { drawOps++; },
  roundRect: () => { drawOps++; },
  fill: () => { drawOps++; }, stroke: () => { drawOps++; },
  fillRect: () => { drawOps++; }, strokeRect: () => { drawOps++; }, clearRect: noop,
  fillText: () => { drawOps++; }, strokeText: () => { drawOps++; },
}, {
  get(target, prop) {
    if (prop in target) return target[prop];
    return noop;
  },
  set(target, prop, val) {
    target[prop] = val;
    return true;
  }
});

const fn = new Function("ctx", "dur", art + "\n" + scene + "\nreturn drawFrame;");
const drawFrame = fn(ctx, dur);
if (typeof drawFrame !== "function") throw new Error("drawFrame is not a function");

let minOps = 999999;
for (const frac of [0, 0.5, 0.92]) {
  drawOps = 0;
  drawFrame(dur * frac);
  if (drawOps < minOps) minOps = drawOps;
}
console.log("OK:" + minOps);
"""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        art_f = td_p / "art.js"
        sc_f = td_p / "scene.js"
        har_f = td_p / "harness.js"
        art_f.write_text(ATELIER_MASTER_ART_JS, encoding="utf-8")
        sc_f.write_text(code, encoding="utf-8")
        har_f.write_text(harness, encoding="utf-8")
        res = subprocess.run(
            ["node", str(har_f), str(art_f), str(sc_f), str(dur)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if res.returncode != 0:
            lines = [ln.strip() for ln in (res.stderr or res.stdout or "").splitlines() if ln.strip()]
            key_lines = [ln for ln in lines if any(k in ln for k in ("Error:", "Unexpected", "is not defined", "is not a function"))]
            summary = " | ".join((key_lines or lines)[:3])[:260]
            return False, summary or "Node execution failed", 0
        out = (res.stdout or "").strip()
        m = re.search(r"OK:(\d+)", out)
        ops = int(m.group(1)) if m else 0
        if ops < 18:
            return False, f"Scene too sparse visually ({ops} draw ops; minimum 18 required for rich detail).", ops
        return True, "OK", ops


def _fallback_atelier_scene_js(scene: dict, idx: int) -> str:
    """Guaranteed rich, zero-error procedural fallback if Gemini repair ever fails."""
    pill = json.dumps((scene.get("callout_text") or scene.get("label") or "DATO CLAVE").upper()[:28], ensure_ascii=False)
    sub = json.dumps((scene.get("callout_sub") or "CIENCIA VISUAL").upper()[:32], ensure_ascii=False)
    palette_map = [
        ("#061024", "#12264a", "#050914", "56, 189, 248", "#38bdf8"),
        ("#0d0720", "#221242", "#070614", "234, 141, 240", "#f08dea"),
        ("#05171c", "#0e313b", "#040f14", "52, 211, 153", "#34d399"),
        ("#1c0a12", "#3a1426", "#0f050a", "244, 63, 94", "#f43f5e"),
    ]
    c1, c2, c3, rgb, acc = palette_map[idx % len(palette_map)]
    return f"""function drawFrame(t) {{
  const u = clamp01(t / dur);
  drawAtelierBackdrop(ctx, "{c1}", "{c2}", "{c3}", "{rgb}", t, {101 + idx * 17});
  const pulse = 0.65 + 0.35 * Math.sin(t * 4.5);
  ctx.save();
  ctx.translate(540, 1020);
  for (let r = 1; r <= 4; r++) {{
    ctx.strokeStyle = `rgba({rgb}, ${{0.42 - r * 0.08}})`;
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.arc(0, 0, 95 * r + Math.sin(t * 2 + r) * 10, 0, Math.PI * 2);
    ctx.stroke();
  }}
  const core = ctx.createRadialGradient(-30, -35, 16, 0, 0, 175);
  core.addColorStop(0, "#ffffff");
  core.addColorStop(0.45, "{acc}");
  core.addColorStop(1, "{c2}");
  ctx.fillStyle = core;
  ctx.beginPath();
  ctx.arc(0, 0, 165 * (0.94 + 0.06 * pulse), 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
  drawSoundWaveRibbon(ctx, 70, 1010, 1020, 32 * pulse, 3.2, t * 6, "{acc}", 6);
  drawFloatingPill(ctx, 540, 1575, {pill}, {sub}, "{acc}", clamp01((u - 0.12) / 0.18));
  drawTopScrim(ctx);
}}"""


def _gemini_json_call(prompt: str, api_keys: list[str], temperature: float = 0.78) -> Optional[dict]:
    models = ("gemini-3-flash-preview", "gemini-3.1-flash-lite-preview")
    try:
        from google import genai
        from google.genai import types
        has_sdk = True
    except Exception:
        has_sdk = False

    import requests

    for key in api_keys:
        for model_name in models:
            try:
                if has_sdk:
                    client = genai.Client(api_key=key)
                    resp = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            temperature=temperature,
                        ),
                    )
                    raw = (resp.text or "").strip()
                else:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={key}"
                    payload = {
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {
                            "responseMimeType": "application/json",
                            "temperature": temperature,
                        },
                    }
                    r = requests.post(url, json=payload, timeout=90)
                    r.raise_for_status()
                    cands = r.json().get("candidates") or []
                    parts = (cands[0].get("content") or {}).get("parts") or [] if cands else []
                    raw = "".join(p.get("text", "") for p in parts).strip()
                raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.S)
                return json.loads(raw)
            except Exception as e:
                safe_err = re.sub(r"key=[^&\s]+", "key=***", str(e))
                Messenger.warning(f"Atelier Gemini ({model_name}) reintento: {safe_err}")
    return None


def _build_archetype_brief(archetype: str) -> str:
    if archetype == "macro_anatomy":
        return (
            "ARQUETIPO 1 — MACRO ANATÓMICO 2.5D (referencia viral de 5.2M vistas: 'Cómo funcionan las heridas'):\n"
            "- Temas ideales: qué pasa realmente dentro de tu piel/cuerpo al tener un moretón, tronarte los nudillos, "
            "formarse una ampolla, tener fiebre, cicatrizar un hueso, un calambre muscular, picadura de abeja, "
            "piel de gallina, quemadura de sol, o cómo el estómago no se digiere a sí mismo.\n"
            "- Estética: primer plano macro orgánico con texturas cálidas (bokeh suave con `drawBokehBg`, capas de tejido, "
            "células 3D con gradientes radiales, cortes transversales anatómicos, zoom de comparación y barra de porcentaje o dato final).\n"
            "- Duración objetivo: 7 a 8 escenas (165 a 205 palabras en total -> ~52 a 62 segundos)."
        )
    if archetype == "inside_diorama":
        return (
            "ARQUETIPO 2 — DIORAMA EN CORTE TRANSVERSAL '¿QUÉ HAY POR DENTRO?' (referencia viral de 932K vistas: 'Casa de nieve de la osa polar'):\n"
            "- Temas ideales: cómo es por dentro la presa de un castor, un hormiguero subterráneo de millones de hormigas, "
            "la madriguera ventilada de un perro de la pradera, una colmena de abejas por dentro en invierno, "
            "el nido de termitas con aire acondicionado natural, un submarino abisal o una cámara magmática submarina.\n"
            "- Estética: corte arquitectónico en sección transversal (exterior dramático arriba + refugio o mecanismo cálido iluminado abajo, "
            "flechas de flujo térmico/aire, píldoras con flecha `drawCalloutPill` señalando cada cámara o cifra real, y cierre emotivo compartible).\n"
            "- Duración objetivo: 7 a 8 escenas (175 a 215 palabras en total -> ~55 a 65 segundos)."
        )
    return (
        "ARQUETIPO 3 — PARADOJA COTIDIANA + EXPERIMENTO REAL + TRUCO PRÁCTICO (estilo 'Efecto Umbral' / 'Zumbido en silencio'):\n"
        "- Temas ideales: por qué bostezar es contagioso, por qué las canciones se te quedan pegadas en bucle, "
        "por qué el tiempo parece ir más rápido al crecer, por qué una ducha fría cambia tu estado de ánimo, "
        "por qué recuerdas mejor los errores que los aciertos, o por qué te da sueño después de comer.\n"
        "- Estética: 4 actos ágiles — Acto 1 paradoja cotidiana + tachar mito (`drawRedCross`), Acto 2 experimento científico real con cifra/matriz animada, "
        "Acto 3 mecanismo cerebral/biológico macro (`drawAnatomicalBrain` / neuronas / gráficos vivos), Acto 4 truco aplicable hoy + cierre con 2 píldoras binarias para comentarios.\n"
        "- Duración objetivo: 8 escenas (175 a 215 palabras en total -> ~54 a 64 segundos)."
    )


def generate_atelier_canvas_episode(
    past_titles: list[str],
    archetype: str = "macro_anatomy",
    topic_hint: str = "",
    top_examples: Optional[list[str]] = None,
) -> Optional[dict]:
    """2-Pass Viral Director + Parallel Senior Canvas2D Illustrator with Node sandbox auto-repair."""
    api_keys = [
        k.strip()
        for k in (os.getenv("GEMINI_API_KEY", ""), os.getenv("GEMINI_API_KEY_2", ""), os.getenv("GEMINI_API_KEY_3", ""))
        if k.strip()
    ]
    if not api_keys:
        Messenger.error("❌ No hay GEMINI_API_KEY configurada para atelier_canvas.")
        return None

    clean_past = TopicValidator.clean_past_titles(past_titles)
    recent_str = "\n".join(f"- {t}" for t in clean_past[-65:]) or "- Ninguno"
    winners_str = "\n".join(f"- {t}" for t in (top_examples or [])) or "- Sin datos previos"
    arch_brief = _build_archetype_brief(archetype)
    topic_directive = (
        f"TEMA OBLIGATORIO SOLICITADO: {topic_hint}"
        if topic_hint
        else "Elige el tema NUEVO más viral y visual posible dentro de este arquetipo (100% distinto a la lista prohibida)."
    )

    # PASS 1 — Viral Director & Strict Script Gate
    p1_prompt = f"""Eres el Director Creativo de Reels Virales Educativos en español (estándar 1M+ vistas en Facebook Reels, página monetizada 100% original).

{arch_brief}

{topic_directive}

EJEMPLOS REALES QUE MEJOR FUNCIONARON EN LA PÁGINA:
{winners_str}

TEMAS PROHIBIDOS (ya publicados o demasiado parecidos — PROHIBIDO repetir):
{recent_str}

REGLAS DE ORO DEL GUIÓN:
1. Total de escenas: 7 u 8 escenas (165 a 215 palabras totales para durar entre 52 y 65 segundos).
2. Escena 1 abre en <3 segundos con paradoja, contraste térmico/visual o choque inmediato (CERO saludos, CERO "hoy vamos a ver").
3. Escribe TODOS los números en letras dentro de `narration` (ej: "ochenta por ciento", "treinta grados", "dos mil once") para locución perfecta.
4. Cada escena tiene 1 acción visual concreta y literal (`visual_brief`) + 2 eventos de sonido táctil `sfx_events` usando SOLO estos tipos:
   `pop`, `slice`, `drip`, `weave`, `crunch`, `stitch`, `wind`, `dig`, `ice`, `swoosh`.
5. La última escena cierra con una frase memorable + una pregunta directa/binaria que obligue a comentar o compartir.

Devuelve ÚNICAMENTE JSON válido:
{{
  "title": "Título viral corto (máx 68 caracteres, 1-2 emojis)",
  "description": "Gancho en 2 líneas + dato clave + pregunta para comentarios + 5 hashtags incluyendo #enigmaiq",
  "first_comment": "Pregunta corta directa para fijar en el primer comentario (1-2 emojis)",
  "visual_palette": {{
    "bg_top": "#hex",
    "bg_mid": "#hex",
    "bg_bot": "#hex",
    "accent_hex": "#hex",
    "accent_rgb": "r, g, b",
    "backdrop_mode": "atelier | bokeh"
  }},
  "scenes": [
    {{
      "id": "sc01",
      "narration": "Frase hablada natural en español neutro (18 a 30 palabras, números escritos en letras).",
      "visual_brief": "Descripción detallada de qué se dibuja y anima del segundo 0 al final de la escena (en 1080x1920, manteniendo la acción principal entre y=560 y y=1480).",
      "callout_text": "PÍLDORA CORTA EN MAYÚSCULAS (opcional, máx 24 chars, ej: 'DÍA 8', '-30 °C', '80% FUERZA')",
      "callout_sub": "SUBTÍTULO BREVE OPCIONAL (máx 28 chars o '')",
      "sfx_events": [
        {{"kind": "swoosh", "ratio": 0.06, "vol": 0.24}},
        {{"kind": "pop", "ratio": 0.55, "vol": 0.26}}
      ]
    }}
  ]
}}"""

    plan = _gemini_json_call(p1_prompt, api_keys, temperature=0.82)
    if not plan or not isinstance(plan.get("scenes"), list) or len(plan["scenes"]) < 6:
        Messenger.warning("⚠️ Pass 1 (Director Viral) no devolvió un guión válido.")
        return None

    # Normalize scene IDs and SFX events
    valid_sfx = set(SFX_DURATIONS.keys())
    for idx, sc in enumerate(plan["scenes"]):
        sc["id"] = f"sc{idx+1:02d}"
        cleaned_sfx = []
        for ev in sc.get("sfx_events") or []:
            k = str(ev.get("kind") or "pop").lower().strip()
            if k not in valid_sfx:
                k = "pop"
            cleaned_sfx.append({
                "kind": k,
                "ratio": max(0.02, min(0.92, float(ev.get("ratio", 0.25)))),
                "vol": max(0.12, min(0.38, float(ev.get("vol", 0.25)))),
            })
        if not cleaned_sfx:
            cleaned_sfx = [{"kind": "pop", "ratio": 0.35, "vol": 0.25}]
        sc["sfx_events"] = cleaned_sfx[:3]

    pal = plan.get("visual_palette") or {}
    palette_str = json.dumps(pal, ensure_ascii=False)
    Messenger.info(f"🎬 Guión Atelier aprobado ({archetype}): {plan['title']} ({len(plan['scenes'])} escenas)")

    # PASS 2 — Parallel Senior Canvas2D Illustrator (chunks of 2-3 scenes)
    helper_cheatsheet = """
FUNCIONES YA DISPONIBLES GLOBALMENTE EN `atelier_master_art.js` (NO las redeclares):
- `mulberry32(seed)` -> generador determinista `const rand = mulberry32(123); rand()`
- `clamp01(v)`, `easeOutBack(x)`, `easeOutCubic(x)`, `easeInOutCubic(x)`
- `drawTopScrim(ctx)` (siempre al final si el fondo superior es claro/complejo para contraste de subtítulos en y=260..460)
- `drawAtelierBackdrop(ctx, cTop, cMid, cBot, glowRgb, t, seed)` (fondo cinematográfico con glow + partículas)
- `drawBokehBg(ctx, t, seed, [cTop, cMid, cBot])` (fondo bokeh macro cálido o temático)
- `drawWoodFloorAndWall(ctx, wallTop, wallBot, floorY, seed, accentGlow)`
- `drawTileKitchenWall(ctx, floorY, seed)`
- `drawVectorDoorway(ctx, x, y, w, h, openRatio, innerBgCol, lightSpillCol)`
- `drawVectorCharacter(ctx, x, y, scale, {shirt1, shirt2, pantCol, facing, walkPhase, expr:'determined'|'confused'|'eureka', armPose:'walk'|'scratch'|'carry'|'phone'|'hands_ears', carryBoxCol, glowAura})`
- `drawAnatomicalBrain(ctx, cx, cy, scale, t, hippoPulse, seed)`
- `drawAnatomicalSkullProfile(ctx, cx, cy, scale, t, airAlpha, boneAlpha, cochleaPulse)`
- `drawRBC(ctx, x, y, r, rot, tilt)` y `drawWhiteBloodCell(ctx, x, y, r, t, seed)`
- `drawSoundWaveRibbon(ctx, x1, x2, cy, amp, freq, phase, col, lw)`
- `drawRedCross(ctx, cx, cy, size, prog)`
- `drawQuestionBurst(ctx, cx, cy, t, prog)` y `drawLightbulbGlow(ctx, cx, cy, scale, prog, t)`
- `drawCalloutPill(ctx, cx, cy, text, accentCol, prog, arrowDir)` (`arrowDir`: `"up"`, `"down"`, o `null`)
- `drawFloatingPill(ctx, cx, cy, text, subText, accentHex, prog)`
- `drawStrengthMeter(ctx, cx, cy, targetPct, prog, accentHex)`
"""

    def _illustrate_chunk(chunk_scenes: list[dict]) -> dict[str, str]:
        briefs = "\n".join(
            f'- {sc["id"]}: narration="{sc["narration"]}" | visual_brief="{sc["visual_brief"]}" | '
            f'callout="{sc.get("callout_text","")}" | sub="{sc.get("callout_sub","")}"'
            for sc in chunk_scenes
        )
        p2_prompt = f"""Eres un Director de Arte e Ilustrador Senior de Canvas2D (estilo Kurzgesagt / animación científica 2.5D vertical 1080×1920).
Escribe el código JS completo `function drawFrame(t) {{ ... }}` para cada escena del video "{plan['title']}" (arquetipo: {archetype}).

PALETA COHESIVA DEL VIDEO: {palette_str}
{helper_cheatsheet}

REGLAS TÉCNICAS Y VISUALES INQUEBRANTABLES:
1. Lienzo `1080×1920`. Zona superior `y = 240..520` reservada EXCLUSIVAMENTE para subtítulos (NUNCA pongas títulos, etiquetas ni píldoras en `y < 540`; centra la acción principal en `y = 620..1460` y píldoras de datos en `y = 560..620` o `y = 1520..1670`).
2. CADA escena DEBE tener movimiento continuo usando `const u = clamp01(t / dur);` (zoom/paneo suave, partículas, flujos, progreso animado, ondas, transformaciones orgánicas). Frame `t = 0` debe lucir lleno y vibrante (NUNCA pantalla vacía ni negra).
3. PROHIBIDO dibujos pobres de 2 círculos/rectángulos, PROHIBIDO siluetas negras sobre fondos oscuros y PROHIBIDO usar `drawVectorCharacter` (humanos) en escenas de animales o anatomía microscópica (dibuja el animal, madriguera u órgano real con curvas Bézier y gradientes 3D). Usa colores luminosos de ALTO CONTRASTE con contornos claros y >= 30 draw ops.
4. PROHIBIDO `Math.random()`, `Date.now()`, `performance.now()`, `document.`, `window.`, `fetch(`, URLs externas, redeclarar `const dur = ...`, o hacer fade a negro al final de la escena. Usa SIEMPRE `mulberry32(seed)` y `ctx.save()/ctx.restore()` al cambiar `globalAlpha`.
5. Para píldoras (`drawCalloutPill` / `drawFloatingPill`), pasa `clamp01((u - 0.12) / 0.16)` como `prog` para que entren grandes y nítidas (100% escala). Usa `drawTopScrim(ctx)` al final de `drawFrame(t)`.
6. Cada función `drawFrame(t)` debe estar entre 50 y 135 líneas limpias y sin errores de sintaxis.

ESCENAS A PROGRAMAR:
{briefs}

Devuelve ÚNICAMENTE JSON válido:
{{
  "scenes_js": [
    {{
      "id": "sc01",
      "js": "function drawFrame(t) {{ ... }}"
    }}
  ]
}}"""
        res = _gemini_json_call(p2_prompt, api_keys, temperature=0.68)
        out: dict[str, str] = {}
        if res and isinstance(res.get("scenes_js"), list):
            for item in res["scenes_js"]:
                sid = str(item.get("id") or "").strip()
                js = _clean_js_code(str(item.get("js") or ""))
                if sid and js:
                    out[sid] = js
        return out

    def _repair_scene_js(sc: dict, bad_js: str, error_msg: str) -> str:
        rep_prompt = f"""Corrige y enriquece este código Canvas2D (`1080×1920`) para la escena `{sc['id']}` del video "{plan['title']}".
ERROR DETECTADO POR EL VALIDADOR: {error_msg}
VISUAL BRIEF: {sc['visual_brief']}
PALETA: {palette_str}
{helper_cheatsheet}

CÓDIGO CON ERROR:
```js
{bad_js[:3500]}
```

Devuelve ÚNICAMENTE JSON válido con el código reparado, rico en detalle (>= 25 draw ops, gradientes, curvas Bézier, `mulberry32`, cero errores en `t=0`, `t=dur*0.5`, `t=dur*0.92`):
{{"js": "function drawFrame(t) {{ ... }}"}}"""
        res = _gemini_json_call(rep_prompt, api_keys, temperature=0.5)
        if res and res.get("js"):
            return _clean_js_code(str(res["js"]))
        return ""

    chunks = [plan["scenes"][i : i + 2] for i in range(0, len(plan["scenes"]), 2)]
    scene_js_map: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for partial in pool.map(_illustrate_chunk, chunks):
            scene_js_map.update(partial)

    # Validate every single scene in Node sandbox + auto-repair if needed
    for idx, sc in enumerate(plan["scenes"]):
        sid = sc["id"]
        js = scene_js_map.get(sid, "")
        ok, msg, ops = validate_scene_js(js) if js else (False, "Scene JS missing from Pass 2", 0)
        if not ok:
            Messenger.warning(f"🔧 Auto-reparando {sid}: {msg}")
            for _ in range(2):
                js_fix = _repair_scene_js(sc, js, msg)
                if js_fix:
                    ok, msg, ops = validate_scene_js(js_fix)
                    js = js_fix
                    if ok:
                        break
        if ok:
            Messenger.info(f"  ✅ {sid} validado en Node ({ops} draw ops/frame)")
            sc["scene_js"] = js
        else:
            Messenger.warning(f"  ⚠️ {sid} usará respaldo visual rico ({msg})")
            sc["scene_js"] = _fallback_atelier_scene_js(sc, idx)

    import datetime

    plan["mode"] = "atelier_canvas"
    plan["style"] = "atelier_canvas"
    plan["archetype"] = archetype
    plan["voice_rate"] = "+17%"
    plan["inter_pad"] = 0.04
    plan["id"] = f"HF_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{archetype[:6]}"
    return plan


def _build_atelier_captions_html(scene_durs: list[float], word_events: list[dict], total_dur: float) -> str:
    """Master viral ALL-CAPS karaoke captions (#FFFFFF + #EA8DF0 pop + thick outline) in upper safe zone."""
    total_r = round(total_dur, 3)
    cursor = 0.0
    scene_windows = []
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
        if len(cur) >= 4 or char_len >= 20 or next_gap >= 0.24 or next_sc != cur_sc or is_last:
            sc_start, sc_end = scene_windows[cur_sc]
            g_start = max(0.06 if idx < 4 else sc_start + 0.02, cur[0]["start"] - 0.03)
            g_end = cur[-1]["end"] + (0.18 if is_last else min(0.14, max(0.04, next_gap * 0.55)))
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
            spans.append(f'<span id="{wid}" class="cw">{w["word"].upper()}</span>')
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
    .cap-group {{ position: absolute; left: 70px; width: 940px; top: 275px; display: flex; justify-content: center; text-align: center; overflow: visible; }}
    .cap-inner {{ display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 10px 22px; font-size: 60px; font-weight: 900; line-height: 1.20; color: #FFFFFF; -webkit-text-stroke: 13px rgba(6, 12, 24, 0.96); paint-order: stroke fill; text-shadow: 0 7px 18px rgba(0, 0, 0, 0.88); }}
    .cw {{ display: inline-block; padding: 2px 4px; transform-origin: center center; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{chr(10).join(cap_divs)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    const CAP_META = {json.dumps(cap_meta)};
    for (const [gid, s, e, ws] of CAP_META) {{
      tl.fromTo("#" + gid + "-in", {{ opacity: 0, y: 10, scale: 0.94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.08, ease: "power3.out" }}, s);
      ws.forEach((wt, wi) => {{
        tl.fromTo("#" + gid + "-w" + wi, {{ color: "#FFFFFF", scale: 1.0 }}, {{ color: "#EA8DF0", scale: 1.09, duration: 0.05, ease: "back.out(2.2)" }}, wt);
        tl.to("#" + gid + "-w" + wi, {{ color: "#FFFFFF", scale: 1.0, duration: 0.09, ease: "power2.out" }}, wt + 0.14);
      }});
      tl.to("#" + gid + "-in", {{ opacity: 0, duration: 0.06, ease: "power2.in" }}, Math.max(s + 0.05, e - 0.06));
      tl.set("#" + gid + "-in", {{ opacity: 0, visibility: "hidden" }}, e);
    }}
    window.__timelines["captions"] = tl;
    tl.seek(0);
  </script>
</template>
"""


def _resolve_local_gsap() -> Optional[Path]:
    candidates = [
        LIB_DIR / "gsap.min.js",
        Path.home() / "AppData" / "Roaming" / "npm" / "node_modules" / "hyperframes" / "dist" / "vendor" / "npm" / "gsap@3.14.2" / "dist" / "gsap.min.js",
        Path("/usr/local/lib/node_modules/hyperframes/dist/vendor/npm/gsap@3.14.2/dist/gsap.min.js"),
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def build_atelier_canvas_project(
    ep: dict,
    scene_durs: list[float],
    total_dur: float,
    word_events: list[dict],
    voice_wav: Path,
    proj_dir: Path,
    fps: int = 30,
) -> Path:
    """Assembles the modular HyperFrames project with local GSAP, fonts, tactile SFX, and Canvas2D scenes."""
    if proj_dir.exists():
        shutil.rmtree(proj_dir, ignore_errors=True)
    comp_dir = proj_dir / "compositions"
    audio_dir = proj_dir / "assets" / "audio"
    sfx_dir = proj_dir / "assets" / "sfx"
    fonts_dir = proj_dir / "assets" / "fonts"
    js_dir = proj_dir / "assets" / "js"
    for d in (comp_dir, audio_dir, sfx_dir, fonts_dir, js_dir):
        d.mkdir(parents=True, exist_ok=True)

    shutil.copy2(voice_wav, audio_dir / "voice.wav")
    (js_dir / "atelier_master_art.js").write_text(ATELIER_MASTER_ART_JS, encoding="utf-8")
    generate_tactile_sfx_pack(sfx_dir)

    for fname in ("Montserrat-Bold.ttf", "Montserrat-Medium.ttf"):
        src = FONTS_DIR / fname
        if src.exists():
            shutil.copy2(src, fonts_dir / fname)

    gsap_src = _resolve_local_gsap()
    if gsap_src:
        shutil.copy2(gsap_src, js_dir / "gsap.min.js")
        gsap_tag = '<script src="assets/js/gsap.min.js"></script>'
    else:
        gsap_tag = '<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>'

    total_r = round(total_dur, 3)

    (comp_dir / "progress.html").write_text(f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; }}
    #progress-wrap {{ position: absolute; left: 0; top: 0; width: 1080px; height: 8px; background: rgba(255,255,255,0.14); overflow: hidden; }}
    #progress-bar {{ width: 1080px; height: 8px; background: linear-gradient(90deg, #38bdf8, #ea8df0, #fde047); transform-origin: left center; }}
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
        _build_atelier_captions_html(scene_durs, word_events, total_dur), encoding="utf-8"
    )

    hosts_html = []
    sfx_html = []
    cursor = 0.0
    sfx_idx = 0

    for idx, (sc, dur) in enumerate(zip(ep["scenes"], scene_durs)):
        sid = sc.get("id") or f"sc{idx+1:02d}"
        t_start = round(cursor, 3)
        dur_r = round(dur, 3)
        scene_js = sc.get("scene_js") or _fallback_atelier_scene_js(sc, idx)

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
{scene_js}
    function _safeDraw(t) {{
      ctx.save();
      ctx.globalAlpha = 1;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.globalCompositeOperation = "source-over";
      drawFrame(t);
      ctx.restore();
    }}
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo(state, {{ t: 0 }}, {{ t: dur, duration: dur, ease: "none", onUpdate: () => _safeDraw(state.t) }}, 0);
    _safeDraw(0);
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
        for ev in sc.get("sfx_events") or []:
            kind = str(ev.get("kind") or "pop").lower()
            fname = "swoosh.mp3" if kind == "swoosh" else f"{kind}.wav"
            if (sfx_dir / fname).exists():
                sfx_idx += 1
                ts = round(t_start + dur_r * float(ev.get("ratio", 0.25)), 3)
                d_s = min(SFX_DURATIONS.get(kind, 0.25), max(0.08, total_r - ts - 0.02))
                sfx_html.append(
                    f'      <audio id="sfx-{sfx_idx}" src="assets/sfx/{fname}" class="clip" data-start="{ts}" '
                    f'data-duration="{round(d_s, 3)}" data-volume="{ev.get("vol", 0.25)}" data-track-index="4"></audio>'
                )
        cursor += dur

    (proj_dir / "index.html").write_text(f"""<!doctype html>
<html lang="es">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    {gsap_tag}
    <script src="assets/js/atelier_master_art.js"></script>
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

    return proj_dir
