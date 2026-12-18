#!/usr/bin/env python3
"""Voice emotion performance layer (local, ffmpeg filters — no AI model, no license issue).

TTS engines without an emotion control (OmniVoice, Kokoro, SYSPIN, Matcha) still sound flat when a character is
terrified or roaring. This module re-performs a finished line:
    from emotion_fx import apply, TTS_HINTS
    y = apply(samples, sr, 'scared')
TTS_HINTS[emotion] gives what to ask the TTS for *before* the effect (speed, text delivery).

Emotions: scared, angry, roar, sad, happy, excited, whisper, giant, tiny, echo, calm.
Effects are deliberately moderate: they colour a real voice, they must not turn it into a robot."""
import os, subprocess, tempfile
import numpy as np
import soundfile as sf


def _pitch(semitones, sr):
    """pitch shift keeping duration: asetrate + atempo + resample back"""
    k = 2 ** (semitones / 12)
    return f'asetrate={int(sr * k)},atempo={1 / k:.5f},aresample={sr}'


def chain(emotion, sr):
    e = (emotion or '').lower()
    return {
        'scared':  f'{_pitch(1.2, sr)},vibrato=f=7:d=0.45,tremolo=f=6:d=0.35,highpass=f=140',
        'angry':   f'{_pitch(-1.0, sr)},compand=attacks=0.01:decays=0.2:points=-80/-80|-30/-15|0/-3,aexciter=amount=1.5:drive=6,bass=g=3',
        'roar':    f'{_pitch(-3.0, sr)},compand=attacks=0.005:decays=0.25:points=-80/-80|-35/-12|0/-2,aexciter=amount=2.5:drive=9,bass=g=6,aecho=0.8:0.6:45:0.25',
        'sad':     f'{_pitch(-0.5, sr)},lowpass=f=3800,aecho=0.8:0.5:60:0.18',
        'happy':   f'{_pitch(0.8, sr)},treble=g=3',
        'excited': f'{_pitch(1.2, sr)},treble=g=4,compand=attacks=0.01:decays=0.15:points=-80/-80|-30/-18|0/-4',
        'whisper': 'highpass=f=350,treble=g=4,volume=0.8',
        'giant':   f'{_pitch(-4.0, sr)},bass=g=5,aecho=0.8:0.7:90:0.3',
        'tiny':    f'{_pitch(4.0, sr)},highpass=f=180',
        'echo':    'aecho=0.8:0.8:180|360:0.4|0.25',
        'calm':    'lowpass=f=6500',
    }.get(e)


TTS_HINTS = {
    'scared':  {'speed': 1.08, 'text': 'break words with ... and repeat first syllables: "M-maaf kar do..."'},
    'angry':   {'speed': 1.05, 'text': 'short sentences, exclamation marks'},
    'roar':    {'speed': 0.95, 'text': 'stretch vowels: "Kaaaun hai?!" and layer the lion-roar SFX under it'},
    'sad':     {'speed': 0.9,  'text': 'add [sigh] and [pause 0.5s]'},
    'happy':   {'speed': 1.05, 'text': 'add [laughter] where natural'},
    'excited': {'speed': 1.1,  'text': 'exclamations'},
    'whisper': {'speed': 0.95, 'text': ''},
    'giant':   {'speed': 0.92, 'text': ''},
    'tiny':    {'speed': 1.08, 'text': ''},
}


def apply(samples, sr, emotion):
    """float32 mono in -> float32 mono out with the emotion performance (unchanged for unknown emotion or ffmpeg error)"""
    af = chain(emotion, sr)
    samples = np.asarray(samples, dtype=np.float32)
    if not af or len(samples) == 0:
        return samples
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, 'in.wav'), os.path.join(d, 'out.wav')
        sf.write(a, samples, sr)
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a, '-af', af, '-ac', '1', '-ar', str(sr), b],
                           capture_output=True, text=True)
        if r.returncode:
            print('emotion_fx: ffmpeg failed for', emotion, r.stderr[-300:])
            return samples
        y, _ = sf.read(b, dtype='float32')
    peak = float(np.max(np.abs(y))) or 1.0
    return (y / peak * min(0.98, float(np.max(np.abs(samples))) * 1.15)).astype(np.float32)


if __name__ == '__main__':
    import sys
    x, sr = sf.read(sys.argv[1], dtype='float32')
    sf.write(sys.argv[3], apply(x if x.ndim == 1 else x.mean(1), sr, sys.argv[2]), sr)
    print('wrote', sys.argv[3])
