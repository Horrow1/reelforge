// ReelForge renderer: timeline.json -> silent H.264 mp4, drawn by headless Chromium in parallel chunks.
//   node render.mjs <timeline.json> <out.mp4> [--workers 4] [--stills 1.5,4,9 --stills-dir dir]
// Frame size and fps come from timeline.render ({w, h, scale, fps}); defaults are 1080x1920 at 30 fps.
import http from 'http';
import fs from 'fs';
import path from 'path';
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { chromium } from 'playwright';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const [tlPath, outPath] = args;
const plan = JSON.parse(fs.readFileSync(tlPath, 'utf8'));
const R = plan.render || {};
const FPS = +(R.fps || opt('--fps', 30)), WORKERS = Math.max(1, +opt('--workers', 4));
const PIXELS = (R.w || 1080) * (R.h || 1920);

// static server for the engine folder (keeps the canvas same-origin so fonts load)
const ENGINE = path.join(HERE, 'engine');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.png': 'image/png', '.ttf': 'font/ttf', '.woff2': 'font/woff2' };
const server = http.createServer((req, res) => {
  const f = path.join(ENGINE, decodeURIComponent(req.url.split('?')[0]).replace(/^\/+/, '') || 'index.html');
  if (!f.startsWith(ENGINE) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const URL = `http://127.0.0.1:${server.address().port}/index.html`;

const browser = await chromium.launch({ args: ['--font-render-hinting=none'] });
async function newPage() {
  const page = await browser.newPage({ viewport: { width: 540, height: 960 } });
  page.on('pageerror', e => console.error('page error:', e.message));
  await page.goto(URL);
  await page.evaluate(p => window.setup(p), plan);
  return page;
}

const stills = opt('--stills', null);
if (stills) {
  const dir = opt('--stills-dir', path.join(path.dirname(tlPath), 'stills'));
  fs.mkdirSync(dir, { recursive: true });
  const page = await newPage();
  for (const t of stills.split(',').map(Number)) {
    const url = await page.evaluate(t => window.still(t), t);
    fs.writeFileSync(path.join(dir, `still_${t.toFixed(2)}.jpg`), Buffer.from(url.split(',')[1], 'base64'));
  }
  console.log('stills ->', dir);
  await browser.close(); server.close(); process.exit(0);
}

const total = Math.ceil(plan.duration * FPS);
const chunk = Math.ceil(total / WORKERS);
const tmp = fs.mkdtempSync(path.join(path.dirname(outPath), '.chunks-'));
const t0 = Date.now();
const preset = PIXELS > 4e6 ? 'fast' : 'medium';   // 4K: keep encoding time sane
let done = 0, lastLog = 0;

async function renderChunk(w) {
  const f0 = w * chunk, f1 = Math.min(total, f0 + chunk);
  if (f0 >= f1) return null;
  const page = await newPage();
  const seg = path.join(tmp, `seg${w}.mp4`);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', preset, '-crf', '19', '-pix_fmt', 'yuv420p', '-r', String(FPS), seg], { stdio: ['pipe', 'inherit', 'inherit'] });
  const B = PIXELS > 4e6 ? 2 : 8;
  for (let f = f0; f < f1; f += B) {
    const n = Math.min(B, f1 - f);
    const urls = await page.evaluate(([t, n, fps]) => window.frames(t, n, fps, .92), [f / FPS, n, FPS]);
    for (const u of urls) { if (!ff.stdin.write(Buffer.from(u.slice(u.indexOf(',') + 1), 'base64'))) await new Promise(r => ff.stdin.once('drain', r)); }
    done += urls.length;
    if (Date.now() - lastLog > 1500) { lastLog = Date.now(); console.log(`PROGRESS render ${done}/${total}`); }
  }
  ff.stdin.end();
  await new Promise((res, rej) => ff.on('close', c => (c ? rej(new Error('ffmpeg exited with ' + c)) : res())));
  await page.close();
  return seg;
}

try {
  const segs = (await Promise.all(Array.from({ length: WORKERS }, (_, w) => renderChunk(w)))).filter(Boolean);
  const list = path.join(tmp, 'list.txt');
  fs.writeFileSync(list, segs.map(s => `file '${s.replace(/\\/g, '/')}'`).join('\n'));   // forward slashes: ffmpeg on Windows
  await new Promise((res, rej) => spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', outPath], { stdio: 'inherit' })
    .on('close', c => (c ? rej(new Error('concat failed')) : res())));
  console.log(`PROGRESS render ${total}/${total}`);
  console.log(`rendered ${total} frames (${R.w || 1080}x${R.h || 1920} @ ${FPS} fps) in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
} finally {
  fs.rmSync(tmp, { recursive: true, force: true });
  await browser.close(); server.close();
}
