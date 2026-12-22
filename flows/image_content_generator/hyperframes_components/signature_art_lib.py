"""EnigmaIQ Atelier 2D — Rich Curved Canvas2D Vector Art Library (zero 3D blocks, zero UI cards)."""

SIGNATURE_ART_LIB_JS = r"""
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

function drawTopScrim(ctx) {
  const g = ctx.createLinearGradient(0, 0, 0, 440);
  g.addColorStop(0, "rgba(5, 8, 18, 0.88)");
  g.addColorStop(0.65, "rgba(5, 8, 18, 0.42)");
  g.addColorStop(1, "rgba(5, 8, 18, 0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 1080, 440);
}

function drawWoodFloorAndWall(ctx, wallTop, wallBot, floorY, seed, accentGlow) {
  const rand = mulberry32(seed);
  const wg = ctx.createLinearGradient(0, 0, 0, floorY);
  wg.addColorStop(0, wallTop); wg.addColorStop(1, wallBot);
  ctx.fillStyle = wg; ctx.fillRect(0, 0, 1080, floorY);

  // Subtle vertical wallpaper/paneling seams
  ctx.strokeStyle = "rgba(255,255,255,0.035)"; ctx.lineWidth = 2;
  for (let x = 90; x < 1080; x += 120) {
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, floorY); ctx.stroke();
  }
  if (accentGlow) {
    const ag = ctx.createRadialGradient(540, floorY * 0.62, 40, 540, floorY * 0.62, 620);
    ag.addColorStop(0, accentGlow); ag.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = ag; ctx.fillRect(0, 0, 1080, floorY);
  }

  // Baseboard molding
  ctx.fillStyle = "#1e293b"; ctx.fillRect(0, floorY - 36, 1080, 36);
  ctx.fillStyle = "rgba(255,255,255,0.12)"; ctx.fillRect(0, floorY - 36, 1080, 3);

  // Rich oak wood plank floor
  const fg = ctx.createLinearGradient(0, floorY, 0, 1920);
  fg.addColorStop(0, "#7c4521"); fg.addColorStop(0.5, "#5a2f14"); fg.addColorStop(1, "#2a1407");
  ctx.fillStyle = fg; ctx.fillRect(0, floorY, 1080, 1920 - floorY);
  ctx.strokeStyle = "rgba(25, 10, 2, 0.45)"; ctx.lineWidth = 2.5;
  for (let r = 1; r < 7; r++) {
    const py = floorY + r * ((1920 - floorY) / 7);
    ctx.beginPath(); ctx.moveTo(0, py); ctx.lineTo(1080, py); ctx.stroke();
  }
  ctx.strokeStyle = "rgba(35, 15, 4, 0.28)"; ctx.lineWidth = 1.6;
  for (let k = 0; k < 22; k++) {
    const gy = floorY + 12 + rand() * (1920 - floorY - 24);
    ctx.beginPath(); ctx.moveTo(0, gy);
    ctx.bezierCurveTo(360, gy + (rand() - 0.5) * 14, 720, gy + (rand() - 0.5) * 14, 1080, gy);
    ctx.stroke();
  }
}

function drawTileKitchenWall(ctx, floorY, seed) {
  const wg = ctx.createLinearGradient(0, 0, 0, floorY);
  wg.addColorStop(0, "#0c1b2e"); wg.addColorStop(0.65, "#19334d"); wg.addColorStop(1, "#264766");
  ctx.fillStyle = wg; ctx.fillRect(0, 0, 1080, floorY);

  // Subtle tile grid
  ctx.strokeStyle = "rgba(186, 230, 253, 0.08)"; ctx.lineWidth = 2.5;
  for (let x = 0; x < 1080; x += 135) { ctx.beginPath(); ctx.moveTo(x, 360); ctx.lineTo(x, floorY); ctx.stroke(); }
  for (let y = 360; y < floorY; y += 110) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(1080, y); ctx.stroke(); }

  const fg = ctx.createLinearGradient(0, floorY, 0, 1920);
  fg.addColorStop(0, "#334155"); fg.addColorStop(1, "#0f172a");
  ctx.fillStyle = fg; ctx.fillRect(0, floorY, 1080, 1920 - floorY);
}

function drawVectorDoorway(ctx, x, y, w, h, openRatio, innerBgCol, lightSpillCol) {
  ctx.save();
  // Door casing molding
  ctx.fillStyle = "#334155";
  ctx.beginPath(); ctx.roundRect(x - 22, y - 22, w + 44, h + 22, [14, 14, 0, 0]); ctx.fill();
  ctx.strokeStyle = "rgba(255,255,255,0.16)"; ctx.lineWidth = 3; ctx.stroke();

  // Inner threshold opening
  ctx.fillStyle = innerBgCol || "#091122";
  ctx.fillRect(x, y, w, h);

  // Light spill onto floor when open
  if (openRatio > 0.05 && lightSpillCol) {
    const lg = ctx.createLinearGradient(x, y + h, x, y + h + 320);
    lg.addColorStop(0, lightSpillCol); lg.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = lg;
    ctx.beginPath();
    ctx.moveTo(x, y + h);
    ctx.lineTo(x + w, y + h);
    ctx.lineTo(x + w + 140 * openRatio, y + h + 300);
    ctx.lineTo(x - 140 * openRatio, y + h + 300);
    ctx.closePath();
    ctx.fill();
  }

  // Swinging perspective wooden door leaf
  const leafW = Math.max(18, w * (1 - openRatio * 0.84));
  const slant = openRatio * 34;
  const dg = ctx.createLinearGradient(x, y, x + leafW, y);
  dg.addColorStop(0, "#b45309"); dg.addColorStop(0.55, "#d97706"); dg.addColorStop(1, "#78350f");
  ctx.fillStyle = dg;
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(x + leafW, y + slant);
  ctx.lineTo(x + leafW, y + h - slant * 0.6);
  ctx.lineTo(x, y + h);
  ctx.closePath();
  ctx.fill();

  // Recessed wood panels on door leaf
  if (leafW > 55) {
    ctx.strokeStyle = "rgba(69, 26, 3, 0.55)"; ctx.lineWidth = 3.5;
    ctx.strokeRect(x + leafW * 0.18, y + h * 0.12, leafW * 0.62, h * 0.32);
    ctx.strokeRect(x + leafW * 0.18, y + h * 0.54, leafW * 0.62, h * 0.32);
  }
  // Brass doorknob
  ctx.fillStyle = "#fde047";
  ctx.beginPath(); ctx.arc(x + leafW - 14, y + h * 0.54, 9, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

function drawVectorCharacter(ctx, x, y, scale, opts) {
  const {
    shirt1 = "#38bdf8", shirt2 = "#0369a1", pantCol = "#1e293b",
    facing = 1, walkPhase = 0, expr = "determined", armPose = "walk",
    carryBoxCol = null, glowAura = null
  } = opts || {};

  ctx.save();
  ctx.translate(x, y);
  ctx.scale(scale * facing, scale);

  if (glowAura) {
    const ag = ctx.createRadialGradient(0, -140, 15, 0, -140, 175);
    ag.addColorStop(0, glowAura); ag.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = ag; ctx.beginPath(); ctx.arc(0, -140, 175, 0, Math.PI * 2); ctx.fill();
  }

  // Ground contact shadow
  ctx.fillStyle = "rgba(0, 0, 0, 0.38)";
  ctx.beginPath(); ctx.ellipse(0, 4, 58, 15, 0, 0, Math.PI * 2); ctx.fill();

  const stride = Math.sin(walkPhase) * 28;
  // Back leg & Front leg
  for (const [off, col] of [[-stride, "#0f172a"], [stride, pantCol]]) {
    ctx.save();
    ctx.strokeStyle = col; ctx.lineWidth = 30; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(0, -125); ctx.quadraticCurveTo(off * 0.6, -65, off, -10); ctx.stroke();
    ctx.fillStyle = "#09090b";
    ctx.beginPath(); ctx.roundRect(off - 16, -16, 46, 18, 9); ctx.fill();
    ctx.restore();
  }

  // Shaded curved torso / jacket
  const tg = ctx.createLinearGradient(-44, -245, 44, -120);
  tg.addColorStop(0, shirt1); tg.addColorStop(1, shirt2);
  ctx.fillStyle = tg;
  ctx.beginPath();
  ctx.moveTo(-36, -242);
  ctx.bezierCurveTo(-48, -195, -42, -135, -34, -118);
  ctx.lineTo(36, -118);
  ctx.bezierCurveTo(46, -142, 46, -200, 32, -242);
  ctx.closePath();
  ctx.fill();

  // Neck + Smooth expressive profile/3-4 head
  ctx.fillStyle = "#c68960"; ctx.fillRect(-13, -270, 26, 34);
  const hg = ctx.createRadialGradient(12, -310, 8, 0, -305, 52);
  hg.addColorStop(0, "#f2c19c"); hg.addColorStop(0.75, "#d6956a"); hg.addColorStop(1, "#9a5d3b");
  ctx.fillStyle = hg;
  ctx.beginPath(); ctx.arc(0, -305, 45, 0, Math.PI * 2); ctx.fill();
  // Ear + Nose
  ctx.fillStyle = "#b5744b"; ctx.beginPath(); ctx.ellipse(-14, -302, 7, 12, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#e0a57c"; ctx.beginPath(); ctx.moveTo(41, -312); ctx.lineTo(54, -298); ctx.lineTo(41, -292); ctx.closePath(); ctx.fill();

  // Hair cap
  ctx.fillStyle = "#18181b";
  ctx.beginPath();
  ctx.arc(-4, -314, 46, Math.PI * 0.85, Math.PI * 1.98);
  ctx.quadraticCurveTo(22, -334, -26, -294);
  ctx.closePath();
  ctx.fill();

  // Eye & Brow matching emotion
  ctx.fillStyle = "#09090b";
  ctx.beginPath(); ctx.arc(24, -312, 4.5, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = "#18181b"; ctx.lineWidth = 3.5; ctx.lineCap = "round";
  ctx.beginPath();
  if (expr === "confused") {
    ctx.moveTo(14, -326); ctx.quadraticCurveTo(24, -334, 34, -324);
  } else if (expr === "eureka") {
    ctx.moveTo(14, -330); ctx.quadraticCurveTo(24, -338, 34, -330);
  } else {
    ctx.moveTo(14, -323); ctx.lineTo(34, -321);
  }
  ctx.stroke();

  // Mouth
  ctx.strokeStyle = "#7c3f23"; ctx.lineWidth = 3;
  ctx.beginPath();
  if (expr === "confused") {
    ctx.arc(32, -280, 6, 0, Math.PI * 2);
  } else if (expr === "eureka") {
    ctx.arc(28, -284, 10, 0.1, Math.PI - 0.2);
  } else {
    ctx.moveTo(22, -282); ctx.lineTo(36, -282);
  }
  ctx.stroke();

  // Front arm (walking / scratching head / carrying box)
  ctx.strokeStyle = shirt1; ctx.lineWidth = 24; ctx.lineCap = "round"; ctx.lineJoin = "round";
  ctx.beginPath();
  if (armPose === "scratch") {
    ctx.moveTo(4, -225); ctx.lineTo(36, -255); ctx.lineTo(14, -332);
    ctx.stroke();
    ctx.fillStyle = "#e0a57c"; ctx.beginPath(); ctx.arc(14, -334, 12, 0, Math.PI * 2); ctx.fill();
  } else if (armPose === "carry") {
    ctx.moveTo(6, -222); ctx.lineTo(28, -172); ctx.lineTo(54, -172);
    ctx.stroke();
    ctx.fillStyle = "#e0a57c"; ctx.beginPath(); ctx.arc(56, -172, 11, 0, Math.PI * 2); ctx.fill();
    if (carryBoxCol) {
      const bg = ctx.createLinearGradient(34, -225, 108, -150);
      bg.addColorStop(0, carryBoxCol); bg.addColorStop(1, "#334155");
      ctx.fillStyle = bg; ctx.strokeStyle = "#f8fafc"; ctx.lineWidth = 2.5;
      ctx.beginPath(); ctx.roundRect(38, -225, 72, 66, 10); ctx.fill(); ctx.stroke();
    }
  } else if (armPose === "phone") {
    ctx.moveTo(6, -222); ctx.lineTo(36, -182); ctx.lineTo(68, -214);
    ctx.stroke();
    ctx.fillStyle = "#e0a57c"; ctx.beginPath(); ctx.arc(70, -216, 11, 0, Math.PI * 2); ctx.fill();
  } else if (armPose === "hands_ears") {
    ctx.moveTo(4, -225); ctx.lineTo(36, -264); ctx.lineTo(14, -304);
    ctx.stroke();
    ctx.fillStyle = "#e0a57c";
    ctx.beginPath(); ctx.roundRect(6, -334, 16, 52, 8); ctx.fill();
  } else {
    const sw = -Math.sin(walkPhase) * 26;
    ctx.moveTo(0, -225); ctx.quadraticCurveTo(sw * 0.6, -175, sw, -132);
    ctx.stroke();
    ctx.fillStyle = "#e0a57c"; ctx.beginPath(); ctx.arc(sw, -128, 11, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();
}

function drawRedCross(ctx, cx, cy, size, prog) {
  if (prog <= 0.01) return;
  const sc = easeOutBack(prog);
  ctx.save();
  ctx.translate(cx, cy); ctx.scale(sc, sc); ctx.lineCap = "round";
  ctx.strokeStyle = "rgba(0,0,0,0.45)"; ctx.lineWidth = 28;
  ctx.beginPath(); ctx.moveTo(-size, -size + 10); ctx.lineTo(size, size + 10); ctx.moveTo(size, -size + 10); ctx.lineTo(-size, size + 10); ctx.stroke();
  ctx.strokeStyle = "#ef4444"; ctx.lineWidth = 24;
  ctx.beginPath(); ctx.moveTo(-size, -size); ctx.lineTo(size, size); ctx.moveTo(size, -size); ctx.lineTo(-size, size); ctx.stroke();
  ctx.strokeStyle = "#fca5a5"; ctx.lineWidth = 5;
  ctx.beginPath(); ctx.moveTo(-size + 6, -size - 4); ctx.lineTo(size - 6, size - 4); ctx.moveTo(size - 6, -size - 4); ctx.lineTo(-size + 6, size - 4); ctx.stroke();
  ctx.restore();
}

function drawSmokePlume(ctx, xBase, yBase, height, t, seed, rgbStr, alpha) {
  if (alpha <= 0.01) return;
  ctx.save();
  for (let s = 0; s < 12; s++) {
    const prog = (s / 12 + t * 0.36 + seed * 0.17) % 1;
    const py = yBase - prog * height;
    const px = xBase + Math.sin(prog * 7 + t * 4 + seed) * (12 + prog * 22);
    const rad = 16 + prog * 38;
    const a = alpha * Math.sin(prog * Math.PI) * 0.42;
    const g = ctx.createRadialGradient(px, py, 2, px, py, rad);
    g.addColorStop(0, `rgba(${rgbStr}, ${a})`);
    g.addColorStop(1, `rgba(${rgbStr}, 0)`);
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(px, py, rad, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();
}

function drawAnatomicalBrain(ctx, cx, cy, scale, t, hippoPulse, seed) {
  const rand = mulberry32(seed || 777);
  ctx.save();
  ctx.translate(cx, cy); ctx.scale(scale, scale);

  // Soft outer glow
  const og = ctx.createRadialGradient(0, -10, 40, 0, -10, 320);
  og.addColorStop(0, "rgba(244, 114, 182, 0.25)"); og.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = og; ctx.beginPath(); ctx.arc(0, -10, 320, 0, Math.PI * 2); ctx.fill();

  // Brain stem + Cerebellum
  ctx.fillStyle = "#9d174d";
  ctx.beginPath(); ctx.roundRect(-24, 95, 58, 120, 20); ctx.fill();
  ctx.fillStyle = "#be185d";
  ctx.beginPath(); ctx.ellipse(-75, 115, 76, 52, -0.2, 0, Math.PI * 2); ctx.fill();

  // Main Cerebral Cortex silhouette
  const bg = ctx.createRadialGradient(-45, -55, 25, 0, 0, 240);
  bg.addColorStop(0, "#fbcfe8"); bg.addColorStop(0.55, "#f472b6"); bg.addColorStop(1, "#831843");
  ctx.fillStyle = bg; ctx.strokeStyle = "#500724"; ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(-180, 45);
  ctx.bezierCurveTo(-235, -35, -195, -175, -45, -195);
  ctx.bezierCurveTo(105, -210, 225, -120, 215, 15);
  ctx.bezierCurveTo(208, 105, 125, 130, 40, 108);
  ctx.bezierCurveTo(-35, 125, -145, 108, -180, 45);
  ctx.closePath();
  ctx.fill(); ctx.stroke();

  // Detailed curved cortical sulci folds clipped inside
  ctx.save(); ctx.clip();
  ctx.strokeStyle = "rgba(131, 24, 67, 0.55)"; ctx.lineWidth = 5; ctx.lineCap = "round";
  for (let i = 0; i < 24; i++) {
    const sx = (rand() - 0.5) * 340, sy = -150 + rand() * 230;
    ctx.beginPath(); ctx.moveTo(sx, sy);
    ctx.bezierCurveTo(sx + (rand() - 0.5) * 70, sy + (rand() - 0.5) * 55, sx + (rand() - 0.5) * 90, sy + (rand() - 0.5) * 70, sx + (rand() - 0.5) * 110, sy + (rand() - 0.5) * 60);
    ctx.stroke();
  }
  ctx.restore();

  // Glowing electric cyan Hippocampus curved seahorse inside temporal region
  if (hippoPulse > 0) {
    const hg = ctx.createRadialGradient(12, 22, 6, 12, 22, 115);
    hg.addColorStop(0, `rgba(125, 211, 252, ${0.88 * hippoPulse})`);
    hg.addColorStop(0.5, `rgba(14, 165, 233, ${0.42 * hippoPulse})`);
    hg.addColorStop(1, "rgba(14, 165, 233, 0)");
    ctx.fillStyle = hg; ctx.beginPath(); ctx.arc(12, 22, 115, 0, Math.PI * 2); ctx.fill();

    ctx.strokeStyle = "#e0f2fe"; ctx.lineWidth = 18; ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(-48, 35);
    ctx.bezierCurveTo(-58, -32, 48, -42, 66, 15);
    ctx.bezierCurveTo(78, 56, 20, 74, 4, 42);
    ctx.stroke();
  }
  ctx.restore();
}

function drawFloatingPill(ctx, cx, cy, text, subText, accentHex, prog) {
  if (prog <= 0.01) return;
  const sc = easeOutBack(prog);
  ctx.save();
  ctx.translate(cx, cy); ctx.scale(sc, sc);
  ctx.font = "900 44px Montserrat, sans-serif";
  const tw = ctx.measureText(text).width;
  let sw = 0;
  if (subText) {
    ctx.font = "700 21px Montserrat, sans-serif";
    sw = ctx.measureText(subText).width;
  }
  const pw = Math.max(220, tw + 86, sw + 76);
  const ph = subText ? 106 : 78;
  ctx.fillStyle = "rgba(8, 13, 28, 0.88)";
  ctx.strokeStyle = accentHex; ctx.lineWidth = 3.5;
  ctx.beginPath(); ctx.roundRect(-pw / 2, -ph / 2, pw, ph, 22); ctx.fill(); ctx.stroke();
  ctx.font = "900 44px Montserrat, sans-serif";
  ctx.fillStyle = accentHex; ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.fillText(text, 0, subText ? -13 : 2);
  if (subText) {
    ctx.fillStyle = "#e2e8f0"; ctx.font = "700 21px Montserrat, sans-serif";
    ctx.fillText(subText, 0, 26);
  }
  ctx.restore();
}

function drawVectorPhone(ctx, cx, cy, scale, wavePhase, accentCol, labelText) {
  ctx.save();
  ctx.translate(cx, cy); ctx.scale(scale, scale);

  const aura = ctx.createRadialGradient(0, 0, 40, 0, 0, 290);
  aura.addColorStop(0, "rgba(16, 185, 129, 0.25)"); aura.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = aura; ctx.beginPath(); ctx.arc(0, 0, 290, 0, Math.PI * 2); ctx.fill();

  // Phone chassis
  const bg = ctx.createLinearGradient(-150, -280, 150, 280);
  bg.addColorStop(0, "#334155"); bg.addColorStop(1, "#0f172a");
  ctx.fillStyle = bg; ctx.strokeStyle = "#64748b"; ctx.lineWidth = 5;
  ctx.beginPath(); ctx.roundRect(-145, -265, 290, 530, 40); ctx.fill(); ctx.stroke();

  // Inner glass screen
  const sg = ctx.createLinearGradient(0, -245, 0, 245);
  sg.addColorStop(0, "#0b192c"); sg.addColorStop(1, "#07101f");
  ctx.fillStyle = sg;
  ctx.beginPath(); ctx.roundRect(-126, -245, 252, 490, 28); ctx.fill();

  // Dynamic notch speaker
  ctx.fillStyle = "#020617";
  ctx.beginPath(); ctx.roundRect(-42, -234, 84, 18, 9); ctx.fill();

  // Voice note green bubble
  const vbg = ctx.createLinearGradient(-102, -80, 102, 55);
  vbg.addColorStop(0, accentCol || "#10b981"); vbg.addColorStop(1, "#047857");
  ctx.fillStyle = vbg;
  ctx.beginPath(); ctx.roundRect(-102, -72, 204, 104, 22); ctx.fill();

  // Play circle + equalizer bars inside bubble
  ctx.fillStyle = "#ffffff";
  ctx.beginPath(); ctx.arc(-66, -20, 21, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#047857";
  ctx.beginPath(); ctx.moveTo(-72, -30); ctx.lineTo(-55, -20); ctx.lineTo(-72, -10); ctx.closePath(); ctx.fill();

  ctx.fillStyle = "#ecfdf5";
  for (let i = 0; i < 14; i++) {
    const bh = 12 + Math.abs(Math.sin(wavePhase * 4.5 + i * 0.65)) * 42;
    ctx.beginPath(); ctx.roundRect(-30 + i * 9, -20 - bh / 2, 5.5, bh, 3); ctx.fill();
  }

  if (labelText) {
    ctx.fillStyle = "#e2e8f0"; ctx.font = "800 20px Montserrat, sans-serif";
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(labelText, 0, 88);
  }
  ctx.restore();
}

function drawStudioMic(ctx, cx, cy, scale, glowAlpha) {
  ctx.save();
  ctx.translate(cx, cy); ctx.scale(scale, scale);

  if (glowAlpha > 0) {
    const ag = ctx.createRadialGradient(0, -40, 20, 0, -40, 210);
    ag.addColorStop(0, `rgba(56, 189, 248, ${0.28 * glowAlpha})`); ag.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = ag; ctx.beginPath(); ctx.arc(0, -40, 210, 0, Math.PI * 2); ctx.fill();
  }

  // Curved stand & heavy base
  ctx.fillStyle = "#1e293b";
  ctx.beginPath(); ctx.ellipse(0, 178, 90, 22, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillRect(-10, 62, 20, 118);

  // U-Bracket mount
  ctx.strokeStyle = "#64748b"; ctx.lineWidth = 14; ctx.lineCap = "round";
  ctx.beginPath(); ctx.moveTo(-78, -28); ctx.bezierCurveTo(-78, 92, 78, 92, 78, -28); ctx.stroke();

  // Body cylinder
  const cg = ctx.createLinearGradient(-56, -45, 56, 55);
  cg.addColorStop(0, "#475569"); cg.addColorStop(0.5, "#1e293b"); cg.addColorStop(1, "#0f172a");
  ctx.fillStyle = cg;
  ctx.beginPath(); ctx.roundRect(-54, -45, 108, 105, [0, 0, 24, 24]); ctx.fill();

  // Mesh capsule head
  const mg = ctx.createRadialGradient(-18, -108, 12, 0, -88, 76);
  mg.addColorStop(0, "#e2e8f0"); mg.addColorStop(0.6, "#94a3b8"); mg.addColorStop(1, "#334155");
  ctx.fillStyle = mg;
  ctx.beginPath(); ctx.roundRect(-54, -155, 108, 115, [54, 54, 8, 8]); ctx.fill();

  // Mesh texture rings
  ctx.strokeStyle = "rgba(15, 23, 42, 0.35)"; ctx.lineWidth = 3;
  for (let y = -132; y <= -55; y += 16) {
    ctx.beginPath(); ctx.moveTo(-44, y); ctx.lineTo(44, y); ctx.stroke();
  }
  ctx.restore();
}

function drawHeadphones(ctx, cx, cy, scale, accentCol, pulse) {
  ctx.save();
  ctx.translate(cx, cy); ctx.scale(scale, scale);

  // Outer acoustic halo
  const pg = ctx.createRadialGradient(0, 15, 30, 0, 15, 200);
  pg.addColorStop(0, `rgba(244, 114, 182, ${0.22 + 0.14 * pulse})`); pg.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = pg; ctx.beginPath(); ctx.arc(0, 15, 200, 0, Math.PI * 2); ctx.fill();

  // Curved cushioned headband
  ctx.strokeStyle = "#334155"; ctx.lineWidth = 24; ctx.lineCap = "round";
  ctx.beginPath(); ctx.arc(0, 18, 115, Math.PI * 1.04, Math.PI * 1.96); ctx.stroke();
  ctx.strokeStyle = accentCol || "#ec4899"; ctx.lineWidth = 7;
  ctx.beginPath(); ctx.arc(0, 18, 115, Math.PI * 1.15, Math.PI * 1.85); ctx.stroke();

  // Ear cups
  for (const s of [-1, 1]) {
    ctx.fillStyle = "#0f172a"; ctx.strokeStyle = accentCol || "#ec4899"; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.roundRect(s * 102 - 22, 8, 44, 88, 20); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#1e293b";
    ctx.beginPath(); ctx.roundRect(s * 86 - 12, 16, 24, 72, 12); ctx.fill();
  }
  ctx.restore();
}

function drawSoundWaveRibbon(ctx, x1, x2, cy, amp, freq, phase, col, lw) {
  ctx.save();
  ctx.strokeStyle = col; ctx.lineWidth = lw || 6; ctx.lineCap = "round";
  ctx.beginPath();
  const steps = 64;
  for (let i = 0; i <= steps; i++) {
    const k = i / steps;
    const x = x1 + (x2 - x1) * k;
    const env = Math.sin(k * Math.PI);
    const y = cy + Math.sin(k * freq * Math.PI * 2 - phase) * amp * env;
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.stroke();
  ctx.restore();
}

function drawAnatomicalSkullProfile(ctx, cx, cy, scale, t, airAlpha, boneAlpha, cochleaPulse) {
  ctx.save();
  ctx.translate(cx, cy); ctx.scale(scale, scale);

  // Translucent curved side-profile head + neck
  const hg = ctx.createRadialGradient(-30, -40, 30, 0, 0, 290);
  hg.addColorStop(0, "rgba(51, 65, 85, 0.55)");
  hg.addColorStop(0.7, "rgba(30, 41, 59, 0.68)");
  hg.addColorStop(1, "rgba(15, 23, 42, 0.85)");
  ctx.fillStyle = hg; ctx.strokeStyle = "rgba(148, 163, 184, 0.45)"; ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(-78, 250);
  ctx.bezierCurveTo(-92, 145, -145, 72, -162, -28);
  ctx.bezierCurveTo(-175, -155, -75, -242, 42, -225);
  ctx.bezierCurveTo(132, -210, 152, -120, 148, -62);
  ctx.lineTo(182, -16);
  ctx.lineTo(148, 4);
  ctx.bezierCurveTo(155, 38, 158, 72, 144, 102);
  ctx.bezierCurveTo(122, 142, 58, 138, 25, 162);
  ctx.lineTo(18, 250);
  ctx.closePath();
  ctx.fill(); ctx.stroke();

  // Inner pale bone cranium & jawbone contour
  ctx.strokeStyle = `rgba(226, 232, 240, ${0.22 + 0.42 * boneAlpha})`; ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.moveTo(-98, 25);
  ctx.bezierCurveTo(-136, -55, -88, -192, 28, -184);
  ctx.bezierCurveTo(118, -176, 128, -88, 124, -10);
  ctx.moveTo(-58, 10);
  ctx.bezierCurveTo(-45, 92, 48, 114, 125, 86);
  ctx.stroke();

  // Vocal cords larynx glow at throat
  const vp = 0.7 + 0.3 * Math.sin(t * 14);
  const vg = ctx.createRadialGradient(-25, 195, 4, -25, 195, 62);
  vg.addColorStop(0, `rgba(251, 191, 36, ${0.85 * vp})`); vg.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = vg; ctx.beginPath(); ctx.arc(-25, 195, 62, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#fde047";
  ctx.beginPath(); ctx.ellipse(-25, 195, 22, 8, 0, 0, Math.PI * 2); ctx.fill();

  // Spiral inner ear Cochlea near (-62, -18)
  const earX = -62, earY = -18;
  if (cochleaPulse > 0) {
    const cg = ctx.createRadialGradient(earX, earY, 4, earX, earY, 85);
    cg.addColorStop(0, `rgba(234, 141, 240, ${0.85 * cochleaPulse})`);
    cg.addColorStop(1, "rgba(234, 141, 240, 0)");
    ctx.fillStyle = cg; ctx.beginPath(); ctx.arc(earX, earY, 85, 0, Math.PI * 2); ctx.fill();
  }
  ctx.strokeStyle = cochleaPulse > 0.2 ? "#f0abfc" : "#94a3b8";
  ctx.lineWidth = 6.5; ctx.lineCap = "round";
  ctx.beginPath();
  for (let a = 0; a < Math.PI * 4.4; a += 0.22) {
    const r = 3 + a * 2.4;
    const sx = earX + Math.cos(a) * r;
    const sy = earY + Math.sin(a) * r;
    if (a === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
  }
  ctx.stroke();

  // Route 1: AIR CONDUCTION (Cyan waves curving outside mouth -> ear)
  if (airAlpha > 0.02) {
    ctx.save();
    ctx.strokeStyle = `rgba(56, 189, 248, ${0.85 * airAlpha})`;
    ctx.lineWidth = 6; ctx.setLineDash([16, 14]);
    ctx.lineDashOffset = -t * 140;
    ctx.beginPath();
    ctx.moveTo(155, 58);
    ctx.bezierCurveTo(255, -20, 195, -285, 18, -268);
    ctx.bezierCurveTo(-135, -252, -212, -110, -76, -18);
    ctx.stroke();
    ctx.restore();
  }

  // Route 2: BONE CONDUCTION (Warm amber/pink ripples inside jaw -> cochlea)
  if (boneAlpha > 0.02) {
    for (let k = 0; k < 4; k++) {
      const p = (t * 1.4 + k * 0.25) % 1;
      const bx = -25 + (-62 - (-25)) * p + Math.sin(p * 8) * 14;
      const by = 185 + (-18 - 185) * p;
      const br = 12 + p * 22;
      ctx.strokeStyle = `rgba(251, 146, 60, ${(1 - p) * 0.9 * boneAlpha})`;
      ctx.lineWidth = 5;
      ctx.beginPath(); ctx.arc(bx, by, br, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.strokeStyle = `rgba(251, 191, 36, ${0.9 * boneAlpha})`;
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(-25, 185); ctx.quadraticCurveTo(-55, 92, -62, -18);
    ctx.stroke();
  }

  ctx.restore();
}
"""
