# Changelog

## 1.2.0
- Natural Urdu voice (Matcha-TTS trained on Urdu speech, Apache-2.0, 66 MB, about 20x faster than real time) is now the default Urdu speaker. It replaces the Hindi speaker reading Urdu and pronounces Urdu names correctly.
- Optional expressive voice: Chatterbox Multilingual (MIT) with an energy control, installed with `--expressive-voice` / `-ExpressiveVoice`. Each line's energy follows the scene emotion or its punctuation. Every line is checked with Whisper: trailing breath is cut and lines with repeated or missing words are made again.
- Installers fetch the Urdu voice with SHA-256 checks; the expressive voice lives in its own `.venv-expressive`.

## 1.1.0
- 9 new styles: 2D cartoon story, cartoon explainer, soft 3D-look (clay) cartoon, facts & figures, did-you-know, comic book, spooky cartoon, history in cartoons, pencil sketch notebook.
- New cartoon character rig: bean bodies, big eyes, hair styles, skin tones, outlined or softly shaded.
- Every style card shows three real frames rendered by ReelForge (`tools/make_previews.py`), and the chosen style shows a larger preview.
- Production team pass (`team.py`): hook text and camera punch, numbers always on screen, pattern interrupts, end card, QC report in the job log.
- Subtitles setting: video language, English (free offline Whisper translation, `small` model or larger) or off.
- End card switch on the Create page.
- Video language moved under the story box.
- Fixed: Urdu sentences (۔) were not split into scenes; two videos with non-Latin titles made in the same second overwrote each other; cut-off headlines ending in "the", "in her"…; small numbers counted up oddly.

## 1.0.0
- First public release.
- Web app with sidebar (Create, Library, Voices, Settings, Help), interface in English, Hindi and Urdu.
- Free offline director that keeps your words; optional AI director for DeepSeek, OpenAI, OpenRouter or Ollama.
- Free Kokoro voices for English (US/UK), Hindi, Spanish, French, Italian, Portuguese and Urdu (experimental); upload your own recording for any language.
- Whisper word-timed captions with Devanagari, Nastaliq and right-to-left support.
- "Made for" presets (Reels / Shorts / TikTok, YouTube video, square post) and a video length setting (auto, 30 s up to 10 min).
- Live storyboard that shows each scene with its timecode before you make the video.
- 14 styles; 720p to 4K; 9:16, 16:9 and 1:1; 24/30/60 fps; music and sound effects generated in code.
- One-step installers for Windows (`install.bat`), macOS and Linux (`install.sh`) that install missing tools automatically.
