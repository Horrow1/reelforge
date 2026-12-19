// ReelForge — engine core: themes, frame loop, captions, transitions, overlays.
// Driven by render.mjs:  await setup(plan);  frames(t0, n, fps) -> [jpeg dataURL, ...]
const THEMES = {
  toon:        { bg: ['#fff1cc', '#ffd98a'], text: '#221c22', ink: '#221c22', accent: '#ff5a36', accent2: '#3fa7ff', accentText: '#fff', family: 'Poppins', caption: 'pop', transition: 'whip', grain: .03, headBox: '#ffffff', headColor: '#221c22', pattern: 'dots', rig: 'toon' },
  clay:        { bg: ['#fbe7da', '#e9d3f2'], text: '#2b2140', ink: '#2b2140', accent: '#ff7a59', accent2: '#7c6cf2', accentText: '#fff', family: 'Poppins', caption: 'pop', transition: 'fade', grain: .02, vignette: .25, headBox: '#ffffff', headColor: '#2b2140', pattern: 'blobs', rig: 'toon', clay: true },
  comic:       { bg: ['#ffe45c', '#ffb21f'], text: '#ffffff', ink: '#111', accent: '#e8202a', accent2: '#1d3bff', accentText: '#fff', family: 'Montserrat', caption: 'box', transition: 'flash', flashColor: '#ffffff', textStroke: '#000', headBox: '#ffffff', headColor: '#111', pattern: 'halftone', rig: 'toon' },
  spooky:      { bg: ['#120826', '#2b1450'], text: '#f3ecff', ink: '#120826', accent: '#9dff5c', accent2: '#b07cff', accentText: '#120826', family: 'Poppins', caption: 'pop', transition: 'flash', flashColor: '#000000', grain: .08, vignette: .65, glow: '#9dff5c', textStroke: '#000', pattern: 'blobs', rig: 'toon', toonInk: '#0b0614' },
  facts:       { bg: ['#0d0d0f', '#1d1d24'], text: '#ffffff', ink: '#111', accent: '#ffd400', accent2: '#00d1ff', accentText: '#111', family: 'Montserrat', caption: 'pop', transition: 'zoom', textStroke: '#000', grain: .03, pattern: 'grid', glow: '#ffd400', card: '#1c1c22' },
  sketch:      { bg: ['#fdfcf5', '#fdfcf5'], paper: '#fdfcf5', text: '#33333d', ink: '#33333d', accent: '#e4572e', accent2: '#2e86de', family: 'Poppins', caption: 'ink', transition: 'wipe', grain: .03, camera: 'still', ruled: true },
  stickman:    { bg: ['#fff6d8', '#ffe3a3'], text: '#221c22', ink: '#221c22', accent: '#ff5a36', accent2: '#3fa7ff', accentText: '#fff', family: 'Poppins', caption: 'pop', transition: 'whip', grain: .035, headBox: '#ffffff', headColor: '#221c22', pattern: 'dots' },
  whiteboard:  { bg: ['#F5EBD7', '#F5EBD7'], paper: '#F5EBD7', text: '#2b2b2b', ink: '#2b2b2b', accent: '#e4572e', accent2: '#2e86de', family: 'Poppins', caption: 'ink', transition: 'wipe', grain: .03, camera: 'still' },
  kinetic:     { bg: ['#0b0b10', '#1a1a26'], text: '#ffffff', ink: '#111', accent: '#ffe600', accent2: '#ff2e63', accentText: '#111', family: 'Montserrat', caption: 'pop', transition: 'zoom', grain: .06, pattern: 'grid', textStroke: '#000' },
  documentary: { bg: ['#0e0c0a', '#2a2018'], text: '#f4ead8', ink: '#221c22', accent: '#e0a84a', accent2: '#8c6b3e', accentText: '#111', family: 'Inter Tight', caption: 'minimal', transition: 'fade', grain: .08, vignette: .6, pattern: 'blobs', glow: '#e0a84a' },
  chat:        { bg: ['#ffffff', '#ffffff'], text: '#111', ink: '#111', accent: '#0a84ff', family: 'Inter', caption: 'none', transition: 'cut', camera: 'still' },
  chatdark:    { bg: ['#000000', '#000000'], text: '#fff', ink: '#111', accent: '#0a84ff', family: 'Inter', caption: 'none', transition: 'cut', chatDark: true, camera: 'still', chatMe: '#30d158' },
  countdown:   { bg: ['#120024', '#2b0a4f'], text: '#ffffff', ink: '#221c22', accent: '#ffd400', accent2: '#ff3d81', accentText: '#111', family: 'Montserrat', caption: 'pop', transition: 'zoom', textStroke: '#000', grain: .05, pattern: 'rays' },
  data:        { bg: ['#ffffff', '#eef2f8'], text: '#111827', ink: '#111827', accent: '#2563eb', accent2: '#94a3b8', accentText: '#fff', family: 'Inter Tight', caption: 'box', transition: 'slide', pattern: 'grid', card: '#ffffff' },
  minimal:     { bg: ['#000000', '#000000'], text: '#ffffff', ink: '#fff', accent: '#ffffff', family: 'Inter', caption: 'minimal', transition: 'fade', camera: 'still' },
  horror:      { bg: ['#050505', '#1a0606'], text: '#f1e9e9', ink: '#111', stickInk: '#111', stickBody: '#d6d6d6', accent: '#d10000', accent2: '#5a0000', accentText: '#fff', family: 'Inter Tight', caption: 'horror', transition: 'flash', flashColor: '#000000', grain: .14, vignette: .85, flicker: true, glow: '#d10000', textStroke: '#000' },
  motivation:  { bg: ['#ff7a18', '#af002d'], text: '#ffffff', ink: '#221c22', accent: '#ffe259', accent2: '#ffa751', accentText: '#111', family: 'Montserrat', caption: 'pop', transition: 'zoom', textStroke: '#000', pattern: 'blobs', grain: .04 },
  kids:        { bg: ['#7ee8fa', '#eec0c6'], text: '#2d1b4e', ink: '#2d1b4e', accent: '#ff4d8d', accent2: '#7b2ff7', accentText: '#fff', family: 'Poppins', caption: 'pop', transition: 'whip', pattern: 'dots', headBox: '#ffffff' },
  news:        { bg: ['#0b1e3f', '#12305f'], text: '#ffffff', ink: '#221c22', accent: '#e10600', accent2: '#ffcc00', accentText: '#fff', family: 'Inter Tight', caption: 'box', transition: 'slide', banner: 'BREAKING', pattern: 'grid', grain: .03 },
  money:       { bg: ['#05140c', '#0d2b1a'], text: '#eafff2', ink: '#221c22', accent: '#22c55e', accent2: '#facc15', accentText: '#05140c', family: 'Montserrat', caption: 'pop', transition: 'zoom', pattern: 'grid', textStroke: '#000', glow: '#22c55e' },
  science:     { bg: ['#06142e', '#0f2c5c'], text: '#e8f1ff', ink: '#221c22', accent: '#38bdf8', accent2: '#a78bfa', accentText: '#06142e', family: 'Inter Tight', caption: 'pop', transition: 'whip', pattern: 'dots', textStroke: '#000', glow: '#38bdf8' },
  romance:     { bg: ['#2b0f2e', '#7a1f4f'], text: '#fff0f6', ink: '#221c22', accent: '#ff7eb6', accent2: '#ffd1e3', accentText: '#2b0f2e', family: 'Poppins', caption: 'pop', transition: 'fade', pattern: 'blobs', grain: .05, glow: '#ff7eb6' },
};

let RS = 1, PLAN, TH, cv, ctx, bufA, bufB, cA, cB, GRAIN, CAPS = [];
const DEFAULT_CAPTION_OFF = new Set(['kinetic', 'chat', 'hook']);

async function loadFonts() {
  const F = [
    ['Poppins', 'fonts/poppins-latin-400-normal.woff2', '400'], ['Poppins', 'fonts/Poppins-Bold.ttf', '600 900'],
    ['Inter', 'fonts/inter-500-normal.woff2', '400 500'], ['Inter', 'fonts/inter-600-normal.woff2', '600'], ['Inter', 'fonts/inter-700-normal.woff2', '700 900'],
    ['Inter Tight', 'fonts/inter-tight-latin-700-normal.woff2', '400 700'], ['Inter Tight', 'fonts/inter-tight-latin-800-normal.woff2', '800 900'],
    ['Montserrat', 'fonts/montserrat-latin-800-normal.woff2', '400 800'], ['Montserrat', 'fonts/montserrat-latin-900-normal.woff2', '900'],
    ['Lora', 'fonts/Lora-Variable.ttf', '400 700'], ['JetBrains Mono', 'fonts/jetbrains-mono-latin-500-normal.woff2', '400 700'],
  ];
  await Promise.all(F.map(async ([fam, url, weight]) => { const f = new FontFace(fam, `url(${url})`, { weight }); await f.load(); document.fonts.add(f); }));
  // optional script / emoji fonts (installed by install.sh); a missing one just falls back to system fonts
  const OPT = [['Noto Sans Devanagari', 'fonts/NotoSansDevanagari.ttf', '100 900'], ['Noto Nastaliq Urdu', 'fonts/NotoNastaliqUrdu.ttf', '400 700'],
    ['Noto Color Emoji', 'fonts/NotoColorEmoji.ttf', '400']];
  await Promise.all(OPT.map(async ([fam, url, weight]) => { try { const f = new FontFace(fam, `url(${url})`, { weight }); await f.load(); document.fonts.add(f); } catch (e) { /* not installed */ } }));
}

function loadImg(src) { return new Promise(r => { const i = new Image(); i.onload = () => r(i); i.onerror = () => r(null); i.src = src; }); }

function buildCaptions(words, scenes) {
  // groups of up to 3 words (2 for the punchy styles), broken at punctuation and at scene cuts
  const maxN = TH.caption === 'pop' || TH.caption === 'horror' ? 2 : 3;
  const groups = []; let cur = [];
  const sceneOf = t => scenes.findIndex(s => t >= s.start && t < s.end);
  words.forEach((w, i) => {
    if (cur.length && sceneOf(w.s) !== sceneOf(cur[0].s)) { groups.push(cur); cur = []; }
    cur.push(w);
    const chars = cur.map(x => x.w).join(' ').length;
    if (cur.length >= maxN || /[.,!?;:।؟،。！？]$/.test(w.w) || chars > 16 || i === words.length - 1) { groups.push(cur); cur = []; }
  });
  if (cur.length) groups.push(cur);
  return groups.map((g, i) => ({ words: g, s: g[0].s, e: Math.min(g[g.length - 1].e + .35, groups[i + 1] ? groups[i + 1][0].s : 1e9) }));
}

window.setup = async (plan) => {
  PLAN = plan;
  TH = { ...(THEMES[plan.theme] || THEMES.stickman), ...(plan.themeOverrides || {}) };
  // the scene layouts are written on a 1080x1920 grid; plan.render.scale draws them sharper (2 = 2160x3840 / 4K)
  const R = plan.render || {}; RS = R.scale || 1;
  const CW = R.w || Math.round(W * RS), CH = R.h || Math.round(H * RS);
  cv = document.getElementById('c'); cv.width = CW; cv.height = CH; ctx = cv.getContext('2d');
  bufA = document.createElement('canvas'); bufA.width = CW; bufA.height = CH; cA = bufA.getContext('2d');
  bufB = document.createElement('canvas'); bufB.width = CW; bufB.height = CH; cB = bufB.getContext('2d');
  await loadFonts();
  GRAIN = document.createElement('canvas'); GRAIN.width = GRAIN.height = 256; const g = GRAIN.getContext('2d'); const id = g.createImageData(256, 256); const r = rng(5);
  for (let i = 0; i < id.data.length; i += 4) { const v = r() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; }
  g.putImageData(id, 0, 0);
  ctx.font = `100px ${EMOJI_FONT}`; ctx.fillText('😀🌳☀️', -500, -500);
  // chat scenes with "cont": true keep the earlier messages on screen
  let hist = [], who = {};
  plan.scenes.forEach(sc => { const v = sc.visual; if (!v || v.type !== 'chat') return;
    if (v.cont) { v.messages = [...hist.map(m => ({ ...m, at: -1 })), ...(v.messages || [])]; v.name = v.name || who.name; v.avatar = v.avatar || who.avatar; }
    hist = (v.messages || []).filter(m => !m.typing).map(m => ({ from: m.from, text: m.text })); who = { name: v.name, avatar: v.avatar }; });
  window.BANNER_ON = !!(plan.banner || TH.banner);
  CAPS = buildCaptions(plan.words || [], plan.scenes);
  return true;
};

function drawScene(c, i, t) {
  const sc = PLAN.scenes[i]; if (!sc) return;
  const v = sc.visual || {}, dur = sc.end - sc.start, lt = Math.max(0, t - sc.start);
  const fn = SCENES[v.type] || SCENES.hook;
  c.save(); c.setTransform(RS, 0, 0, RS, 0, 0);
  c.fillStyle = '#000'; c.fillRect(0, 0, W + 2, H + 2);
  const cam = v.camera || TH.camera || 'push';
  if (cam !== 'still') {
    const k = clamp(lt / Math.max(dur, .5));
    const s = cam === 'pull' ? 1.08 - .08 * k : 1 + .055 * k;
    c.translate(W / 2 + Math.sin(lt * .6) * 6, H / 2 + Math.cos(lt * .5) * 5); c.scale(s, s); c.translate(-W / 2, -H / 2);
  }
  if (v.shake && lt < .5) c.translate(Math.sin(lt * 80) * 18 * (1 - lt / .5), Math.cos(lt * 70) * 12 * (1 - lt / .5));
  sc.words = sc.words || (PLAN.words || []).filter(w => w.s >= sc.start - .01 && w.s < sc.end).map(w => ({ ...w, s: w.s - sc.start, e: w.e - sc.start }));
  fn(c, v, lt, dur, TH, sc);
  c.restore();
}

function sceneIndex(t) { const S = PLAN.scenes; for (let i = 0; i < S.length; i++) if (t < S[i].end) return i; return S.length - 1; }

function compose(t) {
  const S = PLAN.scenes, i = sceneIndex(t), D = .22;
  const tr = (S[i].visual && S[i].visual.transition) || TH.transition;
  const b = S[i].start;
  const kIn = i > 0 ? clamp((t - b) / D) : 1;
  drawScene(cB, i, t);
  ctx.setTransform(RS, 0, 0, RS, 0, 0);
  ctx.save(); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
  if (kIn >= 1 || tr === 'cut') ctx.drawImage(bufB, 0, 0, W, H);
  else {
    drawScene(cA, i - 1, b - .001 + (t - b) * .3);
    const e = E.outCubic(kIn);
    switch (tr) {
      case 'whip': {
        ctx.filter = `blur(${Math.round((1 - kIn) * 40)}px)`;
        ctx.drawImage(bufA, -W * e, 0, W, H); ctx.drawImage(bufB, W * (1 - e), 0, W, H);
        ctx.filter = 'none'; break;
      }
      case 'slide': ctx.drawImage(bufA, 0, -H * .25 * e, W, H); ctx.drawImage(bufB, 0, H * (1 - e), W, H); break;
      case 'zoom': {
        ctx.save(); ctx.globalAlpha = 1 - e; ctx.translate(W / 2, H / 2); ctx.scale(1 + e * .6, 1 + e * .6); ctx.drawImage(bufA, -W / 2, -H / 2, W, H); ctx.restore();
        ctx.save(); ctx.globalAlpha = e; ctx.translate(W / 2, H / 2); const s = 1.35 - .35 * e; ctx.scale(s, s); ctx.drawImage(bufB, -W / 2, -H / 2, W, H); ctx.restore();
        ctx.fillStyle = `rgba(255,255,255,${(1 - kIn) * .35})`; ctx.fillRect(0, 0, W, H); break;
      }
      case 'fade': ctx.drawImage(bufA, 0, 0, W, H); ctx.globalAlpha = E.inOutCubic(kIn); ctx.drawImage(bufB, 0, 0, W, H); ctx.globalAlpha = 1; break;
      case 'wipe': {
        ctx.drawImage(bufA, 0, 0, W, H); ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W * e, H); ctx.clip(); ctx.drawImage(bufB, 0, 0, W, H); ctx.restore();
        ctx.fillStyle = 'rgba(0,0,0,.12)'; ctx.fillRect(W * e - 6, 0, 12, H); break;
      }
      case 'flash': ctx.drawImage(bufB, 0, 0, W, H); ctx.fillStyle = hexA(TH.flashColor || '#ffffff', 1 - kIn); ctx.fillRect(0, 0, W, H); break;
      default: ctx.drawImage(bufB, 0, 0, W, H);
    }
  }
  ctx.restore();
  overlays(t, i);
}

function endCard(t) {   // closing card from the production team: title + a short call to action over a dimmed last frame
  const ec = PLAN.endCard, T = PLAN.duration; if (!ec || !T) return false;
  const lt = t - (T - ec.secs); if (lt < 0) return false;
  const k = E.outCubic(clamp(lt / .35));
  ctx.save(); ctx.globalAlpha = k; themeBg(ctx, TH, t); ctx.fillStyle = 'rgba(0,0,0,.35)'; ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1;   // a clean card, not text on text
  ctx.translate(W / 2, H * .44); const s = .85 + .15 * E.outBack(clamp(lt / .45)); ctx.scale(s, s); ctx.globalAlpha = k;
  if (ec.title) text(ctx, ec.title, 0, -150, { size: 78, family: TH.family, color: '#fff', upper: true, maxW: 860, maxLines: 3, stroke: '#000', strokeW: 12 });
  ctx.font = font(60, 800, TH.family); const tw = Math.min(900, ctx.measureText(ec.text).width + 110);
  ctx.fillStyle = TH.accent; rr(ctx, -tw / 2, 40, tw, 120, 60); ctx.fill();
  text(ctx, ec.text, 0, 100, { size: 60, family: TH.family, color: TH.accentText || '#fff', maxW: 820, maxLines: 1 });
  ctx.restore(); return true;
}

function overlays(t, i) {
  if (endCard(t)) return;
  const v = PLAN.scenes[i].visual || {};
  const capOn = v.captions ?? (PLAN.subtitles === 'en' || !DEFAULT_CAPTION_OFF.has(v.type));
  if (capOn && TH.caption !== 'none') drawCaption(t);
  const banner = PLAN.banner || TH.banner || null;
  if (banner && !v.noBanner) {
    ctx.save(); ctx.fillStyle = TH.accent; rr(ctx, 70, 150, W - 140, 96, 20); ctx.fill();
    text(ctx, banner, W / 2, 199, { size: 50, weight: 900, family: TH.family, color: TH.accentText || '#fff', upper: true, maxW: W - 200, maxLines: 1 });
    ctx.restore();
  }
  if (PLAN.progress !== false) { ctx.fillStyle = hexA(TH.accent, .9); ctx.fillRect(0, 0, W * t / PLAN.duration, 10); }
  if (TH.vignette) { const g = ctx.createRadialGradient(W / 2, H / 2, H * .25, W / 2, H / 2, H * .75); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${TH.vignette})`); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); }
  if (TH.flicker) { const f = Math.sin(t * 17.3) * Math.sin(t * 5.1); if (f > .8) { ctx.fillStyle = `rgba(0,0,0,${(f - .8) * 2})`; ctx.fillRect(0, 0, W, H); } }
  if (TH.grain) { ctx.save(); ctx.globalAlpha = TH.grain; ctx.globalCompositeOperation = 'overlay'; const ox = Math.floor((t * 977) % 256), oy = Math.floor((t * 613) % 256); ctx.translate(-ox, -oy); ctx.fillStyle = ctx.createPattern(GRAIN, 'repeat'); ctx.fillRect(0, 0, W + 256, H + 256); ctx.restore(); }
}

function drawCaption(t) {
  const g = CAPS.find(c => t >= c.s && t < c.e); if (!g) return;
  const st = TH.caption, y = PLAN.captionY || (st === 'minimal' ? 1440 : 1420);
  const k = E.outBack(clamp((t - g.s) / .14));
  const words = g.words.map(w => ({ ...w, txt: capText(w.w, st) })).filter(w => w.txt);
  if (!words.length) return;
  const size = st === 'pop' ? 96 : st === 'horror' ? 88 : st === 'minimal' ? 66 : st === 'ink' ? 74 : 72;
  const fam = st === 'minimal' ? 'Inter' : st === 'ink' ? 'Poppins' : TH.family, wt = st === 'minimal' ? 700 : 900;
  ctx.save();
  ctx.font = font(size, wt, fam);
  const space = size * (st === 'minimal' ? .3 : .42);
  const widths = words.map(w => ctx.measureText(w.txt).width), total = widths.reduce((a, b) => a + b, 0) + space * (words.length - 1);
  const sc = Math.min(1, 900 / total);
  ctx.translate(W / 2, y); ctx.scale(k * sc, k * sc);
  if (st === 'horror') ctx.translate(Math.sin(t * 60) * 2, Math.cos(t * 47) * 2);
  if (st === 'box' || st === 'ink') { ctx.fillStyle = st === 'ink' ? hexA(TH.paper || '#F5EBD7', .92) : 'rgba(10,10,20,.82)'; rr(ctx, -total / 2 - 34, -size * .78, total + 68, size * 1.56, 22); ctx.fill(); }
  const rtl = !!PLAN.rtl;
  let x = -total / 2;
  words.forEach((w, i) => {
    const active = t >= w.s && t < (words[i + 1] ? words[i + 1].s : g.e);
    const ww = widths[i];
    ctx.save(); ctx.translate(rtl ? -(x + ww / 2) : x + ww / 2, 0);
    if (active && st !== 'minimal') ctx.scale(1.08, 1.08);
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    let fill = TH.text;
    if (st === 'pop') { ctx.lineWidth = size * .2; ctx.strokeStyle = '#000'; ctx.strokeText(w.txt, 0, 0); fill = active ? (TH.accent === '#ffffff' ? '#ffe600' : TH.accent) : '#ffffff'; }
    else if (st === 'horror') { ctx.lineWidth = size * .14; ctx.strokeStyle = '#000'; ctx.strokeText(w.txt, 0, 0); fill = active ? TH.accent : '#f5f5f5'; }
    else if (st === 'box') fill = active ? (TH.accent2 || '#ffcc00') : '#fff';
    else if (st === 'ink') fill = active ? TH.accent : TH.ink;
    else if (st === 'minimal') { ctx.shadowColor = 'rgba(0,0,0,.8)'; ctx.shadowBlur = 18; fill = active ? '#fff' : 'rgba(255,255,255,.75)'; }
    ctx.fillStyle = fill; ctx.fillText(w.txt, 0, 0);
    ctx.restore();
    x += ww + space;
  });
  ctx.restore();
}

function capText(w, st) {
  let s = String(w).replace(/[—–]/g, ' ').replace(/^[^\p{L}\p{N}$%#@&'’]+|[^\p{L}\p{N}\p{M}%'’]+$/gu, '');
  if (PLAN.capSwap && PLAN.capSwap[s.toLowerCase()]) s = PLAN.capSwap[s.toLowerCase()];
  if (st === 'pop' || st === 'horror' || st === 'box') return s.toUpperCase();
  if (st === 'minimal') return s.toLowerCase();
  return s;
}

window.frames = (t0, n, fps, q = .9) => {
  const out = [];
  for (let k = 0; k < n; k++) { const t = t0 + k / fps; if (t > PLAN.duration + 1e-6) break; compose(t); out.push(cv.toDataURL('image/jpeg', q)); }
  return out;
};
window.still = (t) => { compose(t); return cv.toDataURL('image/jpeg', .9); };
