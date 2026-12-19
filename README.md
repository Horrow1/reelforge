# ReelForge

[![CI](https://github.com/Horrow1/reelforge/actions/workflows/ci.yml/badge.svg)](https://github.com/Horrow1/reelforge/actions/workflows/ci.yml) ![License: MIT](https://img.shields.io/badge/license-MIT-green) ![Windows | macOS | Linux](https://img.shields.io/badge/runs%20on-Windows%20%7C%20macOS%20%7C%20Linux-blue)

**Paste a story → get a finished animated video.** Free, open source, and it runs on your own computer.

ReelForge turns a story or script (for example one you wrote with ChatGPT) into a short video. It draws cartoon scenes, reads the story with a natural voice, adds word-by-word captions, music and sound effects, and saves an MP4 at up to 4K.

![ReelForge: paste a script on the left; the storyboard on the right shows every scene with its timecode](docs/images/reelforge-create.png)

<details><summary>Library: every video you made, in any language and size</summary>

![ReelForge library with English, Hindi and Urdu videos](docs/images/reelforge-library.png)

</details>

- **No account, no subscription, no key needed.** A built-in director plans the scenes offline.
- **Optional AI director.** Add a DeepSeek, OpenAI or OpenRouter key, or use a free local model through Ollama, for smarter scenes, or to turn a one-line topic into a full short.
- **Many languages.** Free voices for English (US/UK), Hindi, Urdu (a natural voice trained on Urdu speech), Spanish, French, Italian and Portuguese. For any other language (Urdu, Arabic, Bengali, Punjabi, Tamil, German, Japanese…) upload your own recording, and the captions are timed to it automatically.
- **Reels or YouTube.** Pick what it is made for (Reels / Shorts / TikTok, YouTube video, square post) and a length from 30 seconds to 10 minutes. A live storyboard shows every scene and its timecode before you start.
- **23 styles, each with a real preview.** 2D cartoon story, cartoon explainer, soft 3D-look (clay) cartoon, facts & figures, did-you-know, comic book, spooky cartoon, history in cartoons, pencil sketch, plus stick-figure explainer, whiteboard, text-message story, top-5 countdown, horror, documentary, kids science, news, money, science & space, love story, motivation, data story and minimal quote. The style cards show three real frames made by ReelForge itself.
- **A production team in the app.** After the director plans the scenes, a hook producer, fact checker, retention editor and ending producer go over the whole video: strong on-screen text in the first seconds, every number shown on screen, something new at least every ~10 s, and an end card. A QC report appears in the job log. Your words are never changed.
- **Subtitles your way.** In the video language, in English (Hindi, Urdu and other videos get English subtitles through Whisper's free offline translation), or off.
- **Your size.** 720p, 1080p, 1440p or 4K. Vertical 9:16 (TikTok, Reels, Shorts), wide 16:9 (YouTube) or square 1:1. 24, 30 or 60 fps.
- **Web app with a sidebar.** Create, Library, Voices, Settings, Help. The interface is in English, Hindi and Urdu.

## Install

The installer sets up everything, including **FFmpeg, Node.js and Python** if they are missing. The first install downloads about 600 MB once: the voice model, a headless Chromium and the packages.

### Windows 10 / 11
1. **Code → Download ZIP** on this page, then unzip it (or `git clone https://github.com/Horrow1/reelforge.git`).
2. Double-click **`install.bat`**. It uses `winget` for any missing tools. If it says a tool is still not found, close the window and run it again.
3. Double-click **`start.bat`**. Your browser opens at http://localhost:7860.

### macOS and Linux
```bash
git clone https://github.com/Horrow1/reelforge.git && cd reelforge
./install.sh
./start.sh
```
On macOS, missing tools come from Homebrew, which is installed for you if needed. On Linux they come from apt, dnf or pacman.

The caption timing model (Whisper `base`, ~145 MB) downloads the first time you make a video.

**Optional expressive voice** (Chatterbox, MIT, about 4.5 GB with PyTorch): `./install.sh --expressive-voice` on macOS/Linux, or `powershell -ExecutionPolicy Bypass -File install.ps1 -ExpressiveVoice` on Windows. It then appears as "Expressive ✦" in the speaker list for English, Spanish, French, Italian and Portuguese. Detailed steps and troubleshooting: **[docs/INSTALL.md](docs/INSTALL.md)**.

## How to use it

1. **Create** → paste your story. Labels like `Hook:` / `Narrator:` / `[Visual: …]`, timestamps and hashtags from ChatGPT scripts are removed for you.
2. Pick a **style**, a **language** and a **voice** (press ▶ to hear it), or choose **My recording** and drop in an audio file.
3. Pick the **resolution**, **shape** and **fps**, then press **Make video**.
4. Watch the progress (plan → voice → captions → frames → music). The video plays when it's ready and is saved in **Library** (`data/out/`).

Tips: short sentences make clean scenes. Mention places, animals, objects and feelings, and the free director draws them. Put dialogue in "quotes" to get speech bubbles. Write numbers like "50 percent" to get animated counters. For top-5 videos, number the items (`5. …`).

## How it works

```
story ─► director (free rules, or AI with your key) ─► scene plan (JSON)
      ─► voice: Kokoro-82M or the native Urdu voice on your CPU, the optional expressive voice, or your own recording
      ─► caption timing: Whisper (faster-whisper) hears the voice, timings are matched to your words
      ─► frames: canvas engine in headless Chromium, in parallel
      ─► music + sound effects: generated in code (numpy)
      ─► FFmpeg: mux, loudness -14 LUFS, 16:9 / 1:1 framing ─► data/out/<id>.mp4
```

| Path | What it is |
|---|---|
| `app/server.py` | Local web server and job queue (Python standard library) |
| `app/index.html` | The whole UI (no build step) |
| `director_free.py` | Offline director: script cleaning, scene splitting, keyword → visuals |
| `planner.py` | Optional AI director for any OpenAI-compatible API |
| `build.py` | Voice, timing, render, music/SFX mix, final encode |
| `speech.py` | Whisper transcription and word alignment |
| `render.mjs` | Headless Chromium frame renderer (Playwright) |
| `install.sh` / `install.bat` + `install.ps1` | Installers for macOS/Linux and Windows |
| `start.sh` / `start.bat` | Start the app |
| `tests/` | Unit tests and an end-to-end render test (run by CI on all three systems) |
| `engine/` | Canvas animation engine: themes, scenes, stick-figure and cartoon characters (`toon.js`), captions |
| `team.py` | Production team pass: hook, numbers on screen, pacing, ending, QC report |
| `tools/make_previews.py` | Renders the style previews in `app/previews/` |
| `languages.json`, `templates.json` | Languages/voices and styles |

## Settings

Everything is in the **Settings** page and saved to `data/settings.json` on your computer:

- **AI director:** provider, model, API address and key. The key is never sent anywhere except the address you enter.
- **Defaults:** style, language, resolution, shape, fps, subtitles (video language / English / off), music, sound effects.
- **Speed & quality:** how many browsers render at once, and the caption timing model (tiny → turbo).

Environment variables (see [docs/INSTALL.md](docs/INSTALL.md)): `PORT` (default 7860), `HOST` (default 127.0.0.1; set `0.0.0.0` to share on your network, which has no login, so only do it on networks you trust), `REELFORGE_DATA` (data folder), `AI_KEY` / `DEEPSEEK_API_KEY`.

## Honest limits

- The look is 2D cartoon / motion graphics drawn in code, not photoreal AI video.
- The free director uses rules, not understanding. It picks visuals from keywords, so an AI key gives better staging.
- The natural Urdu voice is a single male speaker. Its energy follows each line ("!" lines are livelier), but it does not act out strong emotions.
- The expressive voice (optional) is slow: about 7 seconds of work per second of speech on an M1 Pro. Lines it gets wrong are checked with Whisper and made again. It is offered for English, Spanish, French, Italian and Portuguese; its Hindi was less accurate than Kokoro's in our tests, so Hindi keeps Kokoro.
- English subtitles for Hindi and Urdu come from Whisper "small" and can get a word wrong (in one test, the Urdu word for "cat" became "sacrifice").
- Japanese and Chinese have no free voice yet; upload a recording.
- 16:9 and 1:1 place the vertical scene on a blurred background; scenes are designed for 9:16.
- 4K takes about 4× longer than 1080p and needs plenty of memory.
- It is a local app: each person runs it on their own computer. It is not a hosted multi-user service with logins or billing.

## Contributing

Translations, styles, scenes and fixes are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md). Security reports: [SECURITY.md](SECURITY.md).

## Licenses

ReelForge: MIT. Third-party parts:

- Kokoro-82M voice weights: Apache-2.0. kokoro-onnx: MIT. espeak-ng: GPL-3.0, loaded as a library by kokoro-onnx.
- Natural Urdu voice: Matcha-TTS Urdu by AhsanTalal (Apache-2.0) and Vocos 22 kHz by BSC-LT (Apache-2.0), as the 16-bit files from riddleswan/urdu-voice; trained on UrduSpeech / AI4Bharat Rasa (CC BY 4.0).
- Expressive voice (optional): Chatterbox Multilingual by Resemble AI (MIT). Its output carries Resemble AI's inaudible Perth watermark, which marks it as AI-generated.
- faster-whisper: MIT. Whisper weights: MIT.
- Playwright: Apache-2.0. Chromium: BSD.
- Fonts: SIL Open Font License (Poppins, Inter, Inter Tight, Montserrat, Lora, JetBrains Mono, Noto Sans Devanagari, Noto Nastaliq Urdu, Noto Color Emoji).
- FFmpeg is installed separately (LGPL/GPL).

Make sure you have the rights to the stories and recordings you use.
