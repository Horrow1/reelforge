#!/usr/bin/env python3
"""ReelForge expressive voices (optional add-on): Chatterbox Multilingual by Resemble AI (MIT), with an energy control.

Runs inside its own environment (.venv-expressive, made by `./install.sh --expressive-voice` or `install.ps1 -ExpressiveVoice`)
because it needs PyTorch. build.py calls it with a list of lines and reads back one WAV per line:

    .venv-expressive/bin/python natural_voice.py request.json out_dir     # request: {"lines": [{"text", "lang", "energy"}]}
    .venv-expressive/bin/python natural_voice.py --download               # fetch the model once (about 3 GB)

Every clip carries Resemble AI's inaudible Perth watermark, which marks it as AI-generated audio.
"""
import json, os, sys, time

LANGS = {'ar', 'da', 'de', 'el', 'en', 'es', 'fi', 'fr', 'he', 'hi', 'it', 'ja', 'ko', 'ms', 'nl', 'no', 'pl', 'pt', 'ru', 'sv', 'sw', 'tr', 'zh'}


def load():
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    dev = 'mps' if torch.backends.mps.is_available() else 'cuda' if torch.cuda.is_available() else 'cpu'
    try:
        return ChatterboxMultilingualTTS.from_pretrained(device=dev), dev
    except Exception as e:  # noqa: BLE001  (some GPUs miss an operator: CPU always works, only slower)
        print('GPU load failed, using CPU:', str(e)[:200], flush=True)
        return ChatterboxMultilingualTTS.from_pretrained(device='cpu'), 'cpu'


def main():
    if sys.argv[1:] == ['--download']:
        m, dev = load(); print(f'expressive voices ready ({dev}, {m.sr} Hz)'); return
    req, out = json.load(open(sys.argv[1], encoding='utf-8')), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    import torch, torchaudio as ta
    m, dev = load()
    print(f'loaded on {dev}', flush=True)
    lines = req['lines']
    for i, ln in enumerate(lines):
        t = time.time()
        lang = ln.get('lang', 'en').split('-')[0]
        if lang not in LANGS: sys.exit(f'expressive voices do not speak "{lang}"')
        e = max(.25, min(1.0, float(ln.get('energy', .5))))
        with torch.no_grad():
            wav = m.generate(ln['text'], language_id=lang, exaggeration=e, cfg_weight=.5 if e < .6 else .35)
        ta.save(os.path.join(out, f'{i:03d}.wav'), wav.cpu(), m.sr)
        print(f'LINE {i + 1}/{len(lines)} {wav.shape[-1] / m.sr:.1f}s in {time.time() - t:.1f}s', flush=True)


if __name__ == '__main__':
    main()
