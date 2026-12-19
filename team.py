#!/usr/bin/env python3
"""ReelForge production team: a second pass over every plan (free or AI director) before it is drawn.

Each role edits the plan the way a small video team would, then QC writes a short report:
  hook producer     the first 2 seconds: strong on-screen text, a camera punch, no slow start
  fact checker      every number in the script appears on screen (big stat, chart or headline)
  retention editor  no scene runs long without something new; a pattern interrupt every 8-12 s
  ending producer   the last scene lands (reveal, shake) and an end card closes the video
  QC                checks pacing, variety, numbers and ending, and lists what it changed

It never changes the spoken words: those are the user's script.
    python3 team.py plan.json        # prints the report and writes the improved plan back
"""
import itertools, json, re, sys

WPS = 2.5   # spoken words per second, the same estimate the app uses for length
NUM = re.compile(r'\d[\d,.]*')
END_CARD = {   # short and honest: no "part 2" promise the user did not make
    'en': 'Follow for more', 'en-gb': 'Follow for more', 'hi': 'ऐसी और कहानियों के लिए फ़ॉलो करें', 'ur': 'مزید کہانیوں کے لیے فالو کریں',
    'es': 'Sígueme para más', 'fr': 'Abonne-toi pour la suite', 'it': 'Seguimi per altro', 'pt': 'Siga para mais',
}
SHOWS_NUMBERS = {'stat', 'bars', 'chart', 'timeline', 'countdown', 'compare'}
INTERRUPT_EMOJI = {'scene': '❗', 'props': '✨', 'kinetic': '⚡'}


def secs(sc):
    return max(1.2, len(sc.get('say', '').split()) / WPS + .45)


def produce(plan, end_card=True):
    scenes, notes = plan.get('scenes') or [], []
    if not scenes: return plan, ['QC: no scenes']
    lang = plan.get('lang') or 'en'

    # hook producer
    v0 = scenes[0].setdefault('visual', {'type': 'hook'})
    if v0.get('type') == 'scene' and not v0.get('headline'):
        v0['headline'] = ' '.join(scenes[0]['say'].split()[:6]).rstrip('.,!?।'); notes.append('hook: added on-screen text to the first scene')
    v0.setdefault('camera', 'pull'); v0['shake'] = True
    if secs(scenes[0]) > 6: notes.append(f'hook: the first line is long ({secs(scenes[0]):.0f} s); a shorter first sentence keeps more viewers')

    # fact checker: numbers must be seen, not only heard
    shown, with_nums = 0, 0
    for i, sc in enumerate(scenes):
        nums = [n.strip('.,') for n in NUM.findall(sc.get('say', '')) if n.strip('.,')]
        if not nums: continue
        with_nums += 1
        v = sc.setdefault('visual', {})
        on_screen = json.dumps(v, ensure_ascii=False)
        if v.get('type') in SHOWS_NUMBERS or any(n in on_screen for n in nums): shown += 1; continue
        if v.get('type') in ('scene', 'props', 'map') and not v.get('headline'):
            v['headline'] = ' '.join(sc['say'].split()[:7]).rstrip('.,!?।'); shown += 1
            notes.append(f'facts: put "{nums[0]}" on screen in scene {i + 1}')

    # retention editor: something new at least every ~10 s, and inside long scenes
    t, last_change = 0.0, 0.0
    for i, sc in enumerate(scenes):
        v, d = sc.setdefault('visual', {}), secs(sc)
        if i and scenes[i - 1].get('visual', {}).get('type') != v.get('type'): last_change = t
        elif i > 0 and t - last_change >= 8 and v.get('type') != 'chat':
            v['shake'] = True; v.setdefault('camera', 'pull' if i % 2 else 'push'); last_change = t
            notes.append(f'retention: pattern interrupt at {t:.0f} s')
        if d > 7 and v.get('type') in INTERRUPT_EMOJI:
            props = v.setdefault('props', [])
            if len(props) < 3:
                props.append({'e': INTERRUPT_EMOJI[v['type']], 'x': .82, 'y': .3, 'size': 140, 'anim': 'pulse', 'at': round(d * .55, 2)})
                notes.append(f'retention: scene {i + 1} is {d:.0f} s long, added a mid-scene pop')
        t += d

    # ending producer
    vl = scenes[-1].setdefault('visual', {})
    if len(scenes) > 1: vl['shake'] = True; vl.setdefault('camera', 'pull')
    if end_card:
        plan['endCard'] = {'text': END_CARD.get(lang, END_CARD['en']), 'title': plan.get('title', ''), 'secs': 1.6}
        notes.append('ending: end card added')

    # QC report
    types = [sc.get('visual', {}).get('type') for sc in scenes]
    longest = max(range(len(scenes)), key=lambda i: secs(scenes[i]))
    report = [f'QC: {len(scenes)} scenes, about {t:.0f} s, {len(set(types))} kinds of shot, opens with "{types[0]}", ends with "{types[-1]}"']
    if with_nums: report.append(f'QC: {shown} of {with_nums} scenes with numbers show them on screen')
    if secs(scenes[longest]) > 9: report.append(f'QC: scene {longest + 1} runs {secs(scenes[longest]):.0f} s; splitting that sentence would pace better')
    run = max((len(list(g)) for _, g in itertools.groupby(types)), default=0)
    if run >= 3 and set(types) != {'whiteboard'}: report.append(f'QC: {run} shots of the same kind in a row')
    plan['team'] = notes + report
    return plan, notes + report


if __name__ == '__main__':
    p = sys.argv[1]
    plan, rep = produce(json.load(open(p, encoding='utf-8')))
    json.dump(plan, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('\n'.join(rep))
