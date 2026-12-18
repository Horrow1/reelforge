#!/usr/bin/env python3
"""ReelForge AI director (optional): story/script + template -> scene plan, written by any OpenAI-compatible model
(DeepSeek, OpenAI, OpenRouter, or a free local model through Ollama). Without a key, director_free.py is used.

    AI_KEY=... python3 planner.py --template stickman-explainer --story "Why do cats purr?"

Standard library only. One plan is roughly 3-6k tokens (with deepseek-chat, a fraction of a cent).
"""
import argparse, difflib, json, os, re, sys, urllib.error, urllib.request

HERE = os.path.dirname(os.path.realpath(__file__))
TEMPLATES = json.load(open(os.path.join(HERE, 'templates.json'), encoding='utf-8'))
ENVS = 'park city room office school kitchen space night beach ocean forest desert mountain snow farm hospital lab stage dark storm court'
POSES = 'stand wave point cheer think shrug panic sad flex sit walk run lie'
FACES = 'happy sad shock scared angry neutral think smirk love cry cool dead'
VOICES = 'af_heart af_bella af_nicole af_sarah af_sky am_adam am_michael am_fenrir am_puck bf_emma bf_isabella bm_george bm_lewis'
MOODS = 'upbeat curious chill dark tense epic romantic news happy mystery'
_DR = os.path.join(HERE, 'director_rules.json')
DIRECTOR_RULES = json.load(open(_DR, encoding='utf-8')) if os.path.exists(_DR) else None
GENRE = {'horror-story': 'horror', 'romance-story': 'romance', 'text-story': 'comedy', 'motivation': 'epic', 'minimal-quote': 'epic'}  # rest: explainer


def director_rules(template):
    if not DIRECTOR_RULES: return ''
    g = DIRECTOR_RULES.get('genres', {}).get(GENRE.get(template, 'explainer'), '')
    r = DIRECTOR_RULES.get('retention', '')
    return '\nDirector rules:\n' + DIRECTOR_RULES.get('general', '') + ('\n' + g if g else '') + ('\n' + r if r else '') + '\n'

VISUALS = {
    'hook': '{"type":"hook","emoji":"🐈","text":"short title, max 7 words","sub":"optional small line","anim":"float|wobble|shake|pulse"}',
    'scene': '{"type":"scene","env":"<env>","headline":"optional short label","actors":[{"x":0.3,"to":0.6 (optional walk target),"run":false,"pose":"<pose>","face":"<face>","face2":"optional face after half the scene","color":"#hex shirt","acc":"optional hat emoji","hold":"optional emoji in hand","say":"optional speech bubble, max 6 words","sayAt":0.3}],"props":[{"e":"emoji","x":0.7,"y":0.55,"size":180,"anim":"bounce|float|spin|pulse|shake|wobble|grow","at":0.5,"fall":false,"tx":"optional target x","ty":"optional target y","label":"optional"}],"shake":false}',
    'props': '{"type":"props","env":"optional <env>","headline":"optional","props":[ same prop objects as scene ]}',
    'kinetic': '{"type":"kinetic","highlight":["one","or two key words from the narration"],"emoji":"optional"}  (shows the narration words themselves, huge)',
    'stat': '{"type":"stat","value":16,"prefix":"","suffix":" hrs","decimals":0,"label":"what the number means","emoji":"😴","ring":0.67}',
    'chart': '{"type":"chart","title":"short","values":[1,3,8,20],"labels":["2019","2020","2021","2022"],"prefix":"$","suffix":"B"}',
    'bars': '{"type":"bars","title":"short","items":[{"label":"A","value":10,"emoji":"🍎"}],"suffix":"","hi":0}',
    'compare': '{"type":"compare","left":{"title":"A","emoji":"🐱","points":["fact","fact"]},"right":{"title":"B","emoji":"🐶","points":["fact","fact"]},"winner":"left|right|none"}',
    'list': '{"type":"list","title":"short","items":[{"e":"✅","t":"short item"}]}  (3-5 items)',
    'reveal': '{"type":"reveal","emoji":"🧶","label":"the answer in 2-5 words","sub":"optional"}',
    'countdown': '{"type":"countdown","n":5,"emoji":"🐊","title":"item name"}',
    'map': '{"type":"map","from":"place","to":"place","fromEmoji":"🏠","toEmoji":"🏝️","vehicle":"✈️|🚗|⛵|🚂","label":"optional"}',
    'timeline': '{"type":"timeline","title":"short","events":[{"year":"1903","label":"short","emoji":"✈️"}]}  (3-5 events)',
    'quote': '{"type":"quote","text":"one calm sentence","author":"optional"}',
    'chat': '{"type":"chat","name":"contact name","avatar":"emoji","cont":false,"messages":[{"from":"them|me","text":"message"}]}  (set "cont":true on later chat scenes to keep earlier messages; put only NEW messages in each scene, 1-2 per scene)',
    'whiteboard': '{"type":"whiteboard","items":[{"k":"text","text":"short","y":0.25,"size":110,"color":"ink|accent|blue"},{"k":"stick","x":0.5,"y":0.68,"pose":"<pose>","face":"<face>","s":0.9},{"k":"emoji","e":"📖","x":0.5,"y":0.45,"size":240},{"k":"arrow","x":0.3,"y":0.4,"x2":0.7,"y2":0.4},{"k":"circle","x":0.5,"y":0.5,"r":0.25,"sy":0.6},{"k":"underline","x":0.5,"y":0.35,"w":0.5},{"k":"box","x":0.5,"y":0.3,"w":0.8,"h":0.1},{"k":"check","x":0.8,"y":0.5},{"k":"cross","x":0.8,"y":0.5}]}  (2-4 items, drawn in order)',
}

SYSTEM = """You are ReelForge's director. You turn a user's story or script into a viral vertical short (9:16, 30-50 s)
rendered by a code animation engine. You output ONE JSON object and nothing else.

Viral rules (play-count scripts):
- Scene 1 is the hook: a curiosity gap or bold claim in under 12 words, spoken in the first 2 seconds.
- One idea per scene, 1-2 short spoken sentences per scene (6-22 words). 8-11 scenes, 100-140 spoken words in total.
- Build: hook -> setup -> turn ("But...") -> escalating details -> the mechanism or twist -> payoff that answers the hook
  -> an ending (twist, callback, emotional resolution, loop or series hook), optionally one genuine opinion question;
  never end with like, subscribe or follow.
- Emotion: give a scene "emotion" when the line is performed with feeling: scared, angry, roar, sad, happy, excited, whisper, giant, tiny, echo or calm (the voice is re-performed to match). Character lines may set "speaker" to a cast name. Write the delivery into the words too: scared = broken words ("M-m-maaf..."), roar = stretched vowels, sad = [sigh] and pauses, happy = [laughter].
- Plain spoken English, numbers written as words in "say" (the voice reads them), no emojis or symbols in "say".
- Facts must be true and conservative; hedge uncertain claims ("scientists think"). Keep the user's story and names.
- Every visual must SHOW what the sentence says. Vary scene types; never 3 of the same type in a row (except chat stories and countdowns).
- Coordinates are fractions of the 1080x1920 frame. Keep important things between y 0.12 and 0.72 (captions sit at y 0.74).

Visual types allowed for this template: {types}
Visual schemas:
{schemas}
Environments: {envs}
Poses: {poses}
Faces: {faces}

{lang_rule}
Output JSON:
{{"title":"...","niche":"...","theme":"{theme}","voice":"one of: {voices}","speed":1.05,"music":"one of: {moods}",
  "banner":"optional top banner text (countdowns)","scenes":[{{"say":"spoken narration","visual":{{...}}}}]}}
"""


def chat(messages, ai, temperature=1.0):
    """one call to any OpenAI-compatible chat API (DeepSeek, OpenAI, OpenRouter, Ollama, LM Studio ...)"""
    base = (ai.get('base_url') or 'https://api.deepseek.com').rstrip('/')
    url = base + ('/chat/completions' if not base.endswith('/chat/completions') else '')
    body = {'model': ai.get('model') or 'deepseek-chat', 'messages': messages, 'temperature': temperature, 'max_tokens': 8000,
            'response_format': {'type': 'json_object'}}
    headers = {'Content-Type': 'application/json'}
    if ai.get('key'): headers['Authorization'] = f"Bearer {ai['key']}"
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=240) as r:
            res = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'AI provider said {e.code}: {e.read().decode(errors="replace")[:300]}') from None
    u = res.get('usage', {})
    print(f"ai: {u.get('prompt_tokens')} in / {u.get('completion_tokens')} out tokens", file=sys.stderr)
    txt = res['choices'][0]['message']['content'].strip()
    return re.sub(r'^```(?:json)?\s*|\s*```$', '', txt)


def validate(plan, tpl, source=None, target=None):
    """target = (min_words, max_words, min_scenes, max_scenes) when the user picked a video length"""
    lo_w, hi_w, lo_s, hi_s = target or (70, 170, 4, 16)
    errs = []
    scenes = plan.get('scenes') or []
    if not scenes: errs.append('no scenes')
    if not source and not lo_s <= len(scenes) <= hi_s: errs.append(f'need {lo_s}-{hi_s} scenes, got {len(scenes)}')
    for i, s in enumerate(scenes):
        v = s.get('visual') or {}
        if not s.get('say'): errs.append(f'scene {i + 1}: missing "say"')
        if v.get('type') not in tpl['types']: errs.append(f'scene {i + 1}: type {v.get("type")!r} not allowed ({", ".join(tpl["types"])})')
        if re.search(r'[\U0001F300-\U0001FAFF]', s.get('say', '')): errs.append(f'scene {i + 1}: no emojis in "say"')
        if tpl.get('_lang') in ('hi', 'ur') and not s.get('speak'): errs.append(f'scene {i + 1}: missing "speak" (native script)')
    if source:   # "keep my words": the narration must be the user's text, in order
        said = ' '.join(s.get('say', '') for s in scenes).split()
        ratio = difflib.SequenceMatcher(None, [w.lower() for w in source.split()], [w.lower() for w in said], autojunk=False).ratio()
        if ratio < .9: errs.append(f'"say" lines must be the user text word for word, in order (only {ratio:.0%} matches)')
    else:
        words = sum(len(s.get('say', '').split()) for s in scenes)
        if not lo_w <= words <= hi_w: errs.append(f'spoken words should be {lo_w}-{hi_w}, got {words}')
    return errs


LANG_RULES = {
    'en': '', 'en-gb': 'Use British spelling.',
    'hi': ('Language: conversational HINDI (Hinglish), mixing in common English words naturally. For EVERY scene give "say" = the line in Roman Hindi '
           '(used for captions, e.g. "Aapki billi rude nahi hai") AND "speak" = the same line in Devanagari for the voice '
           '(English words may stay in Latin letters). Set "lang":"hi".'),
    'ur': ('Language: conversational URDU, mixing in common English words naturally. For EVERY scene give "say" = the line in Roman Urdu '
           '(captions, e.g. "Aap ki billi badtameez nahi hai") AND "speak" = the same line in Urdu (Nastaliq/Arabic) script for the voice '
           '(English words may stay in Latin letters). Set "lang":"ur".'),
}
KEEP_WORDS = """
KEEP THE USER'S WORDS: the user's text below is the exact narration (it may be recorded already). Split it into scenes in order and copy it
word for word into "say" (1-2 sentences per scene, as many scenes as needed). Do not add, drop, translate or reorder words; ignore the
viral-rules limits on word counts and scene counts. Your job is only to choose the best visual for each scene."""


def lang_rule(lang, keep_words):
    LANGS = json.load(open(os.path.join(HERE, 'languages.json'), encoding='utf-8'))
    if keep_words:
        if lang in ('hi', 'ur'):
            return ('For EVERY scene also give "speak" = the same line written in ' + ('Devanagari' if lang == 'hi' else 'Urdu (Nastaliq) script') +
                    ' so the voice can read it (if the text is already in that script, copy it).')
        return ''
    if lang in LANG_RULES: return LANG_RULES[lang]
    name = LANGS.get(lang, {}).get('name', lang)
    return f'Language: write every "say" line in natural, spoken {name}. Keep the JSON keys in English. Set "lang":"{lang}".'


def length_rule(secs):
    """video length -> (prompt text, validation target). ~2.5 spoken words per second"""
    if not secs: return '', None
    w = int(secs * 2.5); sc = max(4, min(80, round(secs / 5)))
    return (f'\nLENGTH (overrides the counts above): the video should run about {secs // 60} min {secs % 60} s, so write about {w} spoken words '
            f'over about {sc} scenes (1-2 sentences each). Longer videos need chapters: keep re-hooking every 30-60 seconds.\n',
            (int(w * .7), int(w * 1.3), max(4, int(sc * .6)), int(sc * 1.6) + 2))


def plan_story(template, story, lang='en', ai=None, keep_words=True, target_secs=None):
    """-> plan dict. Raises RuntimeError when the AI cannot produce a valid plan (the caller falls back to the free director)."""
    import director_free
    ai = ai or {}
    tpl = TEMPLATES[template]
    title, text = director_free.clean_script(story) if keep_words else (None, story)
    sys_prompt = SYSTEM.format(lang_rule=lang_rule(lang, keep_words), types=', '.join(tpl['types']), schemas='\n'.join(f'- {t}: {VISUALS[t]}' for t in tpl['types']),
                               envs=ENVS, poses=POSES, faces=FACES, theme=tpl['theme'], voices=VOICES, moods=MOODS) + director_rules(template) + (KEEP_WORDS if keep_words else length_rule(target_secs)[0])
    msgs = [{'role': 'system', 'content': sys_prompt},
            {'role': 'user', 'content': f'Template: {tpl["name"]} ({tpl["about"]})\n\nStory / script / topic:\n{text}'}]
    errs = []
    tplx = dict(tpl, _lang=lang)
    for _ in range(3):
        raw = chat(msgs, ai)
        try:
            plan = json.loads(raw)
        except json.JSONDecodeError as e:
            msgs += [{'role': 'assistant', 'content': raw}, {'role': 'user', 'content': f'Invalid JSON ({e}). Return the corrected JSON only.'}]
            continue
        errs = validate(plan, tplx, text if keep_words else None, None if keep_words else length_rule(target_secs)[1])
        if not errs:
            plan['theme'] = tpl['theme']; plan.setdefault('music', tpl['music'])
            plan['template'] = template; plan['lang'] = lang; plan['director'] = 'ai'
            if title: plan['title'] = title
            return plan
        msgs += [{'role': 'assistant', 'content': raw}, {'role': 'user', 'content': 'Fix these problems and return the full JSON:\n- ' + '\n- '.join(errs)}]
    raise RuntimeError('The AI did not return a valid plan after 3 tries: ' + '; '.join(errs)[:400])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--template', required=True, choices=sorted(TEMPLATES))
    ap.add_argument('--lang', default='en'); ap.add_argument('--rewrite', action='store_true', help='let the AI rewrite the story into a viral short')
    ap.add_argument('--story'); ap.add_argument('--story-file'); ap.add_argument('--out')
    a = ap.parse_args()
    story = a.story or (open(a.story_file, encoding='utf-8').read() if a.story_file else None)
    if not story: sys.exit('give --story or --story-file')
    ai = {'base_url': os.environ.get('AI_BASE_URL'), 'model': os.environ.get('AI_MODEL'), 'key': os.environ.get('AI_KEY') or os.environ.get('DEEPSEEK_API_KEY')}
    plan = plan_story(a.template, story, a.lang, ai, keep_words=not a.rewrite)
    out = json.dumps(plan, indent=1, ensure_ascii=False)
    if a.out: open(a.out, 'w', encoding='utf-8').write(out)
    else: print(out)


if __name__ == '__main__':
    main()
