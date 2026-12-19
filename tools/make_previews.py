#!/usr/bin/env python3
"""Render the style previews shown on the template cards: app/previews/<template>.jpg

Each preview is 3 real frames from ReelForge itself (free director + production team + engine), side by side,
made from a sample script that suits the template. Run it again after changing a theme or template:
    .venv/bin/python tools/make_previews.py [template ...]
"""
import json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
import director_free, team  # noqa: E402

STORY = ("Maya found an old map in her grandmother's house. \"Leo, look at this!\" Maya shouted. "
         "Leo and Maya walked into the forest for 3 hours. Inside a tiny door, 1000 fireflies lit up the room. "
         "Leo smiled at Maya. The map had led them home.")
FACTS = ("Your heart beats about 100,000 times a day. That is 35 million beats a year. "
         "A blue whale's heart is as big as a small car, while a hummingbird's heart beats 1200 times a minute. "
         "In 1967, doctors did the first heart transplant. So take care of yours.")
COUNTDOWN = ("The 3 fastest animals on Earth.\n3. The lion runs 80 km per hour.\n2. The cheetah hits 110 km per hour.\n"
             "1. The peregrine falcon dives at 390 km per hour.")
CHAT = '"Are you awake?" she texted at 3 AM. "Yes, why?" he replied. "Look outside your window." He froze. Nobody was there.'
SAMPLE = {'facts-figures': FACTS, 'data-story': FACTS, 'money': FACTS, 'news-facts': FACTS, 'did-you-know': FACTS, 'science-space': FACTS,
          'whiteboard': FACTS, 'pencil-sketch': FACTS, 'top5-countdown': COUNTDOWN, 'text-story': CHAT}
TIMES = '1.3,5.2,9.6'


def make(tid, out_dir, data):
    plan = director_free.make_plan(SAMPLE.get(tid, STORY), tid, 'en')
    plan, _ = team.produce(plan, end_card=False)
    plan.update(id='preview-' + tid, render={'w': 1080, 'h': 1920, 'fps': 30}, musicOn=False, sfxOn=False, asrModel='off')
    pp = os.path.join(data, 'plans', plan['id'] + '.json'); os.makedirs(os.path.dirname(pp), exist_ok=True)
    json.dump(plan, open(pp, 'w', encoding='utf-8'), ensure_ascii=False)
    env = {**os.environ, 'REELFORGE_DATA': data}
    subprocess.run([sys.executable, os.path.join(ROOT, 'build.py'), pp, '--stills', TIMES], check=True, env=env, capture_output=True)
    sd = os.path.join(data, 'work', plan['id'], 'stills')
    frames = [os.path.join(sd, f'still_{float(t):.2f}.jpg') for t in TIMES.split(',')]
    inputs = sum((['-i', f] for f in frames), [])
    fc = ''.join(f'[{i}:v]scale=180:320[f{i}];' for i in range(3)) + '[f0][f1][f2]hstack=3'
    out = os.path.join(out_dir, tid + '.jpg')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', fc, '-q:v', '5', out], check=True)
    return out


def main():
    templates = json.load(open(os.path.join(ROOT, 'templates.json'), encoding='utf-8'))
    ids = sys.argv[1:] or list(templates)
    out_dir = os.path.join(ROOT, 'app', 'previews'); os.makedirs(out_dir, exist_ok=True)
    data = tempfile.mkdtemp(prefix='reelforge-previews-')
    try:
        for tid in ids:
            print(tid, '->', os.path.relpath(make(tid, out_dir, data), ROOT), flush=True)
    finally:
        shutil.rmtree(data, ignore_errors=True)


if __name__ == '__main__':
    main()
