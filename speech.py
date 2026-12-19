"""Speech helpers: decode audio, Whisper word timings (faster-whisper, MIT, runs on CPU), and aligning those
timings to the script so captions show the script's own words. No paid APIs."""
import difflib, json, os, re, subprocess, unicodedata
import numpy as np

HERE = os.path.dirname(os.path.realpath(__file__))
MODELS = os.path.join(HERE, 'models')
_WHISPER = {}


def load_audio(path, sr=16000):
    """any audio/video file -> mono float32 at `sr` (ffmpeg does the decoding)"""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def resample(x, sr_in, sr_out):
    if sr_in == sr_out: return x.astype(np.float32)
    n = int(len(x) * sr_out / sr_in)
    return np.interp(np.arange(n) * sr_in / sr_out, np.arange(len(x)), x).astype(np.float32)


def whisper(model='base'):
    """model: a size name (tiny/base/small/medium/large-v3/turbo; downloaded once into models/whisper) or a local folder"""
    if model not in _WHISPER:
        from faster_whisper import WhisperModel
        _WHISPER[model] = WhisperModel(model, device='cpu', compute_type='int8', download_root=os.path.join(MODELS, 'whisper'))
    return _WHISPER[model]


def transcribe(audio16k, lang=None, model='base'):
    """-> (words [{w,s,e}], full text, detected language)"""
    segs, info = whisper(model).transcribe(audio16k, language=lang, word_timestamps=True, vad_filter=False, beam_size=5)
    words, text = [], []
    for s in segs:
        text.append(s.text.strip())
        for w in s.words or []:
            if w.word.strip(): words.append({'w': w.word.strip(), 's': float(w.start), 'e': float(w.end)})
    return words, ' '.join(text).strip(), info.language


def english_words(audio16k, lang=None, model='small'):
    """English subtitles for speech in another language: Whisper's built-in translation, free and offline.
    tiny/base translate badly and turbo cannot translate, so those fall back to small.
    -> words [{w,s,e}]; each line's words are spread over the time that line is spoken"""
    if model not in ('small', 'medium', 'large-v3'): model = 'small'
    segs, _ = whisper(model).transcribe(audio16k, language=lang, task='translate', beam_size=5, vad_filter=False)
    out = []
    for sg in segs:
        ws = sg.text.split()
        if not ws: continue
        span, total = max(.2, sg.end - sg.start), sum(len(w) + 2 for w in ws)
        t = float(sg.start)
        for w in ws:
            d = span * (len(w) + 2) / total
            out.append({'w': w, 's': round(t, 3), 'e': round(t + d * .95, 3)}); t += d
    return out


CJK = re.compile(r'[぀-ヿ㐀-鿿가-힯]')


def split_words(text):
    """caption tokens: words split on spaces; long runs of Chinese/Japanese/Korean are cut into 4-character pieces"""
    out = []
    for w in str(text).split():
        if len(w) > 6 and CJK.search(w):
            out += [w[i:i + 4] for i in range(0, len(w), 4)]
        else:
            out.append(w)
    return out


def norm(w):
    """letters, marks (Hindi matras) and digits only, lower case"""
    return ''.join(c for c in unicodedata.normalize('NFC', str(w).lower()) if unicodedata.category(c)[0] in 'LMN')


def align(script_words, heard, t0=0.0, t1=None):
    """give every script word a time from the recognised words `heard`; unmatched words are spread between their
    matched neighbours by length. Returns [{w,s,e}] in script order."""
    if not script_words: return []
    t1 = t1 if t1 is not None else (heard[-1]['e'] if heard else t0 + len(script_words) * .35)
    a, b = [norm(w) for w in script_words], [norm(h['w']) for h in heard]
    times = [None] * len(script_words)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            for k in range(i2 - i1): times[i1 + k] = (heard[j1 + k]['s'], heard[j1 + k]['e'])
        elif tag == 'replace' and j2 > j1:   # same stretch said differently ("1999" vs "nineteen ninety nine"): share its time
            s, e = heard[j1]['s'], heard[j2 - 1]['e']; L = sum(len(x) + 1 for x in a[i1:i2]) or 1; t = s
            for k in range(i1, i2):
                d = (e - s) * (len(a[k]) + 1) / L; times[k] = (t, t + d); t += d
    # fill gaps by interpolation
    i = 0; n = len(times)
    while i < n:
        if times[i] is not None: i += 1; continue
        j = i
        while j < n and times[j] is None: j += 1
        s = times[i - 1][1] if i > 0 else t0
        e = times[j][0] if j < n else t1
        if e < s: e = s
        L = sum(len(script_words[k]) + 1 for k in range(i, j)); t = s
        for k in range(i, j):
            d = (e - s) * (len(script_words[k]) + 1) / L; times[k] = (t, t + d); t += d
        i = j
    out = []
    for w, (s, e) in zip(script_words, times):
        out.append({'w': w, 's': round(max(t0, s), 3), 'e': round(max(s + .05, e), 3)})
    return out


if __name__ == '__main__':   # python speech.py <audio> [lang] [model]  -> prints the transcript as JSON
    import sys
    a = load_audio(sys.argv[1]); lang = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != 'auto' else None
    words, text, lg = transcribe(a, lang, sys.argv[3] if len(sys.argv) > 3 else 'base')
    print(json.dumps({'text': text, 'language': lg, 'words': len(words)}, ensure_ascii=False))
