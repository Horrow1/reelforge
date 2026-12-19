"""Fast checks that need no models or browser:  python -m unittest discover -s tests"""
import json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import director_free  # noqa: E402

TEMPLATES = json.load(open(os.path.join(ROOT, 'templates.json'), encoding='utf-8'))
LANGS = json.load(open(os.path.join(ROOT, 'languages.json'), encoding='utf-8'))
EN = open(os.path.join(ROOT, 'examples', 'gorilla-chatgpt.txt'), encoding='utf-8').read()
HI = open(os.path.join(ROOT, 'examples', 'hindi-story.txt'), encoding='utf-8').read()


class CleanScript(unittest.TestCase):
    def test_removes_chatgpt_labels(self):
        title, text = director_free.clean_script(EN)
        self.assertEqual(title, 'The Gorilla Nobody Saw')
        for junk in ('Hook', 'Narrator:', '[Visual', '#psychology', '**'):
            self.assertNotIn(junk, text)
        self.assertIn('Half the people', text)

    def test_keeps_quotes_whole(self):
        _, text = director_free.clean_script(EN)
        self.assertIn('"Did you see the gorilla?"', director_free.scene_texts(text))


class Plans(unittest.TestCase):
    def test_every_template_makes_valid_plan(self):
        for tid, tpl in TEMPLATES.items():
            with self.subTest(template=tid):
                plan = director_free.make_plan(EN, tid, 'en')
                self.assertGreaterEqual(len(plan['scenes']), 4)
                for sc in plan['scenes']:
                    self.assertTrue(sc['say'].strip())
                    self.assertIn(sc['visual']['type'], tpl['types'])

    def test_words_kept_in_order(self):
        _, text = director_free.clean_script(EN)
        plan = director_free.make_plan(EN, 'stickman-explainer', 'en')
        self.assertEqual(' '.join(s['say'] for s in plan['scenes']).split(), text.split())

    def test_hindi_keywords(self):
        plan = director_free.make_plan(HI, 'kids-science', 'hi')
        self.assertEqual(plan['voice'], 'hf_alpha')
        envs = {s['visual'].get('env') for s in plan['scenes']}
        self.assertTrue(envs & {'forest', 'night'})

    def test_countdown_items(self):
        story = 'Top animals.\n5. The cat is fast.\n4. The dog is loyal.\n3. The owl sees at night.\n2. The whale is huge.\n1. The ant is strong.'
        plan = director_free.make_plan(story, 'top5-countdown', 'en')
        self.assertEqual([s['visual']['n'] for s in plan['scenes'] if s['visual']['type'] == 'countdown'], [5, 4, 3, 2, 1])


class Languages(unittest.TestCase):
    def test_voices_belong_to_kokoro_languages(self):
        for k, l in LANGS.items():
            if k.startswith('_'): continue
            self.assertEqual(bool(l['kokoro']), bool(l['voices']), k)



class Fixes(unittest.TestCase):
    def test_urdu_full_stop_splits_sentences(self):
        t = 'ایک چھوٹے سے گاؤں میں علی رہتا تھا۔ اس کے پاس ایک بلی تھی۔ ایک رات جنگل سے آوازیں آئیں۔'
        self.assertEqual(len(director_free.scene_texts(t)), 3)

    def test_cut_phrases_do_not_dangle(self):
        self.assertEqual(director_free.short("Maya found an old map in her grandmother's house today", 8), 'Maya found an old map')

    def test_every_template_plans(self):
        for tid in director_free.TEMPLATES:
            plan = director_free.make_plan('Sam found 3 coins in 1999. "Look!" he said. Coins vs notes, which is better?', tid, 'en')
            self.assertTrue(plan['scenes'], tid)


class Team(unittest.TestCase):
    def test_team_keeps_words_and_adds_ending(self):
        import team
        story = 'The Moon is 384,400 km away. Only 12 people have walked on it. It moves 3.8 cm away every year.'
        plan = director_free.make_plan(story, 'facts-figures', 'en')
        said = [s['say'] for s in plan['scenes']]
        plan, report = team.produce(plan)
        self.assertEqual([s['say'] for s in plan['scenes']], said)
        self.assertIn('endCard', plan)
        self.assertTrue(any(r.startswith('QC:') for r in report))
        plan, _ = team.produce(director_free.make_plan(story, 'facts-figures', 'en'), end_card=False)
        self.assertNotIn('endCard', plan)


if __name__ == '__main__':
    unittest.main()
