// ReelForge engine — shared drawing helpers (canvas 2D, deterministic: everything is a function of time).
const W = 1080, H = 1920;
const SAFE = { top: 220, bottom: 1500, side: 100 };
const EMOJI_FONT = '"Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif';

const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, k) => a + (b - a) * k;
const E = {
  lin: k => k,
  outCubic: k => 1 - Math.pow(1 - k, 3),
  inCubic: k => k * k * k,
  inOutCubic: k => (k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2),
  outBack: k => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(k - 1, 3) + c1 * Math.pow(k - 1, 2); },
  outElastic: k => k === 0 ? 0 : k === 1 ? 1 : Math.pow(2, -10 * k) * Math.sin((k * 10 - .75) * (2 * Math.PI) / 3) + 1,
  outQuint: k => 1 - Math.pow(1 - k, 5),
};
// progress of a segment [start, start+dur] at time t, eased
const prog = (t, start, dur, ease = E.outCubic) => ease(clamp((t - start) / Math.max(dur, 1e-4)));
const pop = (t, start, dur = .38) => (t < start ? 0 : E.outBack(clamp((t - start) / dur)));

function rng(seed) { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
function hash(str) { let h = 2166136261; for (const c of String(str)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }

function rr(ctx, x, y, w, h, r) {
  r = Math.max(0, Math.min(r, w / 2, h / 2));
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
}

// Latin fonts first, then Devanagari (Hindi) and Nastaliq (Urdu) so any script renders, then emoji
function font(size, weight = 800, family = 'Poppins') { return `${weight} ${Math.round(size)}px "${family}", "Inter", "Noto Sans Devanagari", "Noto Nastaliq Urdu", ${EMOJI_FONT}`; }

function wrap(ctx, text, maxW) {
  const words = String(text).split(/\s+/).filter(Boolean), lines = [];
  let cur = '';
  for (const w of words) {
    const test = cur ? cur + ' ' + w : w;
    if (ctx.measureText(test).width > maxW && cur) { lines.push(cur); cur = w; } else cur = test;
  }
  if (cur) lines.push(cur);
  return lines;
}

// draws (optionally wrapped) text. opts: size, weight, family, color, align, stroke, strokeW, maxW, lh, shadow, upper, maxLines
function text(ctx, str, x, y, o = {}) {
  let size = o.size || 72;
  const fam = o.family || 'Poppins', wt = o.weight || 800, maxW = o.maxW || W - 2 * SAFE.side;
  if (o.upper) str = String(str).toUpperCase();
  ctx.font = font(size, wt, fam);
  let lines = wrap(ctx, str, maxW);
  const maxLines = o.maxLines || 4;
  while ((lines.length > maxLines || lines.some(l => ctx.measureText(l).width > maxW)) && size > 24) {
    size *= .92; ctx.font = font(size, wt, fam); lines = wrap(ctx, str, maxW);
  }
  const lh = (o.lh || 1.15) * size;
  ctx.textAlign = o.align || 'center'; ctx.textBaseline = 'middle';
  let y0 = y - (lines.length - 1) * lh / 2;
  if (o.valign === 'top') y0 = y + lh / 2;
  lines.forEach((ln, i) => {
    const yy = y0 + i * lh;
    if (o.shadow) { ctx.save(); ctx.shadowColor = o.shadow; ctx.shadowBlur = size * .35; ctx.shadowOffsetY = size * .06; ctx.fillStyle = o.color || '#fff'; ctx.fillText(ln, x, yy); ctx.restore(); }
    if (o.stroke) { ctx.lineJoin = 'round'; ctx.lineWidth = o.strokeW || size * .16; ctx.strokeStyle = o.stroke; ctx.strokeText(ln, x, yy); }
    ctx.fillStyle = o.color || '#fff'; ctx.fillText(ln, x, yy);
  });
  return { lines, lh, size, height: lines.length * lh };
}

function emoji(ctx, e, x, y, size, o = {}) {
  if (!e) return;
  ctx.save();
  ctx.translate(x, y);
  if (o.rot) ctx.rotate(o.rot);
  const s = o.scale ?? 1; if (s !== 1) ctx.scale(s, s);
  if (o.alpha !== undefined) ctx.globalAlpha *= clamp(o.alpha);
  if (o.flip) ctx.scale(-1, 1);
  if (o.shadow !== false) { ctx.shadowColor = 'rgba(0,0,0,.22)'; ctx.shadowBlur = size * .08; ctx.shadowOffsetY = size * .05; }
  if (o.filter) ctx.filter = o.filter;
  ctx.font = `${Math.round(size)}px ${EMOJI_FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillStyle = '#000';   // Chrome multiplies colour glyphs (flags) by the fill alpha
  ctx.fillText(e, 0, size * .04);
  ctx.restore();
}

// emoji idle animations
function animXform(anim, t, seed = 0) {
  const ph = seed * 1.7;
  switch (anim) {
    case 'bounce': return { dy: -Math.abs(Math.sin(t * 5 + ph)) * 40, rot: 0, sc: 1 };
    case 'float': return { dy: Math.sin(t * 2 + ph) * 18, rot: Math.sin(t * 1.4 + ph) * .06, sc: 1 };
    case 'spin': return { dy: 0, rot: t * 3, sc: 1 };
    case 'pulse': return { dy: 0, rot: 0, sc: 1 + Math.sin(t * 6 + ph) * .08 };
    case 'shake': return { dy: 0, rot: Math.sin(t * 40 + ph) * .12, sc: 1 };
    case 'wobble': return { dy: 0, rot: Math.sin(t * 4 + ph) * .18, sc: 1 };
    case 'grow': return { dy: 0, rot: 0, sc: 1 + Math.min(t, 3) * .12 };
    default: return { dy: Math.sin(t * 1.6 + ph) * 6, rot: 0, sc: 1 };
  }
}

function hexA(hex, a) {
  const h = String(hex).replace('#', ''); const n = parseInt(h.length === 3 ? h.split('').map(c => c + c).join('') : h, 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}

function vgrad(ctx, c1, c2, y0 = 0, y1 = H) { const g = ctx.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, c1); g.addColorStop(1, c2); return g; }

// rounded bubble with a tail pointing to (tail.x, tail.y) from the bottom edge at tail.bx
function bubble(ctx, x, y, w, h, fill, stroke, tail) {
  ctx.save();
  rr(ctx, x, y, w, h, Math.min(46, h / 2));
  ctx.fillStyle = fill; ctx.fill();
  if (stroke) { ctx.lineWidth = 8; ctx.strokeStyle = stroke; ctx.stroke(); }
  if (tail) {
    ctx.beginPath(); ctx.moveTo(tail.bx - 26, y + h - 4); ctx.lineTo(tail.x, tail.y); ctx.lineTo(tail.bx + 26, y + h - 4); ctx.closePath();
    ctx.fillStyle = fill; ctx.fill();
    if (stroke) { ctx.stroke(); ctx.fillStyle = fill; ctx.fillRect(tail.bx - 22, y + h - 14, 44, 12); }
  }
  ctx.restore();
}

// a cartoon hand holding a marker, drawn in code; the pen tip sits at (x, y)
function drawHand(ctx, x, y) {
  const ink = '#3a2a22', skin = '#f2c7a5', skin2 = '#e3ad86';
  const cap = (x1, y1, x2, y2, w, c) => { ctx.strokeStyle = ink; ctx.lineWidth = w + 10; ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
    ctx.strokeStyle = c; ctx.lineWidth = w; ctx.stroke(); };
  ctx.save(); ctx.translate(x, y); ctx.rotate(-0.42); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  // sleeve
  ctx.fillStyle = '#3f6fd8'; ctx.strokeStyle = ink; ctx.lineWidth = 6; rr(ctx, -50, 300, 200, 260, 30); ctx.fill(); ctx.stroke();
  ctx.fillStyle = '#ffffff'; rr(ctx, -56, 292, 212, 46, 18); ctx.fill(); ctx.stroke();
  // palm
  ctx.fillStyle = skin; ctx.beginPath(); ctx.ellipse(50, 215, 88, 100, -0.15, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  // marker
  ctx.fillStyle = '#2b2b2b'; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-11, 34); ctx.lineTo(11, 34); ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#efefef'; rr(ctx, -17, 32, 34, 30, 6); ctx.fill(); ctx.stroke();
  ctx.fillStyle = '#e4572e'; rr(ctx, -21, 58, 42, 220, 14); ctx.fill(); ctx.stroke();
  ctx.fillStyle = 'rgba(255,255,255,.35)'; rr(ctx, -12, 70, 8, 190, 4); ctx.fill();
  // fingers wrapped round the pen, then the thumb
  cap(-30, 150, 18, 120, 34, skin); cap(-36, 190, 20, 168, 36, skin); cap(-30, 232, 22, 214, 34, skin2);
  cap(95, 150, 34, 104, 36, skin);
  ctx.restore();
}
