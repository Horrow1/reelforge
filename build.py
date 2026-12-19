#!/usr/bin/env python3
"""ReelForge builder: plan.json -> voice (free Kokoro voice, or your own recording) -> word timings (Whisper)
-> frames (headless Chromium) -> music + sound effects (synthesised in code) -> data/out/<id>.mp4.  No paid APIs.

    .venv/bin/python build.py data/plans/<id>.json [--workers 4] [--reuse-audio] [--stills 1,4,9]
    .venv/bin/python build.py --preview <voice> <lang> <out.wav>       # a short voice sample
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
import numpy as np
import soundfile as sf
import speech

HERE = os.path.dirname(os.path.realpath(__file__))
DATA = os.environ.get('REELFORGE_DATA') or os.path.join(HERE, 'data')
MODELS = os.path.join(HERE, 'models')
LANGS = {k: v for k, v in json.load(open(os.path.join(HERE, 'languages.json'), encoding='utf-8')).items() if not k.startswith('_')}


def log(*a):
    print('[reelforge]', *a, flush=True)


def step(name, pct):
    print(f'PROGRESS {name} {pct}', flush=True)


# ---------------------------------------------------------------- voice
_KOKORO = None


def kokoro():
    global _KOKORO
    if _KOKORO is None:
        from kokoro_onnx import Kokoro, EspeakConfig
        import espeakng_loader
        data = espeakng_loader.get_data_path()
        if len(data) > 100 or ' ' in data:   # espeak cannot read very long paths or paths with spaces
            short = os.path.join(tempfile.gettempdir(), 'reelforge-espeak-ng-data')
            if not os.path.exists(os.path.join(short, 'phontab')):
                shutil.rmtree(short, ignore_errors=True); shutil.copytree(data, short)
            data = short
        model, voices = os.path.join(MODELS, 'kokoro-v1.0.onnx'), os.path.join(MODELS, 'voices-v1.0.bin')
        if not (os.path.exists(model) and os.path.exists(voices)):
            sys.exit('The voice model is missing. Run ./install.sh again.')
        _KOKORO = Kokoro(model, voices, espeak_config=EspeakConfig(lib_path=espeakng_loader.get_library_path(), data_path=data))
    return _KOKORO


def speak_text(s):
    """what the English voice should read: expand symbols the TTS mangles"""
    s = s.replace('%', ' percent').replace('&', ' and ').replace('#', 'number ')
    s = re.sub(r'\$(\d[\d,\.]*)\s*(million|billion|thousand|trillion)?',
               lambda m: m.group(1) + (' ' + m.group(2) if m.group(2) else '') + ' dollars', s)
    return s


def kokoro_lang(lang, voice):
    L = LANGS.get(lang or 'en', LANGS['en'])
    if L.get('kokoro'): return L['kokoro']
    return 'en-gb' if voice.startswith('b') else 'en-us'


VOICE_SR = 24000
EXPRESSIVE_PY = os.path.join(HERE, '.venv-expressive', 'Scripts' if os.name == 'nt' else 'bin', 'python.exe' if os.name == 'nt' else 'python')
# how lively each scene emotion should sound with the native Urdu and the expressive voices (0.25 calm .. 1 very energetic)
ENERGY = {'excited': .9, 'happy': .75, 'angry': .9, 'roar': 1.0, 'scared': .7, 'sad': .3, 'calm': .3, 'whisper': .3}
ACTED = {'excited', 'happy', 'angry', 'scared', 'sad', 'calm'}   # these voices act these out: no extra pitch effect needed


def say_line(k, text, voice, speed, lang, energy=.5):
    if voice == 'ur_natural':
        import urdu_voice
        if urdu_voice.available():
            a, sr = urdu_voice.say(text, speed, energy)
            return speech.resample(a, sr, VOICE_SR), VOICE_SR
        log('The natural Urdu voice is not installed (run the installer again); using hm_omega.')
        k, voice = k or kokoro(), 'hm_omega'
    lg = kokoro_lang(lang, voice)
    return k.create(speak_text(text) if lg.startswith('en') else text, voice=voice, speed=speed, lang=lg)


def line_energy(text, emotion=None):
    """how lively a line should sound: the scene's emotion if the director set one, else its punctuation and words"""
    if emotion in ENERGY: return ENERGY[emotion]
    t = text.lower()
    if re.search(r'\b(whisper\w*|quiet\w*|softly|slowly|sad\w*|cried|alone)\b', t): return .35
    if t.rstrip(' "\'”').endswith('!'): return .8
    if t.rstrip(' "\'”').endswith('?'): return .65
    return .55


def _words(s):
    return re.sub(r"[^\w\s']", ' ', s.lower()).split()


def checked(clip, text, lang):
    """-> (clip cut just after its last spoken word, word error vs the script 0..1), checked with Whisper"""
    w, _, _ = speech.transcribe(speech.resample(clip, VOICE_SR, 16000), lang, 'base')
    if not w: return clip, 1.0
    clip = clip[:int(min(len(clip) / VOICE_SR, w[-1]['e'] + .18) * VOICE_SR)]
    ref, hyp = _words(text), _words(' '.join(x['w'] for x in w))
    d = list(range(len(hyp) + 1))
    for i in range(1, len(ref) + 1):
        p, d[0] = d[0], i
        for j in range(1, len(hyp) + 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ref[i - 1] != hyp[j - 1]))
    return clip, d[len(hyp)] / max(1, len(ref))


def expressive_lines(lines, wd):
    """Chatterbox (optional add-on, own environment) for every line at once, so the 3 GB model loads only once"""
    if not os.path.exists(EXPRESSIVE_PY):
        sys.exit('The expressive voice is not installed. Run the installer with --expressive-voice, or pick another voice.')
    req, out = os.path.join(wd, 'expressive.json'), os.path.join(wd, 'expressive'); shutil.rmtree(out, ignore_errors=True)
    json.dump({'lines': lines}, open(req, 'w', encoding='utf-8'), ensure_ascii=False)
    p = subprocess.Popen([EXPRESSIVE_PY, os.path.join(HERE, 'natural_voice.py'), req, out], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    tail = []
    for ln in p.stdout:
        tail = (tail + [ln.rstrip()])[-8:]
        m = re.match(r'LINE (\d+)/(\d+)', ln)
        if m: step('voice', round(95 * int(m.group(1)) / int(m.group(2))))
    if p.wait(): sys.exit('The expressive voice failed:\n' + '\n'.join(tail))
    res = []
    for i in range(len(lines)):
        a, sr = sf.read(os.path.join(out, f'{i:03d}.wav'), dtype='float32')
        res.append(speech.resample(a if a.ndim == 1 else a.mean(1), sr, VOICE_SR))
    return res


def tts(scenes, voice, speed, wd, lang=None):
    """one Kokoro line per scene, trimmed, with breathing gaps; returns (voice track, rate, [(start, end, speech_len)])"""
    parts, t, timing, sr = [], 0.0, [], VOICE_SR
    vids = [sc.get('voice', voice) for sc in scenes]
    k = kokoro() if any(v not in ('ur_natural', 'cb_expressive') for v in vids) else None
    spoken_all = [sc.get('speak', sc['say']).strip() for sc in scenes]   # Hindi/Urdu from the AI director: 'speak' in native script
    pre = {}
    cb = [i for i, v in enumerate(vids) if v == 'cb_expressive']
    if cb:
        lg = (lang or 'en').split('-')[0]
        items = [{'text': speak_text(spoken_all[i]) if lg == 'en' else spoken_all[i], 'lang': lg,
                  'energy': line_energy(spoken_all[i], scenes[i].get('emotion'))} for i in cb]
        got = [checked(c, it['text'], lg) for c, it in zip(expressive_lines(items, wd), items)]
        for _ in range(2):   # the expressive model sometimes repeats or drops words: make those lines again, keep the best take
            bad = [j for j, (_, err) in enumerate(got) if err > .15]
            if not bad: break
            log(f'expressive voice: making {len(bad)} line(s) again')
            for j, c in zip(bad, expressive_lines([items[j] for j in bad], wd)):
                take = checked(c, items[j]['text'], lg)
                if take[1] < got[j][1]: got[j] = take
        pre = {i: g[0] for i, g in zip(cb, got)}
    for i, sc in enumerate(scenes):
        text = sc['say'].strip()
        emo, v = sc.get('emotion'), vids[i]
        samples = pre[i] if i in pre else say_line(k, spoken_all[i], v, speed, lang, line_energy(spoken_all[i], emo))[0]
        a = np.abs(samples); idx = np.where(a > .01)[0]
        if len(idx):
            samples = samples[max(0, idx[0] - int(.02 * sr)): idx[-1] + int(.06 * sr)]
        if emo and not (v in ('ur_natural', 'cb_expressive') and emo in ACTED):   # scared / roar / whisper / giant / tiny / echo ...
            from emotion_fx import apply as emote
            samples = emote(samples, sr, emo)
        gap = .16 + (.22 if i == 0 or text.endswith(('?', '!')) else 0) + float(sc.get('hold', 0))
        dur = len(samples) / sr
        start, end = t, t + max(dur + gap, float(sc.get('min', 1.4)))
        parts.append(samples); parts.append(np.zeros(int(round((end - start) * sr)) - len(samples), dtype=samples.dtype))
        timing.append((start, end, dur))
        t = end
        step('voice', round(100 * (i + 1) / len(scenes)))
    vo = np.concatenate(parts).astype(np.float32)
    sf.write(os.path.join(wd, 'vo.wav'), vo, sr)
    return vo, sr, timing


def caption_text(sc, plan):
    """the words shown as captions for a scene"""
    if plan.get('captionScript') == 'native' and sc.get('speak'): return sc['speak']
    return sc['say']


def timed_words(vo, sr, scenes, timing, plan):
    """Whisper hears the voice track; its timings are mapped onto the script words scene by scene"""
    lang = LANGS.get(plan.get('lang') or 'en', {}).get('whisper')
    model = plan.get('asrModel') or 'base'
    heard = []
    if model != 'off':
        try:
            heard, _, _ = speech.transcribe(speech.resample(vo, sr, 16000), lang, model)
        except Exception as e:  # noqa: BLE001
            log('caption timing model unavailable, spacing words evenly instead:', str(e)[:200])
    words = []
    for sc, (st, en, dur) in zip(scenes, timing):
        sw = speech.split_words(caption_text(sc, plan))
        inside = [h for h in heard if st - .15 <= h['s'] < en]
        words += speech.align(sw, inside, st, st + (dur or (en - st) * .92))
    return words


def uploaded_voice(path, scenes, plan, wd):
    """your own recording: Whisper finds where each scene's words are spoken; scene cuts follow the voice"""
    step('voice', 30)
    sr = 24000
    vo = speech.load_audio(path, sr)
    a = np.abs(vo); idx = np.where(a > .01)[0]
    if len(idx): vo = vo[max(0, idx[0] - int(.05 * sr)): idx[-1] + int(.3 * sr)]
    sf.write(os.path.join(wd, 'vo.wav'), vo, sr)
    step('voice', 100)
    lang = LANGS.get(plan.get('lang') or 'en', {}).get('whisper')
    heard, _, _ = speech.transcribe(speech.resample(vo, sr, 16000), lang, plan.get('asrModel') if plan.get('asrModel') not in (None, 'off') else 'base')
    dur = len(vo) / sr
    per_scene = [speech.split_words(caption_text(sc, plan)) for sc in scenes]
    flat = [w for ws in per_scene for w in ws]
    words = speech.align(flat, heard, 0.0, dur)
    timing, k = [], 0
    for i, ws in enumerate(per_scene):
        k2 = k + len(ws)
        st = 0.0 if i == 0 else words[k]['s'] - .08 if k < len(words) else dur
        timing.append([st, None, (words[k2 - 1]['e'] - words[k]['s']) if ws else 0]); k = k2
    for i in range(len(timing)):
        timing[i][1] = timing[i + 1][0] if i + 1 < len(timing) else dur
        timing[i] = tuple(timing[i])
    return vo, sr, timing, words


# ---------------------------------------------------------------- music + sfx (all synthesised)
MSR = 44100


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def pluck(f, dur, bright=1.0):
    n = int(dur * MSR); t = np.arange(n) / MSR
    s = sum((1 / h) * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (4 + h * 2.5 / bright)) for h in range(1, 6))
    return s * np.minimum(1, t / .004)


def pad(f, dur):
    n = int(dur * MSR); t = np.arange(n) / MSR
    s = sum(np.sin(2 * np.pi * f * d * t + d) for d in (1, 1.004, .996, 2.001)) / 4
    a = np.minimum(1, t / .6) * np.minimum(1, (dur - t) / .6)
    return s * np.clip(a, 0, 1)


def kick():
    n = int(.35 * MSR); t = np.arange(n) / MSR
    f = 45 + 80 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / MSR) * np.exp(-t * 9)


def hat(seed=0):
    n = int(.06 * MSR); r = np.random.default_rng(seed).standard_normal(n)
    return np.diff(r, prepend=0) * np.exp(-np.arange(n) / MSR * 70) * .35


def snare(seed=1):
    n = int(.2 * MSR); t = np.arange(n) / MSR; r = np.random.default_rng(seed).standard_normal(n)
    return (r * .6 + np.sin(2 * np.pi * 190 * t) * .5) * np.exp(-t * 18)


MOODS = {
    #           bpm  root scale  progression   pluck pad  drums    bass arp
    'upbeat':   (112, 60, 'maj', [0, 5, 3, 4], 1, .5, 'pop', 1, 'up'),
    'curious':  (96, 62, 'maj', [0, 3, 4, 3], 1, .4, 'light', 1, 'skip'),
    'chill':    (82, 57, 'min', [0, 5, 3, 6], .7, .8, 'lofi', 1, 'slow'),
    'dark':     (70, 50, 'min', [0, 5, 0, 6], 0, 1, 'heart', 1, 'none'),
    'tense':    (120, 52, 'min', [0, 0, 5, 6], .6, .6, 'pulse', 1, 'eighth'),
    'epic':     (90, 50, 'min', [0, 5, 2, 6], .5, 1, 'epic', 1, 'up'),
    'romantic': (76, 60, 'maj', [0, 4, 5, 3], .8, .9, 'none', 1, 'slow'),
    'news':     (124, 55, 'min', [0, 5, 3, 4], .7, .5, 'pulse', 1, 'eighth'),
    'happy':    (124, 64, 'maj', [0, 4, 5, 3], 1, .4, 'pop', 1, 'up'),
    'mystery':  (84, 53, 'min', [0, 1, 5, 4], .6, .9, 'light', 1, 'skip'),
}
SCALES = {'maj': [0, 2, 4, 5, 7, 9, 11], 'min': [0, 2, 3, 5, 7, 8, 10]}


def music(mood, dur):
    bpm, root, scale, prog, pl, pd, drums, bass, arp = MOODS.get(mood, MOODS['curious'])
    sc = SCALES[scale]; beat = 60 / bpm; bar = 4 * beat
    n = int((dur + 3) * MSR); out = np.zeros(n)

    def add(sig, t, g):
        i = int(t * MSR)
        if i >= n or g == 0: return
        j = min(n, i + len(sig)); out[i:j] += sig[: j - i] * g

    def deg(d, octv=0):
        return root + sc[d % 7] + 12 * (d // 7) + 12 * octv

    t, b = 0.0, 0
    while t < dur + 1:
        d = prog[b % len(prog)]
        chord = [deg(d), deg(d + 2), deg(d + 4)]
        if pd:
            for m in chord: add(pad(midi(m), bar + .3), t, .10 * pd)
        if bass:
            add(pluck(midi(deg(d, -1)), beat * 1.8, bright=.5), t, .32); add(pluck(midi(deg(d, -1)), beat * 1.8, bright=.5), t + 2 * beat, .26)
        if pl:
            steps = {'up': [0, 1, 2, 1, 0, 1, 2, 3], 'skip': [0, 2, 1, 2], 'slow': [0, 2], 'eighth': [0, 0, 1, 0, 2, 0, 1, 0]}.get(arp, [])
            for k, s in enumerate(steps):
                m = chord[s % 3] + (12 if s == 3 else 0) + 12
                add(pluck(midi(m), .6), t + k * bar / len(steps), .09 * pl * (1.0 if k % 2 == 0 else .75))
        for q in range(4):
            bt = t + q * beat
            if drums == 'pop':
                add(kick(), bt, .5 if q % 2 == 0 else 0); add(snare(), bt, .18 if q % 2 else 0)
                add(hat(q), bt + beat / 2, .25); add(hat(q + 9), bt, .15)
            elif drums == 'light':
                add(kick(), bt, .3 if q == 0 else 0); add(hat(q), bt + beat / 2, .18)
            elif drums == 'lofi':
                add(kick(), bt, .35 if q in (0, 2) else 0); add(snare(), bt, .1 if q in (1, 3) else 0); add(hat(q), bt + beat / 2, .12)
            elif drums == 'heart':
                if q in (0, 2): add(kick(), bt, .45); add(kick(), bt + .22, .3)
            elif drums == 'pulse':
                add(kick(), bt, .4); add(hat(q), bt + beat / 2, .22)
            elif drums == 'epic':
                add(kick(), bt, .55 if q in (0, 2) else .2); add(snare(), bt, .3 if q == 3 else 0)
        t += bar; b += 1
    out = out[: int(dur * MSR)]
    fade = min(len(out) // 3, int(1.2 * MSR)); out[-fade:] *= np.linspace(1, 0, fade)
    st = int(.3 * MSR); out[:st] *= np.linspace(0, 1, st)
    return out / (np.max(np.abs(out)) + 1e-9)


def whoosh(seed=0):
    n = int(.4 * MSR); r = np.random.default_rng(seed).standard_normal(n); t = np.arange(n) / MSR
    lp = np.convolve(r, np.ones(12) / 12, 'same')
    return lp * np.sin(np.pi * t / .4) ** 2 * .9


def blip(f=880, d=.12):
    n = int(d * MSR); t = np.arange(n) / MSR
    return np.sin(2 * np.pi * f * t * (1 + t * 3)) * np.exp(-t * 30)


def boom():
    n = int(.9 * MSR); t = np.arange(n) / MSR
    return np.sin(2 * np.pi * (40 + 60 * np.exp(-t * 8)) * t) * np.exp(-t * 4)


# ---- ambience (all synthesised): returns a mono bed of `d` seconds
def _noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n)


def _lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, 'same')


def amb_wind(d, seed=1):
    n = int(d * MSR); t = np.arange(n) / MSR
    return _lowpass(_noise(n, seed), 60) * (.55 + .45 * np.sin(2 * np.pi * .13 * t + seed)) * 2.2


def amb_rain(d, seed=2):
    n = int(d * MSR); x = _noise(n, seed)
    return (x - _lowpass(x, 8)) * .5


def amb_hum(d, seed=3):   # distant city traffic
    n = int(d * MSR); t = np.arange(n) / MSR
    return _lowpass(_noise(n, seed), 200) * 3 + np.sin(2 * np.pi * 55 * t) * .05


def amb_waves(d, seed=4):
    n = int(d * MSR); t = np.arange(n) / MSR
    return _lowpass(_noise(n, seed), 30) * (np.sin(2 * np.pi * .12 * t) ** 2) * 3


def chirp(f0=3200, seed=0):
    r = np.random.default_rng(seed); n = int(.09 * MSR); t = np.arange(n) / MSR
    f = f0 + r.uniform(-500, 500) + 1800 * np.sin(np.pi * t / .09)
    return np.sin(2 * np.pi * np.cumsum(f) / MSR) * np.sin(np.pi * t / .09) ** 2


def amb_birds(d, seed=5):
    out = np.zeros(int(d * MSR)); r = np.random.default_rng(seed); t = r.uniform(0, .8)
    while t < d - .5:
        for k in range(r.integers(2, 5)):                  # a short phrase of chirps
            i = int((t + k * .12) * MSR); c = chirp(r.uniform(2600, 4200), seed + int(t * 10) + k); out[i:i + len(c)] += c[: len(out) - i] * .5
        t += r.uniform(.9, 2.6)
    return out


def amb_crickets(d, seed=6):
    n = int(d * MSR); t = np.arange(n) / MSR
    return np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 28 * t) > .2) * (np.sin(2 * np.pi * .7 * t) > -.2) * .25


def footsteps(d, rate=1.9, seed=7):
    out = np.zeros(int(d * MSR)); n = int(.12 * MSR); t = np.arange(n) / MSR
    for k in range(int(d * rate)):
        step = (_lowpass(_noise(n, seed + k), 6) * 1.2 + np.sin(2 * np.pi * 90 * t)) * np.exp(-t * 38)
        i = int(k / rate * MSR); out[i:i + n] += step[: len(out) - i]
    return out


def door():
    n = int(.5 * MSR); t = np.arange(n) / MSR
    return np.sin(2 * np.pi * (300 + 200 * t) * t) * np.exp(-t * 6) * .4 + boom()[:n] * .6


AMB = {'wind': amb_wind, 'rain': amb_rain, 'city': amb_hum, 'waves': amb_waves, 'birds': amb_birds, 'crickets': amb_crickets}
ENV_AMB = {'forest': ['birds', 'wind'], 'park': ['birds'], 'farm': ['birds', 'wind'], 'mountain': ['wind'], 'snow': ['wind'],
           'night': ['crickets'], 'storm': ['rain', 'wind'], 'city': ['city'], 'beach': ['waves'], 'ocean': ['waves'], 'desert': ['wind']}
AMB_GAIN = {'wind': .05, 'rain': .06, 'city': .05, 'waves': .06, 'birds': .05, 'crickets': .03}


ENV_AMB.update({'storm': ['rain', 'wind', 'thunder'], 'river': ['river', 'birds'], 'classroom': ['classroom'], 'school': ['classroom'],
                'office': ['office'], 'kitchen': ['kitchen'], 'cafe': ['crowd']})


# ---- optional real-recording SFX library: a folder with index.json (set REELFORGE_SFX_DIR). Without it every sound is synthesised.
SFX_DIR = os.environ.get('REELFORGE_SFX_DIR', '')
LIB_AMB = {'birds': 'forest-birds', 'waves': 'ocean-waves', 'city': 'city-traffic', 'crickets': 'night-crickets', 'crowd': 'crowd-murmur'}
LIB_SFX = {'door': 'door-open', 'boom': 'impact', 'run': 'running', 'knock': 'door-knock'}
_LIB, _SND = None, {}


def sfx_index():
    global _LIB
    if _LIB is None:
        try: _LIB = json.load(open(os.path.join(SFX_DIR, 'index.json'), encoding='utf-8'))
        except Exception: _LIB = {}   # noqa: BLE001 - no library -> everything synthesised
    return _LIB


def sfx_variants(name):
    lib = sfx_index(); name = LIB_AMB.get(name, LIB_SFX.get(name, name))
    return [k for k in [name] + [f'{name}-{n}' for n in range(2, 10)] if k in lib]


def sfx_load(key):
    """mono float array at MSR for an index.json key (cached), None if unreadable"""
    if key not in _SND:
        try:
            x, sr = sf.read(os.path.join(SFX_DIR, sfx_index()[key]['file']), dtype='float32', always_2d=True); x = x.mean(1)
            if sr != MSR: x = np.interp(np.arange(int(len(x) * MSR / sr)) * sr / MSR, np.arange(len(x)), x)
            _SND[key] = x
        except Exception as e:  # noqa: BLE001
            log('sfx file unreadable, using synth:', key, str(e)[:120]); _SND[key] = None
    return _SND[key]


def sfx_real(name, seed=0, d=None):
    """real recording for an ambience/sfx name (variant picked by seed); ambience is looped with a 1 s crossfade
    from a random offset to exactly `d` seconds. Returns None when there is no usable file (caller synthesises)."""
    vs = sfx_variants(name)
    if not vs: return None
    key = vs[seed % len(vs)]; x = sfx_load(key)
    if x is None or not len(x): return None
    if d is None: return x
    n = int(d * MSR); xf = min(int(1.0 * MSR), len(x) // 3)
    r = np.random.default_rng(seed); x = np.roll(x, -int(r.uniform(0, len(x))))   # random start point
    out = np.zeros(n + len(x)); ramp = np.linspace(0, 1, xf); pos = 0; seg = x.copy()
    seg[:xf] *= ramp; seg[-xf:] *= ramp[::-1]
    while pos < n:
        out[pos:pos + len(seg)] += seg; pos += len(seg) - xf
    return out[:n]


def real_steps(d, rate=1.9, seed=7, surface='concrete'):
    """footsteps built from single recorded steps (step-<surface>-N), with timing/level jitter; None if no kit"""
    kit = [k for k in sfx_index() if k.startswith(f'step-{surface}-')] or [k for k in sfx_index() if k.startswith('step-concrete-')]
    if not kit: return None
    r = np.random.default_rng(seed); out = np.zeros(int(d * MSR) + MSR)
    for k in range(int(d * rate)):
        s = sfx_load(kit[r.integers(len(kit))])
        if s is None: return None
        i = int((k / rate + r.uniform(-.02, .02)) * MSR); i = max(0, i)
        out[i:i + len(s)] += s[: len(out) - i] * (10 ** (r.uniform(-3, 0) / 20) * (1.2 if rate > 2.5 else 1))
    return out[: int(d * MSR)]


STEP_SURFACE = {'forest': 'grass', 'park': 'grass', 'farm': 'grass', 'mountain': 'grass', 'desert': 'grass', 'snow': 'snow', 'beach': 'grass',
                'house': 'wood', 'home': 'wood', 'room': 'wood', 'office': 'carpet', 'classroom': 'wood', 'school': 'wood'}


def sfx_track(tl, dur):
    out = np.zeros(int((dur + 1) * MSR))

    def add(sig, t, g):
        i = int(max(0, t) * MSR); j = min(len(out), i + len(sig)); out[i:j] += sig[: j - i] * g

    def one(name, t, db=0.0, seed=0, synth=None, sg=0.0):
        """real one-shot (library files sit at ~-20 LUFS; db trims it), else the synth with its old gain"""
        x = sfx_real(name, seed)
        if x is not None: add(x, t, 10 ** (db / 20))
        elif synth is not None: add(synth(), t, sg)

    th = tl.get('theme')
    for i, sc in enumerate(tl['scenes']):
        v = sc.get('visual', {}); typ = v.get('type'); st = sc['start']; d = sc['end'] - st
        surf = v.get('surface') or STEP_SURFACE.get(v.get('env'), 'concrete')
        # ambience: the scene's own list, else the plan's, else what its environment sounds like
        amb = v.get('ambience', tl.get('ambience', ENV_AMB.get(v.get('env'), [])))
        for a in amb:
            bed = sfx_real(a, seed=i * 11 + len(a), d=d + .4)   # real loop at ~-28 LUFS
            g = 1.0
            if bed is None and a in AMB: bed, g = AMB[a](d + .4, seed=i * 11 + len(a)), AMB_GAIN[a]
            if bed is not None:
                fade = np.minimum(1, np.minimum(np.arange(len(bed)), np.arange(len(bed))[::-1]) / (.3 * MSR))
                add(bed * fade, st - .2, g)
        for a in v.get('sfx', []):
            nm, at, db = (a.get('name'), a.get('at'), float(a.get('gain', 0))) if isinstance(a, dict) else (a, None, 0.0)
            if nm in ('footsteps', 'run'):
                rate = 3.2 if nm == 'run' else 1.9; t0 = st + (.1 if at is None else at); ln = d * .8
                fs = real_steps(ln, rate, seed=i, surface=surf)
                if fs is not None: add(fs, t0, 10 ** ((db - 4) / 20))
                else: add(footsteps(ln, rate=rate, seed=i), t0, .22)
            elif nm == 'door': one('door', st + (.2 if at is None else at), db, i, door, .35)
            elif nm == 'chirp': add(chirp(seed=i), st + (.3 if at is None else at), .3)
            elif nm == 'boom': one('boom', st + (.05 if at is None else at), db, i, boom, .45)
            elif nm and sfx_index().get((sfx_variants(nm) or [''])[0], {}).get('kind') == 'ambience':   # a bed named in "sfx": play it for the scene
                t0 = st + (.2 if at is None else at); bed = sfx_real(nm, i, d=max(.5, sc['end'] - t0))
                add(bed * np.minimum(1, np.minimum(np.arange(len(bed)), np.arange(len(bed))[::-1]) / (.3 * MSR)), t0, 10 ** (db / 20))
            elif nm: one(nm, st + (.2 if at is None else at), db, i)   # any index.json name, e.g. "door-knock", "applause"
        names = [a.get('name') if isinstance(a, dict) else a for a in v.get('sfx', [])]
        for a in v.get('actors', []):   # automatic footsteps for anyone walking or running
            if a.get('to') is not None and 'footsteps' not in names:
                md = a.get('moveDur') or max(.8, d * .7); rate = 3.2 if a.get('run') else 1.9
                fs = real_steps(md, rate, seed=i + 3, surface=surf)
                if fs is not None: add(fs, st + a.get('moveAt', 0), 10 ** (-7 / 20))
                else: add(footsteps(md, rate=rate, seed=i + 3), st + a.get('moveAt', 0), .16)
        if i > 0 and th not in ('chat', 'chatdark', 'minimal'):
            one('whoosh', st - .2, -8 if th != 'whiteboard' else -14, i, lambda: whoosh(i), .22 if th != 'whiteboard' else .1)
        if typ in ('countdown', 'reveal') or (typ == 'hook' and i == 0):
            one('boom', st + .05, -2, i, boom, .45)
        if typ in ('stat', 'chart'):
            one('ding', st + .15, -10, i, lambda: blip(660), .12)
        if typ == 'chat':
            msgs = v.get('messages', []); step = d * .88 / max(1, len(msgs))
            for k, m in enumerate([m for m in msgs if not m.get('typing')]):
                at = m.get('at', k * step + (.1 if m.get('from') == 'me' else .5)); me = m.get('from') == 'me'
                one('message-send' if me else 'pop', st + at, -8, k, lambda: blip(1200 if me else 900, .09), .18)
        if typ in ('list', 'timeline'):
            n = len(v.get('items', v.get('events', []))); per = d * (.8 if typ == 'list' else .85) / max(1, n)
            for k in range(n): one('pop', st + (.3 if typ == 'list' else .1) + k * per, -9, k, lambda: blip(700 + k * 80), .12)
        if v.get('shake'): one('boom', st, -4, i + 1, boom, .35)
    return out[: int(dur * MSR)]


def mix(wd, tl, vo, vsr, mood, music_on=True, sfx_on=True):
    dur = tl['duration']; n = int(dur * MSR)
    voi = np.interp(np.arange(n) / MSR, np.arange(len(vo)) / vsr, vo, right=0)
    m = music(mood, dur)[:n] if music_on else np.zeros(n); m = np.pad(m, (0, n - len(m)))
    # optional music arc: a scene's "musicGain" (0 = silence before a scare, 1 = normal, 1.6 = swell) ramps over 0.35 s
    if any('musicGain' in sc for sc in tl['scenes']):
        g = np.ones(n)
        for sc in tl['scenes']:
            a, b = int(sc['start'] * MSR), int(sc['end'] * MSR); g[a:b] = float(sc.get('musicGain', 1))
        k = int(.35 * MSR); g = np.convolve(np.pad(g, (k, k), mode='edge'), np.ones(k) / k, 'same')[k:k + n]
        m = m * g
    s = sfx_track(tl, dur)[:n] if sfx_on else np.zeros(n); s = np.pad(s, (0, n - len(s)))
    win = int(.25 * MSR)
    env = np.convolve(np.abs(voi), np.ones(win) / win, 'same')
    duck = 1 - .55 * np.clip(env / (np.percentile(env, 90) + 1e-9), 0, 1)
    rms = np.sqrt(np.mean(voi[np.abs(voi) > .01] ** 2)) + 1e-9
    mixd = voi * (.2 / rms) + m * duck * (.14 if mood == 'dark' else .11) + s
    mixd = np.tanh(mixd * 1.1) / np.tanh(1.1)
    mixd *= .89 / (np.max(np.abs(mixd)) + 1e-9)
    sf.write(os.path.join(wd, 'mix.wav'), np.stack([mixd, mixd], 1).astype(np.float32), MSR)


# ---------------------------------------------------------------- output
def finish(video, mixwav, out, plan):
    """mux the audio, master loudness to -14 LUFS, and fit 16:9 / 1:1 by placing the vertical frame on a blurred copy"""
    R = plan.get('render') or {}
    ow, oh = R.get('outW'), R.get('outH')
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', video, '-i', mixwav]
    if ow and oh and (ow, oh) != (R.get('w'), R.get('h')):
        fc = (f'[0:v]split[a][b];[a]scale={ow}:{oh}:force_original_aspect_ratio=increase,crop={ow}:{oh},boxblur=40:2,eq=brightness=-0.12[bg];'
              f'[b]scale=-2:{oh}[fg];[bg][fg]overlay=(W-w)/2:0,format=yuv420p[v]')
        crf = '20'
        cmd += ['-filter_complex', fc, '-map', '[v]', '-map', '1:a', '-c:v', 'libx264', '-preset', 'fast' if ow * oh > 4e6 else 'medium', '-crf', crf]
    else:
        cmd += ['-map', '0:v', '-map', '1:a', '-c:v', 'copy']
    cmd += ['-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True)


def preview(voice, lang, out):
    samples = {'en': 'Hi! This is the voice that will tell your story.', 'en-gb': 'Hello! This is the voice that will tell your story.',
               'hi': 'नमस्ते! यह आवाज़ आपकी कहानी सुनाएगी।', 'ur': 'السلام علیکم! یہ آواز آپ کی کہانی سنائے گی۔',
               'es': '¡Hola! Esta es la voz que contará tu historia.', 'fr': 'Bonjour ! Voici la voix qui racontera votre histoire.',
               'it': 'Ciao! Questa è la voce che racconterà la tua storia.', 'pt': 'Olá! Esta é a voz que vai contar a sua história.'}
    text = samples.get(lang, samples['en'])
    if voice == 'cb_expressive':
        s, sr = expressive_lines([{'text': text, 'lang': lang.split('-')[0], 'energy': .6}], tempfile.mkdtemp())[0], VOICE_SR
    else:
        s, sr = say_line(None if voice == 'ur_natural' else kokoro(), text, voice, 1.0, lang)
    sf.write(out, s, sr)


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args[0] == '--preview':
        return preview(args[1], args[2], args[3])
    plan_path = os.path.realpath(args[0])
    plan = json.load(open(plan_path, encoding='utf-8'))
    pid = plan.get('id') or os.path.splitext(os.path.basename(plan_path))[0]
    wd = os.path.join(DATA, 'work', pid); os.makedirs(wd, exist_ok=True)
    out_dir = os.path.join(DATA, 'out'); os.makedirs(out_dir, exist_ok=True)
    workers = args[args.index('--workers') + 1] if '--workers' in args else '4'
    t0 = time.time()
    scenes = plan['scenes']
    lang = plan.get('lang') or 'en'
    voice = plan.get('voice') or 'af_heart'; speed = float(plan.get('speed', 1.0))
    tlp = os.path.join(wd, 'timeline.json')
    if '--reuse-audio' in args and os.path.exists(tlp):
        old = json.load(open(tlp, encoding='utf-8'))
        vo, vsr = sf.read(os.path.join(wd, 'vo.wav'), dtype='float32')
        timing = [(s['start'], s['end'], 0) for s in old['scenes']]; words = old['words']
        timing[-1] = (timing[-1][0], old['duration'] - .4, 0)
    elif plan.get('voiceFile'):
        log(f'{pid}: using your recording {os.path.basename(plan["voiceFile"])}')
        vo, vsr, timing, words = uploaded_voice(plan['voiceFile'], scenes, plan, wd)
    else:
        if not LANGS.get(lang, {}).get('kokoro'):
            sys.exit(f'There is no free voice for {LANGS.get(lang, {}).get("name", lang)} yet. Upload your own recording instead.')
        log(f'{pid}: voice {voice} ({lang}) x{speed}')
        vo, vsr, timing = tts(scenes, voice, speed, wd, lang)
        log(f'voice {len(vo) / vsr:.1f}s, timing the captions')
        step('timing', 10)
        words = timed_words(vo, vsr, scenes, timing, plan)
    english = plan.get('subtitles') == 'en' and not lang.startswith('en')
    if english and '--reuse-audio' not in args:
        log('writing English subtitles (Whisper translation)')
        try:
            words = speech.english_words(speech.resample(vo, vsr, 16000), LANGS.get(lang, {}).get('whisper'), plan.get('asrModel') or 'small')
        except Exception as e:  # noqa: BLE001
            english = False; log('English subtitles failed, keeping the video language:', str(e)[:200])
    step('timing', 100)
    tl = {k: v for k, v in plan.items() if k != 'scenes'}
    tl['scenes'] = [{**sc, 'start': round(st, 3), 'end': round(en, 3)} for sc, (st, en, _) in zip(scenes, timing)]
    tl['words'] = words
    tl['duration'] = round(timing[-1][1] + .4 + float((plan.get('endCard') or {}).get('secs') or 0), 3)
    tl['scenes'][-1]['end'] = tl['duration']
    tl['rtl'] = not english and bool(LANGS.get(lang, {}).get('rtl')) and not (plan.get('captionScript') != 'native' and any(sc.get('speak') for sc in scenes))
    json.dump(tl, open(tlp, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    if '--stills' in args:
        subprocess.run(['node', os.path.join(HERE, 'render.mjs'), tlp, os.path.join(wd, 'x.mp4'),
                        '--stills', args[args.index('--stills') + 1], '--stills-dir', os.path.join(wd, 'stills')], check=True)
        return
    log('drawing the frames')
    video = os.path.join(wd, 'video.mp4')
    subprocess.run(['node', os.path.join(HERE, 'render.mjs'), tlp, video, '--workers', workers], check=True)
    log('mixing music and sound effects')
    step('mix', 20)
    mix(wd, tl, vo, vsr, plan.get('music', 'curious'), plan.get('musicOn', True), plan.get('sfxOn', True))
    out = os.path.join(out_dir, f'{pid}.mp4')
    step('mix', 60)
    finish(video, os.path.join(wd, 'mix.wav'), out, plan)
    thumb_t = min(tl['duration'] * .5, max(1.2, tl['scenes'][0]['end'] * .6))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{thumb_t:.2f}', '-i', out, '-frames:v', '1', '-vf', 'scale=540:-2',
                    os.path.join(out_dir, f'{pid}.jpg')], check=True)
    json.dump({'id': pid, 'title': plan.get('title', pid), 'template': plan.get('template'), 'lang': lang, 'duration': tl['duration'],
               'render': plan.get('render'), 'created': int(time.time()), 'director': plan.get('director')},
              open(os.path.join(out_dir, f'{pid}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    step('mix', 100)
    log(f'done in {time.time() - t0:.0f}s -> {out}  ({tl["duration"]:.1f}s video)')


if __name__ == '__main__':
    main()
