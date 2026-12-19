"""Native Urdu voice: Matcha-TTS trained on Urdu speech (AhsanTalal/urdu-matcha-tts, Apache-2.0) + Vocos 22 kHz vocoder
(BSC-LT, Apache-2.0), as 16-bit ONNX files from riddleswan/urdu-voice (66 MB). Runs on the CPU with onnxruntime, about
20x faster than real time. The installer puts the files in models/urdu/. Training data: UrduSpeech / AI4Bharat Rasa (CC BY 4.0).
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.realpath(__file__))
DIR = os.path.join(os.environ.get('REELFORGE_MODELS') or os.path.join(HERE, 'models'), 'urdu')
SR = 22050
_M = None


def available():
    return all(os.path.exists(os.path.join(DIR, f)) for f in ('matcha_tts.wfp16.onnx', 'vocos.wfp16.onnx', 'vocab.json'))


def _load():
    global _M
    if _M is None:
        import onnxruntime as ort
        if not available(): raise FileNotFoundError('The Urdu voice is missing. Run the installer again.')
        opt = ort.SessionOptions(); opt.log_severity_level = 3
        stoi = json.load(open(os.path.join(DIR, 'vocab.json'), encoding='utf-8'))
        _M = (stoi, ort.InferenceSession(os.path.join(DIR, 'matcha_tts.wfp16.onnx'), opt, providers=['CPUExecutionProvider']),
              ort.InferenceSession(os.path.join(DIR, 'vocos.wfp16.onnx'), opt, providers=['CPUExecutionProvider']))
    return _M


def _istft(spec, n_fft=1024, hop=256):
    frames = np.fft.irfft(spec, n=n_fft, axis=0)
    win = np.hanning(n_fft + 1)[:-1].astype(np.float32); T = frames.shape[1]
    out = np.zeros(n_fft + hop * (T - 1), np.float32); norm = np.zeros_like(out)
    for t in range(T):
        out[t * hop:t * hop + n_fft] += frames[:, t] * win; norm[t * hop:t * hop + n_fft] += win ** 2
    pad = (n_fft - hop) // 2
    return (out / np.maximum(norm, 1e-8))[pad:-pad]


def say(text, speed=1.0, energy=.5):
    """Urdu (Nastaliq) text -> (float32 samples, 22050). energy .25-1: higher = livelier, more varied and slightly faster."""
    stoi, am, voc = _load(); sp = stoi[' ']
    ids = [stoi.get(c, sp) for c in ' '.join(text.split())]
    x = [0] * (len(ids) * 2 + 1); x[1::2] = ids
    temp = .45 + .4 * float(energy); length = (1.08 - .18 * float(energy)) / max(.5, float(speed))
    mel, ml = am.run(None, {'x': np.array([x], np.int64), 'x_lengths': np.array([len(x)], np.int64),
                            'scales': np.array([temp, length], np.float32)})
    mag, re_, im = voc.run(None, {'mels': mel[:, :, :int(ml[0])]})
    a = _istft(mag[0] * (re_[0] + 1j * im[0]))
    return (a / (np.abs(a).max() + 1e-9) * .9).astype(np.float32), SR
