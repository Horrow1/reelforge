#!/usr/bin/env python3
"""ReelForge local web app. Python standard library only.

    ./start.sh  (Windows: start.bat)  ->  http://localhost:7860
    PORT=8080 ./start.sh  ->  another port.  HOST=0.0.0.0 shares it on your network (no login: only on networks you trust).

Each video is made on this computer: director (free, or AI with your key) -> voice -> captions -> frames -> music -> mp4.
Jobs run one at a time from a queue; finished videos live in data/out/.
"""
import json, os, queue, re, shutil, subprocess, sys, threading, time, urllib.parse, uuid, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

APP = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(APP)
sys.path.insert(0, ROOT)
DATA = os.environ.get('REELFORGE_DATA') or os.path.join(ROOT, 'data')
for d in ('plans', 'work', 'out', 'uploads', 'previews', 'trash'):
    os.makedirs(os.path.join(DATA, d), exist_ok=True)
PY = sys.executable
ENV = {**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'}   # Hindi/Urdu log lines on Windows consoles
TEMPLATES = json.load(open(os.path.join(ROOT, 'templates.json'), encoding='utf-8'))
LANGS = {k: v for k, v in json.load(open(os.path.join(ROOT, 'languages.json'), encoding='utf-8')).items() if not k.startswith('_')}
# optional voices: the native Urdu voice (small, from the installer) and the expressive add-on (install --expressive-voice)
if not all(os.path.exists(os.path.join(ROOT, 'models', 'urdu', f)) for f in ('matcha_tts.wfp16.onnx', 'vocos.wfp16.onnx', 'vocab.json')):
    LANGS['ur']['voices'] = [v for v in LANGS['ur']['voices'] if v != 'ur_natural']
EXPRESSIVE = os.path.exists(os.path.join(ROOT, '.venv-expressive', 'Scripts' if os.name == 'nt' else 'bin', 'python.exe' if os.name == 'nt' else 'python'))
if EXPRESSIVE:
    for k in ('en', 'en-gb', 'es', 'fr', 'it', 'pt'):
        if k in LANGS: LANGS[k]['voices'] = LANGS[k]['voices'] + ['cb_expressive']
SETTINGS_FILE = os.path.join(DATA, 'settings.json')
ID = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$')
AUDIO_EXT = {'.mp3', '.wav', '.m4a', '.aac', '.ogg', '.opus', '.flac', '.webm', '.mp4', '.mov'}
MAX_UPLOAD = 300 * 1024 * 1024
RES = {'720p': 720, '1080p': 1080, '1440p': 1440, '4k': 2160}
LENGTHS = {'auto': None, '30': 30, '60': 60, '90': 90, '180': 180, '300': 300, '600': 600}   # seconds
WPS = 2.5   # spoken words per second at speed 1.0 (Kokoro)
PROVIDERS = {
    'deepseek': {'base_url': 'https://api.deepseek.com', 'model': 'deepseek-chat'},
    'openai': {'base_url': 'https://api.openai.com/v1', 'model': 'gpt-4o-mini'},
    'openrouter': {'base_url': 'https://openrouter.ai/api/v1', 'model': 'deepseek/deepseek-chat'},
    'ollama': {'base_url': 'http://localhost:11434/v1', 'model': 'qwen2.5:7b'},
    'custom': {'base_url': '', 'model': ''},
}
DEFAULTS = {
    'ai': {'provider': 'deepseek', 'base_url': PROVIDERS['deepseek']['base_url'], 'model': 'deepseek-chat', 'key': ''},
    'defaults': {'template': 'stickman-explainer', 'lang': 'en', 'resolution': '1080p', 'aspect': '9:16', 'fps': 30,
                 'captions': True, 'subtitles': 'native', 'endCard': True, 'music': True, 'sfx': True, 'director': 'auto', 'speed': 1.0, 'format': 'reels', 'length': 'auto'},
    'workers': max(1, min(4, (os.cpu_count() or 4) // 2)),
    'asrModel': 'base',
    'uiLang': 'en',
}


# ------------------------------------------------------------------ settings
def load_settings():
    s = json.loads(json.dumps(DEFAULTS))
    try:
        saved = json.load(open(SETTINGS_FILE, encoding='utf-8'))
        for k, v in saved.items():
            if isinstance(v, dict) and isinstance(s.get(k), dict): s[k].update(v)
            else: s[k] = v
    except (OSError, ValueError):
        pass
    env_key = os.environ.get('AI_KEY') or os.environ.get('DEEPSEEK_API_KEY')
    if env_key and not s['ai'].get('key'): s['ai']['key'] = env_key
    return s


def save_settings(s):
    tmp = SETTINGS_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(s, f, indent=1, ensure_ascii=False)
    os.chmod(tmp, 0o600); os.replace(tmp, SETTINGS_FILE)


def public_settings(s):
    s = json.loads(json.dumps(s)); k = s['ai'].get('key') or ''
    s['ai']['key'] = ('••••' + k[-4:]) if k else ''; s['ai']['hasKey'] = bool(k)
    return s


def ai_ready(s):
    a = s['ai']
    return bool(a.get('base_url') and a.get('model') and (a.get('key') or a.get('provider') == 'ollama' or 'localhost' in a.get('base_url', '')))


# ------------------------------------------------------------------ jobs
JOBS, Q, LOCK = {}, queue.Queue(), threading.Lock()
STAGES = [('plan', 0, 8), ('voice', 8, 30), ('timing', 30, 40), ('render', 40, 90), ('mix', 90, 100)]


def render_size(resolution, aspect):
    short = RES.get(resolution, 1080); even = lambda v: int(round(v / 2)) * 2
    if aspect == '9:16': ow, oh = short, even(short * 16 / 9)
    elif aspect == '16:9': ow, oh = even(short * 16 / 9), short
    else: ow, oh = short, short
    if aspect == '9:16': w, h = ow, oh
    else: h = oh; w = even(h * 9 / 16)
    return {'w': w, 'h': h, 'scale': round(h / 1920, 5), 'outW': ow, 'outH': oh}


def slug(s):
    s = re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:30]
    return s or 'video'


def jlog(job, line):
    job['log'].append(line.rstrip()[:400]); job['log'] = job['log'][-120:]


def set_stage(job, name, pct):
    for n, a, b in STAGES:
        if n == name: job['stage'] = name; job['pct'] = round(a + (b - a) * max(0, min(100, pct)) / 100, 1)


def run(job, cmd):
    """run a pipeline step, streaming its output into the job (progress lines move the bar)"""
    p = subprocess.Popen(cmd, cwd=ROOT, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, encoding='utf-8', errors='replace')
    job['_proc'] = p
    for line in p.stdout:
        m = re.match(r'PROGRESS (\w+) (\d+)(?:/(\d+))?', line)
        if m:
            done, tot = int(m.group(2)), int(m.group(3) or 100)
            set_stage(job, m.group(1), 100 * done / max(1, tot))
        elif line.strip() and 'ctranslate2' not in line:
            jlog(job, line)
    p.wait(); job['_proc'] = None
    if job.get('cancel'): raise RuntimeError('Cancelled')
    if p.returncode: raise RuntimeError(next((l for l in reversed(job['log']) if l.strip()), 'step failed'))


def worker():
    while True:
        job = Q.get()
        try:
            if job.get('cancel'): job['state'] = 'cancelled'; continue
            process(job)
            job['state'] = 'done'; job['pct'] = 100; job['stage'] = 'done'
            try: job['duration'] = json.load(open(os.path.join(DATA, 'out', job['vid'] + '.json'), encoding='utf-8')).get('duration')
            except (OSError, ValueError): pass
        except Exception as e:  # noqa: BLE001 - shown to the user in the job card
            job['state'] = 'cancelled' if job.get('cancel') else 'error'; job['error'] = str(e)[:600]; jlog(job, 'ERROR ' + str(e))
        finally:
            job['finished'] = time.time()


def process(job):
    o, s = job['opts'], load_settings()
    job['state'] = 'running'; set_stage(job, 'plan', 5)
    story, lang = o.get('story', '').strip(), o['lang']
    voice_file = o.get('voiceFile')
    if voice_file and not story:   # recording only: write the script from what is said
        jlog(job, 'Listening to your recording to write the captions…')
        out = subprocess.run([PY, os.path.join(ROOT, 'speech.py'), voice_file, LANGS.get(lang, {}).get('whisper') or 'auto', s.get('asrModel', 'base')],
                             cwd=ROOT, env=ENV, capture_output=True, text=True, encoding='utf-8')
        if out.returncode: raise RuntimeError('Could not transcribe the recording: ' + (out.stderr or '')[-300:])
        story = json.loads(out.stdout.strip().splitlines()[-1])['text']
        jlog(job, 'Heard: ' + story[:200])
    if len(story) < 5: raise RuntimeError('The story is too short.')
    set_stage(job, 'plan', 30)
    keep = bool(o.get('keepWords', True)) or bool(voice_file)
    use_ai = o.get('director') == 'ai' or (o.get('director') == 'auto' and ai_ready(s))
    plan = None
    if use_ai:
        import planner
        jlog(job, f"AI director ({s['ai'].get('model')}) is planning the scenes…")
        try:
            plan = planner.plan_story(o['template'], story, lang, s['ai'], keep_words=keep, target_secs=LENGTHS.get(o.get('length')))
        except Exception as e:  # noqa: BLE001
            jlog(job, f'AI director failed ({str(e)[:200]}); using the free director instead.')
    if plan is None:
        import director_free
        plan = director_free.make_plan(story, o['template'], lang)
        jlog(job, f"Free director made {len(plan['scenes'])} scenes.")
    fit_length(job, plan, LENGTHS.get(o.get('length')), float(o.get('speed') or 1.0), bool(voice_file))
    plan['id'] = job['vid']
    if o.get('title'): plan['title'] = o['title']
    if o.get('voice'): plan['voice'] = o['voice']
    plan['speed'] = float(o.get('speed') or 1.0)
    plan['lang'] = lang
    plan['render'] = {**render_size(o['resolution'], o['aspect']), 'fps': int(o.get('fps') or 30)}
    plan['musicOn'], plan['sfxOn'] = bool(o.get('music', True)), bool(o.get('sfx', True))
    sub = o.get('subtitles') or ('native' if o.get('captions', True) else 'off')
    if sub == 'off': plan.setdefault('themeOverrides', {})['caption'] = 'none'
    plan['subtitles'] = sub
    if o.get('captionScript'): plan['captionScript'] = o['captionScript']
    plan['asrModel'] = s.get('asrModel', 'base')
    if voice_file: plan['voiceFile'] = voice_file
    import team
    plan, report = team.produce(plan, end_card=bool(o.get('endCard', True)))
    jlog(job, 'Production team: ' + ' · '.join(report))
    job['title'] = plan.get('title', job['vid']); job['director'] = plan.get('director')
    pp = os.path.join(DATA, 'plans', job['vid'] + '.json')
    json.dump(plan, open(pp, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    set_stage(job, 'plan', 100)
    workers = int(s.get('workers') or 2)
    if plan['render']['w'] * plan['render']['h'] > 4e6: workers = max(1, min(workers, 2))   # 4K frames are big: fewer browsers at once
    with LOCK:
        run(job, [PY, os.path.join(ROOT, 'build.py'), pp, '--workers', str(workers)])


def fit_length(job, plan, secs, speed, recorded):
    """a length limit with 'keep my words': use whole scenes from the start until the time is used up (never mid-sentence)"""
    if not secs or recorded: return
    est, keep = 0.0, []
    for sc in plan['scenes']:
        d = len(sc['say'].split()) / (WPS * speed) + .45
        if keep and est + d > secs * 1.05: break
        keep.append(sc); est += d
    if len(keep) < len(plan['scenes']):
        jlog(job, f'Trimmed to fit {secs} s: kept the first {len(keep)} of {len(plan["scenes"])} scenes (about {est:.0f} s). Choose length "Auto" to keep everything.')
        plan['scenes'] = keep


def new_job(opts):
    base = time.strftime('%Y%m%d-%H%M%S') + '-' + slug(opts.get('title') or opts.get('story', '')[:40] or 'recording')
    taken = {j['vid'] for j in JOBS.values()}
    vid, n = base, 2   # two videos in the same second with the same (or a non-Latin) title must not overwrite each other
    while vid in taken or os.path.exists(os.path.join(DATA, 'out', vid + '.mp4')): vid = f'{base}-{n}'; n += 1
    job = {'id': uuid.uuid4().hex[:10], 'vid': vid, 'state': 'queued', 'stage': 'queued', 'pct': 0, 'log': [], 'error': None,
           'created': time.time(), 'title': opts.get('title') or (opts.get('story') or '')[:60], 'opts': opts}
    JOBS[job['id']] = job; Q.put(job)
    return job


def job_view(j):
    return {k: v for k, v in j.items() if not k.startswith('_') and k != 'opts'} | {'aspect': j['opts'].get('aspect'), 'queuePos': sum(1 for x in JOBS.values() if x['state'] == 'queued' and x['created'] < j['created'])}


# ------------------------------------------------------------------ library
def videos():
    out = []
    for f in os.listdir(os.path.join(DATA, 'out')):
        if not f.endswith('.mp4'): continue
        vid = f[:-4]; meta = {'id': vid, 'title': vid, 'created': os.path.getmtime(os.path.join(DATA, 'out', f))}
        try: meta.update(json.load(open(os.path.join(DATA, 'out', vid + '.json'), encoding='utf-8')))
        except (OSError, ValueError): pass
        meta['size'] = os.path.getsize(os.path.join(DATA, 'out', f)); meta['thumb'] = os.path.exists(os.path.join(DATA, 'out', vid + '.jpg'))
        out.append(meta)
    return sorted(out, key=lambda m: -m.get('created', 0))


def test_ai(ai):
    import planner
    txt = planner.chat([{'role': 'system', 'content': 'Reply with JSON only.'}, {'role': 'user', 'content': 'Return {"ok": true}'}], ai, temperature=0)
    return json.loads(txt).get('ok') is True


def meta():
    s = load_settings()
    return {'templates': TEMPLATES, 'languages': LANGS, 'resolutions': list(RES), 'aspects': ['9:16', '16:9', '1:1'], 'fps': [24, 30, 60],
            'providers': PROVIDERS, 'aiReady': ai_ready(s), 'settings': public_settings(s)}


# ------------------------------------------------------------------ http
class H(BaseHTTPRequestHandler):
    server_version = 'ReelForge'

    def log_message(self, *a): pass

    def send(self, code, body, ctype='application/json; charset=utf-8'):
        if not isinstance(body, (bytes, bytearray)): body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(body)

    def body(self):
        n = int(self.headers.get('Content-Length') or 0)
        return json.loads(self.rfile.read(n) or b'{}') if n else {}

    def guard(self):
        """state-changing calls need our custom header, so other websites cannot trigger them from your browser"""
        if self.headers.get('X-ReelForge') != '1': self.send(403, {'error': 'missing X-ReelForge header'}); return False
        return True

    def file(self, path, ctype):
        size = os.path.getsize(path); rng = self.headers.get('Range'); start, end = 0, size - 1
        m = re.match(r'bytes=(\d*)-(\d*)', rng or '')
        if m:
            if m.group(1): start = int(m.group(1)); end = int(m.group(2)) if m.group(2) else size - 1
            elif m.group(2): start = max(0, size - int(m.group(2)))
            end = min(end, size - 1)
            self.send_response(206); self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        else:
            self.send_response(200)
        self.send_header('Content-Type', ctype); self.send_header('Accept-Ranges', 'bytes'); self.send_header('Content-Length', str(end - start + 1))
        if self.path.split('?')[0].endswith('.mp4') and 'download=1' in self.path:
            self.send_header('Content-Disposition', f'attachment; filename="{os.path.basename(path)}"')
        self.end_headers()
        with open(path, 'rb') as f:
            f.seek(start); left = end - start + 1
            while left > 0:
                chunk = f.read(min(1 << 20, left))
                if not chunk: break
                try: self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError): return
                left -= len(chunk)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); p = u.path; qs = urllib.parse.parse_qs(u.query)
        if p in ('/', '/index.html'):
            return self.send(200, open(os.path.join(APP, 'index.html'), 'rb').read(), 'text/html; charset=utf-8')
        if p == '/api/meta': return self.send(200, meta())
        if p == '/api/videos': return self.send(200, videos())
        if p == '/api/jobs': return self.send(200, [job_view(j) for j in sorted(JOBS.values(), key=lambda j: -j['created'])][:30])
        m = re.match(r'^/api/jobs/(\w+)$', p)
        if m:
            j = JOBS.get(m.group(1))
            return self.send(200, job_view(j)) if j else self.send(404, {'error': 'no such job'})
        if p == '/api/voice-preview':
            voice, lang = (qs.get('voice') or [''])[0], (qs.get('lang') or ['en'])[0]
            if lang not in LANGS or voice not in LANGS[lang].get('voices', []): return self.send(400, {'error': 'unknown voice'})
            out = os.path.join(DATA, 'previews', f'{voice}_{lang}.wav')
            if not os.path.exists(out):
                r = subprocess.run([PY, os.path.join(ROOT, 'build.py'), '--preview', voice, lang, out], cwd=ROOT, env=ENV, capture_output=True, text=True, encoding='utf-8')
                if r.returncode or not os.path.exists(out): return self.send(500, {'error': (r.stderr or 'preview failed')[-300:]})
            return self.file(out, 'audio/wav')
        m = re.match(r'^/previews/([\w-]+)\.jpg$', p)   # style previews rendered by tools/make_previews.py
        if m and os.path.isfile(os.path.join(APP, 'previews', m.group(1) + '.jpg')):
            return self.file(os.path.join(APP, 'previews', m.group(1) + '.jpg'), 'image/jpeg')
        m = re.match(r'^/fonts/([\w.-]+\.(?:ttf|woff2))$', p)   # the app UI uses the engine's own bundled fonts (works offline)
        if m and os.path.isfile(os.path.join(ROOT, 'engine', 'fonts', m.group(1))):
            return self.file(os.path.join(ROOT, 'engine', 'fonts', m.group(1)), 'font/woff2' if m.group(1).endswith('woff2') else 'font/ttf')
        m = re.match(r'^/media/([^/]+)$', p)
        if m and ID.match(m.group(1)):
            f = os.path.join(DATA, 'out', m.group(1))
            ct = {'.mp4': 'video/mp4', '.jpg': 'image/jpeg'}.get(os.path.splitext(f)[1])
            if ct and os.path.isfile(f): return self.file(f, ct)
        return self.send(404, {'error': 'not found'})

    def do_POST(self):
        if not self.guard(): return
        p = urllib.parse.urlparse(self.path).path
        try:
            if p == '/api/generate': return self.generate(self.body())
            if p == '/api/upload': return self.upload()
            if p == '/api/settings':
                b, s = self.body(), load_settings()
                for k in ('defaults', 'ai'):
                    if isinstance(b.get(k), dict):
                        upd = dict(b[k])
                        if k == 'ai' and (upd.get('key', '').startswith('••••')): upd.pop('key')
                        upd.pop('hasKey', None); s[k].update(upd)
                for k in ('workers', 'asrModel', 'uiLang'):
                    if k in b: s[k] = b[k]
                s['workers'] = max(1, min(16, int(s.get('workers') or 2)))
                if not re.match(r'^[\w./:-]+$', str(s.get('asrModel'))): s['asrModel'] = 'base'
                save_settings(s); return self.send(200, public_settings(s))
            if p == '/api/test-ai':
                b, s = self.body(), load_settings(); ai = dict(s['ai']); ai.update({k: v for k, v in (b.get('ai') or {}).items() if v and not str(v).startswith('••••')})
                try: return self.send(200, {'ok': test_ai(ai)})
                except Exception as e: return self.send(200, {'ok': False, 'error': str(e)[:300]})  # noqa: BLE001
            m = re.match(r'^/api/jobs/(\w+)/cancel$', p)
            if m and m.group(1) in JOBS:
                j = JOBS[m.group(1)]; j['cancel'] = True
                if j.get('_proc'): j['_proc'].terminate()
                if j['state'] == 'queued': j['state'] = 'cancelled'
                return self.send(200, {'ok': True})
            return self.send(404, {'error': 'not found'})
        except (ValueError, KeyError) as e:
            return self.send(400, {'error': str(e)})

    def do_DELETE(self):
        if not self.guard(): return
        m = re.match(r'^/api/videos/([^/]+)$', urllib.parse.urlparse(self.path).path)
        if not (m and ID.match(m.group(1))): return self.send(404, {'error': 'not found'})
        vid = m.group(1); moved = 0
        for ext in ('.mp4', '.jpg', '.json'):   # moved to data/trash, never deleted
            f = os.path.join(DATA, 'out', vid + ext)
            if os.path.exists(f): shutil.move(f, os.path.join(DATA, 'trash', vid + ext)); moved += 1
        return self.send(200 if moved else 404, {'ok': bool(moved)})

    def upload(self):
        n = int(self.headers.get('Content-Length') or 0)
        name = urllib.parse.unquote(self.headers.get('X-Filename') or 'voice.mp3'); ext = os.path.splitext(name)[1].lower()
        if ext not in AUDIO_EXT: return self.send(400, {'error': f'Unsupported file type {ext}. Use mp3, wav, m4a, ogg, flac or a video file.'})
        if not 0 < n <= MAX_UPLOAD: return self.send(400, {'error': 'File is empty or larger than 300 MB.'})
        fid = uuid.uuid4().hex[:12] + ext; dest = os.path.join(DATA, 'uploads', fid)
        with open(dest, 'wb') as f:
            left = n
            while left > 0:
                chunk = self.rfile.read(min(1 << 20, left))
                if not chunk: break
                f.write(chunk); left -= len(chunk)
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', dest], capture_output=True, text=True)
        try: dur = float(r.stdout.strip())
        except ValueError:
            os.remove(dest); return self.send(400, {'error': 'That file has no readable audio.'})
        return self.send(200, {'file': fid, 'name': name, 'duration': round(dur, 1)})

    def generate(self, b):
        s = load_settings(); d = s['defaults']
        o = {k: b.get(k, d.get(k)) for k in ('template', 'lang', 'resolution', 'aspect', 'fps', 'captions', 'subtitles', 'endCard', 'music', 'sfx', 'director', 'speed', 'format', 'length')}
        o.update(story=str(b.get('story') or '')[:20000], title=str(b.get('title') or '')[:120], voice=b.get('voice'),
                 keepWords=b.get('keepWords', True), captionScript=b.get('captionScript'))
        if o['template'] not in TEMPLATES: raise ValueError('unknown template')
        if o.get('subtitles') not in (None, 'off', 'native', 'en'): raise ValueError('unknown subtitles choice')
        if str(o.get('length') or 'auto') not in LENGTHS: raise ValueError('unknown video length')
        o['length'] = str(o.get('length') or 'auto')
        if o['lang'] not in LANGS: raise ValueError('unknown language')
        if o['resolution'] not in RES or o['aspect'] not in ('9:16', '16:9', '1:1') or int(o['fps']) not in (24, 30, 60): raise ValueError('bad video settings')
        if b.get('voiceFile'):
            if not ID.match(b['voiceFile']) or not os.path.exists(os.path.join(DATA, 'uploads', b['voiceFile'])): raise ValueError('upload not found')
            o['voiceFile'] = os.path.join(DATA, 'uploads', b['voiceFile'])
        else:
            if not LANGS[o['lang']].get('kokoro'): raise ValueError(f"{LANGS[o['lang']]['name']} has no free voice yet: upload your own recording.")
            if o['voice'] and o['voice'] not in LANGS[o['lang']]['voices']: raise ValueError('that voice does not speak this language')
            if len(o['story'].strip()) < 5: raise ValueError('Paste a story or script first.')
        if o['director'] == 'ai' and not ai_ready(s): raise ValueError('Add an AI key in Settings, or choose the free director.')
        return self.send(200, job_view(new_job(o)))


def main():
    threading.Thread(target=worker, daemon=True).start()
    host, port = os.environ.get('HOST', '127.0.0.1'), int(os.environ.get('PORT', 7860))
    srv = ThreadingHTTPServer((host, port), H)
    url = f'http://localhost:{port}'
    print(f'\n  ReelForge is running:  {url}\n  (press Ctrl+C to stop)\n', flush=True)
    if host not in ('127.0.0.1', 'localhost'): print('  WARNING: shared on your network with no login. Only do this on networks you trust.', flush=True)
    if '--no-browser' not in sys.argv and not os.environ.get('NO_BROWSER'):
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: print('\n  stopped.')


if __name__ == '__main__':
    main()
