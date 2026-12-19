// ReelForge — scene templates. Each: SCENES[type](ctx, v, lt, dur, th, sc)
//   v = visual spec from the plan, lt = seconds into the scene, dur = scene length, th = theme, sc = scene (words etc.)
const DARK_ENVS = new Set(['night', 'dark', 'space', 'storm', 'stage']);
const fx = (v, d = .5) => (v === undefined ? d * W : v <= 1.5 ? v * W : v);   // fraction or px
const fy = (v, d = .5) => (v === undefined ? d * H : v <= 1.5 ? v * H : v);

function themeBg(ctx, th, t) {
  ctx.fillStyle = vgrad(ctx, th.bg[0], th.bg[1]); ctx.fillRect(0, 0, W, H);
  if (th.pattern === 'rays') {
    ctx.save(); ctx.translate(W / 2, H * .42); ctx.rotate(t * .15); ctx.fillStyle = hexA(th.accent, .07);
    for (let i = 0; i < 16; i++) { ctx.rotate(Math.PI / 8); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-90, -1600); ctx.lineTo(90, -1600); ctx.fill(); }
    ctx.restore();
  } else if (th.pattern === 'dots') {
    ctx.fillStyle = hexA(th.text, .06); for (let y = -60; y < H; y += 60) for (let x = (Math.abs(y / 60) % 2) * 30; x < W; x += 60) { ctx.beginPath(); ctx.arc(x, y + (t * 20 % 60), 4, 0, 7); ctx.fill(); }
  } else if (th.pattern === 'grid') {
    ctx.strokeStyle = hexA(th.text, .07); ctx.lineWidth = 2; const o = (t * 25) % 90;
    for (let x = -90 + o; x < W; x += 90) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = -90 + o; y < H; y += 90) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
  } else if (th.pattern === 'blobs') {
    for (let i = 0; i < 4; i++) { const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 520); const c = i % 2 ? th.accent : (th.accent2 || th.accent); g.addColorStop(0, hexA(c, .22)); g.addColorStop(1, hexA(c, 0)); ctx.save(); ctx.translate(W * (.2 + .6 * (((i * .37 + Math.sin(t * .3 + i)) % 1) + 1) % 1), H * (.15 + i * .22) + Math.cos(t * .4 + i) * 60); ctx.fillStyle = g; ctx.fillRect(-520, -520, 1040, 1040); ctx.restore(); }
  } else if (th.pattern === 'paper') {
    const r = rng(11); ctx.fillStyle = 'rgba(120,90,40,.05)'; for (let i = 0; i < 900; i++) ctx.fillRect(r() * W, r() * H, 2 + r() * 3, 2 + r() * 3);
    if (th.ruled) {   // notebook page: blue lines and a red margin
      ctx.strokeStyle = 'rgba(70,120,200,.28)'; ctx.lineWidth = 3; for (let y = 170; y < H; y += 76) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
      ctx.strokeStyle = 'rgba(220,60,60,.4)'; ctx.beginPath(); ctx.moveTo(120, 0); ctx.lineTo(120, H); ctx.stroke();
    }
  } else if (th.pattern === 'halftone') {   // comic-book dots that grow toward the corners
    ctx.fillStyle = hexA(th.accent2 || '#000', .16);
    for (let y = 0; y < H; y += 34) for (let x = (y / 34 % 2) * 17; x < W; x += 34) { const d = Math.hypot(x - W / 2, y - H * .42) / 1100; ctx.beginPath(); ctx.arc(x, y, 2 + d * 11, 0, 7); ctx.fill(); }
  }
}

function headline(ctx, str, th, lt, y = 330, o = {}) {
  if (!str) return;
  if (window.BANNER_ON && y < 520) y += 140;   // keep clear of the top banner
  const k = pop(lt, o.at || .05, .45);
  ctx.save(); ctx.translate(W / 2, y); ctx.scale(k, k);
  const size = o.size || 74;
  if (o.box !== false && th.headBox) {
    ctx.font = font(size, 800, th.family); const lines = wrap(ctx, String(str).toUpperCase(), 820);
    const lh = size * 1.15, bw = Math.min(940, Math.max(...lines.map(l => ctx.measureText(l).width)) + 80), bh = lines.length * lh + 50;
    ctx.fillStyle = th.headBox; rr(ctx, -bw / 2, -bh / 2, bw, bh, 26); ctx.fill();
  }
  text(ctx, str, 0, 0, { size, family: th.family, color: o.color || th.headColor || th.text, upper: true, maxW: 820, stroke: th.headBox ? null : th.textStroke, strokeW: 14, maxLines: 3 });
  ctx.restore();
}

const SCENES = {
  // ---------- big opening hook ----------
  hook(ctx, v, lt, dur, th) {
    themeBg(ctx, { ...th, pattern: th.pattern || 'rays' }, lt);
    const k = pop(lt, .05, .5), ax = animXform(v.anim || 'float', lt, 1);
    if (v.emoji) {
      const g = ctx.createRadialGradient(W / 2, 700, 10, W / 2, 700, 420); g.addColorStop(0, hexA(th.accent, .35)); g.addColorStop(1, hexA(th.accent, 0)); ctx.fillStyle = g; ctx.fillRect(0, 200, W, 1000);
      emoji(ctx, v.emoji, W / 2, 700 + ax.dy, 380, { scale: k * ax.sc, rot: ax.rot });
    }
    const words = String(v.text || '').split(/\s+/);
    const per = Math.min(.18, (dur * .5) / Math.max(1, words.length));
    const shown = words.filter((_, i) => lt > .15 + i * per).join(' ');
    if (shown) text(ctx, shown, W / 2, v.emoji ? 1110 : 820, { size: 104, family: th.family, color: th.text, upper: true, stroke: th.textStroke, strokeW: 18, maxLines: 4, maxW: 900 });
    if (v.sub) { ctx.globalAlpha = prog(lt, .9, .4); text(ctx, v.sub, W / 2, 1330, { size: 52, weight: 600, family: 'Inter', color: th.accent, maxW: 860 }); ctx.globalAlpha = 1; }
  },

  // ---------- kinetic typography from the voiceover words ----------
  kinetic(ctx, v, lt, dur, th, sc) {
    themeBg(ctx, { ...th, pattern: th.pattern || 'grid' }, lt);
    const words = sc.words || [];
    const norm = w => w.toLowerCase().replace(/[^a-z0-9%$]/g, '');
    const hi = new Set((v.highlight || []).map(norm));
    const lines = []; let cur = [];
    words.forEach((w, i) => { cur.push(w); const end = /[.,!?;:]$/.test(w.w); if (cur.length >= 2 || end || i === words.length - 1) { lines.push(cur); cur = []; } });
    const vis = lines.filter(l => lt >= l[0].s - .02).slice(-4);
    const baseY = 900 - (vis.length - 1) * 95;
    vis.forEach((l, i) => {
      const k = E.outBack(clamp((lt - l[0].s) / .25));
      const str = l.map(w => w.w).join(' ').replace(/[,.;:!?"]/g, '');
      const isHi = l.some(w => hi.has(norm(w.w)));
      const last = i === vis.length - 1;
      ctx.save(); ctx.translate(W / 2, baseY + i * 190); const s = lerp(1.35, 1, k); ctx.scale(s, s); ctx.globalAlpha = clamp(k * 1.5) * (last ? 1 : .72);
      ctx.font = font(140, 900, th.family); let tw = ctx.measureText(str.toUpperCase()).width; const sz = tw > 920 ? 140 * 920 / tw : 140; tw = Math.min(tw, 920);
      if (isHi) { ctx.fillStyle = th.accent; ctx.save(); ctx.rotate(-.03); rr(ctx, -tw / 2 - 30, -sz * .66, tw + 60, sz * 1.32, 16); ctx.fill(); ctx.restore(); }
      text(ctx, str, 0, 0, { size: sz, weight: 900, family: th.family, color: isHi ? (th.accentText || '#111') : th.text, upper: true, maxW: 960, maxLines: 1 });
      ctx.restore();
    });
    if (v.emoji) { const a = animXform('float', lt, 2); emoji(ctx, v.emoji, W / 2, 1380 + a.dy, 170, { scale: pop(lt, .1) }); }
  },

  // ---------- environment + stick actors + emoji props ----------
  scene(ctx, v, lt, dur, th) {
    const hz = drawEnv(ctx, v.env || 'park', lt, th);
    const feet = v.feet ? fy(v.feet) : Math.min(hz + 90, H * .68);
    const thA = DARK_ENVS.has(v.env) && !th.stickBody ? { ...th, stickBody: '#e9e9e9' } : th;   // envs without ground (space, dark) float actors at 68%
    (v.props || []).filter(p => p.back).forEach((p, i) => drawProp(ctx, p, lt, i));
    const heads = [];
    (v.actors || []).forEach((a, i) => {
      const x0 = fx(a.x, .5), x1 = a.to !== undefined ? fx(a.to) : x0;
      const mk = prog(lt, a.moveAt || 0, a.moveDur || Math.max(.8, dur * .7), E.inOutCubic);
      const x = lerp(x0, x1, mk);
      const moving = a.to !== undefined && mk > 0 && mk < 1;
      const enter = a.enter ? pop(lt, a.at || 0, .4) : 1;
      if (enter <= 0) return;
      ctx.save(); ctx.translate(x, feet); ctx.scale(enter, enter); ctx.translate(-x, -feet);
      const pose = moving ? (a.run ? 'run' : 'walk') : (a.pose || 'stand');
      const face = a.face2 && lt > (a.face2At ?? dur * .5) ? a.face2 : a.face;
      heads.push({ ...(th.rig === 'toon' ? drawToon : drawStick)(ctx, { ...a, x, y: feet + (a.dy || 0), s: a.s || 1.15, pose, face, flip: a.flip ?? (x1 < x0) }, lt + i * .37, thA), a });
      ctx.restore();
    });
    (v.props || []).filter(p => !p.back).forEach((p, i) => drawProp(ctx, p, lt, i + 3));
    heads.forEach(({ headX, headY, head, a }) => {
      if (!a.say) return;
      const at = a.sayAt ?? .25; if (lt < at) return;
      const k = pop(lt, at, .3);
      ctx.save(); ctx.font = font(46, 800, th.family);
      const lines = wrap(ctx, a.say, 440); const bw = Math.max(...lines.map(l => ctx.measureText(l).width)) + 70, bh = lines.length * 56 + 46;
      const bx = clamp(headX - bw / 2, 50, W - 50 - bw), by = Math.max(240, headY - head - 70 - bh);
      ctx.translate(headX, by + bh); ctx.scale(k, k); ctx.translate(-headX, -(by + bh));
      bubble(ctx, bx, by, bw, bh, '#fff', th.stickInk || th.ink, { bx: clamp(headX, bx + 50, bx + bw - 50), x: headX, y: headY - head - 14 });
      text(ctx, a.say, bx + bw / 2, by + bh / 2, { size: 46, family: th.family, color: th.stickInk || th.ink, maxW: 440 });
      ctx.restore();
    });
    if (v.headline) headline(ctx, v.headline, th, lt, 300);
  },

  // ---------- whiteboard: hand draws items one after another ----------
  whiteboard(ctx, v, lt, dur, th) {
    const paper = th.paper || '#F5EBD7';
    themeBg(ctx, { ...th, bg: [paper, paper], pattern: 'paper' }, 0);
    const items = v.items || [], n = items.length || 1;
    const slot = dur * .82 / n;
    let hand = null;
    items.forEach((it, i) => {
      const t0 = (it.at ?? i * slot) + .1, d = Math.min(it.dur || slot * .9, 2.2);
      if (lt < t0) return;
      const p = clamp((lt - t0) / d);
      const h = drawWB(ctx, it, p, lt - t0, th);
      if (p < 1 && h) hand = h;
    });
    if (hand) drawHand(ctx, hand[0], hand[1]);
  },

  // ---------- text-message story ----------
  chat(ctx, v, lt, dur, th) {
    const dark = th.chatDark;
    ctx.fillStyle = dark ? '#000' : '#fff'; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = dark ? '#1c1c1e' : '#f6f6f8'; ctx.fillRect(0, 0, W, 330);
    ctx.fillStyle = dark ? '#333' : '#ddd'; ctx.fillRect(0, 328, W, 2);
    ctx.fillStyle = dark ? '#3a3a3c' : '#c7c7cc'; ctx.beginPath(); ctx.arc(W / 2, 200, 62, 0, 7); ctx.fill();
    emoji(ctx, v.avatar || '🙂', W / 2, 200, 80, { shadow: false });
    text(ctx, v.name || 'Unknown', W / 2, 294, { size: 34, weight: 600, family: 'Inter', color: dark ? '#fff' : '#111' });
    const msgs = v.messages || [];
    const fresh = msgs.filter(m => m.at === undefined), step = dur * .88 / Math.max(1, fresh.length);
    let y = 390; const placed = [];
    msgs.forEach((m) => {
      const at = m.at ?? (fresh.indexOf(m) * step + (m.from === 'me' ? .1 : .5));
      const them = m.from !== 'me';
      if (lt < at - (them ? .45 : 0)) return;
      const typing = them && (m.typing || lt < at);
      ctx.font = font(46, 500, 'Inter'); const lines = typing ? [''] : wrap(ctx, m.text, 620);
      const bw = typing ? 150 : Math.max(...lines.map(l => ctx.measureText(l).width)) + 64, bh = lines.length * 60 + 40;
      placed.push({ m, lines, bw, bh, y, at, typing }); y += bh + 22 + (m.status && !typing ? 38 : 0);
    });
    const over = Math.max(0, y - 1480);
    placed.forEach(({ m, lines, bw, bh, y, at, typing }) => {
      const me = m.from === 'me', k = typing ? 1 : E.outBack(clamp((lt - at) / .3));
      const x = me ? W - 60 - bw : 60, yy = y - over;
      if (yy + bh < 335) return;
      ctx.save(); ctx.translate(me ? x + bw : x, yy + bh); ctx.scale(k, k); ctx.translate(-(me ? x + bw : x), -(yy + bh));
      rr(ctx, x, yy, bw, bh, 40); ctx.fillStyle = me ? (th.chatMe || '#0a84ff') : (dark ? '#262629' : '#e9e9eb'); ctx.fill();
      if (typing) { for (let d = 0; d < 3; d++) { ctx.fillStyle = '#8e8e93'; ctx.globalAlpha = .4 + .6 * Math.abs(Math.sin(lt * 6 + d)); ctx.beginPath(); ctx.arc(x + 45 + d * 30, yy + bh / 2, 10, 0, 7); ctx.fill(); } ctx.globalAlpha = 1; }
      else lines.forEach((l, j) => { ctx.font = font(46, 500, 'Inter'); ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.fillStyle = me ? '#fff' : (dark ? '#fff' : '#111'); ctx.fillText(l, x + 32, yy + 50 + j * 60); });
      ctx.restore();
      // optional read receipt under a message: "status": "Delivered" | "Seen 2:14 AM" (appears "statusAt" s into the scene)
      if (m.status && !typing && lt >= (m.statusAt ?? at + .5)) {
        ctx.save(); ctx.globalAlpha = clamp((lt - (m.statusAt ?? at + .5)) / .25);
        ctx.font = font(30, 500, 'Inter'); ctx.textAlign = me ? 'right' : 'left'; ctx.textBaseline = 'top'; ctx.fillStyle = dark ? '#8e8e93' : '#8e8e93';
        ctx.fillText(m.status, me ? x + bw - 10 : x + 10, yy + bh + 4); ctx.restore();
      }
    });
  },

  // ---------- countdown / ranking item ----------
  countdown(ctx, v, lt, dur, th) {
    themeBg(ctx, { ...th, pattern: 'rays' }, lt);
    const big = lerp(3, 1, E.outCubic(clamp(lt / .35)));
    ctx.save(); ctx.translate(W / 2, 500); ctx.scale(big, big); ctx.globalAlpha = clamp(lt / .2);
    text(ctx, '#' + v.n, 0, 0, { size: 230, weight: 900, family: th.family, color: th.accent, stroke: th.textStroke || '#000', strokeW: 22 });
    ctx.restore();
    const a = animXform(v.anim || 'float', lt, v.n);
    const g = ctx.createRadialGradient(W / 2, 880, 10, W / 2, 880, 330); g.addColorStop(0, hexA(th.accent2 || th.accent, .4)); g.addColorStop(1, hexA(th.accent2 || th.accent, 0)); ctx.fillStyle = g; ctx.fillRect(0, 550, W, 700);
    emoji(ctx, v.emoji, W / 2, 880 + a.dy, 300, { scale: pop(lt, .2, .5) * a.sc, rot: a.rot });
    ctx.save(); ctx.globalAlpha = prog(lt, .35, .3);
    text(ctx, v.title, W / 2, 1170, { size: 86, family: th.family, color: th.text, upper: true, stroke: th.textStroke, strokeW: 14, maxLines: 2, maxW: 900 });
    ctx.restore();
  },

  // ---------- one big number ----------
  stat(ctx, v, lt, dur, th) {
    themeBg(ctx, th, lt);
    const p = prog(lt, .15, Math.min(1.8, dur * .6), E.outQuint), val = Math.abs(v.value || 0) < 20 ? (v.value || 0) : (v.value || 0) * p;   // small numbers pop in whole
    const isYear = v.year || (!v.prefix && !v.suffix && !v.decimals && v.value >= 1000 && v.value <= 2100 && Number.isInteger(v.value));
    const str = v.display ? v.display : (v.prefix || '') + (isYear ? String(Math.round(val)) : fmtNum(val, v.decimals)) + (v.suffix || '');
    ctx.save(); ctx.translate(W / 2, 800); ctx.lineCap = 'round';
    ctx.lineWidth = 38; ctx.strokeStyle = hexA(th.text, .12); ctx.beginPath(); ctx.arc(0, 0, 330, 0, 7); ctx.stroke();
    ctx.strokeStyle = th.accent; ctx.beginPath(); ctx.arc(0, 0, 330, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * p * (v.ring ?? 1)); ctx.stroke();
    ctx.restore();
    if (v.emoji) emoji(ctx, v.emoji, W / 2, 640, 150, { scale: pop(lt, .1) });
    text(ctx, str, W / 2, 850, { size: 170, weight: 900, family: th.family, color: th.text, maxW: 580, maxLines: 1 });
    ctx.globalAlpha = prog(lt, .4, .4); text(ctx, v.label || '', W / 2, 1265, { size: 62, family: th.family, color: th.text, upper: true, maxW: 860, maxLines: 3 }); ctx.globalAlpha = 1;
  },

  // ---------- line chart ----------
  chart(ctx, v, lt, dur, th) {
    themeBg(ctx, th, lt);
    const vals = v.values || [1, 2, 3], mx = Math.max(...vals) * 1.1, mn = Math.min(0, ...vals);
    const x0 = 140, x1 = W - 140, y0 = 1250, y1 = 620;
    headline(ctx, v.title, th, lt, 340, { size: 64 });
    ctx.strokeStyle = hexA(th.text, .15); ctx.lineWidth = 3; for (let i = 0; i <= 4; i++) { const y = lerp(y0, y1, i / 4); ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(x1, y); ctx.stroke(); }
    const pts = vals.map((val, i) => [lerp(x0, x1, i / (vals.length - 1)), lerp(y0, y1, (val - mn) / (mx - mn))]);
    const p = prog(lt, .2, Math.min(2.5, dur * .7), E.inOutCubic) * (pts.length - 1);
    const seg = Math.min(Math.floor(p), pts.length - 1), f = p - seg;
    let tip = pts[seg];
    if (seg < pts.length - 1) tip = [lerp(pts[seg][0], pts[seg + 1][0], f), lerp(pts[seg][1], pts[seg + 1][1], f)];
    const path = () => { ctx.beginPath(); ctx.moveTo(...pts[0]); for (let i = 1; i <= seg; i++) ctx.lineTo(...pts[i]); ctx.lineTo(...tip); };
    path(); ctx.lineTo(tip[0], y0); ctx.lineTo(x0, y0); ctx.closePath(); ctx.fillStyle = vgrad(ctx, hexA(th.accent, .3), hexA(th.accent, 0), y1, y0); ctx.fill();
    ctx.save(); path(); ctx.lineWidth = 14; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = th.accent; ctx.shadowColor = hexA(th.accent, .5); ctx.shadowBlur = 24; ctx.stroke(); ctx.restore();
    ctx.fillStyle = th.accent; ctx.beginPath(); ctx.arc(tip[0], tip[1], 22, 0, 7); ctx.fill();
    const ival = seg < vals.length - 1 ? lerp(vals[seg], vals[seg + 1], f) : vals[seg];
    text(ctx, (v.prefix || '') + fmtNum(ival, v.decimals) + (v.suffix || ''), clamp(tip[0], 250, W - 250), tip[1] - 90, { size: 80, weight: 900, family: th.family, color: th.text, maxW: 480, maxLines: 1 });
    const L = v.labels || []; L.forEach((l, i) => { if (!l) return; text(ctx, l, lerp(x0, x1, i / Math.max(1, L.length - 1)), y0 + 60, { size: 34, weight: 600, family: 'Inter', color: hexA(th.text, .7), maxW: 200 }); });
  },

  // ---------- horizontal bars ----------
  bars(ctx, v, lt, dur, th) {
    themeBg(ctx, th, lt);
    headline(ctx, v.title, th, lt, 340, { size: 64 });
    const items = v.items || [], mx = Math.max(...items.map(i => i.value)) || 1, n = items.length;
    const top = window.BANNER_ON ? 660 : 580, gap = Math.min(190, (window.BANNER_ON ? 780 : 860) / Math.max(1, n));
    items.forEach((it, i) => {
      const t0 = .25 + i * Math.min(.6, dur * .6 / n), p = prog(lt, t0, .9, E.outQuint);
      const y = top + i * gap, bw = 500 * (it.value / mx) * p;
      ctx.globalAlpha = clamp((lt - t0) * 4);
      emoji(ctx, it.emoji, 150, y, 90);
      text(ctx, it.label, 220, y - 50, { size: 40, weight: 700, family: 'Inter', color: th.text, align: 'left', maxW: 700, maxLines: 1 });
      rr(ctx, 220, y - 16, Math.max(30, bw), 58, 29); ctx.fillStyle = i === (v.hi ?? 0) ? th.accent : (th.accent2 || hexA(th.text, .5)); ctx.fill();
      text(ctx, (v.prefix || '') + fmtNum(it.value * p, v.decimals) + (v.suffix || ''), 240 + Math.max(30, bw), y + 13, { size: 44, weight: 800, family: th.family, color: th.text, align: 'left', maxW: 260, maxLines: 1 });
      ctx.globalAlpha = 1;
    });
  },

  // ---------- A vs B ----------
  compare(ctx, v, lt, dur, th) {
    themeBg(ctx, th, lt);
    const sides = [v.left || {}, v.right || {}];
    const split = W / 2;
    sides.forEach((s, i) => {
      const x = i ? split : 0, w = W / 2, cx = x + w / 2;
      const slide = (1 - E.outCubic(clamp(lt / .45))) * (i ? 1 : -1) * 600;
      ctx.save(); ctx.translate(slide, 0);
      ctx.fillStyle = i ? hexA(th.accent2 || '#2e86de', .2) : hexA(th.accent, .2); ctx.fillRect(x, 0, w, H);
      text(ctx, s.title, cx, 430, { size: 60, family: th.family, color: th.text, upper: true, maxW: w - 70, maxLines: 2 });
      const a = animXform('float', lt, i);
      emoji(ctx, s.emoji, cx, 690 + a.dy, 220, { scale: pop(lt, .2 + i * .15) });
      (s.points || []).forEach((p, j) => { const t0 = .6 + j * .45 + i * .2; if (lt < t0) return; ctx.globalAlpha = prog(lt, t0, .25); text(ctx, p, cx, 930 + j * 125, { size: 40, weight: 700, family: 'Inter', color: th.text, maxW: w - 80, maxLines: 2 }); ctx.globalAlpha = 1; });
      if (v.winner === (i ? 'right' : 'left') && lt > dur * .6) emoji(ctx, '👑', cx, 300, 120, { scale: pop(lt, dur * .6) });
      ctx.restore();
    });
    const k = pop(lt, .35, .4); ctx.save(); ctx.translate(split, 690); ctx.scale(k, k);
    ctx.fillStyle = th.accent; ctx.beginPath(); ctx.arc(0, 0, 90, 0, 7); ctx.fill(); ctx.lineWidth = 10; ctx.strokeStyle = th.textStroke || '#000'; ctx.stroke();
    text(ctx, 'VS', 0, 4, { size: 76, weight: 900, family: th.family, color: th.accentText || '#111' }); ctx.restore();
  },

  // ---------- map route ----------
  map(ctx, v, lt, dur, th) {
    ctx.fillStyle = '#9fd3ee'; ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = 'rgba(255,255,255,.35)'; ctx.lineWidth = 2; for (let x = 0; x < W; x += 120) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); } for (let y = 0; y < H; y += 120) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    const r = rng(hash((v.from || '') + (v.to || '')));
    ctx.fillStyle = '#f2ead3'; ctx.strokeStyle = '#d8c9a3'; ctx.lineWidth = 6;
    const blobs = [[W * .24, H * .62], [W * .76, H * .32], [r() * W, 300 + r() * 1300], [r() * W, 300 + r() * 1300]];
    blobs.forEach(([cx, cy], i) => { const rad = 230 + r() * 200; ctx.beginPath(); for (let a = 0; a < 6.3; a += .3) { const rr2 = rad * (.75 + .25 * Math.sin(a * 3 + i)); ctx.lineTo(cx + Math.cos(a) * rr2, cy + Math.sin(a) * rr2 * 1.2); } ctx.closePath(); ctx.fill(); ctx.stroke(); });
    const A = [W * .24, H * .62], B = [W * .76, H * .32], C = [W * .42, H * .28];
    const T = Math.min(3, dur * .65), p = prog(lt, .4, T, E.inOutCubic);
    const q = k => [(1 - k) ** 2 * A[0] + 2 * (1 - k) * k * C[0] + k * k * B[0], (1 - k) ** 2 * A[1] + 2 * (1 - k) * k * C[1] + k * k * B[1]];
    ctx.setLineDash([26, 22]); ctx.lineWidth = 12; ctx.strokeStyle = th.accent || '#e63946'; ctx.lineCap = 'round'; ctx.beginPath();
    for (let k = 0; k <= p + 1e-6; k += .01) ctx.lineTo(...q(Math.min(k, p))); ctx.stroke(); ctx.setLineDash([]);
    [[A, v.fromEmoji || '📍', v.from, 0], [B, v.toEmoji || '🏁', v.to, .4 + T]].forEach(([P, e, label, at]) => {
      const k = pop(lt, at, .4); if (!k) return;
      emoji(ctx, e, P[0], P[1] - 70 * k, 140 * k);
      ctx.font = font(44, 800, th.family); const tw = ctx.measureText(label || '').width + 50; ctx.fillStyle = '#fff'; rr(ctx, P[0] - tw / 2, P[1] + 30, tw, 74, 37); ctx.fill();
      text(ctx, label, P[0], P[1] + 68, { size: 44, family: th.family, color: '#222', maxW: 460, maxLines: 1 });
    });
    const tip = q(p), tip2 = q(Math.min(1, p + .01));
    const plane = !v.vehicle || v.vehicle === '✈️';
    emoji(ctx, v.vehicle || '✈️', tip[0], tip[1], 130, { rot: Math.atan2(tip2[1] - tip[1], tip2[0] - tip[0]) + (plane ? Math.PI / 4 : 0) });
    if (v.label) { ctx.globalAlpha = prog(lt, .4 + T, .4); headline(ctx, v.label, { ...th, headBox: '#ffffff', headColor: '#222' }, lt, 300, { size: 58 }); ctx.globalAlpha = 1; }
  },

  // ---------- timeline ----------
  timeline(ctx, v, lt, dur, th) {
    themeBg(ctx, th, lt);
    const ev = v.events || [], n = ev.length;
    headline(ctx, v.title, th, lt, 300, { size: 62 });
    const top = 540, gap = Math.min(240, 900 / Math.max(1, n));
    const per = dur * .85 / Math.max(1, n);
    ctx.strokeStyle = hexA(th.text, .3); ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(200, top - 40); ctx.lineTo(200, top + gap * (n - 1) * prog(lt, .1, per * n, E.lin) + 40); ctx.stroke();
    ev.forEach((e, i) => {
      const t0 = .1 + i * per; if (lt < t0) return; const k = pop(lt, t0, .35), y = top + i * gap;
      ctx.fillStyle = th.accent; ctx.beginPath(); ctx.arc(200, y, Math.max(0, 26 * k), 0, 7); ctx.fill();
      ctx.save(); ctx.globalAlpha = clamp(k); ctx.translate((1 - k) * 80, 0);
      text(ctx, e.year, 270, y - 34, { size: 56, weight: 900, family: th.family, color: th.accent, align: 'left', maxW: 560, maxLines: 1 });
      text(ctx, e.label, 270, y + 30, { size: 40, weight: 600, family: 'Inter', color: th.text, align: 'left', maxW: 560, maxLines: 2 });
      emoji(ctx, e.emoji, 940, y, 110, { scale: Math.max(0, k) });
      ctx.restore();
    });
  },

  // ---------- checklist ----------
  list(ctx, v, lt, dur, th) {
    themeBg(ctx, th, lt);
    headline(ctx, v.title, th, lt, 330, { size: 68 });
    const items = v.items || [], n = items.length, per = dur * .8 / Math.max(1, n), gap = Math.min(200, 880 / Math.max(1, n));
    items.forEach((it, i) => {
      const t0 = .3 + i * per; if (lt < t0) return; const k = E.outBack(clamp((lt - t0) / .35)), y = (window.BANNER_ON ? 660 : 580) + i * gap;
      ctx.save(); ctx.translate((1 - k) * -300, 0); ctx.globalAlpha = clamp(k);
      ctx.fillStyle = th.card || hexA(th.text, .08); rr(ctx, 90, y - 75, W - 180, 150, 30); ctx.fill();
      emoji(ctx, it.e || '✅', 185, y, 90);
      text(ctx, it.t, 270, y, { size: 46, weight: 700, family: 'Inter', color: th.text, align: 'left', maxW: 680, maxLines: 2 });
      ctx.restore();
    });
  },

  // ---------- minimal quote ----------
  quote(ctx, v, lt, dur, th) {
    ctx.fillStyle = th.bg[0]; ctx.fillRect(0, 0, W, H);
    const n = 5, sw = 150, sh = 90, x0 = W / 2 - n * sw / 2, y0 = 1220;
    ctx.strokeStyle = th.text; ctx.lineWidth = 3;
    let dot = null;
    for (let i = 0; i < n; i++) {
      const p = prog(lt, .2 + i * .25, .4); if (!p) continue;
      const x = x0 + i * sw, y = y0 - i * sh; ctx.globalAlpha = p; ctx.strokeRect(x, y, sw, (i + 1) * sh * p); ctx.globalAlpha = 1;
      if (lt > .2 + i * .25 + .3) dot = [x + sw / 2, y - 22 - Math.abs(Math.sin((lt - i * .25) * 6)) * 30 * (i < n - 1 ? 1 : 0)];
    }
    if (dot) { ctx.fillStyle = th.text; ctx.beginPath(); ctx.arc(dot[0], dot[1], 18, 0, 7); ctx.fill(); if (lt > 1.6) { ctx.strokeStyle = hexA(th.text, .6); ctx.lineWidth = 2; ctx.beginPath(); ctx.ellipse(dot[0], dot[1], 70, 26, -.3, 0, Math.PI * 2 * prog(lt, 1.6, .8)); ctx.stroke(); } }
    ctx.globalAlpha = prog(lt, .3, .8);
    text(ctx, v.text, W / 2, 480, { size: 70, weight: 500, family: 'Lora', color: th.text, maxW: 860, lh: 1.3, maxLines: 5 });
    if (v.author) text(ctx, '— ' + v.author, W / 2, 740, { size: 40, weight: 500, family: 'Inter', color: hexA(th.text, .6) });
    ctx.globalAlpha = 1;
  },

  // ---------- big reveal ----------
  reveal(ctx, v, lt, dur, th) {
    themeBg(ctx, { ...th, pattern: 'rays' }, lt * 2);
    const k = pop(lt, .1, .55), a = animXform(v.anim || 'pulse', lt, 3);
    const g = ctx.createRadialGradient(W / 2, 760, 10, W / 2, 760, Math.max(20, 520 * k)); g.addColorStop(0, hexA(th.glow || '#ffffff', .6)); g.addColorStop(1, hexA(th.glow || '#ffffff', 0)); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    emoji(ctx, v.emoji, W / 2, 760 + a.dy, 400, { scale: k * a.sc, rot: a.rot });
    ctx.globalAlpha = prog(lt, .45, .3);
    text(ctx, v.label, W / 2, 1150, { size: 96, weight: 900, family: th.family, color: th.text, upper: true, stroke: th.textStroke, strokeW: 16, maxW: 900, maxLines: 2 });
    if (v.sub) text(ctx, v.sub, W / 2, 1310, { size: 48, weight: 600, family: 'Inter', color: th.accent, maxW: 860, maxLines: 2 });
    ctx.globalAlpha = 1;
  },

  // ---------- emoji collage on a themed background or environment ----------
  props(ctx, v, lt, dur, th) {
    if (v.env) drawEnv(ctx, v.env, lt, th); else themeBg(ctx, th, lt);
    (v.props || []).forEach((p, i) => drawProp(ctx, p, lt, i));
    if (v.headline) headline(ctx, v.headline, th, lt, 320);
  },
};

function fmtNum(x, dec) {
  dec = dec || 0; const a = Math.abs(x);
  if (dec === 0 && a >= 1e9) return (x / 1e9).toFixed(1).replace(/\.0$/, '') + 'B';
  if (dec === 0 && a >= 1e6) return (x / 1e6).toFixed(1).replace(/\.0$/, '') + 'M';
  if (dec === 0 && a >= 1e5) return (x / 1e3).toFixed(0) + 'K';
  return x.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec });
}

function drawProp(ctx, p, lt, i) {
  const at = p.at || 0; if (lt < at) return;
  const k = p.noPop ? 1 : pop(lt, at, .4), a = animXform(p.anim, lt, i);
  let x = fx(p.x, .5), y = fy(p.y, .5);
  if (p.tx !== undefined || p.ty !== undefined) { const m = prog(lt, at, p.moveDur || 1.5, E.inOutCubic); x = lerp(x, fx(p.tx ?? p.x), m); y = lerp(y, fy(p.ty ?? p.y), m); }
  if (p.fall) y = lerp(-200, y, E.outCubic(clamp((lt - at) / .6)));
  if (CUSTOM[p.e]) { ctx.save(); ctx.translate(x, y + a.dy); ctx.scale(k * a.sc, k * a.sc); if (p.alpha !== undefined) ctx.globalAlpha *= p.alpha; CUSTOM[p.e](ctx, p.size || 160, lt, p); ctx.restore(); }
  else emoji(ctx, p.e, x, y + a.dy, p.size || 160, { scale: k * a.sc, rot: a.rot + (p.rot || 0), flip: p.flip, alpha: p.alpha });
  if (p.label) text(ctx, p.label, x, y + (p.size || 160) * .72, { size: p.labelSize || 42, family: 'Poppins', color: p.labelColor || '#222', maxW: 460, stroke: p.labelStroke || '#fff', strokeW: 10, maxLines: 2 });
}

// ---------- whiteboard item drawer: returns pen position [x,y] ----------
function drawWB(ctx, it, p, lt, th) {
  const ink = it.color === 'accent' ? (th.accent || '#e4572e') : it.color === 'blue' ? (th.accent2 || '#2e86de') : (th.ink || '#2b2b2b');
  ctx.save(); ctx.strokeStyle = ink; ctx.fillStyle = ink; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  let pen = null;
  const x = fx(it.x, .5), y = fy(it.y, .5);
  switch (it.k) {
    case 'text': {
      const size = it.size || 70; ctx.font = font(size, it.weight || 700, it.font || 'Poppins');
      const str = it.text || '', lines = wrap(ctx, str, it.maxW || 860), nshow = Math.floor(str.length * p);
      let used = 0; const lh = size * 1.18, y0 = y - (lines.length - 1) * lh / 2;
      lines.forEach((ln, i) => {
        const part = ln.slice(0, Math.max(0, nshow - used)); used += ln.length + 1;
        if (!part) return; ctx.textBaseline = 'middle';
        const full = ctx.measureText(ln).width, lx = x - full / 2;
        ctx.textAlign = 'left'; ctx.fillText(part, lx, y0 + i * lh);
        pen = [lx + ctx.measureText(part).width, y0 + i * lh + size * .3];
      });
      break;
    }
    case 'emoji': {
      const s = it.size || 260, ink2 = clamp(p / .7), col = clamp((p - .7) / .3);
      ctx.save(); ctx.beginPath(); ctx.rect(x - s * .6, y - s, s * 1.2 * ink2, s * 2); ctx.clip();
      emoji(ctx, it.e, x, y, s, { filter: 'grayscale(1) contrast(2.2) brightness(1.05)', shadow: false, alpha: 1 - col });
      ctx.restore();
      if (col > 0) emoji(ctx, it.e, x, y, s, { alpha: col, shadow: false });
      pen = [x - s * .6 + s * 1.2 * ink2, y + Math.sin(lt * 20) * s * .3];
      break;
    }
    case 'stick': {
      const h = 560 * (it.s || 1);
      ctx.save(); ctx.beginPath(); ctx.rect(0, y - h - 40, W, (h + 60) * p); ctx.clip();
      drawStick(ctx, { x, y, s: it.s || 1, pose: it.pose, face: it.face, acc: it.acc, hold: it.hold, flip: it.flip }, lt, { ...th, stickInk: ink });
      ctx.restore();
      pen = [x + Math.sin(lt * 14) * 60 * (it.s || 1), y - h - 40 + (h + 60) * p];
      break;
    }
    case 'arrow': {
      const x2 = fx(it.x2), y2 = fy(it.y2), ex = lerp(x, x2, p), ey = lerp(y, y2, p);
      ctx.lineWidth = it.w || 12; ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo((x + ex) / 2 + 20, (y + ey) / 2 - 30 * p, ex, ey); ctx.stroke();
      if (p > .9) { const a = Math.atan2(y2 - y, x2 - x); ctx.beginPath(); ctx.moveTo(x2, y2); ctx.lineTo(x2 - 50 * Math.cos(a - .45), y2 - 50 * Math.sin(a - .45)); ctx.moveTo(x2, y2); ctx.lineTo(x2 - 50 * Math.cos(a + .45), y2 - 50 * Math.sin(a + .45)); ctx.stroke(); }
      pen = [ex, ey]; break;
    }
    case 'circle': {
      const r = fx(it.r || .15), sy = it.sy || .8; ctx.lineWidth = it.w || 10; ctx.beginPath(); ctx.ellipse(x, y, r, r * sy, -.1, 0, Math.PI * 2.1 * p); ctx.stroke();
      const a = Math.PI * 2.1 * p; pen = [x + Math.cos(a) * r, y + Math.sin(a) * r * sy]; break;
    }
    case 'underline': {
      const w = fx(it.w || .5); ctx.lineWidth = 12; ctx.beginPath(); for (let k = 0; k <= p; k += .02) ctx.lineTo(x - w / 2 + w * k, y + Math.sin(k * 12) * 6); ctx.stroke();
      pen = [x - w / 2 + w * p, y]; break;
    }
    case 'box': {
      const w = fx(it.w || .6), h = fy(it.h || .1), per = 2 * (w + h), L = per * p;
      const pts = [[x - w / 2, y - h / 2], [x + w / 2, y - h / 2], [x + w / 2, y + h / 2], [x - w / 2, y + h / 2], [x - w / 2, y - h / 2]];
      ctx.lineWidth = 9; ctx.beginPath(); ctx.moveTo(...pts[0]); let rem = L, last = pts[0];
      for (let i = 1; i < 5 && rem > 0; i++) { const seg = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]), k = Math.min(1, rem / seg); last = [lerp(pts[i - 1][0], pts[i][0], k), lerp(pts[i - 1][1], pts[i][1], k)]; ctx.lineTo(...last); rem -= seg; }
      ctx.stroke(); pen = last; break;
    }
    case 'check': case 'cross': {
      const s = it.size || 90; ctx.lineWidth = 16; ctx.strokeStyle = it.k === 'check' ? '#2a9d55' : '#d62828'; ctx.beginPath();
      const p1 = clamp(p * 2), p2 = clamp(p * 2 - 1);
      if (it.k === 'check') { const a = [x - s * .5, y], b = [x - s * .1, y + s * .4], c = [x + s * .6, y - s * .5]; ctx.moveTo(...a); ctx.lineTo(lerp(a[0], b[0], p1), lerp(a[1], b[1], p1)); if (p2 > 0) ctx.lineTo(lerp(b[0], c[0], p2), lerp(b[1], c[1], p2)); pen = p2 > 0 ? [lerp(b[0], c[0], p2), lerp(b[1], c[1], p2)] : [lerp(a[0], b[0], p1), lerp(a[1], b[1], p1)]; }
      else { ctx.moveTo(x - s * .5, y - s * .5); ctx.lineTo(x - s * .5 + s * p1, y - s * .5 + s * p1); if (p2 > 0) { ctx.moveTo(x + s * .5, y - s * .5); ctx.lineTo(x + s * .5 - s * p2, y - s * .5 + s * p2); } pen = [x, y]; }
      ctx.stroke(); break;
    }
  }
  ctx.restore();
  return pen;
}

// hand-drawn props for things emoji does not have. Drawn centred on (0,0), height ~= size*1.6
const CUSTOM = {
  // horror silhouette: pale dress, long black hair hiding the face, faint glow and sway ("e": "ghost")
  ghost(ctx, size, t, p) {
    const s = size / 160, sway = Math.sin(t * 1.3) * 4 * s;
    ctx.save(); ctx.translate(sway, 0); if (p.flip) ctx.scale(-1, 1);
    const g = ctx.createRadialGradient(0, -20 * s, 10 * s, 0, -20 * s, 170 * s); g.addColorStop(0, 'rgba(200,220,255,.18)'); g.addColorStop(1, 'rgba(200,220,255,0)');
    ctx.fillStyle = g; ctx.fillRect(-180 * s, -200 * s, 360 * s, 360 * s);
    ctx.fillStyle = '#d9dde3'; ctx.beginPath(); ctx.moveTo(-26 * s, -78 * s); ctx.lineTo(26 * s, -78 * s); ctx.lineTo(52 * s, 128 * s);
    for (let i = 0; i <= 8; i++) ctx.lineTo((52 - i * 13) * s, (128 + (i % 2 ? 10 : 0) + Math.sin(t * 3 + i) * 3) * s);
    ctx.closePath(); ctx.fill();
    ctx.strokeStyle = '#c9ced6'; ctx.lineWidth = 9 * s; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(-24 * s, -66 * s); ctx.lineTo(-40 * s, 20 * s); ctx.moveTo(24 * s, -66 * s); ctx.lineTo(40 * s, 20 * s); ctx.stroke();
    ctx.fillStyle = '#e8e2d8'; ctx.beginPath(); ctx.ellipse(0, -108 * s, 24 * s, 30 * s, 0, 0, 7); ctx.fill();
    ctx.fillStyle = '#060606'; ctx.beginPath(); ctx.moveTo(-30 * s, -112 * s); ctx.quadraticCurveTo(-34 * s, -150 * s, 0, -146 * s); ctx.quadraticCurveTo(34 * s, -150 * s, 30 * s, -112 * s);
    ctx.lineTo(36 * s, 10 * s); ctx.lineTo(14 * s, -2 * s); ctx.lineTo(6 * s, -80 * s); ctx.lineTo(-6 * s, -80 * s); ctx.lineTo(-14 * s, -2 * s); ctx.lineTo(-36 * s, 10 * s); ctx.closePath(); ctx.fill();
    ctx.fillRect(-12 * s, -112 * s, 24 * s, 40 * s);   // hair over the face
    if (p.eyes) { ctx.fillStyle = '#d10000'; ctx.beginPath(); ctx.arc(-5 * s, -104 * s, 2.6 * s, 0, 7); ctx.arc(7 * s, -104 * s, 2.6 * s, 0, 7); ctx.fill(); }
    ctx.restore();
  },
  emu(ctx, size, t, p) {
    const s = size / 160, step = Math.sin(t * 9);
    ctx.save(); if (p.flip) ctx.scale(-1, 1);
    ctx.strokeStyle = '#3b2a1a'; ctx.lineWidth = 7 * s; ctx.lineCap = 'round';
    [[-14, step], [14, -step]].forEach(([dx, ph]) => { ctx.beginPath(); ctx.moveTo(dx * s, 10 * s); ctx.lineTo((dx + ph * 18) * s, 55 * s); ctx.lineTo((dx + ph * 18 + 12) * s, 80 * s); ctx.stroke(); });
    ctx.fillStyle = '#6b4f35'; ctx.beginPath(); ctx.ellipse(0, -10 * s, 62 * s, 42 * s, -.15, 0, 7); ctx.fill();
    ctx.fillStyle = 'rgba(0,0,0,.18)'; for (let i = 0; i < 7; i++) { ctx.beginPath(); ctx.ellipse((-40 + i * 13) * s, (-14 + (i % 2) * 10) * s, 9 * s, 5 * s, .5, 0, 7); ctx.fill(); }
    ctx.strokeStyle = '#7a8ca8'; ctx.lineWidth = 12 * s; ctx.beginPath(); ctx.moveTo(40 * s, -30 * s); ctx.quadraticCurveTo(62 * s, -70 * s, 52 * s, -105 * s); ctx.stroke();
    ctx.fillStyle = '#4a5a72'; ctx.beginPath(); ctx.ellipse(56 * s, -112 * s, 15 * s, 12 * s, .2, 0, 7); ctx.fill();
    ctx.fillStyle = '#2b2b2b'; ctx.beginPath(); ctx.moveTo(68 * s, -114 * s); ctx.lineTo(84 * s, -108 * s); ctx.lineTo(68 * s, -104 * s); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(60 * s, -116 * s, 4.5 * s, 0, 7); ctx.fill(); ctx.fillStyle = '#000'; ctx.beginPath(); ctx.arc(61 * s, -116 * s, 2.5 * s, 0, 7); ctx.fill();
    ctx.restore();
  },
  lighthouse(ctx, size, t, p) {
    const h = size * 1.6, wb = size * .5, wt = size * .3, top = -h / 2;
    if (p.lit) { ctx.save(); ctx.rotate(Math.sin(t * 1.2) * .5); const g = ctx.createLinearGradient(0, 0, size * 4, 0); g.addColorStop(0, 'rgba(255,240,170,.75)'); g.addColorStop(1, 'rgba(255,240,170,0)'); ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(0, top + size * .12); ctx.lineTo(size * 4, top - size * .6); ctx.lineTo(size * 4, top + size * .8); ctx.fill(); ctx.restore(); }
    for (let i = 0; i < 5; i++) { const y0 = top + size * .3 + i * (h - size * .3) / 5, y1 = y0 + (h - size * .3) / 5, k0 = (y0 - top) / h, k1 = (y1 - top) / h;
      ctx.fillStyle = i % 2 ? '#f4f1ea' : '#c62828'; ctx.beginPath(); ctx.moveTo(-lerp(wt, wb, k0) / 2, y0); ctx.lineTo(lerp(wt, wb, k0) / 2, y0); ctx.lineTo(lerp(wt, wb, k1) / 2, y1); ctx.lineTo(-lerp(wt, wb, k1) / 2, y1); ctx.fill(); }
    ctx.fillStyle = p.lit ? '#ffe680' : '#33363d'; ctx.fillRect(-wt * .45, top + size * .08, wt * .9, size * .22);
    ctx.fillStyle = '#222'; ctx.beginPath(); ctx.moveTo(-wt * .6, top + size * .1); ctx.lineTo(0, top - size * .08); ctx.lineTo(wt * .6, top + size * .1); ctx.fill();
    ctx.fillRect(-wt * .65, top + size * .29, wt * 1.3, size * .04);
    ctx.strokeStyle = 'rgba(0,0,0,.35)'; ctx.lineWidth = 4; ctx.strokeRect(-wb / 2, h / 2 - 4, wb, 4);
  },
};
