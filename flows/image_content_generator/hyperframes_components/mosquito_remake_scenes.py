"""Ultra-detailed 11-scene HyperFrames 2D animation remake:
'¿Por qué los mosquitos te pican siempre a ti?' (1080x1920 @ 60fps).

Every scene uses deterministic mulberry32 seeded procedural art in high-detail Canvas2D
synced to narration progress `u = t / dur`, zero timers, zero unseeded random, zero network assets.
"""

from __future__ import annotations

import json

MOSQUITO_EPISODE_SPEC: dict = {
    "id": "LOCAL_MOSQUITO_MAGNET_60FPS",
    "title": "¿Por qué los mosquitos siempre te pican a TI y no a los demás? 🦟🔬",
    "description": (
        "No es tu sangre dulce: un experimento en Nueva York reveló la verdadera razón genética "
        "que convierte tu piel en un imán para los mosquitos (y el jabón que sí los aleja).\n\n"
        "¿Tú eres imán de mosquitos o te ignoran? 👇\n"
        "#Curiosidades #Ciencia #Mosquitos #DatosCuriosos #enigmaiq"
    ),
    "first_comment": "🦟 Sé sincero: ¿eres el imán de mosquitos de tu familia o nunca te pican? 👇",
    "scenes": [
        {
            "id": "sc01",
            "sfx": "pop",
            "sfx_ratio": 0.44,
            "narration": "¿Por qué los mosquitos te pican siempre a ti y a los demás no? No es tu sangre dulce, es algo invisible en tu piel que no puedes quitar.",
        },
        {
            "id": "sc02",
            "narration": "Primero, solo te pican las hembras porque necesitan proteínas de tu sangre para producir sus huevos.",
        },
        {
            "id": "sc03",
            "sfx": "swoosh",
            "sfx_ratio": 0.05,
            "narration": "Te detectan a treinta metros de distancia, unos diez pisos de altura, siguiendo el aire que exhalas al respirar. Pero todos respiramos, ¿entonces por qué siempre a ti?",
        },
        {
            "id": "sc04",
            "sfx": "pop",
            "sfx_ratio": 0.68,
            "narration": "En Nueva York colocaron medias de nailon a sesenta y cuatro voluntarios y soltaron mosquitos. Una ganaba siempre: la treinta y tres atraía cien veces más mosquitos año tras año.",
        },
        {
            "id": "sc05",
            "narration": "¿Qué tenía su piel? Mucha grasa natural protectora, de esa que tu propio cuerpo fabrica sin parar.",
        },
        {
            "id": "sc06",
            "sfx": "swoosh",
            "sfx_ratio": 0.10,
            "narration": "Las bacterias de tu piel devoran esa grasa y la convierten en ácidos con olor a sudor. Para ti no huele a nada, pero para un mosquito es comida gratis.",
        },
        {
            "id": "sc07",
            "narration": "Y aquí viene lo increíble: bloquearon parte del olfato de los mosquitos, pero seguían volando directo hacia la media treinta y tres.",
        },
        {
            "id": "sc08",
            "narration": "En gemelos idénticos elegían a los dos por igual, probando que ese aroma viene grabado en tus genes.",
        },
        {
            "id": "sc09",
            "sfx": "pop",
            "sfx_ratio": 0.62,
            "narration": "Lo que sí puedes cambiar es el jabón: de cuatro que probaron, tres te hacían más apetitoso y solo el de coco logró alejarlos.",
        },
        {
            "id": "sc10",
            "narration": "También importa tu ropa: tras olerte se lanzan directo hacia el rojo, el naranja y el negro.",
        },
        {
            "id": "sc11",
            "sfx": "pop",
            "sfx_ratio": 0.22,
            "narration": "Así que no es tu sangre, es tu olor. Si hoy eres un imán, lo seguirás siendo. ¿Eres imán de mosquitos, sí o no?",
        },
    ],
}


SHARED_CANVAS_LIB_JS = r"""
function mulberry32(a) {
  return function() {
    let t = a += 0x6D2B79F5;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function clamp01(v) { return Math.max(0, Math.min(1, v)); }
function easeOutBack(x) {
  const c1 = 1.70158, c3 = c1 + 1;
  return 1 + c3 * Math.pow(clamp01(x) - 1, 3) + c1 * Math.pow(clamp01(x) - 1, 2);
}
function easeOutCubic(x) { return 1 - Math.pow(1 - clamp01(x), 3); }
function easeInOutCubic(x) {
  const v = clamp01(x);
  return v < 0.5 ? 4 * v * v * v : 1 - Math.pow(-2 * v + 2, 3) / 2;
}

function drawWoodPlanks(ctx, w, h, seed) {
  const rand = mulberry32(seed);
  const cols = 8;
  const pw = w / cols;
  for (let i = 0; i < cols; i++) {
    const x = i * pw;
    const tone = (rand() - 0.5) * 16;
    const g = ctx.createLinearGradient(x, 0, x + pw, 0);
    g.addColorStop(0, `rgb(${Math.round(92 + tone)}, ${Math.round(48 + tone * 0.5)}, ${Math.round(20 + tone * 0.3)})`);
    g.addColorStop(0.5, `rgb(${Math.round(126 + tone)}, ${Math.round(68 + tone * 0.6)}, ${Math.round(30 + tone * 0.4)})`);
    g.addColorStop(1, `rgb(${Math.round(84 + tone)}, ${Math.round(43 + tone * 0.5)}, ${Math.round(17 + tone * 0.3)})`);
    ctx.fillStyle = g;
    ctx.fillRect(x, 0, pw + 1, h);

    ctx.strokeStyle = "rgba(38, 16, 4, 0.28)";
    ctx.lineWidth = 1.6;
    for (let k = 0; k < 12; k++) {
      const gx = x + 12 + rand() * (pw - 24);
      ctx.beginPath();
      ctx.moveTo(gx, 0);
      ctx.bezierCurveTo(gx + (rand() - 0.5) * 18, h * 0.33, gx + (rand() - 0.5) * 18, h * 0.66, gx + (rand() - 0.5) * 10, h);
      ctx.stroke();
    }
    ctx.fillStyle = "rgba(18, 8, 2, 0.72)";
    ctx.fillRect(x + pw - 3, 0, 3, h);
  }
  const vig = ctx.createRadialGradient(w * 0.5, h * 0.54, 180, w * 0.5, h * 0.54, 960);
  vig.addColorStop(0, "rgba(0,0,0,0.0)");
  vig.addColorStop(0.58, "rgba(0,0,0,0.28)");
  vig.addColorStop(1, "rgba(4,4,6,0.92)");
  ctx.fillStyle = vig;
  ctx.fillRect(0, 0, w, h);
}

function drawHumanArm(ctx, yCenter, rH, options, seed) {
  const { hasWatch = false, hasBracelet = false, xStart = 140, xEnd = 960, hairCount = 90 } = options || {};
  const rand = mulberry32(seed);
  ctx.save();

  // Soft cast shadow on wood
  const sh = ctx.createLinearGradient(0, yCenter + rH * 0.75, 0, yCenter + rH * 1.45);
  sh.addColorStop(0, "rgba(8, 3, 0, 0.58)");
  sh.addColorStop(1, "rgba(8, 3, 0, 0)");
  ctx.fillStyle = sh;
  ctx.beginPath();
  ctx.roundRect(xStart, yCenter + rH * 0.75, xEnd - xStart, rH * 0.7, 30);
  ctx.fill();

  // Forearm taper path
  const p = new Path2D();
  p.moveTo(xStart, yCenter - rH);
  p.bezierCurveTo(xStart + 260, yCenter - rH * 1.03, xEnd - 220, yCenter - rH * 0.88, xEnd, yCenter - rH * 0.76);
  p.quadraticCurveTo(xEnd + 22, yCenter, xEnd, yCenter + rH * 0.76);
  p.bezierCurveTo(xEnd - 220, yCenter + rH * 0.88, xStart + 260, yCenter + rH * 1.03, xStart, yCenter + rH);
  p.quadraticCurveTo(xStart - 16, yCenter, xStart, yCenter - rH);
  p.closePath();

  const skinG = ctx.createLinearGradient(0, yCenter - rH, 0, yCenter + rH);
  skinG.addColorStop(0, "#b97f57");
  skinG.addColorStop(0.26, "#e3ad82");
  skinG.addColorStop(0.55, "#d2966c");
  skinG.addColorStop(1, "#7b492c");
  ctx.fillStyle = skinG;
  ctx.fill(p);

  // Subtle arm hairs clipped inside arm
  ctx.save();
  ctx.clip(p);
  ctx.strokeStyle = "rgba(62, 32, 16, 0.42)";
  ctx.lineWidth = 1.6;
  ctx.lineCap = "round";
  for (let i = 0; i < hairCount; i++) {
    const hx = xStart + 30 + rand() * (xEnd - xStart - 60);
    const hy = yCenter - rH * 0.82 + rand() * (rH * 1.64);
    const len = 10 + rand() * 14;
    const ang = -0.35 + (rand() - 0.5) * 0.65;
    ctx.beginPath();
    ctx.moveTo(hx, hy);
    ctx.quadraticCurveTo(hx + Math.cos(ang) * len * 0.5, hy + Math.sin(ang) * len * 0.5 - 3, hx + Math.cos(ang) * len, hy + Math.sin(ang) * len);
    ctx.stroke();
  }
  ctx.restore();

  if (hasWatch) {
    const wx = xStart + 185;
    ctx.fillStyle = "#18202c";
    ctx.beginPath();
    ctx.roundRect(wx - 22, yCenter - rH - 8, 44, rH * 2 + 16, 8);
    ctx.fill();
    // Watch dial
    ctx.fillStyle = "#94a3b8";
    ctx.beginPath();
    ctx.arc(wx, yCenter, 36, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#0f172a";
    ctx.beginPath();
    ctx.arc(wx, yCenter, 29, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#e2e8f0";
    ctx.lineWidth = 2.6;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(wx, yCenter);
    ctx.lineTo(wx, yCenter - 17);
    ctx.moveTo(wx, yCenter);
    ctx.lineTo(wx + 12, yCenter + 7);
    ctx.stroke();
  }

  if (hasBracelet) {
    const bx = xEnd - 155;
    const beadCols = ["#ef4444", "#f97316", "#facc15", "#22c55e", "#06b6d4", "#3b82f6", "#a855f7", "#ec4899"];
    const bCount = 10;
    const span = rH * 1.56;
    for (let i = 0; i < bCount; i++) {
      const by = (yCenter - span * 0.5) + (i / (bCount - 1)) * span;
      const col = beadCols[i % beadCols.length];
      ctx.fillStyle = "rgba(0,0,0,0.4)";
      ctx.beginPath();
      ctx.arc(bx + 2, by + 3, 12, 0, Math.PI * 2);
      ctx.fill();
      const bg = ctx.createRadialGradient(bx - 3, by - 3, 2, bx, by, 12);
      bg.addColorStop(0, "#ffffff");
      bg.addColorStop(0.35, col);
      bg.addColorStop(1, "#1e1b4b");
      ctx.fillStyle = bg;
      ctx.beginPath();
      ctx.arc(bx, by, 11.5, 0, Math.PI * 2);
      ctx.fill();
    }
  }
  ctx.restore();
}

function drawMosquito(ctx, x, y, angle, scale, wingPhase, bloodFill, antGlow) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  ctx.scale(scale, scale);

  // Soft cast shadow underneath
  ctx.fillStyle = "rgba(0, 0, 0, 0.34)";
  ctx.beginPath();
  ctx.ellipse(3, 8, 22, 11, 0, 0, Math.PI * 2);
  ctx.fill();

  // Optional blood glow under feeding mosquito
  if (bloodFill > 0.25) {
    const g = ctx.createRadialGradient(0, 0, 2, 0, 0, 42);
    g.addColorStop(0, `rgba(239, 68, 68, ${0.42 * bloodFill})`);
    g.addColorStop(1, "rgba(239, 68, 68, 0)");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(0, 0, 42, 0, Math.PI * 2);
    ctx.fill();
  }

  // 6 Striped Aedes-style articulated legs
  const legPairs = [
    [[-6, -4], [-22, -26], [-44, -20]],
    [[-6, 4],  [-22, 26],  [-44, 20]],
    [[4, -5],  [2, -32],   [-14, -44]],
    [[4, 5],   [2, 32],    [-14, 44]],
    [[14, -4], [32, -24],  [48, -14]],
    [[14, 4],  [32, 24],   [48, 14]],
  ];
  for (const [p0, p1, p2] of legPairs) {
    ctx.strokeStyle = "#111827";
    ctx.lineWidth = 3.1;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.beginPath();
    ctx.moveTo(p0[0], p0[1]);
    ctx.lineTo(p1[0], p1[1]);
    ctx.lineTo(p2[0], p2[1]);
    ctx.stroke();

    // White leg bands
    ctx.strokeStyle = "#f8fafc";
    ctx.lineWidth = 3.1;
    ctx.setLineDash([4, 7]);
    ctx.beginPath();
    ctx.moveTo(p0[0], p0[1]);
    ctx.lineTo(p1[0], p1[1]);
    ctx.lineTo(p2[0], p2[1]);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  // Proboscis & antennae
  ctx.strokeStyle = "#0f172a";
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  ctx.moveTo(22, 0);
  ctx.lineTo(44, 0);
  ctx.stroke();

  for (const side of [-1, 1]) {
    ctx.strokeStyle = antGlow > 0 ? "#38bdf8" : "#1e293b";
    ctx.lineWidth = 2.0;
    ctx.beginPath();
    ctx.moveTo(20, side * 3);
    ctx.quadraticCurveTo(30, side * 12, 38, side * 18);
    ctx.stroke();
    if (antGlow > 0) {
      for (let k = 1; k <= 4; k++) {
        const t = k / 4;
        const ax = 20 + t * 18;
        const ay = side * (3 + t * 15);
        const cg = ctx.createRadialGradient(ax, ay, 0.5, ax, ay, 9);
        cg.addColorStop(0, `rgba(186, 230, 253, ${antGlow})`);
        cg.addColorStop(0.45, `rgba(56, 189, 248, ${antGlow * 0.8})`);
        cg.addColorStop(1, "rgba(56, 189, 248, 0)");
        ctx.fillStyle = cg;
        ctx.beginPath();
        ctx.arc(ax, ay, 9, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  // Striped abdomen (fills bright translucent blood red when bloodFill > 0)
  ctx.save();
  const abRx = 20 + bloodFill * 4;
  const abRy = 7.5 + bloodFill * 5.2;
  ctx.beginPath();
  ctx.ellipse(-18, 0, abRx, abRy, 0, 0, Math.PI * 2);
  if (bloodFill > 0.05) {
    const abG = ctx.createRadialGradient(-16, -2, 2, -18, 0, abRx);
    abG.addColorStop(0, "#fda4af");
    abG.addColorStop(0.4, `rgba(225, 29, 72, ${0.4 + 0.58 * bloodFill})`);
    abG.addColorStop(1, "#4c0519");
    ctx.fillStyle = abG;
  } else {
    ctx.fillStyle = "#18181b";
  }
  ctx.fill();
  ctx.clip();
  ctx.strokeStyle = "rgba(248, 250, 252, 0.88)";
  ctx.lineWidth = 2.4;
  for (let bx = -34; bx <= 0; bx += 7) {
    ctx.beginPath();
    ctx.moveTo(bx, -14);
    ctx.lineTo(bx, 14);
    ctx.stroke();
  }
  ctx.restore();

  // Thorax + Head
  ctx.fillStyle = "#18181b";
  ctx.beginPath();
  ctx.ellipse(6, 0, 10, 6.5, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = "#f8fafc";
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.moveTo(1, -2.5); ctx.lineTo(11, -2.5);
  ctx.moveTo(1, 2.5);  ctx.lineTo(11, 2.5);
  ctx.stroke();

  ctx.fillStyle = "#09090b";
  ctx.beginPath();
  ctx.arc(17, 0, 4.8, 0, Math.PI * 2);
  ctx.fill();

  // Vibrating translucent veined wings
  const flap = Math.sin(wingPhase) * 0.24;
  for (const side of [-1, 1]) {
    ctx.save();
    ctx.translate(6, side * 3);
    ctx.rotate(side * (0.48 + flap));
    ctx.fillStyle = "rgba(241, 245, 249, 0.36)";
    ctx.strokeStyle = "rgba(248, 250, 252, 0.72)";
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.ellipse(-16, side * 5, 22, 6.5, side * -0.1, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  ctx.restore();
}

function drawSmokePlume(ctx, xBase, yBase, height, t, seed, rgbStr, alpha) {
  if (alpha <= 0.01) return;
  ctx.save();
  for (let s = 0; s < 14; s++) {
    const prog = (s / 14 + t * 0.35 + seed * 0.17) % 1;
    const py = yBase - prog * height;
    const px = xBase + Math.sin(prog * 7 + t * 4 + seed) * (14 + prog * 24);
    const rad = 18 + prog * 44;
    const a = alpha * Math.sin(prog * Math.PI) * 0.42;
    const g = ctx.createRadialGradient(px, py, 2, px, py, rad);
    g.addColorStop(0, `rgba(${rgbStr}, ${a})`);
    g.addColorStop(1, `rgba(${rgbStr}, 0)`);
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(px, py, rad, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}

function drawSugarCrystals(ctx, cx, cy, t, seed, alpha) {
  if (alpha <= 0.01) return;
  const rand = mulberry32(seed);
  ctx.save();
  ctx.globalAlpha = alpha;
  for (let i = 0; i < 65; i++) {
    const dx = (rand() - 0.5) * 145;
    const dy = (rand() - 0.5) * 175;
    const sz = 2.5 + rand() * 5.2;
    const tw = 0.55 + 0.45 * Math.sin(t * 7 + i);
    ctx.fillStyle = `rgba(255, 255, 255, ${tw})`;
    if (i % 5 === 0) {
      // Sparkle cross
      ctx.fillRect(cx + dx - sz * 1.4, cy + dy - 1, sz * 2.8, 2);
      ctx.fillRect(cx + dx - 1, cy + dy - sz * 1.4, 2, sz * 2.8);
    } else {
      ctx.fillRect(cx + dx - sz / 2, cy + dy - sz / 2, sz, sz);
    }
  }
  ctx.restore();
}

function drawRedCross(ctx, cx, cy, size, prog) {
  if (prog <= 0.01) return;
  const sc = easeOutBack(prog);
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(sc, sc);
  ctx.lineCap = "round";
  // Shadow
  ctx.strokeStyle = "rgba(0, 0, 0, 0.48)";
  ctx.lineWidth = 30;
  ctx.beginPath();
  ctx.moveTo(-size, -size + 10); ctx.lineTo(size, size + 10);
  ctx.moveTo(size, -size + 10); ctx.lineTo(-size, size + 10);
  ctx.stroke();
  // Outer red stroke
  ctx.strokeStyle = "#ef4444";
  ctx.lineWidth = 26;
  ctx.beginPath();
  ctx.moveTo(-size, -size); ctx.lineTo(size, size);
  ctx.moveTo(size, -size); ctx.lineTo(-size, size);
  ctx.stroke();
  // Specular highlight
  ctx.strokeStyle = "#fca5a5";
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.moveTo(-size + 6, -size - 4); ctx.lineTo(size - 6, size - 4);
  ctx.moveTo(size - 6, -size - 4); ctx.lineTo(-size + 6, size - 4);
  ctx.stroke();
  ctx.restore();
}

function drawTopScrim(ctx) {
  const g = ctx.createLinearGradient(0, 0, 0, 420);
  g.addColorStop(0, "rgba(4, 7, 15, 0.86)");
  g.addColorStop(0.65, "rgba(4, 7, 15, 0.40)");
  g.addColorStop(1, "rgba(4, 7, 15, 0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 1080, 420);
}
"""


def build_mosquito_scene_js(scene_id: str, dur: float) -> str:
    """Returns deterministic Canvas2D animation code for sc01..sc11."""
    if scene_id == "sc01":
        return r"""
const rand = mulberry32(101);
const mosquitos = [];
for (let i = 0; i < 28; i++) {
  mosquitos.push({
    bx: 170 + rand() * 760,
    by: i < 22 ? (1160 + (rand() - 0.5) * 190) : (780 + (rand() - 0.5) * 420),
    ang: (rand() - 0.5) * 3.1,
    sc: 0.72 + rand() * 0.62,
    ph: rand() * 6.28,
    orb: 18 + rand() * 44,
    spd: 2.2 + rand() * 2.5,
  });
}
function drawFrame(t) {
  const u = clamp01(t / dur);
  drawWoodPlanks(ctx, 1080, 1920, 11);
  // Subtle camera breath
  ctx.save();
  const camS = 1.0 + u * 0.035;
  ctx.translate(540, 960); ctx.scale(camS, camS); ctx.translate(-540, -960);

  drawHumanArm(ctx, 730, 86, { hasWatch: true, xStart: 120, xEnd: 980 }, 201);
  drawHumanArm(ctx, 1210, 90, { hasBracelet: true, xStart: 120, xEnd: 980 }, 202);

  // Sugar crystals on upper arm + Red X hitting at u=0.42..0.52 ("No es tu sangre dulce")
  const sugA = clamp01((u - 0.22) * 5);
  drawSugarCrystals(ctx, 560, 725, t, 303, sugA);
  const crossP = clamp01((u - 0.42) * 5.5);
  drawRedCross(ctx, 560, 725, 115, crossP);

  // Purple invisible pheromone plumes emerging on lower arm
  const smokeA = clamp01((u - 0.52) * 3.2);
  for (let k = 0; k < 5; k++) {
    drawSmokePlume(ctx, 250 + k * 145, 1230, 260, t, k + 1, "192, 132, 252", smokeA);
  }

  // Animated buzzing mosquito swarm
  for (let i = 0; i < mosquitos.length; i++) {
    const m = mosquitos[i];
    const wobbleX = Math.sin(t * m.spd + m.ph) * m.orb;
    const wobbleY = Math.cos(t * m.spd * 1.3 + m.ph) * (m.orb * 0.65);
    const drawY = (i >= 22 && u > 0.42) ? m.by + easeInOutCubic((u - 0.42) * 2) * 340 : m.by;
    drawMosquito(ctx, m.bx + wobbleX, drawY + wobbleY, m.ang + Math.sin(t * 2 + m.ph) * 0.25, m.sc, t * 42 + m.ph, 0.15 * smokeA, 0);
  }
  ctx.restore();
  drawTopScrim(ctx);
}
"""

    if scene_id == "sc02":
        return r"""
const spots = [
  { x: 250, y: 840, ang: 0.45, sc: 2.35, ph: 0.4, feedAt: 0.10 },
  { x: 560, y: 800, ang: -0.25, sc: 2.45, ph: 1.8, feedAt: 0.22 },
  { x: 840, y: 920, ang: 2.70, sc: 2.25, ph: 3.1, feedAt: 0.34 },
  { x: 350, y: 1120, ang: -0.70, sc: 2.40, ph: 4.5, feedAt: 0.18 },
  { x: 700, y: 1090, ang: 0.15, sc: 2.55, ph: 2.2, feedAt: 0.28 },
  { x: 180, y: 1040, ang: 0.60, sc: 2.05, ph: 5.2, feedAt: 0.40 },
];
function drawFrame(t) {
  const u = clamp01(t / dur);
  drawWoodPlanks(ctx, 1080, 1920, 12);
  ctx.save();
  const z = 1.02 + u * 0.08;
  ctx.translate(540, 960); ctx.scale(z, z); ctx.translate(-540, -960);
  drawHumanArm(ctx, 975, 235, { xStart: -80, xEnd: 1160, hairCount: 150 }, 208);

  // Subtle violet scent sheen on skin
  drawSmokePlume(ctx, 410, 1020, 220, t, 7, "192, 132, 252", 0.55);
  drawSmokePlume(ctx, 690, 980, 220, t, 9, "192, 132, 252", 0.55);

  for (const s of spots) {
    const blood = clamp01((u - s.feedAt) / 0.55);
    const micro = Math.sin(t * 6 + s.ph) * 2.5;
    drawMosquito(ctx, s.x + micro, s.y + Math.cos(t * 5 + s.ph) * 2, s.ang, s.sc, t * 48 + s.ph, blood, 0);
  }
  ctx.restore();
  drawTopScrim(ctx);
}
"""

    if scene_id == "sc03":
        return r"""
const rand = mulberry32(303);
const stars = Array.from({ length: 75 }, () => ({ x: rand() * 1080, y: rand() * 1300, r: 1 + rand() * 2.4, p: rand() * 6 }));
const people = [
  { x: 95,  shirt: "#7e22ce", hair: "#1e1b4b" },
  { x: 205, shirt: "#15803d", hair: "#27272a" },
  { x: 315, shirt: "#ca8a04", hair: "#18181b" },
  { x: 425, shirt: "#dc2626", hair: "#09090b" },
];
function drawFrame(t) {
  const u = clamp01(t / dur);
  // Deep night sky
  const sky = ctx.createLinearGradient(0, 0, 0, 1920);
  sky.addColorStop(0, "#050b1a");
  sky.addColorStop(0.6, "#0d1b38");
  sky.addColorStop(1, "#1e294b");
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, 1080, 1920);

  for (const st of stars) {
    ctx.fillStyle = `rgba(226, 232, 240, ${0.35 + 0.55 * Math.sin(t * 2.4 + st.p)})`;
    ctx.beginPath(); ctx.arc(st.x, st.y, st.r, 0, Math.PI * 2); ctx.fill();
  }

  // Camera pans gently up as CO2 rises to roof
  const panY = (1 - easeInOutCubic(clamp01(u / 0.65))) * 110;
  ctx.save();
  ctx.translate(0, panY);

  // Full moon with craters
  const moonG = ctx.createRadialGradient(145, 585, 10, 145, 585, 130);
  moonG.addColorStop(0, "rgba(241, 245, 249, 0.32)");
  moonG.addColorStop(1, "rgba(241, 245, 249, 0)");
  ctx.fillStyle = moonG; ctx.beginPath(); ctx.arc(145, 585, 130, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#e2e8f0"; ctx.beginPath(); ctx.arc(145, 585, 48, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#cbd5e1";
  ctx.beginPath(); ctx.arc(130, 572, 10, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.arc(162, 598, 7, 0, Math.PI * 2); ctx.fill();

  // Background silhouette buildings
  ctx.fillStyle = "#0b1428";
  ctx.fillRect(10, 960, 220, 740);
  ctx.fillRect(240, 1040, 240, 660);
  ctx.fillRect(880, 920, 200, 780);
  ctx.fillStyle = "rgba(253, 224, 71, 0.26)";
  for (let r = 0; r < 9; r++) {
    ctx.fillRect(55, 1000 + r * 62, 18, 28);
    ctx.fillRect(110, 1000 + r * 62, 18, 28);
    ctx.fillRect(290, 1080 + r * 58, 16, 26);
    ctx.fillRect(350, 1080 + r * 58, 16, 26);
  }

  // Street lamp
  ctx.fillStyle = "#1e293b"; ctx.fillRect(275, 1295, 10, 410);
  ctx.fillRect(235, 1295, 50, 10);
  const lampG = ctx.createRadialGradient(242, 1312, 4, 242, 1312, 150);
  lampG.addColorStop(0, "rgba(254, 240, 138, 0.72)");
  lampG.addColorStop(1, "rgba(254, 240, 138, 0)");
  ctx.fillStyle = lampG; ctx.beginPath(); ctx.arc(242, 1312, 150, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#fef9c3"; ctx.beginPath(); ctx.ellipse(242, 1309, 20, 8, 0, 0, Math.PI * 2); ctx.fill();

  // Main 10-story apartment tower
  const bx = 540, by = 365, bw = 345, bh = 1340;
  const bG = ctx.createLinearGradient(bx, by, bx + bw, by);
  bG.addColorStop(0, "#1e2948");
  bG.addColorStop(1, "#334169");
  ctx.fillStyle = bG;
  ctx.fillRect(bx, by, bw, bh);
  // Roof parapet & water tank
  ctx.fillStyle = "#475569"; ctx.fillRect(bx - 8, by - 12, bw + 16, 16);
  ctx.fillStyle = "#1e293b"; ctx.fillRect(bx + bw - 85, by - 78, 56, 66);

  // 10 floors x 4 warm illuminated windows
  for (let fl = 0; fl < 10; fl++) {
    for (let c = 0; c < 4; c++) {
      const wx = bx + 28 + c * 78;
      const wy = by + 35 + fl * 126;
      ctx.fillStyle = (fl === 0 && c === 1) ? "#fef9c3" : "#fde68a";
      ctx.fillRect(wx, wy, 44, 72);
      ctx.strokeStyle = "#1e293b";
      ctx.lineWidth = 4;
      ctx.strokeRect(wx, wy, 44, 72);
    }
  }

  // Rising blue CO2 breath stream from people up 10 floors to roof
  const co2Prog = clamp01(u / 0.58);
  for (const p of people) {
    drawSmokePlume(ctx, p.x + 36, 1465, 190, t, p.x, "96, 165, 250", 0.52);
  }
  drawSmokePlume(ctx, 495, 1460, 1140 * Math.max(0.25, co2Prog), t, 88, "125, 211, 252", 0.85);

  // Sidewalk + 4 stylized people in profile
  ctx.fillStyle = "#1f2937"; ctx.fillRect(0, 1705, 1080, 220);
  ctx.fillStyle = "#374151"; ctx.fillRect(0, 1705, 1080, 18);
  for (let pi = 0; pi < people.length; pi++) {
    const p = people[pi];
    const hl = (pi === 3 && u > 0.68) ? 0.5 + 0.5 * Math.sin(t * 9) : 0;
    if (hl > 0) {
      const hg = ctx.createRadialGradient(p.x, 1550, 10, p.x, 1550, 110);
      hg.addColorStop(0, `rgba(56, 189, 248, ${0.55 * hl})`);
      hg.addColorStop(1, "rgba(56, 189, 248, 0)");
      ctx.fillStyle = hg; ctx.beginPath(); ctx.arc(p.x, 1550, 110, 0, Math.PI * 2); ctx.fill();
    }
    ctx.fillStyle = "#0f172a"; ctx.fillRect(p.x - 18, 1590, 36, 115); // legs
    ctx.fillStyle = p.shirt;
    ctx.beginPath(); ctx.roundRect(p.x - 24, 1480, 48, 118, 18); ctx.fill(); // torso
    ctx.fillStyle = "#c98b5b"; ctx.fillRect(p.x - 8, 1456, 16, 28); // neck
    ctx.beginPath(); ctx.arc(p.x + 2, 1435, 25, 0, Math.PI * 2); ctx.fill(); // head
    ctx.beginPath(); ctx.moveTo(p.x + 23, 1430); ctx.lineTo(p.x + 33, 1438); ctx.lineTo(p.x + 23, 1442); ctx.fill(); // nose
    ctx.fillStyle = p.hair;
    ctx.beginPath(); ctx.arc(p.x - 2, 1428, 25, Math.PI * 0.9, Math.PI * 1.95); ctx.fill();
  }

  // Yellow ruler line 0 -> 30 m on building edge
  const rTop = 1705 - easeOutCubic(clamp01((u - 0.12) / 0.45)) * (1705 - by);
  ctx.strokeStyle = "#fde047";
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.moveTo(506, 1705); ctx.lineTo(506, rTop);
  ctx.moveTo(490, 1705); ctx.lineTo(522, 1705);
  if (rTop < 1660) {
    ctx.moveTo(492, rTop + 18); ctx.lineTo(506, rTop); ctx.lineTo(520, rTop + 18);
    ctx.moveTo(490, rTop); ctx.lineTo(522, rTop);
  }
  ctx.stroke();

  // "30 m" dark rounded pill
  const pA = clamp01((u - 0.25) * 4);
  if (pA > 0) {
    ctx.save();
    ctx.globalAlpha = pA;
    ctx.fillStyle = "rgba(15, 23, 42, 0.92)";
    ctx.strokeStyle = "rgba(253, 224, 71, 0.55)";
    ctx.lineWidth = 3;
    ctx.beginPath(); ctx.roundRect(270, 995, 210, 92, 24); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#fde047";
    ctx.font = "900 54px Montserrat, sans-serif";
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText("30 m", 375, 1043);
    ctx.restore();
  }

  // Roof glowing mosquito detector
  const mg = ctx.createRadialGradient(690, by - 12, 8, 690, by - 12, 95);
  mg.addColorStop(0, "rgba(186, 230, 253, 0.92)");
  mg.addColorStop(0.45, "rgba(56, 189, 248, 0.45)");
  mg.addColorStop(1, "rgba(56, 189, 248, 0)");
  ctx.fillStyle = mg; ctx.beginPath(); ctx.arc(690, by - 12, 95, 0, Math.PI * 2); ctx.fill();
  drawMosquito(ctx, 690, by - 16, 2.35, 1.55, t * 48, 0, 0.95);

  ctx.restore();
  drawTopScrim(ctx);
}
"""

    if scene_id == "sc04":
        return r"""
const rand = mulberry32(404);
const swarm = Array.from({ length: 42 }, (_, i) => ({
  sx: 410 + rand() * 260,
  sy: 1470 + rand() * 70,
  tx: i < 34 ? (415 + (rand() - 0.5) * 48) : (90 + rand() * 900),
  ty: i < 34 ? (885 + (rand() - 0.5) * 140) : (640 + rand() * 640),
  ang: (rand() - 0.5) * 3.1,
  sc: 0.52 + rand() * 0.42,
  ph: rand() * 6.28,
}));
function drawSock(ctx, x, y, w, h, num, isTarget, hl) {
  ctx.save();
  ctx.translate(x, y);
  // Cuff holder
  ctx.fillStyle = "#334155"; ctx.fillRect(w * 0.25, -8, w * 0.5, 12);
  ctx.fillStyle = "#78350f"; ctx.fillRect(0, 2, w, 14);
  // Nylon sock curve
  ctx.beginPath();
  ctx.moveTo(0, 16);
  ctx.lineTo(w, 16);
  ctx.lineTo(w, h * 0.72);
  ctx.quadraticCurveTo(w + w * 0.25, h * 0.96, w * 0.6, h);
  ctx.quadraticCurveTo(0, h, 0, h * 0.72);
  ctx.closePath();
  const sg = ctx.createLinearGradient(0, 0, w, 0);
  sg.addColorStop(0, isTarget && hl > 0 ? "#fde68a" : "#c69268");
  sg.addColorStop(0.5, isTarget && hl > 0 ? "#fef08a" : "#dca97f");
  sg.addColorStop(1, isTarget && hl > 0 ? "#f59e0b" : "#96633d");
  ctx.fillStyle = sg;
  ctx.fill();
  // Fine mesh crosshatch on sock
  ctx.save(); ctx.clip();
  ctx.strokeStyle = "rgba(75, 40, 18, 0.20)";
  ctx.lineWidth = 1;
  for (let d = -h; d < w + h; d += 7) {
    ctx.beginPath(); ctx.moveTo(d, 0); ctx.lineTo(d + h, h); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(d + h, 0); ctx.lineTo(d, h); ctx.stroke();
  }
  ctx.restore();
  // White number tag
  ctx.fillStyle = "#ffffff";
  ctx.strokeStyle = "#cbd5e1";
  ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.roundRect(-5, 16, 28, 20, 4); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#0f172a";
  ctx.font = "800 13px Montserrat, sans-serif";
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.fillText(String(num), 9, 26);
  ctx.restore();
}
function drawFrame(t) {
  const u = clamp01(t / dur);
  const bg = ctx.createLinearGradient(0, 0, 0, 1920);
  bg.addColorStop(0, "#0b1a2a"); bg.addColorStop(1, "#122a3f");
  ctx.fillStyle = bg; ctx.fillRect(0, 0, 1080, 1920);

  // Camera starts zoomed on Sock #33 (rows=4, cols=16 -> index (row 1, col 7)) then zooms out to full 64 board
  const zoomOut = easeInOutCubic(clamp01((u - 0.14) / 0.26));
  const targetX = 48 + 6 * 61.5 + 22; // col 6 -> label 33 visually centered
  const targetY = 605 + 1 * 185 + 75;
  const camS = 3.2 - zoomOut * 2.15;
  const focusX = targetX + (540 - targetX) * zoomOut;
  const focusY = targetY + (960 - targetY) * zoomOut;

  ctx.save();
  ctx.translate(540, 960);
  ctx.scale(camS, camS);
  ctx.translate(-focusX, -focusY);

  // Pegboard panel
  ctx.fillStyle = "#dbe4ec";
  ctx.strokeStyle = "#94a3b8";
  ctx.lineWidth = 6;
  ctx.beginPath(); ctx.roundRect(22, 575, 1036, 770, 14); ctx.fill(); ctx.stroke();

  // Peg holes grid
  ctx.fillStyle = "#94a3b8";
  for (let gx = 46; gx < 1040; gx += 34) {
    for (let gy = 595; gy < 1330; gy += 34) {
      ctx.beginPath(); ctx.arc(gx, gy, 3.2, 0, Math.PI * 2); ctx.fill();
    }
  }

  const hl33 = clamp01((u - 0.45) * 4);
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 16; c++) {
      let num = r * 16 + c + 1;
      const isTarget = (r === 1 && c === 6);
      if (isTarget) num = 33;
      else if (num === 33) num = 23;
      drawSock(ctx, 46 + c * 61.5, 608 + r * 184, 44, 152, num, isTarget, hl33);
    }
  }

  // Mosquito release box below board
  ctx.fillStyle = "#926c3b";
  ctx.beginPath(); ctx.roundRect(435, 1430, 210, 130, 10); ctx.fill();
  ctx.fillStyle = "#0f172a"; ctx.fillRect(465, 1455, 150, 80);

  // Swarm flying from release box onto sock #33
  const swarmFly = clamp01((u - 0.28) / 0.35);
  if (swarmFly > 0) {
    for (const m of swarm) {
      const mx = m.sx + (m.tx - m.sx) * easeOutCubic(swarmFly) + Math.sin(t * 7 + m.ph) * 8;
      const my = m.sy + (m.ty - m.sy) * easeOutCubic(swarmFly) + Math.cos(t * 6 + m.ph) * 8;
      drawMosquito(ctx, mx, my, m.ang + Math.sin(t * 4 + m.ph) * 0.2, m.sc, t * 46 + m.ph, 0, 0);
    }
  }
  ctx.restore();

  // Giant "×100" badge beside sock #33
  const badgeP = clamp01((u - 0.66) * 5);
  if (badgeP > 0) {
    const bs = easeOutBack(badgeP);
    ctx.save();
    ctx.translate(690, 880); ctx.scale(bs, bs);
    ctx.fillStyle = "rgba(15, 23, 42, 0.90)";
    ctx.strokeStyle = "rgba(250, 204, 21, 0.65)";
    ctx.lineWidth = 4;
    ctx.beginPath(); ctx.roundRect(-165, -72, 330, 144, 28); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#facc15";
    ctx.font = "900 92px Montserrat, sans-serif";
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText("×100", 0, 4);
    ctx.restore();
  }
  drawTopScrim(ctx);
}
"""

    if scene_id == "sc05":
        return r"""
const rand = mulberry32(505);
const nodes = Array.from({ length: 28 }, () => ({ x: 60 + rand() * 960, y: 380 + rand() * 1400 }));
const edges = [];
for (let i = 0; i < nodes.length; i++) {
  for (let j = i + 1; j < nodes.length; j++) {
    const d = Math.hypot(nodes[i].x - nodes[j].x, nodes[i].y - nodes[j].y);
    if (d < 310) edges.push([nodes[i], nodes[j]]);
  }
}
const pores = [
  { x: 220, y: 740, hx: 490, hy: 360 },
  { x: 350, y: 1020, hx: 640, hy: 620 },
  { x: 480, y: 1310, hx: 810, hy: 890 },
  { x: 310, y: 1560, hx: 600, hy: 1180 },
];
const drops = [
  { x: 540, y: 760, r: 46 }, { x: 890, y: 880, r: 42 }, { x: 290, y: 1090, r: 48 },
  { x: 660, y: 1140, r: 52 }, { x: 840, y: 1330, r: 44 }, { x: 340, y: 1620, r: 50 },
  { x: 700, y: 1580, r: 46 },
];
function drawFrame(t) {
  const u = clamp01(t / dur);
  const bg = ctx.createRadialGradient(560, 1020, 80, 560, 1020, 1100);
  bg.addColorStop(0, "#d89268"); bg.addColorStop(0.6, "#b46c47"); bg.addColorStop(1, "#5c2f1b");
  ctx.fillStyle = bg; ctx.fillRect(0, 0, 1080, 1920);

  ctx.save();
  const z = 1.0 + u * 0.08;
  ctx.translate(540, 1040); ctx.scale(z, z); ctx.translate(-540, -1040);

  // Organic dermis mesh
  ctx.strokeStyle = "rgba(74, 34, 18, 0.36)";
  ctx.lineWidth = 2.6;
  for (const [a, b] of edges) {
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
  }

  // Pores & curved hair shafts
  for (const p of pores) {
    const pg = ctx.createRadialGradient(p.x, p.y, 6, p.x, p.y, 34);
    pg.addColorStop(0, "#240d06"); pg.addColorStop(0.55, "#6b2f1a"); pg.addColorStop(1, "rgba(107,47,26,0)");
    ctx.fillStyle = pg; ctx.beginPath(); ctx.arc(p.x, p.y, 34, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#1c0b05"; ctx.lineWidth = 9; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(p.x, p.y);
    ctx.quadraticCurveTo((p.x + p.hx) * 0.5 + 30, (p.y + p.hy) * 0.5 + 15, p.hx, p.hy);
    ctx.stroke();
  }

  // Glossy golden sebum droplets emerging
  for (let i = 0; i < drops.length; i++) {
    const d = drops[i];
    const pop = easeOutBack(clamp01((u - i * 0.08) * 3.5));
    if (pop <= 0) continue;
    const rad = d.r * pop * (1 + 0.04 * Math.sin(t * 4 + i));
    ctx.fillStyle = "rgba(40, 15, 0, 0.32)";
    ctx.beginPath(); ctx.ellipse(d.x + 4, d.y + rad * 0.72, rad * 0.9, rad * 0.32, 0, 0, Math.PI * 2); ctx.fill();
    const dg = ctx.createRadialGradient(d.x - rad * 0.3, d.y - rad * 0.3, rad * 0.1, d.x, d.y, rad);
    dg.addColorStop(0, "#fef9c3");
    dg.addColorStop(0.42, "#facc15");
    dg.addColorStop(0.85, "#ca8a04");
    dg.addColorStop(1, "#713f12");
    ctx.fillStyle = dg; ctx.beginPath(); ctx.arc(d.x, d.y, rad, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();
  drawTopScrim(ctx);
}
"""

    if scene_id == "sc06":
        return r"""
const rand = mulberry32(606);
const nodes = Array.from({ length: 28 }, () => ({ x: 60 + rand() * 960, y: 380 + rand() * 1400 }));
const edges = [];
for (let i = 0; i < nodes.length; i++) {
  for (let j = i + 1; j < nodes.length; j++) {
    if (Math.hypot(nodes[i].x - nodes[j].x, nodes[i].y - nodes[j].y) < 310) edges.push([nodes[i], nodes[j]]);
  }
}
const pores = [
  { x: 220, y: 740, hx: 490, hy: 360 },
  { x: 350, y: 1020, hx: 640, hy: 620 },
  { x: 480, y: 1310, hx: 810, hy: 890 },
  { x: 310, y: 1560, hx: 600, hy: 1180 },
];
const bacteria = [
  { x: 240, y: 690, dx: 45, dy: 25, ang: -0.25, ph: 0.2 },
  { x: 690, y: 640, dx: -35, dy: 20, ang: 0.15, ph: 1.5 },
  { x: 870, y: 860, dx: -40, dy: -20, ang: 0.3, ph: 2.8 },
  { x: 370, y: 990, dx: 35, dy: -20, ang: -0.1, ph: 4.1 },
  { x: 750, y: 1020, dx: -30, dy: 25, ang: -0.2, ph: 0.9 },
  { x: 240, y: 1280, dx: 40, dy: -15, ang: 0.25, ph: 3.3 },
  { x: 560, y: 1320, dx: -20, dy: -25, ang: 0.12, ph: 2.1 },
  { x: 840, y: 1290, dx: -45, dy: -15, ang: -0.28, ph: 5.0 },
];
function drawBacterium(ctx, x, y, ang, t, ph) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(ang + Math.sin(t * 3 + ph) * 0.08);
  // 20 vibrating cilia around perimeter
  ctx.strokeStyle = "#86efac";
  ctx.lineWidth = 2.4;
  ctx.lineCap = "round";
  for (let c = 0; c < 20; c++) {
    const a = (c / 20) * Math.PI * 2;
    const rx0 = Math.cos(a) * 86, ry0 = Math.sin(a) * 46;
    const wag = Math.sin(t * 14 + c + ph) * 5;
    const rx1 = Math.cos(a) * 108 + wag * Math.sin(a), ry1 = Math.sin(a) * 62 - wag * Math.cos(a);
    ctx.beginPath(); ctx.moveTo(rx0, ry0); ctx.lineTo(rx1, ry1); ctx.stroke();
  }
  // 3D emerald green body
  ctx.fillStyle = "rgba(0, 20, 10, 0.35)";
  ctx.beginPath(); ctx.ellipse(4, 10, 90, 50, 0, 0, Math.PI * 2); ctx.fill();
  const bg = ctx.createRadialGradient(-24, -14, 8, 0, 0, 92);
  bg.addColorStop(0, "#dcfce7");
  bg.addColorStop(0.35, "#34d399");
  bg.addColorStop(0.85, "#059669");
  bg.addColorStop(1, "#064e3b");
  ctx.fillStyle = bg;
  ctx.strokeStyle = "#065f46"; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.ellipse(0, 0, 88, 48, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  // Gloss highlight + organelle dots
  ctx.fillStyle = "rgba(255,255,255,0.45)";
  ctx.beginPath(); ctx.ellipse(-26, -18, 34, 11, -0.2, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "rgba(6, 78, 59, 0.55)";
  for (const [ox, oy, or] of [[-18, 6, 7], [14, -4, 6], [28, 10, 5], [0, 14, 5.5]]) {
    ctx.beginPath(); ctx.arc(ox, oy, or, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();
}
function drawFrame(t) {
  const u = clamp01(t / dur);
  const bg = ctx.createRadialGradient(540, 1020, 80, 540, 1020, 1100);
  bg.addColorStop(0, "#d89268"); bg.addColorStop(0.6, "#b46c47"); bg.addColorStop(1, "#5c2f1b");
  ctx.fillStyle = bg; ctx.fillRect(0, 0, 1080, 1920);
  ctx.strokeStyle = "rgba(74, 34, 18, 0.34)"; ctx.lineWidth = 2.4;
  for (const [a, b] of edges) { ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); }

  for (const p of pores) {
    const pg = ctx.createRadialGradient(p.x, p.y, 6, p.x, p.y, 34);
    pg.addColorStop(0, "#240d06"); pg.addColorStop(0.55, "#6b2f1a"); pg.addColorStop(1, "rgba(107,47,26,0)");
    ctx.fillStyle = pg; ctx.beginPath(); ctx.arc(p.x, p.y, 34, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#1c0b05"; ctx.lineWidth = 9; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(p.x, p.y);
    ctx.quadraticCurveTo((p.x + p.hx) * 0.5 + 30, (p.y + p.hy) * 0.5 + 15, p.hx, p.hy);
    ctx.stroke();
  }

  // Golden oil drops shrinking as bacteria consume them, replaced by purple odor plumes
  const eatP = clamp01((u - 0.12) / 0.65);
  for (const b of bacteria) {
    const gx = b.x + b.dx, gy = b.y + b.dy;
    const dr = 42 * (1 - eatP * 0.78);
    if (dr > 6) {
      const dg = ctx.createRadialGradient(gx - 8, gy - 8, 3, gx, gy, dr);
      dg.addColorStop(0, "#fef9c3"); dg.addColorStop(0.5, "#facc15"); dg.addColorStop(1, "#854d0e");
      ctx.fillStyle = dg; ctx.beginPath(); ctx.arc(gx, gy, dr, 0, Math.PI * 2); ctx.fill();
    }
    const bx = b.x + b.dx * easeOutCubic(eatP);
    const by = b.y + b.dy * easeOutCubic(eatP);
    drawBacterium(ctx, bx, by, b.ang, t, b.ph);
    drawSmokePlume(ctx, bx, by - 40, 310, t, b.ph, "192, 132, 252", eatP * 0.85);
  }
  drawTopScrim(ctx);
}
"""

    if scene_id == "sc07":
        return r"""
function drawFrame(t) {
  const u = clamp01(t / dur);
  const bg = ctx.createRadialGradient(540, 980, 40, 540, 980, 920);
  bg.addColorStop(0, "#12344d"); bg.addColorStop(0.55, "#071828"); bg.addColorStop(1, "#02060e");
  ctx.fillStyle = bg; ctx.fillRect(0, 0, 1080, 1920);

  // Subtle radar pulses radiating from sock target below
  for (let k = 0; k < 3; k++) {
    const rp = (u * 2.2 + k * 0.33) % 1;
    ctx.strokeStyle = `rgba(56, 189, 248, ${(1 - rp) * 0.35})`;
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(540, 940, 160 + rp * 420, 0, Math.PI * 2);
    ctx.stroke();
  }

  // Scientists block part of smell sensors mid-scene ("bloquearon parte del olfato")
  const blockP = clamp01((u - 0.32) / 0.25);
  const antGlow = 1.0 - blockP * 0.62 + 0.12 * Math.sin(t * 10);

  // Large top-down anatomical mosquito rotated pointing up
  drawMosquito(ctx, 540, 980 + Math.sin(t * 3) * 14, -Math.PI / 2, 7.6, t * 52, 0, antGlow);

  // Red disable slash on right antenna receptor cluster when blocked
  if (blockP > 0.1) {
    ctx.save();
    ctx.globalAlpha = blockP * 0.9;
    ctx.strokeStyle = "#ef4444";
    ctx.lineWidth = 10;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(575, 675); ctx.lineTo(665, 735);
    ctx.moveTo(665, 675); ctx.lineTo(575, 735);
    ctx.stroke();
    ctx.restore();
  }
  drawTopScrim(ctx);
}
"""

    if scene_id == "sc08":
        return r"""
function drawTwin(ctx, x, flip) {
  ctx.save();
  ctx.translate(x, 1520);
  ctx.scale(flip, 1);
  // Legs
  ctx.fillStyle = "#18181b";
  ctx.beginPath(); ctx.roundRect(-42, -310, 84, 310, 18); ctx.fill();
  ctx.fillStyle = "#09090b";
  ctx.beginPath(); ctx.roundRect(-42, -24, 96, 26, 12); ctx.fill();
  // Teal torso shirt with side highlight
  const tg = ctx.createLinearGradient(-56, -610, 56, -610);
  tg.addColorStop(0, "#0d9488"); tg.addColorStop(0.55, "#2dd4bf"); tg.addColorStop(1, "#5eead4");
  ctx.fillStyle = tg;
  ctx.beginPath(); ctx.roundRect(-58, -610, 116, 310, 44); ctx.fill();
  // Arm
  ctx.fillStyle = "#d2966c";
  ctx.beginPath(); ctx.roundRect(-24, -460, 42, 180, 20); ctx.fill();
  ctx.fillStyle = "#0f766e";
  ctx.beginPath(); ctx.roundRect(-28, -575, 48, 130, 22); ctx.fill();
  // Neck & Head profile
  ctx.fillStyle = "#b97f57"; ctx.fillRect(-16, -665, 32, 62);
  const hg = ctx.createRadialGradient(8, -735, 10, 0, -730, 68);
  hg.addColorStop(0, "#e3ad82"); hg.addColorStop(1, "#9a5f3c");
  ctx.fillStyle = hg;
  ctx.beginPath(); ctx.arc(0, -735, 58, 0, Math.PI * 2); ctx.fill();
  // Nose profile
  ctx.beginPath(); ctx.moveTo(52, -745); ctx.lineTo(72, -724); ctx.lineTo(52, -714); ctx.fill();
  // Ear & eye
  ctx.fillStyle = "#7c4728"; ctx.beginPath(); ctx.ellipse(-16, -730, 10, 16, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#18181b"; ctx.beginPath(); ctx.arc(32, -745, 4.5, 0, Math.PI * 2); ctx.fill();
  // Hair cap
  ctx.fillStyle = "#18181b";
  ctx.beginPath(); ctx.arc(-4, -744, 59, Math.PI * 0.88, Math.PI * 1.92); ctx.lineTo(-42, -730); ctx.closePath(); ctx.fill();
  ctx.restore();
}
function drawFrame(t) {
  const u = clamp01(t / dur);
  const bg = ctx.createLinearGradient(0, 0, 0, 1920);
  bg.addColorStop(0, "#0b0718"); bg.addColorStop(0.5, "#1f123b"); bg.addColorStop(1, "#130b24");
  ctx.fillStyle = bg; ctx.fillRect(0, 0, 1080, 1920);

  // Identical glowing violet + cyan scent flames on both twins
  for (const tx of [235, 845]) {
    drawSmokePlume(ctx, tx, 1340, 680, t, tx, "168, 85, 247", 0.78);
    drawSmokePlume(ctx, tx, 1280, 560, t + 0.5, tx + 3, "56, 189, 248", 0.45);
  }
  drawTwin(ctx, 235, 1);
  drawTwin(ctx, 845, -1);

  // DNA double helix glowing between twins when mentioning genes
  const dnaA = clamp01((u - 0.35) * 3.5);
  if (dnaA > 0) {
    ctx.save();
    ctx.globalAlpha = dnaA * 0.92;
    const cy0 = 760, ch = 560;
    for (let s = 0; s <= 18; s++) {
      const f = s / 18;
      const y = cy0 + f * ch;
      const ang = f * Math.PI * 3.2 + t * 2.5;
      const x1 = 540 + Math.sin(ang) * 74;
      const x2 = 540 - Math.sin(ang) * 74;
      ctx.strokeStyle = "rgba(192, 132, 252, 0.55)";
      ctx.lineWidth = 4;
      ctx.beginPath(); ctx.moveTo(x1, y); ctx.lineTo(x2, y); ctx.stroke();
      ctx.fillStyle = "#38bdf8"; ctx.beginPath(); ctx.arc(x1, y, 8, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#f472b6"; ctx.beginPath(); ctx.arc(x2, y, 8, 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
  }
  drawTopScrim(ctx);
}
"""

    if scene_id == "sc09":
        return r"""
const rand = mulberry32(909);
const soaps = [
  { x: 48,  col1: "#fb7185", col2: "#be185d", bugs: 14, label: "FLORAL" },
  { x: 292, col1: "#60a5fa", col2: "#1d4ed8", bugs: 14, label: "BRISA" },
  { x: 536, col1: "#a3e635", col2: "#4d7c0f", bugs: 13, label: "MENTA" },
  { x: 780, col1: "#fef3c7", col2: "#d6d3d1", bugs: 0,  label: "COCO", specks: true },
];
const soapBugs = soaps.map((s, si) => Array.from({ length: s.bugs }, () => ({
  dx: 24 + rand() * 170, dy: -28 + rand() * 74, ang: (rand() - 0.5) * 3.1, sc: 0.56 + rand() * 0.35, ph: rand() * 6.28, si
})));
function drawSoapBar(ctx, x, y, w, h, s) {
  ctx.save();
  ctx.fillStyle = "rgba(15, 23, 42, 0.25)";
  ctx.beginPath(); ctx.ellipse(x + w / 2, y + h + 4, w * 0.48, 12, 0, 0, Math.PI * 2); ctx.fill();
  const g = ctx.createLinearGradient(x, y, x, y + h);
  g.addColorStop(0, "#ffffff");
  g.addColorStop(0.22, s.col1);
  g.addColorStop(1, s.col2);
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.roundRect(x, y, w, h, 42); ctx.fill();
  // Specular highlight
  ctx.fillStyle = "rgba(255,255,255,0.45)";
  ctx.beginPath(); ctx.ellipse(x + w * 0.36, y + 26, w * 0.24, 11, -0.1, 0, Math.PI * 2); ctx.fill();
  if (s.specks) {
    const r2 = mulberry32(991);
    ctx.fillStyle = "rgba(120, 80, 40, 0.45)";
    for (let k = 0; k < 35; k++) {
      ctx.beginPath(); ctx.arc(x + 22 + r2() * (w - 44), y + 18 + r2() * (h - 36), 2.2, 0, Math.PI * 2); ctx.fill();
    }
  }
  ctx.restore();
}
function drawFrame(t) {
  const u = clamp01(t / dur);
  // Bright bathroom tiles background
  const bg = ctx.createLinearGradient(0, 0, 0, 1250);
  bg.addColorStop(0, "#e0f2fe"); bg.addColorStop(0.6, "#ffffff"); bg.addColorStop(1, "#bae6fd");
  ctx.fillStyle = bg; ctx.fillRect(0, 0, 1080, 1160);
  ctx.strokeStyle = "rgba(148, 163, 184, 0.24)";
  ctx.lineWidth = 3;
  for (let tx = 0; tx < 1080; tx += 155) { ctx.beginPath(); ctx.moveTo(tx, 0); ctx.lineTo(tx, 1160); ctx.stroke(); }
  for (let ty = 120; ty < 1160; ty += 155) { ctx.beginPath(); ctx.moveTo(0, ty); ctx.lineTo(1080, ty); ctx.stroke(); }

  // Lower wall & wooden counter shelf
  ctx.fillStyle = "#4b6b7a"; ctx.fillRect(0, 1185, 1080, 740);
  const shG = ctx.createLinearGradient(0, 1110, 0, 1190);
  shG.addColorStop(0, "#d99b52"); shG.addColorStop(0.5, "#b46e2a"); shG.addColorStop(1, "#6b380f");
  ctx.fillStyle = shG; ctx.fillRect(0, 1112, 1080, 78);

  // Clean coconut halo appearing at u > 0.58 ("solo el de coco")
  const cocoP = clamp01((u - 0.56) * 4);
  if (cocoP > 0) {
    const cg = ctx.createRadialGradient(895, 1045, 25, 895, 1045, 210);
    cg.addColorStop(0, `rgba(56, 189, 248, ${0.42 * cocoP})`);
    cg.addColorStop(1, "rgba(56, 189, 248, 0)");
    ctx.fillStyle = cg; ctx.beginPath(); ctx.arc(895, 1045, 210, 0, Math.PI * 2); ctx.fill();
  }

  for (let i = 0; i < soaps.length; i++) {
    const pop = easeOutBack(clamp01((u - i * 0.09) * 4.5));
    if (pop <= 0) continue;
    const s = soaps[i];
    const sy = 990 + (1 - pop) * -120;
    drawSoapBar(ctx, s.x, sy, 232, 122, s);
    // Label pill under counter edge
    ctx.fillStyle = (i === 3 && cocoP > 0) ? "#0f172a" : "rgba(15,23,42,0.75)";
    ctx.beginPath(); ctx.roundRect(s.x + 36, 1218, 160, 44, 16); ctx.fill();
    ctx.fillStyle = (i === 3) ? "#fde047" : "#f1f5f9";
    ctx.font = "800 24px Montserrat, sans-serif";
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(s.label, s.x + 116, 1240);
  }

  // Mosquitoes flocking ONLY onto first 3 soaps
  const bugA = clamp01((u - 0.25) * 4);
  if (bugA > 0) {
    for (let si = 0; si < 3; si++) {
      for (const m of soapBugs[si]) {
        const mx = soaps[si].x + m.dx + Math.sin(t * 7 + m.ph) * 6;
        const my = 990 + m.dy + Math.cos(t * 6 + m.ph) * 6;
        drawMosquito(ctx, mx, my, m.ang, m.sc * bugA, t * 44 + m.ph, 0, 0);
      }
    }
  }
  drawTopScrim(ctx);
}
"""

    if scene_id == "sc10":
        return r"""
const shirts = [
  { x: 118, col1: "#22c55e", col2: "#15803d", target: false },
  { x: 325, col1: "#ef4444", col2: "#991b1b", target: true, at: 0.38 },
  { x: 540, col1: "#f8fafc", col2: "#cbd5e1", target: false },
  { x: 755, col1: "#fb923c", col2: "#c2410c", target: true, at: 0.56 },
  { x: 962, col1: "#27272a", col2: "#09090b", target: true, at: 0.72 },
];
function drawShirt(ctx, x, y, col1, col2, alpha, sway, scale) {
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.translate(x, y);
  ctx.rotate(sway);
  ctx.scale(scale, scale);

  const g = ctx.createLinearGradient(-95, 0, 95, 0);
  g.addColorStop(0, col2); g.addColorStop(0.45, col1); g.addColorStop(1, col2);
  ctx.fillStyle = g;
  ctx.strokeStyle = "rgba(0,0,0,0.32)";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(-42, 0);
  ctx.quadraticCurveTo(0, 18, 42, 0);
  ctx.lineTo(125, 32);
  ctx.lineTo(108, 108);
  ctx.lineTo(78, 96);
  ctx.lineTo(86, 265);
  ctx.lineTo(-86, 265);
  ctx.lineTo(-78, 96);
  ctx.lineTo(-108, 108);
  ctx.lineTo(-125, 32);
  ctx.closePath();
  ctx.fill(); ctx.stroke();

  // Fabric fold vertical creases
  ctx.strokeStyle = "rgba(0,0,0,0.18)";
  ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(-30, 52); ctx.quadraticCurveTo(-24, 150, -32, 235); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(28, 52); ctx.quadraticCurveTo(22, 150, 30, 235); ctx.stroke();

  // Two wooden clothespins
  ctx.fillStyle = "#d99b52";
  ctx.fillRect(-52, -22, 14, 34);
  ctx.fillRect(38, -22, 14, 34);
  ctx.restore();
}
function drawFrame(t) {
  const u = clamp01(t / dur);
  const bg = ctx.createLinearGradient(0, 0, 0, 1920);
  bg.addColorStop(0, "#190d2e");
  bg.addColorStop(0.28, "#4c1d4b");
  bg.addColorStop(0.58, "#b84a62");
  bg.addColorStop(0.80, "#f59e6b");
  bg.addColorStop(1, "#1e1635");
  ctx.fillStyle = bg; ctx.fillRect(0, 0, 1080, 1920);

  // Dark terrace wall bottom
  ctx.fillStyle = "#1c1433"; ctx.fillRect(0, 1445, 1080, 480);

  // Soft sunset glow on horizon
  const sg = ctx.createRadialGradient(540, 1440, 30, 540, 1440, 560);
  sg.addColorStop(0, "rgba(254, 240, 138, 0.72)");
  sg.addColorStop(1, "rgba(254, 240, 138, 0)");
  ctx.fillStyle = sg; ctx.beginPath(); ctx.arc(540, 1440, 560, 0, Math.PI * 2); ctx.fill();

  // Clothesline sagging cable
  ctx.strokeStyle = "#f1f5f9";
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.moveTo(-20, 745);
  ctx.quadraticCurveTo(540, 815, 1100, 745);
  ctx.stroke();

  const filterStart = clamp01((u - 0.34) * 3.5);
  for (let i = 0; i < shirts.length; i++) {
    const sh = shirts[i];
    const lineY = 745 + 35 * Math.sin((sh.x / 1080) * Math.PI);
    const sway = Math.sin(t * 2.2 + i * 1.1) * 0.035;
    let alpha = 1.0;
    let sc = 1.0;
    if (!sh.target) {
      alpha = 1.0 - filterStart * 0.65;
    } else if (u > sh.at) {
      const pop = easeOutBack(clamp01((u - sh.at) * 5));
      sc = 1.0 + 0.08 * Math.min(1, pop);
    }
    drawShirt(ctx, sh.x, lineY + 12, sh.col1, sh.col2, alpha, sway, sc);
    if (sh.target && u > sh.at) {
      drawMosquito(ctx, sh.x - 28 + Math.sin(t * 7 + i) * 10, lineY + 125 + Math.cos(t * 6) * 8, 0.3, 0.75, t * 44, 0, 0);
      drawMosquito(ctx, sh.x + 32 + Math.cos(t * 6 + i) * 10, lineY + 165 + Math.sin(t * 5) * 8, -0.4, 0.72, t * 46, 0, 0);
    }
  }
  drawTopScrim(ctx);
}
"""

    # sc11: Closing magnet scene over the two arms on wood
    return r"""
const rand = mulberry32(1111);
const swarm = Array.from({ length: 30 }, () => ({
  bx: 160 + rand() * 780, by: 1210 + (rand() - 0.5) * 180, ang: (rand() - 0.5) * 3.1, sc: 0.68 + rand() * 0.55, ph: rand() * 6.28
}));
function drawHorseshoeMagnet(ctx, cx, cy, scale) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(scale, scale);

  // Soft shadow
  ctx.strokeStyle = "rgba(0,0,0,0.45)";
  ctx.lineWidth = 66;
  ctx.beginPath();
  ctx.arc(4, 12, 108, Math.PI, 0, false);
  ctx.moveTo(-104, 12); ctx.lineTo(-104, 122);
  ctx.moveTo(112, 12); ctx.lineTo(112, 122);
  ctx.stroke();

  // Red horseshoe arch
  const mg = ctx.createLinearGradient(-130, -120, 130, 80);
  mg.addColorStop(0, "#f87171"); mg.addColorStop(0.5, "#dc2626"); mg.addColorStop(1, "#991b1b");
  ctx.strokeStyle = mg;
  ctx.lineWidth = 62;
  ctx.lineCap = "butt";
  ctx.beginPath();
  ctx.arc(0, 0, 108, Math.PI, 0, false);
  ctx.moveTo(-108, 0); ctx.lineTo(-108, 60);
  ctx.moveTo(108, 0); ctx.lineTo(108, 60);
  ctx.stroke();

  // Specular highlight curve on magnet arch
  ctx.strokeStyle = "rgba(255,255,255,0.45)";
  ctx.lineWidth = 10;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.arc(0, 0, 122, Math.PI * 1.15, Math.PI * 1.48, false);
  ctx.stroke();

  // Silver steel poles
  for (const sx of [-139, 77]) {
    const pg = ctx.createLinearGradient(sx, 60, sx + 62, 60);
    pg.addColorStop(0, "#94a3b8"); pg.addColorStop(0.45, "#f8fafc"); pg.addColorStop(1, "#475569");
    ctx.fillStyle = pg;
    ctx.fillRect(sx, 60, 62, 58);
  }
  ctx.restore();
}
function drawFrame(t) {
  const u = clamp01(t / dur);
  drawWoodPlanks(ctx, 1080, 1920, 11);
  drawHumanArm(ctx, 680, 86, { hasWatch: true, xStart: 120, xEnd: 980 }, 201);
  drawHumanArm(ctx, 1250, 90, { hasBracelet: true, xStart: 120, xEnd: 980 }, 202);
  drawSugarCrystals(ctx, 560, 640, t, 303, 0.9);

  // Violet rising odor smoke on lower arm
  for (let k = 0; k < 6; k++) {
    drawSmokePlume(ctx, 190 + k * 140, 1275, 290, t, k + 2, "168, 85, 247", 0.85);
  }
  for (const m of swarm) {
    const mx = m.bx + Math.sin(t * 5 + m.ph) * 20;
    const my = m.by + Math.cos(t * 4.5 + m.ph) * 14;
    drawMosquito(ctx, mx, my, m.ang, m.sc, t * 44 + m.ph, 0.35, 0);
  }

  // Magnet descending with glowing pink/purple concentric magnetic waves
  const magP = easeOutBack(clamp01((u - 0.14) * 3.8));
  if (magP > 0) {
    const my = 915 - (1 - Math.min(1, magP)) * 220;
    for (let w = 0; w < 3; w++) {
      const wp = (t * 0.9 + w * 0.33) % 1;
      ctx.strokeStyle = `rgba(244, 114, 182, ${(1 - wp) * 0.72})`;
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.ellipse(540, my + 125, 110 + wp * 210, 26 + wp * 52, 0, 0, Math.PI * 2);
      ctx.stroke();
    }
    drawHorseshoeMagnet(ctx, 540, my, 1.05);
  }
  drawTopScrim(ctx);
}
"""
