// ReelForge — cartoon character rig ("toon"): bean body, big googly eyes, hair, outlined limbs.
// Same actor fields as the stick figure (x, y, s, pose, face, color, acc, hold, flip), so every director plan works with it.
// th.clay = soft shading and no hard outline, for a 3D-look "clay" style.
const SKINS = ['#f6d2b5', '#e9b48f', '#c98d63', '#9a6440', '#f3c9a0', '#6e4630'];
const HAIRS = ['#2b1d16', '#5a3418', '#e0a63a', '#1b1b1b', '#9c3b1c', '#3b2a20'];
const HAIR_STYLES = ['spiky', 'bob', 'short', 'bun', 'curly', 'side', 'short', 'bob'];   // 'bald' only when a plan asks for it

function shade(hex, k) {   // k > 0 lighter, k < 0 darker
  const h = String(hex).replace('#', ''); const n = parseInt(h.length === 3 ? h.split('').map(c => c + c).join('') : h, 16);
  const f = c => Math.round(k > 0 ? c + (255 - c) * k : c * (1 + k));
  return `rgb(${f((n >> 16) & 255)},${f((n >> 8) & 255)},${f(n & 255)})`;
}

function toonLook(a) {
  const story = a.name === 'narrator' && typeof PLAN !== 'undefined' && PLAN ? PLAN.title || '' : '';   // each video gets its own narrator
  const h = hash((a.name || '') + story + (a.color || '') + (a.acc || '') + (a.look || ''));
  return { skin: a.skin || SKINS[h % SKINS.length], hair: a.hairColor || HAIRS[(h >> 3) % HAIRS.length],
    style: a.hair || HAIR_STYLES[(h >> 6) % HAIR_STYLES.length], pants: ['#2f3a56', '#3b3b3b', '#5b4636', '#27455c'][(h >> 9) % 4] };
}

function drawToon(ctx, a, t, th) {
  const s = a.s || 1, ink = th.toonInk || '#1d1a22', clay = !!th.clay, L = toonLook(a);
  let pose = POSES[a.pose] || POSES.stand;
  const legL = 78 * s, armL = 92 * s, bodyW = 128 * s, bodyH = 200 * s, headR = 92 * s, lw = (clay ? 0 : 7) * s;
  ctx.save();
  ctx.translate(a.x, a.y);
  if (a.flip) ctx.scale(-1, 1);
  ctx.fillStyle = clay ? 'rgba(0,0,0,.22)' : 'rgba(0,0,0,.16)'; ctx.beginPath(); ctx.ellipse(0, 4, 100 * s, 17 * s, 0, 0, 7); ctx.fill();
  if (pose.lie) { ctx.translate(250 * s, -60 * s); ctx.rotate(-Math.PI / 2); pose = POSES.stand; }
  let la = pose.la, ra = pose.ra, ll = pose.ll, rl = pose.rl, bob = 0;
  if (pose.walk) {
    const sp = pose.run ? 11 : 7, amp = pose.run ? .75 : .45, ph = Math.sin(t * sp);
    ll = [ph * amp, Math.max(0, -ph) * .6]; rl = [-ph * amp, Math.max(0, ph) * .6];
    la = [-ph * amp, -ph * amp - .4]; ra = [ph * amp, ph * amp + .4];
    bob = Math.abs(Math.cos(t * sp)) * 9 * s;
  }
  if (pose.hop) bob = Math.abs(Math.sin(t * 6)) * 30 * s;
  if (pose.shake) ctx.translate(Math.sin(t * 50) * 4 * s, 0);
  const breathe = Math.sin(t * 2.2) * 2.5 * s;
  const hipY = -(pose.sit ? legL * .7 : legL * 2) - bob, topY = hipY - bodyH - breathe, slump = pose.slump ? 14 * s : 0;
  const limbTo = (x0, y0, ang, len) => [x0 + Math.sin(ang) * len, y0 + Math.cos(ang) * len];
  const limb = (x0, y0, [a1, a2], len, col, w) => {
    const [x1, y1] = limbTo(x0, y0, a1, len), [x2, y2] = limbTo(x1, y1, a2, len);
    ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    if (!clay) { ctx.strokeStyle = ink; ctx.lineWidth = w + lw * 2; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); }
    ctx.strokeStyle = col; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
    return [x2, y2];
  };
  const blob = (fill, path, light = .25) => {   // fill + outline (flat) or a soft top-left light (clay)
    path(); if (clay) { const g = ctx.createLinearGradient(-bodyW, topY - headR * 2, bodyW, 0); g.addColorStop(0, shade(fill, light)); g.addColorStop(1, shade(fill, -.18)); ctx.fillStyle = g; } else ctx.fillStyle = fill;
    ctx.fill(); if (!clay) { ctx.lineWidth = lw; ctx.strokeStyle = ink; ctx.stroke(); }
  };
  // legs and shoes
  const shoe = ([x, y], dir) => blob('#2a2a30', () => { ctx.beginPath(); ctx.ellipse(x + dir * 12 * s, y + 4 * s, 26 * s, 15 * s, 0, 0, 7); });
  const f1 = limb(30 * s, hipY, ll, legL, L.pants, 22 * s), f2 = limb(-30 * s, hipY, rl, legL, L.pants, 22 * s);
  shoe(f1, 1); shoe(f2, 1);
  // body (bean)
  const bx = slump, by = topY;
  blob(a.color || '#3fa7ff', () => { ctx.beginPath(); rr(ctx, bx - bodyW / 2, by, bodyW, bodyH + 10 * s, bodyW * .46); });
  if (!clay) { ctx.fillStyle = 'rgba(255,255,255,.18)'; ctx.beginPath(); ctx.ellipse(bx - bodyW * .18, by + bodyH * .3, bodyW * .12, bodyH * .22, 0, 0, 7); ctx.fill(); }
  // arms
  const sh = by + 40 * s;
  let rA = ra; if (pose.waveR) rA = [ra[0] + Math.sin(t * 9) * .25, ra[1] + Math.sin(t * 9) * .35];
  const h1 = limb(bx + bodyW / 2 - 12 * s, sh, la, armL, a.color || '#3fa7ff', 20 * s);
  const h2 = limb(bx - bodyW / 2 + 12 * s, sh, rA, armL, a.color || '#3fa7ff', 20 * s);
  [h1, h2].forEach(([x, y]) => blob(L.skin, () => { ctx.beginPath(); ctx.arc(x, y, 17 * s, 0, 7); }));
  // head
  const hx = bx * 1.3, hy = by - headR * .62;
  if (L.style === 'bob' || L.style === 'bun') blob(L.hair, () => { ctx.beginPath(); ctx.ellipse(hx, hy - headR * .08, headR * 1.08, headR * .86, 0, 0, 7); });
  blob(L.skin, () => { ctx.beginPath(); ctx.ellipse(hx, hy, headR, headR * .96, 0, 0, 7); }, .3);
  [-1, 1].forEach(sg => blob(L.skin, () => { ctx.beginPath(); ctx.ellipse(hx + sg * headR * .95, hy + headR * .1, headR * .16, headR * .22, 0, 0, 7); }));
  drawHair(ctx, hx, hy, headR, L, ink, lw, clay);
  drawToonFace(ctx, hx, hy, headR, a.face || 'happy', t, ink, a.look);
  if (a.acc) emoji(ctx, a.acc, hx, hy - headR * 1.0, headR * 1.15, { flip: a.flip });
  if (a.hold) emoji(ctx, a.hold, h2[0] + 8 * s, h2[1] - 26 * s, 105 * s, { flip: a.flip, rot: Math.sin(t * 2) * .1 });
  ctx.restore();
  return { headX: a.x + (a.flip ? -hx : hx), headY: a.y + hy, head: headR };
}

function drawHair(ctx, x, y, r, L, ink, lw, clay) {
  ctx.save(); ctx.fillStyle = clay ? shade(L.hair, .08) : L.hair; ctx.strokeStyle = ink; ctx.lineWidth = lw; ctx.lineJoin = 'round';
  const edge = () => { ctx.fill(); if (!clay) ctx.stroke(); };
  ctx.beginPath();
  switch (L.style) {
    case 'spiky': ctx.moveTo(x - r * .98, y - r * .05); for (let i = 0; i <= 8; i++) { const a = Math.PI + i * Math.PI / 8; const k = i % 2 ? 1.32 : 1.0; ctx.lineTo(x + Math.cos(a) * r * k, y + Math.sin(a) * r * k); } ctx.quadraticCurveTo(x, y - r * .45, x - r * .98, y - r * .05); edge(); break;
    case 'bob': case 'bun': ctx.ellipse(x, y - r * .35, r * 1.02, r * .7, 0, Math.PI, 0); ctx.quadraticCurveTo(x + r * .3, y - r * .45, x - r * .4, y - r * .3); ctx.closePath(); edge();
      if (L.style === 'bun') { ctx.beginPath(); ctx.arc(x, y - r * 1.12, r * .32, 0, 7); edge(); } break;
    case 'curly': for (let i = 0; i < 9; i++) { const a = Math.PI * (1.05 + i * .11); ctx.beginPath(); ctx.arc(x + Math.cos(a) * r * .9, y + Math.sin(a) * r * .9, r * .28, 0, 7); edge(); } break;
    case 'side': ctx.ellipse(x, y - r * .3, r * 1.0, r * .72, 0, Math.PI, 0); ctx.quadraticCurveTo(x - r * .2, y - r * .2, x - r * 1.0, y - r * .1); ctx.closePath(); edge(); break;
    case 'short': ctx.ellipse(x, y - r * .32, r * .99, r * .68, 0, Math.PI * 1.02, -Math.PI * .02); ctx.quadraticCurveTo(x, y - r * .62, x - r * .97, y - r * .26); ctx.closePath(); edge(); break;
    default: break;   // bald
  }
  ctx.restore();
}

function drawToonFace(ctx, x, y, r, face, t, ink, look) {
  ctx.save(); ctx.translate(x, y);
  const blink = (t % 3.7) < .11 ? .12 : 1, big = face === 'shock' || face === 'scared' ? 1.18 : 1;
  const ex = r * .34, ey = -r * .02, ew = r * .27 * big, eh = r * .32 * big;
  const lookX = (look === 'left' ? -1 : look === 'right' ? 1 : Math.sin(t * .7) * .4) * ew * .3;
  if (face === 'love') { emoji(ctx, '❤️', -ex, ey, r * .5, { shadow: false }); emoji(ctx, '❤️', ex, ey, r * .5, { shadow: false }); }
  else if (face === 'cool') { ctx.fillStyle = '#111'; rr(ctx, -r * .72, ey - r * .2, r * .64, r * .36, 12); ctx.fill(); rr(ctx, r * .08, ey - r * .2, r * .64, r * .36, 12); ctx.fill(); ctx.fillRect(-r * .1, ey - r * .12, r * .2, r * .07); }
  else [-ex, ex].forEach(dx => {
    ctx.fillStyle = '#fff'; ctx.strokeStyle = ink; ctx.lineWidth = r * .06;
    ctx.beginPath(); ctx.ellipse(dx, ey, ew, eh * blink, 0, 0, 7); ctx.fill(); ctx.stroke();
    if (blink > .5) { ctx.fillStyle = ink; ctx.beginPath(); ctx.arc(dx + lookX, ey + eh * .12, ew * (face === 'scared' ? .3 : .45), 0, 7); ctx.fill();
      ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(dx + lookX + ew * .15, ey - eh * .08, ew * .14, 0, 7); ctx.fill(); }
  });
  ctx.strokeStyle = ink; ctx.lineCap = 'round'; ctx.lineWidth = r * .08;
  const brow = (dx, inner, outer) => { const sg = Math.sign(dx); ctx.beginPath(); ctx.moveTo(dx - sg * ew * .9, ey - eh - r * inner); ctx.lineTo(dx + sg * ew * .9, ey - eh - r * outer); ctx.stroke(); };
  if (face === 'angry') { brow(-ex, -.02, .14); brow(ex, -.02, .14); }
  else if (face === 'sad' || face === 'cry' || face === 'scared') { brow(-ex, .16, 0); brow(ex, .16, 0); }
  else if (face === 'think') brow(-ex, .14, .2);
  else if (face === 'shock') { brow(-ex, .2, .2); brow(ex, .2, .2); }
  const my = r * .45; ctx.lineWidth = r * .07; ctx.beginPath();
  switch (face) {
    case 'sad': case 'cry': ctx.arc(0, my + r * .2, r * .2, Math.PI * 1.15, Math.PI * 1.85); ctx.stroke(); break;
    case 'shock': case 'scared': ctx.fillStyle = '#5a1f2a'; ctx.ellipse(0, my, r * .13, r * .17 + Math.sin(t * 8) * r * .02, 0, 0, 7); ctx.fill(); ctx.stroke(); break;
    case 'angry': ctx.moveTo(-r * .2, my + 6); ctx.quadraticCurveTo(0, my - r * .1, r * .2, my + 6); ctx.stroke(); break;
    case 'neutral': case 'think': case 'cool': ctx.moveTo(-r * .14, my); ctx.lineTo(r * .14, my); ctx.stroke(); break;
    default: ctx.fillStyle = '#5a1f2a'; ctx.moveTo(-r * .24, my - r * .06); ctx.quadraticCurveTo(0, my + r * .3, r * .24, my - r * .06); ctx.closePath(); ctx.fill(); ctx.stroke();
  }
  if (face === 'cry') { ctx.fillStyle = '#4fb3ff'; const ty = ((t * 1.6) % 1) * r * .5; [-ex, ex].forEach(dx => { ctx.beginPath(); ctx.ellipse(dx, ey + eh + ty, r * .06, r * .1, 0, 0, 7); ctx.fill(); }); }
  if (face === 'happy' || face === 'love') { ctx.fillStyle = 'rgba(255,110,110,.32)'; [-1, 1].forEach(sg => { ctx.beginPath(); ctx.ellipse(sg * r * .62, r * .28, r * .13, r * .08, 0, 0, 7); ctx.fill(); }); }
  ctx.restore();
}
