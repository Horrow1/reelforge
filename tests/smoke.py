"""End-to-end check: free director -> voice -> caption timing -> frames -> music -> mp4, in two sizes.
Needs ./install.sh (or install.bat) first.   .venv/bin/python tests/smoke.py   (Windows: .venv\\Scripts\\python.exe tests\\smoke.py)"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault('REELFORGE_DATA', os.path.join(ROOT, 'data', 'smoke'))
import director_free  # noqa: E402

DATA = os.environ['REELFORGE_DATA']
os.makedirs(os.path.join(DATA, 'plans'), exist_ok=True)
STORY = 'The ocean covers most of our planet. Yet we have explored less than 5 percent of it. Scientists think millions of creatures are still hiding in the dark.'
CASES = [('smoke-en-916', 'science-space', 'en', {'w': 404, 'h': 720, 'scale': 0.375, 'fps': 24}),
         ('smoke-hi-169', 'kids-science', 'hi', {'w': 404, 'h': 720, 'scale': 0.375, 'fps': 24, 'outW': 1280, 'outH': 720})]
HINDI = 'एक रात जंगल से अजीब आवाज़ें आने लगीं। सब लोग डर गए। राजू ने अपनी बिल्ली को उठाया और जंगल की तरफ चल पड़ा।'
env = {**os.environ, 'PYTHONUTF8': '1'}
for vid, tpl, lang, render in CASES:
    plan = director_free.make_plan(HINDI if lang == 'hi' else STORY, tpl, lang)
    plan.update(id=vid, render=render, asrModel=os.environ.get('SMOKE_ASR', 'tiny'))
    pp = os.path.join(DATA, 'plans', vid + '.json')
    json.dump(plan, open(pp, 'w', encoding='utf-8'), ensure_ascii=False)
    subprocess.run([sys.executable, os.path.join(ROOT, 'build.py'), pp, '--workers', '2'], check=True, env=env)
    out = os.path.join(DATA, 'out', vid + '.mp4')
    probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height', '-show_entries', 'format=duration',
                            '-of', 'json', out], capture_output=True, text=True, check=True)
    info = json.loads(probe.stdout)
    v = next(s for s in info['streams'] if s['codec_type'] == 'video')
    want = (render.get('outW', render['w']), render.get('outH', render['h']))
    assert (v['width'], v['height']) == want, f'{vid}: size {v["width"]}x{v["height"]}, expected {want}'
    assert any(s['codec_type'] == 'audio' for s in info['streams']), f'{vid}: no audio'
    assert float(info['format']['duration']) > 3, f'{vid}: too short'
    print(f'OK {vid}: {v["width"]}x{v["height"]}, {float(info["format"]["duration"]):.1f}s')
print('smoke test passed')
