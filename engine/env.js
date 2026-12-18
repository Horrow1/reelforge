// ReelForge — environments (backgrounds) and the stick-figure rig.
const ENVS = {
  park:     { sky: ['#6ec3ff', '#d9f2ff'], ground: '#79cf63', g2: '#5fb84d', hz: .74, sun: true, clouds: true, decor: [['🌳', .1, .70, 300], ['🌳', .92, .71, 240], ['🌼', .3, .8, 70], ['🌷', .7, .82, 70]] },
  city:     { sky: ['#8ccfff', '#eaf7ff'], ground: '#a7b0ba', g2: '#8d97a2', hz: .74, sun: true, clouds: true, skyline: '#6d7c8f', decor: [['🚕', .85, .79, 150]] },
  room:     { wall: '#f6e3c8', floor: '#c98d5b', hz: .72, window: true, decor: [['🪴', .1, .66, 180], ['🖼️', .78, .3, 150], ['💡', .5, .08, 110]] },
  office:   { wall: '#e3ecf4', floor: '#8c9aa8', hz: .72, window: true, decor: [['🖥️', .14, .62, 170], ['📊', .82, .3, 150], ['🪴', .9, .66, 150]] },
  school:   { wall: '#fdf0d0', floor: '#b88a5a', hz: .72, board: true, decor: [['📚', .1, .67, 140], ['🍎', .88, .66, 100]] },
  kitchen:  { wall: '#fff4e6', floor: '#d9c2a3', hz: .72, tiles: true, decor: [['🍳', .12, .64, 140], ['🧂', .88, .64, 110]] },
  space:    { sky: ['#05051a', '#1b1145'], stars: true, decor: [['🪐', .82, .2, 230], ['🌍', .15, .82, 260], ['☄️', .25, .22, 120]] },
  night:    { sky: ['#0b1636', '#29386b'], ground: '#1e2a40', g2: '#172235', hz: .76, stars: true, moon: true, decor: [['🏠', .14, .72, 220], ['🌲', .9, .72, 240]] },
  beach:    { sky: ['#5cc6ff', '#e5f8ff'], sea: '#2aa7d9', ground: '#f3d9a0', g2: '#e9c983', hz: .66, sun: true, clouds: true, decor: [['🌴', .1, .66, 300], ['🏖️', .85, .8, 150], ['🐚', .6, .86, 70]] },
  ocean:    { sky: ['#5cc6ff', '#dff6ff'], sea: '#1786c4', hz: .5, sun: true, clouds: true, underwater: true, decor: [['🐠', .2, .7, 120], ['🐟', .78, .8, 110], ['🪸', .12, .92, 160]] },
  forest:   { sky: ['#9bd8ff', '#e8f8ef'], ground: '#4f9d4a', g2: '#3f8a3c', hz: .74, sun: true, trees: true, decor: [['🍄', .7, .82, 80]] },
  desert:   { sky: ['#ffbe6b', '#ffe8c2'], ground: '#e9b86a', g2: '#d9a457', hz: .74, sun: true, dunes: true, decor: [['🌵', .12, .70, 230], ['🌵', .88, .72, 180], ['🐪', .66, .74, 170]] },
  mountain: { sky: ['#84c9ff', '#f0f9ff'], ground: '#7cbf6a', g2: '#64a957', hz: .76, sun: true, clouds: true, mountains: true, decor: [] },
  snow:     { sky: ['#b8d9f5', '#f3f9ff'], ground: '#f4f8fc', g2: '#dde8f2', hz: .74, snowfall: true, mountains: true, decor: [['⛄', .84, .74, 180], ['🌲', .1, .7, 220]] },
  farm:     { sky: ['#7fcbff', '#e2f5ff'], ground: '#8fcf5c', g2: '#79b94a', hz: .74, sun: true, clouds: true, decor: [['🏚️', .14, .68, 230], ['🐄', .8, .76, 170], ['🌾', .55, .8, 90]] },
  hospital: { wall: '#e8f6f4', floor: '#b4c8c6', hz: .72, window: true, decor: [['🏥', .82, .3, 140], ['🩺', .12, .65, 120]] },
  lab:      { wall: '#e6f0ff', floor: '#9aa8c0', hz: .72, decor: [['🧪', .12, .64, 130], ['🔬', .88, .64, 140], ['⚗️', .3, .66, 100]] },
  stage:    { sky: ['#1a0b2e', '#3b1460'], ground: '#2a0f45', g2: '#22093a', hz: .76, spot: true, decor: [] },
  dark:     { sky: ['#07070b', '#16161f'], decor: [] },
  storm:    { sky: ['#2b3340', '#5a6575'], ground: '#3d4a3d', g2: '#334033', hz: .76, rain: true, decor: [['🌩️', .2, .15, 160], ['🌩️', .8, .2, 130]] },
  court:    { wall: '#efe4d2', floor: '#a0764e', hz: .72, decor: [['⚖️', .5, .25, 160], ['🏛️', .12, .62, 160]] },
};

function drawEnv(ctx, name, t, th) {
  const e = ENVS[name] || ENVS.park;
  // every horizon sits at 62% so actors stand above the caption band; the scene is drawn shifted up by `sh`
  const sh = e.hz ? (e.hz - .62) * H : 0;
  if (e.sky) { ctx.fillStyle = vgrad(ctx, e.sky[0], e.sky[1], 0, (e.hz || 1) * H - sh); ctx.fillRect(0, 0, W, H); }
  if (e.wall) { ctx.fillStyle = e.wall; ctx.fillRect(0, 0, W, H); }
  ctx.save(); ctx.translate(0, -sh);
  const r0 = drawEnvInner(ctx, e, t, th, sh);
  ctx.restore();
  return r0 - sh;
}

function drawEnvInner(ctx, e, t, th, sh) {
  const hz = (e.hz || 1) * H;
  if (e.wall) {
    ctx.fillStyle = e.wall; ctx.fillRect(0, sh, W, hz - sh);
    ctx.fillStyle = 'rgba(0,0,0,.035)'; for (let x = 0; x < W; x += 90) ctx.fillRect(x, 0, 45, hz);
    if (e.tiles) { ctx.strokeStyle = 'rgba(0,0,0,.08)'; ctx.lineWidth = 3; for (let y = hz * .45; y < hz; y += 70) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); } }
    if (e.window) {
      const wx = W * .56, wy = hz * .2, ww = 330, wh = 330;
      ctx.fillStyle = vgrad(ctx, '#7cc8ff', '#dff3ff', wy, wy + wh); ctx.fillRect(wx, wy, ww, wh);
      emoji(ctx, '☁️', wx + 110 + Math.sin(t * .4) * 20, wy + 110, 90, { shadow: false });
      ctx.lineWidth = 14; ctx.strokeStyle = th.ink; ctx.strokeRect(wx, wy, ww, wh);
      ctx.beginPath(); ctx.moveTo(wx + ww / 2, wy); ctx.lineTo(wx + ww / 2, wy + wh); ctx.moveTo(wx, wy + wh / 2); ctx.lineTo(wx + ww, wy + wh / 2); ctx.stroke();
    }
    if (e.board) { ctx.fillStyle = '#2f5d46'; rr(ctx, W * .18, hz * .14, W * .64, hz * .36, 18); ctx.fill(); ctx.lineWidth = 16; ctx.strokeStyle = '#8a5a35'; ctx.stroke(); }
    ctx.fillStyle = e.floor; ctx.fillRect(0, hz, W, H - hz + sh);
    ctx.fillStyle = 'rgba(0,0,0,.12)'; ctx.fillRect(0, hz, W, 18);
    ctx.strokeStyle = 'rgba(0,0,0,.08)'; ctx.lineWidth = 4; for (let i = -6; i < 10; i++) { ctx.beginPath(); ctx.moveTo(W / 2 + i * 60, hz); ctx.lineTo(W / 2 + i * 260, H); ctx.stroke(); }
  } else {
    if (e.stars) { const r = rng(7); for (let i = 0; i < 140; i++) { const x = r() * W, y = sh + r() * (hz - sh) * .95, s = r() * 4 + 1; ctx.globalAlpha = .4 + .6 * Math.abs(Math.sin(t * (1 + r() * 2) + i)); ctx.fillStyle = '#fff'; ctx.fillRect(x, y, s, s); } ctx.globalAlpha = 1; }
    if (e.moon) emoji(ctx, '🌕', W * .8, H * .14 + sh, 170, { shadow: false });
    if (e.sun) { const g = ctx.createRadialGradient(W * .82, H * .13 + sh, 20, W * .82, H * .13 + sh, 260); g.addColorStop(0, 'rgba(255,240,150,.9)'); g.addColorStop(1, 'rgba(255,240,150,0)'); ctx.fillStyle = g; ctx.fillRect(0, sh, W, H * .5); emoji(ctx, '☀️', W * .82, H * .13 + sh, 170, { shadow: false, rot: t * .2 }); }
    if (e.clouds) { for (let i = 0; i < 3; i++) { const x = ((i * 420 + t * (18 + i * 8)) % (W + 400)) - 200; emoji(ctx, '☁️', x, H * (.1 + i * .08) + sh, 150 - i * 20, { shadow: false, alpha: .95 }); } }
    if (e.spot) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; const g = ctx.createRadialGradient(W / 2, 0, 50, W / 2, H * .7, 700); g.addColorStop(0, 'rgba(255,230,160,.35)'); g.addColorStop(1, 'rgba(255,230,160,0)'); ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(W / 2 - 80, 0); ctx.lineTo(W / 2 + 80, 0); ctx.lineTo(W * .9, H * .8); ctx.lineTo(W * .1, H * .8); ctx.fill(); ctx.restore(); }
    if (e.mountains) { ctx.fillStyle = '#8fa7c4'; ctx.beginPath(); ctx.moveTo(0, hz); [[.1, .5], [.3, .66], [.48, .44], [.7, .62], [.88, .48], [1, .6]].forEach(([x, y]) => ctx.lineTo(x * W, y * H)); ctx.lineTo(W, hz); ctx.fill(); ctx.fillStyle = '#fff'; [[.48, .44], [.1, .5], [.88, .48]].forEach(([x, y]) => { ctx.beginPath(); ctx.moveTo(x * W, y * H); ctx.lineTo(x * W - 60, y * H + 70); ctx.lineTo(x * W + 60, y * H + 70); ctx.fill(); }); }
    if (e.skyline) { const r = rng(3); let x = -20; while (x < W) { const w = 90 + r() * 110, h = 260 + r() * 420; ctx.fillStyle = e.skyline; ctx.fillRect(x, hz - h, w, h); ctx.fillStyle = 'rgba(255,255,210,.55)'; for (let yy = hz - h + 30; yy < hz - 30; yy += 54) for (let xx = x + 18; xx < x + w - 24; xx += 36) if (r() > .35) ctx.fillRect(xx, yy, 16, 24); x += w + 12; } }
    if (e.sea) { const sy = hz - (e.underwater ? 0 : 130); ctx.fillStyle = e.sea; ctx.fillRect(0, sy, W, e.underwater ? H - sy : 140); ctx.strokeStyle = 'rgba(255,255,255,.5)'; ctx.lineWidth = 5; for (let k = 0; k < 4; k++) { ctx.beginPath(); for (let x = 0; x <= W; x += 20) ctx.lineTo(x, sy + 20 + k * 30 + Math.sin(x / 60 + t * 2 + k) * 6); ctx.stroke(); } if (e.underwater) { ctx.fillStyle = vgrad(ctx, 'rgba(10,80,140,0)', 'rgba(5,30,80,.6)', sy, H); ctx.fillRect(0, sy, W, H - sy); for (let i = 0; i < 18; i++) { const bx = (i * 137) % W, by = H - ((t * 90 + i * 211) % (H - sy)); ctx.strokeStyle = 'rgba(255,255,255,.6)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(bx + Math.sin(t + i) * 10, by, 8 + (i % 3) * 4, 0, 7); ctx.stroke(); } } }
    if (e.dunes) { ctx.fillStyle = '#f2c98a'; ctx.beginPath(); ctx.moveTo(0, hz); for (let x = 0; x <= W; x += 20) ctx.lineTo(x, hz - 60 - Math.sin(x / 180) * 50); ctx.lineTo(W, hz); ctx.fill(); }
    if (e.ground) { ctx.fillStyle = e.ground; ctx.fillRect(0, hz, W, H - hz + sh); ctx.fillStyle = e.g2; ctx.fillRect(0, hz, W, 26); }
    if (e.trees) { for (let i = 0; i < 6; i++) emoji(ctx, i % 2 ? '🌲' : '🌳', (i + .5) * W / 6, hz - 90 - (i % 2) * 30, 230 + (i % 3) * 30, { shadow: false }); }
    if (e.rain) { ctx.strokeStyle = 'rgba(200,220,255,.5)'; ctx.lineWidth = 3; for (let i = 0; i < 120; i++) { const x = (i * 97 + t * 200) % W, y = (i * 173 + t * 1400) % H; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - 12, y + 40); ctx.stroke(); } if (Math.sin(t * 3.1) > .985) { ctx.fillStyle = 'rgba(255,255,255,.5)'; ctx.fillRect(0, 0, W, H); } }
    if (e.snowfall) { ctx.fillStyle = '#fff'; for (let i = 0; i < 90; i++) { const x = (i * 131 + Math.sin(t + i) * 30) % W, y = (i * 211 + t * 120) % H; ctx.beginPath(); ctx.arc(x, y, 4 + (i % 4) * 2, 0, 7); ctx.fill(); } }
  }
  for (const [em, x, y, s] of e.decor || []) emoji(ctx, em, x * W, y * H + Math.sin(t * 1.3 + x * 9) * 4, s);
  return hz;
}

// ---------- stick figure ----------
// pose angles (radians, 0 = straight down). [upper, lower] per limb
const POSES = {
  stand:  { la: [.25, .1], ra: [-.25, -.1], ll: [.12, 0], rl: [-.12, 0] },
  wave:   { la: [.25, .1], ra: [-2.4, -2.9], ll: [.12, 0], rl: [-.12, 0], waveR: true },
  point:  { la: [.25, .1], ra: [-1.5, -1.55], ll: [.12, 0], rl: [-.12, 0] },
  cheer:  { la: [2.6, 2.9], ra: [-2.6, -2.9], ll: [.25, 0], rl: [-.25, 0], hop: true },
  think:  { la: [.25, .1], ra: [-.5, -2.6], ll: [.12, 0], rl: [-.12, 0] },
  shrug:  { la: [1.2, 2.2], ra: [-1.2, -2.2], ll: [.12, 0], rl: [-.12, 0] },
  panic:  { la: [2.3, 3.1], ra: [-2.3, -3.1], ll: [.3, 0], rl: [-.3, 0], shake: true },
  sad:    { la: [.08, .05], ra: [-.08, -.05], ll: [.08, 0], rl: [-.08, 0], slump: true },
  flex:   { la: [1.6, 3.0], ra: [-1.6, -3.0], ll: [.2, 0], rl: [-.2, 0] },
  sit:    { la: [.6, 1.1], ra: [-.6, -1.1], ll: [1.5, .1], rl: [1.3, -.1], sit: true },
  walk:   { walk: true }, run: { walk: true, run: true },
  lie:    { lie: true },
};

function drawStick(ctx, a, t, th) {
  // a: {x, y (feet, px), s, pose, face, color, acc (emoji hat), hold (emoji in hand), flip}
  const s = a.s || 1, ink = th.stickInk || th.ink || '#221c22';
  let pose = POSES[a.pose] || POSES.stand;
  const lw = 15 * s, head = 74 * s, torso = 165 * s, limb = 100 * s, leg = 120 * s;
  ctx.save();
  ctx.translate(a.x, a.y);
  if (a.flip) ctx.scale(-1, 1);
  ctx.fillStyle = 'rgba(0,0,0,.18)'; ctx.beginPath(); ctx.ellipse(0, 4, 95 * s, 16 * s, 0, 0, 7); ctx.fill();
  if (pose.lie) { ctx.translate(280 * s, -48 * s); ctx.rotate(-Math.PI / 2); pose = POSES.stand; }
  let la = pose.la, ra = pose.ra, ll = pose.ll, rl = pose.rl, bob = 0;
  if (pose.walk) {
    const sp = pose.run ? 11 : 7, amp = pose.run ? .7 : .45, ph = Math.sin(t * sp);
    ll = [ph * amp, Math.max(0, -ph) * .5]; rl = [-ph * amp, Math.max(0, ph) * .5];
    la = [-ph * amp * .9, -ph * amp * .9 - .3]; ra = [ph * amp * .9, ph * amp * .9 + .3];
    bob = Math.abs(Math.cos(t * sp)) * 8 * s;
  }
  if (pose.hop) bob = Math.abs(Math.sin(t * 6)) * 30 * s;
  if (pose.shake) ctx.translate(Math.sin(t * 50) * 4 * s, 0);
  const hipY = -(pose.sit ? leg * .55 : leg * 2) - bob;
  const shY = hipY - torso;
  const body = th.stickBody || ink;   // light limbs on dark themes; the face keeps the dark ink
  ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = body; ctx.lineWidth = lw;
  const limbTo = (x0, y0, ang, len) => [x0 + Math.sin(ang) * len, y0 + Math.cos(ang) * len];
  const drawLimb = (x0, y0, [a1, a2], len) => { const [x1, y1] = limbTo(x0, y0, a1, len); const [x2, y2] = limbTo(x1, y1, a2, len); ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); return [x2, y2]; };
  drawLimb(0, hipY, ll, leg); drawLimb(0, hipY, rl, leg);
  const slump = pose.slump ? 18 * s : 0;
  if (a.color) { ctx.save(); ctx.strokeStyle = a.color; ctx.lineWidth = lw * 2.6; ctx.beginPath(); ctx.moveTo(0, hipY - 6 * s); ctx.lineTo(slump * .6, shY + 30 * s); ctx.stroke(); ctx.restore(); }
  ctx.beginPath(); ctx.moveTo(0, hipY); ctx.lineTo(slump, shY); ctx.stroke();
  let waveRa = ra;
  if (pose.waveR) waveRa = [ra[0] + Math.sin(t * 9) * .25, ra[1] + Math.sin(t * 9) * .35];
  drawLimb(slump, shY + 14 * s, la, limb);
  const hand = drawLimb(slump, shY + 14 * s, waveRa, limb);
  const hx = slump * 1.4, hy = shY - head * .95;
  ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(hx, hy, head, 0, Math.PI * 2); ctx.fill(); ctx.lineWidth = lw * .85; ctx.stroke();
  drawFace(ctx, hx, hy, head, a.face || 'happy', t, ink);
  if (a.acc) emoji(ctx, a.acc, hx, hy - head * 1.05, head * 1.25, { flip: a.flip });
  if (a.hold) emoji(ctx, a.hold, hand[0] + 10 * s, hand[1] - 20 * s, 110 * s, { flip: a.flip, rot: Math.sin(t * 2) * .1 });
  ctx.restore();
  return { headX: a.x + (a.flip ? -hx : hx), headY: a.y + hy, head };
}

function drawFace(ctx, x, y, r, face, t, ink) {
  ctx.save(); ctx.translate(x, y); ctx.fillStyle = ink; ctx.strokeStyle = ink; ctx.lineCap = 'round';
  const blink = (t % 3.4) < .1 ? .15 : 1;
  const ex = r * .34, ey = -r * .1, er = r * .12;
  const eye = (dx, sc = 1) => { ctx.fillStyle = ink; ctx.beginPath(); ctx.ellipse(dx, ey, er * .8 * sc, er * 1.15 * blink * sc, 0, 0, 7); ctx.fill(); ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(dx + er * .25, ey - er * .35, er * .3 * sc, 0, 7); ctx.fill(); ctx.fillStyle = ink; };
  ctx.lineWidth = r * .1;
  if (face === 'love') { emoji(ctx, '❤️', -ex, ey, r * .42, { shadow: false }); emoji(ctx, '❤️', ex, ey, r * .42, { shadow: false }); }
  else if (face === 'dead') { [-ex, ex].forEach(dx => { ctx.beginPath(); ctx.moveTo(dx - er, ey - er); ctx.lineTo(dx + er, ey + er); ctx.moveTo(dx + er, ey - er); ctx.lineTo(dx - er, ey + er); ctx.stroke(); }); }
  else if (face === 'cool') { ctx.fillStyle = '#111'; rr(ctx, -r * .62, ey - r * .16, r * .56, r * .3, 10); ctx.fill(); rr(ctx, r * .06, ey - r * .16, r * .56, r * .3, 10); ctx.fill(); ctx.fillRect(-r * .1, ey - r * .1, r * .2, r * .06); ctx.fillStyle = ink; }
  else { const sc = face === 'shock' || face === 'scared' ? 1.35 : 1; eye(-ex, sc); eye(ex, sc); }
  ctx.lineWidth = r * .08;
  if (face === 'angry') { ctx.beginPath(); ctx.moveTo(-ex - er * 1.4, ey - er * 2.2); ctx.lineTo(-ex + er * 1.2, ey - er * 1.3); ctx.moveTo(ex + er * 1.4, ey - er * 2.2); ctx.lineTo(ex - er * 1.2, ey - er * 1.3); ctx.stroke(); }
  if (face === 'sad' || face === 'cry' || face === 'scared') { ctx.beginPath(); ctx.moveTo(-ex - er * 1.3, ey - er * 1.4); ctx.lineTo(-ex + er * 1.2, ey - er * 2.2); ctx.moveTo(ex + er * 1.3, ey - er * 1.4); ctx.lineTo(ex - er * 1.2, ey - er * 2.2); ctx.stroke(); }
  if (face === 'think') { ctx.beginPath(); ctx.moveTo(-ex - er, ey - er * 2); ctx.lineTo(-ex + er, ey - er * 2.3); ctx.stroke(); }
  ctx.lineWidth = r * .09; const my = r * .38;
  ctx.beginPath();
  switch (face) {
    case 'sad': case 'cry': ctx.arc(0, my + r * .22, r * .26, Math.PI * 1.15, Math.PI * 1.85); ctx.stroke(); break;
    case 'shock': case 'scared': ctx.ellipse(0, my, r * .14, r * .2 + Math.sin(t * 8) * r * .02, 0, 0, 7); ctx.fill(); break;
    case 'angry': ctx.moveTo(-r * .22, my + 6); ctx.quadraticCurveTo(0, my - r * .12, r * .22, my + 6); ctx.stroke(); break;
    case 'neutral': case 'think': case 'cool': case 'dead': ctx.moveTo(-r * .18, my); ctx.lineTo(r * .18, my); ctx.stroke(); break;
    case 'smirk': ctx.moveTo(-r * .18, my + 4); ctx.quadraticCurveTo(r * .1, my + 10, r * .26, my - r * .1); ctx.stroke(); break;
    default: ctx.arc(0, my - r * .12, r * .3, Math.PI * .15, Math.PI * .85); ctx.stroke();
  }
  if (face === 'cry') { ctx.fillStyle = '#4fb3ff'; const ty = ((t * 1.6) % 1) * r * .6; [-ex, ex].forEach(dx => { ctx.beginPath(); ctx.ellipse(dx, ey + er * 1.6 + ty, er * .5, er * .8, 0, 0, 7); ctx.fill(); }); }
  if (face === 'happy' || face === 'love') { ctx.fillStyle = 'rgba(255,120,120,.35)'; [-1, 1].forEach(sg => { ctx.beginPath(); ctx.ellipse(sg * r * .55, r * .2, r * .13, r * .08, 0, 0, 7); ctx.fill(); }); }
  ctx.restore();
}
