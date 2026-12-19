#!/usr/bin/env python3
"""ReelForge free director: story / script -> scene plan with NO AI key and no internet.

It keeps the user's words exactly (they become the narration and captions), cleans ChatGPT-style scripts
(labels, stage directions, markdown), splits the text into scenes and picks visuals from keywords:
places, objects, feelings, numbers, names, dialogue and lists. An AI director (planner.py) can do better
staging when the user adds a key, but this one always works.

    python3 director_free.py --template stickman-explainer --lang en --story-file story.txt
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.realpath(__file__))
TEMPLATES = json.load(open(os.path.join(HERE, 'templates.json'), encoding='utf-8'))

# ------------------------------------------------------------------ keyword tables
EMOJI = {
    # animals
    'cat': '🐈', 'cats': '🐈', 'kitten': '🐱', 'dog': '🐕', 'dogs': '🐕', 'puppy': '🐶', 'lion': '🦁', 'tiger': '🐯', 'bear': '🐻',
    'monkey': '🐒', 'gorilla': '🦍', 'elephant': '🐘', 'horse': '🐎', 'cow': '🐄', 'pig': '🐖', 'sheep': '🐑', 'goat': '🐐',
    'chicken': '🐔', 'bird': '🐦', 'birds': '🐦', 'eagle': '🦅', 'owl': '🦉', 'parrot': '🦜', 'fish': '🐟', 'shark': '🦈',
    'whale': '🐋', 'dolphin': '🐬', 'octopus': '🐙', 'snake': '🐍', 'frog': '🐸', 'turtle': '🐢', 'crocodile': '🐊',
    'dinosaur': '🦖', 'rabbit': '🐇', 'mouse': '🐭', 'rat': '🐀', 'fox': '🦊', 'wolf': '🐺', 'bee': '🐝', 'ant': '🐜',
    'spider': '🕷️', 'butterfly': '🦋', 'dragon': '🐉', 'unicorn': '🦄', 'penguin': '🐧', 'camel': '🐫', 'deer': '🦌',
    # people & roles
    'baby': '👶', 'king': '🤴', 'queen': '👸', 'prince': '🤴', 'princess': '👸', 'doctor': '🧑‍⚕️', 'teacher': '🧑‍🏫',
    'police': '👮', 'cop': '👮', 'soldier': '💂', 'farmer': '🧑‍🌾', 'chef': '🧑‍🍳', 'scientist': '🧑‍🔬', 'astronaut': '🧑‍🚀',
    'pilot': '🧑‍✈️', 'ghost': '👻', 'alien': '👽', 'robot': '🤖', 'zombie': '🧟', 'vampire': '🧛', 'witch': '🧙', 'wizard': '🧙',
    'ninja': '🥷', 'pirate': '🏴‍☠️', 'family': '👨‍👩‍👧', 'friends': '🧑‍🤝‍🧑', 'couple': '💑', 'wedding': '💒', 'student': '🧑‍🎓',
    # things
    'money': '💰', 'cash': '💵', 'dollar': '💵', 'dollars': '💵', 'rupees': '💵', 'coin': '🪙', 'gold': '🥇', 'diamond': '💎',
    'bank': '🏦', 'phone': '📱', 'message': '💬', 'messages': '💬', 'email': '📧', 'letter': '✉️', 'computer': '💻',
    'laptop': '💻', 'internet': '🌐', 'camera': '📷', 'photo': '📸', 'video': '🎥', 'tv': '📺', 'book': '📖', 'books': '📚',
    'pen': '🖊️', 'paper': '📄', 'clock': '⏰', 'key': '🔑', 'door': '🚪', 'lock': '🔒', 'gift': '🎁', 'box': '📦',
    'bomb': '💣', 'gun': '🔫', 'knife': '🔪', 'sword': '⚔️', 'shield': '🛡️', 'crown': '👑', 'ring': '💍', 'map': '🗺️',
    'treasure': '💰', 'bag': '👜', 'glasses': '👓', 'hat': '🎩', 'shoe': '👟', 'shoes': '👟', 'shirt': '👕', 'umbrella': '☂️',
    'candle': '🕯️', 'light': '💡', 'idea': '💡', 'fire': '🔥', 'water': '💧', 'ice': '🧊', 'rock': '🪨', 'stone': '🪨',
    'medicine': '💊', 'pill': '💊', 'vaccine': '💉', 'magnet': '🧲', 'battery': '🔋', 'trophy': '🏆', 'medal': '🏅',
    'ball': '⚽', 'football': '⚽', 'soccer': '⚽', 'basketball': '🏀', 'cricket': '🏏', 'tennis': '🎾', 'game': '🎮',
    'music': '🎵', 'song': '🎶', 'guitar': '🎸', 'piano': '🎹', 'microphone': '🎤', 'ticket': '🎟️', 'balloon': '🎈',
    'heart': '❤️', 'love': '❤️', 'kiss': '💋', 'brain': '🧠', 'eye': '👁️', 'eyes': '👀', 'tooth': '🦷', 'bone': '🦴',
    'skull': '💀', 'blood': '🩸', 'dna': '🧬', 'virus': '🦠', 'germs': '🦠', 'atom': '⚛️', 'magnet': '🧲', 'telescope': '🔭',
    'microscope': '🔬', 'flag': '🚩', 'warning': '⚠️', 'danger': '⚠️', 'question': '❓', 'secret': '🤫', 'chart': '📈',
    'graph': '📈', 'growth': '📈', 'crash': '📉', 'news': '📰', 'law': '⚖️', 'court': '⚖️', 'prison': '⛓️', 'jail': '⛓️',
    # food
    'food': '🍔', 'pizza': '🍕', 'burger': '🍔', 'bread': '🍞', 'cake': '🎂', 'cookie': '🍪', 'chocolate': '🍫', 'apple': '🍎',
    'banana': '🍌', 'mango': '🥭', 'coffee': '☕', 'tea': '🍵', 'milk': '🥛', 'egg': '🥚', 'eggs': '🥚', 'rice': '🍚',
    'noodles': '🍜', 'ice cream': '🍦', 'candy': '🍬', 'sugar': '🍬', 'salt': '🧂', 'honey': '🍯', 'cheese': '🧀', 'meat': '🥩',
    # nature & places
    'sun': '☀️', 'moon': '🌙', 'star': '⭐', 'stars': '✨', 'planet': '🪐', 'earth': '🌍', 'world': '🌍', 'space': '🚀',
    'rocket': '🚀', 'galaxy': '🌌', 'comet': '☄️', 'cloud': '☁️', 'rain': '🌧️', 'storm': '⛈️', 'thunder': '⚡', 'lightning': '⚡',
    'snow': '❄️', 'wind': '💨', 'rainbow': '🌈', 'volcano': '🌋', 'mountain': '⛰️', 'tree': '🌳', 'trees': '🌳', 'forest': '🌲',
    'flower': '🌸', 'flowers': '💐', 'rose': '🌹', 'leaf': '🍃', 'ocean': '🌊', 'sea': '🌊', 'wave': '🌊', 'island': '🏝️',
    'beach': '🏖️', 'desert': '🏜️', 'house': '🏠', 'home': '🏠', 'school': '🏫', 'hospital': '🏥', 'castle': '🏰', 'city': '🏙️',
    'church': '⛪', 'mosque': '🕌', 'temple': '🛕', 'factory': '🏭', 'office': '🏢', 'shop': '🏪', 'store': '🏪', 'tent': '⛺',
    'bridge': '🌉', 'road': '🛣️', 'car': '🚗', 'bus': '🚌', 'train': '🚂', 'plane': '✈️', 'airplane': '✈️', 'ship': '🚢',
    'boat': '⛵', 'bike': '🚲', 'bicycle': '🚲', 'truck': '🚚', 'taxi': '🚕', 'helicopter': '🚁', 'ambulance': '🚑',
    # feelings & ideas
    'happy': '😄', 'sad': '😢', 'cry': '😭', 'angry': '😠', 'scared': '😱', 'fear': '😨', 'afraid': '😨', 'shock': '😲',
    'surprise': '😮', 'laugh': '😂', 'funny': '😂', 'sleep': '😴', 'tired': '😴', 'sick': '🤒', 'dead': '💀', 'death': '💀',
    'win': '🏆', 'won': '🏆', 'lose': '💔', 'lost': '🧭', 'success': '🏆', 'fail': '❌', 'failed': '❌', 'mistake': '❌',
    'wrong': '❌', 'false': '❌', 'think': '🤔', 'why': '🤔', 'how': '🤔',
    'goal': '🎯', 'dream': '💭', 'plan': '📝', 'work': '💼', 'job': '💼', 'business': '💼', 'study': '📚', 'learn': '📚',
    'party': '🎉', 'birthday': '🎂', 'holiday': '🎄', 'christmas': '🎄', 'eid': '🌙', 'diwali': '🪔', 'magic': '🪄',
    'mystery': '🕵️', 'detective': '🕵️', 'clue': '🔍', 'search': '🔍', 'found': '🔍', 'hidden': '🫥', 'invisible': '🫥',
    'strong': '💪', 'power': '⚡', 'energy': '⚡', 'fast': '⚡', 'speed': '💨', 'slow': '🐢', 'big': '🐘', 'small': '🐜',
    'hot': '🔥', 'cold': '🥶', 'night': '🌙', 'morning': '🌅', 'sunset': '🌇', 'fight': '🥊', 'war': '⚔️', 'peace': '🕊️',
    # Hindi / Urdu (Devanagari and Roman)
    'बिल्ली': '🐈', 'कुत्ता': '🐕', 'शेर': '🦁', 'हाथी': '🐘', 'बंदर': '🐒', 'चिड़िया': '🐦', 'मछली': '🐟', 'सांप': '🐍', 'घोड़ा': '🐎',
    'गाय': '🐄', 'पैसा': '💰', 'पैसे': '💰', 'रुपये': '💵', 'फोन': '📱', 'किताब': '📖', 'घर': '🏠', 'स्कूल': '🏫', 'जंगल': '🌲',
    'पेड़': '🌳', 'समुद्र': '🌊', 'पानी': '💧', 'आग': '🔥', 'सूरज': '☀️', 'चाँद': '🌙', 'चांद': '🌙', 'तारे': '✨', 'रात': '🌙',
    'बारिश': '🌧️', 'प्यार': '❤️', 'दिल': '❤️', 'डर': '😨', 'भूत': '👻', 'राजा': '🤴', 'रानी': '👸', 'खाना': '🍛', 'चाय': '🍵',
    'गाड़ी': '🚗', 'ट्रेन': '🚂', 'हवाई': '✈️', 'दोस्त': '🧑‍🤝‍🧑', 'माँ': '👩', 'मां': '👩', 'पापा': '👨', 'बच्चा': '👶', 'डॉक्टर': '🧑‍⚕️',
    'सोना': '🥇', 'दिमाग': '🧠', 'सपना': '💭', 'खुश': '😄', 'दुखी': '😢', 'गुस्सा': '😠', 'जीत': '🏆', 'राज़': '🤫', 'रहस्य': '🕵️',
    'بلی': '🐈', 'کتا': '🐕', 'شیر': '🦁', 'پیسے': '💰', 'گھر': '🏠', 'پانی': '💧', 'آگ': '🔥', 'رات': '🌙', 'چاند': '🌙',
    'محبت': '❤️', 'دل': '❤️', 'ڈر': '😨', 'بادشاہ': '🤴', 'کتاب': '📖', 'فون': '📱', 'دوست': '🧑‍🤝‍🧑', 'ماں': '👩', 'سکول': '🏫',
    'billi': '🐈', 'kutta': '🐕', 'paisa': '💰', 'paise': '💰', 'ghar': '🏠', 'pyaar': '❤️', 'pyar': '❤️', 'dil': '❤️', 'raat': '🌙',
    'bhoot': '👻', 'dost': '🧑‍🤝‍🧑', 'khana': '🍛', 'chai': '🍵', 'paani': '💧', 'jungle': '🌲', 'raja': '🤴', 'rani': '👸',
    # Spanish / French / Italian / Portuguese (a few common ones)
    'gato': '🐈', 'perro': '🐕', 'dinero': '💰', 'casa': '🏠', 'amor': '❤️', 'noche': '🌙', 'agua': '💧', 'fuego': '🔥',
    'chat': '🐈', 'chien': '🐕', 'argent': '💰', 'maison': '🏠', 'nuit': '🌙', 'eau': '💧', 'feu': '🔥',
    'gatto': '🐈', 'cane': '🐕', 'soldi': '💰', 'notte': '🌙', 'acqua': '💧', 'fuoco': '🔥', 'cachorro': '🐕', 'dinheiro': '💰',
}
ENVS = {
    'forest': 'forest jungle woods tree trees जंगल جنگل bosque forêt foresta floresta', 'ocean': 'ocean sea ship boat underwater waves समुद्र سمندر mar mer mare',
    'beach': 'beach sand shore island', 'city': 'city street traffic downtown building buildings town शहर شہر ciudad ville città cidade',
    'school': 'school class classroom teacher student students exam homework स्कूल سکول escuela école scuola escola',
    'space': 'space planet planets star stars moon rocket astronaut galaxy orbit universe mars nasa अंतरिक्ष',
    'night': 'night dark midnight darkness sleep bed रात رات noche nuit notte noite', 'kitchen': 'kitchen cook cooking food recipe eat ate dinner breakfast lunch रसोई',
    'office': 'office boss job work meeting company business manager', 'hospital': 'hospital doctor nurse patient sick medicine अस्पताल ہسپتال',
    'lab': 'lab laboratory scientist scientists experiment research study researchers', 'desert': 'desert sand camel dunes', 'mountain': 'mountain mountains climb hill hills cliff',
    'snow': 'snow winter ice cold freezing', 'farm': 'farm farmer cow cows field crops village गांव गाँव گاؤں pueblo village', 'storm': 'storm thunder lightning rain hurricane tornado बारिश',
    'court': 'court judge lawyer trial law', 'stage': 'stage show concert audience theater theatre', 'park': 'park garden playground outside',
    'room': 'room home house bedroom apartment घर گھر casa maison', 'dark': 'ghost haunted scary creepy shadow horror भूत بھوت',
}
ENV_OF = {w: env for env, words in ENVS.items() for w in words.split()}
FEEL = [  # (words, face, pose)
    ('happy glad smile smiled laugh laughed joy excited love loved loves yay great amazing wonderful won win winner celebrate खुश प्यार خوش feliz heureux felice', 'happy', 'cheer'),
    ('sad cry cried tears lonely lost miss missed sorry hurt broke broken died death dead दुखी रोया اداس triste', 'sad', 'sad'),
    ('scared afraid fear terrified scream screamed ghost horror creepy panic run ran escape डर डरे डरी ڈر miedo peur paura', 'scared', 'panic'),
    ('angry mad furious hate shouted yelled fight attack गुस्सा غصہ', 'angry', 'point'),
    ('suddenly shocked shock surprised surprising unbelievable incredible secret never actually but wait अचानक اچانک', 'shock', 'shrug'),
    ('think thought wonder why how question idea maybe perhaps imagine curious focus focused count counting study सोचा क्यों کیوں', 'think', 'think'),
    ('strong power proud brave hero champion strongest बहादुर बहादुरी بہادر', 'cool', 'flex'),
]
FEEL_OF = {}
for words, face, pose in FEEL:
    for w in words.split(): FEEL_OF.setdefault(w, (face, pose))
MOVE = set('walk walked walking went go goes going came come run ran running chase chased chasing ride rode drove travel travelled traveled moved jumped'.split())
STOP = set('''a an the and or but so of to in on at by for with from as is are was were be been being it its this that these those i you he she we they
me him her us them my your his our their what which who whom whose when where why how not no yes do does did done have has had will would can could
should may might must shall just very really also then than there here into out up down over under again once only own same too more most some any
each every all both few other such about after before because while if until although though one two three ever even like get got make made said says
yeah oh okay ok hai ki ka ke ko se mein main aur nahi bhi tha thi the ye wo है की का के को से में और नहीं भी था थी थे ये वो है۔ کی کا کے کو سے میں اور نہیں'''.split())
SHIRTS = ['#ff5a36', '#3fa7ff', '#2fbf71', '#ffb020', '#a35cff', '#ff4d8d']
ACC = ['', '🧢', '🎀', '🎩', '👓']
LABEL = re.compile(r'^\s*(?:\*\*|__)?\s*(?:hook|intro|introduction|body|ending|outro|conclusion|cta|call to action|narrator|narration|voice ?over|vo|v\.o\.|'
                   r'scene \d+|part \d+|step \d+|script|story|caption|line \d+)\s*(?:\(.*?\))?\s*[:\-–—]\s*(?:\*\*|__)?\s*', re.I)
DROP_LINE = re.compile(r'^\s*(?:\*\*|__)?\s*(?:visuals?|on[- ]?screen(?: text)?|text on screen|b-?roll|camera|shot|sfx|sound|music|bgm|transition|'
                       r'thumbnail|hashtags?|tags|description|caption ideas?|duration|length|format|tone|style|title ideas?)\s*(?:\(.*?\))?\s*[:\-–—]', re.I)
DIRECTION = re.compile(r'[\[(][^\])]*(?:visual|scene|music|sfx|sound|cut to|zoom|b-?roll|camera|shot|on[- ]?screen|pause|beat|transition|fade|'
                       r'background|close[- ]?up|text:)[^\])]*[\])]', re.I)
EMOJI_RE = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]')
SENT_END = re.compile(r'(?<=[.!?।؟۔。！？]["”’)\]])\s+|(?<=[.!?।؟۔。！？])\s+|\n+')   # ۔ is the Urdu full stop


# ------------------------------------------------------------------ text helpers
def clean_script(text):
    """ChatGPT-style script -> (title or None, narration text). Labels and stage directions are removed."""
    title, lines = None, []
    for raw in str(text).replace('\r', '').split('\n'):
        ln = raw.strip()
        if not ln: lines.append(''); continue
        m = re.match(r'^\s*(?:\*\*|__|#+)?\s*title\s*[:\-–—]\s*(.+)$', ln, re.I)
        if m: title = title or re.sub(r'[*_#"“”]', '', m.group(1)).strip(); continue
        if DROP_LINE.match(ln) or re.match(r'^\s*#\w', ln) or re.match(r'^[-=_*]{3,}$', ln): continue
        ln = re.sub(r'^\s*\(?\d{1,2}:\d{2}\s*(?:[-–—]\s*\d{1,2}:\d{2})?\)?\s*[:\-–—]?\s*', '', ln)   # timestamps
        ln = DIRECTION.sub(' ', ln)
        while LABEL.match(ln): ln = LABEL.sub('', ln, count=1)
        ln = re.sub(r'^#+\s*', '', ln)
        ln = re.sub(r'\*\*|__|`', '', ln).strip()
        ln = re.sub(r'^[>*•\-–]\s+', '', ln)
        ln = EMOJI_RE.sub('', ln).strip()
        if re.fullmatch(r'[\W_]*', ln): continue
        lines.append(ln)
    # a short first line without an ending stop is a title
    body = [l for l in lines]
    while body and not body[0]: body.pop(0)
    if not title and len(body) > 2 and len(body[0].split()) <= 9 and not re.search(r'[.!?।؟۔。,:]$', body[0]):
        title = body.pop(0).strip('"“” ')
    return title, '\n'.join(body).strip()


def sentences(text):
    out = []
    for para in re.split(r'\n\s*\n', text):
        para = re.sub(r'\s*\n\s*', '\n', para.strip())
        for s in SENT_END.split(para):
            s = s.strip()
            if s: out.append(s)
    return out


WORD = re.compile(r"[^\s.,!?;:।؟،\"“”()\[\]{}…—–\-/]+")   # any script: Python's \w would cut Hindi words at the vowel marks


def toks(s):
    return [w.strip("'’") for w in WORD.findall(s) if w.strip("'’")]


def words_of(s):
    return [w.lower() for w in toks(s)]


def scene_texts(text, max_words=26):
    """sentences -> scene lines: long sentences split at commas, tiny ones merged with the next"""
    pieces = []
    for s in sentences(text):
        ws = s.split()
        if len(ws) > max_words:
            parts, cur = [], []
            for chunk in re.split(r'(?<=[,;:،])\s+', s):
                if cur and len(' '.join(cur + [chunk]).split()) > max_words: parts.append(' '.join(cur)); cur = []
                cur.append(chunk)
            if cur: parts.append(' '.join(cur))
            final = []
            for p in parts:   # still too long (no commas): cut every max_words words
                pw = p.split()
                final += [' '.join(pw[i:i + max_words]) for i in range(0, len(pw), max_words)]
            pieces += final
        else:
            pieces.append(s)
    out = []
    for p in pieces:
        if out and (len(out[-1].split()) < 4 or len(p.split()) < 4) and len((out[-1] + ' ' + p).split()) <= max_words + 4:
            out[-1] = out[-1] + ' ' + p
        else:
            out.append(p)
    return out


LOW_EMOJI = set('found search think why how win won lost fail failed wrong false idea light work plan dream study learn fast big small hot cold power strong'.split())


def emojis_in(s, limit=3):
    found, low = [], s.lower()
    for phrase in ('ice cream',):
        if phrase in low: found.append(EMOJI[phrase])
    for w in sorted(words_of(s), key=lambda w: w in LOW_EMOJI):   # things and places first, verbs and ideas last
        e = EMOJI.get(w) or (EMOJI.get(w[:-1]) if w.endswith('s') else None)
        if e and e not in found: found.append(e)
        if len(found) >= limit: break
    return found


def env_in(s):
    for w in words_of(s):
        if w in ENV_OF: return ENV_OF[w]
    return None


def feel_in(s):
    for w in words_of(s):
        if w in FEEL_OF: return FEEL_OF[w]
    end = s.rstrip(' "”’\')')
    if end.endswith('?'): return ('think', 'think')
    if end.endswith('!'): return ('shock', 'cheer')
    return None


def key_words(s, n=2):
    """the words worth showing big: words we have a picture for first, then the longest"""
    ws = [w for w in toks(s) if w.lower() not in STOP and not w.isdigit()]
    ws = list(dict.fromkeys(ws))
    return sorted(ws, key=lambda w: (w.lower() not in EMOJI, -len(w)))[:n]


def tidy_end(ws):
    """a cut phrase must not end on a dangling word ('in her', 'the', 'a') or on a possessive (grandmother's)"""
    ws = list(ws)
    while len(ws) > 2 and (ws[-1].lower().strip(',;:') in STOP or re.search(r"['’]s$", ws[-1])):
        ws.pop()
    return ws


def short(s, n=6):
    ws = re.sub(r'["“”]', '', s).split()
    if len(ws) <= n: return ' '.join(ws).rstrip(',;:—–-')
    return ' '.join(tidy_end(ws[:n])).rstrip(',;:—–-').rstrip('.!?।۔')


def clause(s, n=6):
    """the most quotable clause of a sentence: the last comma/colon part if it is short, else the first n words"""
    parts = [p.strip(' "“”') for p in re.split(r'[,:;،]\s+', s) if len(p.split()) >= 2]
    for p in reversed(parts):
        if 2 <= len(p.split()) <= n: return re.sub(r'^(?:and|but|or|so|then|y|et|e|aur|और|لیکن|اور)\s+', '', p, flags=re.I).rstrip('.!।')
    if len(s.split()) <= n + 2: return re.sub(r'["“”]', '', s).rstrip('.!।')   # a short sentence reads better whole
    return short(s, n)


def phrase(s, n=5):
    """a short label for a scene: the key words in their original order"""
    keys = set(w.lower() for w in key_words(s, n))
    ws = [w for w in toks(s) if w.lower() in keys]
    return ' '.join(ws[:n]) or short(s, n)


NUM = re.compile(r'(\$|₹|€|£|rs\.?\s?)?(\d[\d,]*(?:\.\d+)?)\s*(%|percent|million|billion|thousand|lakh|crore|years?|hours?|days?|km|kg|miles?|people|times)?', re.I)


def numbers_in(s):
    out = []
    for m in NUM.finditer(s):
        raw = m.group(2).replace(',', '')
        try: v = float(raw)
        except ValueError: continue
        unit = (m.group(3) or '').lower()
        if not m.group(1) and not unit and 1000 <= v <= 2100 and '.' not in raw: unit = 'year'
        out.append({'v': v, 'pre': (m.group(1) or '').strip().replace('rs', '₹').replace('Rs', '₹'), 'unit': unit, 'at': m.start(), 'end': m.end()})
    return out


def quotes_in(s):
    return [q.strip() for q in re.findall(r'["“]([^"”]{2,120})["”]', s)]


def names_in(text):
    """recurring capitalised names (Latin script) -> main characters"""
    counts = {}
    for s in sentences(text):
        toks = re.findall(r"[A-Za-z][\w'’]*", s)
        for i, t in enumerate(toks):
            if i == 0 or not t[0].isupper() or t.lower() in STOP or len(t) < 3 or t.isupper(): continue
            counts[t] = counts.get(t, 0) + 1
    return [n for n, c in sorted(counts.items(), key=lambda kv: -kv[1]) if c >= 2][:4]


# ------------------------------------------------------------------ visuals
class Director:
    def __init__(self, template, lang, text):
        self.tpl = TEMPLATES[template]; self.types = self.tpl['types']; self.template = template; self.lang = lang
        self.cast = names_in(text); self.env = None; self.chat_started = False; self.last_types = []
        self.fallback_emoji = {'horror-story': '👻', 'romance-story': '💞', 'money': '💰', 'science-space': '🪐', 'kids-science': '🧪',
                               'documentary': '📜', 'news-facts': '📰', 'data-story': '📊', 'motivation': '🔥', 'top5-countdown': '🏆',
                               'text-story': '📱', 'spooky-cartoon': '👻', 'facts-figures': '📊', 'did-you-know': '🤯',
                               'history-cartoon': '📜', 'comic-book': '💥', 'cartoon-explainer': '💡', 'clay-3d': '✨'}.get(template, '✨')

    def actor(self, name, i, s, x):
        face, pose = feel_in(s) or ('neutral', 'stand')
        a = {'x': x, 'pose': pose, 'face': face, 'color': SHIRTS[i % len(SHIRTS)], 'name': name}   # the cartoon rig picks hair and skin from the name
        if ACC[i % len(ACC)]: a['acc'] = ACC[i % len(ACC)]
        return a

    def v_hook(self, s, k):
        es = emojis_in(s, 1)
        return {'type': 'hook', 'emoji': es[0] if es else self.fallback_emoji, 'text': re.sub(r'["“”]', '', clause(s, 9)).strip(), 'anim': 'float'}

    def v_scene(self, s, k):
        env = env_in(s) or self.env or {'horror-story': 'dark', 'science-space': 'space', 'romance-story': 'park', 'documentary': 'city', 'spooky-cartoon': 'night', 'history-cartoon': 'city'}.get(self.template, 'park')
        self.env = env
        who = [n for n in self.cast if re.search(r'\b' + re.escape(n) + r'\b', s)] or (self.cast[:1] if self.cast else ['narrator'])
        if self.template == 'romance-story' and len(who) < 2: who = (self.cast + ['narrator', 'partner'])[:2]
        who = who[:3]; xs = {1: [.5], 2: [.32, .68], 3: [.2, .5, .8]}[len(who)]
        actors = [self.actor(n, (self.cast.index(n) if n in self.cast else 0), s, x) for n, x in zip(who, xs)]
        if self.template == 'romance-story' and len(actors) == 2:
            for a in actors: a['face'] = a['face'] if a['face'] != 'neutral' else 'love'
            actors[1]['color'] = '#ff7eb6'
        ws = set(words_of(s))
        if ws & MOVE and actors:
            actors[0]['to'] = min(.85, actors[0]['x'] + .3); actors[0]['x'] = max(.15, actors[0]['x'] - .15)
            actors[0]['run'] = bool(ws & {'run', 'ran', 'running', 'chase', 'chased', 'escape'})
            actors[0]['pose'] = 'run' if actors[0]['run'] else 'walk'
        q = quotes_in(s)
        if q and actors: actors[0]['say'] = short(q[0], 6); actors[0]['sayAt'] = .25
        es = emojis_in(s, 2)
        if es and actors and len(actors) == 1: actors[0]['hold'] = es[0]
        props = [{'e': e, 'x': [.78, .22][j], 'y': .3 + j * .08, 'size': 170, 'anim': ['float', 'bounce'][j], 'at': .3 + j * .2} for j, e in enumerate(es[1:] if len(actors) == 1 else es)]
        if len(actors) >= 2: props = props[:1]
        v = {'type': 'scene', 'env': env, 'actors': actors, 'props': props}
        if k == 0 or len(s.split()) > 14: v['headline'] = clause(s, 5)
        return v

    def v_props(self, s, k):
        es = emojis_in(s, 3) or [self.fallback_emoji]
        pos = {1: [(.5, .42)], 2: [(.32, .42), (.68, .42)], 3: [(.25, .38), (.75, .38), (.5, .55)]}[len(es)]
        v = {'type': 'props', 'headline': clause(s, 5),
             'props': [{'e': e, 'x': x, 'y': y, 'size': 260 if len(es) == 1 else 210, 'anim': ['bounce', 'float', 'wobble'][j], 'at': .15 + j * .25}
                       for j, (e, (x, y)) in enumerate(zip(es, pos))]}
        env = env_in(s)
        if env: v['env'] = env
        return v

    def v_kinetic(self, s, k):
        es = emojis_in(s, 1); v = {'type': 'kinetic', 'highlight': key_words(s, 2)}
        if es: v['emoji'] = es[0]
        return v

    def v_stat(self, s, k, num):
        es = emojis_in(s, 1)
        suffix = {'%': '%', 'percent': '%', 'million': 'M', 'billion': 'B', 'thousand': 'K', 'lakh': ' lakh', 'crore': ' crore'}.get(num['unit'], ' ' + num['unit'] if num['unit'] and num['unit'] != 'year' else '')
        v = {'type': 'stat', 'value': num['v'], 'prefix': num['pre'], 'suffix': suffix, 'decimals': 1 if num['v'] % 1 else 0,
             'label': short(re.sub(r'\s+', ' ', re.sub(r'(?i)\b(?:about|around|nearly|almost|over|roughly|only|just|exactly)\s+(?=[$₹€£\d])', '', s)
                                                  .replace(s[num['at']:num['end']], ' ')).strip(' ,.').lstrip(), 6), 'emoji': es[0] if es else self.fallback_emoji}
        v['label'] = re.sub(r'(?i)^(?:that|it|this|there)\s+(?:is|are|was|were|has|had)\s+', '', v['label']).strip() or v['label']
        if suffix == '%' and 0 < num['v'] <= 100: v['ring'] = num['v'] / 100
        if num['unit'] == 'year': v.update(suffix='', decimals=0, value=int(num['v']), count=False)
        return v

    def v_reveal(self, s, k):
        es = emojis_in(s, 1)
        return {'type': 'reveal', 'emoji': es[0] if es else self.fallback_emoji, 'label': clause(s, 6)}

    def v_quote(self, s, k):
        q = quotes_in(s)
        return {'type': 'quote', 'text': q[0] if q else s}

    def v_list(self, s, k, parts):
        return {'type': 'list', 'title': short(parts[0], 5) if len(parts) > 3 else phrase(s, 3),
                'items': [{'e': (emojis_in(p, 1) or ['✅'])[0], 't': short(re.sub(r'^(and|or|y|et|e|aur|और)\s+', '', p.strip(), flags=re.I), 5)} for p in (parts[1:] if len(parts) > 3 else parts)[:5]]}

    def v_compare(self, s, k, left, right):
        def side(t):
            es = emojis_in(t, 1); ws = [w for w in toks(t) if w.lower() not in STOP and not w[0].isdigit()][:3]
            return {'title': ' '.join(ws) or phrase(t, 2), 'emoji': es[0] if es else '🔹', 'points': [t.strip(' ,.;') if len(t.split()) <= 12 else short(t, 9)]}
        return {'type': 'compare', 'left': side(left), 'right': side(right), 'winner': 'none'}

    def v_countdown(self, s, k, n, title=None):
        es = emojis_in((title or '') + ' ' + s, 1)
        return {'type': 'countdown', 'n': n, 'emoji': es[0] if es else self.fallback_emoji, 'title': short(title, 5) if title else clause(s, 5)}

    def v_chat(self, s, k, who='them'):
        q = quotes_in(s) or [s]
        name = self.cast[1] if len(self.cast) > 1 else (self.cast[0] if self.cast else 'Unknown')
        v = {'type': 'chat', 'name': name, 'avatar': (emojis_in(name, 1) or ['👤'])[0], 'cont': self.chat_started,
             'messages': [{'from': who if j % 2 == 0 else ('me' if who == 'them' else 'them'), 'text': m} for j, m in enumerate(q[:2])]}
        self.chat_started = True
        return v

    def v_timeline(self, s, k, nums):
        years = [n for n in nums if n['unit'] == 'year'][:5]
        evs, prev = [], 0
        for j, y in enumerate(years):
            nxt = years[j + 1]['at'] if j + 1 < len(years) else len(s)
            chunk = s[y['at'] + 4: nxt]
            evs.append({'year': str(int(y['v'])), 'label': phrase(chunk, 3) or str(int(y['v'])), 'emoji': (emojis_in(chunk, 1) or ['📍'])[0]})
        return {'type': 'timeline', 'title': phrase(s[:years[0]['at']] or s, 3), 'events': evs}

    def v_bars(self, s, k, nums):
        items = []
        for j, n in enumerate(nums[:5]):
            before = s[max(0, n['at'] - 40): n['at']]
            lw = [w for w in toks(before) if w.lower() not in STOP]
            items.append({'label': (lw[-1] if lw else f'#{j + 1}')[:14], 'value': n['v']})
        return {'type': 'bars', 'title': phrase(s, 3), 'items': items, 'suffix': '%' if nums[0]['unit'] in ('%', 'percent') else '', 'hi': max(range(len(items)), key=lambda i: items[i]['value'])}

    def v_whiteboard(self, s, k):
        es, face = emojis_in(s, 1), feel_in(s)
        items = [{'k': 'text', 'text': clause(s, 4), 'y': .2, 'size': 100, 'color': 'ink'}, {'k': 'underline', 'x': .5, 'y': .27, 'w': .5}]
        nums = numbers_in(s)
        if nums and nums[0]['unit'] != 'year':
            n = nums[0]; suf = {'%': '%', 'percent': '%', 'million': 'M', 'billion': 'B', 'thousand': 'K', 'lakh': ' lakh', 'crore': ' crore'}.get(n['unit'], '')
            items.append({'k': 'text', 'text': f"{n['pre']}{n['v']:,g}{suf}", 'y': .42, 'size': 190, 'color': 'accent'})
        elif es: items.append({'k': 'emoji', 'e': es[0], 'x': .5, 'y': .44, 'size': 240})
        items.append({'k': 'stick', 'x': .5 if not es else .3, 'y': .7, 'pose': (face or ('neutral', 'point'))[1], 'face': (face or ('happy', 'point'))[0], 's': .9})
        if es and not nums: items.append({'k': 'arrow', 'x': .38, 'y': .6, 'x2': .55, 'y2': .5})
        return {'type': 'whiteboard', 'items': items}

    # pick a visual for scene k (of n)
    def visual(self, s, k, n):
        T = self.types; ok = lambda t: t in T and not (len(self.last_types) >= 2 and self.last_types[-1] == self.last_types[-2] == t)
        nums = numbers_in(s); years = [x for x in nums if x['unit'] == 'year']
        parts = [p for p in re.split(r'[,;،]\s+', s.rstrip('.!?।')) if p.strip()]
        listy = len(parts) >= 3 and all(len(p.split()) <= 6 for p in parts[1:])
        cmp = re.split(r'\s+(?:vs\.?|versus|whereas|while|but|compared to|unlike)\s+', s, maxsplit=1, flags=re.I)
        if T == ['whiteboard']: return self.v_whiteboard(s, k)
        if self.template == 'text-story' and k > 0: return self.v_chat(s, k, 'them' if k % 2 else 'me')
        if self.template == 'minimal-quote': return self.v_quote(s, k) if k % 3 != 1 else self.v_kinetic(s, k)
        if k == 0 and 'hook' in T: return self.v_hook(s, k)
        if len(years) >= 2 and ok('timeline'): return self.v_timeline(s, k, nums)
        if len(cmp) == 2 and min(len(c.split()) for c in cmp) >= 3 and ok('compare') and self.template in ('facts-figures', 'data-story', 'did-you-know', 'cartoon-explainer'):
            return self.v_compare(s, k, cmp[0], cmp[1])
        if len(nums) >= 2 and ok('bars') and not years: return self.v_bars(s, k, nums)
        if nums and ok('stat') and (not years or len(nums) > len(years)): return self.v_stat(s, k, [x for x in nums if x['unit'] != 'year'][0])
        if nums and ok('stat') and years and self.template in ('documentary', 'news-facts', 'data-story', 'facts-figures', 'history-cartoon'): return self.v_stat(s, k, years[0])
        if len(cmp) == 2 and min(len(c.split()) for c in cmp) >= 3 and ok('compare') and k % 2: return self.v_compare(s, k, cmp[0], cmp[1])
        if listy and ok('list'): return self.v_list(s, k, parts)
        if set(words_of(s)) & MOVE and ok('scene') and k < n - 1: return self.v_scene(s, k)
        if quotes_in(s) and ok('chat') and self.template == 'romance-story': return self.v_chat(s, k)
        if k == n - 1:
            for t in ('reveal', 'quote', 'kinetic'):
                if t in T: return getattr(self, 'v_' + t)(s, k)
        if s.rstrip().endswith('?') and ok('kinetic'): return self.v_kinetic(s, k)
        rota = {'stickman-explainer': ['scene', 'props', 'scene', 'kinetic', 'scene', 'reveal'], 'kids-science': ['scene', 'props', 'scene', 'reveal'],
                'horror-story': ['scene', 'props', 'scene', 'kinetic', 'scene', 'quote'], 'documentary': ['scene', 'props', 'scene', 'quote'],
                'science-space': ['scene', 'props', 'scene', 'reveal'], 'romance-story': ['scene', 'scene', 'quote'], 'motivation': ['kinetic', 'kinetic', 'quote', 'reveal'],
                'money': ['kinetic', 'list', 'kinetic'], 'news-facts': ['reveal', 'hook'], 'data-story': ['hook'], 'top5-countdown': ['reveal'],
                'cartoon-story': ['scene', 'scene', 'props', 'scene', 'reveal'], 'cartoon-explainer': ['scene', 'props', 'scene', 'reveal'],
                'clay-3d': ['scene', 'props', 'scene', 'reveal'], 'comic-book': ['scene', 'kinetic', 'scene', 'props'], 'spooky-cartoon': ['scene', 'props', 'scene', 'kinetic'],
                'facts-figures': ['reveal', 'kinetic', 'hook'], 'did-you-know': ['scene', 'props', 'reveal'], 'history-cartoon': ['scene', 'props', 'scene', 'reveal']}.get(self.template, ['scene'])
        for j in range(len(rota)):
            t = rota[(k + j) % len(rota)]
            if t == 'list': continue
            if ok(t): return getattr(self, 'v_' + t)(s, k)
        return self.v_hook(s, k) if 'hook' in T else getattr(self, 'v_' + T[0])(s, k)


def countdown_items(text):
    """'5. Item' / '#5 Item' / 'Number 5: Item' lines -> [(n, heading, body)] or []"""
    items = list(re.finditer(r'(?:^|\n)\s*(?:#|no\.?\s*|number\s+)?(\d{1,2})\s*[.):\-–—]\s*([^\n]+)', text, re.I))
    if len(items) < 3: return []
    out = []
    for j, m in enumerate(items):
        end = items[j + 1].start() if j + 1 < len(items) else len(text)
        line = m.group(2).strip(); body = text[m.end():end].strip()
        head = re.split(r'[.:!?\-–—]\s', line, maxsplit=1)[0]
        out.append((int(m.group(1)), head, (line + ' ' + body).strip()))
    return out


DEFAULT_VOICE = {'en': 'af_heart', 'en-gb': 'bf_emma', 'hi': 'hf_alpha', 'ur': 'ur_natural', 'es': 'ef_dora', 'fr': 'ff_siwis', 'it': 'if_sara', 'pt': 'pf_dora'}


def make_plan(story, template, lang='en'):
    if template not in TEMPLATES: raise ValueError(f'unknown template {template}')
    tpl = TEMPLATES[template]
    title, text = clean_script(story)
    if not text: raise ValueError('The story is empty after removing labels and stage directions.')
    d = Director(template, lang, text)
    scenes = []
    cd = countdown_items(text) if 'countdown' in tpl['types'] else []
    if cd:
        intro = text[:re.search(r'(?:^|\n)\s*(?:#|no\.?\s*|number\s+)?\d{1,2}\s*[.):\-–—]', text, re.I).start()].strip()
        for k, s in enumerate(scene_texts(intro) if intro else []):
            scenes.append({'say': s, 'visual': d.v_hook(s, k) if k == 0 else d.v_reveal(s, k)})
        for n, head, body in cd:
            lines = scene_texts(body)
            for j, s in enumerate(lines):
                scenes.append({'say': s, 'visual': d.v_countdown(s, len(scenes), n, head) if j == 0 else d.visual(s, len(scenes), 99)})
    else:
        lines = scene_texts(text)
        n_cd = sum(1 for _ in lines) - 1
        for k, s in enumerate(lines):
            if template == 'top5-countdown' and 0 < k and k <= 10 and k < len(lines) - (1 if len(lines) > 3 else 0):
                v = d.v_countdown(s, k, min(10, n_cd) - k + 1)
            else:
                v = d.visual(s, k, len(lines))
            d.last_types.append(v['type'])
            scenes.append({'say': s, 'visual': v})
    if not scenes: raise ValueError('Could not find any sentences in the story.')
    joined = ' '.join(s['say'] for s in scenes).lower()
    music = tpl['music']
    if any(w in joined for w in ('ghost', 'murder', 'scream', 'haunted', 'blood', 'भूत')): music = 'dark'
    plan = {'title': title or short(scenes[0]['say'], 7), 'niche': tpl['name'], 'theme': tpl['theme'], 'voice': DEFAULT_VOICE.get(lang, tpl['voice']),
            'speed': 1.0, 'music': music, 'template': template, 'lang': lang, 'director': 'free', 'scenes': scenes}
    if template == 'top5-countdown': plan['banner'] = short(plan['title'], 5)
    if lang in ('en', 'en-gb'): plan['voice'] = tpl['voice'] if (lang == 'en') == (not tpl['voice'].startswith('b')) else DEFAULT_VOICE[lang]
    return plan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--template', default='stickman-explainer', choices=sorted(TEMPLATES)); ap.add_argument('--lang', default='en')
    ap.add_argument('--story'); ap.add_argument('--story-file'); ap.add_argument('--out')
    a = ap.parse_args()
    story = a.story or (open(a.story_file, encoding='utf-8').read() if a.story_file else sys.stdin.read())
    plan = make_plan(story, a.template, a.lang)
    s = json.dumps(plan, indent=1, ensure_ascii=False)
    if a.out: open(a.out, 'w', encoding='utf-8').write(s)
    else: print(s)


if __name__ == '__main__':
    main()
